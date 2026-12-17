import json
import os
import re
import unicodedata
import urllib.parse
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Guayaquil")
AHORA = datetime.now(TZ)

CAB = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36",
    "Accept": "*/*",
}

NCAA = ("mens-college-basketball", "womens-college-basketball")
PAL = {"saint": "st", "state": "st"}
SEP = re.compile(r"\b(vs\.?|v\.?|at|contra)\b|@|\s-\s|\sx\s", re.I)
HORA = re.compile(r"(\d{1,2}):(\d{2})\s*([AaPp])\.?[Mm]")
CAT_CLAVES = ("evento", "event", "ppv", "deport", "sport", "nba", "nfl", "nhl",
              "mlb", "liga", "copa", "ncaa", "ufc", "wwe", "box", "champions",
              "lmp", "mls", "uefa")

EXTRA = {
    "Paris Saint-Germain": ["psg"],
    "Internazionale": ["inter", "inter milan"],
    "Atletico Madrid": ["atletico de madrid"],
    "Bayern Munich": ["bayern", "fc bayern", "bayern munchen"],
    "Manchester City": ["man city"],
    "Manchester United": ["man united", "man utd"],
    "Tottenham Hotspur": ["spurs"],
    "Athletic Club": ["athletic bilbao"],
    "Borussia Monchengladbach": ["gladbach"],
}


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower().replace("'", "").replace("\u2019", "")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(PAL.get(t, t) for t in s.split())


EXTRA_N = {norm(k): v for k, v in EXTRA.items()}


def error_corto(e):
    codigo = getattr(e, "code", None)
    if codigo:
        return "HTTP " + str(codigo)
    return type(e).__name__


def cargar(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def pedir(url, timeout=180):
    req = urllib.request.Request(url, headers=CAB)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def api(base, user, pwd, accion):
    url = (base + "/player_api.php?username=" + urllib.parse.quote(user)
           + "&password=" + urllib.parse.quote(pwd) + "&action=" + accion)
    return json.loads(pedir(url).decode("utf-8", "replace"))


def parse_m3u(texto):
    items = []
    grupo = ""
    nombre = ""
    for ln in texto.splitlines():
        ln = ln.strip()
        if ln.startswith("#EXTINF"):
            m = re.search(r'group-title="([^"]*)"', ln)
            grupo = m.group(1) if m else ""
            nombre = ln.rsplit(",", 1)[-1].strip() if "," in ln else ""
        elif ln and not ln.startswith("#") and nombre:
            items.append({"i": "", "n": nombre, "cat": grupo})
            nombre = ""
    return items


def descargar(url):
    p = urllib.parse.urlparse(url)
    q = urllib.parse.parse_qs(p.query)
    user = (q.get("username") or [""])[0]
    pwd = (q.get("password") or [""])[0]
    if p.scheme and p.netloc and user and pwd:
        base = p.scheme + "://" + p.netloc
        cats = api(base, user, pwd, "get_live_categories")
        vivos = api(base, user, pwd, "get_live_streams")
        nombres = {}
        if isinstance(cats, list):
            for c in cats:
                nombres[str(c.get("category_id"))] = str(c.get("category_name", ""))
        items = []
        if isinstance(vivos, list):
            for s in vivos:
                items.append({
                    "i": s.get("stream_id", ""),
                    "n": str(s.get("name", "")),
                    "cat": nombres.get(str(s.get("category_id")), ""),
                })
        return items
    return parse_m3u(pedir(url).decode("utf-8", "replace"))


def alias_equipo(liga_id, nombre, idx_eq):
    e = idx_eq.get((liga_id, norm(nombre)))
    ncaa = liga_id in NCAA
    if e:
        vals = [e.get("n"), e.get("c")]
        if not ncaa:
            vals.append(e.get("a"))
    else:
        vals = [nombre]
        toks = (nombre or "").split()
        if ncaa and len(toks) >= 2:
            vals.append(" ".join(toks[:-1]))
    vals += EXTRA_N.get(norm(nombre), [])
    salida = []
    for v in vals:
        a = norm(v)
        if len(a) >= 3 and a not in salida:
            salida.append(a)
    return salida


def hora_evento(h):
    try:
        return int(h[11:13]) * 60 + int(h[14:16])
    except Exception:
        return None


def hora_titulo(titulo):
    m = HORA.search(titulo)
    if not m:
        return None
    h = int(m.group(1)) % 12
    if m.group(3).lower() == "p":
        h += 12
    return h * 60 + int(m.group(2))


def dif_hora(a, b):
    mejor = 9999
    for k in (-2, -1, 0, 1, 2):
        d = (a - b + 60 * k) % 1440
        d = min(d, 1440 - d)
        mejor = min(mejor, d)
    return mejor


def spans(alias_lista, t):
    for a in alias_lista:
        marca = " " + a + " "
        i = t.find(marca)
        while i >= 0:
            yield (i + 1, i + 1 + len(a))
            i = t.find(marca, i + 1)


def casa(ix, t):
    for sa in spans(ix["a"], t):
        for sb in spans(ix["b"], t):
            if sb[1] <= sa[0] or sb[0] >= sa[1]:
                return True
    return False


def indexar(eventos, idx_eq):
    salida = []
    for ev in eventos:
        li = ev.get("liga_id", "")
        a = alias_equipo(li, (ev.get("local") or {}).get("nombre", ""), idx_eq)
        b = alias_equipo(li, (ev.get("visitante") or {}).get("nombre", ""), idx_eq)
        if a and b:
            salida.append({"ev": ev, "a": a, "b": b, "min": hora_evento(ev.get("hora_local", ""))})
    return salida


def cruzar(items, indice):
    cruces = []
    sin = []
    con_sep = 0
    for it in items:
        titulo = it["n"]
        if not SEP.search(titulo):
            continue
        con_sep += 1
        t = " " + norm(titulo) + " "
        cand = [ix for ix in indice if casa(ix, t)]
        if not cand:
            sin.append(it)
            continue
        if len(cand) > 1:
            hm = hora_titulo(titulo)

            def clave(ix):
                if hm is not None and ix["min"] is not None:
                    return (dif_hora(hm, ix["min"]), ix["ev"].get("hora_local", ""))
                return (0, ix["ev"].get("hora_local", ""))

            cand.sort(key=clave)
        cruces.append((it, cand[0]["ev"]))
    return cruces, sin, con_sep


def resumen_evento(ev):
    return {
        "deporte": ev.get("deporte", ""),
        "liga": ev.get("liga", ""),
        "liga_id": ev.get("liga_id", ""),
        "local": {"nombre": (ev.get("local") or {}).get("nombre", ""), "logo": (ev.get("local") or {}).get("logo", "")},
        "visitante": {"nombre": (ev.get("visitante") or {}).get("nombre", ""), "logo": (ev.get("visitante") or {}).get("logo", "")},
        "hora_local": ev.get("hora_local", ""),
        "estado_norm": ev.get("estado_norm", ""),
        "transmision": ev.get("transmision", []),
    }


datos_ev = cargar("eventos.json")
datos_eq = cargar("equipos.json")

idx_eq = {}
for li, lista in (datos_eq.get("ligas") or {}).items():
    for e in lista:
        idx_eq[(li, norm(e.get("n")))] = e

indice = indexar(datos_ev.get("eventos") or [], idx_eq)
print("Eventos indexados:", len(indice))

errores = []
por_lista = {}
listas_out = {}
eventos_out = {}

texto = os.environ.get("LISTAS_URLS", "")
lineas = [x.strip() for x in texto.splitlines() if x.strip()]
if not lineas:
    print("El secreto LISTAS_URLS no existe o esta vacio")

for n, linea in enumerate(lineas, 1):
    if "|" in linea:
        nombre, url = linea.split("|", 1)
    else:
        nombre, url = "lista " + str(n), linea
    nombre = nombre.strip()
    url = url.strip()
    print("=== " + nombre + " ===")
    try:
        items = descargar(url)
    except Exception as e:
        errores.append(nombre + ": " + error_corto(e))
        print("Fallo (" + error_corto(e) + ")")
        continue
    cruces, sin, con_sep = cruzar(items, indice)
    por_lista[nombre] = {"canales": len(items), "con_separador": con_sep, "cruzados": len(cruces)}
    print("Canales:", len(items), "| con separador:", con_sep, "| cruzados:", len(cruces))
    salida = []
    for it, ev in cruces:
        eventos_out[ev["id"]] = resumen_evento(ev)
        salida.append({"i": it["i"], "c": it["n"], "e": ev["id"]})
    listas_out[nombre] = salida
    mostrados = 0
    for it in sin:
        cat = (it["cat"] or "").lower()
        if any(k in cat for k in CAT_CLAVES):
            print("  sin cruzar: " + it["n"] + "  [" + it["cat"] + "]")
            mostrados += 1
            if mostrados >= 40:
                break

total = sum(len(v) for v in listas_out.values())
salida = {
    "actualizado": AHORA.strftime("%Y-%m-%d %H:%M"),
    "total": total,
    "por_lista": por_lista,
    "errores": errores,
    "eventos": eventos_out,
    "listas": listas_out,
}
with open("cotejo.json", "w", encoding="utf-8") as f:
    json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))

print("Canales cruzados:", total, "| Errores:", len(errores))
