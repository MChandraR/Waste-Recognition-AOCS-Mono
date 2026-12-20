import math
import unittest
import torch
from bson import ObjectId

from app.models.GlobalModel import GlobalModel
from app.models.api_request.AOCSNormRequestModel import (
    AOCSConfigRequestModel,
    AOCSNormRequestModel,
)
from app.services.AOCSService import AOCSService


class FakeMongoCollection:
    def __init__(self, docs: list[dict] | None = None):
        self.docs = docs if docs is not None else []

    def update_many(self, query: dict, update: dict):
        set_fields = update.get("$set", {})
        for d in self.docs:
            if query.get("status", {}).get("$ne") and d.get("status") == query["status"]["$ne"]:
                continue
            d.update(set_fields)

    def find_one(self, query: dict | None = None, sort=None):
        return self.docs[-1] if self.docs else None

    def find(self, query: dict | None = None, projection: dict | None = None):
        if not query:
            return list(self.docs)
        id_filter = query.get("_id", {})
        if isinstance(id_filter, dict) and "$in" in id_filter:
            allowed = {str(x) for x in id_filter["$in"]}
            return [d for d in self.docs if str(d.get("_id")) in allowed]
        return [
            d for d in self.docs
            if all(d.get(k) == v for k, v in query.items())
        ]

    def delete_many(self, query: dict):
        id_filter = query.get("_id", {})
        if isinstance(id_filter, dict) and "$in" in id_filter:
            to_del = {str(x) for x in id_filter["$in"]}
            self.docs[:] = [d for d in self.docs if str(d.get("_id")) not in to_del]
            return
        self.docs[:] = [
            d for d in self.docs
            if not all(d.get(k) == v for k, v in query.items())
        ]


class FakeMongoDBService:
    def __init__(self, rounds: list[dict], users: list[dict] | None = None):
        self._collections = {
            "aocs_rounds": FakeMongoCollection(rounds),
            "training_sessions": FakeMongoCollection([]),
            "global_weights": FakeMongoCollection([]),
            "global_model_info": FakeMongoCollection([{"model_version": "1.0.0"}]),
            "users": FakeMongoCollection(users if users is not None else []),
        }

    def get_db(self):
        return self._collections


class InMemoryAOCSRoundRepository:
    def __init__(self):
        self.rounds: list[dict] = []
        self.config: dict | None = None
        self.mongoDBService = FakeMongoDBService(self.rounds)

    def get_active_round(self, include_archive: bool = False):
        active = [
            r
            for r in self.rounds
            if r["status"] in ("collecting_norms", "collecting_weights")
            and (include_archive or r.get("archived") != 1)
        ]
        return (
            sorted(active, key=lambda r: r["round_number"], reverse=True)[0]
            if active
            else None
        )

    def get_latest_round(self, include_archive: bool = False):
        items = [r for r in self.rounds if include_archive or r.get("archived") != 1]
        return (
            sorted(items, key=lambda r: r["round_number"], reverse=True)[0]
            if items
            else None
        )

    def get_by_id(self, round_id: str):
        for r in self.rounds:
            if str(r["_id"]) == str(round_id):
                return r
        return None

    def create_round(self, round_doc: dict):
        round_doc["_id"] = ObjectId()
        self.rounds.append(round_doc)
        return round_doc

    def update_round(self, round_id: ObjectId, update_fields: dict):
        r = self.get_by_id(str(round_id))
        if r:
            r.update(update_fields)

    def upsert_participant(self, round_id: ObjectId, participant: dict):
        r = self.get_by_id(str(round_id))
        if not r:
            return
        for i, p in enumerate(r["participants"]):
            if p["user_id"] == participant["user_id"]:
                r["participants"][i] = participant
                return
        r["participants"].append(participant)

    def mark_participant_weight_uploaded(
        self, round_id: ObjectId, user_id: str, weight_id: str, training_id: str
    ):
        r = self.get_by_id(str(round_id))
        if not r:
            return
        for p in r["participants"]:
            if p["user_id"] == user_id:
                p["weight_uploaded"] = True
                p["weight_id"] = weight_id
                p["training_id"] = training_id

    def remove_participant(self, round_id: ObjectId, user_id: str):
        r = self.get_by_id(str(round_id))
        if not r:
            return
        r["participants"] = [
            p for p in r["participants"] if p.get("user_id") != user_id
        ]

    def get_config(self):
        return self.config

    def save_config(self, config_doc: dict):
        self.config = dict(config_doc)


class FakeUserService:
    def __init__(self, assigned_users: set[str]):
        self.assigned_users = assigned_users

    async def checkIfUserIsAssigned(self, user_id: str):
        return (
            {"_id": user_id, "is_assigned": True}
            if user_id in self.assigned_users
            else None
        )

    async def getUsersInfo(self, is_assigned=True):
        return len(self.assigned_users)


class FakeGlobalModelInfoService:
    async def getModelInfo(self):
        return {"model_version": "1.0.0"}


class TestAOCSAlgorithm(unittest.TestCase):
    def test_aocs_m_geq_n_returns_all_ones(self):
        norms = [0.1, 0.5, 2.0]
        probs, u_total, history = AOCSService.compute_aocs_probabilities(
            weighted_norms=norms, expected_batch_size=3, j_max=4
        )
        self.assertEqual(probs, [1.0, 1.0, 1.0])
        self.assertTrue(math.isclose(u_total, 2.6))
        self.assertEqual(history, [])

        probs_over, _, _ = AOCSService.compute_aocs_probabilities(
            weighted_norms=norms, expected_batch_size=5, j_max=4
        )
        self.assertEqual(probs_over, [1.0, 1.0, 1.0])

    def test_aocs_uniform_norms_returns_m_over_n(self):
        norms = [1.0, 1.0, 1.0, 1.0]
        probs, u_total, history = AOCSService.compute_aocs_probabilities(
            weighted_norms=norms, expected_batch_size=2, j_max=4
        )
        self.assertTrue(math.isclose(u_total, 4.0))
        for p in probs:
            self.assertTrue(math.isclose(p, 0.5, rel_tol=1e-6))
        self.assertTrue(math.isclose(sum(probs), 2.0, rel_tol=1e-6))
        self.assertEqual(len(history), 1)
        self.assertTrue(math.isclose(history[0]["C_k"], 1.0, rel_tol=1e-6))

    def test_aocs_heterogeneous_norms_recalibrates_to_budget_m(self):
        norms = [100.0, 2.0, 3.0, 5.0]
        m = 2
        probs, u_total, history = AOCSService.compute_aocs_probabilities(
            weighted_norms=norms, expected_batch_size=m, j_max=4
        )
        self.assertTrue(math.isclose(u_total, 110.0))
        self.assertEqual(probs[0], 1.0)
        self.assertTrue(math.isclose(probs[1], 0.2, rel_tol=1e-5))
        self.assertTrue(math.isclose(probs[2], 0.3, rel_tol=1e-5))
        self.assertTrue(math.isclose(probs[3], 0.5, rel_tol=1e-5))
        self.assertTrue(math.isclose(sum(probs), float(m), rel_tol=1e-5))
        self.assertTrue(all(0.0 <= p <= 1.0 for p in probs))
        self.assertGreaterEqual(len(history), 1)
        self.assertGreater(history[0]["C_k"], 1.0)

    def test_aocs_zero_norms_fallback_uniform(self):
        norms = [0.0, 0.0, 0.0, 0.0]
        probs, u_total, history = AOCSService.compute_aocs_probabilities(
            weighted_norms=norms, expected_batch_size=2, j_max=4
        )
        self.assertEqual(u_total, 0.0)
        self.assertEqual(probs, [0.5, 0.5, 0.5, 0.5])
        self.assertEqual(history, [])

    def test_aocs_empty_input(self):
        probs, u_total, history = AOCSService.compute_aocs_probabilities(
            weighted_norms=[], expected_batch_size=2, j_max=4
        )
        self.assertEqual(probs, [])
        self.assertEqual(u_total, 0.0)
        self.assertEqual(history, [])

    def test_compute_client_weights(self):
        weights = AOCSService.compute_client_weights([10, 30, 60])
        self.assertEqual([round(w, 4) for w in weights], [0.1, 0.3, 0.6])
        self.assertTrue(math.isclose(sum(weights), 1.0))

        uniform = AOCSService.compute_client_weights([0, 0])
        self.assertEqual(uniform, [0.5, 0.5])

    def test_independent_bernoulli_sampling_bounds(self):
        selected = AOCSService.sample_clients([1.0, 0.0, 1.0, 0.0], seed=42)
        self.assertEqual(selected, [True, False, True, False])

    def test_fedavg_aocs_full_participation_equals_standard_fedavg(self):
        torch.manual_seed(0)
        w_global = torch.randn(6, 1280)
        b_global = torch.randn(6)
        global_state = {
            "classifier.1.weight": w_global.clone(),
            "classifier.1.bias": b_global.clone(),
        }

        w1, b1 = w_global - 0.1 * torch.randn(6, 1280), b_global - 0.1 * torch.randn(6)
        w2, b2 = w_global - 0.2 * torch.randn(6, 1280), b_global - 0.2 * torch.randn(6)

        client_updates = [
            {
                "state_dict": {"classifier.1.weight": w1, "classifier.1.bias": b1},
                "client_weight": 0.25,
                "sampling_prob": 1.0,
            },
            {
                "state_dict": {"classifier.1.weight": w2, "classifier.1.bias": b2},
                "client_weight": 0.75,
                "sampling_prob": 1.0,
            },
        ]

        updated = GlobalModel.compute_aocs_fedavg_state_dict(
            global_state_dict=global_state,
            client_updates=client_updates,
            eta_g=1.0,
        )

        expected_w = 0.25 * w1 + 0.75 * w2
        expected_b = 0.25 * b1 + 0.75 * b2
        self.assertTrue(torch.allclose(updated["classifier.1.weight"], expected_w, atol=1e-5))
        self.assertTrue(torch.allclose(updated["classifier.1.bias"], expected_b, atol=1e-5))

    def test_fedavg_aocs_empty_selection_keeps_global_model(self):
        w_global = torch.ones(6, 1280)
        b_global = torch.ones(6)
        global_state = {
            "classifier.1.weight": w_global.clone(),
            "classifier.1.bias": b_global.clone(),
        }
        updated = GlobalModel.compute_aocs_fedavg_state_dict(
            global_state_dict=global_state,
            client_updates=[],
            eta_g=1.0,
        )
        self.assertTrue(torch.equal(updated["classifier.1.weight"], w_global))
        self.assertTrue(torch.equal(updated["classifier.1.bias"], b_global))

    def test_fedavg_aocs_unbiased_expectation(self):
        w_global = torch.zeros(2, 2)
        b_global = torch.zeros(2)
        global_state = {"classifier.1.weight": w_global, "classifier.1.bias": b_global}

        clients = [
            (torch.full((2, 2), -1.0), torch.full((2,), -1.0), 0.2, 0.4),
            (torch.full((2, 2), -2.0), torch.full((2,), -2.0), 0.3, 0.6),
            (torch.full((2, 2), -4.0), torch.full((2,), -4.0), 0.5, 1.0),
        ]

        full_w = sum(w * y_w for y_w, _, w, _ in clients)
        full_b = sum(w * y_b for _, y_b, w, _ in clients)

        expected_w = torch.zeros(2, 2)
        expected_b = torch.zeros(2)
        for mask in range(8):
            subset_prob = 1.0
            selected_updates = []
            for idx, (y_w, y_b, w_i, p_i) in enumerate(clients):
                in_subset = bool((mask >> idx) & 1)
                subset_prob *= p_i if in_subset else (1.0 - p_i)
                if in_subset:
                    selected_updates.append(
                        {
                            "state_dict": {
                                "classifier.1.weight": y_w,
                                "classifier.1.bias": y_b,
                            },
                            "client_weight": w_i,
                            "sampling_prob": p_i,
                        }
                    )
            if subset_prob == 0.0:
                continue
            res = GlobalModel.compute_aocs_fedavg_state_dict(
                global_state, selected_updates, eta_g=1.0
            )
            expected_w += subset_prob * res["classifier.1.weight"]
            expected_b += subset_prob * res["classifier.1.bias"]

        self.assertTrue(torch.allclose(expected_w, full_w, atol=1e-5))
        self.assertTrue(torch.allclose(expected_b, full_b, atol=1e-5))


class TestAOCSRoundLifecycle(unittest.IsolatedAsyncioTestCase):
    async def test_aocs_round_full_lifecycle(self):
        repo = InMemoryAOCSRoundRepository()
        repo.save_config(
            {"enable_aocs": True, "expected_batch_size": 1, "j_max": 4, "eta_g": 1.0}
        )
        service = AOCSService(repo)
        user_service = FakeUserService({"u1", "u2"})
        model_info_service = FakeGlobalModelInfoService()

        code1, _, data1 = await service.submit_client_norm(
            user_id="u1",
            payload=AOCSNormRequestModel(
                num_sample=100, update_norm=10.0, model_version="1.0.0"
            ),
            user_service=user_service,
            global_model_info_service=model_info_service,
        )
        self.assertEqual(code1, 201)
        self.assertEqual(data1["round_status"], "collecting_weights")
        self.assertTrue(data1["selected"])
        self.assertTrue(math.isclose(data1["sampling_prob"], 1.0))
        self.assertTrue(math.isclose(data1["client_weight"], 1.0))

        code2, _, data2 = await service.submit_client_norm(
            user_id="u2",
            payload=AOCSNormRequestModel(
                num_sample=100, update_norm=0.0, model_version="1.0.0"
            ),
            user_service=user_service,
            global_model_info_service=model_info_service,
        )
        self.assertEqual(code2, 201)
        self.assertEqual(data2["round_status"], "collecting_weights")
        self.assertFalse(data2["selected"])
        self.assertTrue(math.isclose(data2["sampling_prob"], 0.0))

        status_u1 = await service.get_client_status("u1", user_service)
        self.assertTrue(status_u1["selected"])
        self.assertTrue(math.isclose(status_u1["sampling_prob"], 1.0))

        round_id = status_u1["round_id"]

        _, _, err_u2 = service.validate_and_get_selected_participant(round_id, "u2")
        self.assertIsNotNone(err_u2)

        _, p_u1, err_u1 = service.validate_and_get_selected_participant(round_id, "u1")
        self.assertIsNone(err_u1)
        self.assertEqual(p_u1["sampling_prob"], 1.0)

        ready = service.mark_weight_uploaded_and_check_ready(round_id, "u1", "w1", "t1")
        self.assertTrue(ready)

        service.mark_round_completed(round_id)
        completed_doc = repo.get_by_id(round_id)
        self.assertEqual(completed_doc["status"], "completed")
        next_summary = service.get_current_round_summary()
        self.assertEqual(next_summary["round_number"], 2)
        self.assertEqual(next_summary["status"], "collecting_norms")

    async def test_auto_selection_waits_for_batch_size_before_ready(self):
        repo = InMemoryAOCSRoundRepository()
        repo.save_config(
            {"enable_aocs": True, "expected_batch_size": 2, "j_max": 4, "eta_g": 1.0}
        )
        service = AOCSService(repo)
        user_service = FakeUserService({"u1", "u2"})
        model_info_service = FakeGlobalModelInfoService()

        code1, _, data1 = await service.submit_client_norm(
            user_id="u1",
            payload=AOCSNormRequestModel(
                num_sample=50, update_norm=5.0, model_version="1.0.0"
            ),
            user_service=user_service,
            global_model_info_service=model_info_service,
        )
        self.assertEqual(code1, 201)
        self.assertTrue(data1["selected"])
        self.assertTrue(math.isclose(data1["sampling_prob"], 1.0))

        round_id = data1["round_id"]
        # Only 1 participant so far while expected_batch_size=2 -> not ready yet
        ready_after_1 = service.mark_weight_uploaded_and_check_ready(
            round_id, "u1", "w1", "t1"
        )
        self.assertFalse(ready_after_1)

        # Second client joins and gets selected immediately too (m=2, n=2 -> p=1.0)
        code2, _, data2 = await service.submit_client_norm(
            user_id="u2",
            payload=AOCSNormRequestModel(
                num_sample=50, update_norm=3.0, model_version="1.0.0"
            ),
            user_service=user_service,
            global_model_info_service=model_info_service,
        )
        self.assertEqual(code2, 201)
        self.assertTrue(data2["selected"])
        self.assertTrue(math.isclose(data2["sampling_prob"], 1.0))

        ready_after_2 = service.mark_weight_uploaded_and_check_ready(
            round_id, "u2", "w2", "t2"
        )
        self.assertTrue(ready_after_2)

    async def test_update_config_syncs_active_round_and_reselection(self):
        repo = InMemoryAOCSRoundRepository()
        repo.save_config(
            {"enable_aocs": True, "expected_batch_size": 3, "j_max": 4, "eta_g": 1.0}
        )
        service = AOCSService(repo)
        user_service = FakeUserService({"u1", "u2", "u3"})
        model_info_service = FakeGlobalModelInfoService()

        for uid in ("u1", "u2", "u3"):
            code, _, _ = await service.submit_client_norm(
                user_id=uid,
                payload=AOCSNormRequestModel(
                    num_sample=50, update_norm=2.0, model_version="1.0.0"
                ),
                user_service=user_service,
                global_model_info_service=model_info_service,
            )
            self.assertEqual(code, 201)

        # With m=3 and n=3, all probabilities start at 1.0
        before = service.get_current_round_summary()
        self.assertEqual(before["expected_batch_size"], 3)
        for p in before["participants"]:
            self.assertTrue(math.isclose(p["sampling_prob"], 1.0))

        # Update config mid-round -> must sync immediately to active round doc
        service.update_config(
            AOCSConfigRequestModel(expected_batch_size=1, j_max=2, eta_g=0.5)
        )
        active = repo.get_active_round()
        self.assertEqual(active["expected_batch_size"], 1)
        self.assertEqual(active["j_max"], 2)
        self.assertTrue(math.isclose(active["eta_g"], 0.5))

        # Trigger re-selection -> probabilities must now reflect m=1 (1/3 each)
        status_code, _, summary = await service.trigger_sampling_for_active_round(seed=42)
        self.assertEqual(status_code, 200)
        self.assertEqual(summary["expected_batch_size"], 1)
        self.assertEqual(summary["j_max"], 2)
        self.assertTrue(math.isclose(summary["eta_g"], 0.5))
        for p in summary["participants"]:
            self.assertTrue(math.isclose(p["sampling_prob"], 1.0 / 3.0, rel_tol=1e-5))

    def test_update_config_persists_auto_update_model_default_manual(self):
        repo = InMemoryAOCSRoundRepository()
        service = AOCSService(repo)
        # Ensure manual default when auto_update_model is not stored
        service.default_auto_update_model = False
        self.assertFalse(service.get_config()["auto_update_model"])

        # Toggle to True and verify persistence in repository
        updated_true = service.update_config(
            AOCSConfigRequestModel(auto_update_model=True)
        )
        self.assertTrue(updated_true["auto_update_model"])
        self.assertTrue(service.get_config()["auto_update_model"])
        self.assertTrue(repo.get_config()["auto_update_model"])

        # Toggle back to False (manual) and verify persistence
        updated_false = service.update_config(
            AOCSConfigRequestModel(auto_update_model=False)
        )
        self.assertFalse(updated_false["auto_update_model"])
        self.assertFalse(service.get_config()["auto_update_model"])
        self.assertFalse(repo.get_config()["auto_update_model"])

    async def test_round_summary_enriches_participant_usernames(self):
        uid = ObjectId()
        repo = InMemoryAOCSRoundRepository()
        repo.mongoDBService._collections["users"].docs.append(
            {"_id": uid, "username": "client_alpha"}
        )
        repo.save_config(
            {"enable_aocs": True, "expected_batch_size": 2, "j_max": 4, "eta_g": 1.0}
        )
        service = AOCSService(repo)
        user_service = FakeUserService({str(uid)})
        model_info_service = FakeGlobalModelInfoService()

        code, _, _ = await service.submit_client_norm(
            user_id=str(uid),
            payload=AOCSNormRequestModel(
                num_sample=40, update_norm=1.5, model_version="1.0.0"
            ),
            user_service=user_service,
            global_model_info_service=model_info_service,
        )
        self.assertEqual(code, 201)

        summary = service.get_current_round_summary()
        self.assertEqual(summary["participants"][0]["username"], "client_alpha")

    async def test_bypass_aocs_weight_upload_config_and_validation(self):
        repo = InMemoryAOCSRoundRepository()
        repo.save_config(
            {
                "enable_aocs": True,
                "expected_batch_size": 1,
                "j_max": 4,
                "eta_g": 1.0,
                "bypass_aocs_weight_upload": False,
            }
        )
        service = AOCSService(repo)
        user_service = FakeUserService({"u1", "u2"})
        model_info_service = FakeGlobalModelInfoService()

        await service.submit_client_norm(
            user_id="u1",
            payload=AOCSNormRequestModel(
                num_sample=50, update_norm=10.0, model_version="1.0.0"
            ),
            user_service=user_service,
            global_model_info_service=model_info_service,
        )
        _, _, data2 = await service.submit_client_norm(
            user_id="u2",
            payload=AOCSNormRequestModel(
                num_sample=50, update_norm=0.0, model_version="1.0.0"
            ),
            user_service=user_service,
            global_model_info_service=model_info_service,
        )
        self.assertFalse(data2["selected"])
        round_id = data2["round_id"]

        # Default bypass=False -> unselected client u2 is rejected
        _, _, err_blocked = service.validate_and_get_selected_participant(round_id, "u2")
        self.assertIsNotNone(err_blocked)

        # Enable bypass_aocs_weight_upload=True -> persisted & unselected client u2 is allowed
        updated_cfg = service.update_config(
            AOCSConfigRequestModel(bypass_aocs_weight_upload=True)
        )
        self.assertTrue(updated_cfg["bypass_aocs_weight_upload"])
        self.assertTrue(service.get_config()["bypass_aocs_weight_upload"])

        _, p_u2, err_allowed = service.validate_and_get_selected_participant(round_id, "u2")
        self.assertIsNone(err_allowed)
        self.assertEqual(p_u2["user_id"], "u2")

        # Disable bypass back to False -> unselected client u2 rejected again
        service.update_config(AOCSConfigRequestModel(bypass_aocs_weight_upload=False))
        _, _, err_blocked_again = service.validate_and_get_selected_participant(round_id, "u2")
        self.assertIsNotNone(err_blocked_again)

    async def test_bernoulli_random_draw_recorded_on_participants(self):
        repo = InMemoryAOCSRoundRepository()
        repo.save_config(
            {"enable_aocs": True, "expected_batch_size": 1, "j_max": 4, "eta_g": 1.0}
        )
        service = AOCSService(repo)
        user_service = FakeUserService({"u1", "u2"})
        model_info_service = FakeGlobalModelInfoService()

        for uid in ("u1", "u2"):
            await service.submit_client_norm(
                user_id=uid,
                payload=AOCSNormRequestModel(
                    num_sample=50, update_norm=2.0, model_version="1.0.0"
                ),
                user_service=user_service,
                global_model_info_service=model_info_service,
            )

        status_code, _, summary = await service.trigger_sampling_for_active_round(seed=123)
        self.assertEqual(status_code, 200)
        for p in summary["participants"]:
            self.assertIn("sampling_random_draw", p)
            self.assertEqual(p["sampling_seed"], 123)
            r = p["sampling_random_draw"]
            prob = p["sampling_prob"]
            self.assertTrue(0.0 <= r <= 1.0)
            self.assertEqual(p["selected"], r < prob)

    async def test_remove_participant_cleans_up_session_weights_and_round(self):
        repo = InMemoryAOCSRoundRepository()
        repo.save_config(
            {"enable_aocs": True, "expected_batch_size": 2, "j_max": 4, "eta_g": 1.0}
        )
        service = AOCSService(repo)
        user_service = FakeUserService({"u1", "u2"})
        model_info_service = FakeGlobalModelInfoService()

        _, _, d1 = await service.submit_client_norm(
            user_id="u1",
            payload=AOCSNormRequestModel(
                num_sample=50, update_norm=2.0, model_version="1.0.0"
            ),
            user_service=user_service,
            global_model_info_service=model_info_service,
        )
        await service.submit_client_norm(
            user_id="u2",
            payload=AOCSNormRequestModel(
                num_sample=50, update_norm=3.0, model_version="1.0.0"
            ),
            user_service=user_service,
            global_model_info_service=model_info_service,
        )
        round_id = d1["round_id"]
        w1_id = ObjectId()
        t1_id = ObjectId()
        service.mark_weight_uploaded_and_check_ready(round_id, "u1", str(w1_id), str(t1_id))

        repo.mongoDBService._collections["global_weights"].docs.append(
            {"_id": w1_id, "weights": "abc"}
        )
        repo.mongoDBService._collections["training_sessions"].docs.append(
            {"_id": t1_id, "user_id": "u1", "round_id": round_id, "weight_id": str(w1_id)}
        )

        code, _, summary = service.remove_participant_from_round("u1", round_id)
        self.assertEqual(code, 200)
        self.assertEqual(len(summary["participants"]), 1)
        self.assertEqual(summary["participants"][0]["user_id"], "u2")
        self.assertEqual(len(repo.mongoDBService._collections["global_weights"].docs), 0)
        self.assertEqual(len(repo.mongoDBService._collections["training_sessions"].docs), 0)


if __name__ == "__main__":
    unittest.main()
