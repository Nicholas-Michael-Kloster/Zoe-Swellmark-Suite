# Zoe Swellmark Rehabilitation Autonomy Cartridge v1 & DRI GEM / C99 SDK

Offline-first computational biomechanics research telemetry schemas, zero-allocation portable C99 scoring engine, CP/M scalar `.P` tools, and an authentic **Digital Research GEM (1986)** VDI/AES graphical workstation (`AUTONOMY.APP`) unifying **Knee Exoskeleton**, **Ankle Exoskeleton**, **Upper-Limb Reaching Robot**, and **Coupled Multi-Limb Functional Tasks** (`walk_carry_place`) under slice-indexed Accessible Volume $A_\tau(p)$ and normalized layer-cake capacity $K_\phi(p)$.

> **Constitutional Research Framing:** Advisory computational research prototype only (`advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`, `sentience_claimed=False`, `zoe_clone_claimed=False`, `l5_agi_qualified=False`). Not a cleared medical device.

## Contents

- `autonomy_schemas.json` - JSON Schema (Draft 2020-12) definitions for `AutonomyConstitution`, `DeviceEntry`, `AutonomyEvent`, `EventGroupSummary`, `SessionSummary`, and `PatientAutonomyProfile`.
- `autonomy_core.h` / `autonomy_core.c` - Zero-malloc portable C99 library and CLI console (`AUTONOMY.COM` equivalent) implementing:
  - Episode scorers: `score_knee_gait_cycle`, `score_ankle_gait_cycle`, `score_arm_reach`, `score_functional_task`.
  - Exact empirical Accessible Volume `compute_A_tau` at arbitrary thresholds $\tau \in [0,1]$ (default $\tau \in \{0.50, 0.70, 0.85\}$ with strict $p > \tau$).
  - Exact normalized layer-cake functionals `compute_K_phi_exact` (`phi_uniform`, `phi_rehab_early`, `phi_rehab_late`), 21-point uniform quadrature `compute_K_uniform_21pt`, `.P8` round-half-away-from-zero quantizer `quantize_p8`, and `autonomy_get_constitution()`.
  - O(1) fixed-capacity `SlidingWindowMonitor` (`W=20` gait cycles, `W=10` arm reaches) emitting both plain-text advisory alerts and Digital Research GEM `form_alert()` strings (`S1`, `Q1`, `P1`).
  - Flat line-oriented `.P` cartridge reader/writer (`read_cartridge_p_file`, `write_cartridge_p_file`) and 80-column ASCII histogram printer (`print_ascii_autonomy_report`).
- `gem_autonomy.c` / `portab_gem_shim.h` - Authentic Digital Research GEM (`AUTONOMY.APP`) graphical workstation written to Phillip Balma & William Fitler's *Programmer's Guide to GEM* (SYBEX, 1986):
  - `GEMAIN()` entry point, `appl_init()`, `graf_handle()`, `v_opnvwk()` with Raster Coordinates (`work_in[10] = 2`).
  - Cooperative `evnt_multi(MU_MESAG | MU_TIMER | MU_KEYBD)` message loop (`MN_SELECTED`, `WM_REDRAW`, `WM_CLOSED`).
  - Window-manager rectangle-list clipping (`wind_update(BEG_UPDATE)`, `WF_FIRSTXYWH` / `WF_NEXTXYWH`, `rc_intersect()`, `vs_clip()`).
  - Monochrome-portable VDI graphics (`vsf_interior(FIS_PATTERN / FIS_HATCH)`, `vsf_style()`, `v_bar()`, dotted/solid `v_pline()`, `v_gtext()`) safe on 1-bit 640x400 displays (Atari ST SM124 / IBM PC Hercules/EGA) and monochrome printers.
  - CWD-independent cartridge directory resolution via `AUTONOMY_DATA_DIR` (or probing `autonomy_data/cpm_gem_p_files` and `sdk/autonomy_data/cpm_gem_p_files`), removable cartridge file selector `fsel_input()`, and advisory `form_alert()` modals (`[3]` STOP, `[2]` WAIT, `[1]` NOTE).
- `autonomy_data/` - Schema-validated **Autonomy Cartridge v1** directory tree for research subject `subj07` across 4 sessions (`week2_day1`, `week2_day3`, `week3_day2`, `week4_day1`), including `patients/subj07/profile.json`, per-session `summary.json` + `events/*.json`, and 14 CP/M / GEM 8.3 `.P` files in `autonomy_data/cpm_gem_p_files/`.
- `build_cartridge_dataset.py` - Deterministic generator, invariant checker, and `jsonschema` validator for `autonomy_data/`.

## Important Calibration Note (Early-Phase Knee Weight Normalization)

In the initial draft specification for `score_knee_gait_cycle`, the early-phase component weights (`0.15 + 0.10 + 0.10 + 0.10 + 0.20 + 0.25`) summed to `0.90`, artificially capping an ideal pain-free early gait cycle at `p = 0.90` and suppressing $\tau = 0.85$ coverage. In `autonomy_core.c`, early-phase joint-load safety weight `w_load` is set to `0.20` (`0.15 + 0.10 + 0.20 + 0.10 + 0.20 + 0.25 = 1.00`), preserving early-rehab load protection while restoring exact $[0, 1]$ range normalization (`ideal_knee == 1.0000`, verified in `--selftest`).

## Build & Verification (Standard C99 Host)

Compile binaries into `/tmp` (keep `sdk/` free of untracked compiled binaries):

```bash
# 1. Build and run the CLI console, --selftest, and --vector10 JSON parity mode
gcc -std=c99 -O2 -Wall -Wextra -Werror -pedantic -DAUTONOMY_CLI_MAIN \
    autonomy_core.c -lm -o /tmp/autonomy_console
/tmp/autonomy_console --selftest
/tmp/autonomy_console --vector10
/tmp/autonomy_console autonomy_data/cpm_gem_p_files/S07W4D1K.P

# 2. Build and verify the DRI GEM VDI/AES workstation against the headless AES/VDI test harness
gcc -std=c99 -O2 -Wall -Wextra -Werror -pedantic -DGEM_HOST_SELFTEST \
    gem_autonomy.c autonomy_core.c -lm -o /tmp/gem_autonomy_test
/tmp/gem_autonomy_test
AUTONOMY_DATA_DIR=/path/to/sdk/autonomy_data /tmp/gem_autonomy_test
```

On native Digital Research GEM 1.x-3.x toolchains (PC-DOS Lattice C / MetaWare High C with the DRI GEM Programmer's Toolkit, or Atari ST 68000 C), compile `gem_autonomy.c` and `autonomy_core.c` without `-DGEM_HOST_SELFTEST` against `GEMLIB` / `VDILIB` and `AESLIB`.

## Advisory Biomechanics Protocol Rules (`S1`-`P3`)

| Rule | Scope | Trigger Condition | Research / Advisory Action | GEM `form_alert` Icon |
| :--- | :--- | :--- | :--- | :--- |
| **S1** | Live Window (`W=20` gait / `10` arm) | $\tilde{A}_{0.50,w} < 0.40$ or acute instability event ($\ge 1$ severe or $\ge 2$ in 10 cycles) | Pause immediately; inspect discomfort, orthosis alignment; resume at lower speed or higher assist. | `[3]` **STOP** |
| **S2** | Session Summary | Session $\tilde{A}_{0.50} < 0.60$ (gait) or $< 0.50$ (arm) over $\ge 20$ events | Regress difficulty tier or remain in protective early-phase assist settings next session. | `[3]` **STOP** |
| **Q1** | Early Rehab | $\tilde{A}_{0.70} < 0.30$ across 2-3 sessions (or full live window) | Increase trajectory/torque assist or lower target speed; prioritize fewer, cleaner repetitions. | `[2]` **WAIT** |
| **Q2** | Late Rehab | $\tilde{A}_{0.70} \in [0.50, 0.70]$ for $\ge 4$ sessions while $\tilde{A}_{0.85} < 0.20$ | Plateau adjustment: cue step symmetry / trunk stillness, refine assist phase timing, check ROM. | `[2]` **WAIT** |
| **P1** | Device Progression | $\tilde{A}_{0.70} > 0.70$ and $\tilde{A}_{0.85} > 0.30$ across 3 sessions with stable/rising $K_\phi$ (or live late $\tilde{A}_{0.70,w} > 0.80, \tilde{A}_{0.85,w} > 0.50$) | Advance target speed ($+0.05\text{-}0.10\text{ m/s}$) or reduce robotic assist share by 5-10%. | `[1]` **NOTE** |
| **P2** | Phase Lens Shift | Early-phase device holds $\tilde{A}_{0.70} > 0.60$ for $\ge 3$ sessions with zero instabilities & low pain | Transition scoring & layer-cake kernel from `early` ($p_{\text{early}}, \phi_{\text{early}}$) to `late` ($p_{\text{late}}, \phi_{\text{late}}$). | `[1]` **NOTE** |
| **P3** | Functional ADL | `task_walk_carry_place` $\tilde{A}_{0.70,\text{task}} > 0.60$ with zero instabilities across $\ge 2$ weeks | Progress ADL complexity: longer carry path, variable shelf height, or dual-tasking. | `[1]` **NOTE** |
