import torch
import torch.nn as nn
import torch.optim as optim
import os
import copy
import time
from torchvision import datasets, transforms, models
from torch.utils.data import DataLoader, Subset, ConcatDataset
from sklearn.metrics import classification_report, confusion_matrix

# ==========================================
# 1. DATASET LOADER
# ==========================================
def dataset_loader(data_dir, batch_size=32, img_size=224, num_workers=0, val_split=0.2):
    mean = [0.485, 0.456, 0.406]
    std = [0.229, 0.224, 0.225]
  # --- 2. Transformasi Augmentasi Khusus ---
    fill_value = tuple([int(x * 255) for x in mean])
    angles = [30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330]
    rotation_options = [transforms.RandomRotation(degrees=(a, a), fill=fill_value) for a in angles]

    # --- 1. Transformasi Dasar ---
    data_transforms = {
        "train": transforms.Compose([
            transforms.Resize((img_size, img_size)),
            # transforms.RandomHorizontalFlip(),
            # transforms.RandomRotation(15), 
            transforms.ToTensor(),
            transforms.Normalize(mean=mean, std=std)
        ]),
        "val": transforms.Compose([
            transforms.Resize((img_size, img_size)),
            transforms.RandomChoice([
                transforms.RandomHorizontalFlip(p=1.0),
                transforms.RandomVerticalFlip(p=1.0),
                transforms.RandomChoice(rotation_options),            
                transforms.RandomResizedCrop(
                    img_size, 
                    scale=(0.8, 1.0), 
                    ratio=(0.75, 1.33)
                ),
            ]),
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


    augment_transform = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.RandomChoice([
            # transforms.RandomHorizontalFlip(p=1.0),
            # transforms.RandomVerticalFlip(p=1.0),
            transforms.RandomChoice(rotation_options),            
            # transforms.RandomResizedCrop(
            #     img_size, 
            #     scale=(0.8, 1.0), 
            #     # ratio=(0.75, 1.33)
            # ),
        ]),
        transforms.ToTensor(),
        transforms.Normalize(mean=mean, std=std)
    ])

    # --- 3. Memuat ImageFolder ---
    train_dir = os.path.join(data_dir, "train")
    val_dir = os.path.join(data_dir, "test")
    full_train_dataset = datasets.ImageFolder(train_dir, transform=data_transforms["train"])
    full_val_dataset = datasets.ImageFolder(val_dir, transform=data_transforms["val"])
    full_aug_dataset = datasets.ImageFolder(train_dir, transform=augment_transform)

    # --- 4. Memisahkan Index 80% Train dan 20% Val ---
    num_total_train = len(full_train_dataset)
    split_size = int(val_split * num_total_train)

    # Menggunakan seed agar index pemotongan konsisten
    generator = torch.Generator().manual_seed(42) 
    indices = torch.randperm(num_total_train, generator=generator).tolist()
    
    val_idx = indices[:split_size]
    train_idx = indices[split_size:]

    # --- 5. Membuat Subset untuk mencegah Data Leakage ---
    train_base_data = Subset(full_train_dataset, train_idx)
    val_data = Subset(full_val_dataset, val_idx)
    
    # PENTING: Hanya aplikasikan augmentasi pada data yang masuk ke 80% train
    train_aug_data = Subset(full_aug_dataset, train_idx) 

    # --- 6. Menggabungkan Train Dasar dan Train Augmented ---
    final_train_data = ConcatDataset([train_base_data, train_aug_data])

    # --- 7. Memuat Data Test ---
    test_dir = os.path.join(data_dir, "test")
    test_data = datasets.ImageFolder(test_dir, transform=data_transforms["test"])

    # --- 8. Setup DataLoaders ---
    splits = ["train", "val", "test"]
    image_datasets = {
        "train": final_train_data,
        "val": val_data,
        "test": test_data
    }

    dataloaders = {
        x: DataLoader(
            image_datasets[x], 
            batch_size=batch_size, 
            shuffle=(True if x == "train" else False), 
            num_workers=2
        )
        for x in splits
    }

    class_names = full_train_dataset.classes
    dataset_sizes = {x: len(image_datasets[x]) for x in splits}

    print(f"✅ Dataset loaded from {data_dir}")
    print(f"   - Total base train data: {len(train_base_data)}")
    print(f"   - Total augmented data appended: {len(train_aug_data)}")
    for x in splits:
        print(f"   - {x} (total dalam loader) size: {dataset_sizes[x]} images")
    print(f"   - Classes: {class_names}\n") 
    
    return dataloaders, dataset_sizes, class_names
# ==========================================
# 2. FUNGSI TRAINING & VALIDATION
# ==========================================
import time
import copy
import torch

def train_model(model, dataloaders, dataset_sizes, criterion, optimizer, device, num_epochs=10):
    since = time.time()
    
    best_model_wts = copy.deepcopy(model.state_dict())
    best_acc = 0.0
    model_state = []

    for epoch in range(num_epochs):
        print(f'Epoch {epoch+1}/{num_epochs}')
        print('-' * 10)

        for phase in ['train', 'val']:
            if phase == 'train':
                # MODIFIKASI: 
                # Set seluruh model ke mode evaluasi untuk mengunci statistik Batch Normalization di backbone
                model.eval()  
                # Set HANYA classifier ke mode training (agar Dropout di classifier tetap jalan)
                model.classifier.train() 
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

                    # Backward pass & optimasi hanya pada parameter yang masuk ke optimizer (classifier)
                    if phase == 'train':
                        loss.backward()
                        optimizer.step()

                running_loss += loss.item() * inputs.size(0)
                running_corrects += torch.sum(preds == labels.data)

            epoch_loss = running_loss / dataset_sizes[phase]
            epoch_acc = running_corrects.float() / dataset_sizes[phase]     
            
            print(f'{phase.capitalize()} Loss: {epoch_loss:.4f} Acc: {epoch_acc:.4f}')

            if phase == 'val' and epoch_acc > best_acc:
                best_acc = epoch_acc
                best_model_wts = copy.deepcopy(model.state_dict())

        model_state.append(model.state_dict())
        print()

    for idx, state in enumerate(model_state):
        model.load_state_dict(state)
        torch.save(model, f"model/cl/model_state_epoch_{idx+1}.pth")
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
    # for pred in all_targets:
    #     print(pred)
    print(classification_report(all_targets, all_preds, target_names=class_names))

# ==========================================
# 4. MAIN EXECUTION (PIPELINE)
# ==========================================
if __name__ == '__main__':
    # Setup Device (Mendukung MPS untuk Mac M-series, CUDA, atau CPU)
    device = torch.device("mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu")
    print(f"🚀 Menggunakan device: {device}\n")

    # 1. Load Data
    data_dir = "client_dataset/dataset_rekap" # Pastikan struktur folder: dataset/train, dataset/val, dataset/test
    dataloaders, dataset_sizes, class_names = dataset_loader(data_dir, batch_size=32, img_size=224)
    num_classes = len(class_names)

    # 2. Inisialisasi Model (Contoh: Menggunakan EfficientNet-B0)
    print("Membangun model EfficientNet-B0...")
    # Menggunakan weights=models.EfficientNet_B0_Weights.DEFAULT menggantikan pretrained=True yang sudah deprecated
    # model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1)
    model = torch.load("baseline_fl2.pth", weights_only=False)
    
    # Modifikasi layer klasifikasi terakhir (Classifier Head) agar sesuai dengan jumlah kelas dataset kita
    # num_ftrs = model.classifier[1].in_features
    # model.classifier[1] = nn.Linear(num_ftrs, num_classes)
    
    model = model.to(device)

    # 3. Setup Loss Function dan Optimizer
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.SGD(model.parameters(), lr=0.001)

    # 4. Mulai Proses Training & Validation
    EPOCHS = 5
    model = train_model(model, dataloaders, dataset_sizes, criterion, optimizer, device, num_epochs=EPOCHS)

    # 5. Evaluasi Model pada Data Test
    evaluate_model(model, dataloaders["test"], class_names, device)

    # 6. Simpan Model
    # Praktik terbaik di PyTorch adalah menyimpan state_dict() daripada seluruh object model
    save_path = "CL_Best_Model-Fair-Epochs5-w0.pth"
    torch.save(model, save_path)
    # print(f"\n💾 Model berhasil disimpan di: {save_path}")
    
    # (Opsional) Jika ingin menyimpan keseluruhan object model seperti cara Anda sebelumnya:
    # torch.save(model, "full_model.pth")