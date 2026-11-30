# RedBearPad v3 — placa solo con tact switches 6×6 — Diseño

**Fecha:** 2026-11-30
**Estado:** Aprobado (2026-11-30)
**Rama:** `pcb-v3-tact` (trabajo solo local, sin push)

## Intención

Rediseñar la PCB del mando reemplazando los 10 switches Redragon MX Low Profile
por tact switches. Los 12 botones pasan a ser tact de 6×6 mm; L y R son tact
verticales (acodados) accionados desde el canto superior. Se aprovecha el menor
tamaño de los tact para bajar la altura de la placa y pasar ABXY a diamante y la
cruceta a cruz.

## Metas

- 12 entradas, todas tact 6×6 mm through-hole.
- L y R acodados en el canto superior, con el émbolo asomando fuera del borde.
- ABXY en diamante; cruceta en cruz.
- Placa de **96 × 46 mm** (antes 96 × 64).
- Firmware `redbearpad_xinput` sin cambios: mismo netlist y mismos pines.
- Entrega fabricable: PCB ruteada, DRC de cobre limpio, Gerbers + drill, renders.

## No-metas

- No se toca el firmware ni la asignación de pines.
- No se hace push ni se pide la placa.
- No se diseña carcasa.
- No se conserva compatibilidad mecánica con la v2 (cambian contorno y perforaciones).

## Anti-metas

- Un L/R que no se pueda presionar desde el canto (cuerpo metido hacia dentro).
- Cambiar una net: obligaría a reflashear y rompería el firmware de producción.

## Restricciones

- Blend Micro V1.0 por la cara inferior en J1/J2 (headers hembra 1×14), sin mover:
  J1 en x=40.38, J2 en x=55.62, pin 1 en y=1.667, USB en el borde superior (y=0).
  El módulo ocupa x 38.5–57.5, y 0–42.1. Eso fija el alto mínimo de la placa.
- KiCad 9 en `C:\Program Files\KiCad\9.0`. Los scripts tienen rutas de otra
  máquina (`C:\Users\sebastian.duarte\AppData\...`) en `KICAD_FP` y `KICAD_SYMS`:
  hay que corregirlas.
- 2 capas, 1.6 mm, reglas estándar JLCPCB, sin ensamblado.
- Coordenadas KiCad en mm, origen en la esquina superior izquierda, Y hacia abajo.

## Enfoques considerados

1. **80 × 46 mm, compacta.** 60 % del área actual, pulgares a 48 mm. Descartada
   por el usuario.
2. **96 × 46 mm, solo más baja.** 72 % del área, mantiene 64 mm entre pulgares.
   **Elegida por el usuario**, con cruceta en cruz.
3. **72 × 44 mm, mínima.** Pierde las perforaciones M3 de las esquinas y el
   agarre queda apretado. Descartada.

Previo a eso se descartó mantener 96 × 64 con la grilla de 16 mm: el usuario
pidió evaluar la reducción.

## Diseño

### Contorno y montaje

- Rectángulo 96 × 46 mm, esquinas r = 1 mm.
- 4 perforaciones M3 (Ø3.1 NPTH) en (4,4), (92,4), (4,42), (92,42).

### Footprints

| Uso | Footprint (librería estándar KiCad) |
|---|---|
| 10 frontales (SW1–SW8, SW11, SW12) | `Button_Switch_THT:SW_PUSH_6mm` |
| L y R (SW9, SW10) | `Button_Switch_THT:SW_Tactile_SPST_Angled_PTS645Vx58-2LFS` |

Los footprints Redragon y CAX 4.5 dejan de usarse en la placa (se quedan en la
librería). Modelo 3D: el que traen los footprints de KiCad; si el frontal no
trae uno utilizable, usar `libs/redbearpad.3dshapes/TactSwitch 6x6.step`.

### Posiciones (centro del cuerpo del switch)

Cruceta centrada en (16, 25) y diamante en (80, 25), ambos con radio 9 mm.

| Ref | Función | Posición (x, y) | Net → pin (sin cambios) |
|---|---|---|---|
| SW1 | Arriba | (16, 16) | J1.12 |
| SW2 | Abajo | (16, 34) | J1.10 |
| SW3 | Izquierda | (7, 25) | J1.11 |
| SW4 | Derecha | (25, 25) | J1.9 |
| SW5 | X (izquierda del diamante) | (71, 25) | J2.12 |
| SW6 | Y (arriba) | (80, 16) | J2.11 |
| SW7 | A (abajo) | (80, 34) | J2.9 |
| SW8 | B (derecha) | (89, 25) | J2.8 |
| SW9 | L, acodado | x = 16, canto superior | J1.14 |
| SW10 | R, acodado | x = 80, canto superior | J2.14 |
| SW11 | Select | (32, 40) | J1.13 |
| SW12 | Start | (64, 40) | J2.13 |

`SW_PUSH_6mm` tiene el origen en el pad 1: centro del cuerpo = origen + (3.25, 2.25).
El script compensa ese offset. El footprint tiene dos pads "1" y dos pads "2":
**los cuatro pads reciben net** (el script actual solo asigna el primero de cada
número; hay que iterar todos los pads).

L y R: **orientación 0°** (el footprint ya apunta el émbolo hacia y negativo).
Centro del cuerpo = origen + 2.25 en x, así que origen x = 13.75 (L) y 77.75 (R).
Cara frontal del cuerpo **a ras del borde**: origen y = 2.59. Con la variante
x58 el émbolo sobresale 3.26 mm. El script verifica con un assert que el émbolo
queda fuera del contorno. Holgura calculada al courtyard de Arriba/Y: 5.2 mm.

Convención del diamante: Y arriba, A abajo, X izquierda, B derecha. Coincide
con el firmware actual sin tocarlo.

### Eléctrico

Sin cambios: cada switch une un GPIO a GND, `INPUT_PULLUP`. El netlist esperado
en `scripts/verify_netlist.py` sigue siendo válido tal cual. Planos GND en ambas
caras. Las patas de anclaje de los acodados van a GND (marco metálico que toca el dedo).

### Verificación

1. `verify_netlist.py` pasa sin cambios en `EXPECTED`.
2. Asserts de posición en `gen_pcb.py` actualizados a la tabla de arriba.
3. DRC con `kicad-cli`: 0 sin conectar, 0 cortos, 0 clearance, 0 solapes de courtyard.
4. Renders `docs/render_top.png` y `docs/render_bottom.png` regenerados.
5. Gerbers + drill regenerados y ZIP para JLCPCB.

### Entregables

- `scripts/gen_pcb.py`, `scripts/gen_sch.py` actualizados (footprints, posiciones,
  contorno, rutas de KiCad, keepouts de los NPTH Redragon eliminados).
- `redbearpad.kicad_sch/.net/.kicad_pcb` regenerados y ruteados.
- `fabrication/` regenerado, `README.md` actualizado a v3.
- Commits locales en `pcb-v3-tact`.

## Decisiones mías (no confirmadas por el usuario)

- Through-hole para todos los tact, por firmeza, sobre todo en L y R.
- Start y Select también pasan a 6×6, fuera de la zona de la Blend Micro, en
  (32, 40) y (64, 40): quedan a más de 2 mm del borde del módulo, sin soldaduras tapadas.
- Footprint acodado PTS645V como referencia genérica de tact 6×6 acodado.
- Se sobrescriben los archivos `redbearpad.*` en una rama; la v2 queda en `master`.
- Centro de los grupos en y = 25 y L/R en x = 16 / x = 80.

## Queda al constructor

- Ruteo: Freerouting vía DSN/SES como en la v2 si está disponible; si no, a
  mano o por script. Son 12 nets más GND por planos.
- Si el courtyard de L/R choca con Arriba/Y, bajar el centro de ambos grupos
  hasta 1–2 mm (manteniendo simetría) antes que mover L/R.
- Serigrafía: etiqueta de función junto a cada botón, sin pisar pads. El texto
  "REDBEARPAD" de la v2 en (75, 8) cae sobre R/Y: reubicarlo.
- Freerouting no está en el PATH de esta máquina (Java sí): prever ruteo por script o a mano.
- Borrar DXF/DSN/SES/STEP de la v2 que queden obsoletos, o regenerarlos.
