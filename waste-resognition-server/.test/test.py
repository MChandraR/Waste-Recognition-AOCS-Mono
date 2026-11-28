import asyncio
import time
import aiohttp

# ==================== KONFIGURASI ====================
# URL = "https://api-siobe.duckdns.org/api/v1/curriculums/019c8e0e-b86c-7021-b7a4-a0c313da3dd2/rekap-obe"  # Ganti dengan URL endpoint server Anda
URL = "http://localhost:8000/api/v1/curriculums/019c8e0e-b86c-7021-b7a4-a0c313da3dd2/rekap-obe"  # Ganti dengan URL endpoint server Anda
BEARER_TOKEN = "297|VK66LhVPJvXuQ8UW12mfR6csBtKJDCjdGXdqdNoUf8dc6d8b"       # Ganti dengan token akses Anda

TOTAL_REQUESTS = 1000000   # Total permintaan yang ingin dikirim
CONCURRENCY = 1000        # Jumlah request bersamaan/paralel (konkurensi)
# ====================================================

headers = {
    "Authorization": f"Bearer {BEARER_TOKEN}",
    "Content-Type": "application/json",
}

stats = {"success": 0, "failed": 0, "status_codes": {}}


async def send_request(session, sem, request_id):
    """Mengirim satu HTTP Request dengan pembatas konkurensi (Semaphore)."""
    async with sem:
        try:
            start = time.perf_counter()
            # Gunakan session.post() jika endpoint membutuhkan HTTP POST
            async with session.get(URL, headers=headers) as response:
                await response.read()  # Membaca body response
                elapsed = time.perf_counter() - start

                status = response.status
                stats["status_codes"][status] = (
                    stats["status_codes"].get(status, 0) + 1
                )

                if 200 <= status < 300:
                    stats["success"] += 1
                else:
                    stats["failed"] += 1

                print(
                    f"[Request #{request_id}] Status: {status} | Waktu: {elapsed:.3f}s"
                )

        except Exception as e:
            stats["failed"] += 1
            print(f"[Request #{request_id}] Error: {e}")


async def main():
    print(
        f"Memulai pengujian beban ke: {URL}"
    )
    print(
        f"Total Request: {TOTAL_REQUESTS} | Konkurensi Maksimal: {CONCURRENCY}\n"
    )

    sem = asyncio.Semaphore(CONCURRENCY)
    start_time = time.perf_counter()

    # Batasi koneksi jaringan pada ClientSession
    connector = aiohttp.TCPConnector(limit=CONCURRENCY)
    async with aiohttp.ClientSession(connector=connector) as session:
        tasks = [send_request(session, sem, i + 1) for i in range(TOTAL_REQUESTS)]
        await asyncio.gather(*tasks)

    total_time = time.perf_counter() - start_time
    rps = TOTAL_REQUESTS / total_time if total_time > 0 else 0

    # Laporan Hasil Pengujian
    print("\n" + "=" * 40)
    print("      RINGKASAN HASIL PENGUJIAN      ")
    print("=" * 40)
    print(f"Total Waktu Exec     : {total_time:.2f} detik")
    print(f"Throughput (RPS)     : {rps:.2f} req/detik")
    print(f"Berhasil (2xx)       : {stats['success']}")
    print(f"Gagal/Error          : {stats['failed']}")
    print("Rincian Status Code  :")
    for code, count in stats["status_codes"].items():
        print(f"  - HTTP {code}: {count} request")
    print("=" * 40)


if __name__ == "__main__":
    # Persiapan dependency: pip install aiohttp
    asyncio.run(main())