/*
 * RedBearPad v3 - XInput (mando Xbox 360) de 12 botones, variante para
 * ARDUINO PRO MICRO (ATmega32U4, 2x12 pines) en la PCB v3 con JP1 CERRADO.
 * Es el mismo sketch que redbearpad_xinput (Blend Micro) con otra tabla de
 * pines y sin el prescaler a 8 MHz. NO flashear en la Blend Micro.
 *
 * Placa de compilacion: una variante XInput para Pro Micro (p. ej. "SparkFun
 * Pro Micro w/ XInput" del paquete XInput de dmadison), 5 V / 16 MHz o la que
 * corresponda al modulo. Sin serial (XInput no es CDC).
 * Reflasheo: doble-reset manual (RST a GND dos veces) para entrar al bootloader.
 *
 * El Pro Micro se enchufa alineado hacia abajo en J1/J2 (su pin 1 en la
 * posicion 3 del zocalo). PIN_BOTON en orden de indice fisico:
 *   0:Arriba(D7,SW1) 1:Abajo(D5,SW2) 2:Izq(D6,SW3) 3:Der(D4,SW4)
 *   4:X(D14,SW5) 5:Y(D15,SW6) 6:A(A1,SW7) 7:B(A2,SW8)
 *   8:L(D9,SW9) 9:R(D10,SW10) 10:Select(D8,SW11) 11:Start(D16,SW12)
 *
 * Botones de cara en diamante: Y arriba, A abajo, X izquierda, B derecha.
 */
#include <XInput.h>

const uint8_t NUM_BOTONES = 12;
const uint8_t PIN_BOTON[NUM_BOTONES] = { 7, 5, 6, 4, 14, 15, A1, A2, 9, 10, 8, 16 };
const uint8_t IDX_UP = 0, IDX_DOWN = 1, IDX_LEFT = 2, IDX_RIGHT = 3;

bool estadoPrev[NUM_BOTONES];
uint8_t integrador[NUM_BOTONES];
uint32_t tUltimoSample = 0;
const uint8_t SAMPLE_MS = 1;
const uint8_t INTEGRADOR_MAX = 12;

void setup() {
  // Sin el prescaler a 8 MHz del sketch de la Blend: el Pro Micro de 5 V corre
  // a 16 MHz dentro de spec. El timing es el real (muestreo 1 ms, debounce 12 ms).
  for (uint8_t i = 0; i < NUM_BOTONES; i++) {
    pinMode(PIN_BOTON[i], INPUT_PULLUP);
    estadoPrev[i] = false;
    integrador[i] = 0;
  }
  pinMode(LED_BUILTIN, OUTPUT);   // heartbeat; segun el variant puede no haber LED en ese pin
  XInput.setAutoSend(false);
  XInput.begin();
}

void loop() {
  uint32_t ahora = millis();
  bool huboCambio = false;

  if (ahora - tUltimoSample >= SAMPLE_MS) {
    tUltimoSample = ahora;
    for (uint8_t i = 0; i < NUM_BOTONES; i++) {
      bool leido = (digitalRead(PIN_BOTON[i]) == LOW);
      if (leido) { if (integrador[i] < INTEGRADOR_MAX) integrador[i]++; }
      else       { if (integrador[i] > 0)              integrador[i]--; }
      bool nuevo = estadoPrev[i];
      if (integrador[i] >= INTEGRADOR_MAX) nuevo = true;
      else if (integrador[i] == 0)         nuevo = false;
      if (nuevo != estadoPrev[i]) { estadoPrev[i] = nuevo; huboCambio = true; }
    }
  }

  if (huboCambio) {
    bool up = estadoPrev[IDX_UP], down = estadoPrev[IDX_DOWN];
    bool left = estadoPrev[IDX_LEFT], right = estadoPrev[IDX_RIGHT];
    XInput.setJoystick(JOY_LEFT, up, down, left, right);
    XInput.setDpad(up, down, left, right);
    XInput.setButton(BUTTON_X,     estadoPrev[4]);   // SW5 arriba-izq
    XInput.setButton(BUTTON_Y,     estadoPrev[5]);   // SW6 arriba-der
    XInput.setButton(BUTTON_A,     estadoPrev[6]);   // SW7 abajo-izq
    XInput.setButton(BUTTON_B,     estadoPrev[7]);   // SW8 abajo-der
    XInput.setButton(BUTTON_LB,    estadoPrev[8]);
    XInput.setButton(BUTTON_RB,    estadoPrev[9]);
    XInput.setButton(BUTTON_BACK,  estadoPrev[10]);
    XInput.setButton(BUTTON_START, estadoPrev[11]);
    XInput.send();
  }

  digitalWrite(LED_BUILTIN, (millis() / 500) % 2);
}
