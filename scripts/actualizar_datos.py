"""Actualiza los datos de INEGI y Banco de México para Atlas UL.

Corre cada día en GitHub Actions. Los tokens llegan como secretos
(INEGI_TOKEN y BANXICO_TOKEN) y nunca se escriben en los archivos.
Resultado: data/inegi/<clave>.json, data/banxico/<serie>.json y data/estado.json
"""
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.request

INEGI_TOKEN = os.environ.get("INEGI_TOKEN", "").strip()
BANXICO_TOKEN = os.environ.get("BANXICO_TOKEN", "").strip()
DATA = os.path.join(os.path.dirname(__file__), "..", "data")

# Indicadores del INEGI con datos por entidad (Banco de Indicadores BISE)
INEGI = {
    "1002000001": "Población total",
    "3105001001": "Densidad de población (hab/km²)",
    "1005000038": "Grado promedio de escolaridad (años)",
    "1002000050": "Tasa de alfabetización de 15 a 24 años (%)",
    "6207019042": "Porcentaje de viviendas con internet",
    "6207019046": "Porcentaje de viviendas con computadora",
    "6207019018": "Porcentaje de población afiliada a servicios de salud",
    "6207019034": "Porcentaje de población hablante de lengua indígena",
    "1002000010": "Edad mediana (años)",
    "1002000013": "Promedio de hijos nacidos vivos",
    "1002000024": "Relación hombres-mujeres (hombres por cada 100 mujeres)",
}
BANXICO = {
    "SF43718": "Tipo de cambio FIX (pesos por dólar)",
    "SF61745": "Tasa objetivo del Banco de México (%)",
    "SF43783": "TIIE a 28 días (%)",
    "SP30578": "Inflación anual INPC (%)",
}
ESTADOS = [f"{i:02d}" for i in range(1, 33)]


class TokenError(Exception):
    pass


def pedir(url, headers=None, intentos=3):
    """GET con reintentos. Nunca imprime la URL (lleva el token)."""
    ultimo = None
    for n in range(intentos):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "AtlasUL/1.0", **(headers or {})})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.status, r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            cuerpo = e.read().decode("utf-8", "replace")
            if "token" in cuerpo.lower():
                raise TokenError()
            if e.code in (400, 404):
                return e.code, cuerpo
            ultimo = f"HTTP {e.code}"
        except Exception as e:  # red, tiempo agotado
            ultimo = type(e).__name__
        time.sleep(2 * (n + 1))
    raise RuntimeError(ultimo or "error")


def guardar(ruta, obj):
    ruta = os.path.join(DATA, ruta)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))


def inegi_estado(clave, cve):
    for area in (cve, "070000" + cve):
        url = (f"https://www.inegi.org.mx/app/api/indicadores/desarrolladores/jsonxml/INDICATOR/"
               f"{clave}/es/{area}/true/BISE/2.0/{INEGI_TOKEN}?type=json")
        st, txt = pedir(url)
        if st != 200:
            continue
        try:
            obs = json.loads(txt)["Series"][0]["OBSERVATIONS"]
        except Exception:
            continue
        obs = [o for o in obs if o.get("OBS_VALUE") not in ("", None)]
        if obs:
            o = obs[-1]
            return {"id": cve, "v": round(float(o["OBS_VALUE"]), 6), "y": o["TIME_PERIOD"]}
    return None


def actualizar_inegi(ahora):
    if not INEGI_TOKEN:
        return {"ok": False, "error": "sin_token"}
    hechos, errores = 0, []
    for clave, nombre in INEGI.items():
        try:
            filas = []
            for cve in ESTADOS:
                f = inegi_estado(clave, cve)
                if f:
                    filas.append(f)
                time.sleep(0.15)
            if len(filas) >= 30:
                guardar(f"inegi/{clave}.json", {"id": clave, "nombre": nombre, "fuente": "BISE", "actualizado": ahora, "rows": filas})
                hechos += 1
            else:
                errores.append(f"{clave}: solo {len(filas)} entidades")
        except TokenError:
            return {"ok": False, "error": "token"}
        except Exception as e:
            errores.append(f"{clave}: {e}")
    return {"ok": hechos > 0, "n": hechos, "errores": errores, **({} if hechos else {"error": "sin datos"})}


def actualizar_banxico(ahora):
    if not BANXICO_TOKEN:
        return {"ok": False, "error": "sin_token"}
    fin = dt.date.today()
    ini = fin.replace(year=fin.year - 20)
    hechos, errores = 0, []
    for serie, nombre in BANXICO.items():
        url = f"https://www.banxico.org.mx/SieAPIRest/service/v1/series/{serie}/datos/{ini}/{fin}?mediaType=json"
        try:
            st, txt = pedir(url, {"Bmx-Token": BANXICO_TOKEN})
            if st != 200:
                errores.append(f"{serie}: HTTP {st}")
                continue
            datos = json.loads(txt)["bmx"]["series"][0].get("datos", [])
            pts = []
            for d in datos:
                try:
                    dd, mm, yy = d["fecha"].split("/")
                    pts.append([f"{yy}-{mm}-{dd}", float(str(d["dato"]).replace(",", ""))])
                except (ValueError, KeyError):
                    pass
            if pts:
                guardar(f"banxico/{serie}.json", {"id": serie, "nombre": nombre, "actualizado": ahora, "pts": pts})
                hechos += 1
        except TokenError:
            return {"ok": False, "error": "token"}
        except Exception as e:
            errores.append(f"{serie}: {e}")
    return {"ok": hechos > 0, "n": hechos, "errores": errores, **({} if hechos else {"error": "sin datos"})}


def main():
    ahora = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    estado = {"actualizado": ahora, "inegi": actualizar_inegi(ahora), "banxico": actualizar_banxico(ahora)}
    guardar("estado.json", estado)
    print(json.dumps(estado, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
