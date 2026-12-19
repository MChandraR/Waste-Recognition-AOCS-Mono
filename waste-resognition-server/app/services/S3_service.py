import boto3
from botocore.exceptions import NoCredentialsError, ClientError
import io
from botocore.client import Config
import os
from pathlib import Path

class S3Service:
    def __init__(self, aws_access_key, aws_secret_key, region_name='us-east-1', bucket_name = "waste-recognition-bucket"):
        """
        Inisialisasi koneksi S3 menggunakan kredensial eksplisit.
        """

        print(region_name, bucket_name)
        my_config = Config(
            signature_version='s3v4',
            region_name=region_name,
            s3={'addressing_style': 'virtual'} # Ini memaksa format bucket.s3.region...
        )
        self.bucket_name = bucket_name
        if aws_access_key and aws_secret_key:
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=aws_access_key,
                aws_secret_access_key=aws_secret_key,
                region_name=region_name,
                config=my_config
            )
        else :
            print("Akses key dan secret tidak. tersedia")
            self.s3_client = boto3.client("s3", config = my_config, region_name=region_name)

    def upload_file(self, file_name, bucket, object_name=None):
        """
        Upload file ke bucket S3.
        """
        if object_name is None:
            object_name = file_name
        
        try:
            self.s3_client.upload_file(file_name, bucket, object_name)
            print(f"✅ File {file_name} berhasil diunggah ke {bucket}/{object_name}")
            return True
        except FileNotFoundError:
            print("❌ File tidak ditemukan.")
            return False
        except NoCredentialsError:
            print("❌ Kredensial tidak valid.")
            return False
        except ClientError as e:
            print(f"❌ Terjadi kesalahan: {e}")
            return False
        
    
    def upload_obj(self, buffer, bucket, object_name):
        if bucket is None : bucket = self.bucket_name
        try:
            buffer.seek(0)
            
            self.s3_client.upload_fileobj(
                buffer, 
                bucket, 
                object_name,
                ExtraArgs={"ContentType": "application/octet-stream"}
            )
            print(f"✅ Model berhasil diunggah ke s3://{bucket}/{object_name}")
            return True
        except Exception as e:
            print(f"❌ Gagal upload model ke S3: {e}")
            return False

    def download_file(self, bucket, object_name, file_name):
        """
        Download file dari bucket S3 ke lokal.
        """
        try:
            self.s3_client.download_file(bucket, object_name, file_name)
            print(f"✅ File {object_name} berhasil diunduh sebagai {file_name}")
            return True
        except ClientError as e:
            if e.response['Error']['Code'] == "404":
                print("❌ Objek tidak ditemukan di S3.")
            else:
                print(f"❌ Terjadi kesalahan: {e}")
            return False
        
    def download_obj(self, bucket, object_name):
        try:
            buffer = io.BytesIO()
            self.s3_client.download_fileobj(bucket, object_name, buffer)
            buffer.seek(0) # Kembalikan kursor ke awal
            return buffer
        except Exception as e:
            print(f"❌ Gagal mengambil model: {e}")
            return None
        
    def download_directory(self, s3_folder, local_dir, bucket=None):
        """
        Mendownload semua file dari folder S3 ke direktori lokal secara rekursif.
        """
        if bucket is None:
            bucket = self.bucket_name
        
        try:
            # Pastikan folder lokal ada
            Path(local_dir).mkdir(parents=True, exist_ok=True)
            
            # Paginator digunakan jika file dalam folder sangat banyak (>1000)
            paginator = self.s3_client.get_paginator('list_objects_v2')
            operation_parameters = {'Bucket': bucket, 'Prefix': s3_folder}
            
            print(f"📂 Memulai download dari s3://{bucket}/{s3_folder} ke {local_dir}...")
            
            file_count = 0
            for page in paginator.paginate(**operation_parameters):
                if 'Contents' not in page:
                    print("⚠️ Folder kosong atau tidak ditemukan.")
                    return False

                for obj in page['Contents']:
                    s3_key = obj['Key']
                    
                    # Abaikan jika key adalah folder itu sendiri (diakhiri '/')
                    if s3_key.endswith('/'):
                        continue
                    
                    # Tentukan path lokal (menjaga struktur sub-folder)
                    relative_path = os.path.relpath(s3_key, s3_folder)
                    local_file_path = os.path.join(local_dir, relative_path)
                    
                    # Buat sub-direktori lokal jika ada
                    os.makedirs(os.path.dirname(local_file_path), exist_ok=True)
                    
                    # Download file
                    self.s3_client.download_file(bucket, s3_key, local_file_path)
                    print(f"  - Diunduh: {s3_key}")
                    file_count += 1

            print(f"✅ Selesai! {file_count} file berhasil diunduh ke {local_dir}.")
            return True

        except Exception as e:
            print(f"❌ Gagal mendownload folder: {e}")
            return False

    def copy_object(self, source_key, dest_key, source_bucket=None, dest_bucket=None):
        """
        Menyalin objek S3 dari satu lokasi/nama ke lokasi/nama baru (bisa dalam bucket yang sama atau berbeda).
        """
        if source_bucket is None: source_bucket = self.bucket_name
        if dest_bucket is None: dest_bucket = self.bucket_name

        try:
            copy_source = {
                'Bucket': source_bucket,
                'Key': source_key
            }
            
            self.s3_client.copy_object(
                CopySource=copy_source,
                Bucket=dest_bucket,
                Key=dest_key
            )
            print(f"✅ Objek berhasil disalin dari s3://{source_bucket}/{source_key} ke s3://{dest_bucket}/{dest_key}")
            return True
        except ClientError as e:
            print(f"❌ Kesalahan S3 saat menyalin objek: {e}")
            return False
        except Exception as e:
            print(f"❌ Gagal menyalin objek: {e}")
            return False

    def copy_prefix(self, source_prefix: str, dest_prefix: str, bucket=None) -> int:
        """Copy all objects under source_prefix to dest_prefix. Returns count copied."""
        if bucket is None:
            bucket = self.bucket_name
        src = source_prefix.rstrip("/") + "/"
        dst = dest_prefix.rstrip("/") + "/"
        copied = 0
        paginator = self.s3_client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=bucket, Prefix=src):
            for obj in page.get("Contents", []):
                key = obj["Key"]
                if key.endswith("/"):
                    continue
                rel = key[len(src):]
                dest_key = f"{dst}{rel}"
                if self.copy_object(key, dest_key, source_bucket=bucket, dest_bucket=bucket):
                    copied += 1
        return copied

    def move_prefix(self, source_prefix: str, dest_prefix: str, bucket=None) -> int:
        """Move all objects under source_prefix to dest_prefix (copy + delete). Returns count moved."""
        if bucket is None:
            bucket = self.bucket_name
        src = source_prefix.rstrip("/") + "/"
        dst = dest_prefix.rstrip("/") + "/"
        moved = 0
        paginator = self.s3_client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=bucket, Prefix=src):
            for obj in page.get("Contents", []):
                key = obj["Key"]
                if key.endswith("/"):
                    continue
                rel = key[len(src):]
                dest_key = f"{dst}{rel}"
                if self.copy_object(key, dest_key, source_bucket=bucket, dest_bucket=bucket):
                    self.s3_client.delete_object(Bucket=bucket, Key=key)
                    moved += 1
        return moved