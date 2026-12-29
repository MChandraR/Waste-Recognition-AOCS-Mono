from typing import Optional
from bson.objectid import ObjectId

from app.models.api_request.AOCSNormRequestModel import (
    AOCSConfigRequestModel,
    AOCSNormRequestModel,
)
from app.repositories.AOCSRoundRepository import AOCSRoundRepository
from app.services.GlobalModelInfoService import GlobalModelInfoService
from app.services.UserService import UserService
from app.utils.DateTimeUtil import get_current_timestamp
from app.config import settings
from app.fl_core.aocs import (
    compute_aocs_probabilities as fl_compute_aocs_probabilities,
    compute_client_weights as fl_compute_client_weights,
    sample_clients as fl_sample_clients,
    sample_clients_with_draws as fl_sample_clients_with_draws,
)


class AOCSService:
    """
    Implementasi Algorithm 2 (Approximate Optimal Client Sampling / AOCS)
    berdasarkan Chen, Horváth, & Richtárik (TMLR 2022).

    Default konfigurasi diambil dari `config.settings` (terpusat di config.py),
    yang load dari .env / environment variables.

    Logika matematika murni (Algorithm 2 & 3) di-delegasi ke `fl_core/`
    untuk memisahkan komponen algoritma dari lapisan orchestrasi service.
    """

    def __init__(self, aocs_round_repository: AOCSRoundRepository):
        self.repository = aocs_round_repository
        self.default_enable_aocs = settings.enable_aocs
        self.default_expected_batch_size = settings.aocs_expected_batch_size
        self.default_j_max = settings.aocs_j_max
        self.default_eta_g = settings.aocs_eta_g
        self.default_auto_update_model = settings.auto_update_model
        self.default_bypass_aocs_weight_upload = settings.aocs_bypass_weight_upload

    # ------------------------------------------------------------------
    # Pure Mathematical Core — Algorithm 2 (Chen et al., TMLR 2022)
    # Delegates to fl_core.aocs
    # ------------------------------------------------------------------

    @staticmethod
    def compute_client_weights(num_samples: list[int]) -> list[float]:
        """Menghitung bobot w_i = n_i / sum(n_j) dengan sum(w_i) = 1."""
        return fl_compute_client_weights(num_samples)

    @staticmethod
    def compute_aocs_probabilities(
        weighted_norms: list[float],
        expected_batch_size: int,
        j_max: int = 4,
    ) -> tuple[list[float], float, list[dict]]:
        """
        Algorithm 2: Approximate Optimal Client Sampling (AOCS).

        Delegates to fl_core.aocs.compute_aocs_probabilities.

        Args:
            weighted_norms: list u_i^k = w_i * ||U_i^k||_2 untuk setiap client i = 1..n.
            expected_batch_size: target ekspektasi jumlah client terpilih m (1 <= m <= n).
            j_max: maksimum iterasi kalibrasi probabilitas (default 4 sesuai paper).

        Returns:
            (probabilities, u_total, calibration_history)
        """
        return fl_compute_aocs_probabilities(
            weighted_norms=weighted_norms,
            expected_batch_size=expected_batch_size,
            j_max=j_max,
        )

    @staticmethod
    def sample_clients(
        probabilities: list[float],
        seed: Optional[int] = None,
    ) -> list[bool]:
        """
        Independent Bernoulli sampling: client i terpilih secara independen
        dengan probabilitas p_i^k.

        Delegates to fl_core.aocs.sample_clients.
        """
        return fl_sample_clients(probabilities=probabilities, seed=seed)

    # ------------------------------------------------------------------
    # Configuration Management
    # ------------------------------------------------------------------

    async def list_rounds(self, search: Optional[str] = None, limit: int = 50) -> list[dict]:
        return self.repository.list_rounds(search=search, limit=limit)

    async def get_round_details(self, round_id: str) -> Optional[dict]:
        return self.repository.get_round_details(round_id)

    async def rename_round(self, round_id: str, round_name: str) -> Optional[dict]:
        clean_name = round_name.strip()
        if not clean_name:
            raise ValueError("Round name cannot be empty")
        updated = self.repository.update_round_name(round_id, clean_name)
        if updated:
            updated["_id"] = str(updated["_id"])
        return updated

    def get_config(self) -> dict:
        stored = self.repository.get_config()
        if stored:
            return {
                "enable_aocs": bool(stored.get("enable_aocs", self.default_enable_aocs)),
                "expected_batch_size": int(
                    stored.get("expected_batch_size", self.default_expected_batch_size)
                ),
                "j_max": int(stored.get("j_max", self.default_j_max)),
                "eta_g": float(stored.get("eta_g", self.default_eta_g)),
                "auto_update_model": bool(
                    stored.get("auto_update_model", self.default_auto_update_model)
                ),
                "bypass_aocs_weight_upload": bool(
                    stored.get(
                        "bypass_aocs_weight_upload",
                        self.default_bypass_aocs_weight_upload,
                    )
                ),
            }
        return {
            "enable_aocs": self.default_enable_aocs,
            "expected_batch_size": self.default_expected_batch_size,
            "j_max": self.default_j_max,
            "eta_g": self.default_eta_g,
            "auto_update_model": self.default_auto_update_model,
            "bypass_aocs_weight_upload": self.default_bypass_aocs_weight_upload,
        }

    def update_config(self, request: AOCSConfigRequestModel) -> dict:
        current = self.get_config()
        if request.enable_aocs is not None:
            current["enable_aocs"] = request.enable_aocs
        if request.expected_batch_size is not None:
            current["expected_batch_size"] = request.expected_batch_size
        if request.j_max is not None:
            current["j_max"] = request.j_max
        if request.eta_g is not None:
            current["eta_g"] = request.eta_g
        if request.auto_update_model is not None:
            current["auto_update_model"] = request.auto_update_model
        if request.bypass_aocs_weight_upload is not None:
            current["bypass_aocs_weight_upload"] = request.bypass_aocs_weight_upload
        self.repository.save_config(current)
        active_round = self.repository.get_active_round()
        if active_round:
            self.repository.update_round(
                active_round["_id"],
                {
                    "expected_batch_size": current["expected_batch_size"],
                    "j_max": current["j_max"],
                    "eta_g": current["eta_g"],
                },
            )
        return current

    # ------------------------------------------------------------------
    # Round Lifecycle Orchestration
    # ------------------------------------------------------------------

    async def get_or_create_active_round(
        self, global_model_info_service: GlobalModelInfoService
    ) -> dict:
        active = self.repository.get_active_round()
        if active:
            return active

        config = self.get_config()
        latest = self.repository.get_latest_round()
        next_round_number = (latest["round_number"] + 1) if latest else 1

        model_info = await global_model_info_service.getModelInfo()
        model_version = model_info.get("model_version", "-") if model_info else "-"

        new_round = {
            "round_number": next_round_number,
            "model_version": model_version,
            "status": "collecting_norms",
            "expected_batch_size": config["expected_batch_size"],
            "j_max": config["j_max"],
            "eta_g": config["eta_g"],
            "u_total": 0.0,
            "calibration_history": [],
            "participants": [],
            "created_at": get_current_timestamp(),
            "completed_at": None,
        }
        return self.repository.create_round(new_round)

    async def submit_client_norm(
        self,
        user_id: str,
        payload: AOCSNormRequestModel,
        user_service: UserService,
        global_model_info_service: GlobalModelInfoService,
    ) -> tuple[int, str, Optional[dict]]:
        is_assigned = await user_service.checkIfUserIsAssigned(user_id=user_id)
        if is_assigned is None:
            return 403, "User is not eligible or assigned for training.", None

        active_round = await self.get_or_create_active_round(global_model_info_service)
        if active_round["status"] not in ("collecting_norms", "collecting_weights"):
            return (
                409,
                f"Active round #{active_round['round_number']} is already in '{active_round['status']}' phase.",
                None,
            )

        existing_participant = self._find_participant(active_round, user_id)
        username = (
            is_assigned.get("username")
            if isinstance(is_assigned, dict) and is_assigned.get("username")
            else (existing_participant.get("username") if existing_participant else None)
        )
        participant_entry = {
            "user_id": user_id,
            "username": username,
            "num_sample": payload.num_sample,
            "update_norm": float(payload.update_norm),
            "model_version": payload.model_version,
            "label_count": payload.label_count,
            "init_loss": payload.init_loss,
            "final_loss": payload.final_loss,
            "training_loss": payload.training_loss,
            "training_time": payload.training_time,
            "memory_usage": payload.memory_usage,
            "energy_usage": payload.energy_usage,
            "init_accuracy": payload.init_accuracy,
            "final_accuracy": payload.final_accuracy,
            "local_accuracy": payload.local_accuracy,
            "learning_rate": payload.learning_rate,
            "client_weight": None,
            "weighted_norm": None,
            "sampling_prob": None,
            "selected": None,
            "weight_uploaded": bool(existing_participant.get("weight_uploaded", False))
            if existing_participant
            else False,
            "weight_id": existing_participant.get("weight_id")
            if existing_participant
            else None,
            "training_id": existing_participant.get("training_id")
            if existing_participant
            else None,
            "submitted_at": get_current_timestamp(),
        }

        self.repository.upsert_participant(active_round["_id"], participant_entry)

        # Reload round and immediately run AOCS selection as soon as >= 1 client participates
        updated_round = self.repository.get_by_id(str(active_round["_id"]))
        target_count = await user_service.getUsersInfo(is_assigned=True)
        submitted_count = len(updated_round.get("participants", []))

        if submitted_count >= 1:
            _, _, updated_round = self._execute_sampling_on_round(updated_round)

        participant = self._find_participant(updated_round, user_id)
        response_data = {
            "round_id": str(updated_round["_id"]),
            "round_number": updated_round["round_number"],
            "round_status": updated_round["status"],
            "norm_submitted": True,
            "selected": participant.get("selected") if participant else None,
            "sampling_prob": participant.get("sampling_prob") if participant else None,
            "client_weight": participant.get("client_weight") if participant else None,
            "submitted_norm_count": len(updated_round.get("participants", [])),
            "target_participant_count": target_count,
        }
        return 201, "Update norm submitted successfully.", response_data

    def _execute_sampling_on_round(
        self,
        round_doc: dict,
        seed: Optional[int] = None,
        expected_batch_size: Optional[int] = None,
    ) -> tuple[int, str, dict]:
        participants = round_doc.get("participants", [])
        if not participants:
            return 400, "No participant norms submitted yet.", round_doc

        num_samples = [p["num_sample"] for p in participants]
        raw_norms = [p["update_norm"] for p in participants]
        client_weights = self.compute_client_weights(num_samples)
        weighted_norms = [w * norm for w, norm in zip(client_weights, raw_norms)]

        # Gunakan expected_batch_size override jika disediakan, ambil dari round_doc jika tidak
        effective_batch_size = (
            int(expected_batch_size)
            if expected_batch_size is not None
            else int(round_doc.get("expected_batch_size") or 1)
        )

        probs, u_total, calibration_history = self.compute_aocs_probabilities(
            weighted_norms=weighted_norms,
            expected_batch_size=effective_batch_size,
            j_max=round_doc["j_max"],
        )
        selections, random_draws = fl_sample_clients_with_draws(probs, seed=seed)

        for idx, participant in enumerate(participants):
            participant["client_weight"] = float(client_weights[idx])
            participant["weighted_norm"] = float(weighted_norms[idx])
            participant["sampling_prob"] = float(probs[idx])
            participant["sampling_random_draw"] = float(random_draws[idx])
            participant["sampling_seed"] = seed
            participant["selected"] = bool(selections[idx])

        selected_count = sum(1 for s in selections if s)
        # Edge case: S^k empty -> jangan langsung selesaikan ronde;
        # agregasi model harus dipicu secara manual melalui GET /api/model/update
        new_status = "collecting_weights"
        completed_at = None

        update_fields = {
            "status": new_status,
            "u_total": u_total,
            "calibration_history": calibration_history,
            "participants": participants,
            "completed_at": completed_at,
        }
        self.repository.update_round(round_doc["_id"], update_fields)
        round_doc.update(update_fields)
        return 200, "AOCS client sampling executed successfully.", round_doc

    async def trigger_sampling_for_active_round(
        self,
        seed: Optional[int] = None,
        expected_batch_size: Optional[int] = None,
    ) -> tuple[int, str, Optional[dict]]:
        active_round = self.repository.get_active_round()
        if not active_round:
            return 404, "No active AOCS round found.", None
        if active_round["status"] not in ("collecting_norms", "collecting_weights"):
            return (
                409,
                f"Active round #{active_round['round_number']} is already in '{active_round['status']}' phase.",
                self._format_round_summary_with_usernames(active_round),
            )
        status_code, message, updated = self._execute_sampling_on_round(
            active_round, seed=seed, expected_batch_size=expected_batch_size
        )
        return status_code, message, self._format_round_summary_with_usernames(updated)

    async def get_client_status(
        self, user_id: str, user_service: UserService
    ) -> dict:
        config = self.get_config()
        target_count = await user_service.getUsersInfo(is_assigned=True)
        active_round = self.repository.get_active_round()

        if not active_round:
            # Check latest completed round so client knows if its round already finished
            latest = self.repository.get_latest_round()
            if latest:
                p = self._find_participant(latest, user_id)
                if p:
                    return {
                        "round_id": str(latest["_id"]),
                        "round_number": latest["round_number"],
                        "round_status": latest["status"],
                        "enable_aocs": config["enable_aocs"],
                        "norm_submitted": True,
                        "selected": p.get("selected"),
                        "sampling_prob": p.get("sampling_prob"),
                        "client_weight": p.get("client_weight"),
                        "weight_uploaded": bool(p.get("weight_uploaded", False)),
                        "expected_batch_size": latest.get("expected_batch_size"),
                        "submitted_norm_count": len(latest.get("participants", [])),
                        "target_participant_count": target_count,
                    }

            return {
                "round_id": None,
                "round_number": None,
                "round_status": "no_active_round",
                "enable_aocs": config["enable_aocs"],
                "norm_submitted": False,
                "selected": None,
                "sampling_prob": None,
                "client_weight": None,
                "weight_uploaded": False,
                "expected_batch_size": config["expected_batch_size"],
                "submitted_norm_count": 0,
                "target_participant_count": target_count,
            }

        participant = self._find_participant(active_round, user_id)
        return {
            "round_id": str(active_round["_id"]),
            "round_number": active_round["round_number"],
            "round_status": active_round["status"],
            "enable_aocs": config["enable_aocs"],
            "norm_submitted": participant is not None,
            "selected": participant.get("selected") if participant else None,
            "sampling_prob": participant.get("sampling_prob") if participant else None,
            "client_weight": participant.get("client_weight") if participant else None,
            "weight_uploaded": bool(participant.get("weight_uploaded", False)) if participant else False,
            "expected_batch_size": active_round.get("expected_batch_size"),
            "submitted_norm_count": len(active_round.get("participants", [])),
            "target_participant_count": target_count,
        }

    def validate_and_get_selected_participant(
        self, round_id: str, user_id: str
    ) -> tuple[Optional[dict], Optional[dict], Optional[str]]:
        bypass = self.get_config().get("bypass_aocs_weight_upload", False)
        round_doc = self.repository.get_by_id(round_id)
        if not round_doc:
            return None, None, "AOCS round not found."
        valid_statuses = (
            ("collecting_norms", "collecting_weights")
            if bypass
            else ("collecting_weights",)
        )
        if round_doc["status"] not in valid_statuses:
            return None, None, f"AOCS round is in '{round_doc['status']}' state, not accepting weights."
        participant = self._find_participant(round_doc, user_id)
        if not participant:
            if bypass:
                return round_doc, {}, None
            return None, None, "User did not submit norm for this AOCS round."
        if not participant.get("selected") and not bypass:
            return None, None, "User was not selected by AOCS for this round; weight upload skipped."
        if participant.get("weight_uploaded"):
            return None, None, "User has already uploaded weights for this AOCS round."
        return round_doc, participant, None

    def mark_weight_uploaded_and_check_ready(
        self, round_id: str, user_id: str, weight_id: str, training_id: str
    ) -> bool:
        obj_id = ObjectId(round_id)
        self.repository.mark_participant_weight_uploaded(obj_id, user_id, weight_id, training_id)
        round_doc = self.repository.get_by_id(round_id)
        if not round_doc:
            return False
        participants = round_doc.get("participants", [])
        selected_participants = [p for p in participants if p.get("selected")]
        if not selected_participants:
            return False
        expected_batch_size = int(round_doc.get("expected_batch_size") or 1)
        if len(participants) < expected_batch_size:
            return False
        return all(p.get("weight_uploaded") for p in selected_participants)

    def mark_round_completed(self, round_id: str):
        if round_id and ObjectId.is_valid(round_id):
            now_ts = get_current_timestamp()
            completed_round = self.repository.get_by_id(round_id)
            db = self.repository.mongoDBService.get_db()

            # Complete hanya ronde AOCS yang relevan (non-archived) berdasarkan round_id
            if round_id and ObjectId.is_valid(round_id):
                db["aocs_rounds"].update_one(
                    {"_id": ObjectId(round_id), "archived": {"$ne": 1}},
                    {"$set": {"status": "completed", "completed_at": now_ts}},
                )

            # Complete all pending training sessions (non-archived)
            db["training_sessions"].update_many(
                {"archived": {"$ne": 1}, "status": {"$ne": "completed"}},
                {"$set": {"status": "completed", "completed_at": now_ts}},
            )

            if completed_round:
                config = self.get_config()
                next_round_number = completed_round.get("round_number", 0) + 1
                latest_info = db["global_model_info"].find_one(
                    {"archived": {"$ne": 1}}, sort=[("_id", -1)]
                )
                next_version = (
                    latest_info.get("version")
                    or latest_info.get("model_version")
                    if latest_info
                    else completed_round.get("model_version", "-")
                )
                self.repository.create_round(
                    {
                        "round_number": next_round_number,
                        "model_version": next_version,
                        "status": "collecting_norms",
                        "expected_batch_size": config["expected_batch_size"],
                        "j_max": config["j_max"],
                        "eta_g": config["eta_g"],
                        "u_total": 0.0,
                        "calibration_history": [],
                        "participants": [],
                        "created_at": now_ts,
                        "completed_at": None,
                    }
                )

    def get_current_round_summary(self, include_archive: bool = False) -> Optional[dict]:
        round_doc = (
            self.repository.get_active_round(include_archive=include_archive)
            or self.repository.get_latest_round(include_archive=include_archive)
        )
        if not round_doc:
            return None
        return self._format_round_summary_with_usernames(round_doc)

    def _enrich_participants_with_usernames(self, participants: list[dict]) -> list[dict]:
        enriched = [dict(p) for p in participants]
        missing_ids = [
            ObjectId(p["user_id"])
            for p in enriched
            if not p.get("username") and p.get("user_id") and ObjectId.is_valid(str(p["user_id"]))
        ]
        if not missing_ids:
            return enriched

        mongo_service = getattr(self.repository, "mongoDBService", None)
        if mongo_service is None:
            return enriched

        db = mongo_service.get_db()
        users_col = db.get("users") if isinstance(db, dict) else db["users"]
        if users_col is None or not hasattr(users_col, "find"):
            return enriched

        user_docs = users_col.find({"_id": {"$in": missing_ids}}, {"username": 1})
        username_map = {
            str(u["_id"]): u.get("username")
            for u in user_docs
            if u.get("username")
        }
        for p in enriched:
            if not p.get("username") and p.get("user_id") in username_map:
                p["username"] = username_map[p["user_id"]]
        return enriched

    def _format_round_summary_with_usernames(self, round_doc: dict) -> dict:
        summary = self.format_round_summary(round_doc)
        summary["participants"] = self._enrich_participants_with_usernames(
            summary.get("participants", [])
        )
        return summary

    def reset_rounds(self, s3_service=None) -> dict:
        from datetime import datetime, timezone
        from app.utils.StorageUtil import is_s3_enabled, reset_local_storage

        db = self.repository.mongoDBService.get_db()
        collections_to_archive = [
            "aocs_rounds",
            "global_weights",
            "global_model_info",
            "model_evaluation",
            "training_sessions",
            "classifier_param",
            "classifier_params",
        ]
        archived_counts = {}
        for col_name in collections_to_archive:
            res = db[col_name].update_many(
                {"archived": {"$ne": 1}},
                {"$set": {"archived": 1}},
            )
            archived_counts[col_name] = res.modified_count

        if is_s3_enabled() and s3_service is not None:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            moved_models = s3_service.move_prefix("models", f"archived/{timestamp}/models")
            moved_datasets = s3_service.move_prefix("datasets", f"archived/{timestamp}/datasets")
            restored_models = s3_service.copy_prefix("base_model", "models")
            storage_info = {
                "mode": "s3",
                "timestamp": timestamp,
                "moved_models": moved_models,
                "moved_datasets": moved_datasets,
                "restored_base_model": restored_models,
            }
        else:
            storage_info = reset_local_storage()

        return {
            "next_round_number": 1,
            "archived_counts": archived_counts,
            "storage": storage_info,
        }

    def remove_participant_from_round(
        self, user_id: str, round_id: Optional[str] = None
    ) -> tuple[int, str, Optional[dict]]:
        round_doc = (
            self.repository.get_by_id(round_id)
            if round_id
            else self.repository.get_active_round()
        )
        if not round_doc:
            return 404, "AOCS round not found.", None

        participant = self._find_participant(round_doc, user_id)
        if not participant:
            return 404, "Participant not found in this AOCS round.", None

        target_round_id = str(round_doc["_id"])
        db = self.repository.mongoDBService.get_db()
        ts_col = db.get("training_sessions") if isinstance(db, dict) else db["training_sessions"]
        gw_col = db.get("global_weights") if isinstance(db, dict) else db["global_weights"]

        weight_ids_to_delete: list[ObjectId] = []
        p_weight_id = participant.get("weight_id")
        if p_weight_id and ObjectId.is_valid(str(p_weight_id)):
            weight_ids_to_delete.append(ObjectId(str(p_weight_id)))

        if ts_col is not None and hasattr(ts_col, "find"):
            session_docs = ts_col.find(
                {"user_id": user_id, "round_id": target_round_id}
            )
            for s in session_docs:
                w_id = s.get("weight_id")
                if w_id and ObjectId.is_valid(str(w_id)):
                    obj_w = ObjectId(str(w_id))
                    if obj_w not in weight_ids_to_delete:
                        weight_ids_to_delete.append(obj_w)

        if gw_col is not None and weight_ids_to_delete and hasattr(gw_col, "delete_many"):
            gw_col.delete_many({"_id": {"$in": weight_ids_to_delete}})

        if ts_col is not None and hasattr(ts_col, "delete_many"):
            ts_col.delete_many({"user_id": user_id, "round_id": target_round_id})

        self.repository.remove_participant(round_doc["_id"], user_id)

        updated_round = self.repository.get_by_id(target_round_id)
        summary = (
            self._format_round_summary_with_usernames(updated_round)
            if updated_round
            else None
        )
        return 200, "Participant removed from AOCS round.", summary

    @staticmethod
    def _find_participant(round_doc: dict, user_id: str) -> Optional[dict]:
        for p in round_doc.get("participants", []):
            if p.get("user_id") == user_id:
                return p
        return None

    @staticmethod
    def format_round_summary(round_doc: dict) -> dict:
        participants = round_doc.get("participants", [])
        return {
            "round_id": str(round_doc["_id"]),
            "round_number": round_doc["round_number"],
            "model_version": round_doc.get("model_version", "-"),
            "status": round_doc["status"],
            "expected_batch_size": round_doc["expected_batch_size"],
            "j_max": round_doc["j_max"],
            "eta_g": round_doc.get("eta_g", 1.0),
            "total_participants": len(participants),
            "selected_count": sum(1 for p in participants if p.get("selected")),
            "uploaded_weight_count": sum(1 for p in participants if p.get("weight_uploaded")),
            "u_total": float(round_doc.get("u_total", 0.0)),
            "calibration_history": round_doc.get("calibration_history", []),
            "participants": participants,
            "created_at": round_doc.get("created_at"),
            "completed_at": round_doc.get("completed_at"),
        }
