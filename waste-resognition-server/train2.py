import torch
import torch.nn as nn
import torch.optim as optim
import os
import copy
import time
from torchvision import datasets, transforms, models
from torch.utils.data import DataLoader, ConcatDataset
from sklearn.metrics import classification_report, confusion_matrix

# ==========================================
# 1. DATASET LOADER
# ==========================================
def dataset_loader(data_dir, batch_size=32, img_size=224, num_workers=2):
    mean = [0.485, 0.456, 0.406]
    std = [0.229, 0.224, 0.225]

    

    data_transforms = {
        "train": transforms.Compose([
            transforms.Resize((img_size, img_size)),
            transforms.RandomHorizontalFlip(),
            transforms.RandomRotation(15), # Tambahan augmentasi untuk variasi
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
    fill_value = tuple([int(x * 255) for x in mean])
    angles = [30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330]

    # Membuat daftar transformasi rotasi tunggal untuk setiap sudut
    rotation_options = [transforms.RandomRotation(degrees=(a, a), fill=fill_value) for a in angles]

# Transformasi augmentasi sesuai permintaan (Flip, Crop, Rotation)
    augment_transform = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.RandomChoice([
            # 1. Flip Horizontal
            transforms.RandomHorizontalFlip(p=1.0),
            
            # 2. Flip Vertical
            transforms.RandomVerticalFlip(p=1.0),
            
            # 3. Rotasi dengan Fill Edge
            # Kita gunakan expand=False agar ukuran tetap, 
            # dan fill harus diisi nilai (misal mean) jika tidak mendukung mode 'edge' langsung di beberapa versi
            transforms.RandomChoice(rotation_options),            
            # 4. Random Crop dengan Padding Mode 'edge'
            # Ini akan mengisi area kosong dengan piksel pinggir gambar
            transforms.RandomResizedCrop(
                img_size, 
                scale=(0.8, 1.0), 
                ratio=(0.75, 1.33)
            ),
        ]),
        # Jika rotasi masih menyisakan hitam, kita bisa paksa lewat fungsional atau 
        # memastikan orientasi objek sampah tetap terlihat natural.
        transforms.ToTensor(),
        transforms.Normalize(mean=mean, std=std)
    ])

    splits = ["train", "val", "test"]
    augmented_data = datasets.ImageFolder(os.path.join(data_dir, "train"), transform=augment_transform)
    
    image_datasets = {
        x: datasets.ImageFolder(os.path.join(data_dir, x), transform=data_transforms[x])
        for x in splits
    }

    for samp in datasets.ImageFolder(os.path.join(data_dir, "test")).samples:
        name = samp[0][-18:].find("/")
        #print(samp[0][-17+name:])

    dataloaders = {
        x: DataLoader(
            ConcatDataset([image_datasets[x], augmented_data] ) if x == "train" else image_datasets[x], 
            batch_size=batch_size, 
            shuffle=(True if x == "train" else False), 
            num_workers=num_workers
        )
        for x in splits
    }

    class_names = image_datasets["train"].classes
    dataset_sizes = {x: len(image_datasets[x]) for x in splits}
    print("Total augmented data", len(augmented_data))

    print(f"✅ Dataset loaded from {data_dir}")
    for x in splits:
        print(f"   - {x} size: {dataset_sizes[x]} images")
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

    for epoch in range(num_epochs):
        print(f'Epoch {epoch+1}/{num_epochs}')
        print('-' * 10)
        loss = 0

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
                    # print(preds.item(), labels.item())

                    # Backward pass & optimasi hanya pada parameter yang masuk ke optimizer (classifier)
                    if phase == 'train':
                        loss.backward()
                        optimizer.step()

                running_loss += loss.item() * inputs.size(0)
                running_corrects += torch.sum(preds == labels.data)

            epoch_loss = running_loss / dataset_sizes[phase]
            if True : loss = epoch_loss
            epoch_acc = running_corrects.float() / dataset_sizes[phase]     
            
            print(f'{phase.capitalize()} Loss: {epoch_loss:.4f} Acc: {epoch_acc:.4f}')

            if phase == 'val' and epoch_acc > best_acc:
                best_acc = epoch_acc
                best_model_wts = copy.deepcopy(model.state_dict())
        if epoch_loss < 0.2 : break
        print()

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
    data_dir = "All Data" # Pastikan struktur folder: dataset/train, dataset/val, dataset/test
    dataloaders, dataset_sizes, class_names = dataset_loader(data_dir, batch_size=16, img_size=224, num_workers=2)
    num_classes = len(class_names)

    # 2. Inisialisasi Model(Contoh: Menggunakan EfficientNet-B0)
    print("Membangun model EfficientNet-B0...")
    # Menggunakan weights=models.EfficientNet_B0_Weights.DEFAULT menggantikan pretrained=True yang sudah deprecated
    # model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.DEFAULT)
    model = torch.load("bestt.pth", weights_only=False)
    
    # Modifikasi layer klasifikasi terakhir (Classifier Head) agar sesuai dengan jumlah kelas dataset kita
    # num_ftrs = model.classifier[1].in_features
    # model.classifier[1] = nn.Linear(num_ftrs, num_classes)
    
    model = model.to(device)

    # 3. Setup Loss Function dan Optimizer
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.SGD(model.parameters(), lr=0.0001)

    # 4. Mulai Proses Training & Validation
    EPOCHS = 50
    model = train_model(model, dataloaders, dataset_sizes, criterion, optimizer, device, num_epochs=EPOCHS)

    # 5. Evaluasi Model pada Data Test
    evaluate_model(model, dataloaders["test"], class_names, device)

    # 6. Simpan Model
    # Praktik terbaik di PyTorch adalah menyimpan state_dict() daripada seluruh object model
    save_path = "cent_best_model_state.pth"
    torch.save(model, save_path)
    print(f"\n💾 Model berhasil disimpan di: {save_path}")
    
    # (Opsional) Jika ingin menyimpan keseluruhan object model seperti cara Anda sebelumnya:
    # torch.save(model, "full_model.pth")