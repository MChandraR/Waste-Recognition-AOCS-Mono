import torch

# 1. Definisikan ulang class-nya sementara agar torch.load bisa membaca file lama
class _EvalOnlyBN:
    def __init__(self, module): self.module = module
    def __call__(self, module=None, mode=True): return self.module

# 2. Load model yang error tadi
model_path = "CL_Best_Model_AdamW_Clean_correct_ulang_200_epochs_1e-7+linear_probe_v3_best_reduced_9055acc.pth"
model = torch.load(model_path, map_location="cpu", weights_only=False)

# 3. Hapus modifikasi .train kustom agar kembali menggunakan fungsi bawaan PyTorch
for name, module in model.named_modules():
    if hasattr(module, 'train') and module.__class__.__name__ == 'BatchNorm2d':
        # Menghapus monkey-patching _EvalOnlyBN
        if 'train' in module.__dict__:
            del module.__dict__['train'] 

# 4. Set model langsung ke mode evaluasi selamanya untuk production
model.eval()

# 5. Simpan menjadi model baru yang "Bersih"
torch.save(model, "model_fixed_production.pth")
print("✅ Model berhasil dibersihkan untuk Uvicorn!")