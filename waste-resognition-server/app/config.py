"""Centralized configuration for Waste-Recognition AOCS Federated Learning.

All FL parameters are defined here with sensible defaults and can be overridden
via environment variables in `.env`. This module is the single source of truth
for reproducibility across FedAvg Full Participation and FedAvg + AOCS experiments.
"""

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration loaded from .env / environment variables."""

    # --- FL Experiment Parameters ---
    seed: int = Field(default=42, description="Random seed untuk reproduksi eksperimen")
    num_clients: int = Field(default=5, ge=1, description="Jumlah klien (5, 10, atau 15)")
    expected_clients_m: int = Field(
        default=3, ge=1, description="Target ekspektasi jumlah klien terpilih per ronde (AOCS m)"
    )
    rounds: int = Field(default=5, ge=1, description="Jumlah ronde pelatihan FL")
    local_epochs: int = Field(default=5, ge=1, description="Jumlah local epochs per klien")
    batch_size: int = Field(default=32, ge=1, description="Ukuran batch training")
    lr: float = Field(default=0.001, gt=0.0, description="Learning rate")
    dirichlet_alpha: float = Field(default=0.5, gt=0.0, description="Parameter heterogenitas label Non-IID")
    mode: str = Field(default="aocs", pattern="^(fedavg|aocs)$", description="Mode FL: fedavg | aocs")

    # --- AOCS Algorithm Parameters ---
    enable_aocs: bool = Field(default=True, description="Aktifkan atau nonaktifkan mode AOCS")
    aocs_expected_batch_size: int = Field(default=3, ge=1, description="AOCS expected_batch_size (m)")
    aocs_j_max: int = Field(default=4, ge=1, le=50, description="Maksimum iterasi kalibrasi AOCS")
    aocs_eta_g: float = Field(default=1.0, gt=0.0, description="Global learning rate η_g untuk AOCS")
    aocs_bypass_weight_upload: bool = Field(default=False, description="Izinkan client tidak terpilih AOCS tetap mengunggah bobot")

    # --- Infrastructure / Security ---
    mongo_uri: str = Field(default="mongodb://localhost:27017", description="MongoDB connection URI")
    mongo_db_name: str = Field(default="waste_recognition", description="MongoDB database name")
    secret_key: str = Field(default="", description="JWT secret key")
    algorithm: str = Field(default="HS256", description="JWT algorithm")

    # --- Admin Seeder ---
    auto_seed_admin: bool = Field(default=True, description="Aktifkan admin seeder saat startup")
    admin_username: str = Field(default="admin", description="Username admin default")
    admin_email: str = Field(default="admin@gmail.com", description="Email admin default")
    admin_password: str = Field(default="", description="Password admin dari .env (tidak di-hardcode)")

    # --- Auto Update Model ---
    auto_update_model: bool = Field(default=False, description="Aktifkan auto update model setelah agregasi")

    # --- Cloud / Storage ---
    gcp_private_key: str = Field(default="", description="GCP service account private key")
    gcp_client_email: str = Field(default="", description="GCP service account client email")
    gcp_client_id: str = Field(default="", description="GCP client ID")
    gcp_client_secret: str = Field(default="", description="GCP client secret")
    refresh_token: str = Field(default="", description="GCP refresh token")
    aws_access_key: str = Field(default="", description="AWS access key")
    aws_secret_access_key: str = Field(default="", description="AWS secret access key")
    aws_region_name: str = Field(default="ap-southeast-1", description="AWS region")
    aws_bucket: str = Field(default="waste-recognition-storage-bucket", description="AWS S3 bucket name")
    drive_folder_id: str = Field(default="", description="Google Drive folder ID")

    @field_validator("expected_clients_m")
    @classmethod
    def _validate_expected_clients_m(cls, v: int, info) -> int:
        """expected_clients_m tidak boleh lebih besar dari num_clients kecuali full participation."""
        num_clients = info.data.get("num_clients")
        if num_clients is not None and v > num_clients:
            raise ValueError("expected_clients_m tidak boleh lebih besar dari num_clients")
        return v

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
        "extra": "ignore",
    }


# Singleton instance
settings = Settings()