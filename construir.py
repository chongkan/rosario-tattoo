#!/usr/bin/env python3
"""Arma el sitio rosario.tattoo.

Cada archivo de fuente/ es el contenido de una página. Las primeras líneas llevan:
  <!-- titulo: ... -->
  <!-- descripcion: ... -->
  <!-- ruta: blog/borrar-o-tapar.html -->   (opcional; por defecto, el mismo nombre)
  <!-- menu: Trabajos -->                     (opcional; qué opción del menú queda marcada)
  <!-- sin_menu: si -->                       (opcional; encabezado solo con el logo, p. ej. /hola)
  <!-- robots: noindex -->                    (opcional; Google no la indexa y no va al sitemap)
Un bloque <style>…</style> dentro del fragmento se mueve al <head>.

Uso:  python3 construir.py
Escribe en sitio/ las páginas, sitemap.xml y robots.txt.
css/ y media/ viven directo en sitio/ y no se tocan.
"""
import html, re, json
from pathlib import Path
from datetime import date

RAIZ = Path(__file__).parent
FUENTE, SITIO = RAIZ / "fuente", RAIZ / "sitio"
DOMINIO = "https://rosario.tattoo"

MENU = [("Inicio", "index.html"), ("Cotizar", "cotizar.html"), ("Estilos", "estilos.html"), ("Trabajos", "trabajos.html"),
        ("Gira", "gira.html"), ("Rosario", "rosario.html"),   # Murales y Tienda fuera del menú por ahora
        ("Blog", "blog/index.html")]

# Franja del Programa Semilla / SBD en el pie (contrato, cláusula 13 l).
# Se enciende SOLO desde que se reciben los recursos, y se mantiene 5 años.
# Los logos deben ser los archivos oficiales que entregue el programa, según sus lineamientos de imagen:
#   sitio/media/sbd/sbd.png · sitio/media/sbd/programa-semilla.png · sitio/media/sbd/de-la-mano-con-su-pyme.png
APOYO_SBD = False
LEYENDA_SBD = ("Empresa apoyada por Sistema de Banca para el Desarrollo (SBD), por medio del "
               "Fondo De la mano con su PYME de Programa Semilla")
LOGOS_SBD = [("sbd.png", "Sistema de Banca para el Desarrollo"), ("programa-semilla.png", "Programa Semilla"),
             ("de-la-mano-con-su-pyme.png", "De la mano con su PYME")]

# Datos del negocio para Google. Lo que está en None se omite hasta tenerlo:
# no se publica una dirección o un teléfono inventados.
NEGOCIO = {
    "@context": "https://schema.org", "@type": "TattooParlor",
    "name": "Rosario Art & Tattoo", "url": DOMINIO + "/",
    "address": {"@type": "PostalAddress", "addressLocality": "Guácimo",
                "addressRegion": "Limón", "addressCountry": "CR", "streetAddress": None},
    "telephone": None,
    "sameAs": [],  # links de Instagram / Facebook
}


def quitar_pendientes(html):
    """Los avisos <span class="pendiente"> quedan en fuente/ como lista de trabajo, pero no se publican.
    Si al quitarlos una pregunta, un punto o un párrafo queda vacío, se quita entero."""
    html = re.sub(r'\s*<span class="pendiente">.*?</span>', '', html, flags=re.S)
    html = re.sub(r'<details><summary>[^<]*</summary><div>\s*</div></details>\n?', '', html)
    html = re.sub(r'\n?[ \t]*<li>\s*</li>', '', html)
    html = re.sub(r'\n?[ \t]*<p( class="nota")?>\s*</p>', '', html)
    html = re.sub(r'\n?[ \t]*<(div|p) class="aviso">\s*</\1>', '', html)
    return html

def limpio(d):
    if isinstance(d, dict):
        return {k: limpio(v) for k, v in d.items() if v not in (None, [], "")}
    return d

PLANTILLA = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<meta name="description" content="{descripcion}">{robots}
<link rel="canonical" href="{canonica}">
<meta property="og:title" content="{titulo}">
<meta property="og:description" content="{descripcion}">
<meta property="og:url" content="{canonica}">
<meta property="og:type" content="{tipo_og}">
<meta property="og:site_name" content="Rosario Art &amp; Tattoo">
<meta property="og:locale" content="es_CR">
<meta property="og:image" content="{dominio}/media/marca/perfil-redes.jpg">
<meta property="og:image:width" content="924">
<meta property="og:image:height" content="924">
<meta name="twitter:card" content="summary">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&family=Grenze+Gotisch:wght@500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{pre}css/sitio.css?v={version_css}">
<link rel="apple-touch-icon" href="{pre}media/marca/apple-touch-icon.png">
<link rel="icon" type="image/png" href="{pre}media/marca/logo-circular-512.png">
<script>try{{const o=(new URLSearchParams(location.search).get('origen')||'').replace(/[^a-z0-9-]/gi,'').slice(0,30);if(o)localStorage.setItem('origen',o)}}catch(e){{}}</script>
{estilos}
{esquema}
</head>
<body>
{encabezado}
<main>
{cuerpo}
</main>
<footer><div class="envoltura">
  <span>rosario.tattoo · Guácimo, Limón</span>
  <span><a href="{pre}preguntas.html">Preguntas frecuentes</a> · <a href="{pre}cuidados.html">Cuidados</a> · <a href="{pre}privacidad.html">Privacidad</a> · <a href="{pre}terminos.html">Términos</a></span>
</div></footer>
{apoyo}
</body>
</html>
"""

def franja_sbd(pre):
    if not APOYO_SBD:
        return ""
    logos = "".join(
        (f'<img src="{pre}media/sbd/{f}" alt="{alt}" height="44">' if (SITIO / "media" / "sbd" / f).exists()
         else f'<span class="logo-falta">{alt}</span>')
        for f, alt in LOGOS_SBD)
    return (f'<div class="apoyo-sbd"><div class="envoltura"><p>{html.escape(LEYENDA_SBD)}</p>'
            f'<div class="logos-sbd">{logos}</div></div></div>')

def meta(texto, clave):
    m = re.search(rf"<!--\s*{clave}:\s*(.*?)\s*-->", texto)
    return m.group(1) if m else None

# Cambia cada vez que cambia el CSS: así el navegador no se queda con la versión vieja guardada.
import hashlib
VERSION_CSS = hashlib.sha1((SITIO / "css" / "sitio.css").read_bytes()).hexdigest()[:8]

def construir():
    rutas = []
    for f in sorted(FUENTE.glob("*.html")):
        texto = f.read_text(encoding="utf-8")
        ruta = meta(texto, "ruta") or f.name
        titulo, desc = meta(texto, "titulo"), meta(texto, "descripcion")
        assert titulo and desc, f"{f.name}: falta titulo o descripcion"
        marcado = meta(texto, "menu")
        pre = "../" * ruta.count("/")
        menu = "".join(
            f'<a href="{pre}{href}"{" aria-current=page" if nombre == marcado else ""}>{nombre}</a>'
            for nombre, href in MENU)
        cuerpo = re.sub(r"<!--\s*(titulo|descripcion|ruta|menu|sin_menu|robots):.*?-->\n?", "", texto)
        estilos = "\n".join(re.findall(r"<style>.*?</style>", cuerpo, re.S))
        cuerpo = re.sub(r"<style>.*?</style>\n?", "", cuerpo, flags=re.S)
        noindex = (meta(texto, "robots") or "") == "noindex"
        marca = (f'<a class="marca" href="{pre}index.html"><img src="{pre}media/marca/logo-circular-512.png" alt="" width="48" height="48">'
                 f'<span class="marca-txt"><b>Rosario</b><small>Art &amp; Tattoo</small></span></a>')
        if (meta(texto, "sin_menu") or "") == "si":
            encabezado = f'<header class="sitio-top"><div class="envoltura">{marca}</div></header>'
        else:
            encabezado = (f'<header class="sitio-top"><div class="envoltura">{marca}'
                          f'<nav class="menu" id="menu" aria-label="Principal">{menu}</nav>'
                          f'<a class="btn pri" href="{pre}cotizar.html">Cotizar</a>'
                          f'<button class="menu-boton" type="button" aria-expanded="false" aria-controls="menu">'
                          f'<span aria-hidden="true">☰</span> Menú</button></div></header>'
                          '<script>(function(){var b=document.querySelector(".menu-boton"),m=document.getElementById("menu");'
                          'b.onclick=function(){var a=m.classList.toggle("abierto");b.setAttribute("aria-expanded",a);'
                          'b.firstChild.textContent=a?"✕":"☰";};})();</script>')
        cuerpo = cuerpo.replace("{pre}", pre)
        esquema = ""
        if ruta == "index.html":
            esquema = ('<script type="application/ld+json">'
                       + json.dumps(limpio(NEGOCIO), ensure_ascii=False) + "</script>")
        canonica = DOMINIO + "/" + ("" if ruta == "index.html" else ruta)
        salida = PLANTILLA.format(titulo=html.escape(titulo), descripcion=html.escape(desc),
                                  canonica=canonica, pre=pre, version_css=VERSION_CSS, dominio=DOMINIO, tipo_og="article" if ruta.startswith("blog/") and ruta != "blog/index.html" else "website", cuerpo=cuerpo, esquema=esquema,
                                  encabezado=encabezado, estilos=estilos, apoyo=franja_sbd(pre),
                                  robots='\n<meta name="robots" content="noindex">' if noindex else "")
        destino = SITIO / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        salida = quitar_pendientes(salida)
        destino.write_text(salida, encoding="utf-8")
        if not noindex: rutas.append(canonica)
        print("  ", ruta, "(noindex)" if noindex else "")
    hoy = date.today().isoformat()
    (SITIO / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc><lastmod>{hoy}</lastmod></url>\n" for u in sorted(rutas))
        + "</urlset>\n", encoding="utf-8")
    (SITIO / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {DOMINIO}/sitemap.xml\n", encoding="utf-8")
    print(f"Listo: {len(rutas)} páginas en el sitemap.")

if __name__ == "__main__":
    construir()
