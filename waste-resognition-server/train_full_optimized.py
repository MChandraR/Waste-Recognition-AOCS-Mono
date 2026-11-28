import torch
import torch.nn as nn
import torch.optim as optim
import os
import copy
import time
import numpy as np
from torchvision import datasets, transforms, models
from torch.utils.data import DataLoader
from sklearn.metrics import classification_report, confusion_matrix

# ==========================================
# 1. DATASET LOADER (DIOPTIMALKAN)
# ==========================================
def dataset_loader(data_dir, batch_size=32, img_size=224):
    mean = [0.485, 0.456, 0.406]
    std = [0.229, 0.224, 0.225]

    data_transforms = {
        "train": transforms.Compose([
            transforms.Resize((img_size, img_size)),
            # FITUR BARU: Augmentasi lebih kuat untuk menangani imbalance data
            transforms.RandomHorizontalFlip(),
            transforms.RandomVerticalFlip(p=0.2),
            transforms.RandomRotation(15),
            transforms.ColorJitter(brightness=0.2, contrast=0.2),
            transforms.ToTensor(),
            transforms.Normalize(mean=mean, std=std)
        ]),
        "val": transforms.Compose([
            transforms.Resize((img_size, img_size)),
            transforms.CenterCrop((img_size, img_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=mean, std=std)
        ]),
        "test": transforms.Compose([
            transforms.Resize((img_size, img_size)),
            transforms.CenterCrop((img_size, img_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=mean, std=std)
        ])
    }

    splits = ["train", "val", "test"]
    
    image_datasets = {
        x: datasets.ImageFolder(os.path.join(data_dir, x), transform=data_transforms[x])
        for x in splits
    }

    # PINNED MEMORY & WORKERS: Mempercepat transfer data ke GPU/MPS
    dataloaders = {
        x: DataLoader(
            image_datasets[x], 
            batch_size=batch_size, 
            shuffle=(True if x == "train" else False),
            num_workers=4,
            pin_memory=True if torch.cuda.is_available() else False
        )
        for x in splits
    }

    class_names = image_datasets["train"].classes
    dataset_sizes = {x: len(image_datasets[x]) for x in splits}

    # FITUR BARU: Hitung bobot kelas otomatis berdasarkan jumlah sampel train
    targets = image_datasets["train"].targets
    class_counts = np.bincount(targets)
    total_samples = len(targets)
    
    # Rumus Inverse Frequency Weighting
    class_weights = total_samples / (len(class_counts) * class_counts)
    class_weights_tensor = torch.FloatTensor(class_weights)

    print(f"✅ Dataset loaded from {data_dir}")
    for x in splits:
        print(f"   - {x} size: {dataset_sizes[x]} images")
    print(f"   - Classes: {class_names}")
    print(f"   - Calculated Class Weights: {class_weights}\n") 
    
    return dataloaders, dataset_sizes, class_names, class_weights_tensor

# ==========================================
# 2. FUNGSI TRAINING & VALIDATION (DIOPTIMALKAN)
# ==========================================
def train_model(model, dataloaders, dataset_sizes, criterion, optimizer, scheduler, device, num_epochs=15, patience=5):
    since = time.time()
    
    best_model_wts = copy.deepcopy(model.state_dict())
    best_acc = 0.0
    
    # FITUR BARU: Early Stopping Tracker
    patience_counter = 0
    best_loss = float('inf')

    for epoch in range(num_epochs):
        print(f'Epoch {epoch+1}/{num_epochs}')
        print('-' * 10)

        for phase in ['train', 'val']:
            if phase == 'train':
                model.train() 
            else:
                model.eval()

            running_loss = 0.0
            running_corrects = 0

            for inputs, labels in dataloaders[phase]:
                inputs = inputs.to(device)
                labels = labels.to(device)

                optimizer.zero_grad()

                with torch.set_grad_enabled(phase == 'train'):
                    outputs = model(inputs)
                    _, preds = torch.max(outputs, 1)
                    loss = criterion(outputs, labels)

                    if phase == 'train':
                        loss.backward()
                        optimizer.step()

                running_loss += loss.item() * inputs.size(0)
                running_corrects += torch.sum(preds == labels.data)

            epoch_loss = running_loss / dataset_sizes[phase]
            epoch_acc = running_corrects.float() / dataset_sizes[phase]     
            
            # FITUR BARU: Dynamic LR Step berdasarkan performa Epoch (jika memakai ReduceLROnPlateau)
            if phase == 'val':
                scheduler.step(epoch_loss)
                current_lr = optimizer.param_groups[0]['lr']
                print(f'{phase.capitalize()} Loss: {epoch_loss:.4f} Acc: {epoch_acc:.4f} | LR: {current_lr:.6f}')
            else:
                print(f'{phase.capitalize()} Loss: {epoch_loss:.4f} Acc: {epoch_acc:.4f}')

            # Save model terbaik berdasarkan Accuracy atau Loss
            if phase == 'val':
                if epoch_acc > best_acc:
                    best_acc = epoch_acc
                    best_model_wts = copy.deepcopy(model.state_dict())
                
                # FITUR BARU: Logika Early Stopping
                if epoch_loss < best_loss:
                    best_loss = epoch_loss
                    patience_counter = 0  # reset counter jika ada perbaikan loss
                else:
                    patience_counter += 1

        print()
        
        # Trigger Early Stopping jika model tidak berkembang
        if patience_counter >= patience:
            print(f"🛑 Early stopping dipicu pada epoch {epoch+1} karena tidak ada penurunan Loss validasi.")
            break

    time_elapsed = time.time() - since
    print(f'✅ Training complete in {time_elapsed // 60:.0f}m {time_elapsed % 60:.0f}s')
    print(f'🏆 Best Validation Accuracy: {best_acc:4f}')

    model.load_state_dict(best_model_wts)
    return model

# ==========================================
# 3. FUNGSI EVALUASI (TESTING)
# ==========================================
def evaluate_model(model, test_dataloader, class_names, device):
    print("\n=== MEMULAI EVALUASI PADA DATA TEST ===")
    model.eval()
    
    all_preds = []
    all_targets = []
    
    with torch.no_grad():
        for inputs, labels in test_dataloader:
            inputs = inputs.to(device)
            labels = labels.to(device)
            
            outputs = model(inputs)
            _, preds = torch.max(outputs, 1)
            
            all_preds.extend(preds.cpu().numpy())
            all_targets.extend(labels.cpu().numpy())
            
    print("\n=== CLASSIFICATION REPORT ===")
    print(classification_report(all_targets, all_preds, target_names=class_names))

# ==========================================
# 4. MAIN EXECUTION (PIPELINE)
# ==========================================
if __name__ == '__main__':
    device = torch.device("mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu")
    print(f"🚀 Menggunakan device: {device}\n")

    # 1. Load Data & Ambil Tensor Bobot Kelas
    data_dir = "dataset" 
    dataloaders, dataset_sizes, class_names, class_weights = dataset_loader(data_dir, batch_size=32, img_size=224)
    num_classes = len(class_names)

    # 2. Inisialisasi Model
    print("Membangun model EfficientNet-B0...")
    model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1)
    
    num_ftrs = model.classifier[1].in_features
    model.classifier[1] = nn.Linear(num_ftrs, num_classes)
    
    model = model.to(device)
    class_weights = class_weights.to(device) # Pindahkan bobot ke device

    # 3. Setup Loss Function dengan Weighted Label & Dinamic Optimizer
    # MODIFIKASI: Loss function sekarang tahu kelas mana yang minoritas
    criterion = nn.CrossEntropyLoss(weight=class_weights)
    
    # OPTIMASI LR: Memulai dengan LR sedikit lebih tinggi karena dibantu scheduler
    optimizer = optim.AdamW(model.parameters(), lr=1e-4, weight_decay=1e-2)

    # FITUR BARU: Dynamic Learning Rate Optimizer (ReduceLROnPlateau)
    # Menurunkan LR secara otomatis sebesar 0.1x jika Loss Val mandek selama 2 epoch
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', factor=0.1, patience=2)

    # 4. Mulai Proses Training & Validation dengan Early Stopping (patience=5)
    EPOCHS = 25
    model = train_model(model, dataloaders, dataset_sizes, criterion, optimizer, scheduler, device, num_epochs=EPOCHS, patience=5)

    # 5. Evaluasi Model pada Data Test
    evaluate_model(model, dataloaders["test"], class_names, device)

    # 6. Simpan Model Terbaik
    save_path = "matang2.pth"
    torch.save(model, save_path)
    print(f"\n💾 Model berhasil disimpan di: {save_path}")