"""Perfil de tension 24h y potencia en cabecera, a partir del modelo final
(output/CHS031_Master.dss). Genera datos numericos (CSV) + graficos (PNG).
No existia una version previa de este script en el proyecto; se crea aqui
para dejar el analisis 24h reproducible.

Ejecutar con: .venv/Scripts/python.exe scripts/perfil_tension_24h.py
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import opendssdirect as dss

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"

dss.Text.Command("Clear")
dss.Text.Command(f'Compile "{(OUT / "CHS031_Master.dss").as_posix()}"')

dss.Text.Command("Set mode=daily")
dss.Text.Command("Set stepsize=1h")
dss.Text.Command("Set number=1")

bus_names = dss.Circuit.AllBusNames()

vpu_rows = []       # (hora, bus, vpu)
power_rows = []      # (hora, p_kw, q_kvar, p_lineloss_kw, p_total_loss_kw)

for h in range(24):
    dss.Text.Command("Solve")
    for b in bus_names:
        dss.Circuit.SetActiveBus(b)
        vmp = dss.Bus.puVmagAngle()
        mags = [m for m in vmp[0::2] if m > 0]
        if mags:
            vpu_rows.append((h, b, sum(mags) / len(mags)))

    p_kw, q_kvar = dss.Circuit.TotalPower()
    # OJO unidades: LineLosses() ya viene en kW (a diferencia de Losses(), que viene en W).
    # Verificado empiricamente: suma manual de CktElement.Losses() (W) de todas las lineas
    # == LineLosses()[0] solo si a este ultimo NO se lo divide entre 1000.
    p_lineloss_kw, _ = dss.Circuit.LineLosses()
    p_total_loss_kw, _ = dss.Circuit.Losses()
    power_rows.append((h, abs(p_kw), abs(q_kvar), p_lineloss_kw, p_total_loss_kw / 1000.0))

# ---------- Guardar CSV ----------
with open(OUT / "perfil_tension_24h.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["hora", "bus", "vpu"])
    w.writerows(vpu_rows)

with open(OUT / "potencia_cabecera_24h.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["hora", "p_kw", "q_kvar", "p_lineloss_kw", "p_total_loss_kw"])
    w.writerows(power_rows)

# ---------- Estadisticas (impresas, se usan para el .md) ----------
vmin_row = min(vpu_rows, key=lambda r: r[2])
vmax_row = max(vpu_rows, key=lambda r: r[2])
print(f"Vmin global: {vmin_row[2]:.4f} pu en bus {vmin_row[1]} hora {vmin_row[0]}")
print(f"Vmax global: {vmax_row[2]:.4f} pu en bus {vmax_row[1]} hora {vmax_row[0]}")

viol_buses = set()
viol_hours = set()
for h, b, v in vpu_rows:
    if v < 0.95 or v > 1.05:
        viol_buses.add(b)
        viol_hours.add(h)
print(f"N buses con violacion NTCSE (+-5%) en algun momento del dia: {len(viol_buses)} / {len(bus_names)}")
print(f"Horas con al menos una barra en violacion: {sorted(viol_hours)}")

p_peak = max(power_rows, key=lambda r: r[1])
p_valley = min(power_rows, key=lambda r: r[1])
print(f"Potencia cabecera pico: {p_peak[1]:.2f} kW en hora {p_peak[0]}")
print(f"Potencia cabecera valle: {p_valley[1]:.2f} kW en hora {p_valley[0]}")

avg_p = sum(r[1] for r in power_rows) / len(power_rows)
load_factor = avg_p / p_peak[1]
print(f"Potencia promedio 24h: {avg_p:.2f} kW; factor de carga = {load_factor:.4f}")

avg_lineloss = sum(r[3] for r in power_rows) / len(power_rows)
peak_lineloss = [r for r in power_rows if r[0] == p_peak[0]][0][3]
print(f"Perdidas MT (lineas) en hora pico ({p_peak[0]}h): {peak_lineloss:.2f} kW "
      f"({100*peak_lineloss/p_peak[1]:.3f} % de la demanda en esa hora)")
print(f"Perdidas MT (lineas) promedio 24h: {avg_lineloss:.2f} kW")

# ---------- Graficos ----------
buses_sorted = sorted(bus_names)
hours = list(range(24))
by_bus = {b: [None] * 24 for b in buses_sorted}
for h, b, v in vpu_rows:
    by_bus[b][h] = v

fig, ax = plt.subplots(figsize=(14, 8))
for b in buses_sorted:
    ax.plot(hours, by_bus[b], linewidth=0.5, alpha=0.6)
ax.axhline(0.95, color="red", linestyle="--", label="Limite NTCSE (+-5%)")
ax.axhline(1.05, color="red", linestyle="--")
ax.set_xlabel("Hora del dia")
ax.set_ylabel("Tension promedio de fases (pu)")
ax.set_title("Perfil de tension por barra - 24 horas (CHS031)")
ax.legend(loc="lower right")
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(OUT / "perfil_tension_24h.png", dpi=150)

fig2, ax2 = plt.subplots(figsize=(14, 6))
ax2.plot(hours, [r[1] for r in power_rows], marker="o", color="orange")
ax2.set_xlabel("Hora del dia")
ax2.set_ylabel("Potencia activa (kW)")
ax2.set_title("Potencia entregada en la cabecera del alimentador - 24 horas (CHS031)")
ax2.grid(alpha=0.3)
fig2.tight_layout()
fig2.savefig(OUT / "potencia_cabecera_24h.png", dpi=150)

print("\nGraficos guardados en output/perfil_tension_24h.png y output/potencia_cabecera_24h.png")
print("Datos numericos guardados en output/perfil_tension_24h.csv y output/potencia_cabecera_24h.csv")
