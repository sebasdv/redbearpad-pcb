# RedBearPad v3 — Mando XInput de 12 tact switches para RedBearLab Blend Micro

PCB de **96 × 46 mm**. Mando estilo SNES orientado a juegos de plataforma que se
enumera como **control de Xbox 360 (XInput)** y Steam reconoce de forma nativa.
12 entradas a GND con pull-up interno (activo en bajo), todas **tact switch
6×6 mm through-hole**: 10 frontales + **L y R acodados** en el canto superior,
accionados de lado. La Blend Micro V1.0 va enchufada en la cara inferior
(headers hembra 2×14, USB hacia el borde superior).

La v2 (switches Redragon MX Low Profile, 96 × 64 mm) queda en la etiqueta `v2` del historial.

## Layout (vista desde arriba)

```
 [L]═════════════ USB ═════════════[R]    L/R acodados, émbolo 3.26 mm fuera del canto
 o                                    o    o = perforación M3 (3.1 mm)
        UP                     Y
     LT  ·  RT               X  ·  B       · = perforación M2 (2.2 mm) al centro de cada grupo
        DN                     A           cruz centrada en (16, 25); diamante en (80, 25), radio 9 mm
 o           SEL          STA         o
```

Las dos perforaciones M2 pasantes, en (16, 25) y (80, 25), fijan el pulsador
plástico que presiona los 4 tact de cada grupo. No hay cobre en un radio de
2.2 mm ni pistas a menos de 2.5 mm del centro, para la cabeza del tornillo.

Convención del diamante: **Y arriba, A abajo, X izquierda, B derecha**.

## Archivos

- `redbearpad.kicad_pro/.kicad_sch/.kicad_pcb` — proyecto KiCad 9 (ruteado, DRC limpio).
- `firmware/redbearpad_xinput/` — firmware XInput de 12 botones (el de producción;
  **no cambió** respecto de la v2: mismo netlist y mismos pines).
- `scripts/gen_sch.py`, `scripts/gen_pcb.py` — regeneran esquemático y placa
  (ejecutar con el Python de KiCad: `C:\Program Files\KiCad\9.0\bin\python.exe`;
  si KiCad está en otra ruta, definir `KICAD_SHARE` apuntando a `...\share\kicad`).
  El ruteo vive en la tabla `TRACKS`/`VIAS` de `gen_pcb.py`: **regenerar ya no
  borra el ruteo**. El script falla con un assert si queda alguna net sin rutear,
  si un tact no queda centrado, si una pata queda sin net o si el émbolo de L/R
  no sobresale del canto.
- `scripts/verify_netlist.py` — valida el netlist contra el contrato de diseño (12 entradas).
- `fabrication/gerbers/` — Gerbers + drill. `fabrication/redbearpad_v3_jlcpcb.zip` — ZIP para JLCPCB.
- `docs/superpowers/specs/2026-11-30-pcb-v3-tact-design.md` — diseño aprobado de la v3.
- `docs/render_top.png`, `docs/render_bottom.png` — vistas previas 3D (`kicad-cli pcb render`).

## Ruteo

13 nets ruteadas por script, 0.25 mm, con 4 vías. Los pads son through-hole, así
que cada net cambia de capa solo donde necesita cruzar otra. GND va por los
planos de ambas caras. **DRC con todas las severidades: 0 violaciones, 0 sin conectar.**

**Esquinas a 45°:** `gen_pcb.py` achaflana toda esquina de pista (1 mm por lado)
y falla si alguna gira más de 45°, incluidos los cambios de capa en vías.
`scripts/check_track_angles.py` hace la misma comprobación sobre el `.kicad_pcb`
guardado, independiente del generador.

## Pedido en JLCPCB

1. jlcpcb.com → "Order now" → subir `fabrication/redbearpad_v3_jlcpcb.zip`.
2. Opciones: 2 capas, 1.6 mm, HASL (todo por defecto sirve). Sin ensamblado.

## ⚠️ Antes de pagar

Medir con pie de metro los switches reales contra los footprints:

- **Tact 6×6 frontal** (`Button_Switch_THT:SW_PUSH_6mm`): 4 patas en un
  rectángulo de 6.5 × 4.5 mm.
- **Tact 6×6 acodado** (`SW_Tactile_SPST_Angled_PTS645Vx58-2LFS`): 2 patas a
  4.5 mm entre sí, más 2 patas de anclaje a 7.01 mm entre sí, 2.49 mm detrás.
  El émbolo de esta variante sobresale 3.26 mm del canto. Si tu acodado tiene
  otro largo de émbolo u otra huella, cambiar `ANGLED_FP` en `gen_pcb.py` y
  `SW_FP_ANGLED` en `gen_sch.py`, y regenerar.

## Conexiones (firmware XInput)

| Función | Ref | Pin en Blend Micro | Pin en Pro Micro | Botón XInput |
|---|---|---|---|---|
| Arriba / Abajo / Izquierda / Derecha | SW1 / SW2 / SW3 / SW4 | D3 / D1 / D2 / D0 | D7 / D5 / D6 / D4 | stick izq. + D-pad |
| X / Y | SW5 / SW6 | D11 / D12 | D14 / D15 | X / Y |
| A / B | SW7 / SW8 | A0 / A1 | A1 / A2 | A / B |
| L / R | SW9 / SW10 | D8 / D9 | D9 / D10 | LB / RB |
| Select / Start | SW11 / SW12 | D5 / D10 | D8 / D16 | BACK / START |

Todas en `INPUT_PULLUP`, activas en bajo. La cruceta se manda como stick izquierdo
**y** D-pad para máxima compatibilidad.

## Dos módulos compatibles: Blend Micro o Arduino Pro Micro

Los zócalos J1/J2 aceptan cualquiera de los dos, **uno a la vez**:

| | Blend Micro V1.0 | Arduino Pro Micro (2×12) |
|---|---|---|
| Posición en el zócalo | las 14 posiciones | **alineado hacia abajo**: su pin 1 en la posición 3 (marca `PRO MICRO` en la cara inferior); las posiciones 1 y 2 quedan vacías |
| USB | a ras del canto superior | unos 4–5 mm hacia dentro del canto |
| Puente **JP1** (cara superior, entre los zócalos) | **abierto** (como sale de fábrica) | **cerrado** con una gota de estaño |
| Firmware | `firmware/redbearpad_xinput/` | `firmware/redbearpad_xinput_promicro/` |

JP1 une a GND la posición J2.4, donde cae un pin GND del Pro Micro (sus tres
GND están unidos dentro del módulo, basta uno). En la Blend esa posición es A5,
un pin libre: por eso el puente va ahí y no en los otros dos GND del Pro Micro,
que caen sobre SCK/MOSI del Bluetooth de la Blend.

⚠️ Antes de enchufar un Pro Micro, comprobar con multímetro que su pin GND del
lado de RAW/VCC coincide con J2.4: hay clones con el pinout rotulado distinto.
La compatibilidad con Pro Micro **no está probada en hardware**, y el sketch
del Pro Micro no se ha compilado en esta máquina.

## Compilar y flashear (XInput)

- Placa: **"Arduino Micro w/ XInput"** (FQBN `xinput:avr:micro`, 16 MHz) del paquete
  [ArduinoXInput_Boards](https://raw.githubusercontent.com/dmadison/ArduinoXInput_Boards/master/package_dmadison_xinput_index.json)
  + librería **XInput** (David Madison). El variant 16 MHz calza con el cristal de
  la Blend Micro.
- XInput **no es CDC**: no hay Serial Monitor (LED 13 hace heartbeat). Para
  reflashear, hacer **doble-reset manual** para entrar al bootloader.

## Modelos 3D

- **Tact switches** (los 12): modelos estándar que traen los footprints de KiCad.
- **Blend Micro**: modelo real modelado por el usuario en Fusion 360
  (`libs/redbearpad.3dshapes/BlendMicro_Module_V1.step`), con `rotate (xyz 0 180 0)`
  en el bloque `(model ...)` del footprint `BlendMicro_Module` (ref `BLENDMICRO1`,
  sin pads: la conexión eléctrica la hacen J1/J2). Los modelos de fábrica de los
  sockets J1/J2 se limpian en `gen_pcb.py` porque el modelo de la Blend ya trae
  sus headers. `BlendMicro_Module.step` (placa plana, de
  `scripts/gen_blendmicro_step.py`) queda como fallback.
- `scripts/mirror_blendmicro_step.py` queda como referencia de cómo espejar un
  sólido B-rep en un solo eje (`scale (xyz -1 1 1)` en el bloque `(model ...)` no
  sirve: invierte las caras y el renderer las descarta).
- Los footprints y modelos del Redragon y del tact CAX 4.5 mm siguen en `libs/`,
  pero la placa v3 ya no los usa.

## Créditos

Core/librería XInput: [dmadison/ArduinoXInput](https://github.com/dmadison/ArduinoXInput).
Footprint y modelo 3D del switch Redragon (v2): [rgoulter/keyboard-labs](https://github.com/rgoulter/keyboard-labs)
y librería "Switches/REDragon_MX_LowProfile_ZT04" (autor "saper").
