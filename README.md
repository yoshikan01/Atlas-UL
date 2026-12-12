# Atlas UL

Portal de estadísticas de la **Biblioteca Universidad de la Libertad**: indicadores del Banco Mundial, INEGI, Banco de México y proyecciones del FMI, con gráficas, mapas, tablas descargables, citas en APA, dossiers por carrera y actividades en clase.

En línea: https://yoshikan01.github.io/Atlas-UL/

## Cómo se actualizan INEGI y Banco de México
La página **no lleva tokens**. Cada día, la tarea `Actualizar datos` (GitHub Actions) consulta INEGI y Banxico con los tokens guardados como secretos del repositorio y guarda los resultados en `data/`. Atlas UL lee esos archivos.

Secretos necesarios (Settings → Secrets and variables → Actions):
- `INEGI_TOKEN`
- `BANXICO_TOKEN`

Para actualizar a mano: pestaña **Actions** → **Actualizar datos** → **Run workflow**.

## Archivos
- `index.html`: la aplicación completa (un solo archivo).
- `scripts/actualizar_datos.py` y `.github/workflows/datos.yml`: actualización diaria de datos.
- `intermediario/Code.gs`: alternativa con Google Apps Script para consultas en vivo (opcional).
