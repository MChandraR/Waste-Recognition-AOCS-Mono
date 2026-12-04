import unittest

from app.models.api_response.GlobalModelInfoModel import GlobalModelInfoModel
from app.services.GlobalModelInfoService import GlobalModelInfoService


class InMemoryGlobalModelInfoRepository:
    def __init__(self, initial_doc=None):
        self.doc = dict(initial_doc) if initial_doc is not None else None
        self.created = None

    def get_global_model_info(self):
        return dict(self.doc) if self.doc is not None else None

    def create_global_model_info(self, model_info: GlobalModelInfoModel):
        self.doc = model_info.model_dump()
        self.created = self.doc
        return model_info

    def update_global_model_info(self, model_info: dict):
        self.doc = dict(model_info)
        return dict(self.doc)


class TestGlobalModelInfoService(unittest.IsolatedAsyncioTestCase):
    async def test_init_with_empty_db_creates_zero_defaults(self):
        repo = InMemoryGlobalModelInfoRepository(initial_doc=None)
        service = GlobalModelInfoService(repo)
        info = await service.getModelInfo()

        self.assertEqual(info["model_name"], "EfficientNet-B0")
        self.assertEqual(info["model_version"], "1.0.0")
        self.assertEqual(info["accuracy"], "0")
        self.assertEqual(info["f1_score"], "0")
        self.assertEqual(info["error_rate"], "0")
        self.assertEqual(info["last_updated"], "0")
        # Ensure client float/long parsing succeeds
        self.assertEqual(float(info["accuracy"]), 0.0)
        self.assertEqual(int(info["last_updated"]), 0)

    async def test_get_model_info_when_db_becomes_null_returns_zero_defaults(self):
        repo = InMemoryGlobalModelInfoRepository(initial_doc=None)
        service = GlobalModelInfoService(repo)
        # Simulate record deleted externally after startup
        repo.doc = None

        info = await service.getModelInfo()
        self.assertEqual(info["accuracy"], "0")
        self.assertEqual(info["f1_score"], "0")
        self.assertEqual(info["error_rate"], "0")
        self.assertEqual(info["last_updated"], "0")

    async def test_get_model_info_sanitizes_legacy_placeholders_and_invalid_values(self):
        legacy_doc = {
            "id": "abc123",
            "model_name": "EfficientNet-B0",
            "model_version": "1.0.0",
            "accuracy": "-",
            "f1_score": "_",
            "error_rate": None,
            "last_updated": "nan",
        }
        repo = InMemoryGlobalModelInfoRepository(initial_doc=legacy_doc)
        service = GlobalModelInfoService(repo)

        info = await service.getModelInfo()
        self.assertEqual(info["id"], "abc123")
        self.assertEqual(info["accuracy"], "0")
        self.assertEqual(info["f1_score"], "0")
        self.assertEqual(info["error_rate"], "0")
        self.assertEqual(info["last_updated"], "0")

    async def test_get_model_info_preserves_valid_numeric_values(self):
        valid_doc = {
            "id": "abc123",
            "model_name": "EfficientNetB0",
            "model_version": "2.0.0",
            "accuracy": "0.9125",
            "f1_score": "0.895",
            "error_rate": "0.0875",
            "last_updated": "1733320000",
        }
        repo = InMemoryGlobalModelInfoRepository(initial_doc=valid_doc)
        service = GlobalModelInfoService(repo)

        info = await service.getModelInfo()
        self.assertEqual(info["accuracy"], "0.9125")
        self.assertEqual(info["f1_score"], "0.895")
        self.assertEqual(info["error_rate"], "0.0875")
        self.assertEqual(info["last_updated"], "1733320000")


if __name__ == "__main__":
    unittest.main()
