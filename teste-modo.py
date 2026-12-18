#!/usr/bin/env python3
"""Acende o DSI-1 com um modo proprio (temporario) e mede a taxa de quadros.
uso: teste-modo.py <clock_kHz> <htotal> <segundos> [id]
id: quantos quadrados brancos desenhar na barra preta, para identificar na foto.
O excesso de htotal vai todo para o front porch. Ao sair, o console volta.
"""
import fcntl, mmap, os, struct, sys, time
clock, htotal, dur = map(int, sys.argv[1:4])
ident = int(sys.argv[4]) if len(sys.argv) > 4 else 0
W, H = 1024, 600
hss = htotal - 110                    # sync 20 + back porch 90, como no driver
assert hss > W
fd = os.open("/dev/dri/card0", os.O_RDWR)   # sem outro master, vira DRM master

def io(nr, fmt, *a):
    b = bytearray(struct.pack(fmt, *a))
    fcntl.ioctl(fd, 0xC0000000 | len(b) << 16 | 0x6400 | nr, b)
    return struct.unpack(fmt, b)

conn = int(open("/sys/class/drm/card0-DSI-1/connector_id").read())
ids = bytearray(64); p = (__import__("ctypes").c_char * 64).from_buffer(ids)
import ctypes
n = io(0xA0, "=4Q8I", 0, 0, 0, 0, *[0] * 8)[5]
io(0xA0, "=4Q8I", 0, ctypes.addressof(p), 0, 0, 0, n, 0, 0, 0, 0, 0, 0)
crtc = struct.unpack_from("I", ids)[0]      # indice 0 = mixer0/tcon0

_, _, _, _, handle, pitch, size = io(0xB2, "=6IQ", H, W, 32, 0, 0, 0, 0)
off = io(0xB3, "=2IQ", handle, 0, 0)[2]
fb = io(0xAE, "=7I", 0, W, H, pitch, 32, 24, handle)[0]
cores = [(255,255,255),(255,255,0),(0,255,255),(0,255,0),(255,0,255),(255,0,0),(0,0,255),(0,0,0)]
px = lambda c: bytes((c[2], c[1], c[0], 0))
w = px(cores[0]); linha = w*4 + b"".join(px(cores[x*8//W]) for x in range(4, W-4)) + w*4
m = mmap.mmap(fd, size, offset=off)
for y in range(H):
    m[y*pitch:y*pitch+W*4] = w*W if y < 4 or y >= H-4 else linha

for k in range(ident):
    for y in range(40 + k*80, 80 + k*80):
        m[y*pitch+930*4:y*pitch+970*4] = w*40

mode = struct.pack("=I10H3I32s", clock, W, hss, hss+20, htotal, 0, H, 612, 614, 635, 0,
                   round(clock*1000/htotal/635), 0, 0x40, b"teste")
c = ctypes.c_uint32(conn)
io(0xA2, "=Q7I68s", ctypes.addressof(c), 1, crtc, fb, 0, 0, 0, 1, mode)
s = []
for i in (0, 120):
    v = None
    for _ in range(i or 1):
        v = io(0x3A, "=IIqq", 1, 1, 0, 0)
    s.append((v[1], v[2] + v[3] / 1e6))
hz = (s[1][0]-s[0][0]) / (s[1][1]-s[0][1])
print(f"crtc={crtc} conn={conn} pedido={clock*1000/htotal/635:.2f} Hz  medido={hz:.2f} Hz", flush=True)
time.sleep(dur)
