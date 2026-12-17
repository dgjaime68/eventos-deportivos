import json
import os
import urllib.parse
import urllib.request

CAB = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36",
    "Accept": "*/*",
}

CLAVES = ("evento", "deporte", "nba", "nfl", "nhl", "mlb", "liga", "espn",
          "fox sports", "bein", "dazn", "ufc", "wwe", "futbol", "copa")


def pedir(url, timeout=120):
    req = urllib.request.Request(url, headers=CAB)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def error_corto(e):
    codigo = getattr(e, "code", None)
    if codigo:
        return "HTTP " + str(codigo)
    return type(e).__name__


def api(base, user, pwd, accion):
    url = (base + "/player_api.php?username=" + urllib.parse.quote(user)
           + "&password=" + urllib.parse.quote(pwd) + "&action=" + accion)
    estado, cuerpo = pedir(url)
    return estado, json.loads(cuerpo.decode("utf-8", "replace"))


def probar_xtream(base, user, pwd):
    try:
        estado, cats = api(base, user, pwd, "get_live_categories")
    except Exception as e:
        print("Categorias: fallo (" + error_corto(e) + ")")
        return
    if not isinstance(cats, list):
        print("Categorias: respuesta inesperada")
        return
    print("Categorias: HTTP " + str(estado) + ", " + str(len(cats)) + " categorias")
    try:
        estado, vivos = api(base, user, pwd, "get_live_streams")
    except Exception as e:
        print("Canales en vivo: fallo (" + error_corto(e) + ")")
        return
    if not isinstance(vivos, list):
        print("Canales en vivo: respuesta inesperada")
        return
    print("Canales en vivo: HTTP " + str(estado) + ", " + str(len(vivos)) + " canales")
    nombres_cat = {}
    for c in cats:
        nombres_cat[str(c.get("category_id"))] = str(c.get("category_name", ""))
    conteo = {}
    for s in vivos:
        cid = str(s.get("category_id"))
        conteo[cid] = conteo.get(cid, 0) + 1
    print("Categorias de deportes y eventos:")
    for cid, nom in nombres_cat.items():
        if any(k in nom.lower() for k in CLAVES):
            print("  " + nom + " : " + str(conteo.get(cid, 0)))
    print("Muestra de canales de categorias EVENTO:")
    n = 0
    for s in vivos:
        nom = nombres_cat.get(str(s.get("category_id")), "").lower()
        if "evento" in nom:
            print("  " + str(s.get("name", "")))
            n += 1
            if n >= 12:
                break


def probar_m3u(url):
    try:
        estado, cuerpo = pedir(url, 180)
    except Exception as e:
        print("Descarga: fallo (" + error_corto(e) + ")")
        return
    texto = cuerpo.decode("utf-8", "replace")
    print("Descarga: HTTP " + str(estado) + ", " + str(round(len(cuerpo) / 1024)) + " KB")
    print("Entradas #EXTINF: " + str(texto.count("#EXTINF")))


texto = os.environ.get("LISTAS_URLS", "")
lineas = [x.strip() for x in texto.splitlines() if x.strip()]
if not lineas:
    print("El secreto LISTAS_URLS no existe o esta vacio")
    raise SystemExit(0)

for i, linea in enumerate(lineas, 1):
    if "|" in linea:
        nombre, url = linea.split("|", 1)
    else:
        nombre, url = "lista " + str(i), linea
    nombre = nombre.strip()
    url = url.strip()
    print("=== " + nombre + " ===")
    p = urllib.parse.urlparse(url)
    q = urllib.parse.parse_qs(p.query)
    user = (q.get("username") or [""])[0]
    pwd = (q.get("password") or [""])[0]
    if p.scheme and p.netloc and user and pwd:
        probar_xtream(p.scheme + "://" + p.netloc, user, pwd)
    else:
        probar_m3u(url)
