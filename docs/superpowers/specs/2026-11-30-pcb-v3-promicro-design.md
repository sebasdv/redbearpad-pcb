# RedBearPad v3 — compatibilidad con Arduino Pro Micro (24 pines) — Diseño corto

**Fecha:** 2026-11-30
**Estado:** Pendiente de aprobación
**Rama:** `pcb-v3-tact` (solo local)
**Base:** `2026-11-30-pcb-v3-tact-design.md`

## Intención

La misma placa v3 debe aceptar, uno a la vez y en los mismos zócalos J1/J2, la
Blend Micro actual o un Arduino Pro Micro (ATmega32U4, 2×12 pines, filas a 15.24 mm).

## Enfoques

1. **Zócalos compartidos con puente de soldadura para tierra.** Elegido por el usuario.
2. Segunda huella dedicada para el Pro Micro. Descartado: duplica el ruteo y no
   hay espacio al centro sin agrandar la placa.

## Diseño

### Posición del Pro Micro

Se enchufa en la misma orientación que la Blend (USB hacia el canto superior),
**alineado hacia abajo**: su pin 1 entra en la posición 3 de cada zócalo y su
pin 12 en la posición 14. Las posiciones 1 y 2 de J1 y J2 quedan vacías. Su
conector USB queda unos 4–5 mm hacia dentro del canto superior.

### Señales (sin cambios en el ruteo de botones)

| Ref | Función | Zócalo | Blend Micro | Pro Micro |
|---|---|---|---|---|
| SW1 | Arriba | J1.12 | D3 | D7 |
| SW2 | Abajo | J1.10 | D1 | D5 |
| SW3 | Izquierda | J1.11 | D2 | D6 |
| SW4 | Derecha | J1.9 | D0 | D4 |
| SW5 | X | J2.12 | D11 | D14 |
| SW6 | Y | J2.11 | D12 | D15 |
| SW7 | A | J2.9 | A0 | A1 |
| SW8 | B | J2.8 | A1 | A2 |
| SW9 | L | J1.14 | D8 | D9 |
| SW10 | R | J2.14 | D9 | D10 |
| SW11 | Select | J1.13 | D5 | D8 |
| SW12 | Start | J2.13 | D10 | D16 |

Pinout del Pro Micro usado (vista superior, USB arriba). Izquierda: TX/D1,
RX/D0, GND, GND, D2, D3, D4, D5, D6, D7, D8, D9. Derecha: RAW, GND, RST, VCC,
A3, A2, A1, A0, D15, D14, D16, D10.

### Tierra: un solo puente, JP1

Los GND del Pro Micro caen en J1.5, J1.6 y J2.4. En la Blend esos pines son
SCK, MOSI (bus de su radio Bluetooth) y A5. Los tres GND del Pro Micro están
unidos dentro del módulo, así que basta conectar uno.

- **JP1**: puente de soldadura abierto de fábrica, entre J2.4 y GND, en la
  **cara superior** entre las dos filas de zócalos (accesible con el módulo
  puesto). Net nueva `PM_GND` = {J2.4, JP1.1}; JP1.2 a GND.
- **Abierto = Blend Micro. Cerrado = Pro Micro.**
- Se elige J2.4 porque en la Blend es A5, un GPIO libre: si alguien olvida
  abrir el puente y vuelve a la Blend, el firmware actual no lo maneja y no
  pasa nada. J1.5/J1.6 no se tocan: aterrizarlos rompería el Bluetooth de la Blend.

Los pines del Pro Micro que caen en posiciones sin net (TX, RX, D2, D3, RAW,
RST, VCC, A3, A0) quedan sin conexión en la placa.

### Firmware

Sketch nuevo `firmware/redbearpad_xinput_promicro/`, copia del de producción con:
tabla de pines de la columna "Pro Micro", y **sin** el ajuste de reloj a 8 MHz
(el Pro Micro de 5 V corre a 16 MHz dentro de especificación). El sketch de la
Blend no se toca.

### Contrato de netlist

`scripts/verify_netlist.py` cambia a propósito: se agrega `PM_GND` y `JP1.2` a GND.

### Serigrafía

- Cara superior, junto a JP1: `JP1 PRO MICRO`.
- Cara inferior: marca de dónde empieza el Pro Micro (posición 3 de los zócalos).

## Decisiones mías

- Un puente en vez de tres: los GND del Pro Micro son un mismo nodo.
- Sketch separado en vez de `#ifdef`, para no tocar el firmware de producción.

## Riesgos que quedan para el usuario

- Variante de 5 V o 3.3 V del Pro Micro: funcionan ambas; los botones solo van a GND.
- Antes de enchufar un Pro Micro, comprobar con multímetro que su pin GND
  coincide con J2.4 (hay clones con serigrafía distinta).
- No verificado en hardware: no hay un Pro Micro en esta sesión.
