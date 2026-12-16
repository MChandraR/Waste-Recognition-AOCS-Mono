import json
import csv
import os
from typing import Dict, Any
import numpy as np

from .metrics import accuracy_score, precision_recall_f1
from .confusion_matrix import confusion_matrix_6x6


def export_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    export_dir: str,
    filename: str = "metrics",
) -> dict:
    """Export metrik evaluasi ke file JSON, CSV, dan summary text.

    Args:
        y_true: array of true labels
        y_pred: array of predicted labels
        export_dir: directory untuk menampung file hasil export
        filename: nama file dasar (tanpa ekstensi)

    Returns:
        dict dengan path file yang dibuat
    """
    metrics = precision_recall_f1(y_true, y_pred)

    os.makedirs(export_dir, exist_ok=True)

    json_path = os.path.join(export_dir, f"{filename}.json")
    with open(json_path, "w") as f:
        json.dump(metrics, f, indent=2)

    csv_path = os.path.join(export_dir, f"{filename}.csv")
    with open(csv_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["metric", "value"])
        for key, value in metrics.items():
            if isinstance(value, dict):
                for k, v in value.items():
                    writer.writerow([f"{key}.{k}", v])
            else:
                writer.writerow([key, value])

    summary_path = os.path.join(export_dir, f"{filename}_summary.txt")
    with open(summary_path, "w") as f:
        f.write("=== Metrics Evaluation Summary ===\n")
        f.write(f"Total samples: {len(y_true)}\n")
        f.write(f"Accuracy: {metrics['accuracy']:.2f}%\n")
        f.write(f"Error Rate: {metrics['error_rate']:.2f}%\n")
        f.write(f"F1-Score Average: {metrics['f1_score_avg']:.2f}%\n")
        f.write("\nPer-class detail:\n")
        for cls in range(6):
            f.write(
                f"  Class {cls}: Precision={metrics['precision'][str(cls)]:.2f}, "
                f"Recall={metrics['recall'][str(cls)]:.2f}, "
                f"F1={metrics['f1_score'][str(cls)]:.2f}\n"
            )

    return {
        "json_path": json_path,
        "csv_path": csv_path,
        "summary_path": summary_path,
    }