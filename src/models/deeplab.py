"""
DeepLabV3 multi-scale segmentation baseline for image tamper localization.
Leverages ResNet-50 backbone with Atrous Spatial Pyramid Pooling (ASPP)
to capture manipulation context across multiple dilation rates (r=1, 6, 12, 18).
"""
import torch
import torch.nn as nn
import torchvision.models.segmentation as seg_models

from src.models.base import BaseForensicModel
from src.utils.logger import get_logger

logger = get_logger("deeplab_forensic")


class DeepLabV3Forensic(BaseForensicModel):
    """DeepLabV3 with ResNet-50 backbone adapted for binary tamper localization.

    Args:
        pretrained_backbone: Whether to initialize with official ImageNet/COCO weights.
        freeze_backbone: Whether to freeze initial encoder stages for transfer learning.
    """

    def __init__(
        self,
        pretrained_backbone: bool = False,
        freeze_backbone: bool = False,
    ):
        super().__init__()
        self._pretrained = pretrained_backbone

        weights = (
            seg_models.DeepLabV3_ResNet50_Weights.DEFAULT
            if pretrained_backbone
            else None
        )

        # Instantiate official DeepLabV3 architecture from torchvision
        self.model = seg_models.deeplabv3_resnet50(
            weights=weights,
            weights_backbone=None,
        )

        # Replace 21-class PASCAL VOC head with single-channel forensic localization head
        # The DeepLabHead has structure: Conv2d(2048, 256), ..., Conv2d(256, num_classes, kernel_size=1)
        in_features = self.model.classifier[4].in_channels
        self.model.classifier[4] = nn.Conv2d(in_features, 1, kernel_size=1)

        # Replace auxiliary classifier head if present
        if self.model.aux_classifier is not None:
            aux_in = self.model.aux_classifier[4].in_channels
            self.model.aux_classifier[4] = nn.Conv2d(aux_in, 1, kernel_size=1)

        if freeze_backbone and pretrained_backbone:
            logger.info("Freezing DeepLabV3 ResNet-50 backbone parameters.")
            for param in self.model.backbone.parameters():
                param.requires_grad = False

    @property
    def architecture_name(self) -> str:
        weight_status = "Pretrained-COCO" if self._pretrained else "Random-Init"
        return f"DeepLabV3-ResNet50 ({weight_status})"

    @property
    def model_family(self) -> str:
        return "deeplab"

    @property
    def is_official_implementation(self) -> bool:
        return True

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Forward pass returning raw logits of shape (B, 1, H, W)."""
        if self.training and x.shape[0] == 1:
            # Prevent BatchNorm crash on (1, C, 1, 1) in ASPPPooling when batch_size == 1
            for m in self.model.modules():
                if isinstance(m, nn.BatchNorm2d):
                    m.eval()
            output = self.model(x)
            for m in self.model.modules():
                if isinstance(m, nn.BatchNorm2d):
                    m.train()
        else:
            output = self.model(x)
        logits = output["out"]
        return logits
