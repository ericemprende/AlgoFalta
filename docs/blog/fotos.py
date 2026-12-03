"""Crea las fotos de portada del blog con Codex y las recorta para Google.

Uso:  python docs/blog/fotos.py [slug ...]     (sin slugs, las que falten; requiere Pillow)

La escena de cada foto está en "foto" dentro de ilustraciones/imagenes.json. Codex usa su
herramienta de imágenes con la sesión iniciada en este PC. Si no está en el PATH, indica la
ruta en la variable CODEX. Las fotos van sin texto: Google recomienda no usar imágenes con
texto como miniatura. Salen tres recortes: 16:9, 4:3 y 1:1.
"""
import json, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageOps

AQUI = Path(__file__).parent
OUT = AQUI.parents[1] / "landing" / "blog" / "img"
IMGS = json.loads((AQUI / "ilustraciones" / "imagenes.json").read_text(encoding="utf-8"))
CODEX = os.environ.get("CODEX") or shutil.which("codex") or "codex"
CODEX_HOME = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
ESTILO = ("Photorealistic editorial photograph, shot on a full-frame camera with a 35-50mm lens, soft natural window light, "
          "true-to-life colors, real textures and small imperfections, shallow depth of field. Contemporary everyday Colombian setting. "
          "Landscape 3:2 composition, main subject large and centered so it survives a square crop and reads at thumbnail size. "
          "Absolutely no text, letters, numbers, logos, brand names, labels, price tags or watermarks. Not an illustration, not a 3D render.")


def crear(slug, escena):
    pedido = (f"Use the built-in image_gen tool exactly once to generate one image, then stop. "
              f"Do not run shell commands and do not edit or copy files.\n\nScene: {escena}\n\nStyle: {ESTILO}")
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([CODEX, "exec", "--json", "--skip-git-repo-check", "--sandbox", "read-only", "-C", tmp, "-"],
                           input=pedido, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    hilo = next((json.loads(l)["thread_id"] for l in r.stdout.splitlines() if '"thread.started"' in l), None)
    pngs = sorted((CODEX_HOME / "generated_images" / hilo).glob("*.png"), key=lambda p: p.stat().st_mtime) if hilo else []
    if not pngs:
        return f"ERROR {slug}: {(r.stdout + r.stderr)[-500:]}"
    im = Image.open(pngs[-1]).convert("RGB")
    for forma, tam in {"": (1200, 675), "-4x3": (1200, 900), "-1x1": (1200, 1200)}.items():
        ImageOps.fit(im, tam, Image.LANCZOS).save(OUT / f"{slug}-foto{forma}.jpg", quality=80, optimize=True, progressive=True)
    return f"ok {slug} {im.size}"


if __name__ == "__main__":
    pedidos = [(s, l[0]["foto"]) for s, l in IMGS.items() if "foto" in l[0]
               and (s in sys.argv[1:] if sys.argv[1:] else not (OUT / f"{s}-foto.jpg").exists())]
    with ThreadPoolExecutor(3) as ex:
        for res in ex.map(lambda p: crear(*p), pedidos):
            print(res, flush=True)
