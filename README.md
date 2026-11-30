# rosario.tattoo

Sitio y cotizador de Art Tattoo Rosario.

- `fuente/`: el contenido de cada página. **Se edita aquí.**
- `construir.py`: arma el sitio. Después de editar: `python3 construir.py`
- `sitio/`: el sitio terminado (lo genera el script; no editar a mano, salvo `css/` y `media/`).
- Se publica solo con GitHub Pages al subir cambios a la rama `dev` (`.github/workflows/pages.yml`).

Datos que se cambian seguido:
- Precios, cupones y WhatsApp: bloque `CONFIG` al inicio del script de `fuente/cotizar.html`.
- Giras: lista `GIRA` al inicio del script de `fuente/gira.html`.
