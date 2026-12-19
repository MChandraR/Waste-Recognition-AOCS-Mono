import sys
import traceback

from app.repositories.GlobalModelInfoRepository import GlobalModelInfoRepository
from app.services.GlobalModelInfoService import GlobalModelInfoService

print("=== [PHASE 1] LAMBDA INIT: MODULE IMPORT START ===")
try:
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    from contextlib import asynccontextmanager
    import logging
    import os
    from dotenv import load_dotenv
    from mangum import Mangum
    print("-> Standard libraries & FastAPI imported successfully.")

    from app.api.router import router
    from app.api.route.evaluation import router as evaluation_router
    from app.services.MongoDBServices import MongoDBService
    from app.services.GoogleCloudService import GoogleCloudService
    from app.api.error import setupErroorHandlers
    from app.models.GlobalModel import GlobalModel   
    from app.services.S3_service import S3Service
    from app.services.ClassifierParamService import ClassifierParamService
    from app.repositories.ClassifierParamRepository import ClassifierParamRepository
    from app.seeders.user_seeder import seed_admin_user
    print("-> Custom app modules imported successfully.")
except Exception as e:
    print(f"!!! [CRITICAL ERROR] Failed during imports: {e}")
    traceback.print_exc() # Ini akan mencetak detail baris yang error
    raise

print("=== [PHASE 2] APP INITIALIZATION START ===")
try:
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        print(">>> [LIFESPAN] Starting up triggered...")
        try:
            logger.info("Initializing resources...")
            load_dotenv()  
            print(">>> [LIFESPAN] dotenv loaded.")
            print("auto update model:", os.getenv("AUTO_UPDATE_MODEL", "false").lower() == "true")

            mongo_service = MongoDBService() 
            print(">>> [LIFESPAN] MongoDBService initialized.")

            if os.getenv("AUTO_SEED_ADMIN", "true").lower() == "true":
                seed_result = seed_admin_user(mongo_service=mongo_service)
                print(f">>> [LIFESPAN] Admin seeder: {seed_result}")

            classifierParamService = ClassifierParamService(ClassifierParamRepository(mongoDBSevice=mongo_service))
            globalModelInfoService = GlobalModelInfoService(GlobalModelInfoRepository(mongoDBService=mongo_service))
            print(">>> [LIFESPAN] ClassifierParamService initialized.")

            aws_access_key = os.getenv("AWS_ACCESS_KEY")    
            aws_secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")
            s3_service = S3Service(aws_access_key=aws_access_key, aws_secret_key=aws_secret_key, region_name=os.getenv("AWS_REGION_NAME"), bucket_name=os.getenv("AWS_BUCKET"))
            print(">>> [LIFESPAN] S3Service initialized.")

            global_model =  GlobalModel(classifierParamService=classifierParamService, globalModelInfoService=globalModelInfoService, s3_service=s3_service)
            print(">>> [LIFESPAN] GlobalModel initialized.")

            app.state.google_cloud_service = GoogleCloudService(
                client_id=os.getenv("GCP_CLIENT_ID"),
                client_secret=os.getenv("GCP_CLIENT_SECRET"),
                refresh_token=os.getenv("REFRESH_TOKEN"),
                folder_id=os.getenv("DRIVE_FOLDER_ID")
            )
            print(">>> [LIFESPAN] GoogleCloudService initialized.")

            app.state.s3_service = s3_service
            app.state.mongo_service = mongo_service 
            app.state.global_model = global_model
            app.state.classifier_param_service = classifierParamService
            
            print(">>> [LIFESPAN] SUCCESS: MongoDB Connected & All states saved!")
        except Exception as e:
            print(f"!!! [LIFESPAN ERROR] Crash during startup logic: {e}")
            traceback.print_exc()
            raise
        
        yield  
        
        print(">>> [LIFESPAN] Application shutting down...")

    # BUG FIXED: Digabung menjadi satu inisialisasi
    app = FastAPI(title="Federated Learning Server", lifespan=lifespan)
    print("-> FastAPI instance created.")

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    print("-> CORS Middleware added.")

    app.include_router(router)
    app.include_router(evaluation_router)
    setupErroorHandlers(app)
    print("-> Router & Error Handlers attached.")

    mangum_handler = Mangum(app)
    print("-> Mangum initialization successful.")

except Exception as e:
    print(f"!!! [CRITICAL ERROR] Failed during App Init: {e}")
    traceback.print_exc()
    raise
print("=== [PHASE 2] APP INITIALIZATION COMPLETE ===")


def handler(event, context):
    print("\n=== [PHASE 3] LAMBDA HANDLER TRIGGERED ===")
    print("Event Payload:", event)
    try:
        print("-> Passing event to Mangum...")
        response = mangum_handler(event, context)
        print("-> Mangum execution successful!")
        return response
    except Exception as e:
        print(f"!!! [HANDLER ERROR] Crash during Mangum routing: {e}")
        traceback.print_exc()
        raise