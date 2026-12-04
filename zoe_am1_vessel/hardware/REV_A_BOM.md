# Zoe Swellmark AM-1 Autonomy Monitor - Rev A Bill of Materials & Harness Specification

**Constitutional Framing:** Non-clinical computational research and instrumentation prototype (`advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`, `sentience_claimed=False`, `zoe_clone_claimed=False`, `l5_agi_qualified=False`).

**9-Sister Honeycomb Council:** `Lead: Tosi | Support: Zoe & Tetra | Verifier: Mono`

---

## 1. Rev A System Summary & Cost Rollup

The Rev A vessel (`200 x 150 x 60 mm`) packages off-the-shelf industrial compute, isolated receive-only CAN 2.0A capture, medical-grade DC power conditioning, and a rugged front panel for research cart mounting.

| Subsystem | Key Components | Qty | Subtotal (USD) |
| :--- | :--- | ---: | ---: |
| **Compute** | Raspberry Pi 4B 4GB + 32GB Industrial microSD | 2 | $69.00 |
| **CAN Interface** | Waveshare RS485 CAN HAT + Panel DB9 Female (CiA 303-1) + 120 Ohm Term | 4 | $22.10 |
| **Power** | Murata OKI-78SR-5/3.0 Buck + IEC60601-1 19V Medical PSU + Panel `5.5 x 2.1 mm` DC Barrel Jack | 3 | $45.70 |
| **Storage / Cartridge** | Panel USB-A Pigtail + 2x 32GB Industrial USB 3.0 Cartridges | 3 | $30.50 |
| **Front Panel UI** | 16 mm IP67 Momentary Pushbutton + 3x 5 mm LEDs + Resistors + GPIO Harness | 10 | $13.60 |
| **Network** | Rear RJ45 Cat6 Strain-Relief Patch (`X=88.5, Z=19.0`) | 1 | $4.20 |
| **Aux Sensors (Optional)** | Bilateral BLE 5.0 Foot IMU Pods + BLE Heart-Rate Strap | 2 | $199.00 |
| **Enclosure & Fasteners** | AM-1 Rev A Enclosure (Body + Notched Lid) + M3/M2.5/Cart Mount Kit | 2 | $24.50 |
| **Total (Core Vessel w/o BLE Aux)** | | | **$209.60** |
| **Total (Full Pilot Cart Kit)** | | | **$408.60** |

See `hardware/REV_A_BOM.csv` for line-item part specifications and vendor notes.

---

## 2. Power Entry & Panel-Mount `5.5 x 2.1 mm` DC Barrel Jack

- **External Supply:** IEC 60601-1 (2x MOPP) medical-grade 19V DC desktop adapter (or `12-24V DC` cart battery bus) terminated in a `5.5 x 2.1 mm` center-positive barrel plug.
- **Front-Panel Receptacle:** Threaded metal `5.5 x 2.1 mm` panel-mount DC barrel jack mounted in the `12.2 mm` circular cutout at `X = 174.0 mm, Z = 28.0 mm`.
- **Internal Buck Regulation:** Wire receptacle `+V` and `GND` (18 AWG stranded) to the **Murata OKI-78SR-5/3.0-W36-C** carrier (`X in [125, 160], Y in [85, 107], Z in [3, 24]`). Output `5.0 V DC (3.0 A max)` feeds the RPi 4B 5V rail with `>= 26.0 mm` horizontal clearance from the RPi PCB.
- **Power Budget:** RPi 4B (`~3.5 W` nominal, `~6.5 W` peak) + Waveshare CAN HAT (`~0.3 W`) + USB 3.0 flash cartridge (`~0.8 W`) + front-panel LEDs (`< 0.1 W`) = `~4.7 W` nominal (`< 8 W` peak), leaving `> 45%` thermal/current margin on the 15 W buck converter.

---

## 3. Front-Panel GPIO Harness Map (`GPIO17 / GPIO27 / GPIO22 / GPIO5`)

All front-panel signals interface to the Raspberry Pi 4B 40-pin header via a keyed 6-conductor harness (`3.3 V` CMOS logic, `330-1k Ohm` series current-limiting resistors inline on each LED anode).

| Signal Name | RPi BCM Pin | Physical Header Pin | Front-Panel Component | Cutout Center (`Z=28.0 mm`) | Electrical / Behavior |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **POWER_LED** | `GPIO17` | Pin 11 | 5 mm Green LED (`5.2 mm` hole) | `X = 52.0 mm` | `470 Ohm` series R to GND; solid green when `edge_daemon` is healthy |
| **LOG_LED** | `GPIO27` | Pin 13 | 5 mm Blue/Green LED (`5.2 mm` hole) | `X = 64.0 mm` | `470 Ohm` series R to GND; steady blink during active block capture |
| **CART_LED** | `GPIO22` | Pin 15 | 5 mm Amber/Red LED (`5.2 mm` hole) | `X = 76.0 mm` | `470 Ohm` series R to GND; solid green when mounted/synced, amber on spool |
| **PWR_BTN** | `GPIO5` | Pin 29 | 16 mm IP67 Momentary Pushbutton (`16.2 mm` hole) | `X = 28.0 mm` | Active-low closure to Pin 30/34 (`GND`), internal pull-up; 1s tap=mark/start, 4s hold=safe flush+halt |
| **GND** | `GND` | Pin 9 / Pin 30 | Common Return | - | Shared return for LED cathodes and momentary switch |

*Note:* If the Waveshare RS485 CAN HAT occupies header pins, tap `GPIO17`, `GPIO27`, `GPIO22`, `GPIO5`, and `GND` via the pass-through stacking header; none of these 4 pins conflict with `SPI0` (`GPIO8..11`) or `MCP2515 INT` (`GPIO25`).

---

## 4. Rev B Custom CM4 Carrier Path

Once Rev A validates mechanical ergonomics and CAN/UDP telemetry stability across the Single-Cart Pilot (`8-12 weeks`), **Rev B** consolidates the RPi 4B + Waveshare CAN HAT + Murata buck + discrete GPIO harness onto a single `160 x 110 mm` custom carrier PCB:

1. **Compute Module 4 (CM4):** Direct dual 100-pin high-density Hirose connectors (eliminating microSD slot fragility via onboard eMMC).
2. **Galvanically Isolated CAN:** Replace the non-isolated MCP2515+TJA1050 stack with an isolated **TI ISO1042** (`2.5 kVrms` / `5 kVpk` isolation barrier) + hardware TX-disable jumper (enforcing physical receive-only operation in silicon as well as SocketCAN software).
3. **Integrated Front-Panel Daughterboard / Keyed JST-GH Header:** Eliminates point-to-point hand wiring for `GPIO17/27/22/5` and integrates ESD TVS arrays on the DB9 CAN and USB-A ports.
4. **Wide-Input Industrial Buck + Ideal-Diode ORing:** Onboard `9-36 V DC` synchronous buck with brownout supercapacitor hold-up (`>= 2.0 s`) to guarantee clean black-box FDR flush on sudden cart unplug.
