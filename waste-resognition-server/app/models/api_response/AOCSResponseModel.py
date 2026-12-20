from typing import Any, Optional
from pydantic import BaseModel


class AOCSCalibrationStep(BaseModel):
    iteration: int
    I_k: int
    P_k: float
    C_k: float


class AOCSClientStatusResponse(BaseModel):
    round_id: Optional[str] = None
    round_number: Optional[int] = None
    round_status: str  # "no_active_round" | "collecting_norms" | "collecting_weights" | "completed"
    enable_aocs: bool = True
    norm_submitted: bool = False
    selected: Optional[bool] = None
    sampling_prob: Optional[float] = None
    client_weight: Optional[float] = None
    weight_uploaded: bool = False
    expected_batch_size: Optional[int] = None
    submitted_norm_count: int = 0
    target_participant_count: int = 0


class AOCSNormSubmitResponse(BaseModel):
    round_id: str
    round_number: int
    round_status: str
    norm_submitted: bool = True
    selected: Optional[bool] = None
    sampling_prob: Optional[float] = None
    client_weight: Optional[float] = None
    submitted_norm_count: int
    target_participant_count: int


class AOCSRoundSummaryResponse(BaseModel):
    round_id: str
    round_number: int
    model_version: str
    status: str
    expected_batch_size: int
    j_max: int
    eta_g: float
    total_participants: int
    selected_count: int
    uploaded_weight_count: int
    u_total: float
    calibration_history: list[dict[str, Any]] = []
    participants: list[dict[str, Any]] = []
    created_at: Optional[int] = None
    completed_at: Optional[int] = None


class AOCSConfigResponse(BaseModel):
    enable_aocs: bool
    expected_batch_size: int
    j_max: int
    eta_g: float
    auto_update_model: bool = False
    bypass_aocs_weight_upload: bool = False
