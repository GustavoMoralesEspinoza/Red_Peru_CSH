# Red de Distribución Chimbote (CHS031) — OpenDSS

Modelo trifásico en **OpenDSS** del alimentador de media tensión **CHS031** (Hidrandina, Chimbote, Perú), listo para estudios de flujo de potencia, perfiles de tensión 24 h, pérdidas e integración de recursos energéticos distribuidos.

![Topología de la red CHS031](output/red_chs031.png)

## Datos base de la red

| Parámetro | Valor |
|---|---|
| Alimentador / Empresa | CHS031 — Hidrandina (Chimbote, Perú) |
| Tensión nominal | 13.8 kV (MT) / 0.4 kV (BT) |
| Frecuencia base | 60 Hz |
| Barra cabecera (raíz) | `N180` (`pu = 1.00`, `Scc3φ = 100 MVA`, `Scc1φ = 80 MVA`) |
| Barras totales | 513 (371 en MT + 142 en BT — 1,539 nodos trifásicos) |
| Líneas MT | 370 tramos — **21.82 km** totales (82 troncales, 59 derivaciones, 229 ramales) |
| Transformadores (SED) | 142 unidades Δ–Y (13.8/0.4 kV) — **11,826.5 kVA** instalados |
| Cargas | 142 cargas trifásicas — **4,604.7 kW** nominales (`fp = 0.95`, 123 residenciales, 12 comerciales, 7 industriales) |
| Perfiles de carga | 3 curvas diarias de 24 h (`residencial`, `comercial`, `industrial`) |
| Coordenadas | UTM Zona 17S (`EPSG:32717`) en `BusCoords.dss` (y WGS84 en `buses.csv`) |

### Resultados de referencia (flujo base *snapshot*)

- **Convergencia:** Sí (`CHS031_Master.dss`)
- **Potencia en cabecera:** ~4,573.5 kW / 1,681.3 kvar
- **Pérdidas totales:** ~123.2 kW (2.69%)

## Estructura del repositorio

```text
Red_Chimbote/
├── CHS031_Master.dss   # Archivo maestro (ejecutar este archivo)
├── LineCodes.dss       # Códigos de línea (TRONCAL, DERIVACION, RAMAL)
├── Lines.dss           # 370 tramos de línea en MT
├── Transformers.dss    # 142 transformadores de distribución 13.8/0.4 kV
├── Loads.dss           # 142 cargas con asignación de perfil diario
├── LoadShapes.dss      # Curvas de demanda horaria (24 h)
├── BusCoords.dss       # Coordenadas UTM 17S de todas las barras
├── buses.csv           # Tabla de nodos MT (UTM y lat/lon)
├── lines.csv           # Tabla de conectividad y longitudes de tramos MT
└── output/             # Gráficos de referencia (topología, tensión y potencia 24 h)
```

## Instrucciones rápidas de uso

### 1. En OpenDSS (interfaz gráfica)

1. Abre `CHS031_Master.dss` en OpenDSS.
2. Selecciona todo (`Ctrl + A`) y ejecuta (`Ctrl + D`) para compilar y resolver el flujo base (*snapshot*).
3. Comandos rápidos opcionales en OpenDSS:

```dss
! Mostrar resultados básicos
Show Voltages LN Nodes
Show Losses
Plot Circuit Power

! Simulación diaria de 24 horas
Set Mode=Daily Stepsize=1h Number=24
Solve
```

### 2. En Python (`opendssdirect.py`)

```bash
pip install OpenDSSDirect.py
```

```python
import opendssdirect as dss

dss.Text.Command("Redirect CHS031_Master.dss")
print("Convergió:", dss.Solution.Converged())
print("Potencia total (kW, kvar):", dss.Circuit.TotalPower())
print("Pérdidas (W, var):", dss.Circuit.Losses())
```

## Referencia de datos

Modelo reconstruido a partir de datos públicos geoespaciales y regulatorios de **OSINERGMIN** (tramos MT y subestaciones de distribución) y calibración de demanda del alimentador **CHS031**.
