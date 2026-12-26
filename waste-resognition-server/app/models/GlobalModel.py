import torch
from torch import nn
from PIL import Image
from torchvision import models
from app.services.GlobalModelInfoService import GlobalModelInfoService
from app.utils.DateTimeUtil import get_current_timestamp
from torch.utils.mobile_optimizer import optimize_for_mobile
from app.utils.DatasetUtil import dataset_loader
from sklearn.metrics import confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns
from types import SimpleNamespace
import numpy as np
from app.services.S3_service import S3Service
from app.services.ClassifierParamService import ClassifierParamService
from app.models.domain.ClassifierParamModel import ClassifierParamModel
import asyncio
import io
import os
import tempfile
from torchvision import transforms
from app.utils.ConfusionMatrix import ConfusionMatrix
from app.fl_core.fedavg import fedavg_aggregate
from app.fl_core.aocs import compute_aocs_fedavg_state_dict as fl_compute_aocs_fedavg


class GlobalModel():
    def __init__(self, classifierParamService : ClassifierParamService, globalModelInfoService : GlobalModelInfoService = None, s3_service : S3Service = None ):
        self.backboneBuffer = None
        self.s3_service = s3_service
        self.globalModelInfoService = globalModelInfoService
        self.classifierParamService = classifierParamService
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
        ])
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

        model_source = s3_service.download_obj(bucket=s3_service.bucket_name, object_name="models/model.pth") if s3_service is not None and True  else "model_fixed_production.pth"
        self.model = torch.load(model_source, map_location=device, weights_only=False)
        self.model.eval()

    def reload_model(self) -> dict:
        """Reload the active global model in memory from S3 (if ENABLE_S3=true) or local storage."""
        from app.utils.StorageUtil import is_s3_enabled

        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        if is_s3_enabled() and self.s3_service is not None:
            model_source = self.s3_service.download_obj(
                bucket=self.s3_service.bucket_name,
                object_name="models/model.pth",
            )
            source_desc = f"s3://{self.s3_service.bucket_name}/models/model.pth"
        else:
            if os.path.exists("models/model.pth"):
                model_source = "models/model.pth"
            else:
                model_source = "model_fixed_production.pth"
            source_desc = model_source

        self.model = torch.load(model_source, map_location=device, weights_only=False)
        self.model.eval()
        print(f"✅ GlobalModel berhasil dimuat ulang dari {source_desc}")
        return {"reloaded": True, "source": source_desc, "device": str(device)}
        # self.backboneBuffer = self.getBackboneModdel()
        # self.saveBackboneModel()
        # try:
        #     loop = asyncio.get_running_loop()
        #     loop.create_task(self.saveClassifierParams())
        # except RuntimeError: 
        #     asyncio.run(self.saveClassifierParams())
        # return True  

        # self.saveTorchModel()


    def FederatedAveraging(self, client_state_dict):
        print("Memulai Federated Averaging...")
        total_sample = sum([num_sample for _, num_sample in client_state_dict])
        if total_sample == 0:
            return False

        # Delegasi ke fl_core.fedavg.fedavg_aggregate (pure aggregation logic)
        averaged_state_dict = fedavg_aggregate(client_state_dict)

        # Muat hasil agregasi ke model global
        new_global_state_dict = self.model.state_dict()
        for key in averaged_state_dict.keys():
            new_global_state_dict[key] = averaged_state_dict[key]

        print("Federated Averaging selesai. Memperbarui model global...")
        print(f"Total Sample: {total_sample}, Keys Updated: {len(new_global_state_dict.keys())}")

        self.model.load_state_dict(new_global_state_dict)
        self.model.eval()

        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.saveClassifierParams())
        except RuntimeError:
            asyncio.run(self.saveClassifierParams())
        return True

    @staticmethod
    def compute_aocs_fedavg_state_dict(
        global_state_dict: dict,
        client_updates: list[dict],
        eta_g: float = 1.0,
    ) -> dict:
        """
        Algorithm 3 (Chen et al., TMLR 2022) — FedAvg with Optimal Client Sampling.

        Delegates to fl_core.aocs.compute_aocs_fedavg_state_dict (pure logic).

        Untuk setiap client terpilih i in S^k:
            Delta_y_i^k = x^k - y_{i,R}^k
            Delta_x^k   = sum_{i in S^k} (w_i / p_i^k) * Delta_y_i^k
            x^{k+1}     = x^k - eta_g * Delta_x^k

        Args:
            global_state_dict: state_dict model global saat ini (x^k).
            client_updates: list of dict {
                "state_dict": {"classifier.1.weight": Tensor, "classifier.1.bias": Tensor},
                "client_weight": float (w_i),
                "sampling_prob": float (p_i^k),
            }
            eta_g: global step size (default 1.0).
        """
        return fl_compute_aocs_fedavg(
            global_state_dict=global_state_dict,
            client_updates=client_updates,
            eta_g=eta_g,
        )

    def FederatedAveragingAOCS(self, client_updates: list[dict], eta_g: float = 1.0) -> bool:
        print(f"Memulai Federated Averaging AOCS (eta_g={eta_g}, selected={len(client_updates)})...")
        if not client_updates:
            print("AOCS S^k kosong: model global tidak berubah.")
            return True

        new_global_state_dict = self.compute_aocs_fedavg_state_dict(
            global_state_dict=self.model.state_dict(),
            client_updates=client_updates,
            eta_g=eta_g,
        )
        self.model.load_state_dict(new_global_state_dict)
        self.model.eval()
        print("Federated Averaging AOCS selesai. Memperbarui model global...")

        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.saveClassifierParams())
        except RuntimeError:
            asyncio.run(self.saveClassifierParams())
        return True

    def convertWeightsToAOCSUpdates(self, weightRecord: list[dict]) -> list[dict]:
        updates = []
        for weight in weightRecord:
            weight_tensor = torch.tensor(weight["weights"], dtype=torch.float32)
            bias_tensor = torch.tensor(weight["bias"], dtype=torch.float32)
            updates.append(
                {
                    "state_dict": {
                        "classifier.1.weight": weight_tensor,
                        "classifier.1.bias": bias_tensor,
                    },
                    "client_weight": float(weight["client_weight"]),
                    "sampling_prob": float(weight["sampling_prob"]),
                }
            )
        return updates

    def saveTorchModel(self, object_name="models/model.pth"):
        if self.s3_service is None : 
            torch.save(self.model, f'model/model.pth')
        else:
            buffer = io.BytesIO()
            torch.save(self.model, buffer)
            self.s3_service.upload_obj(buffer=buffer , bucket=self.s3_service.bucket_name, object_name=object_name)

    async def saveClassifierParams(self) -> bool:
        mobile_state_dict = self.model.state_dict()

        mobile_weights = mobile_state_dict["classifier.1.weight"].tolist()
        mobile_bias = mobile_state_dict["classifier.1.bias"].tolist()

        savedClassifier = await self.classifierParamService.createNewClassifierParam(
            ClassifierParamModel(weights=mobile_weights, bias=mobile_bias), globalModelInfoService=self.globalModelInfoService
        )
        return savedClassifier


    def saveBackboneModel(self):
        self.model.to("cpu")
        self.backbone = nn.Sequential(self.model.features, self.model.avgpool)
        scripted_backbone = torch.jit.script(self.backbone)
        
        with tempfile.NamedTemporaryFile(suffix=".ptl", delete=True) as tmp:
            temp_path = tmp.name
            
            scripted_backbone._save_for_lite_interpreter(temp_path)
            
            if self.s3_service:
                with open(temp_path, 'rb') as f:
                    self.s3_service.s3_client.upload_fileobj(
                        f,
                        self.s3_service.bucket_name,
                        "models/backbone.ptl", 
                        ExtraArgs={"ContentType": "application/octet-stream"}
                    )
                print("✅ Backbone model (.ptl) berhasil diunggah ke S3.")
            else:
                scripted_backbone._save_for_lite_interpreter("model/backbone.ptl")
                print("⚠️ S3 Service tidak tersedia, file tidak diunggah.")


    def getBackboneModdel(self):
        if self.backboneBuffer : 
            self.backboneBuffer.seek(0)
            return self.backboneBuffer
        if self.s3_service:
            buffer = self.s3_service.download_obj(self.s3_service.bucket_name, "models/backbone.ptl")
            buffer.seek(0)
            return buffer
        return None


    def evaluateModel(self, progress_callback=None):
        self.model.eval()
        dataloader = dataset_loader("dataset", batch_size=32, img_size=224, shuffle=True, mode="test")[0]["test"]
        try:
            total_batches = len(dataloader)
        except TypeError:
            total_batches = 0
        loss_fn = nn.CrossEntropyLoss()
        
        device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
        print(f"Using device: {device} for evaluation")
        
        model = self.model.to(device)

        count = 0
        total_accuracy = 0.0
        total_loss = 0.0
        total_samples = 0  # <--- Tambahkan counter untuk melacak total sampel data asli
        labels = []

        all_preds = []
        all_targets = []

        with torch.no_grad():
            for data, target in dataloader:
                count += 1
                print(f"Evaluating batch {count}...")
                if progress_callback and total_batches > 0:
                    pct = 15 + int((count / total_batches) * 70)
                    progress_callback(pct, f"Evaluating batch {count}/{total_batches}...")
                data = data.to(device)
                target = target.to(device)
                
                output = model(data)
                loss = loss_fn(output, target)                
                preds = output.argmax(dim=1)
                
                # --- PERUBAHAN DI SINI ---
                # Kalikan rata-rata loss batch dengan jumlah sampel riil di batch tersebut
                total_loss += loss.item() * data.size(0)
                total_samples += data.size(0)  # Akumulasikan jumlah data yang diproses
                # -------------------------
                
                all_preds.extend(preds.cpu().numpy())
                all_targets.extend(target.cpu().numpy())
                
                accuracy = (preds == target).float().mean().item()
                total_accuracy += accuracy
                print(accuracy)
                    
        # --- PERUBAHAN DI SINI ---
        # Bagi dengan total_samples (508), bukan dengan total batch (16)
        loss = total_loss / total_samples if total_samples > 0 else 0.0
        # -------------------------
        
        final_accuracy = total_accuracy / count if count > 0 else 0.0
        cm = confusion_matrix(all_targets, all_preds)
        self.model.to("cpu")
        confusion_matrix_obj = ConfusionMatrix(cm.tolist())
        accuracy_list = confusion_matrix_obj.getAccuracy()
        f1_score_list = confusion_matrix_obj.getF1Score()
        error_rate_list = confusion_matrix_obj.getErrorRate()
        
        return {
            "accuracy": final_accuracy,
            "f1_score": sum(f1_score_list)/len(f1_score_list) if len(f1_score_list) > 0 else 0,
            "error_rate": sum(error_rate_list)/len(error_rate_list) if len(error_rate_list) > 0 else 0,
            "confusion_matrix": cm.tolist(), 
            "loss" : loss,  # Sekarang nilai loss ini akan sinkron dengan val loss dari train_model
            "timestamp": get_current_timestamp() 
        }
        


    def predict(self, img_t):
        # Load gambar
      
        img_t = self.transform(img_t).unsqueeze(0)  # Tambahkan batch dimension

        with torch.no_grad():
            output = self.model(img_t)
            _, predicted = torch.max(output, 1)

        label = ["Plastik", "Kertas", "Kaca", "Logam", "Kardus","Sampah "]

        print("Predicted class index:", predicted.item(), "Label:", label[predicted.item()])

        return "Predicted class index:", predicted.item(), "Label:", label[predicted.item()]


    def convertWeightsToTensor(self, weightRecord):
        client_state_dict_list = []
    
        for weight in weightRecord: 
            raw_weights = weight["weights"]
            raw_bias = weight["bias"]
            num_sample = weight["num_data"]

            weight_tensor = torch.tensor(raw_weights, dtype=torch.float32) 
            bias_tensor = torch.tensor(raw_bias, dtype=torch.float32)

            partial_state_dict = {
                "classifier.1.weight": weight_tensor,
                "classifier.1.bias": bias_tensor
            }

            client_state_dict_list.append((partial_state_dict, num_sample))

        return client_state_dict_list
# GlobalModel()


