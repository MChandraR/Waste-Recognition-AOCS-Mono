import numpy as np
from typing import List, Optional

CLASS_NAMES = ["plastic", "paper", "glass", "metal", "cardboard", "trash"]


def confusion_matrix_6x6(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    labels: Optional[List[str]] = None,
) -> np.ndarray:
    """Menghitung Confusion Matrix 6×6 untuk 6 kelas sampah.

    Args:
        y_true: array of true labels (integer 0-5)
        y_pred: array of predicted labels (integer 0-5)
        labels: list of class names optional (default: CLASS_NAMES)

    Returns:
        np.ndarray shape (6, 6) where matrix[i, j] = count of true label i predicted as j
    """
    if labels is None:
        labels = CLASS_NAMES

    if len(labels) != 6:
        raise ValueError("labels must contain exactly 6 class names")

    matrix = np.zeros((6, 6), dtype=int)
    label_to_idx = {name: i for i, name in enumerate(labels)}

    for true_label, pred_label in zip(y_true, y_pred):
        if true_label in label_to_idx and pred_label in label_to_idx:
            ti = label_to_idx[true_label]
            pi = label_to_idx[pred_label]
            matrix[ti, pi] += 1

    return matrix