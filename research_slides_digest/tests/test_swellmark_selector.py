"""Black-box acceptance & mathematical tests for src/swellmark_selector.py."""

from __future__ import annotations

import json
import math
from pathlib import Path
import sys
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import swellmark_selector as sel  # noqa: E402


def _get_attr_or_key(obj, name: str):
    if isinstance(obj, dict):
        return obj[name]
    return getattr(obj, name)


class TestSwellmarkCoreOperators(unittest.TestCase):
    def test_accessible_volume_cadlag_and_markov_bound(self) -> None:
        probs = [0.40, 0.25, 0.20, 0.10, 0.05]
        self.assertEqual(sel.accessible_volume(probs, 0.0), 5)
        self.assertEqual(sel.accessible_volume(probs, 0.05), 4)
        self.assertEqual(sel.accessible_volume(probs, 0.199), 3)
        self.assertEqual(sel.accessible_volume(probs, 0.20), 2)
        self.assertEqual(sel.accessible_volume(probs, 0.40), 0)
        for tau in (0.05, 0.10, 0.20, 0.35):
            a_val = sel.accessible_volume(probs, tau)
            self.assertLessEqual(a_val, math.ceil(1.0 / tau) - 1)

    def test_phi_band_and_k_band_and_layer_cake(self) -> None:
        tau_min, tau_max = 0.06, 0.22
        self.assertAlmostEqual(sel.phi_band(0.04, tau_min, tau_max), 0.0, places=12)
        self.assertAlmostEqual(sel.phi_band(0.14, tau_min, tau_max), 0.08, places=12)
        self.assertAlmostEqual(sel.phi_band(0.50, tau_min, tau_max), 0.16, places=12)

        probs = [0.50, 0.18, 0.12, 0.10, 0.05, 0.05]
        kb = sel.k_band(probs, tau_min, tau_max)
        expected = sum(max(0.0, min(p, tau_max) - tau_min) for p in probs)
        self.assertAlmostEqual(kb, expected, places=12)

        # Layer-cake identity for K_phi(p) = sum_x phi(p(x))
        phi_sq = lambda u: u * u
        self.assertAlmostEqual(
            sel.layer_cake_functional(probs, phi_sq),
            sum(phi_sq(p) for p in probs),
            places=12,
        )
        # Bandpass filters out pure tail leak (< tau_min) and penalizes monopoly (> tau_max)
        monopoly = [0.90, 0.02, 0.02, 0.02, 0.02, 0.02]
        balanced = [0.18, 0.18, 0.17, 0.16, 0.16, 0.15]
        self.assertGreater(
            sel.k_band(balanced, tau_min, tau_max),
            sel.k_band(monopoly, tau_min, tau_max),
        )

    def test_solve_capped_tsallis_simplex_cap_and_kkt(self) -> None:
        cases = [
            ([1.0, 0.85, 0.72, 0.65, 0.50, 0.40, 0.20, 0.10], 1.75, 0.35, 0.22),
            ([2.4, 2.4, 1.8, 1.2, 0.6, 0.1], 1.50, 0.25, 0.25),
            ([3.0, 2.2, 1.5, 0.9, 0.4, 0.2, 0.1, 0.05], 2.00, 0.40, 0.25),
            ([1.5, 1.4, 1.3, 1.2, 1.1, 1.0, 0.9, 0.8], 1.75, 0.0, 0.20),
            ([0.9, 0.8, 0.7, 0.6, 0.5], 1.65, 0.35, 0.20),
        ]
        for q_vec, alpha, lam, tau_max in cases:
            res = sel.solve_capped_tsallis(q_vec, alpha=alpha, lam=lam, tau_max=tau_max)
            probs = _get_attr_or_key(res, "probs")
            sum_err = _get_attr_or_key(res, "sum_error")
            kkt_res = _get_attr_or_key(res, "kkt_max_residual")
            self.assertEqual(len(probs), len(q_vec))
            self.assertLessEqual(abs(sum(probs) - 1.0), 1e-12)
            self.assertLessEqual(sum_err, 1e-12)
            self.assertLessEqual(kkt_res, 1e-10)
            for p in probs:
                self.assertGreaterEqual(p, 0.0)
                self.assertLessEqual(p, tau_max + 1e-12)
            # Monotonicity: higher Q coordinate gets >= probability
            for i in range(len(q_vec) - 1):
                if q_vec[i] > q_vec[i + 1]:
                    self.assertGreaterEqual(probs[i], probs[i + 1] - 1e-12)

    def test_abstain_gate_triggers_when_a_tau_min_is_zero(self) -> None:
        diffuse = [1.0 / 25.0] * 25
        gate_abstain = sel.check_abstain_gate(diffuse, tau_min=0.05)
        self.assertTrue(_get_attr_or_key(gate_abstain, "abstain"))
        self.assertEqual(_get_attr_or_key(gate_abstain, "action"), "ABSTAIN_AND_WIDEN")
        self.assertEqual(_get_attr_or_key(gate_abstain, "a_tau_min"), 0)

        focused = [0.40, 0.30, 0.20, 0.10]
        gate_ok = sel.check_abstain_gate(focused, tau_min=0.15)
        self.assertFalse(_get_attr_or_key(gate_ok, "abstain"))
        self.assertEqual(_get_attr_or_key(gate_ok, "action"), "PROCEED")
        self.assertEqual(_get_attr_or_key(gate_ok, "a_tau_min"), 3)

    def test_run_trajectory_diverge_crystallize_and_deliberation_required(self) -> None:
        # Clear evidence gap >= verification_margin -> crystallizes smoothly to tau_max -> 1.0, lam -> 0.0
        q_clear = [1.0, 0.60, 0.50, 0.40, 0.30, 0.20]
        traj_clear = sel.run_trajectory(
            q_clear,
            t_bridge=3,
            t_horizon=5,
            k_target=5,
            rho=0.08,
            alpha_diverge=1.65,
            lam_base=0.35,
            verification_margin=0.20,
        )
        steps_clear = traj_clear["steps"]
        self.assertEqual(len(steps_clear), 6)
        self.assertEqual(steps_clear[0]["stage"], "diverge")
        self.assertEqual(steps_clear[0]["sub_stage"], "concept")
        self.assertEqual(steps_clear[2]["stage"], "diverge")
        self.assertEqual(steps_clear[2]["sub_stage"], "draft")
        self.assertLessEqual(steps_clear[3]["tau_max_t"], 0.25 + 1e-12)
        self.assertEqual(steps_clear[4]["stage"], "crystallize")
        self.assertEqual(steps_clear[4]["sub_stage"], "polish")
        self.assertFalse(steps_clear[5]["deliberation_required"])
        self.assertAlmostEqual(steps_clear[5]["tau_max_t"], 1.0, places=9)
        self.assertAlmostEqual(steps_clear[5]["lam_t"], 0.0, places=9)

        # Narrow evidence gap < verification_margin -> flags deliberation_required and stays capped
        q_ambiguous = [0.90, 0.85, 0.80, 0.75, 0.70, 0.65]
        traj_amb = sel.run_trajectory(
            q_ambiguous,
            t_bridge=3,
            t_horizon=5,
            k_target=5,
            rho=0.08,
            alpha_diverge=1.65,
            lam_base=0.35,
            verification_margin=0.20,
        )
        final_amb = traj_amb["steps"][-1]
        self.assertEqual(final_amb["stage"], "crystallize")
        self.assertTrue(final_amb["deliberation_required"])
        self.assertLess(final_amb["tau_max_t"], 1.0)

    def test_poetic_resonance_goldilocks_n400_and_fast_map_crossover(self) -> None:
        # Goldilocks peak at S* = 6.8
        r_peak = sel.compute_token_resonance(6.8, 0.2, 0.8, 0.6, s_star=6.8)
        r_low = sel.compute_token_resonance(1.2, 0.2, 0.8, 0.6, s_star=6.8)
        r_high = sel.compute_token_resonance(16.0, 0.2, 0.8, 0.6, s_star=6.8)
        self.assertGreater(r_peak, r_low)
        self.assertGreater(r_peak, r_high)

        # N400 leap regimes
        p_cliche = [0.70, 0.15, 0.10, 0.05]
        self.assertEqual(sel.n400_leap(p_cliche, chosen_index=0)["leap"], 0)
        self.assertEqual(sel.n400_leap(p_cliche, chosen_index=0)["regime"], "cliche")

        p_sweet = [0.12] * 7 + [0.02] + [0.14 / 10.0] * 10
        p_sweet = [x / sum(p_sweet) for x in p_sweet]
        leap_sweet = sel.n400_leap(p_sweet, chosen_index=7)
        self.assertEqual(leap_sweet["leap"], 7)
        self.assertEqual(leap_sweet["regime"], "sweet_spot_poetic_turn")

        # Fast-Map crossover: open field at tau_low=0.02 contracts and crystallizes >= 0.25
        p_prev = [0.06] * 15 + [0.10 / 20.0] * 20
        p_prev = [x / sum(p_prev) for x in p_prev]
        p_curr = [0.55, 0.10, 0.05] + [0.30 / 32.0] * 32
        p_curr = [x / sum(p_curr) for x in p_curr]
        cross = sel.detect_fast_map_crossover(p_prev, p_curr, tau_low=0.02, tau_high=0.25)
        self.assertTrue(cross["crossover"])
        self.assertGreater(cross["delta_a_low"], 0)
        self.assertEqual(cross["a_high_prev"], 0)
        self.assertGreaterEqual(cross["a_high_curr"], 1)

        step_res = sel.compute_r_tau_step(
            sel.WordStepState(
                word="prism",
                probs_prev=p_prev,
                probs_curr=p_curr,
                chosen_index=0,
                h_meter=0.15,
                phi_voice=0.70,
            )
        )
        self.assertTrue(step_res["fast_map_crossover"])
        self.assertGreater(step_res["r_tau"], 0.0)

        seq_res = sel.compute_r_tau_sequence(
            [
                sel.WordStepState(
                    word="prism",
                    probs_prev=p_prev,
                    probs_curr=p_curr,
                    chosen_index=0,
                    h_meter=0.15,
                    phi_voice=0.70,
                )
            ]
        )
        self.assertAlmostEqual(seq_res["r_tau_total"], step_res["r_tau"], places=12)

        text_score = sel.score_text_resonance("Spectral Bandpass Guides Verified Discovery")
        self.assertGreater(text_score["r_total"], 0.0)
        self.assertGreater(text_score["r_mean_100"], 0.0)


class TestDeterministicG8Selection(unittest.TestCase):
    def test_deterministic_g8_selection_and_manifest_parity(self) -> None:
        cfg_path = PROJECT_ROOT / "config" / "research_config.json"
        sel_path = PROJECT_ROOT / "output" / "swellmark_selection.json"
        man_path = PROJECT_ROOT / "output" / "slides_manifest.json"

        self.assertTrue(cfg_path.is_file(), f"Missing {cfg_path}")
        self.assertTrue(sel_path.is_file(), f"Missing {sel_path}")
        self.assertTrue(man_path.is_file(), f"Missing {man_path}")

        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        selection = json.loads(sel_path.read_text(encoding="utf-8"))
        manifest = json.loads(man_path.read_text(encoding="utf-8"))

        # Verify persisted output/swellmark_selection.json & output/slides_manifest.json
        self.assertEqual(manifest["deck_count"], 9)
        self.assertEqual(manifest["total_slides"], 60)
        self.assertEqual(len(manifest["decks"]), 9)
        self.assertEqual(sum(len(d["slides"]) for d in manifest["decks"]), 60)
        self.assertEqual(manifest["decks"][0]["slide_count"], 12)
        for area_deck in manifest["decks"][1:]:
            self.assertEqual(area_deck["slide_count"], 6)

        # Check Stage 1 & Stage 2 pipeline outputs if callable in src/swellmark_selector.py
        g_res = None
        if hasattr(sel, "select_taxonomy_grouping"):
            g_res = sel.select_taxonomy_grouping(cfg)
            g_dump = json.dumps(g_res, default=str)
            self.assertIn("G_8", g_dump)
            if isinstance(g_res, dict):
                selected = (
                    g_res.get("selected_granularity")
                    or g_res.get("selected")
                    or g_res.get("winner")
                )
                if selected is not None:
                    self.assertEqual(selected, "G_8")

        if hasattr(sel, "select_deck_hierarchy"):
            stage1 = g_res if g_res is not None else sel.select_taxonomy_grouping(cfg)
            h_res = sel.select_deck_hierarchy(cfg, stage1)
            h_dump = json.dumps(h_res, default=str)
            self.assertIn("master_plus_8_areas", h_dump)
            if isinstance(h_res, dict):
                selected_h = (
                    h_res.get("selected_hierarchy")
                    or h_res.get("selected")
                    or h_res.get("winner")
                )
                if selected_h is not None:
                    self.assertEqual(selected_h, "master_plus_8_areas")

        # Check G_8 metrics and master_plus_8_areas recorded in swellmark_selection.json
        sel_dump = json.dumps(selection)
        self.assertIn("G_8", sel_dump)
        self.assertIn("master_plus_8_areas", sel_dump)
        summary = manifest.get("swellmark_selection_summary", {})
        for req_key in ("k_band", "tau_min", "tau_max", "alpha", "lam"):
            self.assertIn(req_key, summary)
        self.assertGreater(summary["k_band"], 0.0)
        self.assertLessEqual(summary["tau_max"], 0.25)


if __name__ == "__main__":
    unittest.main()
