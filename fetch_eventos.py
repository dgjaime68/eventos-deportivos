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
    "esp.copa_del_rey", "eng.league_cup", "eng.fa", "ksa.1",
    "uefa.europa.conf", "uefa.wchampions", "fra.coupe_de_france",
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


def mlb_datos(dia):
    base = "https://statsapi.mlb.com/api/v1/schedule?sportId=17&date=" + dia + "&hydrate="
    try:
        return get_json(base + "team(league),linescore")
    except Exception:
        return get_json(base + "team(league)")


def norm_texto(txt):
    s = (txt or "").lower()
    if "final" in s or "finished" in s or "full time" in s or s == "ft":
        return "post"
    if "scheduled" in s or "not started" in s or "preview" in s or s in ("", "ns"):
        return "pre"
    return "in"


def lado(comp):
    t = comp.get("team") or comp.get("athlete") or {}
    return {
        "nombre": t.get("displayName") or t.get("shortName") or "",
        "logo": t.get("logo") or (t.get("flag") or {}).get("href") or "",
        "marcador": comp.get("score", ""),
    }


def transmision(comp):
    salida = []
    for b in comp.get("broadcasts") or []:
        for n in b.get("names") or []:
            t = n.strip() if isinstance(n, str) else ""
            if t and t not in salida:
                salida.append(t)
    for g in comp.get("geoBroadcasts") or []:
        m = (g.get("media") or {}).get("shortName")
        t = m.strip() if isinstance(m, str) else ""
        if t and t not in salida:
            salida.append(t)
    return salida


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
            tipo = (ev.get("status") or {}).get("type") or {}
            estado = tipo.get("description", "")
            en = tipo.get("state", "")
            if en not in ("pre", "in", "post"):
                en = norm_texto(estado)
            detalle = tipo.get("shortDetail", "") if en in ("in", "post") else ""
            eventos[eid] = {
                "id": eid,
                "deporte": deporte,
                "liga": liga_nombre,
                "liga_id": codigo,
                "liga_logo": liga_logo,
                "local": lado(local),
                "visitante": lado(visita),
                "hora_utc": ev.get("date", ""),
                "hora_local": hora_local(ev.get("date", "")),
                "estado": estado,
                "estado_norm": en,
                "estado_codigo": tipo.get("name", ""),
                "detalle": detalle,
                "transmision": transmision(comp),
                "fuente": "ESPN",
            }
    if liga_error:
        errores.append(ruta + "/" + codigo + ": " + liga_error)

try:
    for dia in (FECHA_ISO, MANANA_ISO):
        data = mlb_datos(dia)
        for d in data.get("dates") or []:
            for g in d.get("games") or []:
                t = g.get("teams") or {}
                casa = t.get("home") or {}
                fuera = t.get("away") or {}
                ct = casa.get("team") or {}
                ft = fuera.get("team") or {}
                st = g.get("status") or {}
                ls = g.get("linescore") or {}
                lt = ls.get("teams") or {}
                eid = "mlb-" + str(g.get("gamePk"))
                iso = g.get("gameDate", "") or ""
                lig = ct.get("league") or {}
                nombre_liga = lig.get("name") or "Liga invernal"
                if lig.get("id"):
                    liga_id = "mlb-" + str(lig.get("id"))
                else:
                    liga_id = "mlb-" + nombre_liga.lower().replace(" ", "-")
                mapa = {"Preview": "pre", "Live": "in", "Final": "post"}
                en = mapa.get(st.get("abstractGameState", "")) or norm_texto(st.get("detailedState", ""))
                detalle = ""
                if en == "in":
                    detalle = (str(ls.get("inningState", "")) + " " + str(ls.get("currentInningOrdinal", ""))).strip()
                elif en == "post":
                    detalle = st.get("detailedState", "")
                mc = casa.get("score")
                if mc is None:
                    mc = (lt.get("home") or {}).get("runs")
                mv = fuera.get("score")
                if mv is None:
                    mv = (lt.get("away") or {}).get("runs")
                eventos[eid] = {
                    "id": eid,
                    "deporte": BEI,
                    "liga": nombre_liga,
                    "liga_id": liga_id,
                    "liga_logo": "",
                    "local": {"nombre": ct.get("name", ""), "logo": "", "marcador": "" if mc is None else str(mc), "id_equipo": ct.get("id", "")},
                    "visitante": {"nombre": ft.get("name", ""), "logo": "", "marcador": "" if mv is None else str(mv), "id_equipo": ft.get("id", "")},
                    "hora_utc": iso,
                    "hora_local": hora_local(iso),
                    "estado": st.get("detailedState", ""),
                    "estado_norm": en,
                    "estado_codigo": st.get("statusCode", ""),
                    "detalle": detalle,
                    "transmision": [],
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
        est = ev.get("strStatus", "") or ""
        en = norm_texto(est)
        eventos[eid] = {
            "id": eid,
            "deporte": "Box",
            "liga": ev.get("strLeague", "Boxeo"),
            "liga_id": "tsdb-" + str(ev.get("idLeague", "")),
            "liga_logo": ev.get("strLeagueBadge", "") or "",
            "local": {"nombre": a, "logo": ev.get("strHomeTeamBadge", "") or "", "marcador": ""},
            "visitante": {"nombre": b, "logo": ev.get("strAwayTeamBadge", "") or "", "marcador": ""},
            "hora_utc": iso,
            "hora_local": hora_local(iso),
            "estado": est,
            "estado_norm": en,
            "estado_codigo": est,
            "detalle": est if en != "pre" else "",
            "transmision": [],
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
conteo = {}
for e in lista:
    conteo[e["liga_id"]] = conteo.get(e["liga_id"], 0) + 1
print("Eventos por liga:", json.dumps(conteo, ensure_ascii=False, sort_keys=True))
for er in errores:
    print("  error:", er[:200])

