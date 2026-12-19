import os
import shutil
from datetime import datetime, timezone


def is_s3_enabled() -> bool:
    """Check whether S3 storage mode is enabled via ENABLE_S3 env var."""
    return os.getenv("ENABLE_S3", "false").strip().lower() in ("1", "true", "yes", "on")


def get_storage_mode() -> str:
    """Return 's3' if ENABLE_S3 is true, otherwise 'local'."""
    return "s3" if is_s3_enabled() else "local"


def reset_local_storage(base_dir: str = ".") -> dict:
    """Archive local models/ and datasets/ to archived/{timestamp}/ and copy base_model/ to models/."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    archive_root = os.path.join(base_dir, "archived", timestamp)
    moved = []

    for folder in ("models", "datasets"):
        src = os.path.join(base_dir, folder)
        if os.path.exists(src):
            dst = os.path.join(archive_root, folder)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.move(src, dst)
            moved.append(folder)

    base_model_dir = os.path.join(base_dir, "base_model")
    models_dir = os.path.join(base_dir, "models")
    restored = False
    if os.path.exists(base_model_dir):
        shutil.copytree(base_model_dir, models_dir, dirs_exist_ok=True)
        restored = True
    else:
        os.makedirs(models_dir, exist_ok=True)

    return {
        "mode": "local",
        "timestamp": timestamp,
        "archived_folders": moved,
        "base_model_restored": restored,
    }
