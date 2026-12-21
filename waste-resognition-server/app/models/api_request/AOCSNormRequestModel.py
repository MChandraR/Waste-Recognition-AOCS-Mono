from typing import Optional
from pydantic import BaseModel, Field


class AOCSNormRequestModel(BaseModel):
    num_sample: int = Field(..., ge=1, description="Jumlah sampel lokal client (n_i)")
    update_norm: float = Field(..., ge=0.0, description="L2-norm update delta lokal ||Δy_i^k||_2")
    model_version: str = Field(default="-", description="Versi global model x^k yang digunakan saat local training")
    label_count: list[int] = Field(default_factory=list, description="Distribusi jumlah data per kelas")
    init_loss: float = 0.0
    final_loss: float = 0.0
    training_loss: list[float] = Field(default_factory=list)
    training_time: int = 0
    memory_usage: list[int] = Field(default_factory=list)
    energy_usage: list[int] = Field(default_factory=list)
    init_accuracy: float = 0.0
    final_accuracy: float = 0.0
    local_accuracy: float = 0.0
    learning_rate: float = 0.001


class AOCSConfigRequestModel(BaseModel):
    expected_batch_size: Optional[int] = Field(default=None, ge=1, description="Target expected sampled clients (m)")
    j_max: Optional[int] = Field(default=None, ge=1, le=50, description="Maksimum iterasi kalibrasi AOCS (default 4)")
    eta_g: Optional[float] = Field(default=None, gt=0.0, description="Global learning rate η_g (default 1.0)")
    enable_aocs: Optional[bool] = Field(default=None, description="Aktifkan atau nonaktifkan mode AOCS")
    auto_update_model: Optional[bool] = Field(default=None, description="Aktifkan atau nonaktifkan agregasi otomatis model global (default false/manual)")
    bypass_aocs_weight_upload: Optional[bool] = Field(default=None, description="Izinkan pengiriman bobot dari client meski tidak terpilih AOCS")


class AOCSSelectRequestModel(BaseModel):
    seed: Optional[int] = Field(default=None, description="Optional random seed untuk reproduktibilitas eksperimen")
    expected_batch_size: Optional[int] = Field(default=None, ge=1, description="Override expected_batch_size untuk seleksi ini")
