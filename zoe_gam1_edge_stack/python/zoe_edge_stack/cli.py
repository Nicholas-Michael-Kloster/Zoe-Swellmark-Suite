"""Zoe Swellmark GAM-1 Edge Stack: Standardized cross-language CLI.

Non-clinical computational research and instrumentation prototype only.
"""

from __future__ import annotations

import math
import sys
from typing import Sequence

from .pbin import (
    PBinDocument,
    PBinError,
    p_to_pbin,
    pbin_to_p,
    read_pbin,
    write_pbin,
)
from .ring_buffer import SlidingRingBuffer
from .rules import SessionSummary, evaluate_rules
from .scorers import (
    AnkleGaitEpisode,
    ArmReachEpisode,
    CoupledADLEpisode,
    KneeGaitEpisode,
    WheelchairEpisode,
    kernel_eval,
    score_ankle_gait,
    score_arm_reach,
    score_coupled_adl,
    score_knee_gait,
    score_wc_drive,
    summarize_slice,
)


def _fmt_double(x: float) -> str:
    if not math.isfinite(x):
        return str(x).lower()
    if x == 0.0:
        return "0"
    return f"{x:.15g}"


def _parse_kv(tokens: Sequence[str]) -> dict[str, str]:
    kv: dict[str, str] = {}
    for tok in tokens:
        if "=" not in tok:
            raise ValueError(f"expected key=value token, got {tok!r}")
        k, v = tok.split("=", 1)
        kv[k] = v
    return kv


def _parse_bool_int(val: str) -> bool:
    return int(val, 10) != 0


def _parse_float(val: str) -> float:
    return float(val)


def _eval_line(line: str) -> str:
    parts = line.strip().split()
    if not parts:
        return ""
    cmd = parts[0]
    kv = _parse_kv(parts[1:])

    if cmd == "score_knee":
        ep = KneeGaitEpisode(
            stance_stability=_parse_float(kv["stance"]),
            swing_flexion_score=_parse_float(kv["flex"]),
            user_torque_share=_parse_float(kv["share"]),
            m_star=_parse_float(kv["m_star"]),
            symmetry=_parse_float(kv["sym"]),
            comfort=_parse_float(kv["comfort"]),
            max_assist_torque=_parse_float(kv["torque"]),
            pain=_parse_float(kv["pain"]),
            stumble_event=_parse_bool_int(kv["stumble"]),
            overload_event=_parse_bool_int(kv["overload"]),
            valid_sensors=_parse_bool_int(kv["valid"]),
            rehab_phase=int(kv["phase"], 10),
        )
        res = score_knee_gait(ep)
        status_tok = "ok" if res.valid else "data_incomplete"
        return (
            f"valid={int(res.valid)} "
            f"p={_fmt_double(res.p)} "
            f"linear_p={_fmt_double(res.linear_p)} "
            f"gate={_fmt_double(res.gate)} "
            f"instability={int(res.instability_event)} "
            f"status={status_tok}"
        )

    if cmd == "score_ankle":
        ep = AnkleGaitEpisode(
            toe_clearance_score=_parse_float(kv["clear"]),
            pushoff_timing_score=_parse_float(kv["push"]),
            user_torque_share=_parse_float(kv["share"]),
            m_star=_parse_float(kv["m_star"]),
            joint_load_norm=_parse_float(kv["load"]),
            comfort=_parse_float(kv["comfort"]),
            pain=_parse_float(kv["pain"]),
            drop_foot_catch=_parse_bool_int(kv["dropfoot"]),
            overload_event=_parse_bool_int(kv["overload"]),
            valid_sensors=_parse_bool_int(kv["valid"]),
            rehab_phase=int(kv["phase"], 10),
        )
        res = score_ankle_gait(ep)
        status_tok = "ok" if res.valid else "data_incomplete"
        return (
            f"valid={int(res.valid)} "
            f"p={_fmt_double(res.p)} "
            f"linear_p={_fmt_double(res.linear_p)} "
            f"gate={_fmt_double(res.gate)} "
            f"instability={int(res.instability_event)} "
            f"status={status_tok}"
        )

    if cmd == "score_arm":
        ep = ArmReachEpisode(
            task_success=_parse_bool_int(kv["succ"]),
            endpoint_error_cm=_parse_float(kv["err"]),
            smoothness=_parse_float(kv["smooth"]),
            user_force_share=_parse_float(kv["share"]),
            m_star=_parse_float(kv["m_star"]),
            compensation=_parse_float(kv["comp"]),
            max_assist_torque=_parse_float(kv["torque"]),
            comfort=_parse_float(kv["comfort"]),
            pain=_parse_float(kv["pain"]),
            safety_gate_enabled=_parse_bool_int(kv["gate_en"]),
            abort_event=_parse_bool_int(kv["abort"]),
            valid_sensors=_parse_bool_int(kv["valid"]),
            rehab_phase=int(kv["phase"], 10),
        )
        res = score_arm_reach(ep)
        status_tok = "ok" if res.valid else "data_incomplete"
        return (
            f"valid={int(res.valid)} "
            f"p={_fmt_double(res.p)} "
            f"linear_p={_fmt_double(res.linear_p)} "
            f"gate={_fmt_double(res.gate)} "
            f"instability={int(res.instability_event)} "
            f"status={status_tok}"
        )

    if cmd == "score_wc":
        ep = WheelchairEpisode(
            distance_m=_parse_float(kv["dist"]),
            duration_s=_parse_float(kv["dur"]),
            n_stops=int(kv["stops"], 10),
            n_jerky_events=int(kv["jerks"], 10),
            collisions=int(kv["coll"], 10),
            near_collisions=int(kv["near"], 10),
            therapist_interventions=int(kv["interv"], 10),
            avoidance_triggers=int(kv["avoid"], 10),
            task_success=_parse_bool_int(kv["succ"]),
            path_deviation_m=_parse_float(kv["path"]),
            comfort=_parse_float(kv["comfort"]),
            anxiety=_parse_float(kv["anx"]),
            fatigue=_parse_float(kv["fat"]),
            valid_sensors=_parse_bool_int(kv["valid"]),
            rehab_phase=int(kv["phase"], 10),
        )
        res = score_wc_drive(ep)
        status_tok = "ok" if res.valid else "data_incomplete"
        return (
            f"valid={int(res.valid)} "
            f"p={_fmt_double(res.p)} "
            f"linear_p={_fmt_double(res.linear_p)} "
            f"safety_score={_fmt_double(res.safety_score)} "
            f"gate={_fmt_double(res.gate)} "
            f"instability={int(res.instability_event)} "
            f"status={status_tok}"
        )

    if cmd == "score_coupled":
        ep = CoupledADLEpisode(
            p_knee=_parse_float(kv["pk"]),
            valid_knee=_parse_bool_int(kv["vk"]),
            p_ankle=_parse_float(kv["pa"]),
            valid_ankle=_parse_bool_int(kv["va"]),
            p_arm=_parse_float(kv["parm"]),
            valid_arm=_parse_bool_int(kv["varm"]),
            lambda_weight=_parse_float(kv["lam"]),
            valid_sensors=_parse_bool_int(kv["valid"]),
        )
        res = score_coupled_adl(ep)
        status_tok = "ok" if res.valid else "data_incomplete"
        return (
            f"valid={int(res.valid)} "
            f"p={_fmt_double(res.p)} "
            f"weakest={res.weakest_index} "
            f"instability={int(res.instability_event)} "
            f"status={status_tok}"
        )

    if cmd == "kernel":
        phi, phi_prime = kernel_eval(
            tau=_parse_float(kv["tau"]),
            phase=int(kv["phase"], 10),
            uniform=_parse_bool_int(kv["uniform"]),
        )
        return f"phi={_fmt_double(phi)} phi_prime={_fmt_double(phi_prime)}"

    if cmd == "summarize":
        phase = int(kv["phase"], 10)
        uniform = _parse_bool_int(kv["uniform"])
        raw_items = kv.get("items", "")
        items: list[tuple[float, bool]] = []
        if raw_items and raw_items != "none":
            for entry in raw_items.split(","):
                if not entry:
                    continue
                p_str, v_str = entry.split(":", 1)
                items.append((_parse_float(p_str), _parse_bool_int(v_str)))
        summary = summarize_slice(items, phase=phase, uniform=uniform)
        return (
            f"n_total={summary.n_total} "
            f"n_valid={summary.n_valid} "
            f"incomplete={summary.incomplete_count} "
            f"valid_coverage={_fmt_double(summary.valid_coverage)} "
            f"mean_p={_fmt_double(summary.mean_p)} "
            f"k_phi={_fmt_double(summary.k_phi)} "
            f"a50={_fmt_double(summary.a50)} "
            f"a70={_fmt_double(summary.a70)} "
            f"a85={_fmt_double(summary.a85)} "
            f"data_incomplete={int(summary.data_incomplete)}"
        )

    if cmd == "ring_run":
        modality = int(kv["modality"], 10)
        rb = SlidingRingBuffer(modality)
        raw_items = kv.get("items", "")
        if raw_items and raw_items != "none":
            for entry in raw_items.split(","):
                if not entry:
                    continue
                p_str, inst_str, v_str = entry.split(":", 2)
                rb.push(
                    _parse_float(p_str),
                    _parse_bool_int(inst_str),
                    _parse_bool_int(v_str),
                )
        st = rb.state()
        return (
            f"n_valid={st.n_valid} "
            f"incomplete={st.incomplete_count} "
            f"warmed_up={int(st.warmed_up)} "
            f"a50={_fmt_double(st.a50)} "
            f"a70={_fmt_double(st.a70)} "
            f"a85={_fmt_double(st.a85)} "
            f"inst10={st.instability_last_10} "
            f"safety={int(st.safety)} "
            f"quality={int(st.quality)} "
            f"progression={int(st.progression)} "
            f"advisory_only=1 "
            f"clinical_action_authorized=0"
        )

    if cmd == "rules":
        modality = int(kv["modality"], 10)
        days_no_instab = int(kv["days_no_instab"], 10)
        raw_sessions = kv.get("sessions", "")
        sessions: list[SessionSummary] = []
        if raw_sessions and raw_sessions != "none":
            for sess_str in raw_sessions.split(";"):
                if not sess_str:
                    continue
                f = sess_str.split(":")
                if len(f) != 8:
                    raise ValueError(f"expected 8 fields in session token, got {sess_str!r}")
                sessions.append(
                    SessionSummary(
                        rehab_phase=int(f[0], 10),
                        n_valid=int(f[1], 10),
                        a50=_parse_float(f[2]),
                        a70=_parse_float(f[3]),
                        a85=_parse_float(f[4]),
                        mean_pain=_parse_float(f[5]),
                        aborts=int(f[6], 10),
                        instability_count=int(f[7], 10),
                        p_type=modality,
                    )
                )
        ev = evaluate_rules(
            modality=modality,
            sessions=sessions,
            days_without_major_instability=days_no_instab,
        )
        return (
            f"S1={int(ev.s1)} "
            f"S2={int(ev.s2)} "
            f"Q1={int(ev.q1)} "
            f"Q2={int(ev.q2)} "
            f"P1={int(ev.p1)} "
            f"P2={int(ev.p2)} "
            f"P3={int(ev.p3)} "
            f"gate_passed={int(ev.conjunctive_gate_passed)} "
            f"advisory_only=1 "
            f"clinical_action_authorized=0"
        )

    raise ValueError(f"unknown eval command: {cmd!r}")


def _cmd_eval() -> int:
    for raw_line in sys.stdin:
        stripped = raw_line.strip()
        if not stripped:
            continue
        out = _eval_line(stripped)
        if out:
            sys.stdout.write(out + "\n")
    return 0


def _cmd_write_pbin(args: Sequence[str]) -> int:
    if len(args) != 6:
        sys.stderr.write(
            "usage: write-pbin <path> <p_type> <phase> <patient_id> <session_id> <comma_p_values>\n"
        )
        return 2
    path, p_type_s, phase_s, patient_id, session_id, values_s = args
    p_values = (
        [float(x) for x in values_s.split(",") if x]
        if values_s and values_s != "none"
        else []
    )
    doc = PBinDocument(
        p_type=int(p_type_s, 10),
        rehab_phase=int(phase_s, 10),
        patient_id=patient_id,
        session_id=session_id,
        p_values=p_values,
    )
    write_pbin(path, doc)
    return 0


def _cmd_read_pbin(args: Sequence[str]) -> int:
    if len(args) != 1:
        sys.stderr.write("usage: read-pbin <path>\n")
        return 2
    doc = read_pbin(args[0])
    vals_str = ",".join(_fmt_double(v) for v in doc.p_values)
    sys.stdout.write(
        f"p_type={doc.p_type} "
        f"phase={doc.rehab_phase} "
        f"n={len(doc.p_values)} "
        f"patient_id={doc.patient_id} "
        f"session_id={doc.session_id} "
        f"values={vals_str}\n"
    )
    return 0


def _cmd_p_to_pbin(args: Sequence[str]) -> int:
    if len(args) != 2:
        sys.stderr.write("usage: p-to-pbin <in.p> <out.pbin>\n")
        return 2
    p_to_pbin(args[0], args[1])
    return 0


def _cmd_pbin_to_p(args: Sequence[str]) -> int:
    if len(args) != 2:
        sys.stderr.write("usage: pbin-to-p <in.pbin> <out.p>\n")
        return 2
    pbin_to_p(args[0], args[1])
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        sys.stderr.write(
            "usage: python3 -m zoe_edge_stack.cli <eval|write-pbin|read-pbin|p-to-pbin|pbin-to-p> ...\n"
        )
        return 2
    subcmd = args[0]
    rest = args[1:]
    try:
        if subcmd == "eval":
            return _cmd_eval()
        if subcmd == "write-pbin":
            return _cmd_write_pbin(rest)
        if subcmd == "read-pbin":
            return _cmd_read_pbin(rest)
        if subcmd == "p-to-pbin":
            return _cmd_p_to_pbin(rest)
        if subcmd == "pbin-to-p":
            return _cmd_pbin_to_p(rest)
        sys.stderr.write(f"unknown subcommand: {subcmd!r}\n")
        return 2
    except (PBinError, ValueError, OSError, KeyError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
