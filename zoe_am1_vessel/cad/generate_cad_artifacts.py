#!/usr/bin/env python3
"""
Zoe Swellmark AM-1 Autonomy Monitor - Rev A CAD Artifact Generator
Generates watertight manifold ASCII STLs (am1_enclosure_body.stl,
am1_enclosure_lid.stl) and 4-panel engineering blueprint (am1_blueprint.svg).

Non-clinical computational research and instrumentation prototype.
advisory_only = true | clinical_action_authorized = false | cure_claim = false
wet_lab_validation_required = true | sentience_claimed = false
zoe_clone_claimed = false | l5_agi_qualified = false
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

Vec3 = Tuple[float, float, float]
Tri = Tuple[Vec3, Vec3, Vec3]

OUT_DIR = Path(__file__).resolve().parent

# Enclosure constants (mm)
OUTER_X = 200.0
OUTER_Y = 150.0
OUTER_Z = 60.0
WALL = 3.0
FLOOR_Z = 3.0
BODY_Z = 57.0
LID_Z_MIN = 57.0
LIP_Z_MIN = 54.0
LIP_WALL = 2.0
LIP_CLEAR = 0.4

BOSS_COORDS = [
    (9.0, 9.0),
    (191.0, 9.0),
    (9.0, 141.0),
    (191.0, 141.0),
]
BOSS_R_OUTER = 4.5
BOSS_R_BORE = 1.6

RPI_STANDOFFS = [
    (46.5, 62.5),
    (95.5, 62.5),
    (46.5, 120.5),
    (95.5, 120.5),
]
STANDOFF_H = 6.0
STANDOFF_R_OUTER = 3.0
STANDOFF_R_BORE = 1.35

FRONT_Z = 28.0
FRONT_CUTOUTS = [
    {"kind": "circle", "name": "POWER_BTN", "cx": 28.0, "cz": FRONT_Z, "r": 8.1, "tile": (18.0, 38.0)},
    {"kind": "circle", "name": "LED_POWER", "cx": 52.0, "cz": FRONT_Z, "r": 2.6, "tile": (48.0, 56.0)},
    {"kind": "circle", "name": "LED_LOG",   "cx": 64.0, "cz": FRONT_Z, "r": 2.6, "tile": (60.0, 68.0)},
    {"kind": "circle", "name": "LED_CART",  "cx": 76.0, "cz": FRONT_Z, "r": 2.6, "tile": (72.0, 80.0)},
    {"kind": "rect",   "name": "USB_A",     "cx": 104.0, "cz": FRONT_Z, "w": 15.5, "h": 8.0, "tile": (94.0, 114.0)},
    {"kind": "rect",   "name": "DB9_CAN",   "cx": 140.0, "cz": FRONT_Z, "w": 31.0, "h": 12.5, "tile": (122.0, 158.0)},
    {"kind": "circle", "name": "DC_JACK",   "cx": 174.0, "cz": FRONT_Z, "r": 6.1, "tile": (166.0, 182.0)},
]

RJ45_CUTOUT = {
    "kind": "rect",
    "name": "RJ45",
    "cx": 88.5,
    "cz": 19.0,
    "w": 17.0,
    "h": 14.5,
    "tile": (76.0, 101.0),
}

SLOTS = [
    (35.0, 55.0, 42.0, 48.0),
    (145.0, 165.0, 42.0, 48.0),
]

CIRCLE_SEGMENTS = 32  # Divisible by 4 so corner vertices align cleanly


def _vkey(p: Vec3) -> Tuple[int, int, int]:
    return (round(p[0] * 1_000_000), round(p[1] * 1_000_000), round(p[2] * 1_000_000))


class MeshBuilder:
    def __init__(self) -> None:
        self.tris: List[Tri] = []
        self._vmap: Dict[Tuple[int, int, int], Vec3] = {}

    def v(self, x: float, y: float, z: float) -> Vec3:
        p = (round(x, 6), round(y, 6), round(z, 6))
        k = _vkey(p)
        if k not in self._vmap:
            self._vmap[k] = p
        return self._vmap[k]

    def add_tri(self, a: Vec3, b: Vec3, c: Vec3, expected_normal: Vec3 | None = None) -> None:
        a = self.v(*a)
        b = self.v(*b)
        c = self.v(*c)
        if _vkey(a) == _vkey(b) or _vkey(b) == _vkey(c) or _vkey(c) == _vkey(a):
            return
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        if nx * nx + ny * ny + nz * nz < 1e-18:
            return
        if expected_normal is not None:
            dot = nx * expected_normal[0] + ny * expected_normal[1] + nz * expected_normal[2]
            if dot < 0.0:
                b, c = c, b
        self.tris.append((a, b, c))

    def add_quad(self, p00: Vec3, p10: Vec3, p11: Vec3, p01: Vec3, expected_normal: Vec3) -> None:
        self.add_tri(p00, p10, p11, expected_normal)
        self.add_tri(p00, p11, p01, expected_normal)

    def add_strip_transition_y(
        self,
        y_val: float,
        z0: float,
        z1: float,
        xs_z0: Sequence[float],
        xs_z1: Sequence[float],
        normal_y: float,
    ) -> None:
        """Conformal monotone triangulation between two horizontal X-subdivisions at z0 and z1."""
        assert abs(xs_z0[0] - xs_z1[0]) < 1e-9
        assert abs(xs_z0[-1] - xs_z1[-1]) < 1e-9
        n = (0.0, normal_y, 0.0)
        i = 0
        j = 0
        while i < len(xs_z0) - 1 or j < len(xs_z1) - 1:
            p0 = (xs_z0[i], y_val, z0)
            p1 = (xs_z1[j], y_val, z1)
            if i == len(xs_z0) - 1:
                self.add_tri(p0, (xs_z1[j + 1], y_val, z1), p1, n)
                j += 1
            elif j == len(xs_z1) - 1:
                self.add_tri(p0, (xs_z0[i + 1], y_val, z0), p1, n)
                i += 1
            elif xs_z0[i + 1] <= xs_z1[j + 1]:
                self.add_tri(p0, (xs_z0[i + 1], y_val, z0), p1, n)
                i += 1
            else:
                self.add_tri(p0, (xs_z1[j + 1], y_val, z1), p1, n)
                j += 1

    def add_xy_rect_to_circle(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        cx: float,
        cy: float,
        r: float,
        z: float,
        normal_z: float,
    ) -> None:
        """Bridge an axis-aligned rectangle strictly enclosing a circle (0, 90, 180, 270 deg arcs)."""
        n = (0.0, 0.0, normal_z)
        q = CIRCLE_SEGMENTS // 4
        # Corners in CCW order starting from NE: NE (0..90), NW (90..180), SW (180..270), SE (270..360)
        rect_corners = [
            (x1, y1, z),  # NE sees E(0) -> N(q)
            (x0, y1, z),  # NW sees N(q) -> W(2q)
            (x0, y0, z),  # SW sees W(2q) -> S(3q)
            (x1, y0, z),  # SE sees S(3q) -> E(0)
        ]
        ring: List[Vec3] = []
        for k in range(CIRCLE_SEGMENTS):
            ang = 2.0 * math.pi * k / CIRCLE_SEGMENTS
            ring.append((cx + r * math.cos(ang), cy + r * math.sin(ang), z))

        for side in range(4):
            c_curr = rect_corners[side]
            c_next = rect_corners[(side + 1) % 4]
            start_k = side * q
            for s in range(q):
                r_a = ring[(start_k + s) % CIRCLE_SEGMENTS]
                r_b = ring[(start_k + s + 1) % CIRCLE_SEGMENTS]
                self.add_tri(c_curr, r_a, r_b, n)
            # Bridge edge from c_curr to c_next meeting ring[(side+1)*q]
            r_mid = ring[((side + 1) * q) % CIRCLE_SEGMENTS]
            self.add_tri(c_curr, r_mid, c_next, n)

    def add_xy_annulus(
        self,
        cx: float,
        cy: float,
        r_inner: float,
        r_outer: float,
        z: float,
        normal_z: float,
    ) -> None:
        n = (0.0, 0.0, normal_z)
        for k in range(CIRCLE_SEGMENTS):
            a0 = 2.0 * math.pi * k / CIRCLE_SEGMENTS
            a1 = 2.0 * math.pi * ((k + 1) % CIRCLE_SEGMENTS) / CIRCLE_SEGMENTS
            i0 = (cx + r_inner * math.cos(a0), cy + r_inner * math.sin(a0), z)
            i1 = (cx + r_inner * math.cos(a1), cy + r_inner * math.sin(a1), z)
            o0 = (cx + r_outer * math.cos(a0), cy + r_outer * math.sin(a0), z)
            o1 = (cx + r_outer * math.cos(a1), cy + r_outer * math.sin(a1), z)
            self.add_quad(i0, o0, o1, i1, n)

    def add_xy_disk(self, cx: float, cy: float, r: float, z: float, normal_z: float) -> None:
        n = (0.0, 0.0, normal_z)
        center = (cx, cy, z)
        for k in range(CIRCLE_SEGMENTS):
            a0 = 2.0 * math.pi * k / CIRCLE_SEGMENTS
            a1 = 2.0 * math.pi * ((k + 1) % CIRCLE_SEGMENTS) / CIRCLE_SEGMENTS
            p0 = (cx + r * math.cos(a0), cy + r * math.sin(a0), z)
            p1 = (cx + r * math.cos(a1), cy + r * math.sin(a1), z)
            self.add_tri(center, p0, p1, n)

    def add_z_cylinder_wall(
        self,
        cx: float,
        cy: float,
        r: float,
        z0: float,
        z1: float,
        outward: bool,
    ) -> None:
        for k in range(CIRCLE_SEGMENTS):
            a0 = 2.0 * math.pi * k / CIRCLE_SEGMENTS
            a1 = 2.0 * math.pi * ((k + 1) % CIRCLE_SEGMENTS) / CIRCLE_SEGMENTS
            amid = 0.5 * (a0 + a1)
            if a1 < a0:
                amid += math.pi
            nx = math.cos(amid) * (1.0 if outward else -1.0)
            ny = math.sin(amid) * (1.0 if outward else -1.0)
            p00 = (cx + r * math.cos(a0), cy + r * math.sin(a0), z0)
            p10 = (cx + r * math.cos(a1), cy + r * math.sin(a1), z0)
            p11 = (cx + r * math.cos(a1), cy + r * math.sin(a1), z1)
            p01 = (cx + r * math.cos(a0), cy + r * math.sin(a0), z1)
            self.add_quad(p00, p10, p11, p01, (nx, ny, 0.0))

    def add_xz_rect_to_circle(
        self,
        x0: float,
        x1: float,
        z0: float,
        z1: float,
        cx: float,
        cz: float,
        r: float,
        y: float,
        normal_y: float,
    ) -> None:
        n = (0.0, normal_y, 0.0)
        q = CIRCLE_SEGMENTS // 4
        rect_corners = [
            (x1, y, z1),
            (x0, y, z1),
            (x0, y, z0),
            (x1, y, z0),
        ]
        ring: List[Vec3] = []
        for k in range(CIRCLE_SEGMENTS):
            ang = 2.0 * math.pi * k / CIRCLE_SEGMENTS
            ring.append((cx + r * math.cos(ang), y, cz + r * math.sin(ang)))
        for side in range(4):
            c_curr = rect_corners[side]
            c_next = rect_corners[(side + 1) % 4]
            start_k = side * q
            for s in range(q):
                r_a = ring[(start_k + s) % CIRCLE_SEGMENTS]
                r_b = ring[(start_k + s + 1) % CIRCLE_SEGMENTS]
                self.add_tri(c_curr, r_a, r_b, n)
            r_mid = ring[((side + 1) * q) % CIRCLE_SEGMENTS]
            self.add_tri(c_curr, r_mid, c_next, n)

    def add_y_cylinder_bore(
        self,
        cx: float,
        cz: float,
        r: float,
        y0: float,
        y1: float,
    ) -> None:
        """Through-hole along Y from y0 to y1 (inward normal toward axis)."""
        for k in range(CIRCLE_SEGMENTS):
            a0 = 2.0 * math.pi * k / CIRCLE_SEGMENTS
            a1 = 2.0 * math.pi * ((k + 1) % CIRCLE_SEGMENTS) / CIRCLE_SEGMENTS
            amid = 0.5 * (a0 + a1)
            if a1 < a0:
                amid += math.pi
            nx = -math.cos(amid)
            nz = -math.sin(amid)
            p00 = (cx + r * math.cos(a0), y0, cz + r * math.sin(a0))
            p10 = (cx + r * math.cos(a1), y0, cz + r * math.sin(a1))
            p11 = (cx + r * math.cos(a1), y1, cz + r * math.sin(a1))
            p01 = (cx + r * math.cos(a0), y1, cz + r * math.sin(a0))
            self.add_quad(p00, p10, p11, p01, (nx, 0.0, nz))

    def add_xz_rect_frame_with_hole(
        self,
        x0: float,
        x1: float,
        z0: float,
        z1: float,
        hx0: float,
        hx1: float,
        hz0: float,
        hz1: float,
        y: float,
        normal_y: float,
    ) -> None:
        """Subdivide rectangle [x0,x1]x[z0,z1] around rectangular hole [hx0,hx1]x[hz0,hz1] (4 quads)."""
        n = (0.0, normal_y, 0.0)
        # Bottom strip
        self.add_quad((x0, y, z0), (x1, y, z0), (hx1, y, hz0), (hx0, y, hz0), n)
        # Top strip
        self.add_quad((hx0, y, hz1), (hx1, y, hz1), (x1, y, z1), (x0, y, z1), n)
        # Left strip
        self.add_quad((x0, y, z0), (hx0, y, hz0), (hx0, y, hz1), (x0, y, z1), n)
        # Right strip
        self.add_quad((hx1, y, hz0), (x1, y, z0), (x1, y, z1), (hx1, y, hz1), n)

    def add_y_rect_bore(
        self,
        hx0: float,
        hx1: float,
        hz0: float,
        hz1: float,
        y0: float,
        y1: float,
    ) -> None:
        # Bottom of hole (normal +Z)
        self.add_quad((hx0, y0, hz0), (hx1, y0, hz0), (hx1, y1, hz0), (hx0, y1, hz0), (0.0, 0.0, 1.0))
        # Top of hole (normal -Z)
        self.add_quad((hx0, y0, hz1), (hx1, y0, hz1), (hx1, y1, hz1), (hx0, y1, hz1), (0.0, 0.0, -1.0))
        # Left of hole (normal +X)
        self.add_quad((hx0, y0, hz0), (hx0, y1, hz0), (hx0, y1, hz1), (hx0, y0, hz1), (1.0, 0.0, 0.0))
        # Right of hole (normal -X)
        self.add_quad((hx1, y0, hz0), (hx1, y1, hz0), (hx1, y1, hz1), (hx1, y0, hz1), (-1.0, 0.0, 0.0))

    def verify_manifold(self, label: str) -> Tuple[int, int, float]:
        edge_counts: Dict[Tuple[Tuple[int, int, int], Tuple[int, int, int]], int] = {}
        directed_edges: Dict[Tuple[Tuple[int, int, int], Tuple[int, int, int]], int] = {}
        signed_vol6 = 0.0
        for a, b, c in self.tris:
            signed_vol6 += (
                a[0] * (b[1] * c[2] - b[2] * c[1])
                - a[1] * (b[0] * c[2] - b[2] * c[0])
                + a[2] * (b[0] * c[1] - b[1] * c[0])
            )
            ka, kb, kc = _vkey(a), _vkey(b), _vkey(c)
            for u, v in ((ka, kb), (kb, kc), (kc, ka)):
                directed_edges[(u, v)] = directed_edges.get((u, v), 0) + 1
                ek = (u, v) if u < v else (v, u)
                edge_counts[ek] = edge_counts.get(ek, 0) + 1

        open_edges = sum(1 for cnt in edge_counts.values() if cnt == 1)
        non_manifold = sum(1 for cnt in edge_counts.values() if cnt != 2)
        reversed_edges = sum(
            1 for (u, v), cnt in directed_edges.items()
            if cnt != 1 or directed_edges.get((v, u), 0) != 1
        )
        vol = signed_vol6 / 6.0
        if open_edges != 0 or non_manifold != 0 or reversed_edges != 0 or vol <= 0.0:
            raise RuntimeError(
                f"{label} failed manifold check: open={open_edges}, "
                f"non_manifold={non_manifold}, reversed={reversed_edges}, vol={vol:.2f}"
            )
        return open_edges, non_manifold, vol

    def write_ascii_stl(self, path: Path, solid_name: str) -> None:
        lines = [f"solid {solid_name}"]
        for a, b, c in self.tris:
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            norm = math.sqrt(nx * nx + ny * ny + nz * nz)
            if norm > 0.0:
                nx /= norm
                ny /= norm
                nz /= norm
            lines.append(f"  facet normal {nx:.6e} {ny:.6e} {nz:.6e}")
            lines.append("    outer loop")
            lines.append(f"      vertex {a[0]:.6f} {a[1]:.6f} {a[2]:.6f}")
            lines.append(f"      vertex {b[0]:.6f} {b[1]:.6f} {b[2]:.6f}")
            lines.append(f"      vertex {c[0]:.6f} {c[1]:.6f} {c[2]:.6f}")
            lines.append("    endloop")
            lines.append("  endfacet")
        lines.append(f"endsolid {solid_name}")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _in_slot(x0: float, x1: float, y0: float, y1: float) -> bool:
    xm = 0.5 * (x0 + x1)
    ym = 0.5 * (y0 + y1)
    for sx0, sx1, sy0, sy1 in SLOTS:
        if sx0 <= xm <= sx1 and sy0 <= ym <= sy1:
            return True
    return False


def build_body_mesh() -> MeshBuilder:
    m = MeshBuilder()

    # Non-overlapping tiles on the interior floor [3, 197] x [3, 147]
    # Boss tiles: [3.5, 14.5] and [185.5, 196.5] in X; [3.5, 14.5] and [135.5, 146.5] in Y
    # Standoff tiles: [42, 51] and [91, 100] in X; [58, 67] and [116, 125] in Y
    # Slot tiles: [35, 55] x [42, 48] and [145, 165] x [42, 48]
    xs_floor = [0.0, 3.0, 3.5, 14.5, 35.0, 42.0, 51.0, 55.0, 91.0, 100.0, 145.0, 165.0, 185.5, 196.5, 197.0, 200.0]
    ys_floor = [0.0, 3.0, 3.5, 14.5, 42.0, 48.0, 58.0, 67.0, 116.0, 125.0, 135.5, 146.5, 147.0, 150.0]

    boss_tile_map = {
        (3.5, 14.5, 3.5, 14.5): BOSS_COORDS[0],
        (185.5, 196.5, 3.5, 14.5): BOSS_COORDS[1],
        (3.5, 14.5, 135.5, 146.5): BOSS_COORDS[2],
        (185.5, 196.5, 135.5, 146.5): BOSS_COORDS[3],
    }
    standoff_tile_map = {
        (42.0, 51.0, 58.0, 67.0): RPI_STANDOFFS[0],
        (91.0, 100.0, 58.0, 67.0): RPI_STANDOFFS[1],
        (42.0, 51.0, 116.0, 125.0): RPI_STANDOFFS[2],
        (91.0, 100.0, 116.0, 125.0): RPI_STANDOFFS[3],
    }

    nx = len(xs_floor) - 1
    ny = len(ys_floor) - 1

    # 1. Floor & Wall-Top Horizontal Tiles
    for i in range(nx):
        x0, x1 = xs_floor[i], xs_floor[i + 1]
        for j in range(ny):
            y0, y1 = ys_floor[j], ys_floor[j + 1]
            is_wall_tile = (i == 0 or i == nx - 1 or j == 0 or j == ny - 1)
            if is_wall_tile:
                m.add_quad((x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0), (x0, y1, 0.0), (0.0, 0.0, -1.0))
                m.add_quad((x0, y0, BODY_Z), (x1, y0, BODY_Z), (x1, y1, BODY_Z), (x0, y1, BODY_Z), (0.0, 0.0, 1.0))
                continue

            if _in_slot(x0, x1, y0, y1):
                # Emit vertical slot walls where neighbor is not in slot
                if not _in_slot(xs_floor[i - 1], x0, y0, y1):
                    m.add_quad((x0, y0, 0.0), (x0, y1, 0.0), (x0, y1, FLOOR_Z), (x0, y0, FLOOR_Z), (1.0, 0.0, 0.0))
                if not _in_slot(x1, xs_floor[i + 2], y0, y1):
                    m.add_quad((x1, y0, 0.0), (x1, y1, 0.0), (x1, y1, FLOOR_Z), (x1, y0, FLOOR_Z), (-1.0, 0.0, 0.0))
                if not _in_slot(x0, x1, ys_floor[j - 1], y0):
                    m.add_quad((x0, y0, 0.0), (x1, y0, 0.0), (x1, y0, FLOOR_Z), (x0, y0, FLOOR_Z), (0.0, 1.0, 0.0))
                if not _in_slot(x0, x1, y1, ys_floor[j + 2]):
                    m.add_quad((x0, y1, 0.0), (x1, y1, 0.0), (x1, y1, FLOOR_Z), (x0, y1, FLOOR_Z), (0.0, -1.0, 0.0))
                continue

            key = (x0, x1, y0, y1)
            if key in boss_tile_map:
                cx, cy = boss_tile_map[key]
                m.add_quad((x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0), (x0, y1, 0.0), (0.0, 0.0, -1.0))
                m.add_xy_rect_to_circle(x0, x1, y0, y1, cx, cy, BOSS_R_OUTER, FLOOR_Z, 1.0)
                m.add_z_cylinder_wall(cx, cy, BOSS_R_OUTER, FLOOR_Z, BODY_Z, outward=True)
                m.add_xy_annulus(cx, cy, BOSS_R_BORE, BOSS_R_OUTER, BODY_Z, 1.0)
                m.add_z_cylinder_wall(cx, cy, BOSS_R_BORE, FLOOR_Z, BODY_Z, outward=False)
                m.add_xy_disk(cx, cy, BOSS_R_BORE, FLOOR_Z, 1.0)
            elif key in standoff_tile_map:
                cx, cy = standoff_tile_map[key]
                top_z = FLOOR_Z + STANDOFF_H
                m.add_quad((x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0), (x0, y1, 0.0), (0.0, 0.0, -1.0))
                m.add_xy_rect_to_circle(x0, x1, y0, y1, cx, cy, STANDOFF_R_OUTER, FLOOR_Z, 1.0)
                m.add_z_cylinder_wall(cx, cy, STANDOFF_R_OUTER, FLOOR_Z, top_z, outward=True)
                m.add_xy_annulus(cx, cy, STANDOFF_R_BORE, STANDOFF_R_OUTER, top_z, 1.0)
                m.add_z_cylinder_wall(cx, cy, STANDOFF_R_BORE, FLOOR_Z, top_z, outward=False)
                m.add_xy_disk(cx, cy, STANDOFF_R_BORE, FLOOR_Z, 1.0)
            else:
                m.add_quad((x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0), (x0, y1, 0.0), (0.0, 0.0, -1.0))
                m.add_quad((x0, y0, FLOOR_Z), (x1, y0, FLOOR_Z), (x1, y1, FLOOR_Z), (x0, y1, FLOOR_Z), (0.0, 0.0, 1.0))

    # 2. Left & Right Outer/Inner Walls (matching Front Z=[10,46] and Rear Z=[8,30] splits)
    fz0, fz1 = 10.0, 46.0
    rz0, rz1 = 8.0, 30.0
    for j in range(ny):
        y0, y1 = ys_floor[j], ys_floor[j + 1]
        for x_val, nx_sign in ((0.0, -1.0), (OUTER_X, 1.0)):
            n = (nx_sign, 0.0, 0.0)
            if j == 0:
                # Y=0 has Z splits [0, 10, 46, 57], Y=3 has [0, 57]
                m.add_tri((x_val, y0, 0.0), (x_val, y0, fz0), (x_val, y1, 0.0), n)
                m.add_tri((x_val, y0, fz0), (x_val, y0, fz1), (x_val, y1, 0.0), n)
                m.add_tri((x_val, y0, fz1), (x_val, y0, BODY_Z), (x_val, y1, BODY_Z), n)
                m.add_tri((x_val, y0, fz1), (x_val, y1, BODY_Z), (x_val, y1, 0.0), n)
            elif j == ny - 1:
                # Y=147 has [0, 57], Y=150 has [0, 8, 30, 57]
                m.add_tri((x_val, y0, 0.0), (x_val, y1, 0.0), (x_val, y1, rz0), n)
                m.add_tri((x_val, y0, 0.0), (x_val, y1, rz0), (x_val, y1, rz1), n)
                m.add_tri((x_val, y0, 0.0), (x_val, y1, rz1), (x_val, y0, BODY_Z), n)
                m.add_tri((x_val, y0, BODY_Z), (x_val, y1, rz1), (x_val, y1, BODY_Z), n)
            else:
                m.add_quad((x_val, y0, 0.0), (x_val, y1, 0.0), (x_val, y1, BODY_Z), (x_val, y0, BODY_Z), n)

    for j in range(1, ny - 1):
        y0, y1 = ys_floor[j], ys_floor[j + 1]
        for x_val, nx_sign in ((WALL, 1.0), (OUTER_X - WALL, -1.0)):
            n = (nx_sign, 0.0, 0.0)
            if j == 1:
                # Y=3 has Z splits [3, 10, 46, 57], Y=3.5 has [3, 57]
                m.add_tri((x_val, y0, FLOOR_Z), (x_val, y0, fz0), (x_val, y1, FLOOR_Z), n)
                m.add_tri((x_val, y0, fz0), (x_val, y0, fz1), (x_val, y1, FLOOR_Z), n)
                m.add_tri((x_val, y0, fz1), (x_val, y0, BODY_Z), (x_val, y1, BODY_Z), n)
                m.add_tri((x_val, y0, fz1), (x_val, y1, BODY_Z), (x_val, y1, FLOOR_Z), n)
            elif j == ny - 2:
                # Y=146.5 has [3, 57], Y=147 has [3, 8, 30, 57]
                m.add_tri((x_val, y0, FLOOR_Z), (x_val, y1, FLOOR_Z), (x_val, y1, rz0), n)
                m.add_tri((x_val, y0, FLOOR_Z), (x_val, y1, rz0), (x_val, y1, rz1), n)
                m.add_tri((x_val, y0, FLOOR_Z), (x_val, y1, rz1), (x_val, y0, BODY_Z), n)
                m.add_tri((x_val, y0, BODY_Z), (x_val, y1, rz1), (x_val, y1, BODY_Z), n)
            else:
                m.add_quad((x_val, y0, FLOOR_Z), (x_val, y1, FLOOR_Z), (x_val, y1, BODY_Z), (x_val, y0, BODY_Z), n)

    # Corner outer edge extensions for Front (Y=0) & Rear (Y=150) at X in [0,3] and [197,200]
    for x0, x1 in ((0.0, WALL), (OUTER_X - WALL, OUTER_X)):
        for za, zb in ((0.0, fz0), (fz0, fz1), (fz1, BODY_Z)):
            m.add_quad((x0, 0.0, za), (x1, 0.0, za), (x1, 0.0, zb), (x0, 0.0, zb), (0.0, -1.0, 0.0))
        for za, zb in ((0.0, rz0), (rz0, rz1), (rz1, BODY_Z)):
            m.add_quad((x0, OUTER_Y, za), (x1, OUTER_Y, za), (x1, OUTER_Y, zb), (x0, OUTER_Y, zb), (0.0, 1.0, 0.0))

    # 3. Front Wall (Y = 0..3, X = 3..197) with 7 cutouts
    xs_inner_floor = xs_floor[1:-1]
    front_cutout_map = {c["tile"]: c for c in FRONT_CUTOUTS}
    xs_front_band = [3.0]
    for c in FRONT_CUTOUTS:
        tx0, tx1 = c["tile"]
        if tx0 > xs_front_band[-1]:
            xs_front_band.append(tx0)
        xs_front_band.append(tx1)
    xs_front_band.append(197.0)

    # Outer face (Y = 0) & Inner face (Y = 3)
    m.add_strip_transition_y(0.0, 0.0, fz0, xs_inner_floor, xs_front_band, -1.0)
    m.add_strip_transition_y(0.0, fz1, BODY_Z, xs_front_band, xs_inner_floor, -1.0)
    m.add_strip_transition_y(WALL, FLOOR_Z, fz0, xs_inner_floor, xs_front_band, 1.0)
    m.add_strip_transition_y(WALL, fz1, BODY_Z, xs_front_band, xs_inner_floor, 1.0)

    for k in range(len(xs_front_band) - 1):
        tx0, tx1 = xs_front_band[k], xs_front_band[k + 1]
        c = front_cutout_map.get((tx0, tx1))
        if c is None:
            m.add_quad((tx0, 0.0, fz0), (tx1, 0.0, fz0), (tx1, 0.0, fz1), (tx0, 0.0, fz1), (0.0, -1.0, 0.0))
            m.add_quad((tx0, WALL, fz0), (tx1, WALL, fz0), (tx1, WALL, fz1), (tx0, WALL, fz1), (0.0, 1.0, 0.0))
        elif c["kind"] == "circle":
            m.add_xz_rect_to_circle(tx0, tx1, fz0, fz1, c["cx"], c["cz"], c["r"], 0.0, -1.0)
            m.add_xz_rect_to_circle(tx0, tx1, fz0, fz1, c["cx"], c["cz"], c["r"], WALL, 1.0)
            m.add_y_cylinder_bore(c["cx"], c["cz"], c["r"], 0.0, WALL)
        else:
            hx0 = c["cx"] - c["w"] / 2.0
            hx1 = c["cx"] + c["w"] / 2.0
            hz0 = c["cz"] - c["h"] / 2.0
            hz1 = c["cz"] + c["h"] / 2.0
            m.add_xz_rect_frame_with_hole(tx0, tx1, fz0, fz1, hx0, hx1, hz0, hz1, 0.0, -1.0)
            m.add_xz_rect_frame_with_hole(tx0, tx1, fz0, fz1, hx0, hx1, hz0, hz1, WALL, 1.0)
            m.add_y_rect_bore(hx0, hx1, hz0, hz1, 0.0, WALL)

    # 4. Rear Wall (Y = 147..150, X = 3..197) with RJ45 cutout
    rz0, rz1 = 8.0, 30.0
    xs_rear_band = [3.0, RJ45_CUTOUT["tile"][0], RJ45_CUTOUT["tile"][1], 197.0]
    m.add_strip_transition_y(OUTER_Y, 0.0, rz0, xs_inner_floor, xs_rear_band, 1.0)
    m.add_strip_transition_y(OUTER_Y, rz1, BODY_Z, xs_rear_band, xs_inner_floor, 1.0)
    m.add_strip_transition_y(OUTER_Y - WALL, FLOOR_Z, rz0, xs_inner_floor, xs_rear_band, -1.0)
    m.add_strip_transition_y(OUTER_Y - WALL, rz1, BODY_Z, xs_rear_band, xs_inner_floor, -1.0)

    for k in range(len(xs_rear_band) - 1):
        tx0, tx1 = xs_rear_band[k], xs_rear_band[k + 1]
        if (tx0, tx1) == RJ45_CUTOUT["tile"]:
            hx0 = RJ45_CUTOUT["cx"] - RJ45_CUTOUT["w"] / 2.0
            hx1 = RJ45_CUTOUT["cx"] + RJ45_CUTOUT["w"] / 2.0
            hz0 = RJ45_CUTOUT["cz"] - RJ45_CUTOUT["h"] / 2.0
            hz1 = RJ45_CUTOUT["cz"] + RJ45_CUTOUT["h"] / 2.0
            m.add_xz_rect_frame_with_hole(tx0, tx1, rz0, rz1, hx0, hx1, hz0, hz1, OUTER_Y, 1.0)
            m.add_xz_rect_frame_with_hole(tx0, tx1, rz0, rz1, hx0, hx1, hz0, hz1, OUTER_Y - WALL, -1.0)
            m.add_y_rect_bore(hx0, hx1, hz0, hz1, OUTER_Y - WALL, OUTER_Y)
        else:
            m.add_quad((tx0, OUTER_Y, rz0), (tx1, OUTER_Y, rz0), (tx1, OUTER_Y, rz1), (tx0, OUTER_Y, rz1), (0.0, 1.0, 0.0))
            m.add_quad((tx0, OUTER_Y - WALL, rz0), (tx1, OUTER_Y - WALL, rz0), (tx1, OUTER_Y - WALL, rz1), (tx0, OUTER_Y - WALL, rz1), (0.0, -1.0, 0.0))

    return m


def _is_lid_lip_tile(x0: float, x1: float, y0: float, y1: float) -> bool:
    xm = 0.5 * (x0 + x1)
    ym = 0.5 * (y0 + y1)
    lip_x0 = WALL + LIP_CLEAR
    lip_x1 = OUTER_X - lip_x0
    lip_y0 = WALL + LIP_CLEAR
    lip_y1 = OUTER_Y - lip_y0
    in_outer = (lip_x0 < xm < lip_x1) and (lip_y0 < ym < lip_y1)
    in_inner = (lip_x0 + LIP_WALL < xm < lip_x1 - LIP_WALL) and (lip_y0 + LIP_WALL < ym < lip_y1 - LIP_WALL)
    if not (in_outer and not in_inner):
        return False
    # Corner notches clearing corner M3 bosses (>= 5.0 mm from boss centers)
    if (xm < 15.0 or xm > 185.0) and (ym < 15.0 or ym > 135.0):
        return False
    return True


def build_lid_mesh() -> MeshBuilder:
    m = MeshBuilder()

    xs_lid = [0.0, 3.4, 5.4, 15.0, 185.0, 194.6, 196.6, 200.0]
    ys_lid = [0.0, 3.4, 5.4, 15.0, 135.0, 144.6, 146.6, 150.0]
    hole_tile_map = {
        (5.4, 15.0, 5.4, 15.0): BOSS_COORDS[0],
        (185.0, 194.6, 5.4, 15.0): BOSS_COORDS[1],
        (5.4, 15.0, 135.0, 144.6): BOSS_COORDS[2],
        (185.0, 194.6, 135.0, 144.6): BOSS_COORDS[3],
    }

    nx = len(xs_lid) - 1
    ny = len(ys_lid) - 1

    for i in range(nx):
        x0, x1 = xs_lid[i], xs_lid[i + 1]
        for j in range(ny):
            y0, y1 = ys_lid[j], ys_lid[j + 1]
            key = (x0, x1, y0, y1)
            if key in hole_tile_map:
                cx, cy = hole_tile_map[key]
                m.add_xy_rect_to_circle(x0, x1, y0, y1, cx, cy, BOSS_R_BORE, LID_Z_MIN, -1.0)
                m.add_xy_rect_to_circle(x0, x1, y0, y1, cx, cy, BOSS_R_BORE, OUTER_Z, 1.0)
                m.add_z_cylinder_wall(cx, cy, BOSS_R_BORE, LID_Z_MIN, OUTER_Z, outward=False)
                continue

            is_lip = _is_lid_lip_tile(x0, x1, y0, y1)
            z_bot = LIP_Z_MIN if is_lip else LID_Z_MIN
            m.add_quad((x0, y0, z_bot), (x1, y0, z_bot), (x1, y1, z_bot), (x0, y1, z_bot), (0.0, 0.0, -1.0))
            m.add_quad((x0, y0, OUTER_Z), (x1, y0, OUTER_Z), (x1, y1, OUTER_Z), (x0, y1, OUTER_Z), (0.0, 0.0, 1.0))

            if is_lip:
                # Vertical lip walls where adjacent tile is not lip
                if i == 0 or not _is_lid_lip_tile(xs_lid[i - 1], x0, y0, y1):
                    m.add_quad((x0, y0, LIP_Z_MIN), (x0, y1, LIP_Z_MIN), (x0, y1, LID_Z_MIN), (x0, y0, LID_Z_MIN), (-1.0, 0.0, 0.0))
                if i == nx - 1 or not _is_lid_lip_tile(x1, xs_lid[i + 2], y0, y1):
                    m.add_quad((x1, y0, LIP_Z_MIN), (x1, y1, LIP_Z_MIN), (x1, y1, LID_Z_MIN), (x1, y0, LID_Z_MIN), (1.0, 0.0, 0.0))
                if j == 0 or not _is_lid_lip_tile(x0, x1, ys_lid[j - 1], y0):
                    m.add_quad((x0, y0, LIP_Z_MIN), (x1, y0, LIP_Z_MIN), (x1, y0, LID_Z_MIN), (x0, y0, LID_Z_MIN), (0.0, -1.0, 0.0))
                if j == ny - 1 or not _is_lid_lip_tile(x0, x1, y1, ys_lid[j + 2]):
                    m.add_quad((x0, y1, LIP_Z_MIN), (x1, y1, LIP_Z_MIN), (x1, y1, LID_Z_MIN), (x0, y1, LID_Z_MIN), (0.0, 1.0, 0.0))

    # Outer plate perimeter walls Z in [57, 60]
    for j in range(ny):
        y0, y1 = ys_lid[j], ys_lid[j + 1]
        m.add_quad((0.0, y0, LID_Z_MIN), (0.0, y1, LID_Z_MIN), (0.0, y1, OUTER_Z), (0.0, y0, OUTER_Z), (-1.0, 0.0, 0.0))
        m.add_quad((OUTER_X, y0, LID_Z_MIN), (OUTER_X, y1, LID_Z_MIN), (OUTER_X, y1, OUTER_Z), (OUTER_X, y0, OUTER_Z), (1.0, 0.0, 0.0))
    for i in range(nx):
        x0, x1 = xs_lid[i], xs_lid[i + 1]
        m.add_quad((x0, 0.0, LID_Z_MIN), (x1, 0.0, LID_Z_MIN), (x1, 0.0, OUTER_Z), (x0, 0.0, OUTER_Z), (0.0, -1.0, 0.0))
        m.add_quad((x0, OUTER_Y, LID_Z_MIN), (x1, OUTER_Y, LID_Z_MIN), (x1, OUTER_Y, OUTER_Z), (x0, OUTER_Y, OUTER_Z), (0.0, 1.0, 0.0))

    return m


def build_blueprint_svg() -> str:
    # 4-panel technical blueprint (1400 x 980)
    # Panel 1: Front Panel (200x60mm)
    # Panel 2: Top Internal Layout (200x150mm)
    # Panel 3: Side Profile (200x60mm)
    # Panel 4: CiA 303-1 DB9 CAN Pinout + Specs
    s = 2.6  # scale px per mm for Front & Top & Side
    p1x, p1y = 90.0, 130.0
    p2x, p2y = 760.0, 100.0
    p3x, p3y = 90.0, 560.0
    p4x, p4y = 760.0, 560.0

    # Front panel transforms: x_px = p1x + x*s, z_px = p1y + (60 - z)*s
    def fx(x: float) -> float:
        return p1x + x * s

    def fz(z: float) -> float:
        return p1y + (60.0 - z) * s

    # Top layout transforms: x_px = p2x + x*s, y_px = p2y + (150 - y)*s (front Y=0 at bottom)
    def tx(x: float) -> float:
        return p2x + x * s

    def ty(y: float) -> float:
        return p2y + (150.0 - y) * s

    # Side profile transforms: y_px = p3x + y*(s*1.1), z_px = p3y + (60 - z)*s
    sy_scale = 3.0

    def side_y(y: float) -> float:
        return p3x + y * sy_scale

    def side_z(z: float) -> float:
        return p3y + (60.0 - z) * s

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 960" width="1400" height="960">
  <defs>
    <style>
      .bg {{ fill: #f7f9fc; }}
      .panel {{ fill: #ffffff; stroke: #cbd5e1; stroke-width: 1.5; rx: 8; }}
      .title {{ font-family: "DejaVu Sans", Arial, sans-serif; font-size: 20px; font-weight: 700; fill: #0f172a; }}
      .subtitle {{ font-family: "DejaVu Sans", Arial, sans-serif; font-size: 12.5px; fill: #475569; }}
      .ptitle {{ font-family: "DejaVu Sans", Arial, sans-serif; font-size: 14px; font-weight: 700; fill: #1e3a8a; }}
      .wall {{ fill: #e2e8f0; stroke: #0f172a; stroke-width: 2; }}
      .cavity {{ fill: #f8fafc; stroke: #334155; stroke-width: 1.2; }}
      .cutout {{ fill: #0f172a; stroke: #0284c7; stroke-width: 1.5; }}
      .led-pwr {{ fill: #10b981; stroke: #064e3b; stroke-width: 1.5; }}
      .led-log {{ fill: #3b82f6; stroke: #1e3a8a; stroke-width: 1.5; }}
      .led-cart {{ fill: #f59e0b; stroke: #78350f; stroke-width: 1.5; }}
      .rpi {{ fill: #dcfce7; stroke: #15803d; stroke-width: 1.6; }}
      .hat {{ fill: #dbeafe; stroke: #1d4ed8; stroke-width: 1.5; stroke-dasharray: 5 3; }}
      .murata {{ fill: #fef3c7; stroke: #b45309; stroke-width: 1.6; }}
      .boss {{ fill: #cbd5e1; stroke: #0f172a; stroke-width: 1.2; }}
      .slot {{ fill: #475569; stroke: #0f172a; stroke-width: 1.2; }}
      .dim {{ stroke: #0284c7; stroke-width: 1.1; fill: none; }}
      .lbl {{ font-family: "DejaVu Sans Mono", monospace; font-size: 11px; fill: #0f172a; }}
      .dimtxt {{ font-family: "DejaVu Sans Mono", monospace; font-size: 10.5px; fill: #0369a1; font-weight: 700; }}
      .pinbox {{ fill: #f1f5f9; stroke: #334155; stroke-width: 1.5; }}
      .pin-active {{ fill: #0284c7; stroke: #0f172a; stroke-width: 1.5; }}
      .pin-gnd {{ fill: #334155; stroke: #0f172a; stroke-width: 1.5; }}
      .pin-nc {{ fill: #ffffff; stroke: #94a3b8; stroke-width: 1.2; }}
      .note {{ font-family: "DejaVu Sans", Arial, sans-serif; font-size: 11.5px; fill: #334155; }}
    </style>
  </defs>

  <rect class="bg" x="0" y="0" width="1400" height="960" />
  <text class="title" x="30" y="38">ZOE SWELLMARK AM-1 AUTONOMY MONITOR - REV A MECHANICAL BLUEPRINT (200 x 150 x 60 mm)</text>
  <text class="subtitle" x="30" y="58">Non-Clinical Computational Research Instrumentation | Receive-Only CAN 2.0A (500 kbps) + Ethernet UDP | advisory_only=True, clinical_action_authorized=False</text>

  <!-- Panel 1: Front Panel Elevation -->
  <rect class="panel" x="30" y="74" width="650" height="410" />
  <text class="ptitle" x="50" y="102">1. FRONT PANEL ELEVATION (Y = 0..3 mm, Cutout Centerline Z = 28.0 mm)</text>
  <rect class="wall" x="{fx(0):.1f}" y="{fz(60):.1f}" width="{200*s:.1f}" height="{60*s:.1f}" />
  <line x1="{fx(0):.1f}" y1="{fz(57):.1f}" x2="{fx(200):.1f}" y2="{fz(57):.1f}" stroke="#475569" stroke-width="1.2" stroke-dasharray="4 3" />
  <line x1="{fx(0):.1f}" y1="{fz(28):.1f}" x2="{fx(200):.1f}" y2="{fz(28):.1f}" stroke="#94a3b8" stroke-width="0.9" stroke-dasharray="6 4" />

  <!-- Front cutouts -->
  <circle class="cutout" cx="{fx(28):.1f}" cy="{fz(28):.1f}" r="{8.1*s:.1f}" />
  <text class="lbl" x="{fx(28)-24:.1f}" y="{fz(28)+38:.1f}">POWER</text>
  <text class="dimtxt" x="{fx(28)-24:.1f}" y="{fz(28)+52:.1f}">16.2 mm</text>

  <circle class="led-pwr" cx="{fx(52):.1f}" cy="{fz(28):.1f}" r="{2.6*s:.1f}" />
  <circle class="led-log" cx="{fx(64):.1f}" cy="{fz(28):.1f}" r="{2.6*s:.1f}" />
  <circle class="led-cart" cx="{fx(76):.1f}" cy="{fz(28):.1f}" r="{2.6*s:.1f}" />
  <text class="lbl" x="{fx(52)-14:.1f}" y="{fz(28)-18:.1f}">PWR</text>
  <text class="lbl" x="{fx(64)-11:.1f}" y="{fz(28)-18:.1f}">LOG</text>
  <text class="lbl" x="{fx(76)-14:.1f}" y="{fz(28)-18:.1f}">CART</text>
  <text class="dimtxt" x="{fx(64)-34:.1f}" y="{fz(28)+30:.1f}">3x 5.2 mm LEDs</text>

  <rect class="cutout" x="{fx(104-15.5/2):.1f}" y="{fz(28+4):.1f}" width="{15.5*s:.1f}" height="{8.0*s:.1f}" />
  <text class="lbl" x="{fx(104)-28:.1f}" y="{fz(28)+38:.1f}">CARTRIDGE</text>
  <text class="dimtxt" x="{fx(104)-30:.1f}" y="{fz(28)+52:.1f}">15.5x8.0 mm</text>

  <rect class="cutout" x="{fx(140-31.0/2):.1f}" y="{fz(28+6.25):.1f}" width="{31.0*s:.1f}" height="{12.5*s:.1f}" />
  <text class="lbl" x="{fx(140)-30:.1f}" y="{fz(28)+38:.1f}">EXO CAN DB9</text>
  <text class="dimtxt" x="{fx(140)-34:.1f}" y="{fz(28)+52:.1f}">31.0x12.5 mm</text>

  <circle class="cutout" cx="{fx(174):.1f}" cy="{fz(28):.1f}" r="{6.1*s:.1f}" />
  <text class="lbl" x="{fx(174)-24:.1f}" y="{fz(28)+38:.1f}">12-24V DC</text>
  <text class="dimtxt" x="{fx(174)-22:.1f}" y="{fz(28)+52:.1f}">12.2 mm</text>

  <!-- Dimensions Panel 1 -->
  <line class="dim" x1="{fx(0):.1f}" y1="{fz(0)+32:.1f}" x2="{fx(200):.1f}" y2="{fz(0)+32:.1f}" />
  <text class="dimtxt" x="{fx(100)-48:.1f}" y="{fz(0)+48:.1f}">OUTER WIDTH: 200.0 mm</text>
  <text class="dimtxt" x="{fx(0)+6:.1f}" y="{fz(57)-4:.1f}">LID Z=57..60 mm</text>
  <text class="note" x="50" y="454">Cutout X centers: 28, 52, 64, 76, 104, 140, 174 mm | Wall: 3.0 mm | Material: PETG / ABS / Anodized Aluminum</text>

  <!-- Panel 2: Top Internal Layout -->
  <rect class="panel" x="710" y="74" width="660" height="450" />
  <text class="ptitle" x="730" y="102">2. TOP INTERNAL LAYOUT (200 x 150 mm, RPi 4B + CAN HAT + Murata Buck)</text>
  <rect class="wall" x="{tx(0):.1f}" y="{ty(150):.1f}" width="{200*s:.1f}" height="{150*s:.1f}" />
  <rect class="cavity" x="{tx(3):.1f}" y="{ty(147):.1f}" width="{194*s:.1f}" height="{144*s:.1f}" />

  <!-- Corner bosses -->
  <circle class="boss" cx="{tx(9):.1f}" cy="{ty(9):.1f}" r="{4.5*s:.1f}" />
  <circle class="boss" cx="{tx(191):.1f}" cy="{ty(9):.1f}" r="{4.5*s:.1f}" />
  <circle class="boss" cx="{tx(9):.1f}" cy="{ty(141):.1f}" r="{4.5*s:.1f}" />
  <circle class="boss" cx="{tx(191):.1f}" cy="{ty(141):.1f}" r="{4.5*s:.1f}" />

  <!-- Bottom cart-mount slots -->
  <rect class="slot" x="{tx(35):.1f}" y="{ty(48):.1f}" width="{20*s:.1f}" height="{6*s:.1f}" />
  <rect class="slot" x="{tx(145):.1f}" y="{ty(48):.1f}" width="{20*s:.1f}" height="{6*s:.1f}" />
  <text class="dimtxt" x="{tx(35)-6:.1f}" y="{ty(42)+14:.1f}">SLOT (45,45)</text>
  <text class="dimtxt" x="{tx(145)-10:.1f}" y="{ty(42)+14:.1f}">SLOT (155,45)</text>

  <!-- RPi 4B 56x85 rotated -->
  <rect class="rpi" x="{tx(43):.1f}" y="{ty(144):.1f}" width="{56*s:.1f}" height="{85*s:.1f}" />
  <rect class="hat" x="{tx(43):.1f}" y="{ty(124):.1f}" width="{56*s:.1f}" height="{65*s:.1f}" />
  <circle cx="{tx(46.5):.1f}" cy="{ty(62.5):.1f}" r="{3*s:.1f}" fill="#15803d" />
  <circle cx="{tx(95.5):.1f}" cy="{ty(62.5):.1f}" r="{3*s:.1f}" fill="#15803d" />
  <circle cx="{tx(46.5):.1f}" cy="{ty(120.5):.1f}" r="{3*s:.1f}" fill="#15803d" />
  <circle cx="{tx(95.5):.1f}" cy="{ty(120.5):.1f}" r="{3*s:.1f}" fill="#15803d" />
  <text class="lbl" x="{tx(48):.1f}" y="{ty(102):.1f}">RPi 4B (56x85)</text>
  <text class="lbl" x="{tx(48):.1f}" y="{ty(88):.1f}">CAN HAT Z=21..39</text>

  <!-- Rear RJ45 cutout -->
  <rect class="cutout" x="{tx(88.5-8.5):.1f}" y="{ty(150):.1f}" width="{17*s:.1f}" height="{3*s:.1f}" />
  <text class="dimtxt" x="{tx(88.5)-38:.1f}" y="{ty(150)-6:.1f}">REAR RJ45 X=88.5, Z=19.0</text>

  <!-- Murata DC/DC Buck -->
  <rect class="murata" x="{tx(125):.1f}" y="{ty(107):.1f}" width="{35*s:.1f}" height="{22*s:.1f}" />
  <text class="lbl" x="{tx(127):.1f}" y="{ty(95):.1f}">Murata</text>
  <text class="dimtxt" x="{tx(126):.1f}" y="{ty(80):.1f}">35x22 Z=3..24</text>

  <text class="dimtxt" x="{tx(5):.1f}" y="{ty(0)+16:.1f}">FRONT PANEL (Y = 0..3 mm)</text>

  <!-- Panel 3: Side Profile -->
  <rect class="panel" x="30" y="510" width="650" height="420" />
  <text class="ptitle" x="50" y="538">3. SIDE SECTION PROFILE (Y = 0..150 mm, Z = 0..60 mm Stackup)</text>
  <rect class="wall" x="{side_y(0):.1f}" y="{side_z(60):.1f}" width="{150*sy_scale:.1f}" height="{60*s:.1f}" />
  <rect class="cavity" x="{side_y(3):.1f}" y="{side_z(57):.1f}" width="{144*sy_scale:.1f}" height="{54*s:.1f}" />
  <!-- Lid lip -->
  <rect fill="#cbd5e1" stroke="#475569" stroke-width="1" x="{side_y(3.4):.1f}" y="{side_z(57):.1f}" width="{2.0*sy_scale:.1f}" height="{3.0*s:.1f}" />
  <rect fill="#cbd5e1" stroke="#475569" stroke-width="1" x="{side_y(144.6):.1f}" y="{side_z(57):.1f}" width="{2.0*sy_scale:.1f}" height="{3.0*s:.1f}" />
  <!-- RPi stackup -->
  <rect fill="#94a3b8" x="{side_y(62.5):.1f}" y="{side_z(9):.1f}" width="{6*sy_scale:.1f}" height="{6*s:.1f}" />
  <rect fill="#94a3b8" x="{side_y(120.5):.1f}" y="{side_z(9):.1f}" width="{6*sy_scale:.1f}" height="{6*s:.1f}" />
  <rect class="rpi" x="{side_y(59):.1f}" y="{side_z(11):.1f}" width="{85*sy_scale:.1f}" height="{2*s:.1f}" />
  <rect class="hat" x="{side_y(59):.1f}" y="{side_z(39):.1f}" width="{65*sy_scale:.1f}" height="{18*s:.1f}" />
  <rect class="murata" x="{side_y(85):.1f}" y="{side_z(24):.1f}" width="{22*sy_scale:.1f}" height="{21*s:.1f}" />
  <!-- Front & Rear cutouts in side view -->
  <rect class="cutout" x="{side_y(0):.1f}" y="{side_z(34.25):.1f}" width="{3*sy_scale:.1f}" height="{12.5*s:.1f}" />
  <rect class="cutout" x="{side_y(147):.1f}" y="{side_z(26.25):.1f}" width="{3*sy_scale:.1f}" height="{14.5*s:.1f}" />

  <text class="lbl" x="{side_y(62):.1f}" y="{side_z(30):.1f}">CAN HAT (Z=21..39)</text>
  <text class="dimtxt" x="{side_y(62):.1f}" y="{side_z(46):.1f}">Headroom to lip: 15.0 mm (Z=39..54)</text>
  <text class="lbl" x="{side_y(8):.1f}" y="{side_z(14):.1f}">6 mm standoffs (Z=3..9)</text>
  <text class="dimtxt" x="{side_y(0):.1f}" y="{side_z(0)+24:.1f}">Y = 0 (Front)</text>
  <text class="dimtxt" x="{side_y(135):.1f}" y="{side_z(0)+24:.1f}">Y = 150 (Rear RJ45 Z=19)</text>
  <text class="note" x="50" y="885">Body: Z in [0, 57] | Lid Top: Z in [57, 60] | Notched Lip: Z in [54, 57] | Corner M3 Bosses: (9,9),(191,9),(9,141),(191,141)</text>

  <!-- Panel 4: CiA 303-1 DB9 Pinout -->
  <rect class="panel" x="710" y="545" width="660" height="385" />
  <text class="ptitle" x="730" y="575">4. CiA 303-1 DB9 FEMALE CAN PINOUT &amp; HARNESS SPEC</text>
  <polygon class="pinbox" points="800,610 1280,610 1255,755 825,755" />

  <!-- Top row: Pins 1..5 -->
  <circle class="pin-nc" cx="860" cy="655" r="20" />
  <text class="lbl" x="856" y="659">1</text>
  <text class="note" x="844" y="690">NC</text>

  <circle class="pin-active" cx="950" cy="655" r="20" />
  <text class="lbl" x="946" y="659" fill="#ffffff">2</text>
  <text class="dimtxt" x="932" y="690">CAN_L</text>

  <circle class="pin-gnd" cx="1040" cy="655" r="20" />
  <text class="lbl" x="1036" y="659" fill="#ffffff">3</text>
  <text class="dimtxt" x="1028" y="690">GND</text>

  <circle class="pin-nc" cx="1130" cy="655" r="20" />
  <text class="lbl" x="1126" y="659">4</text>
  <text class="note" x="1116" y="690">NC</text>

  <circle class="pin-nc" cx="1220" cy="655" r="20" />
  <text class="lbl" x="1216" y="659">5</text>
  <text class="note" x="1200" y="690">SHLD</text>

  <!-- Bottom row: Pins 6..9 -->
  <circle class="pin-nc" cx="905" cy="718" r="20" />
  <text class="lbl" x="901" y="722">6</text>

  <circle class="pin-active" cx="995" cy="718" r="20" />
  <text class="lbl" x="991" y="722" fill="#ffffff">7</text>
  <text class="dimtxt" x="977" y="750">CAN_H</text>

  <circle class="pin-nc" cx="1085" cy="718" r="20" />
  <text class="lbl" x="1081" y="722">8</text>

  <circle class="pin-nc" cx="1175" cy="718" r="20" />
  <text class="lbl" x="1171" y="722">9</text>

  <text class="note" x="735" y="792">CAN Mode: 500 kbps CAN 2.0A, strictly receive-only (ip link set can0 type can bitrate 500000 listen-only on)</text>
  <text class="note" x="735" y="814">Termination: 120 Ohm switchable jumper on Waveshare RS485 CAN HAT (enable only at bus end)</text>
  <text class="note" x="735" y="836">CAN IDs: 0x100 (Angle/Vel), 0x101 (Torque/Current), 0x102 (Gait Phase), 0x103 (Assist Mode), 0x10F (Clock), 0x1FF (Fault/Seq)</text>
  <text class="note" x="735" y="858">Front Panel GPIO: GPIO17=POWER LED, GPIO27=LOG LED, GPIO22=CART LED, GPIO5=Momentary Pushbutton (330-1k Ohm series R)</text>
  <text class="note" x="735" y="880">Power: 5.5 x 2.1 mm DC Barrel Jack (12-24V DC / IEC60601-1 19V Medical PSU) -> Murata OKI-78SR-5/3.0 (5V 3A regulated)</text>
</svg>
"""
    return svg


def main() -> int:
    body = build_body_mesh()
    b_open, b_non, b_vol = body.verify_manifold("am1_enclosure_body")
    body_path = OUT_DIR / "am1_enclosure_body.stl"
    body.write_ascii_stl(body_path, "am1_enclosure_body")

    lid = build_lid_mesh()
    l_open, l_non, l_vol = lid.verify_manifold("am1_enclosure_lid")
    lid_path = OUT_DIR / "am1_enclosure_lid.stl"
    lid.write_ascii_stl(lid_path, "am1_enclosure_lid")

    svg_path = OUT_DIR / "am1_blueprint.svg"
    svg_path.write_text(build_blueprint_svg(), encoding="utf-8")

    print(
        f"Generated {body_path.name}: tris={len(body.tris)}, open_edges={b_open}, "
        f"non_manifold={b_non}, volume_mm3={b_vol:.2f}"
    )
    print(
        f"Generated {lid_path.name}: tris={len(lid.tris)}, open_edges={l_open}, "
        f"non_manifold={l_non}, volume_mm3={l_vol:.2f}"
    )
    print(f"Generated {svg_path.name}: bytes={svg_path.stat().st_size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
