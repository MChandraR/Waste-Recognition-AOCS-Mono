import numpy as np
from typing import List, Tuple


def accuracy_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Menghitung akurasi: (Jumlah Prediksi Benar / Total Data) × 100%"""
    if len(y_true) == 0:
        return 0.0
    correct = np.sum(y_true == y_pred)
    return float((correct / len(y_true)) * 100.0)


def error_rate(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Menghitung error rate: (Jumlah Prediksi Salah / Total Data) × 100%"""
    if len(y_true) == 0:
        return 0.0
    incorrect = np.sum(y_true != y_pred)
    return float((incorrect / len(y_true)) * 100.0)


def precision_recall_f1(
    y_true: np.ndarray, y_pred: np.ndarray, num_classes: int = 6
) -> dict:
    """Menghitung precision, recall, f1-score per kelas dan rata-rata.

    Args:
        y_true: array of true labels (0 to num_classes-1)
        y_pred: array of predicted labels (0 to num_classes-1)
        num_classes: jumlah kelas (default 6)

    Returns:
        dict dengan keys:
        - accuracy: akurasi persen
        - error_rate: error rate persen
        - precision: dict {class_id: precision, 'avg': precision_avg}
        - recall: dict {class_id: recall, 'avg': recall_avg}
        - f1_score: dict {class_id: f1, 'avg': f1_avg}
    """
    labels = np.arange(num_classes)

    tp = np.zeros(num_classes, dtype=int)
    fp = np.zeros(num_classes, dtype=int)
    fn = np.zeros(num_classes, dtype=int)

    for cls in labels:
        tp[cls] = np.sum((y_true == cls) & (y_pred == cls))
        fp[cls] = np.sum((y_true != cls) & (y_pred == cls))
        fn[cls] = np.sum((y_true == cls) & (y_pred != cls))

    precision = np.where((tp + fp) > 0, tp / (tp + fp), 0.0)
    recall = np.where((tp + fn) > 0, tp / (tp + fn), 0.0)
    f1 = np.where((precision + recall) > 0, 2 * (precision * recall) / (precision + recall), 0.0)

    precision_avg = float(np.mean(precision)) if num_classes > 0 else 0.0
    recall_avg = float(np.mean(recall)) if num_classes > 0 else 0.0
    f1_avg = float(np.mean(f1)) if num_classes > 0 else 0.0

    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "error_rate": error_rate(y_true, y_pred),
        "precision": {str(int(cls)): float(p) for cls, p in enumerate(precision)},
        "precision_avg": precision_avg,
        "recall": {str(int(cls)): float(r) for cls, r in enumerate(recall)},
        "recall_avg": recall_avg,
        "f1_score": {str(int(cls)): float(f) for cls, f in enumerate(f1)},
        "f1_score_avg": f1_avg,
    }