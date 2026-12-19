import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from bson import ObjectId

from app.core.security import verify_password
from app.seeders.user_seeder import seed_admin_user


class InMemoryUserRepository:
    def __init__(self):
        self.users: list[dict] = []

    def fetchByField(self, field: str, value: str):
        for user in self.users:
            if user.get(field) == value:
                return user
        return None

    def createUser(self, userData: dict):
        doc = dict(userData)
        doc["_id"] = ObjectId()
        self.users.append(doc)
        return SimpleNamespace(inserted_id=doc["_id"])


class TestAdminUserSeeder(unittest.TestCase):
    @patch("app.seeders.user_seeder.load_dotenv")
    def test_seed_admin_creates_hashed_admin_user_from_env(self, _mock_dotenv):
        repo = InMemoryUserRepository()
        env = {
            "ADMIN_USERNAME": "admin",
            "ADMIN_EMAIL": "admin@gmail.com",
            "ADMIN_PASSWORD": "test-secret-password",
        }
        with patch.dict(os.environ, env, clear=True):
            result = seed_admin_user(user_repository=repo)

        self.assertTrue(result["seeded"])
        self.assertEqual(result["reason"], "created")
        self.assertEqual(len(repo.users), 1)
        user = repo.users[0]
        self.assertEqual(user["username"], "admin")
        self.assertEqual(user["email"], "admin@gmail.com")
        self.assertEqual(user["role"], "admin")
        self.assertFalse(user["is_assigned"])
        self.assertNotEqual(user["password"], "test-secret-password")
        self.assertTrue(verify_password("test-secret-password", user["password"]))

    @patch("app.seeders.user_seeder.load_dotenv")
    def test_seed_admin_is_idempotent(self, _mock_dotenv):
        repo = InMemoryUserRepository()
        env = {
            "ADMIN_USERNAME": "admin",
            "ADMIN_EMAIL": "admin@gmail.com",
            "ADMIN_PASSWORD": "test-secret-password",
        }
        with patch.dict(os.environ, env, clear=True):
            first = seed_admin_user(user_repository=repo)
            second = seed_admin_user(user_repository=repo)

        self.assertTrue(first["seeded"])
        self.assertFalse(second["seeded"])
        self.assertEqual(second["reason"], "already_exists")
        self.assertEqual(len(repo.users), 1)

    @patch("app.seeders.user_seeder.load_dotenv")
    def test_seed_admin_skips_when_password_missing(self, _mock_dotenv):
        repo = InMemoryUserRepository()
        env = {
            "ADMIN_USERNAME": "admin",
            "ADMIN_EMAIL": "admin@gmail.com",
        }
        with patch.dict(os.environ, env, clear=True):
            result = seed_admin_user(user_repository=repo)

        self.assertFalse(result["seeded"])
        self.assertEqual(result["reason"], "missing_password")
        self.assertEqual(len(repo.users), 0)


if __name__ == "__main__":
    unittest.main()
