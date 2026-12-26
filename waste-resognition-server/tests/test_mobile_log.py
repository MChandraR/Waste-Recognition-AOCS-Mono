from unittest.mock import MagicMock
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.router import router
from app.core.dependencies import getMobileLogService
from app.repositories.MobileLogRepository import MobileLogRepository
from app.services.MobileLogService import MobileLogService


def _build_test_client():
    app = FastAPI()
    app.include_router(router)

    stored_docs = []

    mock_collection = MagicMock()

    def _insert_one(doc):
        saved = dict(doc)
        saved["_id"] = f"mock_id_{len(stored_docs) + 1}"
        stored_docs.append(saved)
        res = MagicMock()
        res.inserted_id = saved["_id"]
        return res

    mock_collection.insert_one.side_effect = _insert_one

    mock_cursor = MagicMock()
    mock_cursor.sort.return_value = mock_cursor
    mock_cursor.limit.side_effect = lambda n: list(reversed(stored_docs))[:n]
    mock_collection.find.return_value = mock_cursor

    mock_db = MagicMock()
    mock_db.__getitem__.return_value = mock_collection

    mock_mongo = MagicMock()
    mock_mongo.get_db.return_value = mock_db

    repo = MobileLogRepository(mongoDBService=mock_mongo)
    service = MobileLogService(mobile_log_repository=repo)
    app.dependency_overrides[getMobileLogService] = lambda: service

    return TestClient(app), stored_docs


def test_create_mobile_crash_log():
    client, stored_docs = _build_test_client()
    payload = {
        "log_type": "CRASH",
        "message": "NullPointerException at MainActivity.onCreate",
        "stack_trace": "java.lang.NullPointerException\n\tat com.wasterec.app.MainActivity.onCreate(MainActivity.kt:42)",
        "device_info": {"manufacturer": "Google", "model": "Pixel 7", "sdk_int": 34},
        "app_version": "1.0.0",
        "user_id": "user-123",
        "screen": "MainActivity",
        "timestamp": 1735200000000,
    }

    resp = client.post("/api/logs/mobile", json=payload)
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "success"
    assert body["data"]["log_type"] == "CRASH"
    assert body["data"]["message"] == payload["message"]
    assert body["data"]["_id"] == "mock_id_1"
    assert len(stored_docs) == 1


def test_create_mobile_error_log_minimal_payload():
    client, stored_docs = _build_test_client()
    payload = {
        "log_type": "ERROR",
        "message": "Failed to upload weights",
    }

    resp = client.post("/api/logs/mobile", json=payload)
    assert resp.status_code == 201
    body = resp.json()
    assert body["data"]["log_type"] == "ERROR"
    assert body["data"]["device_info"] == {}
    assert isinstance(body["data"]["created_at"], int)
    assert len(stored_docs) == 1


def test_create_mobile_log_invalid_type():
    client, _ = _build_test_client()
    resp = client.post("/api/logs/mobile", json={"log_type": "WARN", "message": "Invalid type"})
    assert resp.status_code == 422


def test_get_recent_mobile_logs():
    client, _ = _build_test_client()
    client.post("/api/logs/mobile", json={"log_type": "ERROR", "message": "First error"})
    client.post("/api/logs/mobile", json={"log_type": "CRASH", "message": "Second crash"})

    resp = client.get("/api/logs/mobile?limit=10")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "success"
    assert body["count"] == 2
    assert body["data"][0]["message"] == "Second crash"
