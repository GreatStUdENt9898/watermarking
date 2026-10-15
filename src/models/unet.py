"""
U-Net architecture for digital image tamper localization.
Implements a symmetric convolutional encoder-decoder with skip connections,
returning pixel-level tampering logits and calibrated probability maps.
"""
from typing import Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F


class DoubleConv(nn.Module):
    """(Conv2D -> BatchNorm -> ReLU) * 2 block with optional dropout."""

    def __init__(self, in_channels: int, out_channels: int, dropout_prob: float = 0.0):
        super().__init__()
        layers = [
            nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
        ]
        if dropout_prob > 0.0:
            layers.append(nn.Dropout2d(p=dropout_prob))

        self.block = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.block(x)


class DownBlock(nn.Module):
    """Downscaling block using MaxPool2D followed by DoubleConv."""

    def __init__(self, in_channels: int, out_channels: int, dropout_prob: float = 0.0):
        super().__init__()
        self.pool = nn.MaxPool2d(kernel_size=2, stride=2)
        self.conv = DoubleConv(in_channels, out_channels, dropout_prob=dropout_prob)

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        pooled = self.pool(x)
        out = self.conv(pooled)
        return pooled, out


class UpBlock(nn.Module):
    """Upscaling block using ConvTranspose2D followed by skip concatenation and DoubleConv."""

    def __init__(self, in_channels: int, out_channels: int, bilinear: bool = False):
        super().__init__()
        if bilinear:
            self.up = nn.Upsample(scale_factor=2, mode="bilinear", align_corners=True)
            self.conv = DoubleConv(in_channels, out_channels, dropout_prob=0.0)
        else:
            self.up = nn.ConvTranspose2d(
                in_channels, in_channels // 2, kernel_size=2, stride=2
            )
            self.conv = DoubleConv(in_channels, out_channels, dropout_prob=0.0)

    def forward(self, x1: torch.Tensor, x2: torch.Tensor) -> torch.Tensor:
        """
        x1: Tensor from decoder (deeper path) to be upsampled.
        x2: Tensor from encoder (skip connection) to be concatenated.
        """
        x1 = self.up(x1)

        # Handle potential padding differences due to odd dimensions
        diff_y = x2.size()[2] - x1.size()[2]
        diff_x = x2.size()[3] - x1.size()[3]

        if diff_x > 0 or diff_y > 0:
            x1 = F.pad(
                x1,
                [
                    diff_x // 2,
                    diff_x - diff_x // 2,
                    diff_y // 2,
                    diff_y - diff_y // 2,
                ],
            )

        # Concatenate along channel dimension
        x = torch.cat([x2, x1], dim=1)
        return self.conv(x)


from src.models.base import BaseForensicModel


class UNet(BaseForensicModel):
    """Standard U-Net segmentation network for tamper localization.

    Args:
        in_channels: Number of input image channels (default: 3 for RGB).
        out_channels: Number of output channels (default: 1 for binary tampering mask).
        init_features: Number of base filters in first encoder stage (default: 32).
        dropout_prob: Spatial dropout probability in deep layers (default: 0.1).
        bilinear: If True, uses bilinear interpolation instead of transposed convolution.
    """

    def __init__(
        self,
        in_channels: int = 3,
        out_channels: int = 1,
        init_features: int = 32,
        dropout_prob: float = 0.1,
        bilinear: bool = False,
    ):
        super().__init__()
        self.in_channels = in_channels
        self.out_channels = out_channels
        self.init_features = init_features

        features = init_features

        # Encoder path
        self.inc = DoubleConv(in_channels, features, dropout_prob=0.0)
        self.down1 = DownBlock(features, features * 2, dropout_prob=0.0)
        self.down2 = DownBlock(features * 2, features * 4, dropout_prob=0.0)
        self.down3 = DownBlock(features * 4, features * 8, dropout_prob=dropout_prob)

        # Bottleneck
        factor = 2 if bilinear else 1
        self.bottleneck_pool = nn.MaxPool2d(kernel_size=2, stride=2)
        self.bottleneck_conv = DoubleConv(
            features * 8, (features * 16) // factor, dropout_prob=dropout_prob
        )

        # Decoder path
        self.up1 = UpBlock(features * 16, (features * 8) // factor, bilinear=bilinear)
        self.up2 = UpBlock(features * 8, (features * 4) // factor, bilinear=bilinear)
        self.up3 = UpBlock(features * 4, (features * 2) // factor, bilinear=bilinear)
        self.up4 = UpBlock(features * 2, features, bilinear=bilinear)

        # Final 1x1 classification head
        self.out_conv = nn.Conv2d(features, out_channels, kernel_size=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Forward pass returning raw unnormalized logits.

        Args:
            x: RGB image tensor of shape (B, 3, H, W).

        Returns:
            Logits tensor of shape (B, 1, H, W).
        """
        # Encoder
        x1 = self.inc(x)             # (B, F, H, W)
        _, x2 = self.down1(x1)       # (B, 2F, H/2, W/2)
        _, x3 = self.down2(x2)       # (B, 4F, H/4, W/4)
        _, x4 = self.down3(x3)       # (B, 8F, H/8, W/8)

        # Bottleneck
        bn_pool = self.bottleneck_pool(x4)
        bn = self.bottleneck_conv(bn_pool)  # (B, 16F, H/16, W/16)

        # Decoder with skip connections
        d1 = self.up1(bn, x4)        # (B, 8F, H/8, W/8)
        d2 = self.up2(d1, x3)        # (B, 4F, H/4, W/4)
        d3 = self.up3(d2, x2)        # (B, 2F, H/2, W/2)
        d4 = self.up4(d3, x1)        # (B, F, H, W)

        logits = self.out_conv(d4)   # (B, 1, H, W)
        return logits

    def predict_probability(self, x: torch.Tensor) -> torch.Tensor:
        """Computes continuous tampering probabilities in [0.0, 1.0]."""
        self.eval()
        with torch.no_grad():
            logits = self.forward(x)
            probabilities = torch.sigmoid(logits)
        return probabilities

    def predict_mask(self, x: torch.Tensor, threshold: float = 0.5) -> torch.Tensor:
        """Computes discrete binary tampering mask in {0.0, 1.0}."""
        probs = self.predict_probability(x)
        binary_mask = (probs >= threshold).float()
        return binary_mask

    @property
    def architecture_name(self) -> str:
        return f"UNet-Base (InitFeatures={self.init_features})"

    @property
    def model_family(self) -> str:
        return "unet"
