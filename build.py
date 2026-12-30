#!/usr/bin/env python3
"""Regenera solo lo nuevo o modificado en la fuente. Genera site/ (portadas jpg, previews mp4 ligeros, data.json) desde las 3 temporadas. Uso: build.py [kbps]"""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

D = Path.home() / "Desktop"
BRANDS = {
    "dusa": ("Dusa", D / "Dusa-posts/temporada-2027", "16:00"),
    "bk": ("Blokku", D / "Blokku/03-Marketing/temporada-2027", "13:00"),
    "cg": ("Cumplegratis", D / "Cumplegratis/03-Marketing/temporada-2027", "18:00"),
}
MESES = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "dic": 12}
KBPS = next((a for a in sys.argv[1:] if a.isdigit()), "600")
OUT = Path(__file__).parent
M = OUT / "media"
NAME = re.compile(r"^(\w+) · (?:(\w{3}) (\d{1,2}) (\w{3}) · )?(.+)$")

def txt(p):
    return p.read_text(encoding="utf-8").strip() if p.exists() else None

HEAD = re.compile(r"^(?:\*\*([^*]+)\*\*:?\s*(.*)|##+\s+(.*))$")

def textos_md(p):
    sec, cur = [], None
    for ln in p.read_text(encoding="utf-8").splitlines():
        h = HEAD.match(ln.strip())
        if h:
            cur = [(h.group(1) or h.group(3) or "").strip().rstrip(":").lower(), [h.group(2) or ""]]
            sec.append(cur)
        elif cur:
            cur[1].append(ln)
    def get(*keys, avoid=("final b",)):
        for k, ls in sec:
            if any(k.startswith(x) for x in keys) and not any(a in k for a in avoid):
                v = "\n".join(ls).strip()
                if v:
                    return v
    cap = get("texto", "instagram / tiktok", "caption", "texto para ig")
    tags = get("hashtags")
    tt = get("título tiktok", "título", "título en pantalla")
    yt = get("título youtube") or (f"{tt.splitlines()[0][:90]} #shorts" if tt else None)
    if cap and tags and tags not in cap:
        cap = f"{cap}\n\n{tags}"
    out = {}
    if cap:
        out["instagram"] = cap
        out["tiktok"] = f"{tt}\n{cap}" if tt else cap
    if yt:
        out["youtube"] = yt
    return out

items, jobs = [], []
for bid, (brand, root, hora) in BRANDS.items():
    for mdir in sorted(root.iterdir()):
        if not (mdir.is_dir() and (re.match(r"20\d\d-\d\d(-v2)?$", mdir.name) or mdir.name == "pilotos")):
            continue
        if not mdir.name.endswith("-v2") and (root / f"{mdir.name}-v2").is_dir():
            continue
        v2 = mdir.name.endswith("-v2")
        for d in sorted(p for p in mdir.iterdir() if p.is_dir()):
            if not (d / "video.mp4").exists():
                continue
            m = NAME.match(d.name)
            if not m:
                print("nombre raro", d); continue
            nn, dow, dia, mes, titulo = m.groups()
            if mdir.name == "pilotos":
                mkey, iso, dia_s = "piloto", "9999-12-31", None
            else:
                y = int(mdir.name[:4]); mo = MESES[mes]
                assert mo == int(mdir.name[5:7]), d
                mkey, iso, dia_s = mdir.name[:7], f"{y}-{mo:02d}-{int(dia):02d}", dow
            slug = f"{bid}/{mdir.name}-{nn.lower()}"
            it = dict(id=slug.replace("/", "-"), marca=bid, marcaNombre=brand, fecha=None if mkey == "piloto" else iso,
                      dia=dia_s, hora=None if mkey == "piloto" else hora, titulo=titulo, mes=mkey,
                      nn=nn, portada=f"media/{slug}.jpg", video=f"media/{slug}.mp4",
                      textos=textos_md(d / "TEXTO.md") if v2 else {k: v for k, v in (("instagram", txt(d / "texto-instagram.txt")),
                              ("tiktok", txt(d / "texto-tiktok.txt")), ("youtube", txt(d / "titulo-youtube.txt"))) if v})
            it["_s"] = (iso, nn)
            items.append(it)
            jobs.append((d / "portada.png", OUT / it["portada"], d / "video.mp4", OUT / it["video"]))

def stale(src, dst):
    return not dst.exists() or src.stat().st_mtime > dst.stat().st_mtime

def run(j):
    png, jpg, mp4, out = j
    jpg.parent.mkdir(parents=True, exist_ok=True)
    if stale(png, jpg):
        t = jpg.with_suffix(".tmp.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", png, "-vf", "scale=540:-2", "-q:v", "4", t], check=True)
        t.replace(jpg)
    if stale(mp4, out):
        t = out.with_suffix(".tmp.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp4, "-vf", "scale=540:960:force_original_aspect_ratio=decrease,pad=540:960:(ow-iw)/2:(oh-ih)/2",
                        "-c:v", "libx264", "-preset", "medium", "-b:v", f"{KBPS}k", "-maxrate", f"{int(int(KBPS)*1.4)}k",
                        "-bufsize", f"{int(KBPS)*2}k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k",
                        "-movflags", "+faststart", t], check=True)
        t.replace(out)
    return out

if "--seco" in sys.argv:
    for it in items:
        print(it["id"], it["fecha"], it["titulo"], {k: len(v) for k, v in it["textos"].items()})
    sys.exit()
with ThreadPoolExecutor(2) as ex:
    for i, o in enumerate(ex.map(run, jobs), 1):
        print(i, len(jobs), o.name, flush=True)

items.sort(key=lambda x: (x["marca"], x["_s"]))
for it in items:
    del it["_s"]
usados = {OUT / it[k] for it in items for k in ("portada", "video")}
for f in M.rglob("*"):
    if f.is_file() and f not in usados:
        f.unlink(); print("borrado", f.relative_to(OUT))
(OUT / "data.json").write_text(json.dumps(items, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(len(items), "items")
