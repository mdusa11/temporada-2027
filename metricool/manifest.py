import json, os, re, sys, subprocess, shutil
M = {'dic':12,'ene':1,'feb':2,'mar':3,'abr':4}
B = {
 'cg': dict(root='~/Desktop/Cumplegratis/03-Marketing/temporada-2027', hora='18:00', redes=['instagram','tiktok'], threads=False),
 'bk': dict(root='~/Desktop/Blokku/03-Marketing/temporada-2027', hora='13:00', redes=['instagram','tiktok','youtube'], threads=True),
 'dusa': dict(root='~/Desktop/Dusa-posts/temporada-2027', hora='16:00', redes=['instagram'], threads=False),
}
MESES = ['2026-12','2027-01','2027-02','2027-03','2027-04']
BASE = 'https://mdusa11.github.io/dusa-plan/subir'
PLAN = os.path.expanduser('~/StudioProjects/dusa-plan/subir')

def items(marca):
    c = B[marca]; root = os.path.expanduser(c['root']); out = []
    for mes in MESES:
        d = os.path.join(root, mes)
        for f in sorted(os.listdir(d)):
            m = re.search(r'· \S+ (\d+) (dic|ene|feb|mar|abr) ·', f)
            if not m or not os.path.exists(os.path.join(d, f, 'video.mp4')): continue
            y = 2026 if m.group(2) == 'dic' else 2027
            fecha = f'{y}-{M[m.group(2)]:02d}-{int(m.group(1)):02d}'
            rd = lambda n: open(os.path.join(d, f, n)).read().strip() if os.path.exists(os.path.join(d, f, n)) else ''
            sid = f'{marca}-{fecha}'
            e = dict(fecha=fecha, hora=c['hora'], tipo='reel', redes=c['redes'],
                     video=f'{BASE}/{sid}/video.mp4', portada=f'{BASE}/{sid}/portada.jpg',
                     texto=rd('texto-instagram.txt'), threads=c['threads'], carpeta=os.path.join(d, f))
            if 'youtube' in c['redes']:
                t = rd('titulo-youtube.txt'); e['titulo_yt'] = t if '#shorts' in t.lower() else t + ' #Shorts'
            out.append(e)
    out.sort(key=lambda e: e['fecha'])
    return out

def subir(marca, mes):
    n = 0
    for e in items(marca):
        if not e['fecha'].startswith(mes): continue
        dst = os.path.join(PLAN, f"{marca}-{e['fecha']}"); os.makedirs(dst, exist_ok=True)
        shutil.copy2(os.path.join(e['carpeta'], 'video.mp4'), os.path.join(dst, 'video.mp4'))
        subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',os.path.join(e['carpeta'],'portada.png'),'-q:v','2',os.path.join(dst,'portada.jpg')], check=True)
        n += 1
    print('subidos', n)

if __name__ == '__main__':
    if sys.argv[1] == 'manifest':
        for marca in B:
            L = items(marca)
            json.dump(L, open(os.path.join(os.path.dirname(__file__), f'{marca}.json'), 'w'), ensure_ascii=False, indent=1)
            from collections import Counter
            print(marca, len(L), dict(Counter(e['fecha'][:7] for e in L)))
    else:
        subir(sys.argv[2], sys.argv[3])
