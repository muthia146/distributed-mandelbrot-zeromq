import time
import numpy as np
from PIL import Image
from multiprocessing import Pool, cpu_count

# --- KONFIGURASI (100% IDENTIK DENGAN MASTER & WORKER) ---
WIDTH, HEIGHT = 2000, 2000
TILE_SIZE = 100
MAX_ITER = 1000

def get_color(iters, max_iter):
    if iters == max_iter:
        return (0, 0, 0)
    r = (iters * 15) % 256
    g = (iters * 5) % 256
    b = (iters * 8) % 256
    return (r, g, b)

def compute_tile_single(task):
    """Menghitung 1 tile (100x100) dengan rumus identik worker.py."""
    x_start, y_start, size = task['x'], task['y'], task['size']
    tile_array = np.zeros((size, size, 3), dtype=np.uint8)
    
    for row_idx in range(size):
        y_pixel = y_start + row_idx
        c_im = (y_pixel / HEIGHT) * 3.0 - 1.5
        
        for col_idx in range(size):
            x_pixel = x_start + col_idx
            c_re = (x_pixel / WIDTH) * 3.0 - 2.0
            c = complex(c_re, c_im)
            z = 0.0j
            iters = 0
            while abs(z) <= 2.0 and iters < MAX_ITER:
                z = z * z + c
                iters += 1
            tile_array[row_idx, col_idx] = get_color(iters, MAX_ITER)
            
    return (x_start, y_start, size, tile_array)

def build_tasks():
    tasks = []
    for y in range(0, HEIGHT, TILE_SIZE):
        for x in range(0, WIDTH, TILE_SIZE):
            tasks.append({'x': x, 'y': y, 'size': TILE_SIZE})
    return tasks

def save_canvas(results, filename):
    canvas = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
    for x, y, size, tile in results:
        canvas[y:y+size, x:x+size] = tile
    Image.fromarray(canvas, mode='RGB').save(filename)

if __name__ == '__main__':
    tasks = build_tasks()
    num_cores = cpu_count()
    
    print("=" * 65)
    print(f"BENCHMARK LOKAL MANDELBROT ({WIDTH}x{HEIGHT}, MAX_ITER={MAX_ITER})")
    print(f"Total Tugas: {len(tasks)} Tiles | Logical CPU Core: {num_cores} Core")
    print("=" * 65)

    # ---------------------------------------------------------
    # 1. PENGUJIAN SEQUENTIAL (1 CORE)
    # ---------------------------------------------------------
    print("\n[1/2] Menjalankan Sequential Processing (1 Core)...")
    t0 = time.time()
    seq_results = []
    for i, t in enumerate(tasks, 1):
        seq_results.append(compute_tile_single(t))
        if i % 50 == 0 or i == len(tasks):
            print(f"      Progress Sequential: {i}/{len(tasks)} tile...")
    seq_time = time.time() - t0
    save_canvas(seq_results, "mandelbrot_sequential.png")
    print(f"      -> Selesai dalam: {seq_time:.2f} detik")

    # ---------------------------------------------------------
    # 2. PENGUJIAN LOCAL PARALLEL (MULTIPROCESSING 1 LAPTOP)
    # ---------------------------------------------------------
    print(f"\n[2/2] Menjalankan Local Parallel Processing ({num_cores} Core)...")
    t1 = time.time()
    with Pool(processes=num_cores) as pool:
        par_results = pool.map(compute_tile_single, tasks)
    par_time = time.time() - t1
    save_canvas(par_results, "mandelbrot_local_parallel.png")
    print(f"      -> Selesai dalam: {par_time:.2f} detik")

    # ---------------------------------------------------------
    # 3. REKAPITULASI HASIL & METRIK
    # ---------------------------------------------------------
    speedup = seq_time / par_time
    efficiency = (speedup / num_cores) * 100

    print("\n" + "=" * 65)
    print("                 HASIL BENCHMARK LOKAL")
    print("=" * 65)
    print(f"Sequential (1 Core)           : {seq_time:.2f} detik")
    print(f"Local Parallel ({num_cores} Core)       : {par_time:.2f} detik")
    print("-" * 65)
    print(f"Speedup (Ts / Tp)             : {speedup:.2f}x lebih cepat")
    print(f"Efficiency ((S / Core) * 100) : {efficiency:.2f}%")
    print("=" * 65 + "\n")