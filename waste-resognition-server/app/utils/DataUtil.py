import base64
from bson import ObjectId
import numpy as np

def base64decode(data: str) -> bytes:
    return base64.b64decode(data)

def decode_bias(b64_string):
        # 1. Decode Base64 string menjadi bytes mentah
        # Hasilnya adalah urutan byte mesin, misal: b'\x00\x00\x80\x3f...'
        raw_bytes = base64.b64decode(b64_string)
        
        # 2. Ubah bytes menjadi Numpy Array (Float32)
        # PENTING: Gunakan np.frombuffer, JANGAN .decode('utf-8')
        np_array = np.frombuffer(raw_bytes, dtype=np.float32)
        
        # 3. Ubah ke List agar bisa direturn sebagai JSON (Serialisable)
        return np_array.tolist()

def decode_weights_2d(b64_string: str, rows: int, cols: int) -> list[list[float]]:
    """
    Mendecode Base64 string menjadi List 2 Dimensi (Matrix).
    
    :param b64_string: String Base64 dari Android/Client
    :param rows: Jumlah baris (misal: 6 untuk output class)
    :param cols: Jumlah kolom (misal: 1280 untuk input features)
    :return: List of List of Float
    """
    
    # 1. Decode Base64 string menjadi bytes mentah
    raw_bytes = base64.b64decode(b64_string)
    
    # 2. Ubah bytes menjadi Numpy Array Flat (1 Dimensi)
    # Pastikan tipe data sama dengan pengirim (biasanya float32)
    flat_array = np.frombuffer(raw_bytes, dtype=np.float32)
    
    # 3. Validasi Ukuran (Safety Check)
    # Cek apakah jumlah total angka cocok dengan dimensi yang diminta
    expected_size = rows * cols
    if flat_array.size != expected_size:
        raise ValueError(f"Size Mismatch! Data punya {flat_array.size} angka, tapi diminta {rows}x{cols}={expected_size}")

    # 4. RESHAPE: Mengubah array 1D menjadi 2D
    # Ini akan menyusun ulang array sesuai baris dan kolom
    reshaped_array = flat_array.reshape((rows, cols))
    
    # 5. Ubah ke List Python standar (agar serializable ke JSON/Database)
    return reshaped_array.tolist()

def pydantic_dict(obj):
    obj["id"] = str(obj["_id"])
    del obj["_id"]
    return obj

def mongo_to_dict(data):

    if data is None:
        return None
    
    # Jika data adalah list (hasil dari collection.find())
    if isinstance(data, list):
        return [mongo_to_dict(item) for item in data]
    
    # Jika data adalah dictionary (hasil dari collection.find_one())
    if isinstance(data, dict):
        result = data.copy()
        if "_id" in result and isinstance(result["_id"], ObjectId):
            result["_id"] = str(result["_id"])
        
        # Opsional: Jika ada field lain yang bertipe ObjectId, 
        # kamu bisa menambahkan loop di sini untuk konversi otomatis.
        return result
    
    return data