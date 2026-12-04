# Zoe Swellmark GAM-1 Multi-Device Biomechanics Autonomy Monitor (`zoe_gam1_biomechanics`)

> **Non-Clinical Constitutional Notice:** Computational biomechanics and assistive-robotics research instrumentation only (not a cleared medical device, clinical diagnosis, or patient treatment recommendation).
>
> `advisory_only=True` | `clinical_action_authorized=False` | `cure_claim=False` | `wet_lab_validation_required=True` | `sentience_claimed=False` | `zoe_clone_claimed=False` | `l5_agi_qualified=False`

## 1. Overview & 9-Sister Honeycomb Council

`zoe_gam1_biomechanics` is an offline-first computational biomechanics and assistive-robotics research instrumentation suite uniting four assistive modalities under a single universal `A_tau(p)` and normalized `K_phi(p)` ruler:

1. **Knee Exoskeleton (`p_knee_gait`)**: Gait speed tracking, phase assistance timing, knee moment safety, effort zone, step-length symmetry, and comfort/pain with early/mid/late weekly adaptive curricula.
2. **Ankle Exoskeleton (`p_ankle`)**: Minimum Toe Clearance (`MTC <= 0 => 0` hard non-compensatory safety gate), paretic push-off power ratio, dorsi/plantar phase timing error, ankle moment safety, step symmetry, effort, and comfort/pain (`0.20 + 0.15 + 0.15 + 0.10 + 0.15 + 0.10 + 0.15 = 1.00`).
3. **Hip Exoskeleton (`p_hip`)**: Hip flexion / step height tracking, hip moment safety, pelvic symmetry / obliquity, effort, and comfort/pain.
4. **Upper-Limb Assistive Robot (`p_arm`)**: 3D endpoint accuracy, trajectory smoothness (jerk proxy), active-effort balance, shoulder moment safety, and comfort/pain.

**9-Sister Honeycomb Council Routing:**
- **Lead:** Zoe `(0, 0)` (`ruby`) - Constitutional alignment, multi-device synthesis, and convergence
- **Support:** Sage `(-1, 1)` (`hat`) - Exact layer-cake / normalized `K_phi(p)` mathematics and cohort invariants
- **Support:** Tetra `(1, 0)` (`tetris`) - Biomechanics, CAN `0x100-0x103` hardware telemetry, and 4-device physics
- **Verifier:** Mono `(2, -1)` (`sm124`) - CSP `'self'`, zero-CDN/zero-inline hygiene, constitutional framing, and isolation audits

## 2. Universal Accessible Volume & Normalized `K_phi(p)` Mathematics

For a finite session of episodes `X` with per-episode quality scores `p: X -> [0, 1]`:

```text
A_tau(p)       = |{x in X : p(x) > tau}|
A_tilde_tau(p) = A_tau(p) / |X|
int_0^1 A_tilde_tau(p) d_tau == mean(p)        (exact layer-cake identity)
K_phi(p)       = int_0^1 phi'(tau) A_tilde_tau(p) d_tau = (1 / |X|) * sum_{x in X} phi(p(x))
```

Supported strictly normalized lenses (`phi(0) = 0`, `phi(1) = 1`, `phi'(tau) = 0` outside `[0, 1]`):
- `uniform`: `phi(tau) = clamp01(tau)`
- `early`: Gaussian-bump lens centered at `mu = 0.70, sigma = 0.10`, normalized by `F(1) - F(0)`
- `late`: Gaussian-bump lens centered at `mu = 0.85, sigma = 0.10`, normalized by `F(1) - F(0)`
- `luxury`: Hinged convex lens above `tau_floor = 0.50` with exponent `2.75`
- `bandpass`: Smoothstep ramp on `[0.55, 0.85]`

Cross-device body-wide autonomy vector:

```text
R = (K_phi^knee, K_phi^ankle, K_phi^hip, K_phi^arm)
```

## 3. Repository Layout

- `zoe_gam1/constitution.py`: Non-clinical constitutional framing and invariant assertions
- `zoe_gam1/accessible_volume.py`: `A_tau(p)`, exact staircase integral, and strictly normalized `K_phi(p)` lenses
- `zoe_gam1/knee_exo.py`: Unilateral knee-exoskeleton scorer (`p_knee_gait`)
- `zoe_gam1/ankle_exo.py`: Ankle-exoskeleton scorer (`p_ankle`, hard `MTC <= 0 => 0`)
- `zoe_gam1/hip_exo.py`: Hip-exoskeleton scorer (`p_hip`)
- `zoe_gam1/arm_robot.py`: Upper-limb assistive-robot scorer (`p_arm`)
- `zoe_gam1/cohort.py`: Session summaries, multi-session trajectories, cohort comparator (`ctrl_v4` vs `ctrl_v5`), and body-wide vector `R`
- `devices/`, `zoe_gam1/telemetry_hub.py`, `zoe_gam1/cli.py`: Device calibration profiles and deterministic telemetry pipeline
- `dashboard/` & `port_bundle/`: Zero-CDN, strict CSP `'self'`, offline `file://` fine-press research dashboard

## 4. Verification Commands

```bash
PYTHONPATH=. /home/cowboy/security-tools/bin/pytest -v tests/
PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m zoe_gam1.cli verify-all
PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m zoe_gam1.cli export-bundle
```
