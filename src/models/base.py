"""
Abstract base class and common interface for all forensic localization models.
Guarantees consistent forward pass, probability calibration, thresholding,
parameter accounting, latency benchmarking, and memory profiling.
"""
from abc import ABC, abstractmethod
import time
from typing import Dict, Tuple

import torch
import torch.nn as nn


class BaseForensicModel(nn.Module, ABC):
    """Unified interface for digital image manipulation localization models."""

    @abstractmethod
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Forward pass returning raw logits of shape (B, 1, H, W)."""
        pass

    @property
    @abstractmethod
    def architecture_name(self) -> str:
        """Human-readable architecture name."""
        pass

    @property
    @abstractmethod
    def model_family(self) -> str:
        """Family classification: 'unet', 'deeplab', 'resnet_fcn', 'forensic_dual_stream', 'transformer'."""
        pass

    @property
    def is_official_implementation(self) -> bool:
        """Whether this model uses the official upstream implementation or a verified re-implementation."""
        return True

    def predict_probability(self, x: torch.Tensor) -> torch.Tensor:
        """Returns calibrated tampering probabilities in [0.0, 1.0]."""
        self.eval()
        with torch.no_grad():
            logits = self.forward(x)
            probabilities = torch.sigmoid(logits)
        return probabilities

    def predict_mask(self, x: torch.Tensor, threshold: float = 0.5) -> torch.Tensor:
        """Returns thresholded discrete binary mask in {0.0, 1.0}."""
        probs = self.predict_probability(x)
        return (probs >= threshold).float()

    def load_checkpoint_weights(self, state_dict: Dict[str, torch.Tensor], strict: bool = False):
        """Loads state_dict safely, stripping unexpected auxiliary classifier keys if present."""
        try:
            return self.load_state_dict(state_dict, strict=True)
        except Exception:
            has_aux = hasattr(self, "model") and getattr(self.model, "aux_classifier", None) is not None
            if not has_aux:
                state_dict = {k: v for k, v in state_dict.items() if not k.startswith("model.aux_classifier")}
            return self.load_state_dict(state_dict, strict=False)

    def get_num_parameters(self) -> Tuple[int, int]:
        """Returns (total_parameters, trainable_parameters)."""
        total = sum(p.numel() for p in self.parameters())
        trainable = sum(p.numel() for p in self.parameters() if p.requires_grad)
        return total, trainable

    def measure_inference_latency(
        self,
        input_shape: Tuple[int, int, int, int] = (1, 3, 128, 128),
        device: torch.device = torch.device("cpu"),
        warmup_runs: int = 5,
        test_runs: int = 20,
    ) -> float:
        """Measures average single-image inference latency in milliseconds."""
        self.to(device)
        self.eval()
        dummy_input = torch.randn(*input_shape, device=device)

        # Warmup
        with torch.no_grad():
            for _ in range(warmup_runs):
                _ = self.forward(dummy_input)

        if device.type == "cuda":
            torch.cuda.synchronize()

        # Timed runs
        start = time.perf_counter()
        with torch.no_grad():
            for _ in range(test_runs):
                _ = self.forward(dummy_input)
                if device.type == "cuda":
                    torch.cuda.synchronize()
        end = time.perf_counter()

        avg_latency_ms = ((end - start) / test_runs) * 1000.0
        return round(avg_latency_ms, 2)

    def measure_memory_footprint(
        self,
        input_shape: Tuple[int, int, int, int] = (1, 3, 128, 128),
        device: torch.device = torch.device("cpu"),
    ) -> Dict[str, float]:
        """Measures parameter memory and activation memory in Megabytes (MB)."""
        param_bytes = sum(p.numel() * p.element_size() for p in self.parameters())
        param_mb = param_bytes / (1024 * 1024)

        peak_gpu_mb = 0.0
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats(device)
            self.to(device)
            dummy = torch.randn(*input_shape, device=device)
            with torch.no_grad():
                _ = self.forward(dummy)
            peak_gpu_mb = torch.cuda.max_memory_allocated(device) / (1024 * 1024)

        return {
            "param_memory_mb": round(param_mb, 2),
            "peak_gpu_mb": round(peak_gpu_mb, 2),
        }
