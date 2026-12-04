"""8x8 Draughts engine, alpha-beta StrongEvaluator oracle, and isolated dual-evolving arena."""

from __future__ import annotations

import math
import random
from typing import Any, Mapping, Sequence

from .master_engine import (
    A_tau,
    A_tilde_tau,
    K_phi,
    a_tilde_tau_scores,
    coverage_curve,
    k_phi_scores,
)
from .types import (
    LENS_ORDER,
    AgentEvolutionState,
    DraughtsArenaReport,
    DraughtsEvent,
    DraughtsMove,
    Event,
    constitutional_metadata,
)

DEFAULT_EVAL_SCALE: float = 2.5
DEFAULT_LAMBDA: float = 2.5

DARK_SQUARES: tuple[tuple[int, int], ...] = tuple(
    (r, c) for r in range(8) for c in range(8) if (r + c) % 2 == 1
)
_DARK_INDEX: dict[tuple[int, int], int] = {sq: idx for idx, sq in enumerate(DARK_SQUARES)}

_MAN_CHARS: dict[str, str] = {"A": "a", "B": "b"}
_KING_CHARS: dict[str, str] = {"A": "A", "B": "B"}
_OPP_PLAYER: dict[str, str] = {"A": "B", "B": "A"}
_VALID_CELLS: frozenset[str] = frozenset({".", "a", "A", "b", "B"})

_FORWARD_DR: dict[str, int] = {"A": 1, "B": -1}
_BACK_RANK: dict[str, int] = {"A": 7, "B": 0}
_HOME_RANK: dict[str, int] = {"A": 0, "B": 7}

_ALL_DIAG_DIRS: tuple[tuple[int, int], ...] = ((-1, -1), (-1, 1), (1, -1), (1, 1))
_FWD_DIAG_DIRS: dict[str, tuple[tuple[int, int], ...]] = {
    "A": ((1, -1), (1, 1)),
    "B": ((-1, -1), (-1, 1)),
}


def sq_to_algebraic(sq: tuple[int, int]) -> str:
    """Convert (row, col) coordinates on an 8x8 board into algebraic notation (e.g. 'b6')."""
    r, c = int(sq[0]), int(sq[1])
    if not (0 <= r < 8 and 0 <= c < 8):
        raise ValueError(f"Square out of bounds: {sq!r}")
    return f"{'abcdefgh'[c]}{8 - r}"


def algebraic_to_sq(text: str) -> tuple[int, int]:
    """Parse algebraic square notation (e.g. 'b6') into (row, col)."""
    clean = str(text).strip().lower()
    if len(clean) != 2 or clean[0] not in "abcdefgh" or clean[1] not in "12345678":
        raise ValueError(f"Invalid square notation: {text!r}")
    c = "abcdefgh".index(clean[0])
    r = 8 - int(clean[1])
    if (r + c) % 2 != 1:
        raise ValueError(f"Square {text!r} is not a playable dark square")
    return (r, c)


def _piece_owner(cell: str) -> str | None:
    if cell in ("a", "A"):
        return "A"
    if cell in ("b", "B"):
        return "B"
    return None


def _is_king(cell: str) -> bool:
    return cell in ("A", "B")


def p_draughts(event: Event, *, lam: float = DEFAULT_LAMBDA) -> float:
    """Canonical World 1 scorer p_draughts(x) = clip01(exp(-lam * max(0, loss_norm)))."""
    meta = event.get("meta") if isinstance(event, Mapping) else None
    if isinstance(meta, Mapping) and "loss_norm" in meta:
        loss_norm = float(meta["loss_norm"])
        eff_lam = float(meta.get("lambda", lam))
    elif isinstance(event, Mapping) and "loss_norm" in event:
        loss_norm = float(event["loss_norm"])
        eff_lam = float(event.get("lambda", lam))
    else:
        raise ValueError("Draughts event must carry loss_norm in meta or top-level mapping")
    if not math.isfinite(loss_norm) or not math.isfinite(eff_lam) or eff_lam < 0.0:
        raise ValueError(f"Invalid loss_norm={loss_norm!r} or lambda={eff_lam!r}")
    score = math.exp(-eff_lam * max(0.0, loss_norm))
    return max(0.0, min(1.0, score))


class DraughtsBoard:
    """Immutable-friendly 8x8 Draughts board state on the 32 dark squares."""

    def __init__(
        self,
        cells: list[str] | None = None,
        *,
        turn: str = "A",
        halfmove_clock: int = 0,
        ply: int = 0,
        position_counts: Mapping[str, int] | None = None,
    ) -> None:
        if turn not in ("A", "B"):
            raise ValueError(f"turn must be 'A' or 'B', got {turn!r}")
        if isinstance(halfmove_clock, bool) or halfmove_clock < 0:
            raise ValueError(f"halfmove_clock must be >= 0, got {halfmove_clock!r}")
        if isinstance(ply, bool) or ply < 0:
            raise ValueError(f"ply must be >= 0, got {ply!r}")

        if cells is None:
            buf = ["."] * 64
            for r in range(3):
                for c in range(8):
                    if (r + c) % 2 == 1:
                        buf[r * 8 + c] = "a"
            for r in range(5, 8):
                for c in range(8):
                    if (r + c) % 2 == 1:
                        buf[r * 8 + c] = "b"
            self.cells = buf
        else:
            if len(cells) != 64:
                raise ValueError(f"cells must have length 64, got {len(cells)}")
            for idx, ch in enumerate(cells):
                if ch not in _VALID_CELLS:
                    raise ValueError(f"Invalid cell {ch!r} at index {idx}")
                r, c = divmod(idx, 8)
                if (r + c) % 2 == 0 and ch != ".":
                    raise ValueError(f"Piece {ch!r} placed on light square ({r}, {c})")
            self.cells = list(cells)

        self.turn: str = turn
        self.halfmove_clock: int = int(halfmove_clock)
        self.ply: int = int(ply)
        if position_counts is None:
            key = self.position_key()
            self.position_counts: dict[str, int] = {key: 1}
        else:
            self.position_counts = {str(k): int(v) for k, v in position_counts.items()}

    def clone(self) -> DraughtsBoard:
        return DraughtsBoard(
            cells=list(self.cells),
            turn=self.turn,
            halfmove_clock=self.halfmove_clock,
            ply=self.ply,
            position_counts=dict(self.position_counts),
        )

    def get(self, r: int, c: int) -> str:
        return self.cells[r * 8 + c]

    def piece_counts(self) -> dict[str, int]:
        a_men = 0
        a_kings = 0
        b_men = 0
        b_kings = 0
        for r, c in DARK_SQUARES:
            ch = self.cells[r * 8 + c]
            if ch == "a":
                a_men += 1
            elif ch == "A":
                a_kings += 1
            elif ch == "b":
                b_men += 1
            elif ch == "B":
                b_kings += 1
        return {
            "a_men": a_men,
            "a_kings": a_kings,
            "a_total": a_men + a_kings,
            "b_men": b_men,
            "b_kings": b_kings,
            "b_total": b_men + b_kings,
            "total": a_men + a_kings + b_men + b_kings,
        }

    def position_key(self) -> str:
        """Compact 32-square + turn key for repetition detection and pos_before/pos_after."""
        dark_str = "".join(self.cells[r * 8 + c] for r, c in DARK_SQUARES)
        return f"{dark_str}:{self.turn}"

    def to_compact(self) -> str:
        """Full compact serialization string including clock and ply."""
        dark_str = "".join(self.cells[r * 8 + c] for r, c in DARK_SQUARES)
        return f"{dark_str}:{self.turn}:{self.halfmove_clock}:{self.ply}"

    @classmethod
    def from_compact(cls, text: str) -> DraughtsBoard:
        """Deserialize from compact string ('<32chars>:<turn>[:clock[:ply]]')."""
        parts = str(text).strip().split(":")
        if len(parts) < 2 or len(parts) > 4:
            raise ValueError(f"Invalid compact draughts string: {text!r}")
        dark_str = parts[0]
        if len(dark_str) != 32:
            raise ValueError(f"Expected 32 dark-square characters, got {len(dark_str)}")
        turn = parts[1]
        halfmove_clock = int(parts[2]) if len(parts) >= 3 else 0
        ply = int(parts[3]) if len(parts) >= 4 else 0
        cells = ["."] * 64
        for (r, c), ch in zip(DARK_SQUARES, dark_str):
            if ch not in _VALID_CELLS:
                raise ValueError(f"Invalid square symbol {ch!r} in compact board")
            cells[r * 8 + c] = ch
        return cls(cells, turn=turn, halfmove_clock=halfmove_clock, ply=ply)

    def to_grid(self) -> list[list[str]]:
        """Serialize as an 8x8 nested list of single-character piece symbols."""
        return [self.cells[r * 8 : (r + 1) * 8] for r in range(8)]

    @classmethod
    def from_grid(
        cls,
        grid: Sequence[Sequence[str]],
        *,
        turn: str = "A",
        halfmove_clock: int = 0,
        ply: int = 0,
        position_counts: Mapping[str, int] | None = None,
    ) -> DraughtsBoard:
        """Deserialize from an 8x8 grid of strings (or 8 strings of length 8)."""
        if len(grid) != 8:
            raise ValueError(f"grid must have 8 rows, got {len(grid)}")
        cells: list[str] = []
        for r_idx, row in enumerate(grid):
            if isinstance(row, str):
                row_items = list(row)
            else:
                row_items = list(row)
            if len(row_items) != 8:
                raise ValueError(f"grid row {r_idx} must have length 8, got {len(row_items)}")
            for ch in row_items:
                s = str(ch)
                if s not in _VALID_CELLS:
                    raise ValueError(f"Invalid piece symbol {s!r} in row {r_idx}")
                cells.append(s)
        return cls(
            cells,
            turn=turn,
            halfmove_clock=halfmove_clock,
            ply=ply,
            position_counts=position_counts,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "grid": self.to_grid(),
            "compact": self.to_compact(),
            "position_key": self.position_key(),
            "turn": self.turn,
            "halfmove_clock": self.halfmove_clock,
            "ply": self.ply,
            "position_counts": dict(self.position_counts),
            "piece_counts": self.piece_counts(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> DraughtsBoard:
        if "grid" in data:
            return cls.from_grid(
                data["grid"],
                turn=str(data.get("turn", "A")),
                halfmove_clock=int(data.get("halfmove_clock", 0)),
                ply=int(data.get("ply", 0)),
                position_counts=data.get("position_counts"),
            )
        if "compact" in data:
            board = cls.from_compact(str(data["compact"]))
            if "position_counts" in data and isinstance(data["position_counts"], Mapping):
                board.position_counts = {
                    str(k): int(v) for k, v in data["position_counts"].items()
                }
            return board
        raise ValueError("Board mapping must provide 'grid' or 'compact'")


def _generate_captures_from(
    cells: list[str],
    player: str,
    r: int,
    c: int,
    is_king: bool,
    captured: frozenset[tuple[int, int]],
    path: tuple[tuple[int, int], ...],
    captures: tuple[tuple[int, int], ...],
    out_moves: list[DraughtsMove],
) -> None:
    """Recursively enumerate maximal multi-jump capture chains from (r, c)."""
    opp = _OPP_PLAYER[player]
    dirs = _ALL_DIAG_DIRS if is_king else _FWD_DIAG_DIRS[player]
    back_rank = _BACK_RANK[player]
    extended = False

    for dr, dc in dirs:
        mr, mc = r + dr, c + dc
        lr, lc = r + 2 * dr, c + 2 * dc
        if not (0 <= lr < 8 and 0 <= lc < 8):
            continue
        if (mr, mc) in captured:
            continue
        mid_cell = cells[mr * 8 + mc]
        if _piece_owner(mid_cell) != opp:
            continue
        if cells[lr * 8 + lc] != ".":
            continue

        extended = True
        new_captured = captured | {(mr, mc)}
        new_path = path + ((lr, lc),)
        new_captures = captures + ((mr, mc),)

        # Move piece on temporary array without clearing jumped square so jumped
        # pieces remain blocked until turn completion (standard English draughts).
        orig_cur = cells[r * 8 + c]
        cells[r * 8 + c] = "."
        reached_back_as_man = (not is_king) and (lr == back_rank)
        cells[lr * 8 + lc] = _KING_CHARS[player] if reached_back_as_man else orig_cur

        if reached_back_as_man:
            # Man reaching back rank promotes to King and ends the turn immediately.
            notation = "x".join(sq_to_algebraic(sq) for sq in new_path)
            out_moves.append(
                DraughtsMove(
                    from_sq=new_path[0],
                    to_sq=new_path[-1],
                    captures=new_captures,
                    path=new_path,
                    promotes=True,
                    notation=notation,
                )
            )
        else:
            _generate_captures_from(
                cells,
                player,
                lr,
                lc,
                is_king,
                new_captured,
                new_path,
                new_captures,
                out_moves,
            )

        cells[lr * 8 + lc] = "."
        cells[r * 8 + c] = orig_cur

    if not extended and captures:
        notation = "x".join(sq_to_algebraic(sq) for sq in path)
        out_moves.append(
            DraughtsMove(
                from_sq=path[0],
                to_sq=path[-1],
                captures=captures,
                path=path,
                promotes=False,
                notation=notation,
            )
        )


def _generate_legal_moves_raw(cells: list[str], player: str) -> list[DraughtsMove]:
    """Generate deterministic legal moves for `player` with forced-capture enforcement."""
    capture_moves: list[DraughtsMove] = []
    for r, c in DARK_SQUARES:
        ch = cells[r * 8 + c]
        if _piece_owner(ch) != player:
            continue
        _generate_captures_from(
            cells,
            player,
            r,
            c,
            _is_king(ch),
            frozenset(),
            ((r, c),),
            (),
            capture_moves,
        )

    if capture_moves:
        capture_moves.sort(
            key=lambda m: (-len(m.captures), -int(m.promotes), m.from_sq, m.to_sq, m.path)
        )
        return capture_moves

    quiet_moves: list[DraughtsMove] = []
    back_rank = _BACK_RANK[player]
    for r, c in DARK_SQUARES:
        ch = cells[r * 8 + c]
        if _piece_owner(ch) != player:
            continue
        king = _is_king(ch)
        dirs = _ALL_DIAG_DIRS if king else _FWD_DIAG_DIRS[player]
        for dr, dc in dirs:
            nr, nc = r + dr, c + dc
            if 0 <= nr < 8 and 0 <= nc < 8 and cells[nr * 8 + nc] == ".":
                promotes = (not king) and (nr == back_rank)
                path = ((r, c), (nr, nc))
                notation = f"{sq_to_algebraic((r, c))}-{sq_to_algebraic((nr, nc))}"
                quiet_moves.append(
                    DraughtsMove(
                        from_sq=(r, c),
                        to_sq=(nr, nc),
                        captures=(),
                        path=path,
                        promotes=promotes,
                        notation=notation,
                    )
                )

    quiet_moves.sort(key=lambda m: (-int(m.promotes), m.from_sq, m.to_sq))
    return quiet_moves


def _apply_move_raw(cells: list[str], move: DraughtsMove, player: str) -> tuple[list[str], bool]:
    """Apply `move` to a copy of `cells`, returning (new_cells, was_man_move)."""
    out = list(cells)
    fr, fc = move.from_sq
    tr, tc = move.to_sq
    moving_piece = out[fr * 8 + fc]
    was_man = not _is_king(moving_piece)
    out[fr * 8 + fc] = "."
    for cr, cc in move.captures:
        out[cr * 8 + cc] = "."
    if move.promotes or (was_man and tr == _BACK_RANK[player]):
        out[tr * 8 + tc] = _KING_CHARS[player]
    else:
        out[tr * 8 + tc] = moving_piece
    return out, was_man


class DraughtsEngine:
    """Stateless-method 8x8 Draughts rules engine (forced captures, multi-jumps, win/draw)."""

    @staticmethod
    def initial_board() -> DraughtsBoard:
        return DraughtsBoard()

    @staticmethod
    def legal_moves(board: DraughtsBoard) -> list[DraughtsMove]:
        return _generate_legal_moves_raw(board.cells, board.turn)

    @staticmethod
    def apply_move(board: DraughtsBoard, move: DraughtsMove) -> DraughtsBoard:
        legal = _generate_legal_moves_raw(board.cells, board.turn)
        matched = None
        for cand in legal:
            if cand.path == move.path and cand.captures == move.captures:
                matched = cand
                break
        if matched is None:
            raise ValueError(f"Illegal draughts move {move.notation!r} for player {board.turn}")

        new_cells, was_man = _apply_move_raw(board.cells, matched, board.turn)
        next_turn = _OPP_PLAYER[board.turn]
        new_clock = 0 if (matched.captures or was_man) else (board.halfmove_clock + 1)
        new_counts = dict(board.position_counts)
        next_board = DraughtsBoard(
            new_cells,
            turn=next_turn,
            halfmove_clock=new_clock,
            ply=board.ply + 1,
            position_counts=new_counts,
        )
        key = next_board.position_key()
        next_board.position_counts[key] = next_board.position_counts.get(key, 0) + 1
        return next_board

    @staticmethod
    def find_move_by_notation(board: DraughtsBoard, notation: str) -> DraughtsMove:
        clean = str(notation).strip().lower()
        for suffix in ("=k", "+"):
            if clean.endswith(suffix):
                clean = clean[: -len(suffix)]
        clean = clean.replace("->", "-")
        legal = _generate_legal_moves_raw(board.cells, board.turn)
        for mv in legal:
            if mv.notation.lower() == clean:
                return mv
        # Allow "from-to" or "fromxto" shorthand only if unique
        tokens = clean.replace("x", "-").split("-")
        if len(tokens) == 2:
            try:
                sq_a = algebraic_to_sq(tokens[0])
                sq_b = algebraic_to_sq(tokens[1])
            except ValueError:
                sq_a = (-1, -1)
                sq_b = (-1, -1)
            matches = [mv for mv in legal if mv.from_sq == sq_a and mv.to_sq == sq_b]
            if len(matches) == 1:
                return matches[0]
        raise ValueError(f"Illegal or unrecognized move notation {notation!r} for turn {board.turn}")

    @staticmethod
    def apply_move_notation(board: DraughtsBoard, notation: str) -> tuple[DraughtsBoard, DraughtsMove]:
        mv = DraughtsEngine.find_move_by_notation(board, notation)
        return DraughtsEngine.apply_move(board, mv), mv

    @staticmethod
    def check_terminal(
        board: DraughtsBoard,
        *,
        legal_moves: Sequence[DraughtsMove] | None = None,
        max_plies: int = 160,
    ) -> tuple[bool, str | None, str | None]:
        """Return (is_terminal, winner ['A'|'B'|'draw'|None], reason)."""
        counts = board.piece_counts()
        active = board.turn
        opp = _OPP_PLAYER[active]
        if counts["a_total"] == 0:
            return True, "B", "no_pieces"
        if counts["b_total"] == 0:
            return True, "A", "no_pieces"

        moves = list(legal_moves) if legal_moves is not None else _generate_legal_moves_raw(board.cells, active)
        if not moves:
            return True, opp, "no_legal_moves"

        if board.halfmove_clock >= 40:
            return True, "draw", "40_ply_rule"

        key = board.position_key()
        if board.position_counts.get(key, 0) >= 3:
            return True, "draw", "threefold_repetition"

        if board.ply >= max_plies:
            return True, "draw", "max_plies_cap"

        return False, None, None


# ---------------------------------------------------------------------------
# Fast Heuristic Evaluation + Alpha-Beta Search
# ---------------------------------------------------------------------------

ORACLE_WEIGHTS: dict[str, float] = {
    "man_w": 1.0,
    "king_w": 1.85,
    "advancement_w": 0.08,
    "center_w": 0.14,
    "back_rank_w": 0.14,
    "safety_w": 0.07,
    "mobility_w": 0.03,
    "tactical_bonus": 0.06,
    "trap_aversion": 0.08,
}


def _static_eval_cells(
    cells: list[str],
    perspective: str,
    weights: Mapping[str, float],
) -> float:
    """Fast deterministic O(32) static evaluation from `perspective`'s point of view."""
    man_w = float(weights.get("man_w", 1.0))
    king_w = float(weights.get("king_w", 1.85))
    adv_w = float(weights.get("advancement_w", 0.08))
    center_w = float(weights.get("center_w", 0.14))
    back_w = float(weights.get("back_rank_w", 0.14))
    safety_w = float(weights.get("safety_w", 0.07))
    mob_w = float(weights.get("mobility_w", 0.03))
    trap_av = float(weights.get("trap_aversion", 0.08))

    score_a = 0.0
    score_b = 0.0

    for r, c in DARK_SQUARES:
        ch = cells[r * 8 + c]
        if ch == ".":
            continue
        owner = "A" if ch in ("a", "A") else "B"
        king = ch in ("A", "B")
        val = king_w if king else man_w

        if not king:
            progress = r if owner == "A" else (7 - r)
            val += adv_w * (progress / 6.0)
            if r == _HOME_RANK[owner]:
                val += back_w

        # Center control
        if 2 <= r <= 5 and 2 <= c <= 5:
            val += center_w * (1.25 if (3 <= r <= 4 and 3 <= c <= 4) else 0.85)
        elif c in (0, 7):
            # Rim squares are safer from being jumped but restrict mobility slightly
            val += 0.25 * safety_w

        # Diagonal backing & immediate tactical vulnerability
        opp = "B" if owner == "A" else "A"
        back_dr = -1 if owner == "A" else 1
        supported = False
        exposed = False
        fwd_open = 0

        for dc in (-1, 1):
            sr, sc = r + back_dr, c + dc
            if not (0 <= sr < 8 and 0 <= sc < 8):
                supported = True
            else:
                neighbor = cells[sr * 8 + sc]
                if _piece_owner(neighbor) == owner:
                    supported = True

            # Check if an adjacent opponent can jump this square
            for jdr, jdc in _ALL_DIAG_DIRS:
                ar, ac = r + jdr, c + jdc
                br, bc = r - jdr, c - jdc
                if 0 <= ar < 8 and 0 <= ac < 8 and 0 <= br < 8 and 0 <= bc < 8:
                    attacker = cells[ar * 8 + ac]
                    if _piece_owner(attacker) == opp and cells[br * 8 + bc] == ".":
                        # Check attacker can jump in direction (-jdr, -jdc)
                        if _is_king(attacker) or (-jdr == _FORWARD_DR[opp]):
                            exposed = True

            # Local step mobility proxy
            dirs = _ALL_DIAG_DIRS if king else _FWD_DIAG_DIRS[owner]
            for mdr, mdc in dirs:
                nr, nc = r + mdr, c + mdc
                if 0 <= nr < 8 and 0 <= nc < 8 and cells[nr * 8 + nc] == ".":
                    fwd_open += 1

        if supported:
            val += safety_w
        if exposed:
            val -= trap_av * (1.5 if king else 1.0)
        val += mob_w * min(4, fwd_open) * 0.25

        if owner == "A":
            score_a += val
        else:
            score_b += val

    return (score_a - score_b) if perspective == "A" else (score_b - score_a)


def _negamax(
    cells: list[str],
    turn: str,
    depth: int,
    alpha: float,
    beta: float,
    weights: Mapping[str, float],
    ply_offset: int = 0,
) -> float:
    moves = _generate_legal_moves_raw(cells, turn)
    if not moves:
        # Side to move has no legal moves (or no pieces) -> loses
        return -100.0 + float(ply_offset)
    if depth <= 0:
        return _static_eval_cells(cells, turn, weights)

    opp = _OPP_PLAYER[turn]
    best = -1e9
    for mv in moves:
        next_cells, _ = _apply_move_raw(cells, mv, turn)
        val = -_negamax(next_cells, opp, depth - 1, -beta, -alpha, weights, ply_offset + 1)
        if val > best:
            best = val
        if val > alpha:
            alpha = val
        if alpha >= beta:
            break
    return best


def _classify_phase(board: DraughtsBoard) -> str:
    counts = board.piece_counts()
    total = counts["total"]
    kings = counts["a_kings"] + counts["b_kings"]
    if board.ply < 14 and total >= 18 and kings == 0:
        return "opening"
    if total <= 10 or kings >= 3 or board.ply >= 50:
        return "endgame"
    return "middlegame"


def _classify_motif(
    board_after: DraughtsBoard,
    move: DraughtsMove,
    *,
    best_eval: float,
    chosen_eval: float,
    second_eval: float | None,
    worst_eval: float,
    loss_norm: float,
) -> str:
    if move.captures or move.promotes:
        return "tactical"
    if second_eval is not None and (best_eval - second_eval) >= 0.40:
        return "tactical"

    # Check if opponent has an immediate forced capture or a sharp trap margin exists
    opp_moves_after = _generate_legal_moves_raw(board_after.cells, board_after.turn)
    opp_has_capture = any(bool(m.captures) for m in opp_moves_after)
    near_miss_gap = (best_eval - second_eval) if second_eval is not None else 0.0
    if opp_has_capture or loss_norm >= 0.14 or near_miss_gap >= 0.18:
        return "trap"
    return "quiet"


class StrongEvaluator:
    """Deterministic alpha-beta oracle mapping move loss to p_draughts(x) = exp(-lam * loss_norm)."""

    def __init__(
        self,
        *,
        depth: int = 3,
        eval_scale: float = DEFAULT_EVAL_SCALE,
        lam: float = DEFAULT_LAMBDA,
    ) -> None:
        if isinstance(depth, bool) or int(depth) < 1:
            raise ValueError(f"depth must be >= 1, got {depth!r}")
        if eval_scale <= 0.0 or not math.isfinite(eval_scale):
            raise ValueError(f"eval_scale must be > 0, got {eval_scale!r}")
        if lam < 0.0 or not math.isfinite(lam):
            raise ValueError(f"lam must be >= 0, got {lam!r}")
        self.depth = int(depth)
        self.eval_scale = float(eval_scale)
        self.lam = float(lam)

    def evaluate_move_table(
        self,
        board: DraughtsBoard,
        *,
        depth: int | None = None,
    ) -> list[tuple[DraughtsMove, float]]:
        """Evaluate every legal move from active player's perspective via alpha-beta."""
        d = self.depth if depth is None else int(depth)
        if d < 1:
            raise ValueError(f"depth must be >= 1, got {d!r}")
        legal = _generate_legal_moves_raw(board.cells, board.turn)
        if not legal:
            return []
        opp = _OPP_PLAYER[board.turn]
        table: list[tuple[DraughtsMove, float]] = []
        for mv in legal:
            next_cells, _ = _apply_move_raw(board.cells, mv, board.turn)
            val = -_negamax(next_cells, opp, d - 1, -1e9, 1e9, ORACLE_WEIGHTS, 1)
            table.append((mv, float(val)))
        return table

    def score_chosen_move(
        self,
        board: DraughtsBoard,
        chosen_move: DraughtsMove,
        board_after: DraughtsBoard,
        *,
        match_index: int = 0,
        depth: int | None = None,
    ) -> DraughtsEvent:
        """Compute oracle loss_norm, p_score, phase, and motif for `chosen_move`."""
        table = self.evaluate_move_table(board, depth=depth)
        if not table:
            raise ValueError("Cannot score move on terminal board with no legal moves")

        evals_sorted = sorted((val for _, val in table), reverse=True)
        best_eval = evals_sorted[0]
        second_eval = evals_sorted[1] if len(evals_sorted) >= 2 else None
        worst_eval = evals_sorted[-1]

        chosen_eval: float | None = None
        for mv, val in table:
            if mv.path == chosen_move.path and mv.captures == chosen_move.captures:
                chosen_eval = val
                break
        if chosen_eval is None:
            raise ValueError(f"Chosen move {chosen_move.notation!r} not in legal move table")

        raw_loss = max(0.0, best_eval - chosen_eval)
        loss_norm = raw_loss / self.eval_scale
        p_score = max(0.0, min(1.0, math.exp(-self.lam * loss_norm)))

        phase = _classify_phase(board)
        motif = _classify_motif(
            board_after,
            chosen_move,
            best_eval=best_eval,
            chosen_eval=chosen_eval,
            second_eval=second_eval,
            worst_eval=worst_eval,
            loss_norm=loss_norm,
        )

        event_id = f"m{match_index}_p{board.ply}_{board.turn}_{chosen_move.notation}"
        meta: dict[str, Any] = {
            "world": "draughts",
            "match_index": int(match_index),
            "ply": int(board.ply),
            "player": board.turn,
            "phase": phase,
            "motif": motif,
            "loss_norm": float(loss_norm),
            "raw_eval_loss": float(raw_loss),
            "lambda": float(self.lam),
            "eval_scale": float(self.eval_scale),
            "best_eval": float(best_eval),
            "chosen_eval": float(chosen_eval),
            "captures_count": len(chosen_move.captures),
            "promotes": bool(chosen_move.promotes),
            "legal_options": len(table),
        }
        return DraughtsEvent(
            event_id=event_id,
            match_index=int(match_index),
            ply=int(board.ply),
            player=board.turn,
            phase=phase,
            motif=motif,
            pos_before=board.position_key(),
            move=chosen_move.notation,
            pos_after=board_after.position_key(),
            best_eval=float(best_eval),
            chosen_eval=float(chosen_eval),
            loss_norm=float(loss_norm),
            p_score=float(p_score),
            meta=meta,
        )


def draughts_event_to_world_event(ev: DraughtsEvent) -> Event:
    """Convert a DraughtsEvent into a Master-engine Event dict compatible with p_draughts."""
    return {
        "world": "draughts",
        "event_id": ev.event_id,
        "match_index": ev.match_index,
        "ply": ev.ply,
        "player": ev.player,
        "phase": ev.phase,
        "motif": ev.motif,
        "pos_before": ev.pos_before,
        "move": ev.move,
        "pos_after": ev.pos_after,
        "best_eval": ev.best_eval,
        "chosen_eval": ev.chosen_eval,
        "p_score": ev.p_score,
        "meta": dict(ev.meta),
    }


# ---------------------------------------------------------------------------
# Strictly Isolated Dual-Evolving Agent Brain
# ---------------------------------------------------------------------------


def _default_weights_for_agent(agent_id: str) -> dict[str, float]:
    if agent_id == "A":
        # Bold / Tactical Brain
        return {
            "man_w": 1.00,
            "king_w": 1.95,
            "advancement_w": 0.16,
            "center_w": 0.22,
            "back_rank_w": 0.08,
            "safety_w": 0.05,
            "mobility_w": 0.08,
            "tactical_bonus": 0.16,
            "trap_aversion": 0.05,
            "exploration_noise": 0.09,
        }
    if agent_id == "B":
        # Cautious / Trap-Avoidance Brain
        return {
            "man_w": 1.00,
            "king_w": 1.80,
            "advancement_w": 0.07,
            "center_w": 0.12,
            "back_rank_w": 0.22,
            "safety_w": 0.16,
            "mobility_w": 0.04,
            "tactical_bonus": 0.05,
            "trap_aversion": 0.20,
            "exploration_noise": 0.07,
        }
    raise ValueError(f"agent_id must be 'A' or 'B', got {agent_id!r}")


def _default_style_label(agent_id: str) -> str:
    return "Bold Tactical Brain" if agent_id == "A" else "Cautious Trap-Avoidance Brain"


class AgentBrain:
    """Isolated evolving Draughts agent owning private weights, memory, and PRNG."""

    def __init__(self, agent_id: str, *, seed: int = 42) -> None:
        if agent_id not in ("A", "B"):
            raise ValueError(f"agent_id must be 'A' or 'B', got {agent_id!r}")
        self.agent_id: str = agent_id
        self.style_label: str = _default_style_label(agent_id)
        self.generation: int = 0
        # Fresh private dictionary and lists (never shared across agents)
        self.weights: dict[str, float] = dict(_default_weights_for_agent(agent_id))
        self.memory_entries: list[dict[str, Any]] = []
        self.k_phi_history: list[dict[str, float]] = []
        private_seed = (int(seed) * 1009 + 17) if agent_id == "A" else (int(seed) * 2027 + 31)
        self._rng = random.Random(private_seed)

    def snapshot(self) -> AgentEvolutionState:
        return AgentEvolutionState(
            agent_id=self.agent_id,
            generation=self.generation,
            style_label=self.style_label,
            weights={k: round(float(v), 6) for k, v in self.weights.items()},
            memory_entries=[dict(m) for m in self.memory_entries],
            k_phi_history=[{k: float(v) for k, v in h.items()} for h in self.k_phi_history],
        )

    def select_move(
        self,
        board: DraughtsBoard,
        legal_moves: Sequence[DraughtsMove],
        *,
        depth: int = 3,
    ) -> DraughtsMove:
        """Select a move using ONLY the board position and this agent's private weights/memory."""
        if not legal_moves:
            raise ValueError("Cannot select move from empty legal_moves")
        if len(legal_moves) == 1:
            return legal_moves[0]

        search_depth = max(1, min(int(depth), 2))
        opp = _OPP_PLAYER[board.turn]
        tact_bonus = float(self.weights["tactical_bonus"])
        trap_av = float(self.weights["trap_aversion"])
        noise_scale = float(self.weights["exploration_noise"])

        # Memory-guided caution factor derived solely from own past games
        recent_trap_avg = 1.0
        trap_samples = [
            float(m["trap_mean_p"])
            for m in self.memory_entries[-3:]
            if m.get("trap_mean_p") is not None
        ]
        if trap_samples:
            recent_trap_avg = sum(trap_samples) / len(trap_samples)

        scored: list[tuple[float, int, DraughtsMove]] = []
        for idx, mv in enumerate(legal_moves):
            next_cells, _ = _apply_move_raw(board.cells, mv, board.turn)
            val = -_negamax(
                next_cells,
                opp,
                search_depth - 1,
                -1e9,
                1e9,
                self.weights,
                1,
            )
            if mv.captures:
                val += tact_bonus * len(mv.captures)
            if mv.promotes:
                val += 0.25 * tact_bonus + 0.15

            # Check immediate opponent capture exposure on next ply (trap avoidance)
            opp_moves = _generate_legal_moves_raw(next_cells, opp)
            if any(m.captures for m in opp_moves):
                trap_penalty = trap_av * (1.25 - 0.5 * recent_trap_avg)
                val -= trap_penalty

            # Discourage pointless repetition loops using only public board history
            next_dark = "".join(next_cells[r * 8 + c] for r, c in DARK_SQUARES)
            next_key = f"{next_dark}:{opp}"
            seen_count = board.position_counts.get(next_key, 0)
            if seen_count > 0:
                val -= 0.18 * seen_count

            # Deterministic small private exploration jitter (kept subtle so strong play holds)
            jitter = self._rng.uniform(-noise_scale, noise_scale)
            scored.append((val + jitter, -idx, mv))

        scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
        return scored[0][2]

    def evolve_from_own_diagnostics(
        self,
        own_events: Sequence[DraughtsEvent],
        *,
        match_index: int,
        outcome: str,
    ) -> AgentEvolutionState:
        """Update ONLY this agent's private weights and memory from its own post-match events."""
        if not own_events:
            self.generation += 1
            return self.snapshot()

        world_events = [draughts_event_to_world_event(ev) for ev in own_events]
        k_phi_map: dict[str, float] = {
            lens_name: round(K_phi(world_events, p_draughts, lens_name, normalized=True), 6)
            for lens_name in LENS_ORDER
        }
        a_tilde_80 = round(A_tilde_tau(world_events, p_draughts, 0.80), 6)
        mean_p = round(sum(ev.p_score for ev in own_events) / len(own_events), 6)

        trap_scores = [ev.p_score for ev in own_events if ev.motif == "trap"]
        tactical_scores = [ev.p_score for ev in own_events if ev.motif == "tactical"]
        endgame_scores = [ev.p_score for ev in own_events if ev.phase == "endgame"]

        trap_mean = (sum(trap_scores) / len(trap_scores)) if trap_scores else None
        tact_mean = (sum(tactical_scores) / len(tactical_scores)) if tactical_scores else None
        endgame_mean = (sum(endgame_scores) / len(endgame_scores)) if endgame_scores else None

        # Isolated self-adaptation rule based strictly on own K_phi and motif diagnostics
        k_lux = k_phi_map["luxury"]
        k_ultra = k_phi_map["ultra_premium"]
        k_dis = k_phi_map["disappointment_bump"]

        if trap_mean is not None and trap_mean < 0.78:
            self.weights["trap_aversion"] = min(0.45, self.weights["trap_aversion"] + 0.04)
            self.weights["safety_w"] = min(0.32, self.weights["safety_w"] + 0.02)
        elif self.agent_id == "A" and k_lux >= 0.75:
            self.weights["advancement_w"] = min(0.30, self.weights["advancement_w"] + 0.02)

        if tact_mean is not None and tact_mean < 0.75:
            self.weights["tactical_bonus"] = min(0.35, self.weights["tactical_bonus"] + 0.03)
            self.weights["center_w"] = min(0.35, self.weights["center_w"] + 0.02)

        if endgame_mean is not None and endgame_mean < 0.75:
            self.weights["king_w"] = min(2.30, self.weights["king_w"] + 0.06)

        if k_dis < 0.72:
            self.weights["back_rank_w"] = min(0.35, self.weights["back_rank_w"] + 0.02)

        # Anneal exploration as ultra_premium mastery grows
        if k_ultra >= 0.65:
            self.weights["exploration_noise"] = max(0.015, self.weights["exploration_noise"] * 0.72)
        else:
            self.weights["exploration_noise"] = max(0.02, self.weights["exploration_noise"] * 0.85)

        if outcome == "loss":
            self.weights["safety_w"] = min(0.35, self.weights["safety_w"] + 0.025)
            self.weights["center_w"] = min(0.35, self.weights["center_w"] + 0.015)

        self.memory_entries.append(
            {
                "match_index": int(match_index),
                "outcome": outcome,
                "n_moves": len(own_events),
                "mean_p": mean_p,
                "k_lux": k_lux,
                "k_ultra": k_ultra,
                "a_tilde_080": a_tilde_80,
                "trap_mean_p": round(trap_mean, 6) if trap_mean is not None else None,
                "tactical_mean_p": round(tact_mean, 6) if tact_mean is not None else None,
                "endgame_mean_p": round(endgame_mean, 6) if endgame_mean is not None else None,
            }
        )
        self.k_phi_history.append(k_phi_map)
        self.generation += 1
        return self.snapshot()


# ---------------------------------------------------------------------------
# Scorecard, Slice, Commentary, & Constellation Helpers
# ---------------------------------------------------------------------------


def _build_player_scorecard(
    agent_id: str,
    style_label: str,
    events: Sequence[DraughtsEvent],
    *,
    wins: int,
    draws: int,
    losses: int,
) -> dict[str, Any]:
    if not events:
        empty_k = {lens: 0.0 for lens in LENS_ORDER}
        return {
            "agent_id": agent_id,
            "style_label": style_label,
            "n_events": 0,
            "wins": wins,
            "draws": draws,
            "losses": losses,
            "mean_p": 0.0,
            "a_tau_050": 0,
            "a_tau_080": 0,
            "a_tau_090": 0,
            "a_tilde_050": 0.0,
            "a_tilde_080": 0.0,
            "a_tilde_090": 0.0,
            "k_phi": empty_k,
            "coverage_curve": [],
        }

    world_events = [draughts_event_to_world_event(ev) for ev in events]
    scores = [ev.p_score for ev in events]
    k_map = {
        lens_name: round(K_phi(world_events, p_draughts, lens_name, normalized=True), 6)
        for lens_name in LENS_ORDER
    }
    return {
        "agent_id": agent_id,
        "style_label": style_label,
        "n_events": len(events),
        "wins": int(wins),
        "draws": int(draws),
        "losses": int(losses),
        "mean_p": round(sum(scores) / len(scores), 6),
        "a_tau_050": A_tau(world_events, p_draughts, 0.50),
        "a_tau_080": A_tau(world_events, p_draughts, 0.80),
        "a_tau_090": A_tau(world_events, p_draughts, 0.90),
        "a_tilde_050": round(A_tilde_tau(world_events, p_draughts, 0.50), 6),
        "a_tilde_080": round(A_tilde_tau(world_events, p_draughts, 0.80), 6),
        "a_tilde_090": round(A_tilde_tau(world_events, p_draughts, 0.90), 6),
        "k_phi": k_map,
        "coverage_curve": coverage_curve(scores),
    }


def _summarize_slice_group(events: Sequence[DraughtsEvent]) -> dict[str, Any]:
    if not events:
        return {
            "n": 0,
            "mean_p": 0.0,
            "a_tilde_050": 0.0,
            "a_tilde_080": 0.0,
            "a_tilde_090": 0.0,
            "k_phi": {lens: 0.0 for lens in LENS_ORDER},
        }
    world_events = [draughts_event_to_world_event(ev) for ev in events]
    scores = [ev.p_score for ev in events]
    return {
        "n": len(events),
        "mean_p": round(sum(scores) / len(scores), 6),
        "a_tilde_050": round(a_tilde_tau_scores(scores, 0.50), 6),
        "a_tilde_080": round(a_tilde_tau_scores(scores, 0.80), 6),
        "a_tilde_090": round(a_tilde_tau_scores(scores, 0.90), 6),
        "k_phi": {
            lens_name: round(k_phi_scores(scores, lens_name, normalized=True), 6)
            for lens_name in LENS_ORDER
        },
    }


def _build_axis_slices(
    events: Sequence[DraughtsEvent],
    *,
    attr: str,
    keys: tuple[str, ...],
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key in keys:
        group = [ev for ev in events if getattr(ev, attr) == key]
        group_a = [ev for ev in group if ev.player == "A"]
        group_b = [ev for ev in group if ev.player == "B"]
        summary = _summarize_slice_group(group)
        summary["agent_a"] = _summarize_slice_group(group_a)
        summary["agent_b"] = _summarize_slice_group(group_b)
        out[key] = summary
    return out


def _format_move_commentary(
    ev: DraughtsEvent,
    mv: DraughtsMove,
) -> dict[str, Any]:
    if len(mv.captures) >= 2:
        headline = f"Multi-jump chain ({len(mv.captures)} captures)"
        detail = (
            f"Agent {ev.player} executes {mv.notation} in {ev.phase} "
            f"(p={ev.p_score:.3f}, loss_norm={ev.loss_norm:.3f})."
        )
    elif mv.promotes:
        headline = f"King promotion on {sq_to_algebraic(mv.to_sq)}"
        detail = (
            f"Agent {ev.player} promotes via {mv.notation} "
            f"(p={ev.p_score:.3f}, motif={ev.motif})."
        )
    elif mv.captures:
        headline = "Forced tactical capture"
        detail = (
            f"Agent {ev.player} captures with {mv.notation} in {ev.phase} "
            f"(p={ev.p_score:.3f})."
        )
    elif ev.motif == "trap" and ev.p_score >= 0.85:
        headline = "Trap navigated cleanly"
        detail = (
            f"Agent {ev.player} finds {mv.notation} under tactical tension "
            f"(p={ev.p_score:.3f}, loss_norm={ev.loss_norm:.3f})."
        )
    elif ev.loss_norm >= 0.15:
        headline = "Suboptimal slip detected by oracle"
        detail = (
            f"Agent {ev.player} plays {mv.notation} ({ev.motif}); oracle loss_norm={ev.loss_norm:.3f} "
            f"yields p={ev.p_score:.3f}."
        )
    else:
        headline = "Disciplined positional step"
        detail = (
            f"Agent {ev.player} plays {mv.notation} in {ev.phase} "
            f"(p={ev.p_score:.3f})."
        )
    return {
        "match_index": ev.match_index,
        "ply": ev.ply,
        "player": ev.player,
        "phase": ev.phase,
        "motif": ev.motif,
        "move": ev.move,
        "p_score": round(ev.p_score, 4),
        "loss_norm": round(ev.loss_norm, 4),
        "headline": headline,
        "text": detail,
    }


def _build_autonomy_constellation(
    agent_a_evolution: Sequence[dict[str, Any]],
    agent_b_evolution: Sequence[dict[str, Any]],
    phase_slices: Mapping[str, Any],
    motif_slices: Mapping[str, Any],
    scorecard_a: Mapping[str, Any],
    scorecard_b: Mapping[str, Any],
) -> dict[str, Any]:
    """Build normalized (x, y) SVG Autonomy Constellation graph over [0, 1] x [0, 1]."""
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []

    n_gens_a = max(1, len(agent_a_evolution) - 1)
    for idx, snap in enumerate(agent_a_evolution):
        hist = snap.get("k_phi_history") or []
        latest = hist[-1] if hist else {}
        k_lux = float(latest.get("luxury", scorecard_a.get("k_phi", {}).get("luxury", 0.5)))
        k_unif = float(latest.get("uniform", scorecard_a.get("k_phi", {}).get("uniform", 0.5)))
        x = 0.12 + 0.30 * (idx / n_gens_a)
        y = max(0.10, min(0.45, 0.42 - 0.25 * k_lux))
        nodes.append(
            {
                "id": f"A_g{idx}",
                "label": f"A gen {idx}",
                "group": "agent_a",
                "x": round(x, 4),
                "y": round(y, 4),
                "radius": 0.024 if idx == n_gens_a else 0.017,
                "k_lux": round(k_lux, 4),
                "k_unif": round(k_unif, 4),
            }
        )
        if idx > 0:
            edges.append(
                {
                    "source": f"A_g{idx - 1}",
                    "target": f"A_g{idx}",
                    "kind": "evolution_a",
                    "weight": round(k_lux, 4),
                }
            )

    n_gens_b = max(1, len(agent_b_evolution) - 1)
    for idx, snap in enumerate(agent_b_evolution):
        hist = snap.get("k_phi_history") or []
        latest = hist[-1] if hist else {}
        k_lux = float(latest.get("luxury", scorecard_b.get("k_phi", {}).get("luxury", 0.5)))
        k_unif = float(latest.get("uniform", scorecard_b.get("k_phi", {}).get("uniform", 0.5)))
        x = 0.12 + 0.30 * (idx / n_gens_b)
        y = max(0.55, min(0.90, 0.58 + 0.25 * (1.0 - k_lux)))
        nodes.append(
            {
                "id": f"B_g{idx}",
                "label": f"B gen {idx}",
                "group": "agent_b",
                "x": round(x, 4),
                "y": round(y, 4),
                "radius": 0.024 if idx == n_gens_b else 0.017,
                "k_lux": round(k_lux, 4),
                "k_unif": round(k_unif, 4),
            }
        )
        if idx > 0:
            edges.append(
                {
                    "source": f"B_g{idx - 1}",
                    "target": f"B_g{idx}",
                    "kind": "evolution_b",
                    "weight": round(k_lux, 4),
                }
            )

    phase_coords = {
        "opening": (0.64, 0.20),
        "middlegame": (0.64, 0.50),
        "endgame": (0.64, 0.80),
    }
    for pname, (px, py) in phase_coords.items():
        pslice = phase_slices.get(pname, {})
        k_lux = float(pslice.get("k_phi", {}).get("luxury", 0.0))
        nodes.append(
            {
                "id": f"phase_{pname}",
                "label": pname.capitalize(),
                "group": "phase",
                "x": px,
                "y": py,
                "radius": 0.022,
                "k_lux": round(k_lux, 4),
                "n": int(pslice.get("n", 0)),
            }
        )
        edges.append(
            {
                "source": f"A_g{n_gens_a}",
                "target": f"phase_{pname}",
                "kind": "affinity_a",
                "weight": round(float(pslice.get("agent_a", {}).get("k_phi", {}).get("luxury", 0.0)), 4),
            }
        )
        edges.append(
            {
                "source": f"B_g{n_gens_b}",
                "target": f"phase_{pname}",
                "kind": "affinity_b",
                "weight": round(float(pslice.get("agent_b", {}).get("k_phi", {}).get("luxury", 0.0)), 4),
            }
        )

    motif_coords = {
        "tactical": (0.86, 0.22),
        "quiet": (0.86, 0.50),
        "trap": (0.86, 0.78),
    }
    for mname, (mx, my) in motif_coords.items():
        mslice = motif_slices.get(mname, {})
        k_lux = float(mslice.get("k_phi", {}).get("luxury", 0.0))
        nodes.append(
            {
                "id": f"motif_{mname}",
                "label": mname.capitalize(),
                "group": "motif",
                "x": mx,
                "y": my,
                "radius": 0.022,
                "k_lux": round(k_lux, 4),
                "n": int(mslice.get("n", 0)),
            }
        )
        edges.append(
            {
                "source": "phase_middlegame",
                "target": f"motif_{mname}",
                "kind": "motif_bridge",
                "weight": round(k_lux, 4),
            }
        )

    return {
        "bounds": {"width": 1.0, "height": 1.0},
        "nodes": nodes,
        "edges": edges,
        "constitutional": constitutional_metadata(
            domain_note="strategy_game_autonomy_constellation_non_clinical"
        ),
    }


# ---------------------------------------------------------------------------
# Playable Step Helper & Multi-Match Dual-Evolving Arena Runner
# ---------------------------------------------------------------------------


def step_human_vs_agent(
    board_state: DraughtsBoard | Mapping[str, Any] | str | None,
    move_notation: str,
    *,
    agent: str = "B",
    depth: int = 3,
    max_plies: int = 160,
    seed: int = 42,
) -> dict[str, Any]:
    """Apply a validated human move and generate an isolated Agent A/B response for /api/draughts-step."""
    if agent not in ("A", "B"):
        raise ValueError(f"agent must be 'A' or 'B', got {agent!r}")
    if isinstance(depth, bool) or int(depth) < 1 or int(depth) > 4:
        raise ValueError(f"depth must lie in 1..4, got {depth!r}")
    if isinstance(max_plies, bool) or int(max_plies) < 1:
        raise ValueError(f"max_plies must be >= 1, got {max_plies!r}")

    if board_state is None:
        board = DraughtsEngine.initial_board()
    elif isinstance(board_state, DraughtsBoard):
        board = board_state.clone()
    elif isinstance(board_state, str):
        board = DraughtsBoard.from_compact(board_state)
    elif isinstance(board_state, Mapping):
        board = DraughtsBoard.from_dict(board_state)
    else:
        raise ValueError(f"Unsupported board_state type: {type(board_state).__name__}")

    evaluator = StrongEvaluator(depth=int(depth))
    board_after_human, human_move = DraughtsEngine.apply_move_notation(board, move_notation)
    human_event = evaluator.score_chosen_move(
        board, human_move, board_after_human, match_index=0, depth=int(depth)
    )

    legal_after_human = DraughtsEngine.legal_moves(board_after_human)
    is_term, winner, reason = DraughtsEngine.check_terminal(
        board_after_human, legal_moves=legal_after_human, max_plies=int(max_plies)
    )

    agent_move_dict: dict[str, Any] | None = None
    agent_event_dict: dict[str, Any] | None = None
    final_board = board_after_human
    next_legal = legal_after_human

    if not is_term and board_after_human.turn == agent:
        brain = AgentBrain(agent, seed=seed + board_after_human.ply)
        chosen = brain.select_move(board_after_human, legal_after_human, depth=int(depth))
        board_after_agent = DraughtsEngine.apply_move(board_after_human, chosen)
        agent_event = evaluator.score_chosen_move(
            board_after_human, chosen, board_after_agent, match_index=0, depth=int(depth)
        )
        agent_move_dict = chosen.to_dict()
        agent_event_dict = agent_event.to_dict()
        final_board = board_after_agent
        next_legal = DraughtsEngine.legal_moves(final_board)
        is_term, winner, reason = DraughtsEngine.check_terminal(
            final_board, legal_moves=next_legal, max_plies=int(max_plies)
        )

    return {
        "human_move": human_move.to_dict(),
        "human_event": human_event.to_dict(),
        "board_after_human": board_after_human.to_dict(),
        "agent_move": agent_move_dict,
        "agent_event": agent_event_dict,
        "board": final_board.to_dict(),
        "legal_moves": [mv.to_dict() for mv in next_legal],
        "terminal": bool(is_term),
        "winner": winner,
        "reason": reason,
        "constitutional": constitutional_metadata(
            domain_note="interactive_draughts_step_non_clinical"
        ),
    }


def run_draughts_arena(
    *,
    matches: int = 4,
    depth: int = 3,
    max_plies: int = 160,
    seed: int = 42,
) -> DraughtsArenaReport:
    """Run N matches between strictly isolated dual-evolving Agent A and Agent B."""
    if isinstance(matches, bool) or int(matches) < 1:
        raise ValueError(f"matches must be >= 1, got {matches!r}")
    if isinstance(depth, bool) or int(depth) < 1:
        raise ValueError(f"depth must be >= 1, got {depth!r}")
    if isinstance(max_plies, bool) or int(max_plies) < 1:
        raise ValueError(f"max_plies must be >= 1, got {max_plies!r}")
    if isinstance(seed, bool):
        raise ValueError(f"seed must be an integer, got {seed!r}")

    n_matches = int(matches)
    eval_depth = int(depth)
    ply_cap = int(max_plies)
    base_seed = int(seed)

    # Strictly separate brain instances (zero shared weights or memory buffers)
    agent_a = AgentBrain("A", seed=base_seed)
    agent_b = AgentBrain("B", seed=base_seed)
    evaluator = StrongEvaluator(depth=eval_depth)

    agent_a_evolution: list[dict[str, Any]] = [agent_a.snapshot().to_dict()]
    agent_b_evolution: list[dict[str, Any]] = [agent_b.snapshot().to_dict()]

    all_events: list[DraughtsEvent] = []
    events_a_all: list[DraughtsEvent] = []
    events_b_all: list[DraughtsEvent] = []
    match_summaries: list[dict[str, Any]] = []
    commentary_log: list[dict[str, Any]] = []
    replay_games: list[dict[str, Any]] = []

    wins_a = 0
    wins_b = 0
    draws = 0

    for match_idx in range(n_matches):
        board = DraughtsEngine.initial_board()
        initial_grid = board.to_grid()
        initial_compact = board.to_compact()

        match_events_a: list[DraughtsEvent] = []
        match_events_b: list[DraughtsEvent] = []
        frames: list[dict[str, Any]] = []
        match_commentary: list[dict[str, Any]] = []

        captures_a = 0
        captures_b = 0
        promotions_a = 0
        promotions_b = 0

        winner: str | None = None
        reason: str | None = None

        while True:
            legal = DraughtsEngine.legal_moves(board)
            is_term, term_winner, term_reason = DraughtsEngine.check_terminal(
                board, legal_moves=legal, max_plies=ply_cap
            )
            if is_term:
                winner = term_winner
                reason = term_reason
                break

            active_player = board.turn
            active_brain = agent_a if active_player == "A" else agent_b
            chosen_move = active_brain.select_move(board, legal, depth=eval_depth)
            next_board = DraughtsEngine.apply_move(board, chosen_move)

            ev = evaluator.score_chosen_move(
                board,
                chosen_move,
                next_board,
                match_index=match_idx,
                depth=eval_depth,
            )
            all_events.append(ev)

            if active_player == "A":
                match_events_a.append(ev)
                events_a_all.append(ev)
                captures_a += len(chosen_move.captures)
                promotions_a += int(chosen_move.promotes)
            else:
                match_events_b.append(ev)
                events_b_all.append(ev)
                captures_b += len(chosen_move.captures)
                promotions_b += int(chosen_move.promotes)

            comm_item = _format_move_commentary(ev, chosen_move)
            # Keep commentary stream focused on key turning points plus opening/endgame anchors
            if (
                len(chosen_move.captures) >= 1
                or chosen_move.promotes
                or ev.loss_norm >= 0.14
                or ev.ply in (0, 1)
            ):
                match_commentary.append(comm_item)

            frames.append(
                {
                    "ply": ev.ply + 1,
                    "player": ev.player,
                    "notation": chosen_move.notation,
                    "from_sq": list(chosen_move.from_sq),
                    "to_sq": list(chosen_move.to_sq),
                    "captures": [list(c) for c in chosen_move.captures],
                    "path": [list(p) for p in chosen_move.path],
                    "promotes": bool(chosen_move.promotes),
                    "grid": next_board.to_grid(),
                    "compact": next_board.to_compact(),
                    "phase": ev.phase,
                    "motif": ev.motif,
                    "p_score": round(ev.p_score, 6),
                    "loss_norm": round(ev.loss_norm, 6),
                    "best_eval": round(ev.best_eval, 6),
                    "chosen_eval": round(ev.chosen_eval, 6),
                    "commentary": comm_item["text"],
                }
            )
            board = next_board

        if winner == "A":
            wins_a += 1
            outcome_a, outcome_b = "win", "loss"
        elif winner == "B":
            wins_b += 1
            outcome_a, outcome_b = "loss", "win"
        else:
            draws += 1
            outcome_a, outcome_b = "draw", "draw"

        # Strictly isolated post-match evolution: A sees ONLY match_events_a; B sees ONLY match_events_b
        snap_a = agent_a.evolve_from_own_diagnostics(
            match_events_a, match_index=match_idx, outcome=outcome_a
        )
        snap_b = agent_b.evolve_from_own_diagnostics(
            match_events_b, match_index=match_idx, outcome=outcome_b
        )
        agent_a_evolution.append(snap_a.to_dict())
        agent_b_evolution.append(snap_b.to_dict())

        k_a_match = snap_a.k_phi_history[-1] if snap_a.k_phi_history else {l: 0.0 for l in LENS_ORDER}
        k_b_match = snap_b.k_phi_history[-1] if snap_b.k_phi_history else {l: 0.0 for l in LENS_ORDER}
        mean_p_a = (
            sum(ev.p_score for ev in match_events_a) / len(match_events_a)
            if match_events_a
            else 0.0
        )
        mean_p_b = (
            sum(ev.p_score for ev in match_events_b) / len(match_events_b)
            if match_events_b
            else 0.0
        )

        match_summaries.append(
            {
                "match_index": match_idx,
                "winner": winner,
                "reason": reason,
                "plies": board.ply,
                "mean_p_a": round(mean_p_a, 6),
                "mean_p_b": round(mean_p_b, 6),
                "k_lux_a": round(float(k_a_match.get("luxury", 0.0)), 6),
                "k_lux_b": round(float(k_b_match.get("luxury", 0.0)), 6),
                "k_unif_a": round(float(k_a_match.get("uniform", 0.0)), 6),
                "k_unif_b": round(float(k_b_match.get("uniform", 0.0)), 6),
                "captures_a": captures_a,
                "captures_b": captures_b,
                "promotions_a": promotions_a,
                "promotions_b": promotions_b,
            }
        )

        commentary_log.extend(match_commentary[:8])
        commentary_log.append(
            {
                "match_index": match_idx,
                "ply": board.ply,
                "player": winner or "draw",
                "phase": "endgame",
                "motif": "summary",
                "move": "END",
                "p_score": round(0.5 * (mean_p_a + mean_p_b), 4),
                "loss_norm": 0.0,
                "headline": f"Match {match_idx + 1} result: {winner} ({reason})",
                "text": (
                    f"Match {match_idx + 1} ended in {board.ply} plies ({winner}, {reason}). "
                    f"K_lux: A={k_a_match.get('luxury', 0.0):.3f}, "
                    f"B={k_b_match.get('luxury', 0.0):.3f}."
                ),
            }
        )

        replay_games.append(
            {
                "match_index": match_idx,
                "winner": winner,
                "reason": reason,
                "plies": board.ply,
                "initial_grid": initial_grid,
                "initial_compact": initial_compact,
                "frames": frames,
            }
        )

    scorecard_a = _build_player_scorecard(
        "A",
        agent_a.style_label,
        events_a_all,
        wins=wins_a,
        draws=draws,
        losses=wins_b,
    )
    scorecard_b = _build_player_scorecard(
        "B",
        agent_b.style_label,
        events_b_all,
        wins=wins_b,
        draws=draws,
        losses=wins_a,
    )

    phase_slices = _build_axis_slices(
        all_events, attr="phase", keys=("opening", "middlegame", "endgame")
    )
    motif_slices = _build_axis_slices(
        all_events, attr="motif", keys=("tactical", "quiet", "trap")
    )
    constellation = _build_autonomy_constellation(
        agent_a_evolution,
        agent_b_evolution,
        phase_slices,
        motif_slices,
        scorecard_a,
        scorecard_b,
    )

    return DraughtsArenaReport(
        matches=match_summaries,
        agent_a_evolution=agent_a_evolution,
        agent_b_evolution=agent_b_evolution,
        scorecard_a=scorecard_a,
        scorecard_b=scorecard_b,
        phase_slices=phase_slices,
        motif_slices=motif_slices,
        commentary=commentary_log,
        constellation=constellation,
        replay_games=replay_games,
    )
