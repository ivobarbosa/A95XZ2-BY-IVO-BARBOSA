"""Firmware 1.2 (numero interno 12) a partir do super-hybrid-v11.img; so muda a particao system:
  - /system/bin/vfdsrv           <- vfdsrv-v8.sh (relogio do visor com muito menos processos em segundo plano)
  - /system/etc/a95xz2-release   <- version=12 / name=1.2
O SmartTube novo NAO vai na imagem (faria crescer o delta sem proveito: /system/preinstall so conta no 1.o
arranque): e entregue pelo Updater, pela lista "apps" do manifesto.
Uso: python3 -I build_v12.py <super-hybrid-v11.img> <workdir>
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from superinfo import lp, unsparse
from build_v3 import Sparse, BS
from ext4r import Ext4
from debloat_v3 import fsck, free_blocks, copy_range
from debloat_v4 import free_ranges, write_compact, copy_into
from build_v5 import dc_from_sparse
from build_v7 import replace_file

VERSION = 12
NAME = '1.2'


def main():
    src, work = sys.argv[1:3]
    os.makedirs(work, exist_ok=True)
    raw = os.path.join(work, 'v12.raw')
    if os.path.exists(raw): os.remove(raw)
    unsparse(src, raw)
    tblk = os.path.getsize(raw) // BS
    parts = {n: (e[0][2] * 512, e[0][0] * 512) for n, a, e in lp(raw)}

    so, ss = parts['system']
    s = os.path.join(work, 'system.img'); copy_range(raw, so, ss, s)
    print('system antes:', fsck(s), flush=True)
    vfd = open(os.path.join(HERE, 'vfdsrv-v8.sh'), 'rb').read()
    assert vfd.startswith(b'#!/system/bin/sh\n') and b'\r' not in vfd
    old = Ext4(s).data(Ext4(s).lookup('/system/bin/vfdsrv'))
    assert b'vfdsrv v7 iniciado' in old, 'a origem nao e a 1.1'
    replace_file(s, '/system/bin/vfdsrv', vfd, work)
    replace_file(s, '/system/etc/a95xz2-release', ('version=%d\nname=%s\n' % (VERSION, NAME)).encode(), work)
    print('system depois:', fsck(s), flush=True)
    copy_into(s, raw, so)

    dc = bytearray(tblk); inside = bytearray(tblk)
    for n, (o, sz) in parts.items():
        inside[o // BS:(o + sz) // BS] = b'\1' * (sz // BS)
        img = s if n == 'system' else os.path.join(work, n + '.img')
        if n != 'system': copy_range(raw, o, sz, img)
        nfree = 0
        for x, y in free_ranges(img):
            dc[o // BS + x:o // BS + y + 1] = b'\1' * (y - x + 1); nfree += y - x + 1
        assert nfree == free_blocks(img), n
        if n != 'system': os.remove(img)
    dcp = dc_from_sparse(src, tblk)
    for k in range(tblk):
        if dcp[k] and not inside[k]: dc[k] = 1
    dst = os.path.join(HERE, 'super-hybrid-v12.img')
    n = write_compact(Sparse(src).hdr, raw, dst, dc)
    print('escrito', dst, os.path.getsize(dst), 'bytes,', n, 'chunks')
    for f in (raw, s): os.remove(f)
    print('1.2 (v12) OK')


if __name__ == '__main__':
    main()
