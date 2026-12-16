import json
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

DIAS_FUTBOL = 7

TZ = ZoneInfo("America/Guayaquil")
AHORA = datetime.now(TZ)
FECHA = AHORA.strftime("%Y%m%d")
FECHA_ISO = AHORA.strftime("%Y-%m-%d")
MANANA_ISO = (AHORA + timedelta(days=1)).strftime("%Y-%m-%d")
DIAS_LISTA = [(AHORA + timedelta(days=i)).strftime("%Y%m%d") for i in range(DIAS_FUTBOL)]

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

CABECERAS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36",
    "Accept": "application/json",
}


def get_json(url):
    req = urllib.request.Request(url, headers=CABECERAS)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)


def box_datos(fecha_iso):
    ultimo = None
    for clave in ("123", "3"):
        url = "https://www.thesportsdb.com/api/v1/json/" + clave + "/eventsday.php?d=" + fecha_iso + "&s=Boxing"
        try:
            return get_json(url)
        except Exception as e:
            ultimo = e
    raise ultimo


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
    fechas = DIAS_LISTA if deporte == FUT else [FECHA]
    liga_error = None
    for fch in fechas:
        try:
            data = get_json(BASE.format(ruta, codigo, fch, extra))
        except Exception as e:
            liga_error = str(e)
            continue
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
    if liga_error:
        errores.append(ruta + "/" + codigo + ": " + liga_error)

try:
    for dia in (FECHA_ISO, MANANA_ISO):
        url = "https://statsapi.mlb.com/api/v1/schedule?sportId=17&hydrate=team(league)&date=" + dia
        data = get_json(url)
        for d in data.get("dates") or []:
            for g in d.get("games") or []:
                t = g.get("teams") or {}
                casa = t.get("home") or {}
                fuera = t.get("away") or {}
                ct = casa.get("team") or {}
                ft = fuera.get("team") or {}
                eid = "mlb-" + str(g.get("gamePk"))
                iso = g.get("gameDate", "") or ""
                nombre_liga = (ct.get("league") or {}).get("name") or "Liga invernal"
                eventos[eid] = {
                    "id": eid,
                    "deporte": BEI,
                    "liga": nombre_liga,
                    "liga_logo": "",
                    "local": {"nombre": ct.get("name", ""), "logo": "", "marcador": str(casa.get("score", ""))},
                    "visitante": {"nombre": ft.get("name", ""), "logo": "", "marcador": str(fuera.get("score", ""))},
                    "hora_utc": iso,
                    "hora_local": hora_local(iso),
                    "estado": (g.get("status") or {}).get("detailedState", ""),
                    "fuente": "MLB",
                }
except Exception as e:
    errores.append("beisbol-invierno: " + str(e))

try:
    data = box_datos(FECHA_ISO)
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
