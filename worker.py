import zmq
import ast
import numpy as np
import multiprocessing
import socket as net_socket
import time

# --- KONFIGURASI WORKER ---
IP_MASTER = "10.113.2.179"  # IP Laptop Master
PORT = "5555"

WIDTH, HEIGHT = 2000, 2000
MAX_ITER = 1000

LAPTOP_NAME = net_socket.gethostname()

def get_color(iters, max_iter):
    if iters == max_iter:
        return (0, 0, 0)
    r = (iters * 15) % 256
    g = (iters * 5) % 256
    b = (iters * 8) % 256
    return (r, g, b)

def calc_row(args):
    row_idx, x_start, y_start, size = args
    row_data = np.zeros((size, 3), dtype=np.uint8)
    y_pixel = y_start + row_idx
    c_im = (y_pixel / HEIGHT) * 3.0 - 1.5
    
    for col_idx in range(size):
        x_pixel = x_start + col_idx
        c_re = (x_pixel / WIDTH) * 3.0 - 2.0
        c = complex(c_re, c_im)
        z = 0.0j
        iters = 0
        while abs(z) <= 2.0 and iters < MAX_ITER:
            z = z*z + c
            iters += 1
        row_data[col_idx] = get_color(iters, MAX_ITER)
        
    return row_idx, row_data

def compute_tile(task):
    size = task['size']
    x, y = task['x'], task['y']
    row_args = [(i, x, y, size) for i in range(size)]
    tile_array = np.zeros((size, size, 3), dtype=np.uint8)
    
    with multiprocessing.Pool() as pool:
        results = pool.map(calc_row, row_args)
        
    for row_idx, row_data in results:
        tile_array[row_idx, :, :] = row_data
    return tile_array

if __name__ == '__main__':
    print(f"[WORKER] Memulai sistem pada perangkat: {LAPTOP_NAME}")
    context = zmq.Context()
    socket_zmq = context.socket(zmq.REQ)
    socket_zmq.connect(f"tcp://{IP_MASTER}:{PORT}")
    
    print(f"[WORKER] Mendaftarkan diri ke Master di {IP_MASTER}:{PORT}...")
    socket_zmq.send_multipart([b"REGISTER", LAPTOP_NAME.encode('utf-8')])
    reply = socket_zmq.recv_multipart()[0].decode('utf-8')
    
    if reply == "ACK":
        print("[WORKER] Berhasil terdaftar! Menunggu Master menekan Start...")
    
    current_msg_to_send = [b"READY"]
    
    while True:
        socket_zmq.send_multipart(current_msg_to_send)
        
        msg_parts = socket_zmq.recv_multipart()
        cmd = msg_parts[0].decode('utf-8')
        
        if cmd == "WAIT":
            time.sleep(1)
            current_msg_to_send = [b"READY"]
            
        elif cmd == "DONE":
            print("[WORKER] Master melaporkan tugas habis. Mematikan diri.")
            break
            
        elif cmd == "TASK":
            task_str = msg_parts[1].decode('utf-8')
            task = ast.literal_eval(task_str)
            print(f"[WORKER] Menghitung kepingan X:{task['x']} Y:{task['y']} ...")
            
            tile_result = compute_tile(task)
            
            current_msg_to_send = [
                b"RESULT",
                task_str.encode('utf-8'),
                tile_result.tobytes()
            ]