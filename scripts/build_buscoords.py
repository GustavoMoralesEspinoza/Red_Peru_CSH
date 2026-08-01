"""Genera output/BusCoords.dss para 'Plot Circuit' en OpenDSS desktop.
No modifica ningun parametro electrico; solo visualizacion.
Ejecutar con: .venv/Scripts/python.exe scripts/build_buscoords.py
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
DATA = ROOT / "data"


def extract_bus_names(text, patterns):
    names = set()
    for pat in patterns:
        for m in re.finditer(pat, text):
            names.add(m.group(1))
    return names


lines_txt = (OUT / "Lines.dss").read_text(encoding="utf-8")
xf_txt = (OUT / "Transformers.dss").read_text(encoding="utf-8")
loads_txt = (OUT / "Loads.dss").read_text(encoding="utf-8")

model_buses = set()
model_buses |= extract_bus_names(lines_txt, [r"bus1=(\S+)", r"bus2=(\S+)"])
model_buses |= extract_bus_names(xf_txt, [r"bus=(\S+)"])
model_buses |= extract_bus_names(loads_txt, [r"bus1=(\S+)"])

# ---------- Coordenadas de nodos MV (output/buses.csv, Fase 1) ----------
mv_coords = {}
with open(OUT / "buses.csv", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        name = f"N{row['bus_id']}"
        mv_coords[name] = (row["x_utm"], row["y_utm"])

# ---------- Coordenadas de barras LV de SED (data/sed_processed.csv, Fase 1) ----------
lv_coords = {}
with open(DATA / "sed_processed.csv", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        name = f"SED_{row['CODSED']}_LV"
        lv_coords[name] = (row["x_utm"], row["y_utm"])

all_coords = {}
all_coords.update(mv_coords)
all_coords.update(lv_coords)

# ---------- Cruce exacto de nombres ----------
matched = []
missing = []
for b in sorted(model_buses):
    if b in all_coords:
        matched.append(b)
    else:
        missing.append(b)

# nombres de coordenadas que no se usan en el modelo (informativo, no error)
unused_coord_names = sorted(set(all_coords) - model_buses)

print(f"Barras en el modelo: {len(model_buses)}")
print(f"Barras con coordenada asignada: {len(matched)}")
print(f"Barras SIN coordenada (reportar, no adivinar): {len(missing)}")
for m in missing:
    print("  FALTA:", m)
if unused_coord_names:
    print(f"Coordenadas disponibles pero no usadas por ninguna barra del modelo: {len(unused_coord_names)}")

# ---------- Escribir BusCoords.dss (solo barras que matchean exacto, sin adivinar) ----------
with open(OUT / "BusCoords.dss", "w", encoding="utf-8") as f:
    for b in matched:
        x, y = all_coords[b]
        f.write(f"{b},{x},{y}\n")

print(f"\noutput/BusCoords.dss escrito con {len(matched)} barras.")

# ---------- Agregar 'Buscoords BusCoords.dss' a CHS031_Master.dss ----------
master_path = OUT / "CHS031_Master.dss"
master_lines = master_path.read_text(encoding="utf-8").splitlines()

master_lines = [l for l in master_lines if l.strip().lower() != "buscoords buscoords.dss"]

# BusCoords DEBE ir despues de Solve/MakeBusList (doc oficial OpenDSS: "Execute after Solve
# or MakeBusList command is executed so that bus lists are defined"). Se busca el ULTIMO
# "Solve" del archivo y se inserta justo despues; si no hay Solve, se agrega "MakeBusList"
# primero (fallback minimo para no violar el requisito).
solve_idx = None
for i, l in enumerate(master_lines):
    if l.strip().lower() == "solve" or l.strip().lower().startswith("solve "):
        solve_idx = i  # se queda con la ULTIMA ocurrencia

if solve_idx is None:
    print("ADVERTENCIA: CHS031_Master.dss no tiene un 'Solve'. Se agrega 'MakeBusList' antes de Buscoords.")
    master_lines.append("MakeBusList")
    master_lines.append("Buscoords BusCoords.dss")
else:
    master_lines.insert(solve_idx + 1, "Buscoords BusCoords.dss")

master_path.write_text("\n".join(master_lines) + "\n", encoding="utf-8")
print("Linea 'Buscoords BusCoords.dss' colocada DESPUES de Solve en CHS031_Master.dss.")
