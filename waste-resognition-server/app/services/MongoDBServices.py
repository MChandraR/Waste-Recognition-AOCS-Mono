import os
import logging
from pymongo import MongoClient, errors
from dotenv import load_dotenv
from typing import Optional

load_dotenv()


class MongoDBService:
    _client: Optional[MongoClient] = None
    _db = None

    @classmethod
    def connect(cls):
        try:
            if cls._client is None:
                mongo_uri = os.getenv("MONGO_URI")
                db_name = os.getenv("MONGO_DB_NAME")

                if not mongo_uri or not db_name:
                    raise EnvironmentError("Missing MongoDB environment variables")

                cls._client = MongoClient(
                    mongo_uri,
                    serverSelectionTimeoutMS=5000,
                    connectTimeoutMS=5000,
                    socketTimeoutMS=5000
                )

                # Test koneksi
                cls._client.admin.command("ping")

                cls._db = cls._client[db_name]

                logging.info("MongoDB connected successfully")

        except errors.ServerSelectionTimeoutError as e:
            logging.critical("MongoDB connection timeout")
            raise ConnectionError("MongoDB is not reachable") from e

        except errors.PyMongoError as e:
            logging.critical(f"MongoDB error: {e}")
            raise RuntimeError("MongoDB connection failed") from e

        except EnvironmentError as e:
            logging.critical(f"Environment error: {e}")
            raise

    @classmethod
    def get_db(cls):
        if cls._db is None:
            cls.connect()
        return cls._db

    @classmethod
    def close(cls):
        if cls._client:
            cls._client.close()
            cls._client = None
            cls._db = None
            logging.info("MongoDB connection closed")
