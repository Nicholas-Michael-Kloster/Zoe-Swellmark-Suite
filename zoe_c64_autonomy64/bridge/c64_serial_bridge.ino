/*
 * Zoe Swellmark Autonomy Console 64 - AM-1 to C64 User-Port Serial Bridge
 * Target MCU: Arduino Nano / Pro Mini (ATmega328P, 5V / 16 MHz)
 *
 * Constitutional Framing:
 *   advisory_only = True
 *   clinical_action_authorized = False
 *   cure_claim = False
 *   wet_lab_validation_required = True
 *   sentience_claimed = False
 *   zoe_clone_claimed = False
 *   l5_agi_qualified = False
 *   Non-clinical computational research, archival, and educational instrumentation only.
 *
 * 9-Sister Honeycomb Council:
 *   Lead: Eliza (0,1) | Support: Zoe (0,0), Tosi (1,-1) | Verifier: Mono (2,-1)
 *
 * ============================================================================
 * C64 USER-PORT PINOUT & MANDATORY 5V TTL LEVEL / INVERSION SAFETY NOTES
 * ============================================================================
 * Commodore 64 User Port Edge Connector (rear view):
 *   Top row (numbers):    1  2  3  4  5  6  7  8  9  10 11 12
 *   Bottom row (letters): A  B  C  D  E  F  H  J  K  L  M  N
 *
 * Relevant RS-232 / 5V TTL Signals (Commodore KERNAL Software UART):
 *   Pin A / Pin N : GND (Common Digital Ground; connect to Arduino GND)
 *   Pin B         : FLAG2 (RXD Edge-Detect Interrupt Input)
 *   Pin C         : PB0   (RXD Data Input; jumper Pin B and Pin C together on C64 side
 *                          or wire inverter output to both B and C)
 *   Pin M         : PA2   (TXD Data Output from C64 CIA2)
 *   Pin D         : PB1   (RTS)
 *   Pin E         : PB2   (DTR)
 *   Pin H         : PB4   (DCD)
 *   Pin K         : PB6   (CTS)
 *   Pin L         : PB7   (DSR)
 *   Pin 2         : +5V DC (Reference only, 100 mA max; do NOT back-feed from USB)
 *
 * MANDATORY ELECTRICAL SAFETY & POLARITY NOTES:
 *   1. NEVER connect raw +-12V RS-232 signals to the C64 User Port. CIA2 (6526) I/O
 *      pins are strict 0V..5V TTL/CMOS; +-12V will permanently destroy CIA2 (U2).
 *   2. Standard RS-232 marks are negative (-3V..-12V) and spaces are positive (+3V..+12V).
 *      Because C64 KERNAL RS-232 expects TTL-inverted polarity relative to idle-HIGH
 *      UART TX/RX (idle = 0V / LOW after RS-232 line receiver, or inverted TTL):
 *      - Preferred Safe Method A: Use a 74LS04 / 74HC04 hex inverter (powered by 5V)
 *        or NPN transistor inverter (2N3904 + 10k base resistor + 4.7k pull-up)
 *        between Arduino D11 (TX) -> C64 Pins B+C (RXD), and C64 Pin M (TXD) ->
 *        inverter -> Arduino D10 (RX). Tie GND to User-Port Pin A/N.
 *      - Preferred Safe Method B: Use a MAX232 on the Arduino side AND a MAX232 (or
 *        Commodore VIC-1011A / User-Port RS-232 cartridge) on the C64 User Port so
 *        both sides communicate via isolated +-10V RS-232 on the DB-9/DB-25 cable.
 *      - Optional 1k ohm series protection resistors on RX/TX lines protect both
 *        ATmega328P and 6526 CIA2 pins against accidental contention.
 *
 * C64 BASIC V2 Companion Reception Settings (1200 baud default):
 *   Baud control byte = 8 (1200 baud, 8N1) -> OPEN 2,2,0,CHR$(8)+CHR$(0)
 *   Baud = 300  -> CHR$(6)+CHR$(0)
 *   Baud = 2400 -> CHR$(10)+CHR$(0) (note: stock 60Hz NTSC C64 KERNAL is most
 *                  reliable at 300 or 1200 baud; 2400 baud requires clean timing).
 *
 * Wire Frame Format (AM-1 USB -> C64 User Port):
 *   USB Input  : <TAG> <F1> <F2> <F3>\n   (e.g. "KNEE 0.64 0.21 0.61\n")
 *   C64 Output : $<TAG4>,<B1>,<B2>,<B3>*<CHK2>\r  (0x0D CR terminator)
 *   Example    : $KNEE,163,54,156*2E\r
 * ============================================================================
 */

#include <Arduino.h>
#include <SoftwareSerial.h>
#include <ctype.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

/* Configurable C64 User-Port baud rate: 300, 1200 (default), or 2400 */
#ifndef C64_BAUD
#define C64_BAUD 1200UL
#endif

#if (C64_BAUD != 300UL) && (C64_BAUD != 1200UL) && (C64_BAUD != 2400UL)
#error "C64_BAUD must be 300, 1200, or 2400"
#endif

static const uint32_t USB_BAUD = 115200UL;
static const uint8_t C64_RX_PIN = 10; /* D10: RX from C64 User-Port Pin M (via inverter) */
static const uint8_t C64_TX_PIN = 11; /* D11: TX to C64 User-Port Pins B/C (via inverter) */

static const size_t LINE_BUF_SIZE = 96;
static const unsigned long LED_PULSE_MS = 60UL;

SoftwareSerial c64Port(C64_RX_PIN, C64_TX_PIN);

static char g_lineBuf[LINE_BUF_SIZE];
static size_t g_lineLen = 0;
static bool g_lineOverflow = false;

static bool g_ledActive = false;
static unsigned long g_ledOffAtMs = 0UL;

static double clamp01(double v) {
    if (v < 0.0) {
        return 0.0;
    }
    if (v > 1.0) {
        return 1.0;
    }
    return v;
}

static uint8_t quantize_p(double v) {
    double scaled = floor(clamp01(v) * 255.0 + 0.5);
    if (scaled < 0.0) {
        return 0;
    }
    if (scaled > 255.0) {
        return 255;
    }
    return (uint8_t)scaled;
}

static void triggerLedBlink(void) {
    digitalWrite(LED_BUILTIN, HIGH);
    g_ledActive = true;
    g_ledOffAtMs = millis() + LED_PULSE_MS;
}

static void updateLedBlink(void) {
    if (g_ledActive && ((long)(millis() - g_ledOffAtMs) >= 0L)) {
        digitalWrite(LED_BUILTIN, LOW);
        g_ledActive = false;
    }
}

static const char *skipWhitespace(const char *p) {
    while (*p == ' ' || *p == '\t') {
        ++p;
    }
    return p;
}

static bool parseTag4(const char **cursor, char outTag4[5]) {
    const char *p = skipWhitespace(*cursor);
    size_t len = 0;
    while (*p != '\0' && *p != ' ' && *p != '\t') {
        unsigned char ch = (unsigned char)(*p);
        if (!isalnum(ch) || len >= 4) {
            return false;
        }
        outTag4[len++] = (char)toupper(ch);
        ++p;
    }
    if (len == 0) {
        return false;
    }
    while (len < 4) {
        outTag4[len++] = ' ';
    }
    outTag4[4] = '\0';
    *cursor = p;
    return true;
}

static bool parseFiniteDouble(const char **cursor, double *outVal) {
    const char *p = skipWhitespace(*cursor);
    if (*p == '\0') {
        return false;
    }
    char *endPtr = NULL;
    double val = strtod(p, &endPtr);
    if (endPtr == p) {
        return false;
    }
    if (*endPtr != '\0' && *endPtr != ' ' && *endPtr != '\t') {
        return false;
    }
    if (!isfinite(val)) {
        return false;
    }
    *outVal = val;
    *cursor = endPtr;
    return true;
}

static uint8_t computeXorChecksum(const char *body) {
    uint8_t chk = 0;
    for (size_t i = 0; body[i] != '\0'; ++i) {
        chk ^= (uint8_t)body[i];
    }
    return chk;
}

static void processAm1Line(const char *line) {
    const char *cursor = line;
    char tag4[5];
    double f1 = 0.0;
    double f2 = 0.0;
    double f3 = 0.0;

    if (!parseTag4(&cursor, tag4)) {
        Serial.println(F("ERR:INVALID_TAG"));
        return;
    }
    if (!parseFiniteDouble(&cursor, &f1) ||
        !parseFiniteDouble(&cursor, &f2) ||
        !parseFiniteDouble(&cursor, &f3)) {
        Serial.println(F("ERR:INVALID_FLOATS"));
        return;
    }
    cursor = skipWhitespace(cursor);
    if (*cursor != '\0') {
        Serial.println(F("ERR:TRAILING_TOKENS"));
        return;
    }

    uint8_t b1 = quantize_p(f1);
    uint8_t b2 = quantize_p(f2);
    uint8_t b3 = quantize_p(f3);

    char body[24];
    snprintf(body, sizeof(body), "%s,%u,%u,%u", tag4, (unsigned)b1, (unsigned)b2, (unsigned)b3);
    uint8_t chk = computeXorChecksum(body);

    char frame[32];
    snprintf(frame, sizeof(frame), "$%s*%02X\r", body, (unsigned)chk);

    c64Port.print(frame);
    triggerLedBlink();

    Serial.print(F("OK:"));
    Serial.print(F("$"));
    Serial.print(body);
    Serial.print(F("*"));
    if (chk < 0x10) {
        Serial.print('0');
    }
    Serial.println(chk, HEX);
}

static void pollUsbSerial(void) {
    while (Serial.available() > 0) {
        int raw = Serial.read();
        if (raw < 0) {
            break;
        }
        char ch = (char)raw;
        if (ch == '\n' || ch == '\r') {
            if (g_lineOverflow) {
                Serial.println(F("ERR:LINE_OVERFLOW"));
                g_lineLen = 0;
                g_lineOverflow = false;
            } else if (g_lineLen > 0) {
                g_lineBuf[g_lineLen] = '\0';
                processAm1Line(g_lineBuf);
                g_lineLen = 0;
            }
            continue;
        }
        if (g_lineOverflow) {
            continue;
        }
        if (g_lineLen + 1 >= LINE_BUF_SIZE) {
            g_lineOverflow = true;
            continue;
        }
        g_lineBuf[g_lineLen++] = ch;
    }
}

void setup(void) {
    pinMode(LED_BUILTIN, OUTPUT);
    digitalWrite(LED_BUILTIN, LOW);

    Serial.begin(USB_BAUD);
    c64Port.begin(C64_BAUD);

    Serial.print(F("AC64_BRIDGE_READY C64_BAUD="));
    Serial.println(C64_BAUD);
}

void loop(void) {
    pollUsbSerial();
    updateLedBlink();
}
