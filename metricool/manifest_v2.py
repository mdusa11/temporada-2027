#!/usr/bin/env python3
"""Temporada v2. Uso: manifest_v2.py manifest  |  manifest_v2.py subir <cg|dusa> <2027-MM>"""
import json, os, re, shutil, subprocess, sys
from pathlib import Path

H = Path.home()
B = {
    'cg': dict(root=H / 'Desktop/Cumplegratis/03-Marketing/temporada-2027', hora='18:00', redes=['instagram', 'tiktok', 'youtube']),
    'dusa': dict(root=H / 'Desktop/Dusa-posts/temporada-2027', hora='16:00', redes=['instagram']),
}
M = {'ene': 1, 'feb': 2, 'mar': 3, 'abr': 4}
BASE = 'https://mdusa11.github.io/dusa-plan/subir'
PLAN = H / 'StudioProjects/dusa-plan/subir'
src = (Path(__file__).parent.parent / 'build.py').read_text()
ns = {'re': re}
exec(src[src.index('HEAD ='):src.index('items, jobs')], ns)


def items(marca):
    c, out = B[marca], []
    for mdir in sorted(c['root'].glob('2027-0[1-4]-v2')):
        for d in sorted(p for p in mdir.iterdir() if p.is_dir() and (p / 'video.mp4').exists()):
            m = re.search(r'· \S+ (\d+) (ene|feb|mar|abr) ·', d.name)
            fecha = f'2027-{M[m.group(2)]:02d}-{int(m.group(1)):02d}'
            md = (d / 'TEXTO.md').read_text(encoding='utf-8')
            m2 = re.search(r'(?im)^#+ .*respaldo web.*$', md)
            tmp = Path('/tmp') / f'_t_{marca}.md'
            tmp.write_text(md[:m2.start()] if m2 else md, encoding='utf-8')
            t = ns['textos_md'](tmp)
            sid = f'{marca}-{fecha}'
            e = dict(fecha=fecha, hora=c['hora'], tipo='reel', redes=c['redes'],
                     video=f'{BASE}/{sid}/video.mp4', portada=f'{BASE}/{sid}/portada.jpg',
                     texto=t['instagram'], carpeta=str(d))
            if 'tiktok' in c['redes']:
                e['titulo_tt'] = t['tiktok'].split('\n', 1)[0] if t['tiktok'] != t['instagram'] else ''
            if 'youtube' in c['redes']:
                e['titulo_yt'] = t['youtube']
            if m2 and (d / 'video-respaldo-web.mp4').exists():
                tmp.write_text(md[m2.start():], encoding='utf-8')
                r = ns['textos_md'](tmp)
                e['respaldo_web'] = dict(video=f'{BASE}/{sid}/video-respaldo-web.mp4', texto=r.get('instagram', ''),
                                         nota='Usar solo si la 1.1.0 de Fakturo NO es pública en las dos tiendas')
            out.append(e)
    return sorted(out, key=lambda e: e['fecha'])


def subir(marca, mes):
    n = 0
    for e in items(marca):
        if not e['fecha'].startswith(mes):
            continue
        dst = PLAN / f"{marca}-{e['fecha']}"
        dst.mkdir(parents=True, exist_ok=True)
        shutil.copy2(Path(e['carpeta']) / 'video.mp4', dst / 'video.mp4')
        if 'respaldo_web' in e:
            shutil.copy2(Path(e['carpeta']) / 'video-respaldo-web.mp4', dst / 'video-respaldo-web.mp4')
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', Path(e['carpeta']) / 'portada.png', '-q:v', '2', dst / 'portada.jpg'], check=True)
        n += 1
    print('subidos', n)


if __name__ == '__main__':
    if sys.argv[1] == 'manifest':
        from collections import Counter
        for marca in B:
            L = items(marca)
            (Path(__file__).parent / f'{marca}-v2.json').write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding='utf-8')
            print(marca, len(L), dict(Counter(e['fecha'][:7] for e in L)))
    else:
        subir(sys.argv[2], sys.argv[3])
