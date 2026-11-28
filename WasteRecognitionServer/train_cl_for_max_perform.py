import torch
import torch.nn as nn
import torch.optim as optim
import os
import copy
import time
from torchvision import datasets, transforms
from torch.utils.data import DataLoader
from sklearn.metrics import classification_report

# ==========================================
# 1. DATASET LOADER (NO AUGMENTATION)
# ==========================================
def dataset_loader(data_dir, batch_size=32, img_size=224):
    # Standar normalisasi ImageNet
    mean = [0.485, 0.456, 0.406]
    std = [0.229, 0.224, 0.225]
    
    # Transformasi tunggal untuk semua fase (karena dataset sudah pre-augmented)
    base_transform = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=mean, std=std)
    ])

    # Memuat langsung dari masing-masing folder
    train_dir = os.path.join(data_dir, "train")
    val_dir = os.path.join(data_dir, "test")
    test_dir = os.path.join(data_dir, "test")

    train_data = datasets.ImageFolder(train_dir, transform=base_transform)
    val_data = datasets.ImageFolder(val_dir, transform=base_transform)
    test_data = datasets.ImageFolder(test_dir, transform=base_transform)

    # OPTIMASI HARDWARE: Menggunakan num_workers=4 dan pin_memory=True agar transfer ke GPU ngebut
    kwargs = {'batch_size': batch_size, 'num_workers': 4, 'pin_memory': True}
    
    dataloaders = {
        "train": DataLoader(train_data, shuffle=True, **kwargs),
        "val": DataLoader(val_data, shuffle=False, **kwargs),
        "test": DataLoader(test_data, shuffle=False, **kwargs)
    }

    dataset_sizes = {
        "train": len(train_data),
        "val": len(val_data),
        "test": len(test_data)
    }

    class_names = train_data.classes

    print(f"✅ Dataset loaded successfully from {data_dir}")
    print(f"   - Train (Pre-augmented) size: {dataset_sizes['train']} images")
    print(f"   - Val size: {dataset_sizes['val']} images")
    print(f"   - Test size: {dataset_sizes['test']} images")
    print(f"   - Classes: {class_names}\n")

    return dataloaders, dataset_sizes, class_names

# ==========================================
# 2. FUNGSI TRAINING & VALIDATION WITH EARLY STOPPING & AMP
# ==========================================
def train_model(model, dataloaders, dataset_sizes, criterion, optimizer, scheduler, device, num_epochs=25, patience=5):
    since = time.time()
    best_model_wts = copy.deepcopy(model.state_dict())
    best_acc = 0.0
    best_epoch = 0
    
    # Early Stopping Tracker
    patience_counter = 0
    best_loss = float('inf')
    
    # FP16 Mixed Precision (AMP) untuk mempercepat proses training di GPU tanpa mengorbankan akurasi
    scaler = torch.amp.GradScaler('cuda') if device.type == 'cuda' else None

    for epoch in range(num_epochs):
        print(f'Epoch {epoch+1}/{num_epochs}')
        print('-' * 10)
        
        for phase in ['train', 'val']:
            if phase == 'train':
                # Mengunci statistik Batch Normalization di backbone, hanya melatih head classifier
                model.eval() 
                model.classifier.train()             
            else:
                model.eval()

            running_loss = 0.0
            running_corrects = 0

            for inputs, labels in dataloaders[phase]:
                inputs = inputs.to(device, non_blocking=True)
                labels = labels.to(device, non_blocking=True)
                
                optimizer.zero_grad()

                with torch.set_grad_enabled(phase == 'train'):
                    with torch.amp.autocast('cuda', enabled=(scaler is not None)):
                        outputs = model(inputs)
                        _, preds = torch.max(outputs, 1)
                        loss = criterion(outputs, labels)

                    if phase == 'train':
                        if scaler:
                            scaler.scale(loss).backward()
                            scaler.step(optimizer)
                            scaler.update()
                        else:
                            loss.backward()
                            optimizer.step()

                running_loss += loss.item() * inputs.size(0)
                running_corrects += torch.sum(preds == labels.data)

            epoch_loss = running_loss / dataset_sizes[phase]
            epoch_acc = running_corrects.float() / dataset_sizes[phase]

            # Aksi Cetak Log dan Update Scheduler
            if phase == 'val':
                if scheduler is not None:
                    # ReduceLROnPlateau membutuhkan metrik loss validasi untuk memantau kejenuhan
                    scheduler.step(epoch_loss)
                current_lr = optimizer.param_groups[0]['lr']
                print(f'{phase.capitalize()} Loss: {epoch_loss:.4f} Acc: {epoch_acc:.4f} | LR: {current_lr:.8f}')
            else:
                print(f'{phase.capitalize()} Loss: {epoch_loss:.4f} Acc: {epoch_acc:.4f}')

            # Logika Penyimpanan Model Terbaik & Perhitungan Early Stopping (Fase Validasi)
            if phase == 'val':
                if epoch_acc > best_acc:
                    best_acc = epoch_acc
                    best_model_wts = copy.deepcopy(model.state_dict())
                    best_epoch = epoch + 1
                
                # Logika Early Stopping berdasarkan penurunan Loss Validasi
                if epoch_loss < best_loss:
                    best_loss = epoch_loss
                    patience_counter = 0  # Reset counter jika loss validasi membaik
                else:
                    patience_counter += 1
        print()

        # Trigger pemutusan latihan jika model mengalami stagnasi/overfitting
        if patience_counter >= patience:
            print(f"🛑 Early stopping dipicu pada epoch {epoch+1} karena tidak ada penurunan Loss validasi.")
            break

    time_elapsed = time.time() - since
    print(f'✅ Training complete in {time_elapsed // 60:.0f}m {time_elapsed % 60:.0f}s')
    print(f'🏆 Best Validation Accuracy: {best_acc:.4f} (Epoch {best_epoch})')

    model.load_state_dict(best_model_wts)
    return model

# ==========================================
# 3. FUNGSI EVALUASI (TESTING)
# ==========================================
def evaluate_model(model, test_dataloader, class_names, device):
    print("\n=== MEMULAI EVALUASI PADA DATA TEST ===")
    model.eval()
    all_preds, all_targets = [], []
    
    with torch.no_grad():
        for inputs, labels in test_dataloader:
            inputs = inputs.to(device, non_blocking=True)
            outputs = model(inputs)
            _, preds = torch.max(outputs, 1)
            
            all_preds.extend(preds.cpu().numpy())
            all_targets.extend(labels.numpy())
            
    print("\n=== CLASSIFICATION REPORT ===")
    print(classification_report(all_targets, all_preds, target_names=class_names))

# ==========================================
# 4. MAIN EXECUTION
# ==========================================
if __name__ == '__main__':
    device = torch.device("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu")
    print(f"🚀 Menggunakan device: {device}\n")

    # 1. Load Data
    data_dir = "client_dataset/dataset_rekap/"
    dataloaders, dataset_sizes, class_names = dataset_loader(data_dir, batch_size=32)
    
    # 2. Load Model 
    model = torch.load("baseline_fl2.pth", weights_only=False).to(device)
    
    # 3. Setup Loss, Optimizer, dan Dynamic Scheduler
    criterion = nn.CrossEntropyLoss()
  
    optimizer = optim.AdamW(model.parameters(), lr=1e-5, weight_decay=1e-7)
    
    # Dynamic Learning Rate Optimizer (ReduceLROnPlateau)
    # Menurunkan LR sebesar 0.1x jika Loss Val mandek selama 2 epoch berturut-turut
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', factor=0.1, patience=2)

    # 4. Mulai Training dengan konfigurasi batas maksimal 200 Epoch & Early Stopping (patience=5)
    EPOCHS = 200
    model = train_model(model, dataloaders, dataset_sizes, criterion, optimizer, scheduler, device, num_epochs=EPOCHS, patience=5)

    # 5. Evaluasi Akhir pada Data Test
    evaluate_model(model, dataloaders["test"], class_names, device)

    # 6. Simpan Model Terbaik hasil Finetuning
    torch.save(model, "CL_Best_Model_AdamW_Clean_correct_ulang_200_epochs_1e-4.pth")