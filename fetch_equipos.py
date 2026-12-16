import json
import os
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Guayaquil")
AHORA = datetime.now(TZ)

URL = "https://site.api.espn.com/apis/site/v2/sports/{}/{}/teams?limit=500"
URL_MLB = "https://statsapi.mlb.com/api/v1/teams?sportId=17"

FUT = "F\u00fatbol"
BEI = "B\u00e9isbol"
BAS = "Basquetbol"
AME = "F\u00fatbol americano"
HOC = "Hockey"

LIGAS = [
    (FUT, "soccer", "eng.1", "Inglaterra"),
    (FUT, "soccer", "esp.1", "Espa\u00f1a"),
    (FUT, "soccer", "ita.1", "Italia"),
    (FUT, "soccer", "ger.1", "Alemania"),
    (FUT, "soccer", "fra.1", "Francia"),
    (FUT, "soccer", "por.1", "Portugal"),
    (FUT, "soccer", "ned.1", "Pa\u00edses Bajos"),
    (FUT, "soccer", "usa.1", ""),
    (FUT, "soccer", "mex.1", "M\u00e9xico"),
    (FUT, "soccer", "arg.1", "Argentina"),
    (FUT, "soccer", "bra.1", "Brasil"),
    (FUT, "soccer", "col.1", "Colombia"),
    (FUT, "soccer", "chi.1", "Chile"),
    (FUT, "soccer", "uru.1", "Uruguay"),
    (FUT, "soccer", "ecu.1", "Ecuador"),
    (FUT, "soccer", "per.1", "Per\u00fa"),
    (BEI, "baseball", "mlb", ""),
    (BAS, "basketball", "nba", ""),
    (BAS, "basketball", "mens-college-basketball", ""),
    (BAS, "basketball", "womens-college-basketball", ""),
    (AME, "football", "nfl", ""),
    (HOC, "hockey", "nhl", ""),
]

CABECERAS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36",
    "Accept": "application/json",
}

errores = []
ligas = {}

try:
    with open("equipos.json", encoding="utf-8") as f:
        previo = json.load(f).get("ligas", {})
except Exception:
    previo = {}


def lim(x):
    return (x or "").strip()


def get_json(url):
    req = urllib.request.Request(url, headers=CABECERAS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def equipos_espn(deporte, ruta, codigo, pais):
    data = get_json(URL.format(ruta, codigo))
    sports = data.get("sports") or [{}]
    liga = (sports[0].get("leagues") or [{}])[0]
    nombre_liga = lim(liga.get("name")) or codigo
    salida = []
    vistos = set()
    for item in liga.get("teams") or []:
        t = item.get("team") or {}
        tid = str(t.get("id"))
        if tid in vistos:
            continue
        vistos.add(tid)
        logos = t.get("logos") or []
        e = {
            "n": lim(t.get("displayName")),
            "c": lim(t.get("shortDisplayName")),
            "a": lim(t.get("name")),
            "ab": lim(t.get("abbreviation")),
            "l": logos[0].get("href", "") if logos else "",
            "li": codigo,
            "ln": nombre_liga,
            "d": deporte,
        }
        if pais:
            e["p"] = pais
        salida.append(e)
    return salida


def pais_invernal(nombre):
    s = nombre.lower()
    if "mexicana" in s:
        return "M\u00e9xico"
    if "dominican" in s:
        return "Rep\u00fablica Dominicana"
    if "venezuela" in s:
        return "Venezuela"
    if "puerto rico" in s or "clemente" in s:
        return "Puerto Rico"
    if "australian" in s:
        return "Australia"
    return ""


def equipos_mlb():
    data = get_json(URL_MLB)
    por = {}
    for t in data.get("teams") or []:
        lig = t.get("league") or {}
        nombre_liga = lim(lig.get("name")) or "Liga invernal"
        pais = pais_invernal(nombre_liga)
        if not pais:
            continue
        if lig.get("id"):
            liga_id = "mlb-" + str(lig.get("id"))
        else:
            liga_id = "mlb-" + nombre_liga.lower().replace(" ", "-")
        e = {
            "n": lim(t.get("name")),
            "c": lim(t.get("shortName") or t.get("teamName")),
            "a": lim(t.get("teamName")),
            "ab": lim(t.get("abbreviation")),
            "l": "",
            "li": liga_id,
            "ln": nombre_liga,
            "d": BEI,
            "p": pais,
        }
        por.setdefault(liga_id, []).append(e)
    return por


for deporte, ruta, codigo, pais in LIGAS:
    try:
        lista = equipos_espn(deporte, ruta, codigo, pais)
        if not lista:
            raise Exception("sin equipos")
        ligas[codigo] = lista
    except Exception as e:
        msg = codigo + ": " + str(e)
        if codigo in previo:
            ligas[codigo] = previo[codigo]
            msg += " (se conservaron los datos anteriores)"
        errores.append(msg)

try:
    invernal = equipos_mlb()
    if not invernal:
        raise Exception("sin equipos")
    for liga_id in sorted(invernal):
        ligas[liga_id] = invernal[liga_id]
except Exception as e:
    errores.append("beisbol-invierno: " + str(e) + " (se conservaron los datos anteriores)")
    for k in previo:
        if k.startswith("mlb-") and previo[k] and previo[k][0].get("p"):
            ligas[k] = previo[k]

por_liga = {k: len(v) for k, v in ligas.items()}
total = sum(por_liga.values())

lineas = []
for k, v in ligas.items():
    lineas.append(json.dumps(k) + ":" + json.dumps(v, ensure_ascii=False, separators=(",", ":")))

texto = (
    '{"actualizado":' + json.dumps(AHORA.strftime("%Y-%m-%d %H:%M"))
    + ',"total":' + str(total)
    + ',"errores":' + json.dumps(errores, ensure_ascii=False)
    + ',"por_liga":' + json.dumps(por_liga, separators=(",", ":"))
    + ',"ligas":{\n'
    + ",\n".join(lineas)
    + "\n}}\n"
)

json.loads(texto)

with open("equipos.json", "w", encoding="utf-8") as f:
    f.write(texto)

for k, n in por_liga.items():
    print(k, n)
tam = os.path.getsize("equipos.json")
print("Equipos:", total, "| Errores:", len(errores), "| Tamano:", round(tam / 1024), "KB")
