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
# 1. DATASET LOADER (VERSI TANPA SPLIT)
# ==========================================
def dataset_loader(data_dir, batch_size=32, img_size=224):
    mean = [0.485, 0.456, 0.406]
    std = [0.229, 0.224, 0.225]

    # Transformasi standar: Hanya Resize, ToTensor, dan Normalize
    transform = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=mean, std=std)
    ])

    # Memuat langsung dari folder train, val, dan test
    image_datasets = {
        x: datasets.ImageFolder(os.path.join(data_dir, "test" if idx == 1 else x), transform=transform)
        for idx,x in enumerate(["train", "val", "test"])
    }

    # Membuat DataLoader
    dataloaders = {
        x: DataLoader(
            image_datasets[x], 
            batch_size=batch_size, 
            shuffle=(True if x == "train" else False), 
            num_workers=2
        )
        for x in ["train", "val", "test"]
    }

    dataset_sizes = {x: len(image_datasets[x]) for x in ["train", "val", "test"]}
    class_names = image_datasets["train"].classes

    print(f"✅ Dataset loaded from {data_dir}")
    for x in ["train", "val", "test"]:
        print(f"   - {x} size: {dataset_sizes[x]} images")
    print(f"   - Classes: {class_names}\n") 
    
    return dataloaders, dataset_sizes, class_names

# ==========================================
# 2. FUNGSI TRAINING & VALIDATION
# ==========================================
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
                model.eval()  # Tetap eval untuk BN, train untuk classifier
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

        model_state.append(copy.deepcopy(model.state_dict()))

    if not os.path.exists("model/cl"):
        os.makedirs("model/cl", exist_ok=True)

    for idx, state in enumerate(model_state):
        model.load_state_dict(state)
        print("State", idx)
        torch.save(model, f"model/cl/model_state_epoch_{idx+1}.pth")
        
    time_elapsed = time.time() - since
    print(f'✅ Training complete in {time_elapsed // 60:.0f}m {time_elapsed % 60:.0f}s')
    print(f'🏆 Best Validation Accuracy: {best_acc:4f}')

    model.load_state_dict(best_model_wts)
    return model

# ==========================================
# 3. FUNGSI EVALUASI
# ==========================================
def evaluate_model(model, test_dataloader, class_names, device):
    print("\n=== MEMULAI EVALUASI PADA DATA TEST ===")
    model.eval()
    all_preds, all_targets = [], []
    
    with torch.no_grad():
        for inputs, labels in test_dataloader:
            inputs, labels = inputs.to(device), labels.to(device)
            outputs = model(inputs)
            _, preds = torch.max(outputs, 1)
            all_preds.extend(preds.cpu().numpy())
            all_targets.extend(labels.cpu().numpy())
            
    print(classification_report(all_targets, all_preds, target_names=class_names))

# ==========================================
# 4. MAIN EXECUTION
# ==========================================
if __name__ == '__main__':
    device = torch.device("mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu")
    
    data_dir = "client_dataset/dataset_rekap" 
    dataloaders, dataset_sizes, class_names = dataset_loader(data_dir, batch_size=32)

    print("Membangun model EfficientNet-B0...")
    model = torch.load("baseline_fl2.pth", weights_only=False)
    model = model.to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.SGD(model.parameters(), lr=0.001)

    model = train_model(model, dataloaders, dataset_sizes, criterion, optimizer, device, num_epochs=5)
    evaluate_model(model, dataloaders["test"], class_names, device)
    
    torch.save(model, "CL_Best_Model-Fair-Epochs5-w0-baseontest.pth")