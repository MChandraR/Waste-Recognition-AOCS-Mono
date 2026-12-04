import logging
import os
from typing import Optional

from dotenv import load_dotenv

from app.core.security import hash_password
from app.repositories.UserRepository import UserRepository
from app.services.MongoDBServices import MongoDBService

logger = logging.getLogger(__name__)


def seed_admin_user(
    mongo_service: Optional[MongoDBService] = None,
    user_repository: Optional[UserRepository] = None,
) -> dict:
    """
    Idempotent admin user seeder.

    Membaca kredensial admin dari environment variables (.env):
    - ADMIN_USERNAME (default: "admin")
    - ADMIN_EMAIL    (default: "admin@gmail.com")
    - ADMIN_PASSWORD (WAJIB diset di .env, tidak pernah di-hardcode)
    """
    load_dotenv()

    username = (os.getenv("ADMIN_USERNAME") or "admin").strip()
    email = (os.getenv("ADMIN_EMAIL") or "admin@gmail.com").strip()
    password = os.getenv("ADMIN_PASSWORD")

    if not password or not password.strip():
        logger.warning(
            "ADMIN_PASSWORD is not set in environment (.env). Skipping admin user seeding."
        )
        return {"seeded": False, "reason": "missing_password", "username": username}

    repo = user_repository
    if repo is None:
        service = mongo_service if mongo_service is not None else MongoDBService()
        repo = UserRepository(service)

    existing = repo.fetchByField("username", username)
    if existing is not None:
        logger.info("Admin user '%s' already exists. Skipping seed.", username)
        return {"seeded": False, "reason": "already_exists", "username": username}

    admin_doc = {
        "username": username,
        "email": email,
        "password": hash_password(password),
        "role": "admin",
        "is_assigned": False,
    }
    result = repo.createUser(admin_doc)
    inserted_id = str(getattr(result, "inserted_id", ""))
    logger.info("Admin user '%s' (%s) seeded successfully (id=%s).", username, email, inserted_id)
    return {
        "seeded": True,
        "reason": "created",
        "username": username,
        "email": email,
        "id": inserted_id,
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    outcome = seed_admin_user()
    print(f"Seeder result: {outcome}")
