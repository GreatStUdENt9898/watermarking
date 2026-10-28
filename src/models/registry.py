"""
Model Registry for forensic localization architectures.
Centralizes instantiation, architecture metadata, licensing terms,
and implementation provenance across all competing model families.
"""
from typing import Any, Callable, Dict, List, Optional, Type

from src.models.base import BaseForensicModel
from src.models.deeplab import DeepLabV3Forensic
from src.models.deeplab_plus import DeepLabV3PlusForensic
from src.models.mvss_net import MVSSNetReimplementation
from src.models.resnet_fcn import ResNetFCNForensic
from src.models.rfb import BasicRFB, RFBNetForensic
from src.models.transformer_seg import TransForensicsNet
from src.models.unet import UNet
from src.utils.logger import get_logger

logger = get_logger("model_registry")


class ModelRegistry:
    """Registry maintaining metadata and constructors for all forensic architectures."""

    _REGISTRY: Dict[str, Dict[str, Any]] = {}

    @classmethod
    def register(
        cls,
        name: str,
        model_cls: Type[BaseForensicModel],
        family: str,
        is_official: bool,
        provenance_notes: str,
        default_kwargs: Optional[Dict] = None,
        is_baseline: bool = False,
    ):
        """Registers a model class with comprehensive metadata."""
        cls._REGISTRY[name.lower()] = {
            "name": name.lower(),
            "class": model_cls,
            "family": family,
            "is_official": is_official,
            "is_baseline": is_baseline,
            "provenance_notes": provenance_notes,
            "default_kwargs": default_kwargs or {},
        }

    @classmethod
    def create(cls, name: str, **kwargs) -> BaseForensicModel:
        """Instantiates a registered model with merged kwargs."""
        name_key = name.lower()
        if name_key not in cls._REGISTRY:
            available = list(cls._REGISTRY.keys())
            raise ValueError(f"Model '{name}' not found in registry. Available models: {available}")

        entry = cls._REGISTRY[name_key]
        merged_kwargs = {**entry["default_kwargs"], **kwargs}
        model = entry["class"](**merged_kwargs)
        return model

    @classmethod
    def get_baseline_name(cls) -> str:
        """Returns the model key designated as the project baseline."""
        for name, entry in cls._REGISTRY.items():
            if entry.get("is_baseline", False):
                return name
        return "unet"

    @classmethod
    def create_baseline(cls, **kwargs) -> BaseForensicModel:
        """Instantiates the designated baseline segmentation model."""
        return cls.create(cls.get_baseline_name(), **kwargs)

    @classmethod
    def list_models(cls) -> List[Dict[str, Any]]:
        """Returns metadata for all registered forensic models."""
        result = []
        for name, entry in cls._REGISTRY.items():
            result.append({
                "model_key": name,
                "family": entry["family"],
                "is_official": entry["is_official"],
                "is_baseline": entry.get("is_baseline", False),
                "provenance_notes": entry["provenance_notes"],
            })
        return result

    @classmethod
    def is_registered(cls, name: str) -> bool:
        """Returns True if the given model name is registered."""
        return name.lower() in cls._REGISTRY

    @classmethod
    def get_entry(cls, name: str) -> Dict[str, Any]:
        """Returns raw registry entry for a model."""
        return cls._REGISTRY[name.lower()]


# --- DEFAULT REGISTRATIONS ---
ModelRegistry.register(
    name="unet",
    model_cls=UNet,
    family="unet",
    is_official=True,
    is_baseline=True,
    provenance_notes="Official baseline architecture (Ronneberger et al., 2015) implemented for forensics.",
    default_kwargs={"init_features": 32, "dropout_prob": 0.1},
)

ModelRegistry.register(
    name="baseline",
    model_cls=UNet,
    family="unet",
    is_official=True,
    is_baseline=True,
    provenance_notes="Alias for U-Net baseline architecture (Ronneberger et al., 2015).",
    default_kwargs={"init_features": 32, "dropout_prob": 0.1},
)

ModelRegistry.register(
    name="deeplab",
    model_cls=DeepLabV3Forensic,
    family="deeplab",
    is_official=True,
    provenance_notes="Official torchvision DeepLabV3-ResNet50 with Atrous Spatial Pyramid Pooling (ASPP).",
    default_kwargs={"pretrained_backbone": False},
)

ModelRegistry.register(
    name="deeplabv3plus",
    model_cls=DeepLabV3PlusForensic,
    family="deeplabv3plus",
    is_official=False,
    provenance_notes="DeepLabV3+ (Chen et al., ECCV 2018) with ResNet-50 backbone, ASPP, and low-level skip connection decoder.",
    default_kwargs={"pretrained_backbone": False},
)

ModelRegistry.register(
    name="deeplab_plus",
    model_cls=DeepLabV3PlusForensic,
    family="deeplabv3plus",
    is_official=False,
    provenance_notes="Alias for DeepLabV3+ with ResNet-50 backbone and low-level skip connection decoder.",
    default_kwargs={"pretrained_backbone": False},
)

ModelRegistry.register(
    name="resnet_fcn",
    model_cls=ResNetFCNForensic,
    family="resnet_fcn",
    is_official=True,
    provenance_notes="Official torchvision FCN with ResNet-50 backbone.",
    default_kwargs={"pretrained_backbone": False},
)

ModelRegistry.register(
    name="mvss_net",
    model_cls=MVSSNetReimplementation,
    family="forensic_dual_stream",
    is_official=False,
    provenance_notes="Clean PyTorch re-implementation of the MVSS-Net (Chen et al., ICCV 2021) dual-stream BayarConv+RGB architecture.",
    default_kwargs={"base_channels": 32},
)

ModelRegistry.register(
    name="transformer",
    model_cls=TransForensicsNet,
    family="transformer",
    is_official=False,
    provenance_notes="Self-contained PyTorch implementation of the hierarchical Vision Transformer (SegFormer paradigm, Xie et al., NeurIPS 2021).",
    default_kwargs={"embed_dims": (32, 64, 128), "dropout": 0.1},
)

ModelRegistry.register(
    name="rfb_net",
    model_cls=RFBNetForensic,
    family="rfb_net",
    is_official=False,
    provenance_notes="Receptive Field Block Network (Liu et al., ECCV 2018) with multi-branch atrous convolutions (rates 1, 3, 5) and Bayar noise constraint.",
    default_kwargs={"base_channels": 32},
)

ModelRegistry.register(
    name="rfbnet",
    model_cls=RFBNetForensic,
    family="rfb_net",
    is_official=False,
    provenance_notes="Alias for Receptive Field Block Network (RFBNet).",
    default_kwargs={"base_channels": 32},
)
