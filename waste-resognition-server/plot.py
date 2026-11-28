import matplotlib.pyplot as plt
import pandas as pd
import openpyxl

# Data Loss dari masing-masing konfigurasi
loss_data = [
[0.75716555],
[0.83299774, 0.2406922, 0.11082836, 0.068378195, 0.05138075],
[0.78555626, 0.25776857, 0.12246115, 0.06221986, 0.051771205, 0.036555868, 0.03825253, 0.03126622, 0.021985859, 0.022105712],
[0.7416274],
[0.7567101, 0.3052331, 0.18747689, 0.13367744, 0.10212181],
[0.758733, 0.30882087, 0.1880285, 0.13101678, 0.10192356, 0.08161451, 0.06829809, 0.060226846, 0.05206895, 0.0450661],
[0.8829131],
[0.8816244, 0.4010512, 0.2922269, 0.23203331, 0.18037912],
[0.8962187, 0.40030235, 0.28647494, 0.220328, 0.1814036, 0.15543397, 0.12914439, 0.113061816, 0.098510616, 0.087932505],
[1.0777407],
[1.0724969, 0.5790717, 0.45270112, 0.37189126, 0.3278557],
[1.0802467, 0.57828176, 0.4498116, 0.37519258, 0.32427722, 0.2872398, 0.2576982, 0.23460448, 0.21473283, 0.19789492],
[1.3117476],
[1.3056812, 0.77832514, 0.60794556, 0.5185915, 0.45992503],
[1.3086793, 0.78002805, 0.6094211, 0.51846504, 0.45927355, 0.4136916, 0.37962765, 0.35024813, 0.32689032, 0.30661595],
[1.5302924],
[1.5339283, 1.0317, 0.81901544, 0.7003884, 0.62367964],
[1.5316993, 1.0325044, 0.819618, 0.70207334, 0.62283623, 0.56703967, 0.5232391, 0.48912096, 0.4588834, 0.43521592],
[1.7424208],
[1.7414929, 1.3996819, 1.1884648, 1.0454147, 0.9417669],
[1.7402878, 1.4002529, 1.1895725, 1.0456927, 0.9417452, 0.86265063, 0.8003116, 0.7501479, 0.7083019, 0.67262137],
[1.8439142],
[1.8436426, 1.6242889, 1.4588727, 1.3301731, 1.2271864],
[1.8439773, 1.6245375, 1.4590675, 1.3303546, 1.2273295, 1.1426429, 1.0721344, 1.0123394, 0.9607677, 0.9164359],
[1.9028369],
[1.9032885, 1.7745746, 1.663935, 1.5676211, 1.485026],
[1.9033302, 1.7741438, 1.6644462, 1.5689237, 1.4858477, 1.4131868, 1.3481301, 1.2908461, 1.2393092, 1.1926128],
[1.9386618],
[1.9387373, 1.8838896, 1.8323464, 1.7838119, 1.7380656],
[1.938654, 1.883947, 1.8324019, 1.7838169, 1.738014, 1.6949581, 1.6542735, 1.6157966, 1.579409, 1.5449823],
[1.9519746],
[1.951922, 1.9236946, 1.8963652, 1.8697678, 1.8440279],
[1.951945, 1.9236746, 1.8963531, 1.8697613, 1.8440273, 1.8189901, 1.7948209, 1.7712128, 1.7483957, 1.7262506],
[1.9587181],
[1.9586678, 1.943955, 1.9296838, 1.9154418, 1.9014518],
[1.9587088, 1.9439677, 1.9295646, 1.915354, 1.9012849, 1.8875455, 1.8739188, 1.8605574, 1.8474852, 1.8345016],
]
# Konfigurasi Nama untuk Legend
labels = [f"Config {i+1}" for i in range(len(loss_data))]

plt.figure(figsize=(12, 7))

# Plotting setiap list data
for i, data in enumerate(loss_data):
    # if data[-1] > 0.004 : continue
    epochs = range(1, len(data) + 1)
    print(len(data) + 1)

    plt.plot(epochs, data, label=labels[i], marker='o', markersize=2, alpha=0.8)

plt.title("Perbandingan Training Loss dari Berbagai Konfigurasi", fontsize=14)
plt.xlabel("Epoch", fontsize=12)
plt.ylabel("Loss Value", fontsize=12)

# Gunakan skala logaritmik karena perbedaan range data sangat jauh 
# (Config 2 mencapai 6.5 sedangkan yang lain di bawah 0.1)
plt.yscale('log') 

plt.grid(True, which="both", ls="-", alpha=0.3)
plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small', ncol=1)
plt.tight_layout()

plt.show()

lrs = [0.1, 0.01, 0.001, 0.0001]
batches = [8, 16, 32]
epochs_list = [1,5, 10]

config_list = []
idx = 0
for lr in lrs:
    for batch in batches:
        for epoch in epochs_list:
            # Karena mungkin tidak semua config selesai, kita proteksi dengan try-except
            current_loss = loss_data[idx] if idx < len(loss_data) else []
            
            res = {
                "Config ID": idx + 1,
                "Learning Rate": lr,
                "Batch Size": batch,
                "Max Epoch": epoch,
                "Actual Epochs": len(current_loss),
                "Initial Loss": current_loss[0] if current_loss else None,
                "Final Loss": current_loss[-1] if current_loss else None,
                "Loss Reduction": current_loss[0] - current_loss[-1] if current_loss else None
            }
            config_list.append(res)
            idx += 1

# 4. Buat DataFrame
df = pd.DataFrame(config_list)

# 5. Simpan ke CSV dan Excel
df.to_csv("hasil_training_ai.csv", index=False)
df.to_excel("hasil_training_ai.xlsx", index=False)

print("File berhasil disimpan: hasil_training_ai.csv dan hasil_training_ai.xlsx")

# Menampilkan 10 hasil terbaik berdasarkan Final Loss terendah
print("\n--- 10 Konfigurasi Terbaik ---")
print(df.sort_values(by="Final Loss").head(10))