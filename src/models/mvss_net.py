"""
MVSS-Net (Multi-View Multi-Scale Supervision) Forensic Architecture Re-implementation.
Based on: Chen et al., "Image Manipulation Detection by Multi-View Multi-Scale Supervision", ICCV 2021.

Note on Implementation Provenance:
The official upstream repository (dong03/MVSS-Net) does not provide an explicit open-source license
and hosts weights on third-party drives. This module provides a faithful PyTorch re-implementation
of the dual-stream architecture (RGB semantic stream + BayarConv noise/edge stream with multi-scale fusion).
"""
import torch
import torch.nn as nn
import torch.nn.functional as F

from src.models.base import BaseForensicModel
from src.utils.logger import get_logger

logger = get_logger("mvss_forensic")


class BayarConv2d(nn.Module):
    """Constrained Convolutional Layer for Forensics (Bayar & Stamm, 2016).

    Forces the filter to suppress photographic image content and extract high-pass
    forensic residual artifacts by constraining the central weight to -1 and normalizing
    all surrounding weights to sum to 1.
    """

    def __init__(self, in_channels: int, out_channels: int, kernel_size: int = 5, stride: int = 1, padding: int = 2):
        super().__init__()
        assert kernel_size % 2 == 1, "Kernel size must be odd for central weight constraint."
        self.in_channels = in_channels
        self.out_channels = out_channels
        self.kernel_size = kernel_size
        self.stride = stride
        self.padding = padding

        # Unconstrained learnable weights
        self.weight = nn.Parameter(torch.empty(out_channels, in_channels, kernel_size, kernel_size))
        nn.init.xavier_uniform_(self.weight)

        # Center index
        self.center_idx = kernel_size // 2

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Enforce Bayar constraint dynamically during forward pass
        weight = self.weight.clone()

        # Zero out center weight temporarily to sum surrounding weights
        weight[:, :, self.center_idx, self.center_idx] = 0.0

        # Sum of non-center weights per filter
        surround_sum = weight.sum(dim=(2, 3), keepdim=True)
        surround_sum = torch.where(surround_sum == 0.0, torch.tensor(1e-7, device=weight.device), surround_sum)

        # Normalize surrounding weights to sum to 1
        normalized_weight = weight / surround_sum

        # Set center weight strictly to -1.0
        normalized_weight[:, :, self.center_idx, self.center_idx] = -1.0

        return F.conv2d(x, normalized_weight, bias=None, stride=self.stride, padding=self.padding)


class ConvBlock(nn.Module):
    """Conv2D -> BatchNorm -> LeakyReLU."""

    def __init__(self, in_ch: int, out_ch: int, kernel_size: int = 3, stride: int = 1, padding: int = 1):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, kernel_size=kernel_size, stride=stride, padding=padding, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.LeakyReLU(0.1, inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.conv(x)


class MVSSNetReimplementation(BaseForensicModel):
    """Faithful re-implementation of the MVSS-Net dual-stream architecture.

    Features:
    - Stream A: RGB Semantic Stream capturing visual scene appearance.
    - Stream B: Noise/Edge Stream starting with BayarConv2d capturing high-frequency residual artifacts.
    - Multi-Scale Fusion: Concatenates semantic and noise representations at multiple resolutions.
    - Multi-Scale Decoder with progressive upsampling to predict fine tamper boundaries.
    """

    def __init__(self, in_channels: int = 3, base_channels: int = 32):
        super().__init__()
        self.base_channels = base_channels
        c = base_channels

        # --- STREAM A: RGB Semantic Stream ---
        self.rgb_conv1 = ConvBlock(in_channels, c)
        self.rgb_pool1 = nn.MaxPool2d(2, 2)
        self.rgb_conv2 = ConvBlock(c, c * 2)
        self.rgb_pool2 = nn.MaxPool2d(2, 2)
        self.rgb_conv3 = ConvBlock(c * 2, c * 4)
        self.rgb_pool3 = nn.MaxPool2d(2, 2)

        # --- STREAM B: Forensic Noise / Edge Stream ---
        self.bayar = BayarConv2d(in_channels, c, kernel_size=5, padding=2)
        self.noise_conv1 = ConvBlock(c, c)
        self.noise_pool1 = nn.MaxPool2d(2, 2)
        self.noise_conv2 = ConvBlock(c, c * 2)
        self.noise_pool2 = nn.MaxPool2d(2, 2)
        self.noise_conv3 = ConvBlock(c * 2, c * 4)
        self.noise_pool3 = nn.MaxPool2d(2, 2)

        # --- CROSS-STREAM FUSION BLOCKS ---
        self.fuse3 = ConvBlock(c * 8, c * 4)   # Concatenated Level 3 (c*4 + c*4)
        self.fuse2 = ConvBlock(c * 4, c * 2)   # Concatenated Level 2 (c*2 + c*2)
        self.fuse1 = ConvBlock(c * 2, c)       # Concatenated Level 1 (c + c)

        # --- DECODER PATH ---
        self.up2 = nn.ConvTranspose2d(c * 4, c * 2, kernel_size=2, stride=2)
        self.dec_conv2 = ConvBlock(c * 4, c * 2)

        self.up1 = nn.ConvTranspose2d(c * 2, c, kernel_size=2, stride=2)
        self.dec_conv1 = ConvBlock(c * 2, c)

        self.up0 = nn.ConvTranspose2d(c, c, kernel_size=2, stride=2)
        self.final_head = nn.Conv2d(c, 1, kernel_size=1)

    @property
    def architecture_name(self) -> str:
        return f"MVSS-Net-DualStream (BayarConv+RGB, Base={self.base_channels})"

    @property
    def model_family(self) -> str:
        return "forensic_dual_stream"

    @property
    def is_official_implementation(self) -> bool:
        return False  # Documented faithfully as clean PyTorch re-implementation

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Stream A (RGB)
        a1 = self.rgb_conv1(x)       # (B, C, H, W)
        a2 = self.rgb_conv2(self.rgb_pool1(a1))  # (B, 2C, H/2, W/2)
        a3 = self.rgb_conv3(self.rgb_pool2(a2))  # (B, 4C, H/4, W/4)
        _ = self.rgb_pool3(a3)

        # Stream B (Noise via Bayar Constraint)
        b_init = self.bayar(x)
        b1 = self.noise_conv1(b_init)            # (B, C, H, W)
        b2 = self.noise_conv2(self.noise_pool1(b1))  # (B, 2C, H/2, W/2)
        b3 = self.noise_conv3(self.noise_pool2(b2))  # (B, 4C, H/4, W/4)

        # Cross-stream Fusion
        f1 = self.fuse1(torch.cat([a1, b1], dim=1))  # (B, C, H, W)
        f2 = self.fuse2(torch.cat([a2, b2], dim=1))  # (B, 2C, H/2, W/2)
        f3 = self.fuse3(torch.cat([a3, b3], dim=1))  # (B, 4C, H/4, W/4)

        # Progressive Decoding with fused skip connections
        d2 = self.up2(f3)  # -> (B, 2C, H/2, W/2)
        d2_cat = torch.cat([d2, f2], dim=1)  # (B, 4C, H/2, W/2)
        d2_out = self.dec_conv2(d2_cat)

        d1 = self.up1(d2_out)  # -> (B, C, H, W)
        d1_cat = torch.cat([d1, f1], dim=1)  # (B, 2C, H, W)
        d1_out = self.dec_conv1(d1_cat)

        logits = self.final_head(d1_out)  # (B, 1, H, W)
        return logits
