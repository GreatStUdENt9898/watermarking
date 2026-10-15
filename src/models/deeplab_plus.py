"""
DeepLabV3+ (Encoder-Decoder with Atrous Separable Convolution) Forensic Architecture.
Reference: Chen et al., "Encoder-Decoder with Atrous Separable Convolution for Semantic
Image Segmentation", ECCV 2018.

Architectural Difference vs Standard DeepLabV3:
- DeepLabV3 (Chen et al., 2017) pools high-level features from the backbone using ASPP
  (Atrous Spatial Pyramid Pooling) and directly upsamples by 8x or 16x. While capturing
  multi-scale semantic context, it lacks low-level boundary refinement.
- DeepLabV3+ (Chen et al., 2018) adds a dedicated decoder module:
  1. Low-level features from ResNet-50 layer1 (stride 4, 256 channels) are projected
     to 48 channels using a 1x1 convolution.
  2. ASPP features from layer4 (stride 8, 2048 channels) are upsampled by 2x to stride 4.
  3. The projected low-level features and upsampled ASPP features are concatenated (304 channels)
     and refined through two 3x3 convolution blocks.
  4. The final 1x1 classification head outputs single-channel logits, which are bilinearly
     interpolated to the full input resolution (H, W).
  This skip-connection decoder is critical for digital image forensics because tampering
  traces (copy-move boundaries, splicing seams) are localized high-frequency edge artifacts.
"""
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision.models as models

from src.models.base import BaseForensicModel
from src.utils.logger import get_logger

logger = get_logger("deeplabv3plus_forensic")


class ASPPConv(nn.Sequential):
    """Atrous Convolution -> BatchNorm -> ReLU."""

    def __init__(self, in_channels: int, out_channels: int, dilation: int):
        modules = [
            nn.Conv2d(
                in_channels,
                out_channels,
                kernel_size=3,
                padding=dilation,
                dilation=dilation,
                bias=False,
            ),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
        ]
        super().__init__(*modules)


class ASPPPooling(nn.Module):
    """Global Average Pooling -> 1x1 Conv -> BatchNorm -> ReLU -> Bilinear Upsample."""

    def __init__(self, in_channels: int, out_channels: int):
        super().__init__()
        self.gap = nn.AdaptiveAvgPool2d(1)
        self.conv = nn.Conv2d(in_channels, out_channels, kernel_size=1, bias=False)
        self.bn = nn.BatchNorm2d(out_channels)
        self.relu = nn.ReLU(inplace=True)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        size = x.shape[-2:]
        out = self.gap(x)
        out = self.conv(out)
        if self.training and out.shape[0] == 1:
            out = self.relu(out)
        else:
            out = self.relu(self.bn(out))
        return F.interpolate(out, size=size, mode="bilinear", align_corners=False)


class ASPP(nn.Module):
    """Atrous Spatial Pyramid Pooling module capturing multi-scale context."""

    def __init__(
        self,
        in_channels: int,
        out_channels: int = 256,
        atrous_rates: Tuple[int, int, int] = (6, 12, 18),
    ):
        super().__init__()
        modules = [
            nn.Sequential(
                nn.Conv2d(in_channels, out_channels, kernel_size=1, bias=False),
                nn.BatchNorm2d(out_channels),
                nn.ReLU(inplace=True),
            )
        ]

        for rate in atrous_rates:
            modules.append(ASPPConv(in_channels, out_channels, dilation=rate))

        modules.append(ASPPPooling(in_channels, out_channels))

        self.convs = nn.ModuleList(modules)
        self.project = nn.Sequential(
            nn.Conv2d(len(modules) * out_channels, out_channels, kernel_size=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.Dropout(0.1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        res = [conv(x) for conv in self.convs]
        res = torch.cat(res, dim=1)
        return self.project(res)


class DeepLabV3PlusDecoder(nn.Module):
    """Fuses low-level spatial features from encoder layer1 with upsampled ASPP features."""

    def __init__(
        self,
        low_level_channels: int = 256,
        aspp_channels: int = 256,
        low_level_projected: int = 48,
        out_channels: int = 1,
    ):
        super().__init__()
        # Reduce low-level channels to prevent dominating ASPP features
        self.project_low = nn.Sequential(
            nn.Conv2d(low_level_channels, low_level_projected, kernel_size=1, bias=False),
            nn.BatchNorm2d(low_level_projected),
            nn.ReLU(inplace=True),
        )

        concat_channels = low_level_projected + aspp_channels  # 48 + 256 = 304

        self.refinement = nn.Sequential(
            nn.Conv2d(concat_channels, 256, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.Dropout(0.1),
            nn.Conv2d(256, 256, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.Dropout(0.1),
            nn.Conv2d(256, out_channels, kernel_size=1),
        )

    def forward(self, aspp_features: torch.Tensor, low_level_features: torch.Tensor) -> torch.Tensor:
        low = self.project_low(low_level_features)
        aspp_up = F.interpolate(
            aspp_features, size=low.shape[-2:], mode="bilinear", align_corners=False
        )
        x = torch.cat([aspp_up, low], dim=1)
        logits = self.refinement(x)
        return logits


class DeepLabV3PlusForensic(BaseForensicModel):
    """DeepLabV3+ with ResNet-50 backbone adapted for digital image tamper localization.

    Args:
        in_channels: Input image channels (default: 3 for RGB).
        out_channels: Output channels (default: 1 for binary tampering logits).
        pretrained_backbone: Whether to initialize ResNet-50 with pretrained weights if available.
        freeze_backbone: Whether to freeze backbone weights for encoder transfer learning.
        atrous_rates: Dilation rates for ASPP parallel atrous convolutions.
    """

    def __init__(
        self,
        in_channels: int = 3,
        out_channels: int = 1,
        pretrained_backbone: bool = False,
        freeze_backbone: bool = False,
        atrous_rates: Tuple[int, int, int] = (6, 12, 18),
    ):
        super().__init__()
        self._pretrained = pretrained_backbone

        weights = models.ResNet50_Weights.DEFAULT if pretrained_backbone else None

        # Build ResNet-50 with atrous dilations in layer3 and layer4 (stride 8 output)
        resnet = models.resnet50(
            weights=weights,
            replace_stride_with_dilation=[False, True, True],
        )

        # Handle non-3 channel input if needed
        if in_channels != 3:
            resnet.conv1 = nn.Conv2d(
                in_channels, 64, kernel_size=7, stride=2, padding=3, bias=False
            )

        # Stage 0: stem
        self.conv1 = resnet.conv1
        self.bn1 = resnet.bn1
        self.relu = resnet.relu
        self.maxpool = resnet.maxpool

        # Stage 1: Low-level features (stride 4, 256 channels)
        self.layer1 = resnet.layer1

        # Stages 2-4: Deep feature encoding (stride 8, 2048 channels)
        self.layer2 = resnet.layer2
        self.layer3 = resnet.layer3
        self.layer4 = resnet.layer4

        # ASPP module on high-level features
        self.aspp = ASPP(
            in_channels=2048,
            out_channels=256,
            atrous_rates=atrous_rates,
        )

        # Decoder fusing low-level features and ASPP output
        self.decoder = DeepLabV3PlusDecoder(
            low_level_channels=256,
            aspp_channels=256,
            low_level_projected=48,
            out_channels=out_channels,
        )

        if freeze_backbone and pretrained_backbone:
            logger.info("Freezing DeepLabV3+ ResNet-50 backbone layers.")
            for param in [
                *self.conv1.parameters(),
                *self.bn1.parameters(),
                *self.layer1.parameters(),
                *self.layer2.parameters(),
                *self.layer3.parameters(),
                *self.layer4.parameters(),
            ]:
                param.requires_grad = False

    @property
    def architecture_name(self) -> str:
        weight_status = "Pretrained-ImageNet" if self._pretrained else "Random-Init"
        return f"DeepLabV3Plus-ResNet50 ({weight_status})"

    @property
    def model_family(self) -> str:
        return "deeplabv3plus"

    @property
    def is_official_implementation(self) -> bool:
        return False  # Pure PyTorch re-implementation of the ECCV 2018 architecture using TorchVision ResNet backbone

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Forward pass returning single-channel tampering logits matching input shape.

        Args:
            x: RGB image tensor of shape (B, 3, H, W).

        Returns:
            Logits tensor of shape (B, 1, H, W).
        """
        input_size = x.shape[-2:]

        # Stem
        h = self.conv1(x)
        h = self.bn1(h)
        h = self.relu(h)
        h = self.maxpool(h)

        # Low-level features (stride 4)
        low_level = self.layer1(h)

        # High-level features (stride 8)
        h = self.layer2(low_level)
        h = self.layer3(h)
        high_level = self.layer4(h)

        # ASPP
        aspp_features = self.aspp(high_level)

        # Decoder
        decoder_logits = self.decoder(aspp_features, low_level)

        # Bilinear interpolation to exact input resolution
        logits = F.interpolate(
            decoder_logits, size=input_size, mode="bilinear", align_corners=False
        )
        return logits
