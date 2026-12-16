import json
import os

with open("eventos.json", encoding="utf-8") as f:
    datos = json.load(f)

SLUGS = {
    "Fútbol": "futbol",
    "Béisbol": "beisbol",
    "Basquetbol": "basquetbol",
    "Fútbol americano": "futbol-americano",
    "Hockey": "hockey",
    "Box": "box",
}

os.makedirs("datos", exist_ok=True)
indice = []

for deporte, slug in SLUGS.items():
    lista = [e for e in datos["eventos"] if e["deporte"] == deporte]
    salida = {
        "fecha": datos["fecha"],
        "actualizado": datos["actualizado"],
        "deporte": deporte,
        "total": len(lista),
        "eventos": lista,
    }
    with open(f"datos/{slug}.json", "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=2)
    indice.append({"deporte": deporte, "archivo": f"datos/{slug}.json", "total": len(lista)})

with open("datos/indice.json", "w", encoding="utf-8") as f:
    json.dump({"fecha": datos["fecha"], "deportes": indice}, f, ensure_ascii=False, indent=2)

print("Archivos por deporte generados")
