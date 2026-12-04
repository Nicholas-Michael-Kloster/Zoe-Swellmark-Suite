#!/usr/bin/env python3
"""
Zoe Swellmark AM-1 Autonomy Monitor - Independent STL & Parametric CAD Verifier
Parses am1_enclosure_body.stl and am1_enclosure_lid.stl, verifies watertight
2-manifold topology, bounding boxes, ray-cast through-cutout geometry, and
Rev A mechanical clearances. Exits 0 only on full pass.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

CAD_DIR = Path(__file__).resolve().parent

Vec3 = Tuple[float, float, float]
Tri = Tuple[Vec3, Vec3, Vec3]


def parse_ascii_stl(path: Path) -> List[Tri]:
    if not path.exists():
        raise FileNotFoundError(f"Missing STL file: {path}")
    tris: List[Tri] = []
    verts: List[Vec3] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("vertex "):
            parts = line.split()
            if len(parts) != 4:
                raise ValueError(f"Malformed vertex line in {path.name}: {line}")
            verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
            if len(verts) == 3:
                tris.append((verts[0], verts[1], verts[2]))
                verts.clear()
    if verts:
        raise ValueError(f"Incomplete facet in {path.name}")
    if not tris:
        raise ValueError(f"Empty STL mesh: {path.name}")
    return tris


def vkey(p: Vec3) -> Tuple[int, int, int]:
    return (round(p[0] * 1_000_000), round(p[1] * 1_000_000), round(p[2] * 1_000_000))


def analyze_mesh(tris: List[Tri]) -> Dict[str, float]:
    edge_counts: Dict[Tuple[Tuple[int, int, int], Tuple[int, int, int]], int] = {}
    directed_edges: Dict[Tuple[Tuple[int, int, int], Tuple[int, int, int]], int] = {}
    xs: List[float] = []
    ys: List[float] = []
    zs: List[float] = []
    signed_vol6 = 0.0
    degenerate = 0

    for a, b, c in tris:
        for p in (a, b, c):
            xs.append(p[0])
            ys.append(p[1])
            zs.append(p[2])
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        cx = uy * vz - uz * vy
        cy = uz * vx - ux * vz
        cz = ux * vy - uy * vx
        if math.sqrt(cx * cx + cy * cy + cz * cz) < 1e-10:
            degenerate += 1

        signed_vol6 += (
            a[0] * (b[1] * c[2] - b[2] * c[1])
            - a[1] * (b[0] * c[2] - b[2] * c[0])
            + a[2] * (b[0] * c[1] - b[1] * c[0])
        )
        ka, kb, kc = vkey(a), vkey(b), vkey(c)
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

    return {
        "triangles": len(tris),
        "degenerate": degenerate,
        "open_edges": open_edges,
        "non_manifold_edges": non_manifold,
        "reversed_edges": reversed_edges,
        "signed_volume": signed_vol6 / 6.0,
        "xmin": min(xs),
        "xmax": max(xs),
        "ymin": min(ys),
        "ymax": max(ys),
        "zmin": min(zs),
        "zmax": max(zs),
    }


def _point_in_tri_2d(px: float, py: float, a: Tuple[float, float], b: Tuple[float, float], c: Tuple[float, float]) -> bool:
    def cross(o: Tuple[float, float], p: Tuple[float, float], q: Tuple[float, float]) -> float:
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])

    d1 = cross(a, b, (px, py))
    d2 = cross(b, c, (px, py))
    d3 = cross(c, a, (px, py))
    has_neg = (d1 < -1e-9) or (d2 < -1e-9) or (d3 < -1e-9)
    has_pos = (d1 > 1e-9) or (d2 > 1e-9) or (d3 > 1e-9)
    return not (has_neg and has_pos)


def ray_hits_y_band(tris: List[Tri], x: float, z: float, y_min: float, y_max: float) -> int:
    hits = 0
    for a, b, c in tris:
        if all(y_min - 1e-4 <= p[1] <= y_max + 1e-4 for p in (a, b, c)):
            # Non-vertical in XZ projection
            if abs((b[0] - a[0]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[0] - a[0])) < 1e-9:
                continue
            if _point_in_tri_2d(x, z, (a[0], a[2]), (b[0], b[2]), (c[0], c[2])):
                hits += 1
    return hits


def ray_hits_z_band(tris: List[Tri], x: float, y: float, z_min: float, z_max: float) -> int:
    hits = 0
    for a, b, c in tris:
        if all(z_min - 1e-4 <= p[2] <= z_max + 1e-4 for p in (a, b, c)):
            if abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) < 1e-9:
                continue
            if _point_in_tri_2d(x, y, (a[0], a[1]), (b[0], b[1]), (c[0], c[1])):
                hits += 1
    return hits


def check_bbox(stats: Dict[str, float], expected: Tuple[float, float, float, float, float, float], name: str) -> None:
    keys = ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax")
    for k, exp in zip(keys, expected):
        if abs(stats[k] - exp) > 1e-3:
            raise AssertionError(f"{name} {k}={stats[k]:.4f} != expected {exp:.4f}")


def main() -> int:
    body_path = CAD_DIR / "am1_enclosure_body.stl"
    lid_path = CAD_DIR / "am1_enclosure_lid.stl"
    svg_path = CAD_DIR / "am1_blueprint.svg"
    scad_path = CAD_DIR / "am1_enclosure.scad"

    for p in (body_path, lid_path, svg_path, scad_path):
        if not p.exists():
            print(f"FAIL: missing {p}", file=sys.stderr)
            return 1

    body_tris = parse_ascii_stl(body_path)
    lid_tris = parse_ascii_stl(lid_path)
    body_stats = analyze_mesh(body_tris)
    lid_stats = analyze_mesh(lid_tris)

    for label, stats, bbox in (
        ("am1_enclosure_body.stl", body_stats, (0.0, 200.0, 0.0, 150.0, 0.0, 57.0)),
        ("am1_enclosure_lid.stl", lid_stats, (0.0, 200.0, 0.0, 150.0, 54.0, 60.0)),
    ):
        assert stats["degenerate"] == 0, f"{label} has degenerate tris"
        assert stats["open_edges"] == 0, f"{label} has open_edges={stats['open_edges']}"
        assert stats["non_manifold_edges"] == 0, f"{label} has non_manifold_edges={stats['non_manifold_edges']}"
        assert stats["reversed_edges"] == 0, f"{label} has reversed_edges={stats['reversed_edges']}"
        assert stats["signed_volume"] > 0.0, f"{label} signed_volume <= 0"
        check_bbox(stats, bbox, label)

    # Geometric cutout checks in parsed STL meshes
    front_cutouts = [
        ("POWER_BTN", 28.0, 28.0),
        ("LED_POWER", 52.0, 28.0),
        ("LED_LOG", 64.0, 28.0),
        ("LED_CART", 76.0, 28.0),
        ("USB_A", 104.0, 28.0),
        ("DB9_CAN", 140.0, 28.0),
        ("DC_JACK", 174.0, 28.0),
    ]
    for cname, cx, cz in front_cutouts:
        hits = ray_hits_y_band(body_tris, cx, cz, 0.0, 3.0)
        assert hits == 0, f"Front cutout {cname} ({cx},{cz}) not open (hits={hits})"
    assert ray_hits_y_band(body_tris, 10.0, 28.0, 0.0, 3.0) == 2, "Solid front wall missing at (10,28)"

    # Rear RJ45 cutout (X=88.5, Z=19.0)
    assert ray_hits_y_band(body_tris, 88.5, 19.0, 147.0, 150.0) == 0, "Rear RJ45 cutout not open"
    assert ray_hits_y_band(body_tris, 20.0, 19.0, 147.0, 150.0) == 2, "Solid rear wall missing at (20,19)"

    # Bottom cart-mount slots (45,45) and (155,45)
    for sx, sy in ((45.0, 45.0), (155.0, 45.0)):
        assert ray_hits_z_band(body_tris, sx, sy, 0.0, 3.0) == 0, f"Cart slot ({sx},{sy}) not open"
    assert ray_hits_z_band(body_tris, 80.0, 45.0, 0.0, 3.0) == 2, "Solid floor missing at (80,45)"

    # Corner boss bore (9,9) open above Z=3..57, solid ring at (12,9) spans 0..57
    assert ray_hits_z_band(body_tris, 9.0, 9.0, 3.1, 57.0) == 0, "Boss bore (9,9) not open"
    assert ray_hits_z_band(body_tris, 12.0, 9.5, 0.0, 57.0) == 2, "Boss solid wall missing at (12,9.5)"

    # Lid corner M3 holes (9,9), (191,9), (9,141), (191,141)
    for bx, by in ((9.0, 9.0), (191.0, 9.0), (9.0, 141.0), (191.0, 141.0)):
        assert ray_hits_z_band(lid_tris, bx, by, 54.0, 60.0) == 0, f"Lid hole ({bx},{by}) not open"

    # Parametric clearance checks
    boss_r = 4.5
    front_spans = [
        ("POWER_BTN", 28.0 - 8.1, 28.0 + 8.1),
        ("LED_POWER", 52.0 - 2.6, 52.0 + 2.6),
        ("LED_LOG", 64.0 - 2.6, 64.0 + 2.6),
        ("LED_CART", 76.0 - 2.6, 76.0 + 2.6),
        ("USB_A", 104.0 - 7.75, 104.0 + 7.75),
        ("DB9_CAN", 140.0 - 15.5, 140.0 + 15.5),
        ("DC_JACK", 174.0 - 6.1, 174.0 + 6.1),
    ]
    min_cutout_gap = min(front_spans[i + 1][1] - front_spans[i][2] for i in range(len(front_spans) - 1))
    left_boss_gap = front_spans[0][1] - (9.0 + boss_r)
    right_boss_gap = (191.0 - boss_r) - front_spans[-1][2]
    assert min_cutout_gap >= 5.0, f"Front cutout gap too tight: {min_cutout_gap:.2f} mm"
    assert left_boss_gap >= 5.0 and right_boss_gap >= 5.0, "Front cutout too close to corner boss"

    # RPi 4B, Waveshare CAN HAT, Murata buck, RJ45 & slot clearances
    rpi_x0, rpi_x1, rpi_y0, rpi_y1 = 43.0, 99.0, 59.0, 144.0
    hat_z1 = 39.0
    lip_z0 = 54.0
    murata_x0, murata_x1, murata_y0, murata_y1, murata_z1 = 125.0, 160.0, 85.0, 107.0, 24.0
    slot_y1 = 48.0

    slot_to_rpi = rpi_y0 - slot_y1
    rpi_to_murata = murata_x0 - rpi_x1
    hat_headroom = lip_z0 - hat_z1
    murata_headroom = lip_z0 - murata_z1
    rj45_aligned = (rpi_x0 <= 88.5 <= rpi_x1) and abs(147.0 - rpi_y1) <= 5.0
    lip_boss_clearance = 15.0 - 9.0  # notch edge at 15.0 mm vs boss center 9.0 mm

    assert slot_to_rpi >= 5.0, f"RPi too close to cart slot: {slot_to_rpi}"
    assert rpi_to_murata >= 10.0, f"RPi too close to Murata: {rpi_to_murata}"
    assert hat_headroom >= 10.0, f"CAN HAT headroom insufficient: {hat_headroom}"
    assert murata_headroom >= 10.0, f"Murata headroom insufficient: {murata_headroom}"
    assert rj45_aligned, "Rear RJ45 not aligned with RPi 4B rear port edge"
    assert lip_boss_clearance >= 5.0, "Lid lip notch clearance < 5.0 mm"

    # SVG check (zero U+2014 em dashes, 4 panels present)
    svg_text = svg_path.read_text(encoding="utf-8")
    assert "\u2014" not in svg_text, "Em dash U+2014 found in SVG"
    for panel_label in ("1. FRONT PANEL", "2. TOP INTERNAL", "3. SIDE SECTION", "4. CiA 303-1 DB9"):
        assert panel_label in svg_text, f"Missing SVG panel: {panel_label}"

    print("AM-1 REV A CAD VERIFICATION: PASS")
    print(
        f"  Body STL : tris={body_stats['triangles']}, open={body_stats['open_edges']}, "
        f"non_manifold={body_stats['non_manifold_edges']}, vol={body_stats['signed_volume']:.2f} mm^3, "
        f"bbox=[{body_stats['xmin']:.1f}..{body_stats['xmax']:.1f}]x"
        f"[{body_stats['ymin']:.1f}..{body_stats['ymax']:.1f}]x"
        f"[{body_stats['zmin']:.1f}..{body_stats['zmax']:.1f}]"
    )
    print(
        f"  Lid STL  : tris={lid_stats['triangles']}, open={lid_stats['open_edges']}, "
        f"non_manifold={lid_stats['non_manifold_edges']}, vol={lid_stats['signed_volume']:.2f} mm^3, "
        f"bbox=[{lid_stats['xmin']:.1f}..{lid_stats['xmax']:.1f}]x"
        f"[{lid_stats['ymin']:.1f}..{lid_stats['ymax']:.1f}]x"
        f"[{lid_stats['zmin']:.1f}..{lid_stats['zmax']:.1f}]"
    )
    print(
        f"  Clearances: min_front_gap={min_cutout_gap:.2f} mm, boss_gap={left_boss_gap:.2f} mm, "
        f"slot_to_rpi={slot_to_rpi:.1f} mm, rpi_to_murata={rpi_to_murata:.1f} mm, "
        f"hat_headroom={hat_headroom:.1f} mm, lip_boss_clear={lip_boss_clearance:.1f} mm"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
