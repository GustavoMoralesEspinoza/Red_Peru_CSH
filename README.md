# Red de Distribución Chimbote (CHS031) — Modelo OpenDSS

Repositorio con el modelo eléctrico trifásico en **OpenDSS** del alimentador de media tensión **CHS031** (Hidrandina, Chimbote, Perú), listo para ejecutar estudios de flujo de potencia, perfiles de tensión de 24 horas, análisis de pérdidas e integración de generación distribuida.

Todos los archivos del modelo listos para simular se encuentran en la carpeta [`Red_Chimbote/`](Red_Chimbote/).

## Datos base de la red

| Parámetro | Valor |
|---|---|
| Alimentador / Empresa | CHS031 — Hidrandina (Chimbote, Perú) |
| Tensión nominal | 13.8 kV (MT) / 0.4 kV (BT) |
| Frecuencia base | 60 Hz |
| Barra cabecera (raíz) | `N180` (`pu = 1.00`, `Scc3φ = 100 MVA`, `Scc1φ = 80 MVA`) |
| Barras totales | 513 (371 MT + 142 BT — 1,539 nodos trifásicos) |
| Líneas MT | 370 tramos — **21.82 km** totales (82 troncales, 59 derivaciones, 229 ramales) |
| Transformadores (SED) | 142 unidades Δ–Y (13.8/0.4 kV) — **11,826.5 kVA** instalados |
| Cargas | 142 cargas trifásicas — **4,604.7 kW** nominales (`fp = 0.95`: 123 residenciales, 12 comerciales, 7 industriales) |
| Perfiles de carga | 3 curvas diarias de 24 h (`residencial`, `comercial`, `industrial`) |
| Georreferenciación | UTM Zona 17S (`EPSG:32717`) en `BusCoords.dss` y WGS84 en `buses.csv` |

### Flujo base de referencia (*snapshot*)

- **Convergencia:** Sí (`Red_Chimbote/CHS031_Master.dss`)
- **Potencia en cabecera:** ~4,573.5 kW / 1,681.3 kvar
- **Pérdidas totales:** ~123.2 kW (2.69%)

## Estructura del repositorio

```text
.
├── Red_Chimbote/              # Modelo listo para OpenDSS
│   ├── CHS031_Master.dss      # Archivo maestro (ejecutar este archivo)
│   ├── LineCodes.dss          # Códigos de línea (TRONCAL, DERIVACION, RAMAL)
│   ├── Lines.dss              # 370 tramos de línea en MT
│   ├── Transformers.dss       # 142 transformadores 13.8/0.4 kV
│   ├── Loads.dss              # 142 cargas con perfil diario asignado
│   ├── LoadShapes.dss         # Curvas de demanda horaria (24 h)
│   ├── BusCoords.dss          # Coordenadas UTM 17S de todas las barras
│   ├── buses.csv              # Tabla de nodos MT (UTM y lat/lon)
│   └── lines.csv              # Tabla de conectividad y longitudes MT
└── data/                      # Datos fuente procesados y crudos (OSINERGMIN / referencia)
```

## Instrucciones rápidas de uso

### 1. En OpenDSS (interfaz gráfica)

1. Abre `Red_Chimbote/CHS031_Master.dss` en OpenDSS.
2. Selecciona todo (`Ctrl + A`) y ejecuta (`Ctrl + D`) para compilar y resolver el flujo base.
3. Comandos rápidos opcionales:

```dss
! Resultados básicos
Show Voltages LN Nodes
Show Losses
Plot Circuit Power

! Simulación diaria (24 horas)
Set Mode=Daily Stepsize=1h Number=24
Solve
```

### 2. En Python (`OpenDSSDirect.py`)

```bash
pip install OpenDSSDirect.py
```

```python
import opendssdirect as dss

dss.Text.Command("Redirect Red_Chimbote/CHS031_Master.dss")
print("Convergió:", dss.Solution.Converged())
print("Potencia total (kW, kvar):", dss.Circuit.TotalPower())
print("Pérdidas (W, var):", dss.Circuit.Losses())
```

## Origen de los datos

Modelo reconstruido a partir de datos públicos geoespaciales y regulatorios de **OSINERGMIN** (tramos MT y subestaciones de distribución) y calibración de demanda del alimentador **CHS031**.
