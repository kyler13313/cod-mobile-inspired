"""UDP relay that behaves like a bad Wi-Fi: lossy.py LISTEN_PORT TARGET_PORT DELAY_MS JITTER_MS LOSS_PERCENT"""
import heapq
import random
import select
import socket
import sys
import time

listen, target, delay, jitter, loss = (float(x) for x in sys.argv[1:6])
front = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
front.bind(("127.0.0.1", int(listen)))
back, line, n = {}, [], 0
while True:
    wait = max(0.0, line[0][0] - time.monotonic()) if line else 0.05
    for s in select.select([front, *back.values()], [], [], wait)[0]:
        data, src = s.recvfrom(4096)
        if s is front:
            out = back.get(src)
            if out is None:
                out = back[src] = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                out.bind(("127.0.0.1", 0))
            to = ("127.0.0.1", int(target))
        else:
            out, to = front, next(k for k, v in back.items() if v is s)
        if random.random() * 100 >= loss:
            n += 1
            heapq.heappush(line, (time.monotonic() + (delay + random.random() * jitter) / 1000, n, out, data, to))
    while line and line[0][0] <= time.monotonic():
        _, _, out, data, to = heapq.heappop(line)
        try:
            out.sendto(data, to)
        except OSError:
            pass
