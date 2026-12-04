# Distributed Mandelbrot Fractal Renderer (ZeroMQ & Multiprocessing)

Proyek ini merupakan implementasi komputasi paralel dan terdistribusi untuk merender citra fraktal Mandelbrot berukuran **2000 x 2000 piksel** (400 *tiles* berukuran 100 x 100 piksel) menggunakan arsitektur **Master-Worker**. 

Sistem ini menerapkan mekanisme **Dynamic Load Balancing (Pull-Based)** untuk menangani heterogenitas spesifikasi perangkat serta **Fault Tolerance (Timeout 3 Detik)** untuk menangani kegagalan node *Worker*.

---

## Anggota Kelompok (Kelompok KPT)
- **Nabila Aprilianti Nuravifah** (NIM: 247006111028)
- **Muthia Anggraeni Rukmawan** (NIM: 247006111029)
- **Azalia Anindya Malya** (NIM: 247006111030)

---

## Struktur Berkas

* **`master.py`**  
  Node Master yang mengelola antrean tugas terpusat (`pending_tasks`), menerima pendaftaran node, mendistribusikan *tile* secara dinamis via soket `zmq.ROUTER`, memantau *timeout* (3 detik), dan menyusun hasil akhir menjadi `mandelbrot_final.png`.
* **`worker.py`**  
  Node Worker yang terhubung ke Master via soket `zmq.REQ`, secara aktif meminta tugas (*pull-based*), dan merender *tile* 100 x 100 piksel menggunakan pemrosesan paralel multi-core (`multiprocessing.Pool`).
* **`benchmark_lokal.py`**  
  Skrip pengujian independen pada 1 laptop untuk membandingkan pemrosesan sekuensial (1 *core*) vs paralel lokal (multi-core).

---

## Cara Menjalankan

### 1. Kebutuhan Dependensi
Pastikan Python 3.x dan pustaka pendukung sudah terinstal:
```bash
pip install pyzmq numpy
