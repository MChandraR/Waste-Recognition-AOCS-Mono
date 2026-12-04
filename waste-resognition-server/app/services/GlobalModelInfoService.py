import math
from typing import Any
from app.repositories.GlobalModelInfoRepository import GlobalModelInfoRepository
from app.models.api_response.GlobalModelInfoModel import GlobalModelInfoModel


class GlobalModelInfoService:
    NUMERIC_FIELDS = ("accuracy", "f1_score", "error_rate", "last_updated")

    def __init__(self, globalModelInfoRepository: GlobalModelInfoRepository):
        self.globalModelInfoRepository = globalModelInfoRepository
        global_model_info = globalModelInfoRepository.get_global_model_info()
        if global_model_info is None or global_model_info == {}:
            default_info = self.build_default_model_info()
            globalModelInfoRepository.create_global_model_info(default_info)

    @staticmethod
    def _normalize_numeric_str(value: Any) -> str:
        """
        Memastikan field numerik tidak pernah bernilai None, kosong, '-', atau '_'.
        Mengembalikan '0' jika belum ada nilai angka yang valid.
        """
        if value is None:
            return "0"
        text = str(value).strip()
        if text in ("", "-", "_"):
            return "0"
        try:
            num = float(text)
            return text if math.isfinite(num) else "0"
        except ValueError:
            return "0"

    @classmethod
    def build_default_model_info(cls) -> GlobalModelInfoModel:
        return GlobalModelInfoModel(
            id="",
            model_name="EfficientNet-B0",
            model_version="1.0.0",
            accuracy="0",
            f1_score="0",
            error_rate="0",
            last_updated="0",
        )

    @classmethod
    def sanitize_model_info(cls, raw_info: dict | None) -> dict:
        if not raw_info:
            return cls.build_default_model_info().model_dump()

        sanitized = dict(raw_info)
        sanitized["id"] = str(sanitized.get("id") or "")
        sanitized["model_name"] = sanitized.get("model_name") or "EfficientNet-B0"
        sanitized["model_version"] = sanitized.get("model_version") or "1.0.0"
        for field in cls.NUMERIC_FIELDS:
            sanitized[field] = cls._normalize_numeric_str(sanitized.get(field))
        return sanitized

    async def getModelInfo(self) -> dict:
        raw_info = self.globalModelInfoRepository.get_global_model_info()
        return self.sanitize_model_info(raw_info)

    async def updateModelInfo(self, new_info: GlobalModelInfoModel | dict) -> dict:
        payload = new_info if isinstance(new_info, dict) else new_info.model_dump()
        sanitized = self.sanitize_model_info(payload)
        updated_info = self.globalModelInfoRepository.update_global_model_info(sanitized)
        return self.sanitize_model_info(updated_info)
