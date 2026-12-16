from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import numpy as np

from app.evaluation.metrics import accuracy_score, error_rate, precision_recall_f1
from app.evaluation.confusion_matrix import confusion_matrix_6x6
from app.evaluation.exporter import export_metrics

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


class MetricsRequest(BaseModel):
    y_true: list
    y_pred: list


@router.post("/metrics")
def calculate_metrics(request: MetricsRequest):
    """Endpoint untuk menghitung metrik evaluasi klasifikasi.

    Accepts:
        - y_true: list of ground truth labels (integers 0-5)
        - y_pred: list of predicted labels (integers 0-5)

    Returns:
        - accuracy: akurasi persen
        - error_rate: error rate persen
        - confusion_matrix: 6x6 matrix
        - precision_recall_f1: dict dengan precision, recall, f1 per kelas dan rata-rata
    """
    try:
        y_true = np.array(request.y_true, dtype=int)
        y_pred = np.array(request.y_pred, dtype=int)

        if len(y_true) != len(y_pred):
            raise HTTPException(status_code=400, detail="y_true and y_pred must have the same length")

        if len(y_true) == 0:
            raise HTTPException(status_code=400, detail="Input arrays cannot be empty")

        acc = accuracy_score(y_true, y_pred)
        err = error_rate(y_true, y_pred)
        cm = confusion_matrix_6x6(y_true, y_pred)
        metrics = precision_recall_f1(y_true, y_pred)

        export_dir = "./evaluation_exports"
        export_result = export_metrics(y_true, y_pred, export_dir=export_dir, filename="run")

        return {
            "accuracy": acc,
            "error_rate": err,
            "confusion_matrix": cm.tolist(),
            "precision_recall_f1": metrics,
            "export": {
                "json_path": export_result["json_path"],
                "csv_path": export_result["csv_path"],
                "summary_path": export_result["summary_path"],
            },
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/")
def root():
    return {"message": "Evaluation API is running", "version": "1.0.0"}