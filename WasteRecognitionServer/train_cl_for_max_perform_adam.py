import torch
import torch.nn as nn
import torch.optim as optim
import os
import copy
import time
from torchvision import datasets, transforms
from torch.utils.data import DataLoader
from sklearn.metrics import classification_report
from collections import Counter

# ==========================================
# 1. DATASET LOADER (TIDAK DIUBAH)
# ==========================================
def dataset_loader(data_dir, batch_size=32, img_size=224):
    mean = [0.485, 0.456, 0.406]
    std  = [0.229, 0.224, 0.225]
    base_transform = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=mean, std=std)
    ])

    test_transform = transforms.Compose([
        transforms.Resize(img_size),
        transforms.CenterCrop(img_size),
        transforms.ToTensor(),  
        transforms.Normalize(mean=mean, std=std)
    ])
    train_dir = os.path.join(data_dir, "train")
    val_dir   = os.path.join(data_dir, "test")
    test_dir  = os.path.join(data_dir, "test")

    train_data = datasets.ImageFolder(train_dir, transform=base_transform)
    val_data   = datasets.ImageFolder(val_dir,   transform=test_transform)
    test_data  = datasets.ImageFolder(test_dir,  transform=test_transform)

    kwargs = {'batch_size': batch_size, 'num_workers': 2, 'pin_memory': True}
    dataloaders = {
        "train": DataLoader(train_data, shuffle=True,  **kwargs),
        "val":   DataLoader(val_data,   shuffle=False, **kwargs),
        "test":  DataLoader(test_data,  shuffle=False, **kwargs)
    }
    dataset_sizes = {
        "train": len(train_data),
        "val":   len(val_data),
        "test":  len(test_data)
    }
    class_names = train_data.classes

    print(f"✅ Dataset loaded from {data_dir}")
    print(f"   Train: {dataset_sizes['train']} | Val: {dataset_sizes['val']} | Test: {dataset_sizes['test']}\n")
    print("📊 DISTRIBUSI JUMLAH SAMPEL PER KELAS:")
    train_counts = Counter(train_data.targets)
    val_counts   = Counter(val_data.targets)
    test_counts  = Counter(test_data.targets)
    print(f"{'Nama Kelas':<20} | {'Train':<8} | {'Val':<8} | {'Test':<8}")
    print("-" * 53)
    for idx, class_name in enumerate(class_names):
        print(f"{class_name:<20} | {train_counts[idx]:<8} | {val_counts[idx]:<8} | {test_counts[idx]:<8}")
    print()
    return dataloaders, dataset_sizes, class_names


# ==========================================
# 2. FREEZE BACKBONE (TIDAK DIUBAH)
# ==========================================
class _EvalOnlyBN:
    """Wrapper agar BN backbone selalu eval, tidak bisa balik ke train mode."""
    def __init__(self, module):
        self.module = module
    def __call__(self, module=None, mode=True):
        return self.module  # selalu kembalikan module tanpa ubah mode

def freeze_backbone(model):
    frozen_count  = 0
    trained_count = 0

    for name, param in model.named_parameters():
        if 'classifier' not in name:
            param.requires_grad = False
            frozen_count += 1
        else:
            param.requires_grad = True
            trained_count += 1

    # Gunakan class yang bisa di-pickle, bukan lambda
    for name, module in model.named_modules():
        if 'classifier' not in name and isinstance(
                module, (nn.BatchNorm1d, nn.BatchNorm2d)):
            module.eval()
            module.train = _EvalOnlyBN(module)  # ← fix di sini

    print(f"🔒 Backbone frozen : {frozen_count} params")
    print(f"🎯 Head trainable  : {trained_count} params\n")


# ==========================================
# 3. LR RANGE FINDER
# Jalankan ini SEBELUM training utama untuk
# temukan lr optimal secara empiris.
# ==========================================
def find_lr(model, dataloader, criterion, device,
            start_lr=1e-7, end_lr=1e-1, num_iter=100):
    """
    Learning Rate Range Test (Smith, 2017).
    Naikkan lr secara eksponensial tiap batch, catat loss-nya.
    LR optimal = titik SEBELUM loss mulai meledak.
    """
    print("🔍 Menjalankan LR Range Test...")
    model_state  = copy.deepcopy(model.state_dict())
    trainable    = filter(lambda p: p.requires_grad, model.parameters())
    optimizer_lr = optim.AdamW(trainable, lr=start_lr, weight_decay=1e-4)

    mult   = (end_lr / start_lr) ** (1 / num_iter)
    lr_    = start_lr
    losses = []
    lrs    = []
    best_loss_lr = float('inf')
    avg_loss = 0.0
    beta = 0.98  # smoothing

    data_iter = iter(dataloader)
    model.eval()

    for i in range(num_iter):
        try:
            inputs, labels = next(data_iter)
        except StopIteration:
            data_iter = iter(dataloader)
            inputs, labels = next(data_iter)

        # Aktifkan head
        model.classifier.train()

        inputs = inputs.to(device, non_blocking=True)
        labels = labels.to(device, non_blocking=True)

        optimizer_lr.zero_grad()
        with torch.amp.autocast('cuda', enabled=(device.type == 'cuda')):
            outputs = model(inputs)
            loss    = criterion(outputs, labels)

        # Smoothed loss
        avg_loss = beta * avg_loss + (1 - beta) * loss.item()
        smoothed = avg_loss / (1 - beta ** (i + 1))

        lrs.append(lr_)
        losses.append(smoothed)

        if smoothed < best_loss_lr:
            best_loss_lr = smoothed

        # Stop jika loss sudah 4x dari best
        if i > 10 and smoothed > 4 * best_loss_lr:
            print(f"   Loss diverged di iter {i}, berhenti.")
            break

        loss.backward()
        optimizer_lr.step()

        # Update lr
        lr_ *= mult
        for pg in optimizer_lr.param_groups:
            pg['lr'] = lr_

    # Kembalikan model ke state awal (LR finder tidak boleh mengubah bobot)
    model.load_state_dict(model_state)

    # Cari LR dengan gradien paling negatif (penurunan loss paling curam)
    min_grad_idx = None
    if len(losses) > 2:
        grads = [losses[i+1] - losses[i] for i in range(len(losses)-1)]
        min_grad_idx = grads.index(min(grads))

    print("\n📈 LR Range Test Results:")
    print(f"   {'Iter':<6} {'LR':<12} {'Smoothed Loss':<15}")
    print("   " + "-" * 35)
    step = max(1, len(lrs) // 15)
    for i in range(0, len(lrs), step):
        marker = " ◀ REKOMENDASI" if min_grad_idx and i == min_grad_idx else ""
        print(f"   {i:<6} {lrs[i]:<12.2e} {losses[i]:<15.4f}{marker}")

    if min_grad_idx:
        recommended_lr = lrs[min_grad_idx]
        print(f"\n✅ LR Rekomendasi: {recommended_lr:.2e}")
        print(f"   (Gunakan nilai ini di optimizer utama)\n")
        return recommended_lr

    return 1e-4  # fallback


# ==========================================
# 4. TRAINING — LINEAR PROBING FINAL
# ==========================================
def train_model(model, dataloaders, dataset_sizes, criterion, optimizer,
                scheduler, device, num_epochs=25, patience=5):
    since          = time.time()
    best_model_wts = copy.deepcopy(model.state_dict())
    best_loss      = float('inf')
    best_acc       = 0.0
    best_epoch     = 0
    patience_counter = 0

    scaler = torch.amp.GradScaler('cuda') if device.type == 'cuda' else None

    for epoch in range(num_epochs):
        print(f'Epoch {epoch+1}/{num_epochs}')
        print('-' * 10)

        for phase in ['train', 'val']:
            if phase == 'train':
                model.eval()
                model.classifier.train()
            else:
                model.eval()

            running_loss     = 0.0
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
                        scheduler.step()

                running_loss     += loss.item() * inputs.size(0)
                running_corrects += torch.sum(preds == labels.data)

            epoch_loss = running_loss / dataset_sizes[phase]
            epoch_acc  = running_corrects.float() / dataset_sizes[phase]

            if phase == 'val':
                current_lr = optimizer.param_groups[0]['lr']
                print(f'Val   Loss: {epoch_loss:.4f} Acc: {epoch_acc:.4f} | LR: {current_lr:.2e}')

                if epoch_loss < best_loss :
                    best_loss      = epoch_loss
                    best_acc       = epoch_acc
                    best_model_wts = copy.deepcopy(model.state_dict())
                    best_epoch     = epoch + 1
                    patience_counter = 0
                    print(f"   💾 Best model updated (loss={best_loss:.4f}, acc={best_acc:.4f})")
                else:
                    patience_counter += 1
            else:
                print(f'Train Loss: {epoch_loss:.4f} Acc: {epoch_acc:.4f}')

        print()
        if patience_counter >= patience:
            print(f"🛑 Early stopping epoch {epoch+1}.")
            break

    elapsed = time.time() - since
    print(f'✅ Selesai dalam {elapsed//60:.0f}m {elapsed%60:.0f}s')
    print(f'🏆 Best Val Loss: {best_loss:.4f} | Acc: {best_acc:.4f} (Epoch {best_epoch})')
    model.load_state_dict(best_model_wts)
    return model


# ==========================================
# 5. EVALUASI (TIDAK DIUBAH)
# ==========================================
def evaluate_model(model, test_dataloader, class_names, device):
    print("\n=== EVALUASI DATA TEST ===")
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
# 6. MAIN EXECUTION
# ==========================================
if __name__ == '__main__':
    device = torch.device(
        "cuda" if torch.cuda.is_available() else
        "mps"  if torch.backends.mps.is_available() else
        "cpu"
    )
    print(f"🚀 Device: {device}\n")

    data_dir = "client_dataset/dataset_rekap"
    dataloaders, dataset_sizes, class_names = dataset_loader(data_dir, batch_size=32)

    model = torch.load(
        "baseline_fl2.pth",
        weights_only=False
    ).to(device)

    freeze_backbone(model)

    # Label smoothing tetap dipakai
    criterion = nn.CrossEntropyLoss(label_smoothing=0.1)

    # ── STEP 1: Jalankan LR Range Test dulu ──────────────────────
    # Ini akan print tabel dan merekomendasikan lr optimal.
    # Setelah dapat angkanya, bisa hardcode di bawah untuk run berikutnya.
    # recommended_lr = find_lr(
    #     model, dataloaders["train"], criterion, device,
    #     start_lr=1e-7, end_lr=1e-1, num_iter=150
    # )

    recommended_lr = 1.65e-05  # ← ganti dengan hasil LR Range Test jika sudah tahu

    # ── STEP 2: Training dengan lr hasil range test ───────────────
    # Gunakan recommended_lr, atau hardcode jika sudah tahu nilainya
    # Contoh: recommended_lr = 3e-4
    trainable_params = list(filter(lambda p: p.requires_grad, model.parameters()))
    optimizer = optim.AdamW(trainable_params, lr=recommended_lr, weight_decay=1e-4)

    # OneCycleLR: warmup → peak → anneal dalam 1 siklus
    # Lebih halus dari CosineWarmRestarts untuk head yang sudah semi-konvergen
    scheduler = optim.lr_scheduler.OneCycleLR(
        optimizer,
        max_lr=recommended_lr,
        epochs=100,
        steps_per_epoch=len(dataloaders["train"]),        # karena .step() dipanggil per-epoch
        pct_start=0.2,            # 10% epoch untuk warmup
        anneal_strategy='cos',
        final_div_factor=1e4      # lr akhir = max_lr / 1e4
    )

    model = train_model(
        model, dataloaders, dataset_sizes,
        criterion, optimizer, scheduler, device,
        num_epochs=100,
        patience=15
    )

    evaluate_model(model, dataloaders["test"], class_names, device)

    torch.save(
        model,
        "CL_Best_Model_AdamW_Clean_correct_ulang_200_epochs_1e-7+linear_probe_v3_best_reduced_.pth"
    )