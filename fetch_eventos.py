import json
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Guayaquil")
AHORA = datetime.now(TZ)
FECHA = AHORA.strftime("%Y%m%d")
FECHA_ISO = AHORA.strftime("%Y-%m-%d")

BASE = "https://site.api.espn.com/apis/site/v2/sports/{}/{}/scoreboard?dates={}&limit=300{}"

LIGAS = [
    ("Fútbol", "soccer", "eng.1", ""),
    ("Fútbol", "soccer", "esp.1", ""),
    ("Fútbol", "soccer", "ita.1", ""),
    ("Fútbol", "soccer", "ger.1", ""),
    ("Fútbol", "soccer", "fra.1", ""),
    ("Fútbol", "soccer", "por.1", ""),
    ("Fútbol", "soccer", "ned.1", ""),
    ("Fútbol", "soccer", "uefa.champions", ""),
    ("Fútbol", "soccer", "uefa.europa", ""),
    ("Fútbol", "soccer", "usa.1", ""),
    ("Fútbol", "soccer", "mex.1", ""),
    ("Fútbol", "soccer", "concacaf.champions", ""),
    ("Fútbol", "soccer", "concacaf.gold", ""),
    ("Fútbol", "soccer", "arg.1", ""),
    ("Fútbol", "soccer", "bra.1", ""),
    ("Fútbol", "soccer", "col.1", ""),
    ("Fútbol", "soccer", "chi.1", ""),
    ("Fútbol", "soccer", "uru.1", ""),
    ("Fútbol", "soccer", "ecu.1", ""),
    ("Fútbol", "soccer", "per.1", ""),
    ("Fútbol", "soccer", "conmebol.libertadores", ""),
    ("Fútbol", "soccer", "conmebol.sudamericana", ""),
    ("Fútbol", "soccer", "fifa.world", ""),
    ("Béisbol", "baseball", "mlb", ""),
    ("Béisbol", "baseball", "mexican-winter-league", ""),
    ("Béisbol", "baseball", "dominican-winter-league", ""),
    ("Béisbol", "baseball", "venezuelan-winter-league", ""),
    ("Béisbol", "baseball", "puerto-rican-winter-league", ""),
    ("Béisbol"
