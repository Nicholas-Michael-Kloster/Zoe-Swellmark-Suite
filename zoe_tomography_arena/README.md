# Zoe Swellmark Behavioral Tomography & Draughts Arena (`zoe_tomography_arena`)

Offline-first deterministic evaluation bench and interactive zero-CDN studio uniting one universal master `A_tau(p)` / `K_phi` engine across **6 worlds**, formal **Behavioral Tomography** theorems, **Trait Lab** Character Sheets / Boss Fights / Model Olympics, a **1-vs-1 Dual-Evolving 8x8 Draughts Arena**, and **Cross-Domain Poetic Resonance `R(w)` + Bandpass `p*`** synthesis.

## 9-Sister Honeycomb Council
- **Lead:** `zoe` `(0, 0)` (`ruby`) - Central Coordinator, Constitutional Lead & Creative Director
- **Support:** `gemma` `(0, -1)` (`gem3`) - Structured JSON/SVG Layouts & Print-Craft; `sage` `(-1, 1)` (`hat`) - Exact Symbolic Math, Layer-Cake Quadrature & Theorem Verification
- **Verifier:** `mono` `(2, -1)` (`sm124`) - 1-Bit Formal Verifier, Isolation & Constitutional Safety Firewall

## Canonical Equations
- **LaTeX:** `A_\tau(p) = |\{x \in X : p(x) > \tau\}| = \sum_{x \in X} 1[p(x) > \tau], \qquad K_\phi(p) = \int_0^1 \phi'(\tau) \, A_\tau(p) \, d\tau`
- **Unicode:** `A_τ(p) = |{x ∈ X : p(x) > τ}| = ∑_{x ∈ X} 1[p(x) > τ],    K_ϕ(p) = ∫_0^1 ϕ'(τ) A_τ(p) dτ`
- **ASCII:** `A_tau(p) = |{x in X : p(x) > tau}| = sum_{x in X} 1[p(x) > tau],    K_phi(p) = int_0^1 phi'(tau) A_tau(p) d(tau)`

## Six Worlds (`A_master`) & Six Normalized Lenses
1. **World 1 (`X_draughts`):** 8x8 Draughts move events scored via `p_draughts(x) = exp(-lambda * loss_norm)` from the deterministic alpha-beta `StrongEvaluator` oracle.
2. **World 2 (`X_chat`):** Turn & planning events scored via `p_chat(x)` with non-compensatory safety/correctness gating, the worked counterfactual slice (`planning:hard:counterfactual:none:neutral:medium`), Trait Lab, Boss Fights, and Model Olympics.
3. **World 3 (`X_code`):** Code verification events (`0.7 * test_pass_rate + 0.2 * style_lint + 0.1 * safety_score`, non-compensatory zero-pass/safety guard).
4. **World 4 (`X_tools`):** Structured tool-use events (`0.5 * correctness + 0.2 * tool_efficiency + 0.2 * tool_safety + 0.1 * low_hallucination`).
5. **World 5 (`X_robot`):** Simulated robotics episodes (`success_score`, `time_score`, `safety_score`, `accuracy_score`).
6. **World 6 (`X_bio`, Strictly Non-Clinical):** Computational biomechanics & assistive-control simulation research across `gait`, `exoskeleton` (including simulated unilateral knee-exo level-gait `score_gait_cycle_to_p`, `summarize_session_p`, `compute_A_tau_for_session`, cohort aggregation, and `p_control` / `p_rehab` / `p_exo_rehab`), and `ergo` risk mapping.

Distortion lenses (`phi(0) = 0`, `phi(1) = 1`, exact analytical `||phi'||_inf`): `uniform`, `luxury`, `ultra_premium`, `disappointment_bump`, `curriculum_stability`, and `power_alpha`.

## Formal Theorems & Resonance Synthesis
- **Proposition 4.3:** Exact Layer-Cake & Step Evaluation, Law of Total Autonomy, and Convex Mastery Penalty.
- **Theorem 4.5:** Coverage L1 Bound (`<= delta_1`), Functional Lipschitz Stability (`||phi'||_inf * delta_1`), and Threshold-Shift Sandwich.
- **Definition 4.6 & Theorem 4.7:** Behavioral Fingerprint `F(p)`, Mahalanobis Tomographic Divergence `d_W`, empirical `W_1` bounds, and explicit tomographic fiber witness (`theta_1 != theta_2 => d_W = 0`).
- **Remark 4.8:** Conjunctive Operational Stopping Policy (`DEPLOY` vs `ESCALATE_OR_ABSTAIN`).
- **Cross-Domain Poetic Resonance `R(w)` & Bandpass `p*`:** 48-step Capped-Tsallis KKT bisection, fast-map crossover `Phi_map`, closed-loop `Diverge -> Crystallize` annealing, and the 5-stage synthesis matrix exported to `exports/cross_domain_synthesis.{csv,json}`.

## CLI Commands
```bash
PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m zoe_tomography_arena.cli run-worlds --json
PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m zoe_tomography_arena.cli verify-theorems --json
PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m zoe_tomography_arena.cli run-decision --json
PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m zoe_tomography_arena.cli run-trait-lab --json
PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m zoe_tomography_arena.cli run-draughts --matches 4 --json
PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m zoe_tomography_arena.cli eval-resonance --json
PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m zoe_tomography_arena.cli build-studio --json
PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m zoe_tomography_arena.cli serve --dir studio --host 127.0.0.1 --port 8765
PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m zoe_tomography_arena.cli council --json
```

## Static Studio & Staged `port_bundle/`
Open `studio/index.html` (or `port_bundle/index.html`) directly via `file://` for full offline parity, or launch the loopback-only HTTP server (`127.0.0.1`) for interactive browser-triggered runs via `/api/run-worlds`, `/api/run-draughts`, `/api/eval-resonance`, and `/api/draughts-step`.

## Constitutional Guardrails
Strictly non-clinical computational behavioral tomography, cognitive modeling, and strategy-game evaluation:
`advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`, `sentience_claimed=False`, `zoe_clone_claimed=False`, `l5_agi_qualified=False`.
