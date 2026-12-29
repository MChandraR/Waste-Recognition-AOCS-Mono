import asyncio
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.router import router
from app.services.BackgroundJobService import BackgroundJobManager, job_manager


def test_background_job_single_flight_and_progress():
    async def _run():
        manager = BackgroundJobManager()
        gate = asyncio.Event()

        async def slow_runner(update_progress):
            update_progress(25, "Step 1")
            await gate.wait()
            update_progress(80, "Step 2")
            return {"ok": True}

        first = manager.start_job("AGGREGATION", slow_runner)
        assert first["already_running"] is False
        assert first["status"] == "running"
        job_id = first["job_id"]

        await asyncio.sleep(0.02)
        second = manager.start_job("AGGREGATION", slow_runner)
        assert second["already_running"] is True
        assert second["job_id"] == job_id

        status_running = manager.get_job(job_id)
        assert status_running is not None
        assert status_running["progress_percent"] == 25
        assert status_running["current_step"] == "Step 1"

        gate.set()
        await asyncio.sleep(0.02)
        status_done = manager.get_job(job_id)
        assert status_done["status"] == "completed"
        assert status_done["progress_percent"] == 100
        assert status_done["result"] == {"ok": True}

    asyncio.run(_run())


def test_job_routes():
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)

    resp_missing = client.get("/api/jobs/non-existent-id")
    assert resp_missing.status_code == 404

    resp_active = client.get("/api/jobs/active")
    assert resp_active.status_code == 200
    assert "data" in resp_active.json()
