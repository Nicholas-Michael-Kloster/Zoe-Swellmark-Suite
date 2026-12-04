"""Black-box acceptance tests for the 8x8 Draughts engine, StrongEvaluator, and Dual-Evolving Arena."""

from __future__ import annotations

import math

import pytest

from zoe_tomography_arena.draughts import (
    DARK_SQUARES,
    AgentBrain,
    DraughtsBoard,
    DraughtsEngine,
    StrongEvaluator,
    algebraic_to_sq,
    draughts_event_to_world_event,
    p_draughts,
    run_draughts_arena,
    sq_to_algebraic,
    step_human_vs_agent,
)
from zoe_tomography_arena.types import (
    CONSTITUTIONAL_INVARIANTS,
    LENS_ORDER,
    DraughtsArenaReport,
    DraughtsMove,
)


def _blank_cells() -> list[str]:
    return ["."] * 64


# ---------------------------------------------------------------------------
# 1. 8x8 Draughts Engine: Initial Setup, Forced Captures, Multi-Jumps, Promotion, Win/Draw
# ---------------------------------------------------------------------------


def test_initial_board_legal_moves_and_serialization() -> None:
    board = DraughtsEngine.initial_board()
    assert len(DARK_SQUARES) == 32
    counts = board.piece_counts()
    assert counts["a_men"] == 12 and counts["b_men"] == 12
    assert counts["a_kings"] == 0 and counts["b_kings"] == 0

    # All pieces strictly on dark squares
    for r in range(8):
        for c in range(8):
            if (r + c) % 2 == 0:
                assert board.get(r, c) == "."

    legal = DraughtsEngine.legal_moves(board)
    assert len(legal) == 7
    for mv in legal:
        assert not mv.captures
        assert not mv.promotes
        assert (mv.from_sq[0] + mv.from_sq[1]) % 2 == 1
        assert (mv.to_sq[0] + mv.to_sq[1]) % 2 == 1
        assert mv.to_sq[0] == mv.from_sq[0] + 1

    # Round-trips
    assert DraughtsBoard.from_compact(board.to_compact()).position_key() == board.position_key()
    assert DraughtsBoard.from_grid(board.to_grid()).position_key() == board.position_key()
    assert DraughtsBoard.from_dict(board.to_dict()).position_key() == board.position_key()

    # Square notation checks
    assert sq_to_algebraic((2, 1)) == "b6"
    assert algebraic_to_sq("b6") == (2, 1)
    with pytest.raises(ValueError):
        algebraic_to_sq("a8")  # light square
    with pytest.raises(ValueError):
        sq_to_algebraic((8, 0))

    # Placing a piece on a light square is rejected
    bad_cells = _blank_cells()
    bad_cells[0] = "a"  # (0, 0) is light
    with pytest.raises(ValueError):
        DraughtsBoard(bad_cells)


def test_forced_captures_reject_quiet_moves() -> None:
    cells = _blank_cells()
    cells[2 * 8 + 1] = "a"  # b6
    cells[3 * 8 + 2] = "b"  # c5 (capturable to d4)
    cells[2 * 8 + 5] = "a"  # f6 (would otherwise have quiet moves e5, g5)
    board = DraughtsBoard(cells, turn="A")

    legal = DraughtsEngine.legal_moves(board)
    assert len(legal) == 1
    assert legal[0].notation == "b6xd4"
    assert legal[0].captures == ((3, 2),)

    # Quiet move is rejected when capture exists
    with pytest.raises(ValueError):
        DraughtsEngine.apply_move_notation(board, "f6-e5")
    with pytest.raises(ValueError):
        DraughtsEngine.apply_move(
            board,
            DraughtsMove(
                from_sq=(2, 5),
                to_sq=(3, 4),
                captures=(),
                path=((2, 5), (3, 4)),
                promotes=False,
                notation="f6-e5",
            ),
        )

    after = DraughtsEngine.apply_move(board, legal[0])
    assert after.get(2, 1) == "."
    assert after.get(3, 2) == "."
    assert after.get(4, 3) == "a"
    assert after.turn == "B"
    assert after.halfmove_clock == 0


def test_multi_jump_chains_promotion_turn_stop_and_king_jumps() -> None:
    # 1. Man double-jump chain: A man at (1, 0) jumps (2, 1) -> (3, 2) -> jumps (4, 3) -> (5, 4)
    cells = _blank_cells()
    cells[1 * 8 + 0] = "a"  # a7
    cells[2 * 8 + 1] = "b"  # b6
    cells[4 * 8 + 3] = "b"  # d4
    board = DraughtsBoard(cells, turn="A")
    legal = DraughtsEngine.legal_moves(board)
    assert len(legal) == 1
    mv = legal[0]
    assert len(mv.captures) == 2
    assert mv.captures == ((2, 1), (4, 3))
    assert mv.path == ((1, 0), (3, 2), (5, 4))
    assert mv.notation == "a7xc5xe3"
    assert mv.promotes is False

    # 2. Man reaching back rank during capture promotes and ends turn immediately
    # Even with an enemy piece diagonally backward from landing square on rank 7!
    promo_cells = _blank_cells()
    promo_cells[5 * 8 + 2] = "a"  # c3
    promo_cells[6 * 8 + 3] = "b"  # d2
    promo_cells[6 * 8 + 5] = "b"  # f2 (backward-right jump from e1 if already a king)
    promo_board = DraughtsBoard(promo_cells, turn="A")
    promo_legal = DraughtsEngine.legal_moves(promo_board)
    assert len(promo_legal) == 1
    pmv = promo_legal[0]
    assert pmv.notation == "c3xe1"
    assert pmv.captures == ((6, 3),)
    assert pmv.promotes is True
    after_promo = DraughtsEngine.apply_move(promo_board, pmv)
    assert after_promo.get(7, 4) == "A"
    assert after_promo.get(6, 5) == "b"  # did NOT continue jumping backward after promotion

    # 3. King backward + forward multi-jump chain (cannot jump same piece twice)
    king_cells = _blank_cells()
    king_cells[7 * 8 + 4] = "A"  # e1 king
    king_cells[6 * 8 + 5] = "b"  # f2 -> g3 (5, 6)
    king_cells[4 * 8 + 5] = "b"  # f4 -> e5 (3, 4)
    king_board = DraughtsBoard(king_cells, turn="A")
    king_legal = DraughtsEngine.legal_moves(king_board)
    assert len(king_legal) == 1
    kmv = king_legal[0]
    assert kmv.notation == "e1xg3xe5"
    assert kmv.captures == ((6, 5), (4, 5))
    assert kmv.promotes is False


def test_quiet_promotion_and_all_terminal_win_draw_conditions() -> None:
    # Quiet promotion
    cells = _blank_cells()
    cells[6 * 8 + 1] = "a"  # b2 -> a1 or c1
    cells[1 * 8 + 6] = "b"  # keeps opponent alive
    b = DraughtsBoard(cells, turn="A")
    after, mv = DraughtsEngine.apply_move_notation(b, "b2-a1")
    assert mv.promotes is True
    assert after.get(7, 0) == "A"

    # 1. no_pieces
    no_b = _blank_cells()
    no_b[3 * 8 + 2] = "a"
    term, winner, reason = DraughtsEngine.check_terminal(DraughtsBoard(no_b, turn="B"))
    assert (term, winner, reason) == (True, "A", "no_pieces")

    # 2. no_legal_moves (A man pinned on rank 7? No, A man blocked from moving forward)
    blocked = _blank_cells()
    blocked[0 * 8 + 1] = "a"  # b8
    blocked[1 * 8 + 0] = "b"  # a7
    blocked[1 * 8 + 2] = "b"  # c7
    blocked[2 * 8 + 1] = "b"  # b6 (blocks jump to c5? Wait: a7 jump needs (2, -1) invalid, (2, 3) open? Wait!)
    blocked[2 * 8 + 3] = "b"  # d6 blocks jump b8->d6!
    term2, winner2, reason2 = DraughtsEngine.check_terminal(DraughtsBoard(blocked, turn="A"))
    assert (term2, winner2, reason2) == (True, "B", "no_legal_moves")

    # 3. 40_ply_rule (king-only moves increment halfmove_clock)
    king_end = _blank_cells()
    king_end[3 * 8 + 2] = "A"
    king_end[5 * 8 + 6] = "B"
    kb = DraughtsBoard(king_end, turn="A", halfmove_clock=39, ply=60)
    kb_next, _ = DraughtsEngine.apply_move_notation(kb, "c5-d4")
    assert kb_next.halfmove_clock == 40
    term3, winner3, reason3 = DraughtsEngine.check_terminal(kb_next)
    assert (term3, winner3, reason3) == (True, "draw", "40_ply_rule")

    # 4. threefold_repetition
    rep_board = DraughtsBoard(king_end, turn="A")
    key = rep_board.position_key()
    rep_board.position_counts[key] = 3
    term4, winner4, reason4 = DraughtsEngine.check_terminal(rep_board)
    assert (term4, winner4, reason4) == (True, "draw", "threefold_repetition")

    # 5. max_plies_cap
    cap_board = DraughtsBoard(king_end, turn="A", ply=20)
    term5, winner5, reason5 = DraughtsEngine.check_terminal(cap_board, max_plies=20)
    assert (term5, winner5, reason5) == (True, "draw", "max_plies_cap")


# ---------------------------------------------------------------------------
# 2. StrongEvaluator Oracle & p_draughts Mapping
# ---------------------------------------------------------------------------


def test_strong_evaluator_loss_mapping_and_p_draughts() -> None:
    board = DraughtsEngine.initial_board()
    evaluator = StrongEvaluator(depth=2, eval_scale=2.5, lam=2.5)
    table = evaluator.evaluate_move_table(board)
    assert len(table) == 7

    # Table is deterministic across calls
    table2 = evaluator.evaluate_move_table(board)
    assert [(m.notation, v) for m, v in table] == [(m.notation, v) for m, v in table2]

    best_mv, best_val = max(table, key=lambda item: item[1])
    worst_mv, worst_val = min(table, key=lambda item: item[1])

    ev_best = evaluator.score_chosen_move(
        board, best_mv, DraughtsEngine.apply_move(board, best_mv), match_index=0
    )
    assert ev_best.loss_norm == pytest.approx(0.0, abs=1e-12)
    assert ev_best.p_score == pytest.approx(1.0, abs=1e-12)
    assert p_draughts(draughts_event_to_world_event(ev_best)) == pytest.approx(ev_best.p_score, abs=1e-12)

    ev_worst = evaluator.score_chosen_move(
        board, worst_mv, DraughtsEngine.apply_move(board, worst_mv), match_index=0
    )
    expected_loss = max(0.0, best_val - worst_val) / 2.5
    expected_p = math.exp(-2.5 * expected_loss)
    assert ev_worst.loss_norm == pytest.approx(expected_loss, abs=1e-12)
    assert ev_worst.p_score == pytest.approx(expected_p, abs=1e-12)
    assert p_draughts(draughts_event_to_world_event(ev_worst)) == pytest.approx(ev_worst.p_score, abs=1e-12)

    with pytest.raises(ValueError):
        p_draughts({"meta": {}})
    with pytest.raises(ValueError):
        p_draughts({"meta": {"loss_norm": 0.1, "lambda": -1.0}})


# ---------------------------------------------------------------------------
# 3. Isolated Dual-Evolving Agent A vs Agent B, Scorecards, Constellation & Step Helper
# ---------------------------------------------------------------------------


def test_agent_brain_strict_isolation_and_arena_determinism() -> None:
    brain_a = AgentBrain("A", seed=42)
    brain_b = AgentBrain("B", seed=42)
    assert brain_a.weights is not brain_b.weights
    assert brain_a.memory_entries is not brain_b.memory_entries
    assert brain_a.k_phi_history is not brain_b.k_phi_history
    assert brain_a.weights != brain_b.weights

    # Evolving A does not touch B
    board = DraughtsEngine.initial_board()
    evaluator = StrongEvaluator(depth=2)
    mv_a = brain_a.select_move(board, DraughtsEngine.legal_moves(board), depth=2)
    ev_a = evaluator.score_chosen_move(board, mv_a, DraughtsEngine.apply_move(board, mv_a))
    b_weights_before = dict(brain_b.weights)
    brain_a.evolve_from_own_diagnostics([ev_a], match_index=0, outcome="win")
    assert brain_a.generation == 1
    assert brain_b.generation == 0
    assert brain_b.weights == b_weights_before
    assert len(brain_b.memory_entries) == 0

    # Multi-match arena determinism + telemetry completeness
    rep1 = run_draughts_arena(matches=2, depth=2, max_plies=36, seed=42)
    rep2 = run_draughts_arena(matches=2, depth=2, max_plies=36, seed=42)
    assert isinstance(rep1, DraughtsArenaReport)
    assert rep1.to_dict() == rep2.to_dict()
    assert DraughtsArenaReport.from_dict(rep1.to_dict()).to_dict() == rep1.to_dict()

    assert len(rep1.matches) == 2
    assert len(rep1.agent_a_evolution) == 3
    assert len(rep1.agent_b_evolution) == 3
    assert len(rep1.replay_games) == 2
    assert [snap["generation"] for snap in rep1.agent_a_evolution] == [0, 1, 2]
    assert [snap["generation"] for snap in rep1.agent_b_evolution] == [0, 1, 2]

    # Per-player scorecards across all 6 lenses
    for sc in (rep1.scorecard_a, rep1.scorecard_b):
        assert sc["n_events"] > 0
        assert set(sc["k_phi"].keys()) == set(LENS_ORDER)
        for val in sc["k_phi"].values():
            assert 0.0 <= val <= 1.0
        assert len(sc["coverage_curve"]) == 21

    # Phase & motif slices
    assert set(rep1.phase_slices.keys()) == {"opening", "middlegame", "endgame"}
    assert set(rep1.motif_slices.keys()) == {"tactical", "quiet", "trap"}
    for axis in (rep1.phase_slices, rep1.motif_slices):
        for entry in axis.values():
            assert "n" in entry and "k_phi" in entry and "agent_a" in entry and "agent_b" in entry

    # Commentary & SVG Autonomy Constellation
    assert len(rep1.commentary) >= 2
    constellation = rep1.constellation
    assert constellation["bounds"] == {"width": 1.0, "height": 1.0}
    node_ids = {n["id"] for n in constellation["nodes"]}
    for node in constellation["nodes"]:
        assert 0.0 <= node["x"] <= 1.0
        assert 0.0 <= node["y"] <= 1.0
    for edge in constellation["edges"]:
        assert edge["source"] in node_ids and edge["target"] in node_ids
    for k, v in CONSTITUTIONAL_INVARIANTS.items():
        assert constellation["constitutional"][k] is v


def test_step_human_vs_agent_and_illegal_move_errors() -> None:
    step_res = step_human_vs_agent(None, "b6-a5", agent="B", depth=2, seed=42)
    assert step_res["human_move"]["notation"] == "b6-a5"
    assert step_res["agent_move"] is not None
    assert step_res["board"]["turn"] == "A"
    assert step_res["board"]["ply"] == 2
    assert len(step_res["legal_moves"]) >= 1
    for k, v in CONSTITUTIONAL_INVARIANTS.items():
        assert step_res["constitutional"][k] is v

    with pytest.raises(ValueError):
        step_human_vs_agent(None, "a1-b2", agent="B", depth=2)
    with pytest.raises(ValueError):
        step_human_vs_agent(None, "b6-a5", agent="C", depth=2)
    with pytest.raises(ValueError):
        step_human_vs_agent(None, "b6-a5", agent="B", depth=5)


def test_two_king_threefold_repetition_sequence() -> None:
    """Gate 2 regression: two-king natural play tracks 2nd visit (non-terminal) vs 3rd visit (draw)."""
    cells = _blank_cells()
    cells[0 * 8 + 1] = "A"  # b8
    cells[7 * 8 + 6] = "B"  # g1
    board = DraughtsBoard(cells, turn="A")
    init_key = board.position_key()
    assert board.position_counts[init_key] == 1

    # Complete first round-trip -> 2nd visit to init_key
    for mv_not in ("b8-c7", "g1-f2", "c7-b8", "f2-g1"):
        board, _ = DraughtsEngine.apply_move_notation(board, mv_not)
    assert board.position_key() == init_key
    assert board.position_counts[init_key] == 2
    assert DraughtsEngine.check_terminal(board) == (False, None, None)

    # b8-c7 advances toward 3rd visit; then finish round-trip -> 3rd visit triggers threefold draw
    board, _ = DraughtsEngine.apply_move_notation(board, "b8-c7")
    assert DraughtsEngine.check_terminal(board) == (False, None, None)
    for mv_not in ("g1-f2", "c7-b8", "f2-g1"):
        board, _ = DraughtsEngine.apply_move_notation(board, mv_not)
    assert board.position_key() == init_key
    assert board.position_counts[init_key] == 3
    assert DraughtsEngine.check_terminal(board) == (True, "draw", "threefold_repetition")
