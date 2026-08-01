"""FASE 2 - generar modelo OpenDSS a partir de la topologia de Fase 1.
Ejecutar con: .venv/Scripts/python.exe scripts/build_opendss.py
"""
import csv
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
DATA = ROOT / "data"

# ---------- Curvas 24h (plan, seccion CURVAS DE CARGA) ----------
CURVES = {
    "residencial": [.35, .30, .28, .27, .28, .32, .42, .50, .48, .45, .42, .42,
                    .45, .48, .45, .44, .45, .50, .62, .85, 1.00, .95, .75, .50],
    "comercial":   [.15, .12, .10, .10, .10, .12, .18, .30, .55, .75, .85, .90,
                    .88, .85, .85, .85, .85, .85, .80, .75, .65, .50, .35, .20],
    "industrial":  [.10, .10, .10, .10, .15, .25, .45, .70, .90, 1.00, 1.00, .98,
                     .85, .80, .90, .95, .95, .90, .75, .55, .35, .20, .15, .10],
}

# ---------- Conductores S2 ----------
LINECODES = {
    "TRONCAL":    {"R1": 0.269, "X1": 0.360},  # AAAC 120mm2
    "DERIVACION": {"R1": 0.461, "X1": 0.382},  # AAAC 70mm2
    "RAMAL":      {"R1": 0.868, "X1": 0.410},  # AAAC 35mm2
}


def linecode_for(kva_aguas_abajo):
    if kva_aguas_abajo > 1500:
        return "TRONCAL"
    if kva_aguas_abajo >= 500:
        return "DERIVACION"
    return "RAMAL"


# ---------- Cargar buses y lineas de Fase 1 ----------
buses = {}
root_id = None
with open(OUT / "buses.csv", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        bid = int(row["bus_id"])
        buses[bid] = row
        if row["es_raiz"] == "1":
            root_id = bid

edges = []
with open(OUT / "lines.csv", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        edges.append((row["line_id"], int(row["bus1"]), int(row["bus2"]),
                       float(row["length_km"]), int(row["inferido"])))

adj = defaultdict(list)
for line_id, b1, b2, length_km, inf in edges:
    adj[b1].append((b2, line_id, length_km, inf))
    adj[b2].append((b1, line_id, length_km, inf))

seds = []
with open(DATA / "sed_processed.csv", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        seds.append(row)

node_kva = defaultdict(float)
node_seds = defaultdict(list)
for s in seds:
    nid = int(s["node_id"])
    node_kva[nid] += float(s["POTINSTALADA_kVA"])
    node_seds[nid].append(s)

# ---------- BFS desde la raiz para direccionar el arbol ----------
parent = {root_id: None}
order = [root_id]
edge_dir = {}  # line_id -> (bus_padre, bus_hijo, length_km, inferido)
visited = {root_id}
queue = [root_id]
while queue:
    u = queue.pop(0)
    for v, line_id, length_km, inf in adj[u]:
        if v not in visited:
            visited.add(v)
            parent[v] = u
            edge_dir[line_id] = (u, v, length_km, inf)
            order.append(v)
            queue.append(v)

assert len(order) == len(buses), f"BFS no alcanzo todos los nodos: {len(order)}/{len(buses)}"

# ---------- kVA aguas abajo por nodo (subarbol) ----------
subtree_kva = {n: node_kva.get(n, 0.0) for n in order}
for u in reversed(order):
    p = parent[u]
    if p is not None:
        subtree_kva[p] += subtree_kva[u]

print(f"kVA aguas abajo en la raiz (= total conectado): {subtree_kva[root_id]:.1f}")

# ---------- LineCodes.dss ----------
with open(OUT / "LineCodes.dss", "w", encoding="utf-8") as f:
    for name, p in LINECODES.items():
        f.write(f"New LineCode.{name} nphases=3 R1={p['R1']} X1={p['X1']} "
                f"R0={p['R1']} X0={p['X1']} units=km\n")

# ---------- LoadShapes.dss ----------
with open(OUT / "LoadShapes.dss", "w", encoding="utf-8") as f:
    for name, vals in CURVES.items():
        mult = " ".join(str(v) for v in vals)
        f.write(f"New Loadshape.{name} npts=24 interval=1 mult=[{mult}]\n")

# ---------- Lines.dss ----------
n_troncal = n_deriv = n_ramal = 0
with open(OUT / "Lines.dss", "w", encoding="utf-8") as f:
    for line_id, (u, v, length_km, inf) in edge_dir.items():
        kva_aguas_abajo = subtree_kva[v]
        lc = linecode_for(kva_aguas_abajo)
        if lc == "TRONCAL":
            n_troncal += 1
        elif lc == "DERIVACION":
            n_deriv += 1
        else:
            n_ramal += 1
        length_km_eff = max(length_km, 0.001)  # evitar longitud 0 en tramos snap-degenerados
        f.write(f"New Line.{line_id} bus1=N{u} bus2=N{v} linecode={lc} "
                f"length={length_km_eff:.5f} units=km ! kVA_aguas_abajo={kva_aguas_abajo:.0f}"
                f"{' INFERIDO' if inf else ''}\n")

print(f"Lineas: {n_troncal} troncal, {n_deriv} derivacion, {n_ramal} ramal")

# ---------- Transformers.dss + Loads.dss ----------
with open(OUT / "Transformers.dss", "w", encoding="utf-8") as f, \
     open(OUT / "Loads.dss", "w", encoding="utf-8") as fl:
    for s in seds:
        cod = s["CODSED"]
        node_id = int(s["node_id"])
        kva = float(s["POTINSTALADA_kVA"])
        kw = float(s["kW_i"])
        tipo = s["tipo"]
        lv_bus = f"SED_{cod}_LV"
        f.write(
            f"New Transformer.T_{cod} phases=3 windings=2 xhl=5 %noloadloss=0.1\n"
            f"~ wdg=1 bus=N{node_id} conn=delta kv=13.8 kva={kva} %r=1\n"
            f"~ wdg=2 bus={lv_bus} conn=wye kv=0.4 kva={kva} %r=1\n"
        )
        fl.write(
            f"New Load.{cod} bus1={lv_bus} phases=3 conn=wye kv=0.4 "
            f"kw={kw:.4f} pf=0.95 model=1 daily={tipo}\n"
        )

# ---------- Linea de cabecera (conectada directamente a la barra raiz) ----------
head_line_id = None
for line_id, (u, v, length_km, inf) in edge_dir.items():
    if u == root_id or v == root_id:
        head_line_id = line_id
        break
assert head_line_id is not None, "no se encontro ninguna linea conectada a la barra raiz"

# ---------- CHS031_Master.dss ----------
# Orden segun la doc oficial de OpenDSS (BusCoords: "Execute after Solve or MakeBusList
# command is executed so that bus lists are defined"): los elementos primero, luego
# EnergyMeter, luego Solve, y Buscoords AL FINAL (lo agrega build_buscoords.py despues,
# una vez existe output/BusCoords.dss).
with open(OUT / "CHS031_Master.dss", "w", encoding="utf-8") as f:
    f.write("Clear\n")
    f.write("Set DefaultBaseFrequency=60\n")
    # "Set LeadLag=Euro" no esta soportado por este motor (OpenDSSDirect 0.14.5); se omite.
    # No afecta T1-T8 (todas las metricas son de magnitud P/Q/V/perdidas, no de angulo de fase),
    # asi que la conexion Delta-Wye (S3) queda con el desplazamiento ANSI por defecto de OpenDSS.
    f.write(f"New Circuit.CHS031 basekv=13.8 pu=1.00 bus1=N{root_id} "
            f"mvasc3=100 mvasc1=80 angle=76 ! S1: Scc3f=100MVA, X/R=4 -> angle=atan(4)\n")
    f.write("Redirect LineCodes.dss\n")
    f.write("Redirect LoadShapes.dss\n")
    f.write("Redirect Lines.dss\n")
    f.write("Redirect Transformers.dss\n")
    f.write("Redirect Loads.dss\n")
    f.write(f"New EnergyMeter.Feeder Line.{head_line_id} 1 ! linea de cabecera, bus1=N{root_id} (raiz Fase 1)\n")
    f.write("Set Voltagebases=[13.8, 0.4]\n")
    f.write("CalcVoltageBases\n")
    f.write("Solve\n")

print(f"Archivos .dss escritos en output/ (linea de cabecera para EnergyMeter: {head_line_id})")

# ---------- Ejecutar Solve snap + daily ----------
import opendssdirect as dss

dss.Text.Command("Clear")
dss.Text.Command(f'Compile "{(OUT / "CHS031_Master.dss").as_posix()}"')
dss.Text.Command("Solve mode=snap")
conv_snap = dss.Solution.Converged()
print(f"Solve snap: converged={conv_snap}, iterations={dss.Solution.Iterations()}")

dss.Text.Command("Solve mode=daily number=24 stepsize=1h")
conv_daily = dss.Solution.Converged()
print(f"Solve daily 24h: converged={conv_daily}")

with open(ROOT / "logs" / "fase2_log.txt", "w", encoding="utf-8") as f:
    f.write("FASE 2 - modelo OpenDSS\n")
    f.write(f"Lineas: {n_troncal} troncal, {n_deriv} derivacion, {n_ramal} ramal (total {len(edge_dir)})\n")
    f.write(f"Transformadores/Cargas: {len(seds)}\n")
    f.write(f"GATE 2: Solve snap converged={conv_snap} -> {'PASA' if conv_snap else 'FALLA'}\n")
    f.write(f"Solve daily 24h converged={conv_daily}\n")

if not conv_snap:
    raise SystemExit("GATE 2 FALLA: snapshot no converge.")
print("GATE 2: PASA (snapshot converge)")
