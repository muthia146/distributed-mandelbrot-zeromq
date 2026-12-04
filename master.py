import time
import ast
import numpy as np
import zmq
from PIL import Image
import threading

WIDTH, HEIGHT = 2000, 2000
TILE_SIZE = 100
TIMEOUT = 3

canvas = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)

context = zmq.Context()
socket_zmq = context.socket(zmq.ROUTER)
socket_zmq.bind("tcp://*:5555")

pending_tasks = []
for y in range(0, HEIGHT, TILE_SIZE):
    for x in range(0, WIDTH, TILE_SIZE):
        pending_tasks.append({'x': x, 'y': y, 'size': TILE_SIZE})

in_progress = {}
total_tasks = len(pending_tasks)
completed = 0

worker_stats = {}

start_computation = False

def wait_for_start():
    global start_computation
    input("\n[TOMBOL MASTER] >>> Tekan ENTER kapan saja untuk MEMULAI distribusi tugas! <<<\n\n")
    start_computation = True
    print("[MASTER] Memulai pengiriman tugas ke semua Worker yang terhubung...")

threading.Thread(target=wait_for_start, daemon=True).start()

print(f"[MASTER] Sistem Ruang Tunggu Aktif. Menunggu Worker bergabung...")
start_time = None

while completed < total_tasks:
    try:
        msg_parts = socket_zmq.recv_multipart(flags=zmq.NOBLOCK)
        worker_id = msg_parts[0]
        msg_type = msg_parts[2].decode('utf-8')

        if msg_type == "REGISTER":
            laptop_name = msg_parts[3].decode('utf-8')
            if worker_id not in worker_stats:
                worker_stats[worker_id] = {
                    'name': laptop_name,
                    'completed': 0,
                    'failed': 0,
                    'active_time': 0.0,
                    'status': 'Terdaftar'
                }
                print(f"[DAFTAR] Worker '{laptop_name}' berhasil terhubung! (Total: {len(worker_stats)} node)")
            socket_zmq.send_multipart([worker_id, b"", b"ACK"])

        elif msg_type == "READY":
            if not start_computation:
                socket_zmq.send_multipart([worker_id, b"", b"WAIT"])
            else:
                if start_time is None:
                    start_time = time.time()
                
                if worker_id not in worker_stats:
                    worker_stats[worker_id] = {
                        'name': f"Node-{worker_id[-4:].hex()}",
                        'completed': 0,
                        'failed': 0,
                        'active_time': 0.0,
                        'status': 'Aktif'
                    }

                if pending_tasks:
                    task = pending_tasks.pop(0)
                    in_progress[worker_id] = (task, time.time())
                    worker_stats[worker_id]['status'] = 'Berhasil / Aktif'
                    socket_zmq.send_multipart([worker_id, b"", b"TASK", str(task).encode('utf-8')])
                else:
                    socket_zmq.send_multipart([worker_id, b"", b"DONE", b""])
                
        elif msg_type == "RESULT":
            task_str = msg_parts[3].decode('utf-8')
            task_info = ast.literal_eval(task_str)
            
            size = task_info['size']
            tile_data = np.frombuffer(msg_parts[4], dtype=np.uint8).reshape((size, size, 3))
            
            x, y = task_info['x'], task_info['y']
            canvas[y:y+size, x:x+size] = tile_data
            
            completed += 1
            now = time.time()
            
            if worker_id in in_progress:
                _, task_start_time = in_progress[worker_id]
                duration = now - task_start_time
                if worker_id in worker_stats:
                    worker_stats[worker_id]['completed'] += 1
                    worker_stats[worker_id]['active_time'] += duration
                    worker_stats[worker_id]['status'] = 'Berhasil / Aktif'
                del in_progress[worker_id]
            
            w_name = worker_stats[worker_id]['name'] if worker_id in worker_stats else worker_id[-4:]
            print(f"[MASTER] Menerima tile {completed}/{total_tasks} dari {w_name}")
            
            if pending_tasks:
                task = pending_tasks.pop(0)
                in_progress[worker_id] = (task, time.time())
                socket_zmq.send_multipart([worker_id, b"", b"TASK", str(task).encode('utf-8')])
            else:
                socket_zmq.send_multipart([worker_id, b"", b"DONE", b""])
                
    except zmq.Again:
        pass
    
    if start_computation:
        now = time.time()
        for wid, (tsk, st_time) in list(in_progress.items()):
            if now - st_time > TIMEOUT:
                w_name = worker_stats[wid]['name'] if wid in worker_stats else wid[-4:]
                print(f"[WARNING] Worker '{w_name}' TIMEOUT! Mengembalikan tugas ({tsk['x']},{tsk['y']}) ke antrean.")
                
                if wid in worker_stats:
                    worker_stats[wid]['failed'] += 1
                    worker_stats[wid]['status'] = 'Gagal (Timeout)'
                    
                pending_tasks.append(tsk)
                del in_progress[wid]

end_time = time.time()
total_execution_time = end_time - start_time

img = Image.fromarray(canvas, mode='RGB')
img.save("mandelbrot_final.png")

print("\n" + "="*80)
print("                       LAPORAN EKSEKUSI SISTEM TERDISTRIBUSI")
print("="*80)
print(f"{'Nama Perangkat':<25} | {'Status Akhir':<18} | {'Sukses':<6} | {'Gagal':<5} | {'Waktu Kerja':<12}")
print("-" * 80)

berhasil_count = 0
gagal_count = 0

for wid, stats in worker_stats.items():
    if stats['completed'] == 0:
        if stats['failed'] > 0:
            stats['status'] = 'Gagal Total'
        else:
            stats['status'] = 'Tidak Aktif (Putus)'
        gagal_count += 1
    elif stats['failed'] > 0 and stats['completed'] > 0:
        stats['status'] = 'Sempat Gagal'
        berhasil_count += 1
    else:
        berhasil_count += 1
        
    print(f"{stats['name']:<25} | {stats['status']:<18} | {stats['completed']:<6} | {stats['failed']:<5} | {stats['active_time']:.2f} dtk")

print("-" * 80)
print(f"Total Node Terdaftar   : {len(worker_stats)} Worker ({berhasil_count} Sukses, {gagal_count} Gagal Total)")
print(f"Total Tugas Selesai    : {completed}/{total_tasks} kepingan gambar")
print(f"Waktu Total Eksekusi   : {total_execution_time:.2f} detik")
print(f"Output File            : mandelbrot_final.png")
print("="*80 + "\n")