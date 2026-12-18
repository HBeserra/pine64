#!/usr/bin/env python3
"""Mostra os toques na tela, direto no framebuffer. Uso: toque.py [segundos]  (Ctrl+C sai)
Alvos brancos ficam verdes quando o toque cai a menos de 40 px deles."""
import mmap, os, select, struct, sys, time

W, H = 1024, 600
STRIDE = int(open("/sys/class/graphics/fb0/stride").read())
assert open("/sys/class/graphics/fb0/virtual_size").read().strip() == f"{W},{H}"
ev = os.open("/dev/input/by-path/platform-1c2ac00.i2c-event", os.O_RDONLY)
fb = mmap.mmap(os.open("/dev/fb0", os.O_RDWR), STRIDE * H)
CORES = [0xFF4040, 0x40A0FF, 0xFFE040, 0xFF40FF, 0x40FFFF, 0xFF9020, 0xA060FF, 0xFFFFFF, 0x80FF80, 0xC0C0C0]
ALVOS = {"sup-esq": (60, 60), "sup-dir": (963, 60), "centro": (512, 300), "inf-esq": (60, 539), "inf-dir": (963, 539)}

def ret(x0, y0, x1, y1, cor):
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    linha = struct.pack("<I", cor) * (x1 - x0)
    for y in range(y0, y1):
        fb[y * STRIDE + x0 * 4 : y * STRIDE + x0 * 4 + len(linha)] = linha

def alvo(x, y, cor):
    ret(x - 30, y - 1, x + 31, y + 2, cor)
    ret(x - 1, y - 30, x + 2, y + 31, cor)

salvo = fb[:]
dedos, slot, faltam, maxd, toques = {}, 0, dict(ALVOS), 0, 0
fim = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 60)
try:
    fb[:] = bytes(len(fb))
    for p in ALVOS.values():
        alvo(*p, 0xFFFFFF)
    while time.time() < fim:
        if not select.select([ev], [], [], 0.5)[0]:
            continue
        dados = os.read(ev, 24 * 64)
        for _, _, tipo, cod, v in struct.iter_unpack("qqHHi", dados):
            if tipo == 3 and cod == 0x2F:
                slot = v
            elif tipo == 3 and cod == 0x39:
                if v < 0:
                    dedos.pop(slot, None)
                else:
                    dedos[slot] = [None, None, True]
            elif tipo == 3 and cod in (0x35, 0x36) and slot in dedos:
                dedos[slot][cod - 0x35] = v
            elif tipo == 0:
                maxd = max(maxd, len(dedos))
                for s, d in dedos.items():
                    x, y, novo = d
                    if x is None or y is None:
                        continue
                    ret(x - 4, y - 4, x + 5, y + 5, CORES[s % 10])
                    if novo:
                        d[2] = False; toques += 1
                        print(f"dedo {s}: ({x}, {y})", flush=True)
                        for nome, (ax, ay) in list(faltam.items()):
                            if abs(x - ax) < 40 and abs(y - ay) < 40:
                                del faltam[nome]; alvo(ax, ay, 0x00FF00)
                                print(f"   alvo {nome} ({ax}, {ay}) OK, erro ({x-ax:+}, {y-ay:+})", flush=True)
except KeyboardInterrupt:
    pass
finally:
    fb[:] = salvo
print(f"toques={toques} max. dedos juntos={maxd} alvos que faltaram={list(faltam) or 'nenhum'}")
