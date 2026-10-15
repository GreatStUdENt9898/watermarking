"""
Hierarchical Vision Transformer Localization Architecture (TransForensics).
Follows the SegFormer paradigm (Xie et al., NeurIPS 2021) combining multi-scale
self-attention for global spatial correlation with an all-MLP forensic decoder.
"""
from typing import List, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F

from src.models.base import BaseForensicModel
from src.utils.logger import get_logger

logger = get_logger("transformer_forensic")


class TransformerBlock(nn.Module):
    """Transformer Encoder Block with Multi-Head Self-Attention and MLP feed-forward."""

    def __init__(self, dim: int, num_heads: int = 4, mlp_ratio: float = 2.0, dropout: float = 0.0):
        super().__init__()
        self.norm1 = nn.LayerNorm(dim)
        self.attn = nn.MultiheadAttention(embed_dim=dim, num_heads=num_heads, dropout=dropout, batch_first=True)
        self.norm2 = nn.LayerNorm(dim)
        mlp_hidden_dim = int(dim * mlp_ratio)
        self.mlp = nn.Sequential(
            nn.Linear(dim, mlp_hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(mlp_hidden_dim, dim),
            nn.Dropout(dropout),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Self-attention with residual
        norm_x = self.norm1(x)
        attn_out, _ = self.attn(norm_x, norm_x, norm_x)
        x = x + attn_out
        # MLP with residual
        x = x + self.mlp(self.norm2(x))
        return x


class TransForensicsNet(BaseForensicModel):
    """Hierarchical Vision Transformer adapted for tamper localization.

    Features:
    - Overlapping Patch Embedding: Preserves fine manipulation boundary details.
    - Multi-Stage Self-Attention: Captures long-range pixel correlations (vital for copy-move).
    - Lightweight MLP Decoder: Fuses multi-scale transformer features into binary tampering logits.
    """

    def __init__(
        self,
        in_channels: int = 3,
        embed_dims: Tuple[int, int, int] = (32, 64, 128),
        num_heads: Tuple[int, int, int] = (2, 4, 8),
        dropout: float = 0.1,
    ):
        super().__init__()
        self.embed_dims = embed_dims

        # Stage 1: Overlapping Patch Embed (4x downsampling)
        self.patch_embed1 = nn.Sequential(
            nn.Conv2d(in_channels, embed_dims[0], kernel_size=7, stride=4, padding=3),
            nn.BatchNorm2d(embed_dims[0]),
        )
        self.block1 = TransformerBlock(dim=embed_dims[0], num_heads=num_heads[0], dropout=dropout)

        # Stage 2: Patch Embed (2x downsampling)
        self.patch_embed2 = nn.Sequential(
            nn.Conv2d(embed_dims[0], embed_dims[1], kernel_size=3, stride=2, padding=1),
            nn.BatchNorm2d(embed_dims[1]),
        )
        self.block2 = TransformerBlock(dim=embed_dims[1], num_heads=num_heads[1], dropout=dropout)

        # Stage 3: Patch Embed (2x downsampling)
        self.patch_embed3 = nn.Sequential(
            nn.Conv2d(embed_dims[1], embed_dims[2], kernel_size=3, stride=2, padding=1),
            nn.BatchNorm2d(embed_dims[2]),
        )
        self.block3 = TransformerBlock(dim=embed_dims[2], num_heads=num_heads[2], dropout=dropout)

        # MLP Decoder Heads
        decoder_dim = 64
        self.linear_c3 = nn.Conv2d(embed_dims[2], decoder_dim, kernel_size=1)
        self.linear_c2 = nn.Conv2d(embed_dims[1], decoder_dim, kernel_size=1)
        self.linear_c1 = nn.Conv2d(embed_dims[0], decoder_dim, kernel_size=1)

        self.linear_fuse = nn.Sequential(
            nn.Conv2d(decoder_dim * 3, decoder_dim, kernel_size=1, bias=False),
            nn.BatchNorm2d(decoder_dim),
            nn.ReLU(inplace=True),
        )

        self.final_upsample = nn.Upsample(scale_factor=4, mode="bilinear", align_corners=False)
        self.head = nn.Conv2d(decoder_dim, 1, kernel_size=1)

    @property
    def architecture_name(self) -> str:
        return f"TransForensics-ViT (SegFormer-Paradigm, Dims={self.embed_dims})"

    @property
    def model_family(self) -> str:
        return "transformer"

    @property
    def is_official_implementation(self) -> bool:
        return False  # Self-contained PyTorch implementation of the SegFormer paradigm

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        b, _, orig_h, orig_w = x.shape

        # Stage 1
        x1 = self.patch_embed1(x)  # (B, D1, H/4, W/4)
        b, d1, h1, w1 = x1.shape
        x1_flat = x1.flatten(2).transpose(1, 2)  # (B, N1, D1)
        x1_trans = self.block1(x1_flat)
        x1_out = x1_trans.transpose(1, 2).view(b, d1, h1, w1)

        # Stage 2
        x2 = self.patch_embed2(x1_out)  # (B, D2, H/8, W/8)
        b, d2, h2, w2 = x2.shape
        x2_flat = x2.flatten(2).transpose(1, 2)
        x2_trans = self.block2(x2_flat)
        x2_out = x2_trans.transpose(1, 2).view(b, d2, h2, w2)

        # Stage 3
        x3 = self.patch_embed3(x2_out)  # (B, D3, H/16, W/16)
        b, d3, h3, w3 = x3.shape
        x3_flat = x3.flatten(2).transpose(1, 2)
        x3_trans = self.block3(x3_flat)
        x3_out = x3_trans.transpose(1, 2).view(b, d3, h3, w3)

        # All-MLP Decoder: Upsample all features to Stage 1 resolution (H/4, W/4)
        c1 = self.linear_c1(x1_out)
        c2 = F.interpolate(self.linear_c2(x2_out), size=(h1, w1), mode="bilinear", align_corners=False)
        c3 = F.interpolate(self.linear_c3(x3_out), size=(h1, w1), mode="bilinear", align_corners=False)

        fused = self.linear_fuse(torch.cat([c1, c2, c3], dim=1))  # (B, decoder_dim, H/4, W/4)
        up_fused = self.final_upsample(fused)  # (B, decoder_dim, H, W)

        logits = self.head(up_fused)  # (B, 1, H, W)
        return logits
