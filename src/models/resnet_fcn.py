"""
ResNet-based Fully Convolutional Network (FCN) segmentation baseline.
Represents residual encoder architectures without multi-scale dilated ASPP pooling.
"""
import torch
import torch.nn as nn
import torchvision.models.segmentation as seg_models

from src.models.base import BaseForensicModel
from src.utils.logger import get_logger

logger = get_logger("resnet_fcn_forensic")


class ResNetFCNForensic(BaseForensicModel):
    """Fully Convolutional Network with ResNet-50 backbone for tamper localization.

    Args:
        pretrained_backbone: Whether to initialize with official torchvision weights.
    """

    def __init__(self, pretrained_backbone: bool = False):
        super().__init__()
        self._pretrained = pretrained_backbone

        weights = (
            seg_models.FCN_ResNet50_Weights.DEFAULT
            if pretrained_backbone
            else None
        )

        # Instantiate official FCN architecture from torchvision
        self.model = seg_models.fcn_resnet50(
            weights=weights,
            weights_backbone=None,
        )

        # Replace classification head: Conv2d(512, 1, kernel_size=1)
        in_features = self.model.classifier[4].in_channels
        self.model.classifier[4] = nn.Conv2d(in_features, 1, kernel_size=1)

        # Replace auxiliary head if present
        if self.model.aux_classifier is not None:
            aux_in = self.model.aux_classifier[4].in_channels
            self.model.aux_classifier[4] = nn.Conv2d(aux_in, 1, kernel_size=1)

    @property
    def architecture_name(self) -> str:
        weight_status = "Pretrained-COCO" if self._pretrained else "Random-Init"
        return f"ResNet50-FCN ({weight_status})"

    @property
    def model_family(self) -> str:
        return "resnet_fcn"

    @property
    def is_official_implementation(self) -> bool:
        return True

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Forward pass returning raw logits of shape (B, 1, H, W)."""
        output = self.model(x)
        logits = output["out"]
        return logits
