import json
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Guayaquil")
AHORA = datetime.now(TZ)
FECHA = AHORA.strftime("%Y%m%d")
FECHA_ISO = AHORA.strftime("%Y-%m-%d")

BASE = "https://site.api.espn.com/apis/site/v2/sports/{}/{}/scoreboard?dates={}&limit=300{}"

FUT = "F\u00fatbol"
BEI = "B\u00e9isbol"
BAS = "Basquetbol"
AME = "F\u00fatbol americano"
HOC = "Hockey"

SOCCER = [
    "eng.1", "esp.1", "ita.1", "ger.1", "fra.1", "por.1", "ned.1",
    "uefa.champions", "uefa.europa",
    "usa.1", "mex.1", "concacaf.champions", "concacaf.gold",
    "arg.1", "bra.1", "col.1", "chi.1", "uru.1", "ecu.1", "per.1",
    "conmebol.libertadores", "conmebol.sudamericana", "fifa.world",
]

BASEBALL = [
    "mlb", "mexican-winter-league", "dominican-winter-league",
    "venezuelan-winter-league", "puerto-rican-winter-league",
    "caribbean-series",
]

LIGAS = []
for c in SOCCER:
    LIGAS.append((FUT, "soccer", c, ""))
for c in BASEBALL:
    LIGAS.append((BEI, "baseball", c, ""))
LIGAS.append((BAS, "basketball", "nba", ""))
LIGAS.append((BAS, "basketball", "mens-college-basketball", "&groups=50"))
LIGAS.append((BAS, "basketball", "womens-college-basketball", "&groups=50"))
LIGAS.append((AME, "football", "nfl", ""))
LIGAS.append((AME, "football", "college-football", "&groups=80"))
LIGAS.append((HOC, "hockey", "nhl", ""))

errores = []


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)


def lado(comp):
    t = comp.get("team") or comp.get("athlete") or {}
    return {
        "nombre": t.get("displayName") or t.get("shortName") or "",
        "logo": t.get("logo") or (t.get("flag") or {}).get("href") or "",
        "marcador": comp.get("score", ""),
    }


def hora_local(iso):
    try:
        d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return d.astimezone(TZ).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return ""


eventos = {}

for deporte, ruta, codigo, extra in LIGAS:
    try:
        data = get_json(BASE.format(ruta, codigo, FECHA, extra))
        liga = (data.get("leagues") or [{}])[0]
        liga_nombre = liga.get("name", codigo)
        liga_logo = (liga.get("logos") or [{}])[0].get("href", "")
        for ev in data.get("events", []):
            comp = (ev.get("competitions") or [{}])[0]
            cs = comp.get("competitors", [])
            if len(cs) < 2:
                continue
            local = next((c for c in cs if c.get("homeAway") == "home"), cs[0])
            visita = next((c for c in cs if c.get("homeAway") == "away"), cs[1])
            eid = "espn-" + codigo + "-" + str(ev.get("id"))
            estado = ((ev.get("status") or {}).get("type") or {}).get("description", "")
            eventos[eid] = {
                "id": eid,
                "deporte": deporte,
                "liga": liga_nombre,
                "liga_logo": liga_logo,
                "local": lado(local),
                "visitante": lado(visita),
                "hora_utc": ev.get("date", ""),
                "hora_local": hora_local(ev.get("date", "")),
                "estado": estado,
                "fuente": "ESPN",
            }
    except Exception as e:
        errores.append(ruta + "/" + codigo + ": " + str(e))

try:
    url = "https://www.thesportsdb.com/api/v1/json/3/eventsday.php?d=" + FECHA_ISO + "&s=Boxing"
    data = get_json(url)
    for ev in data.get("events") or []:
        nombre = ev.get("strEvent", "")
        partes = nombre.split(" vs ")
        a = ev.get("strHomeTeam") or partes[0]
        b = ev.get("strAwayTeam") or (partes[1] if len(partes) > 1 else "")
        eid = "tsdb-" + str(ev.get("idEvent"))
        iso = ev.get("strTimestamp", "") or ""
        if iso and not iso.endswith("Z") and "+" not in iso:
            iso += "Z"
        eventos[eid] = {
            "id": eid,
            "deporte": "Box",
            "liga": ev.get("strLeague", "Boxeo"),
            "liga_logo": ev.get("strLeagueBadge", "") or "",
            "local": {"nombre": a, "logo": ev.get("strHomeTeamBadge", "") or "", "marcador": ""},
            "visitante": {"nombre": b, "logo": ev.get("strAwayTeamBadge", "") or "", "marcador": ""},
            "hora_utc": iso,
            "hora_local": hora_local(iso),
            "estado": ev.get("strStatus", "") or "",
            "imagen": ev.get("strThumb", "") or "",
            "fuente": "TheSportsDB",
        }
except Exception as e:
    errores.append("box: " + str(e))

lista = sorted(eventos.values(), key=lambda x: (x["hora_utc"], x["deporte"]))

salida = {
    "fecha": FECHA_ISO,
    "actualizado": AHORA.strftime("%Y-%m-%d %H:%M"),
    "zona_horaria": "America/Guayaquil",
    "total": len(lista),
    "eventos": lista,
    "errores": errores,
}

with open("eventos.json", "w", encoding="utf-8") as f:
    json.dump(salida, f, ensure_ascii=False, indent=2)

print("Eventos:", len(lista), "| Errores:", len(errores))
