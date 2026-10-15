"""
Evaluation Service: Loads research evaluation data from ground-truth validation/test runs,
calculates confusion matrices, and exports CSV/JSON reports.
"""
import csv
import io
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.utils.logger import get_logger
from src.web.config import EXP7_ERROR_ANALYSIS_PATH, VAL_SPLIT_PATH
from src.web.schemas import (
    ResearchEvaluationResponse,
    ResearchSampleResultSchema,
)

logger = get_logger("evaluation_service")


class EvaluationService:
    """Provides access to research evaluation benchmarks against verified ground truth."""

    @staticmethod
    def get_evaluation_data(split: str = "val") -> Optional[ResearchEvaluationResponse]:
        """Loads verified evaluation metrics from completed experiment logs."""
        if not EXP7_ERROR_ANALYSIS_PATH.exists():
            logger.warning(f"Error analysis file not found at: {EXP7_ERROR_ANALYSIS_PATH}")
            return None

        try:
            with open(EXP7_ERROR_ANALYSIS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)

            samples_list: List[ResearchSampleResultSchema] = []
            for s in data.get("samples", []):
                metrics = s.get("metrics", {})
                pixels = s.get("pixel_counts", {})
                samples_list.append(
                    ResearchSampleResultSchema(
                        sample_id=s["sample_id"],
                        manipulation_type=s["manipulation_type"],
                        class_label=s["class_label"],
                        dice=round(float(metrics.get("dice", 0.0)), 4),
                        iou=round(float(metrics.get("iou", 0.0)), 4),
                        precision=round(float(metrics.get("precision", 0.0)), 4),
                        recall=round(float(metrics.get("recall", 0.0)), 4),
                        f1=round(float(metrics.get("f1", 0.0)), 4),
                        specificity=round(float(metrics.get("specificity", 0.0)), 4),
                        tp_pixels=pixels.get("tp_pixels", 0),
                        fp_pixels=pixels.get("fp_pixels", 0),
                        fn_pixels=pixels.get("fn_pixels", 0),
                        tn_pixels=pixels.get("tn_pixels", 0),
                        has_tamper=s.get("spatial_analysis", {}).get("has_tamper", False),
                    )
                )

            agg_counts = data.get("aggregate_pixel_counts", {})
            total_tp = agg_counts.get("tp", 0)
            total_fp = agg_counts.get("fp", 0)
            total_fn = agg_counts.get("fn", 0)
            total_tn = agg_counts.get("tn", 0)

            overall_prec = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0.0
            overall_rec = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0.0
            overall_f1 = (
                2 * overall_prec * overall_rec / (overall_prec + overall_rec)
                if (overall_prec + overall_rec) > 0
                else 0.0
            )

            aggregate_metrics = {
                "overall_pixel_accuracy": agg_counts.get("overall_pixel_accuracy", 0.0),
                "aggregate_precision": round(overall_prec, 4),
                "aggregate_recall": round(overall_rec, 4),
                "aggregate_f1": round(overall_f1, 4),
                "total_tp_pixels": total_tp,
                "total_fp_pixels": total_fp,
                "total_fn_pixels": total_fn,
                "total_tn_pixels": total_tn,
            }

            return ResearchEvaluationResponse(
                model_name=data.get("model_name", "mvss_net"),
                split=data.get("split", split),
                threshold=data.get("threshold", 0.9998),
                total_samples=data.get("total_samples", len(samples_list)),
                aggregate_metrics=aggregate_metrics,
                per_manipulation_breakdown=data.get("per_manipulation_breakdown", {}),
                samples=samples_list,
            )
        except Exception as e:
            logger.error(f"Error parsing evaluation data: {e}")
            return None

    @staticmethod
    def export_evaluation_csv(split: str = "val") -> str:
        """Exports the per-sample evaluation metrics into a CSV string."""
        eval_data = EvaluationService.get_evaluation_data(split=split)
        if not eval_data:
            return "sample_id,manipulation_type,class_label,dice,iou,precision,recall,f1,specificity\n"

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "sample_id",
            "manipulation_type",
            "class_label",
            "dice",
            "iou",
            "precision",
            "recall",
            "f1",
            "specificity",
            "tp_pixels",
            "fp_pixels",
            "fn_pixels",
            "tn_pixels",
        ])

        for s in eval_data.samples:
            writer.writerow([
                s.sample_id,
                s.manipulation_type,
                s.class_label,
                s.dice,
                s.iou,
                s.precision,
                s.recall,
                s.f1,
                s.specificity,
                s.tp_pixels,
                s.fp_pixels,
                s.fn_pixels,
                s.tn_pixels,
            ])

        return output.getvalue()
