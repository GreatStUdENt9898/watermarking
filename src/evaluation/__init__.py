"""
Evaluation package for pixel-level forensics.
"""
from src.evaluation.error_analysis import ForensicErrorAnalyzer, create_error_map
from src.evaluation.metrics import MetricTracker, compute_pixel_metrics

__all__ = ["compute_pixel_metrics", "MetricTracker", "ForensicErrorAnalyzer", "create_error_map"]

