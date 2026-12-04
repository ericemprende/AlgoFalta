"""Genera el blog estático en landing/blog/ a partir de docs/blog/articulos/*.md,
más landing/sitemap.xml y landing/robots.txt.

Uso:  python docs/blog/generar.py

Formato de cada artículo: front matter (clave: valor) entre líneas '---', y
markdown mínimo: ## / ### títulos, párrafos, listas '- ' y '1. ', '> ' destacado,
**negrita**, [texto](url) y tablas '| a | b |' (la primera fila es el encabezado).
Campos opcionales 'lang' (es-MX), 'pais' (México) y 'grupo': los artículos del mismo grupo son la misma página para
varios países; se enlazan entre sí con hreflang y con un selector. 'paises: si' muestra solo el selector.
Campo opcional 'updated': fecha de la última actualización de fondo. Los ### bajo '## Preguntas frecuentes' se publican
también como FAQPage en JSON-LD.
"""
import html, json, re
from datetime import date
from pathlib import Path

SITE = "https://www.algofalta.com"
ROOT = Path(__file__).resolve().parents[2]
SRC = Path(__file__).parent / "articulos"
OUT = ROOT / "landing" / "blog"
IMGS = json.loads((Path(__file__).parent / "ilustraciones" / "imagenes.json").read_text(encoding="utf-8"))
DINERO = json.loads((Path(__file__).parent / "monetizacion.json").read_text(encoding="utf-8"))
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]

LOGO = ('<svg viewBox="0 0 256 312" aria-hidden="true"><path d="M76 92 A52 52 0 0 1 180 92" fill="none" '
        'stroke="currentColor" stroke-width="30"/><path fill="currentColor" d="M0 116q0-20 20-20H136V164q0 4 4 4'
        'H204q4 0 4-4V96H236q20 0 20 20V246q0 66-66 66H66Q0 312 0 246Z"/></svg>')


def portada(slug, forma=""):
    """Foto sin texto (docs/blog/fotos.py) si el artículo la tiene; si no, la ilustración."""
    foto = f"{slug}-foto{forma}.jpg"
    return foto if (OUT / "img" / foto).exists() else f"{slug}-1.jpg"


def fecha(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', t)


def parse(path):
    raw = path.read_text(encoding="utf-8")
    _, fm, body = raw.split("---", 2)
    meta = dict(l.split(":", 1) for l in fm.strip().splitlines())
    meta = {k.strip(): v.strip() for k, v in meta.items()}
    meta["updated"] = meta.get("updated", meta["date"])
    meta["lang"] = meta.get("lang", "es-CO")
    out, faq, lst, in_faq, q = [], [], None, False, None

    def close():
        nonlocal lst
        if lst:
            out.append("</tbody></table></div>" if lst == "table" else f"</{lst}>")
            lst = None

    for block in re.split(r"\n\s*\n", body.strip()):
        for line in block.splitlines():
            line = line.rstrip()
            if line.startswith("## "):
                close(); in_faq = line[3:].lower().startswith("preguntas frecuentes")
                out.append(f'<h2 id="{slugify(line[3:])}">{inline(line[3:])}</h2>')
            elif line.startswith("### "):
                close(); out.append(f"<h3>{inline(line[4:])}</h3>")
                if in_faq:
                    q = line[4:]
            elif re.match(r"^(- |\d+\. )", line):
                tag = "ul" if line.startswith("- ") else "ol"
                if lst != tag:
                    close(); out.append(f"<{tag}>"); lst = tag
                out.append(f"<li>{inline(re.sub(r'^(- |\d+\. )', '', line))}</li>")
            elif line.startswith("|"):
                celdas = [inline(c.strip()) for c in line.strip("|").split("|")]
                if lst != "table":
                    close(); lst = "table"
                    out.append('<div class="tabla"><table><thead><tr>' + "".join(f'<th scope="col">{c}</th>' for c in celdas) + "</tr></thead><tbody>")
                elif not re.fullmatch(r"[|\-: ]+", line):
                    out.append("<tr>" + "".join(f"<td>{c}</td>" for c in celdas) + "</tr>")
            elif line.startswith("> "):
                close(); out.append(f'<div class="card">{inline(line[2:])}</div>')
            else:
                close(); out.append(f"<p>{inline(line)}</p>")
                if in_faq and q:
                    faq.append((q, re.sub(r"\*\*|\[|\]\(.+?\)", "", line))); q = None
        close()
    meta["html"] = "\n".join(out)
    meta["faq"] = faq
    meta["words"] = len(re.findall(r"\w+", body))
    return meta


def slugify(t):
    t = t.lower()
    for a, b in zip("áéíóúñü", "aeiounu"):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def head(title, desc, url, extra="", tipo="article", lang="es-CO"):
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1"><meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}"><link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:type" content="{tipo}"><meta property="og:site_name" content="AlgoFalta"><meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}"><meta property="og:url" content="{url}"><meta property="og:locale" content="{lang.replace("-", "_")}">
<link rel="alternate" type="application/rss+xml" title="Blog de AlgoFalta" href="{SITE}/blog/rss.xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Nunito:wght@400;700;800;900&display=swap">
<link rel="stylesheet" href="/legal-assets/legal.css"><link rel="stylesheet" href="/blog/blog.css"><link rel="stylesheet" href="/legal-assets/espera.css">{extra}</head><body>
<header><div class="wrap"><a class="brand" href="/">{LOGO}AlgoFalta</a><span class="hdr"><a href="/blog">Blog</a><button id="theme" type="button">Modo oscuro</button><a class="btn mini" href="#espera">Unirme</a></span></div></header>
"""


FOOT = """<footer><div class="wrap"><span>© 2026 AlgoFalta · Hecho en Colombia</span><div class="links"><a href="/">Inicio</a><a href="/blog">Blog</a><a href="/privacidad">Privacidad</a><a href="/terminos">Términos</a><a href="/soporte">Soporte</a></div></div></footer>
<script src="/legal-assets/legal.js"></script><script src="/legal-assets/espera.js"></script></body></html>
"""

FORM = '''<form class="espera"><div class="fila"><input type="email" name="email" required maxlength="254" autocomplete="email" placeholder="tu@correo.com" aria-label="Tu correo"><button type="submit">Avísame del lanzamiento</button></div><input class="trampa" name="web" tabindex="-1" autocomplete="off" aria-hidden="true"><p class="msg" role="status"></p><p class="nota">Solo te escribiremos sobre AlgoFalta y su lanzamiento. Al unirte aceptas la <a href="/privacidad">política de privacidad</a>.</p></form>'''

CTA = f"""<div class="cta" id="espera"><b>¿Y si la lista se armara sola?</b><p>AlgoFalta es la lista de mercado compartida de la casa: todos ven lo que falta en tiempo real, con precios de referencia y cuentas claras de quién pagó qué. Llega pronto a iPhone y Android, con plan gratis.</p>{FORM}</div>"""
CTA_MEDIO = f"""<div class="cta"><b>Lleva esta lista en el celular</b><p>Estamos por lanzar AlgoFalta, la app para compartir la lista de mercado con tu casa y ver cuánto vas a gastar. Déjanos tu correo y te avisamos.</p>{FORM}</div>"""

# Fuera de Colombia no prometemos precios de referencia: el catálogo empieza aquí.
CTA_PAIS = f"""<div class="cta"><b>Lleva esta lista en el celular</b><p>AlgoFalta es la lista de compras compartida de la casa: todos ven lo que falta en tiempo real. Déjanos tu correo y tu país, y te avisamos del lanzamiento.</p>{FORM}</div>"""


def versiones(a, posts):
    """Selector de país de las páginas que existen para varios países."""
    if not (a.get("grupo") or a.get("paises")):
        return ""
    vs = sorted((p for p in posts if p.get("grupo") == a.get("grupo", "mensual")), key=lambda p: (p["pais"] != "Colombia", p["pais"]))
    return '<nav class="paises" aria-label="Elige tu país"><span>Lista del mes en:</span>' + "".join(
        f'<b aria-current="page">{p["pais"]}</b>' if p["slug"] == a["slug"] else
        f'<a href="/blog/{p["slug"]}" hreflang="{p["lang"]}">{p["pais"]}</a>' for p in vs) + "</nav>\n"


def hreflang(a, posts):
    vs = [p for p in posts if a.get("grupo") and p.get("grupo") == a["grupo"]]
    return "".join(f'\n<link rel="alternate" hreflang="{l}" href="{SITE}/blog/{p["slug"]}">'
                   for p in vs for l in ([p["lang"], "x-default"] if p["lang"] == "es-CO" else [p["lang"]]))


def figura(slug, n, img, lazy=True):
    load = ' loading="lazy"' if lazy else ' fetchpriority="high"'
    archivo = portada(slug) if n == 1 else f"{slug}-{n}.jpg"
    return (f'<figure><img src="/blog/img/{archivo}" width="1200" height="675"{load} decoding="async" '
            f'alt="{html.escape(img["alt"])}"></figure>')


def con_imagenes(a):
    """Portada tras el primer párrafo; las demás antes del ## indicado en 'antes'."""
    body = a["html"]
    for n, img in enumerate(IMGS.get(a["slug"], []), 1):
        if "antes" not in img:
            body = body.replace("</p>", "</p>\n" + figura(a["slug"], n, img, lazy=False), 1)
            continue
        h2 = f'<h2 id="{slugify(img["antes"])}">'
        if h2 not in body:
            raise SystemExit(f"{a['slug']}: no existe la sección «{img['antes']}»")
        body = body.replace(h2, figura(a["slug"], n, img) + "\n" + h2, 1)
    return body


def anuncios_head():
    c = DINERO["adsense"]["cliente"]
    return (f'\n<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={c}" '
            'crossorigin="anonymous"></script>') if c else ""


def anuncio():
    c, b = DINERO["adsense"]["cliente"], DINERO["adsense"]["bloque_articulo"]
    return (f'<div class="anuncio"><small>Publicidad</small><ins class="adsbygoogle" style="display:block" data-ad-client="{c}" '
            f'data-ad-slot="{b}" data-ad-format="auto" data-full-width-responsive="true"></ins>'
            '<script>(adsbygoogle=window.adsbygoogle||[]).push({});</script></div>\n') if c and b else ""


def afiliados(slug):
    """Solo salen los productos que ya tienen enlace en monetizacion.json."""
    ps = [p for p in DINERO["afiliados"] if p["url"] and slug in p["articulos"]]
    if not ps:
        return ""
    li = "".join(f'<li><a href="{html.escape(p["url"])}" rel="sponsored nofollow noopener" target="_blank">{html.escape(p["titulo"])}</a>: '
                 f'{html.escape(p["texto"])}</li>' for p in ps)
    return (f'<div class="card"><b>Cosas que ayudan</b><ul>{li}</ul><small>Enlaces de afiliado: si compras, AlgoFalta puede recibir '
            'una comisión, sin costo extra para ti.</small></div>\n')


def con_bloques(a):
    """Formulario antes de la 3.ª sección; afiliados y anuncio antes de la última."""
    partes = re.split(r"(?=<h2 )", con_imagenes(a))
    if len(partes) > 4:
        partes[-1] = afiliados(a["slug"]) + anuncio() + partes[-1]
        partes[3] = (CTA_MEDIO if a["lang"] == "es-CO" else CTA_PAIS) + "\n" + partes[3]
    return "".join(partes)


def article_page(a, all_posts):
    url = f"{SITE}/blog/{a['slug']}"
    img = f"{SITE}/blog/img/{portada(a['slug'])}"
    imgs = list(dict.fromkeys(f"{SITE}/blog/img/{portada(a['slug'], f)}" for f in ("", "-4x3", "-1x1")))
    alt = html.escape(IMGS[a["slug"]][0]["alt"])
    ld = [{"@context": "https://schema.org", "@type": "BlogPosting", "headline": a["title"],
           "description": a["description"], "datePublished": a["date"], "dateModified": a["updated"],
           "inLanguage": a["lang"], "keywords": a["keyword"], "image": imgs,
           "mainEntityOfPage": {"@type": "WebPage", "@id": url, "primaryImageOfPage": {"@type": "ImageObject", "url": img}},
           "author": {"@type": "Organization", "name": "AlgoFalta", "url": SITE},
           "publisher": {"@type": "Organization", "name": "AlgoFalta", "url": SITE,
                         "logo": {"@type": "ImageObject", "url": f"{SITE}/favicon.svg"}}},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Inicio", "item": SITE},
              {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{SITE}/blog"},
              {"@type": "ListItem", "position": 3, "name": a["title"], "item": url}]}]
    if a["faq"]:
        ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in a["faq"]]})
    extra = (f'\n<meta property="og:image" content="{img}"><meta property="og:image:alt" content="{alt}"><meta property="og:image:width" content="1200">'
             f'<meta property="og:image:height" content="675"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{img}">'
             f'<meta property="article:published_time" content="{a["date"]}"><meta property="article:modified_time" content="{a["updated"]}">')
    extra += hreflang(a, all_posts) + anuncios_head()
    extra += "".join(f'\n<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    related = [p for p in all_posts if p["category"] == a["category"] and p["slug"] != a["slug"]]
    related += [p for p in all_posts if p not in related and p["slug"] != a["slug"]]
    # Las páginas de otros países se enlazan desde el selector, no desde aquí.
    related = [p for p in related if p["lang"] == "es-CO"]
    rel = "".join(f'<li><a href="/blog/{p["slug"]}">{html.escape(p["title"])}</a></li>' for p in related[:3])
    mins = max(3, round(a["words"] / 200))
    # Google corta los títulos cerca de 60 caracteres: la marca solo va si cabe.
    titulo = a["title"] if len(a["title"]) > 47 else f"{a['title']} | AlgoFalta"
    fechas = fecha(a["date"]) if a["updated"] == a["date"] else f"{fecha(a['date'])} · Actualizado el {fecha(a['updated'])}"
    return (head(titulo, a["description"], url, extra, lang=a["lang"])
            + f"""<main class="wrap"><article>
<nav class="crumbs"><a href="/">Inicio</a> › <a href="/blog">Blog</a> › {html.escape(a['category'])}</nav>
<h1>{html.escape(a['title'])}</h1><p class="meta">{fechas} · {mins} min de lectura</p>
{versiones(a, all_posts)}{con_bloques(a)}
{CTA if a["lang"] == "es-CO" else CTA_PAIS.replace('class="cta"', 'class="cta" id="espera"')}
</article><aside class="rel"><h2>Sigue leyendo</h2><ul>{rel}</ul></aside></main>
""" + FOOT)


def index_page(posts):
    cards = "".join(f"""<a class="post" href="/blog/{p['slug']}"><img src="/blog/img/{portada(p['slug'])}" width="1200" height="675" loading="lazy" alt=""><span class="cat">{html.escape(p['category'])}</span>
<h2>{html.escape(p['title'])}</h2><p>{html.escape(p['description'])}</p><span class="meta">{fecha(p['date'])}</span></a>""" for p in posts)
    ld = {"@context": "https://schema.org", "@type": "Blog", "name": "Blog de AlgoFalta", "url": f"{SITE}/blog",
          "inLanguage": "es-CO", "blogPost": [{"@type": "BlogPosting", "headline": p["title"],
                                                "url": f"{SITE}/blog/{p['slug']}", "datePublished": p["date"]} for p in posts]}
    return (head("Blog de AlgoFalta: mercado, ahorro y cuentas claras en casa",
                 "Listas de mercado, consejos para ahorrar en el supermercado, presupuesto familiar y cómo dividir gastos en casa, pensado para Colombia.",
                 f"{SITE}/blog", f'\n<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>', "website")
            + f"""<main class="wrap wide"><h1>Blog de AlgoFalta</h1>
<p class="meta">Mercado, ahorro y cuentas claras para la casa, la oficina y el negocio en Colombia.</p>
<div class="grid">{cards}</div>{CTA}</main>
""" + FOOT)


def main():
    posts = sorted((parse(p) for p in SRC.glob("*.md")), key=lambda p: (p["date"], p["slug"]), reverse=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for a in posts:
        (OUT / f"{a['slug']}.html").write_text(article_page(a, posts), encoding="utf-8")
    (OUT / "index.html").write_text(index_page(posts), encoding="utf-8")

    urls = [(SITE + "/", "2026-12-03"), (SITE + "/blog", max(p["updated"] for p in posts))]
    urls += [(f"{SITE}/privacidad", "2026-12-03")] + [(f"{SITE}/{p}", "2026-10-08") for p in ["terminos", "soporte"]]
    urls += [(f"{SITE}/blog/{p['slug']}", p["updated"]) for p in posts]
    (ROOT / "landing" / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) + "</urlset>\n",
        encoding="utf-8")
    (ROOT / "landing" / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nDisallow: /app\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    items = "".join(f"<item><title>{html.escape(p['title'])}</title><link>{SITE}/blog/{p['slug']}</link>"
                    f"<guid>{SITE}/blog/{p['slug']}</guid><description>{html.escape(p['description'])}</description></item>"
                    for p in posts)
    (OUT / "rss.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Blog de AlgoFalta</title>'
        f"<link>{SITE}/blog</link><description>Mercado, ahorro y cuentas claras en casa</description>"
        f"<language>es-co</language>{items}</channel></rss>\n", encoding="utf-8")
    ads = ROOT / "landing" / "ads.txt"
    if DINERO["adsense"]["cliente"]:
        ads.write_text(f"google.com, {DINERO['adsense']['cliente'].removeprefix('ca-')}, DIRECT, f08c47fec0942fa0\n", encoding="utf-8")
    else:
        ads.unlink(missing_ok=True)
    print(f"{len(posts)} artículos generados en {OUT}")


if __name__ == "__main__":
    main()
