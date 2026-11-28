import os
import cv2
import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
import matplotlib.pyplot as plt
from torchvision import models, transforms
from PIL import Image
from glob import glob

# ==========================================
# 1. DEFINISI CLASS GRAD-CAM
# ==========================================
class EfficientNetGradCAM:
    def __init__(self, model, target_layer):
        self.model = model
        self.target_layer = target_layer
        self.gradients = None
        self.activations = None
        self.hook_layers()
    
    def hook_layers(self):
        def forward_hook(module, input, output):
            self.activations = output.detach()
            
        def backward_hook(module, grad_input, grad_output):
            self.gradients = grad_output[0].detach()
            
        self.target_layer.register_forward_hook(forward_hook)
        self.target_layer.register_full_backward_hook(backward_hook)
        
    def generate_cam(self, input_tensor, class_idx=None):
        output = self.model(input_tensor)
        
        if class_idx is None:
            class_idx = torch.argmax(output, dim=1).item()
            
        self.model.zero_grad()
        target = output[0][class_idx]
        target.backward()
        
        weights = torch.mean(self.gradients, dim=(2, 3), keepdim=True)
        cam = torch.sum(weights * self.activations, dim=1).squeeze(0)
        
        cam = F.relu(cam)
        cam = cam - cam.min()
        cam = cam / (cam.max() + 1e-8)
        
        return cam.cpu().numpy(), class_idx

# ==========================================
# 2. HELPER UNTUK PROSES OVERLAY HEATMAP
# ==========================================
def get_gradcam_overlay(img_cv, heatmap):
    heatmap_resized = cv2.resize(heatmap, (img_cv.shape[1], img_cv.shape[0]))
    heatmap_colored = cv2.applyColorMap(np.uint8(255 * heatmap_resized), cv2.COLORMAP_JET)
    overlayed_img = cv2.addWeighted(img_cv, 0.6, heatmap_colored, 0.4, 0)
    return cv2.cvtColor(overlayed_img, cv2.COLOR_BGR2RGB)

# ==========================================
# 3. FUNGSI UTAMA UNTUK PROSES BATCH 2 MODEL
# ==========================================
def run_comparison_gradcam(model_path_1, model_path_2, test_dir, output_root, num_classes):
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}")
    
    # --- INSISIALISASI & LOAD MODEL 1 ---
    model1 = models.efficientnet_b0(weights=None)
    model1.classifier[1] = nn.Linear(model1.classifier[1].in_features, num_classes)
    state_dict1 = torch.load(model_path_1, map_location=device, weights_only=False)
    if hasattr(state_dict1, 'state_dict'): state_dict1 = state_dict1.state_dict()
    model1.load_state_dict(state_dict1)
    model1 = model1.to(device).eval()
    grad_cam1 = EfficientNetGradCAM(model1, model1.features[8])
    
    # --- INSISIALISASI & LOAD MODEL 2 ---
    model2 = models.efficientnet_b0(weights=None)
    model2.classifier[1] = nn.Linear(model2.classifier[1].in_features, num_classes)
    state_dict2 = torch.load(model_path_2, map_location=device, weights_only=False)
    if hasattr(state_dict2, 'state_dict'): state_dict2 = state_dict2.state_dict()
    model2.load_state_dict(state_dict2)
    model2 = model2.to(device).eval()
    grad_cam2 = EfficientNetGradCAM(model2, model2.features[8])
    
    # Preprocessing
    preprocess = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.CenterCrop(224),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    
    # Scan subfolders
    subfolders = sorted([f.name for f in os.scandir(test_dir) if f.is_dir()])
    print(f"Menemukan {len(subfolders)} folder label.\n")
    
    for folder in subfolders:
        current_input_folder = os.path.join(test_dir, folder)
        current_output_folder = os.path.join(output_root, folder)
        os.makedirs(current_output_folder, exist_ok=True)
        
        image_extensions = ('*.jpg', '*.jpeg', '*.png', '*.JPG', '*.JPEG', '*.PNG')
        image_paths = []
        for ext in image_extensions:
            image_paths.extend(glob(os.path.join(current_input_folder, ext)))
            
        print(f"Memproses folder [{folder}] - {len(image_paths)} gambar.")
        
        for img_path in image_paths:
            filename = os.path.basename(img_path)
            
            try:
                # Preprocess gambar input
                original_img = Image.open(img_path).convert('RGB')
                input_tensor = preprocess(original_img).unsqueeze(0).to(device)
                
                # Jalankan Grad-CAM untuk kedua model
                heatmap1, pred_class1 = grad_cam1.generate_cam(input_tensor, class_idx=None)
                heatmap2, pred_class2 = grad_cam2.generate_cam(input_tensor, class_idx=None)
                
                # Siapkan gambar dasar OpenCV
                img_cv = cv2.imread(img_path)
                img_cv = cv2.resize(img_cv, (224, 224))
                img_rgb = cv2.cvtColor(img_cv, cv2.COLOR_BGR2RGB)
                
                # Dapatkan hasil overlay masing-masing model
                overlay1 = get_gradcam_overlay(img_cv, heatmap1)
                overlay2 = get_gradcam_overlay(img_cv, heatmap2)
                
                # --- PLOTTING 3 GRID (1 Baris, 3 Kolom) ---
                fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(15, 5))
                
                # Grid 1: Original Image
                ax1.imshow(img_rgb)
                ax1.set_title("Original Image", fontsize=12, fontweight='bold')
                ax1.axis('off')
                
                # Grid 2: Model 1
                ax2.imshow(overlay1)
                ax2.set_title(f"Model 1 FL (Pred: {pred_class1})", fontsize=11)
                ax2.axis('off')
                
                # Grid 3: Model 2
                ax3.imshow(overlay2)
                ax3.set_title(f"Model 2 CL (Pred: {pred_class2})", fontsize=11)
                ax3.axis('off')
                
                # Simpan Hasil Perbandingan
                output_file_path = os.path.join(current_output_folder, f"compare_{filename}")
                plt.tight_layout()
                plt.savefig(output_file_path, bbox_inches='tight', dpi=150)
                plt.close(fig)
                
            except Exception as e:
                print(f"   [Gagal] {filename}: {str(e)}")
                
        print(f"✓ Selesai rekap folder {folder}\n")
        
    print(f"=== Selesai! Perbandingan disimpan di: '{output_root}' ===")

# ==========================================
# 4. KONFIGURASI DAN EKSEKUSI
# ==========================================
if __name__ == "__main__":
    # --- SESUAIKAN CONFIG PROYEKMU DI SINI ---
    MODEL_1_PATH = 'baseline_fl2.pth'      # Path Model 1
    MODEL_2_PATH = 'model/cl/model_fixed_production.pth'   # Path Model 2 (Performa berbeda)
    
    TEST_DATASET_DIR = 'dataset/test'
    OUTPUT_RESULTS_DIR = 'dataset/test_gradcam_comparison_baseline'    # Root folder output perbandingan baru
    TOTAL_CLASSES = 6
    # ----------------------------------------

    run_comparison_gradcam(
        model_path_1=MODEL_1_PATH,
        model_path_2=MODEL_2_PATH,
        test_dir=TEST_DATASET_DIR,
        output_root=OUTPUT_RESULTS_DIR,
        num_classes=TOTAL_CLASSES
    )