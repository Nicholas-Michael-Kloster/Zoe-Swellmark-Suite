# Zoe Day-One Linux Getting Started Guide

**Brand:** Creative Intelligence / Zoe Swellmark  
**9-Sister Council Routing:** Lead Tosi `(1, -1)` + Support Lumen `(-1, 0)`  
**Platform:** Linux Laptop to Commodore 64 (`.P8` Interchange)

This guide takes you from an empty Linux terminal to a verified C++17 autonomy kernel, a Stage-2 gait CSV bridge, a loopback-only Python stdlib **Zoe Studio v0** web analyzer, and a hardened offline **Collaborative Identity & Language Guide**.

---

## 1. The 3 Concentric Circles

Zoe is organized as three nested layers so the math stays identical whether it runs on a Linux laptop, in a clinic workstation, or on a 1 MHz Commodore 64:

1. **Circle 1: Zoe's Mind (`p(x) -> A_tau(p) -> K_phi(p)`)**
   - Every movement episode yields a unit-interval confidence or control score `p(x) in [0, 1]`.
   - `A_tau(p) = count(p_i > tau) / N` measures the fraction of episodes clearing threshold `tau` (strictly greater than `tau`), highlighting **Safe (`tau = 0.50`)**, **Good (`tau = 0.70`)**, and **Very Good (`tau = 0.85`)** coverage.
   - `K_uniform(p)` integrates `A_tau(p)` across the 21-point grid `taus[i] = i / 20.0` (`i = 0..20`) via the trapezoidal rule.
2. **Circle 2: Zoe's Bodies (`Zoe Kernel`, `Zoe Studio`, `Zoe Box`, `Zoe 64`)**
   - **Zoe Kernel:** The C++17 reference implementation (`starter/src/zoe_kernel.cpp`) and compact 8-bit `.P8` binary encoder (`2-byte little-endian N` + `N bytes`, round-half-away-from-zero).
   - **Zoe Studio:** Local loopback-only browser interface (`starter/studio_v0/server.py`) translating numbers into Zoe's 3-beat voice (`Observe`, `Interpret`, `Invite`).
   - **Zoe Box:** Headless Linux research appliance profile running the kernel locally without cloud dependencies.
   - **Zoe 64:** Commodore 64 BASIC V2 companion (`starter/c64/zoe64_autosmall.bas`) reading `PTEST.P8` byte-for-byte over IEC device 8.
3. **Circle 3: Zoe's Worlds (Clinic Cart, Home Laptop, Retro Console, Collaborative Care)**
   - The same `.P8` file moves seamlessly across a clinic cart, a home Linux laptop, and a retro console while preserving collaborative human-machine framing (`"we"` and `"you + I"`, never claiming clinical authority or sentience).

---

## 2. Exact Linux Day-One Commands

Run all commands from the root of `zoe_day1_starter/`:

### Step 1: Build and Verify the C++17 Kernel (CMake + CTest)

```bash
cmake -S starter -B starter/build
cmake --build starter/build
ctest --test-dir starter/build --output-on-failure
```

Optional direct `g++` compilation without CMake:

```bash
g++ -std=c++17 -Wall -Wextra -Werror -O2 \
  starter/src/zoe_kernel.cpp starter/src/main.cpp \
  -o starter/build/zoe_starter_direct
```

### Step 2: Generate and Verify Canonical 12-Byte `.P8` (`ptest.p8`)

```bash
./starter/build/zoe_starter starter/out/ptest.p8
hexdump -C starter/out/ptest.p8
sha256sum starter/out/ptest.p8
```

Expected canonical output for `[0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75]`:
- **Exact float kernel:** `N = 10`, `mean_p = 0.56`, `A[0.50] = 0.60`, `A[0.70] = 0.30`, `A[0.85] = 0.10`, `K_uniform = 0.535`.
- **Exact 12 `.P8` bytes:** `0A 00 33 66 80 A6 B3 CC E6 1A 99 BF`.
- **8-bit `.P8` decoded readback:** `mean_p = 0.5608`, `A[0.50] = 0.70`, `A[0.70] = 0.40`, `A[0.85] = 0.10`, `K_uniform = 0.560` (because `0.5 * 255 = 127.5 -> 128` and `0.7 * 255 = 178.5 -> 179`).

### Step 3: Stage-2 Real-Movement CSV Bridge (`zoe_csv_ingest`)

```bash
./starter/build/zoe_csv_ingest \
  starter/data/sample_gait.csv \
  starter/out/gait.p8 \
  starter/out/gait_summary.json
hexdump -C starter/out/gait.p8
```

Expected `KneeGaitCycle` summary (`16` cycles):
- `mean_p = 0.7569`, `A[0.50] = 0.9375`, `A[0.70] = 0.6875`, `A[0.85] = 0.3125`, `K_uniform = 0.7531`.
- `.P8` hex: `10 00 7F 96 A9 BB C9 D8 E1 EA F0 CF 84 A4 C4 DD ED B5`.

### Step 4: Launch Zero-Dependency Zoe Studio v0 (Loopback Only)

```bash
python3 starter/studio_v0/server.py --host 127.0.0.1 --port 8765
```

Open `http://127.0.0.1:8765/` in your local browser. The server binds strictly to loopback (`127.0.0.1`, `localhost`, or `::1`), uses Python 3 standard library `http.server` only, enforces strict Content-Security-Policy `'self'`/`'none'`, and exposes:
- `GET /api/demo/summary`
- `POST /api/p8/analyze` (accepting raw `.p8` binary, `{"p8_hex": "..."}`, `{"p8_base64": "..."}`, or `{"p_values": [...]}`)

### Step 5: Open the Hardened Collaborative Identity & Language Guide

Open either byte-synced bundle directly in a browser via `file://`:

```bash
xdg-open identity_guide/index.html
# or
xdg-open port_bundle/index.html
```

Or serve locally on loopback over HTTP:

```bash
python3 -m http.server 8770 --bind 127.0.0.1 --directory port_bundle
```

Then visit `http://127.0.0.1:8770/`.

---

## 3. Week 1-3 Solo Checklist

### Week 1: Kernel & `.P8` Parity
- [ ] Build `starter/build` with `-std=c++17 -Wall -Wextra -Werror -O2` and pass `ctest`.
- [ ] Verify `starter/out/ptest.p8` matches exact 12 bytes `0A 00 33 66 80 A6 B3 CC E6 1A 99 BF`.
- [ ] Inspect both exact float (`quantized=false`) and 8-bit decoded (`quantized=true`) metrics side by side.
- [ ] Run `starter/c64/zoe64_autosmall.bas` against `PTEST.P8` in VICE `x64sc` or on a real 1541 disk image.

### Week 2: Stage-2 Gait Bridge & Studio v0
- [ ] Run `zoe_csv_ingest` on `starter/data/sample_gait.csv` and inspect `starter/out/gait_summary.json`.
- [ ] Launch `python3 starter/studio_v0/server.py --port 8765` and verify `/api/demo/summary`.
- [ ] Upload `starter/out/gait.p8` in Studio v0 and compare Zoe's 3-beat `Observe / Interpret / Invite` narrative against the raw percentages.
- [ ] Test custom `p_values` vectors and confirm invalid inputs return clear inline 400 validation errors.

### Week 3: Collaborative Identity & Verification
- [ ] Read `identity_guide/index.html` in both Botanical Sage Mist Light and Deep Pine Nocturnal Dark themes.
- [ ] Explore all 3 Concentric Circles (`Mind`, `Bodies`, `Worlds`) and verify the canonical `.P8` vector in the client-side Live Verifier.
- [ ] Run the full Python + Playwright suite (`/home/cowboy/security-tools/bin/python3 -m pytest tests/ -v`) to verify C++ parity, Studio v0 security headers, WCAG contrast, and `file://` parity.

---

## 4. Constitutional Honesty & Hardware Safety Notes

Every component in this starter kit enforces the following non-negotiable invariants:

- `advisory_only = True`
- `clinical_action_authorized = False`
- `cure_claim = False`
- `wet_lab_validation_required = True`
- `sentience_claimed = False`
- `zoe_clone_claimed = False`
- `l5_agi_qualified = False`

**Operational & Hardware Guardrails:**
1. Zoe is a collaborative computational intelligence software architecture and research instrument, never a biological being and never an autonomous clinical decision-maker.
2. `starter/studio_v0/server.py` refuses non-loopback `--host` bindings so local movement files stay on your machine.
3. Day-one experiments use synthetic vectors and open CSV datasets (`starter/data/sample_gait.csv`). Do **not** run `adb`, `fastboot`, or flash external hardware devices as part of the Day-One Starter workflow.
