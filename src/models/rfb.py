"""
Receptive Field Block (RFB) and RFB-enhanced Forensic Architecture (RFBNet).
Reference: Liu et al., "Receptive Field Block Net for Accurate and Fast Object Detection", ECCV 2018.

Implements multi-branch convolutional blocks with varying dilation rates (1, 3, 5)
mirroring the receptive field sizes of human visual cortex ganglion cells.
In digital image forensics, RFB modules capture multi-scale tampering traces,
effectively identifying both fine splicing boundaries and large copy-move regions.
"""
from typing import List, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F

from src.models.base import BaseForensicModel
from src.models.mvss_net import BayarConv2d, ConvBlock
from src.utils.logger import get_logger

logger = get_logger("rfb_forensic")


class BasicRFB(nn.Module):
    """Basic Receptive Field Block (RFB) module with multi-branch dilated convolutions.

    Branches:
    - Branch 0: 1x1 Conv
    - Branch 1: 1x1 Conv -> 3x3 Conv (dilation=1)
    - Branch 2: 1x1 Conv -> 3x3 Conv -> 3x3 Dilated Conv (dilation=3)
    - Branch 3: 1x1 Conv -> 3x3 Conv -> 3x3 Dilated Conv (dilation=5)
    Followed by concatenation, 1x1 bottleneck projection, residual shortcut, and ReLU.
    """

    def __init__(
        self,
        in_channels: int,
        out_channels: int,
        stride: int = 1,
        scale: float = 0.1,
        visual: int = 1,
    ):
        super().__init__()
        self.scale = scale
        self.out_channels = out_channels
        inter_channels = in_channels // 4 if in_channels >= 16 else 8

        # Branch 0: 1x1 Conv
        self.branch0 = nn.Sequential(
            nn.Conv2d(in_channels, inter_channels, kernel_size=1, stride=stride, bias=False),
            nn.BatchNorm2d(inter_channels),
            nn.ReLU(inplace=True),
        )

        # Branch 1: 1x1 -> 3x3 (rate 1)
        self.branch1 = nn.Sequential(
            nn.Conv2d(in_channels, inter_channels, kernel_size=1, bias=False),
            nn.BatchNorm2d(inter_channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(inter_channels, inter_channels, kernel_size=3, stride=stride, padding=1, bias=False),
            nn.BatchNorm2d(inter_channels),
            nn.ReLU(inplace=True),
        )

        # Branch 2: 1x1 -> 3x3 -> 3x3 (rate 3)
        self.branch2 = nn.Sequential(
            nn.Conv2d(in_channels, inter_channels, kernel_size=1, bias=False),
            nn.BatchNorm2d(inter_channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(inter_channels, inter_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(inter_channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(inter_channels, inter_channels, kernel_size=3, stride=stride, padding=3, dilation=3, bias=False),
            nn.BatchNorm2d(inter_channels),
            nn.ReLU(inplace=True),
        )

        # Branch 3: 1x1 -> 3x3 -> 3x3 (rate 5)
        self.branch3 = nn.Sequential(
            nn.Conv2d(in_channels, inter_channels, kernel_size=1, bias=False),
            nn.BatchNorm2d(inter_channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(inter_channels, inter_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(inter_channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(inter_channels, inter_channels, kernel_size=3, stride=stride, padding=5, dilation=5, bias=False),
            nn.BatchNorm2d(inter_channels),
            nn.ReLU(inplace=True),
        )

        # Fusion convolution after branch concatenation
        concat_channels = inter_channels * 4
        self.conv_linear = nn.Sequential(
            nn.Conv2d(concat_channels, out_channels, kernel_size=1, bias=False),
            nn.BatchNorm2d(out_channels),
        )

        # Shortcut projection if channel dimension changes or stride > 1
        if in_channels != out_channels or stride != 1:
            self.shortcut = nn.Sequential(
                nn.Conv2d(in_channels, out_channels, kernel_size=1, stride=stride, bias=False),
                nn.BatchNorm2d(out_channels),
            )
        else:
            self.shortcut = nn.Identity()

        self.relu = nn.ReLU(inplace=True)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        b0 = self.branch0(x)
        b1 = self.branch1(x)
        b2 = self.branch2(x)
        b3 = self.branch3(x)

        out = torch.cat([b0, b1, b2, b3], dim=1)
        out = self.conv_linear(out)
        out = out * self.scale + self.shortcut(x)
        return self.relu(out)


class RFBNetForensic(BaseForensicModel):
    """Receptive Field Block Forensic Network (RFBNet).

    Integrates:
    - Stream A: RGB Semantic Stream.
    - Stream B: Forensic Noise / Residual Stream via BayarConv2d.
    - Receptive Field Blocks (BasicRFB) with dilation rates (1, 3, 5) at each multi-scale stage.
    - Multi-scale skip connections and progressive decoder for sharp pixel-level tamper localization.
    """

    def __init__(self, in_channels: int = 3, base_channels: int = 32):
        super().__init__()
        self.base_channels = base_channels
        c = base_channels

        # --- STREAM A: RGB Stream with RFB ---
        self.rgb_conv1 = ConvBlock(in_channels, c)
        self.rgb_rfb1 = BasicRFB(c, c)
        self.rgb_pool1 = nn.MaxPool2d(2, 2)

        self.rgb_conv2 = ConvBlock(c, c * 2)
        self.rgb_rfb2 = BasicRFB(c * 2, c * 2)
        self.rgb_pool2 = nn.MaxPool2d(2, 2)

        self.rgb_conv3 = ConvBlock(c * 2, c * 4)
        self.rgb_rfb3 = BasicRFB(c * 4, c * 4)

        # --- STREAM B: Bayar Noise Stream with RFB ---
        self.bayar = BayarConv2d(in_channels, c, kernel_size=5, padding=2)
        self.noise_conv1 = ConvBlock(c, c)
        self.noise_rfb1 = BasicRFB(c, c)
        self.noise_pool1 = nn.MaxPool2d(2, 2)

        self.noise_conv2 = ConvBlock(c, c * 2)
        self.noise_rfb2 = BasicRFB(c * 2, c * 2)
        self.noise_pool2 = nn.MaxPool2d(2, 2)

        self.noise_conv3 = ConvBlock(c * 2, c * 4)
        self.noise_rfb3 = BasicRFB(c * 4, c * 4)

        # --- MULTI-SCALE CROSS-FUSION RFB BLOCKS ---
        self.fuse3 = BasicRFB(c * 8, c * 4)   # Concatenated Level 3 (c*4 + c*4)
        self.fuse2 = BasicRFB(c * 4, c * 2)   # Concatenated Level 2 (c*2 + c*2)
        self.fuse1 = BasicRFB(c * 2, c)       # Concatenated Level 1 (c + c)

        # --- PROGRESSIVE DECODER ---
        self.up2 = nn.ConvTranspose2d(c * 4, c * 2, kernel_size=2, stride=2)
        self.dec_conv2 = ConvBlock(c * 4, c * 2)

        self.up1 = nn.ConvTranspose2d(c * 2, c, kernel_size=2, stride=2)
        self.dec_conv1 = ConvBlock(c * 2, c)

        # Final single-channel localization head
        self.final_head = nn.Conv2d(c, 1, kernel_size=1)

    @property
    def architecture_name(self) -> str:
        return f"RFBNet-Forensic (Multi-Branch Dilated RFB, Base={self.base_channels})"

    @property
    def model_family(self) -> str:
        return "rfb_net"

    @property
    def is_official_implementation(self) -> bool:
        return False

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Stream A (RGB)
        a1 = self.rgb_rfb1(self.rgb_conv1(x))                    # (B, C, H, W)
        a2 = self.rgb_rfb2(self.rgb_conv2(self.rgb_pool1(a1)))   # (B, 2C, H/2, W/2)
        a3 = self.rgb_rfb3(self.rgb_conv3(self.rgb_pool2(a2)))   # (B, 4C, H/4, W/4)

        # Stream B (Noise via Bayar Constraint)
        b_init = self.bayar(x)
        b1 = self.noise_rfb1(self.noise_conv1(b_init))           # (B, C, H, W)
        b2 = self.noise_rfb2(self.noise_conv2(self.noise_pool1(b1))) # (B, 2C, H/2, W/2)
        b3 = self.noise_rfb3(self.noise_conv3(self.noise_pool2(b2))) # (B, 4C, H/4, W/4)

        # Multi-scale cross-stream fusion
        f3 = self.fuse3(torch.cat([a3, b3], dim=1))              # (B, 4C, H/4, W/4)
        f2 = self.fuse2(torch.cat([a2, b2], dim=1))              # (B, 2C, H/2, W/2)
        f1 = self.fuse1(torch.cat([a1, b1], dim=1))              # (B, C, H, W)

        # Progressive decoding with skip connections
        d2 = self.up2(f3)                                         # (B, 2C, H/2, W/2)
        d2_out = self.dec_conv2(torch.cat([d2, f2], dim=1))      # (B, 2C, H/2, W/2)

        d1 = self.up1(d2_out)                                     # (B, C, H, W)
        d1_out = self.dec_conv1(torch.cat([d1, f1], dim=1))      # (B, C, H, W)

        logits = self.final_head(d1_out)                         # (B, 1, H, W)
        return logits
