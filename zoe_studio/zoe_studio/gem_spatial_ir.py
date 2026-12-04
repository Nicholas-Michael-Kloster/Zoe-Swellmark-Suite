"""Clean-room GEM Frame/Camera Spatial IR schema, geometry verifier, and SVG emitter."""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import html
import json
import math
from typing import Any

from .constants import FRAMING_PRESETS, GEM_SPATIAL_IR_VERSION

VDI_MIN_COORD = -32768.0
VDI_MAX_COORD = 32767.0
MAX_OBJECTS = 256
MAX_POINTS_PER_OBJECT = 512
MAX_TOTAL_POINTS = 4096
MAX_CONSTRAINTS = 256
MAX_ID_LEN = 96
MAX_TEXT_LEN = 512

ALLOWED_ROOT_FIELDS: frozenset[str] = frozenset({
    "schema_version",
    "id",
    "canvas",
    "objects",
    "constraints",
    "framing",
    "camera_rect",
    "metadata",
})

ALLOWED_OBJECT_TYPES: frozenset[str] = frozenset({
    "rectangle",
    "polygon",
    "polyline",
    "line",
    "ellipse",
    "text",
})

ALLOWED_OBJECT_FIELDS: frozenset[str] = frozenset({
    "id",
    "type",
    "bounds",
    "points",
    "x",
    "y",
    "text",
    "size",
    "fill",
    "stroke",
    "width",
    "role",
})

ALLOWED_CONSTRAINT_TYPES: frozenset[str] = frozenset({
    "contains",
    "touches",
    "symmetric",
    "aligned",
    "inside_canvas",
    "nonoverlap",
    "connected",
})


class SpatialIRError(ValueError):
    """Raised when a Spatial IR document is malformed or violates bounds."""


def _is_finite_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(float(val))


def _check_coord(name: str, val: Any) -> float:
    if not _is_finite_number(val):
        raise SpatialIRError(f"{name} must be a finite number, got {val!r}")
    f = float(val)
    if f < VDI_MIN_COORD or f > VDI_MAX_COORD:
        raise SpatialIRError(f"{name}={f} outside signed VDI coordinate range [{VDI_MIN_COORD}, {VDI_MAX_COORD}]")
    return f


def _validate_id(label: str, raw: Any) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise SpatialIRError(f"{label} must be a non-empty string")
    s = raw.strip()
    if len(s) > MAX_ID_LEN:
        raise SpatialIRError(f"{label} exceeds max length {MAX_ID_LEN}")
    return s


def validate_spatial_ir(doc: dict[str, Any]) -> dict[str, Any]:
    """Validate structure, types, fields, and numeric bounds of a GEM Spatial IR document."""
    if not isinstance(doc, dict):
        raise SpatialIRError("Spatial IR document must be a JSON object")

    unknown_root = set(doc.keys()) - ALLOWED_ROOT_FIELDS
    if unknown_root:
        raise SpatialIRError(f"Unknown root fields in Spatial IR: {sorted(unknown_root)}")

    if doc.get("schema_version") != GEM_SPATIAL_IR_VERSION:
        raise SpatialIRError(f"Unsupported schema_version: {doc.get('schema_version')!r}")

    _validate_id("scene.id", doc.get("id"))

    canvas = doc.get("canvas")
    if not isinstance(canvas, dict):
        raise SpatialIRError("canvas must be an object with width and height")
    if set(canvas.keys()) - {"width", "height"}:
        raise SpatialIRError(f"Unknown canvas fields: {sorted(set(canvas.keys()) - {'width', 'height'})}")
    cw = _check_coord("canvas.width", canvas.get("width"))
    ch = _check_coord("canvas.height", canvas.get("height"))
    if cw <= 0 or ch <= 0:
        raise SpatialIRError("canvas width and height must be positive")

    raw_objects = doc.get("objects")
    if not isinstance(raw_objects, list):
        raise SpatialIRError("objects must be a list")
    if len(raw_objects) > MAX_OBJECTS:
        raise SpatialIRError(f"Too many objects ({len(raw_objects)} > {MAX_OBJECTS})")

    seen_ids: set[str] = set()
    total_points = 0
    for idx, obj in enumerate(raw_objects):
        if not isinstance(obj, dict):
            raise SpatialIRError(f"objects[{idx}] must be an object")
        unknown_obj = set(obj.keys()) - ALLOWED_OBJECT_FIELDS
        if unknown_obj:
            raise SpatialIRError(f"Unknown fields in object {idx}: {sorted(unknown_obj)}")
        oid = _validate_id(f"objects[{idx}].id", obj.get("id"))
        if oid in seen_ids:
            raise SpatialIRError(f"Duplicate object id: {oid!r}")
        seen_ids.add(oid)

        otype = obj.get("type")
        if otype not in ALLOWED_OBJECT_TYPES:
            raise SpatialIRError(f"Unsupported object type {otype!r} on {oid!r}")

        if otype in ("rectangle", "ellipse"):
            bounds = obj.get("bounds")
            if not isinstance(bounds, (list, tuple)) or len(bounds) != 4:
                raise SpatialIRError(f"{oid} ({otype}) requires bounds [x0, y0, x1, y1]")
            x0, y0, x1, y1 = (_check_coord(f"{oid}.bounds[{i}]", v) for i, v in enumerate(bounds))
            if x1 < x0 or y1 < y0:
                raise SpatialIRError(f"{oid} has inverted bounds {bounds}")
            total_points += 2
        elif otype in ("polygon", "polyline", "line"):
            pts = obj.get("points")
            if not isinstance(pts, (list, tuple)):
                raise SpatialIRError(f"{oid} ({otype}) requires points list")
            min_pts = 3 if otype == "polygon" else 2
            if len(pts) < min_pts or len(pts) > MAX_POINTS_PER_OBJECT:
                raise SpatialIRError(f"{oid} ({otype}) point count {len(pts)} invalid")
            if otype == "line" and len(pts) != 2:
                raise SpatialIRError(f"{oid} (line) must have exactly 2 points")
            for p_idx, pt in enumerate(pts):
                if not isinstance(pt, (list, tuple)) or len(pt) != 2:
                    raise SpatialIRError(f"{oid}.points[{p_idx}] must be [x, y]")
                _check_coord(f"{oid}.points[{p_idx}][0]", pt[0])
                _check_coord(f"{oid}.points[{p_idx}][1]", pt[1])
            total_points += len(pts)
        elif otype == "text":
            _check_coord(f"{oid}.x", obj.get("x"))
            _check_coord(f"{oid}.y", obj.get("y"))
            txt = obj.get("text", "")
            if not isinstance(txt, str) or len(txt) > MAX_TEXT_LEN:
                raise SpatialIRError(f"{oid}.text invalid or exceeds {MAX_TEXT_LEN} chars")
            size = obj.get("size", 240)
            sz = _check_coord(f"{oid}.size", size)
            if sz <= 0:
                raise SpatialIRError(f"{oid}.size must be positive")
            total_points += 1

        if "width" in obj:
            w = _check_coord(f"{oid}.width", obj["width"])
            if w < 0:
                raise SpatialIRError(f"{oid}.width must be >= 0")

    if total_points > MAX_TOTAL_POINTS:
        raise SpatialIRError(f"Total points {total_points} exceeds limit {MAX_TOTAL_POINTS}")

    if "camera_rect" in doc and doc["camera_rect"] is not None:
        cr = doc["camera_rect"]
        if not isinstance(cr, (list, tuple)) or len(cr) != 4:
            raise SpatialIRError("camera_rect must be [x0, y0, x1, y1]")
        cx0, cy0, cx1, cy1 = (_check_coord(f"camera_rect[{i}]", v) for i, v in enumerate(cr))
        if cx1 <= cx0 or cy1 <= cy0:
            raise SpatialIRError("camera_rect must have positive width and height")

    raw_constraints = doc.get("constraints", [])
    if not isinstance(raw_constraints, list):
        raise SpatialIRError("constraints must be a list")
    if len(raw_constraints) > MAX_CONSTRAINTS:
        raise SpatialIRError(f"Too many constraints ({len(raw_constraints)} > {MAX_CONSTRAINTS})")

    for c_idx, c in enumerate(raw_constraints):
        if not isinstance(c, dict):
            raise SpatialIRError(f"constraints[{c_idx}] must be an object")
        ctype = c.get("type")
        if ctype not in ALLOWED_CONSTRAINT_TYPES:
            raise SpatialIRError(f"Unknown constraint type: {ctype!r}")
        if "epsilon" in c:
            eps = _check_coord(f"constraints[{c_idx}].epsilon", c["epsilon"])
            if eps < 0:
                raise SpatialIRError(f"constraints[{c_idx}].epsilon must be >= 0")

    return doc


def object_bounds(obj: dict[str, Any]) -> tuple[float, float, float, float]:
    """Compute axis-aligned bounding box (x0, y0, x1, y1) for any Spatial IR primitive."""
    otype = obj["type"]
    if otype in ("rectangle", "ellipse"):
        x0, y0, x1, y1 = obj["bounds"]
        return (float(x0), float(y0), float(x1), float(y1))
    if otype in ("polygon", "polyline", "line"):
        xs = [float(p[0]) for p in obj["points"]]
        ys = [float(p[1]) for p in obj["points"]]
        return (min(xs), min(ys), max(xs), max(ys))
    if otype == "text":
        x = float(obj["x"])
        y = float(obj["y"])
        size = float(obj.get("size", 240))
        txt = str(obj.get("text", ""))
        est_w = 0.62 * size * max(1, len(txt))
        return (x, y - size, x + est_w, y)
    raise SpatialIRError(f"Unsupported type: {otype!r}")


def _anchor_point(bounds: tuple[float, float, float, float], anchor: str) -> tuple[float, float]:
    x0, y0, x1, y1 = bounds
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    mapping = {
        "center": (cx, cy),
        "left": (x0, cy),
        "right": (x1, cy),
        "top": (cx, y0),
        "bottom": (cx, y1),
        "top-left": (x0, y0),
        "top-right": (x1, y0),
        "bottom-left": (x0, y1),
        "bottom-right": (x1, y1),
    }
    if anchor not in mapping:
        raise SpatialIRError(f"Unknown anchor name: {anchor!r}")
    return mapping[anchor]


def verify_spatial_ir(doc: dict[str, Any]) -> dict[str, Any]:
    """Validate and deterministically verify all geometric constraints on a Spatial IR scene."""
    validate_spatial_ir(doc)
    cw = float(doc["canvas"]["width"])
    ch = float(doc["canvas"]["height"])
    default_eps = min(cw, ch) / 1000.0

    objs_by_id: dict[str, dict[str, Any]] = {o["id"]: o for o in doc["objects"]}
    bounds_by_id: dict[str, tuple[float, float, float, float]] = {
        oid: object_bounds(o) for oid, o in objs_by_id.items()
    }

    def require_obj(oid: Any) -> str:
        if not isinstance(oid, str) or oid not in objs_by_id:
            raise SpatialIRError(f"Constraint references unknown object {oid!r}")
        return oid

    results: list[dict[str, Any]] = []
    all_passed = True

    for idx, c in enumerate(doc.get("constraints", [])):
        ctype = c["type"]
        eps = float(c["epsilon"]) if "epsilon" in c else default_eps
        passed = False
        detail = ""

        if ctype == "contains":
            outer_id = require_obj(c.get("outer"))
            inner_id = require_obj(c.get("inner"))
            ox0, oy0, ox1, oy1 = bounds_by_id[outer_id]
            ix0, iy0, ix1, iy1 = bounds_by_id[inner_id]
            passed = (
                ix0 >= ox0 - eps
                and iy0 >= oy0 - eps
                and ix1 <= ox1 + eps
                and iy1 <= oy1 + eps
            )
            detail = f"{outer_id} contains {inner_id}"

        elif ctype == "inside_canvas":
            target = c.get("object", "*")
            targets = list(objs_by_id.keys()) if target == "*" else [require_obj(target)]
            bad: list[str] = []
            for tid in targets:
                x0, y0, x1, y1 = bounds_by_id[tid]
                if not (x0 >= -eps and y0 >= -eps and x1 <= cw + eps and y1 <= ch + eps):
                    bad.append(tid)
            passed = len(bad) == 0
            detail = "all inside canvas" if passed else f"outside canvas: {bad}"

        elif ctype == "touches":
            a_id = require_obj(c.get("a"))
            b_id = require_obj(c.get("b"))
            ax0, ay0, ax1, ay1 = bounds_by_id[a_id]
            bx0, by0, bx1, by1 = bounds_by_id[b_id]
            horiz_touch = abs(ax1 - bx0) <= eps or abs(bx1 - ax0) <= eps
            vert_span_overlap = min(ay1, by1) - max(ay0, by0) >= -eps
            vert_touch = abs(ay1 - by0) <= eps or abs(by1 - ay0) <= eps
            horiz_span_overlap = min(ax1, bx1) - max(ax0, bx0) >= -eps
            passed = (horiz_touch and vert_span_overlap) or (vert_touch and horiz_span_overlap)
            detail = f"{a_id} touches {b_id}"

        elif ctype == "nonoverlap":
            a_id = require_obj(c.get("a"))
            b_id = require_obj(c.get("b"))
            ax0, ay0, ax1, ay1 = bounds_by_id[a_id]
            bx0, by0, bx1, by1 = bounds_by_id[b_id]
            ix = min(ax1, bx1) - max(ax0, bx0)
            iy = min(ay1, by1) - max(ay0, by0)
            passed = not (ix > eps and iy > eps)
            detail = f"{a_id} nonoverlap {b_id} (ix={ix:.2f}, iy={iy:.2f})"

        elif ctype == "symmetric":
            a_id = require_obj(c.get("a"))
            b_id = require_obj(c.get("b"))
            axis = c.get("axis", "x")
            if axis not in ("x", "y"):
                raise SpatialIRError(f"symmetric axis must be 'x' or 'y', got {axis!r}")
            ax0, ay0, ax1, ay1 = bounds_by_id[a_id]
            bx0, by0, bx1, by1 = bounds_by_id[b_id]
            aw, ah = ax1 - ax0, ay1 - ay0
            bw, bh = bx1 - bx0, by1 - by0
            acx, acy = (ax0 + ax1) * 0.5, (ay0 + ay1) * 0.5
            bcx, bcy = (bx0 + bx1) * 0.5, (by0 + by1) * 0.5
            size_match = abs(aw - bw) <= eps and abs(ah - bh) <= eps
            if axis == "x":
                center = float(c["center"]) if "center" in c else cw * 0.5
                passed = size_match and abs((acx + bcx) * 0.5 - center) <= eps and abs(acy - bcy) <= eps
            else:
                center = float(c["center"]) if "center" in c else ch * 0.5
                passed = size_match and abs((acy + bcy) * 0.5 - center) <= eps and abs(acx - bcx) <= eps
            detail = f"{a_id} symmetric {b_id} around {axis}={center:.1f}"

        elif ctype == "aligned":
            a_id = require_obj(c.get("a"))
            b_id = require_obj(c.get("b"))
            edge = c.get("edge", "cy")
            ax0, ay0, ax1, ay1 = bounds_by_id[a_id]
            bx0, by0, bx1, by1 = bounds_by_id[b_id]
            coord_map_a = {"left": ax0, "right": ax1, "top": ay0, "bottom": ay1, "cx": (ax0 + ax1) * 0.5, "cy": (ay0 + ay1) * 0.5}
            coord_map_b = {"left": bx0, "right": bx1, "top": by0, "bottom": by1, "cx": (bx0 + bx1) * 0.5, "cy": (by0 + by1) * 0.5}
            if edge not in coord_map_a:
                raise SpatialIRError(f"aligned edge invalid: {edge!r}")
            passed = abs(coord_map_a[edge] - coord_map_b[edge]) <= eps
            detail = f"{a_id} aligned {b_id} on {edge}"

        elif ctype == "connected":
            line_id = require_obj(c.get("line"))
            target_id = require_obj(c.get("target"))
            line_obj = objs_by_id[line_id]
            if line_obj["type"] not in ("line", "polyline"):
                raise SpatialIRError(f"connected.line {line_id!r} must be a line or polyline")
            pts = line_obj["points"]
            p_start = (float(pts[0][0]), float(pts[0][1]))
            p_end = (float(pts[-1][0]), float(pts[-1][1]))
            anchor_name = c.get("anchor", "center")
            tx, ty = _anchor_point(bounds_by_id[target_id], anchor_name)
            d_start = math.hypot(p_start[0] - tx, p_start[1] - ty)
            d_end = math.hypot(p_end[0] - tx, p_end[1] - ty)
            passed = min(d_start, d_end) <= eps
            detail = f"{line_id} connected to {target_id}.{anchor_name}"

        if not passed:
            all_passed = False
        results.append({
            "index": idx,
            "type": ctype,
            "passed": passed,
            "epsilon": round(eps, 4),
            "detail": detail,
        })

    return {
        "scene_id": doc["id"],
        "schema_version": GEM_SPATIAL_IR_VERSION,
        "passed": all_passed,
        "checked_count": len(results),
        "failed_count": sum(1 for r in results if not r["passed"]),
        "results": results,
    }


def build_framing_ir(
    scene_id: str,
    framing: str = "folio-spread",
    margins: dict[str, float] | None = None,
    palette: dict[str, str] | None = None,
    anchor: dict[str, float] | None = None,
    camera_rect: list[float] | tuple[float, float, float, float] | None = None,
    title: str = "GEM Spatial Study",
    caption: str = "",
) -> dict[str, Any]:
    """Build a verified GEM Spatial IR document for a framing preset and style tokens."""
    preset_key = framing if framing in FRAMING_PRESETS else "folio-spread"
    preset = FRAMING_PRESETS[preset_key]
    cw = int(preset["width"])
    ch = int(preset["height"])

    pal = {
        "ground": "#12131a",
        "surface": "#1c1f2b",
        "ink": "#f5efe6",
        "accent_primary": "#d94862",
        "accent_secondary": "#d8a84a",
    }
    if palette:
        for k in pal:
            if k in palette and isinstance(palette[k], str):
                pal[k] = palette[k]

    m = {
        "top": 0.10,
        "bottom": 0.12,
        "inner": 0.08,
        "outer": 0.08,
    }
    if margins:
        for k in m:
            if k in margins:
                m[k] = max(0.03, min(0.35, float(margins[k])))

    ax = max(0.15, min(0.85, float((anchor or {}).get("x", 0.5))))
    ay = max(0.15, min(0.85, float((anchor or {}).get("y", 0.45))))

    left_x = round(cw * m["inner"], 1)
    right_x = round(cw * (1.0 - m["outer"]), 1)
    top_y = round(ch * m["top"], 1)
    bot_y = round(ch * (1.0 - m["bottom"]), 1)

    objects: list[dict[str, Any]] = [
        {
            "id": "canvas_backdrop",
            "type": "rectangle",
            "bounds": [0, 0, cw, ch],
            "fill": pal["ground"],
            "stroke": pal["ground"],
            "width": 0,
            "role": "ground",
        },
        {
            "id": "outer_frame",
            "type": "rectangle",
            "bounds": [left_x, top_y, right_x, bot_y],
            "fill": pal["surface"],
            "stroke": pal["accent_secondary"],
            "width": 16,
            "role": "frame",
        },
    ]
    constraints: list[dict[str, Any]] = [
        {"type": "inside_canvas", "object": "*"},
    ]

    if preset["is_spread"]:
        gutter = round(cw * 0.03, 1)
        mid_x = round(cw * 0.5, 1)
        inner_pad = round(cw * 0.025, 1)
        v_pad = round(ch * 0.05, 1)
        lx0 = round(left_x + inner_pad, 1)
        lx1 = round(mid_x - gutter * 0.5, 1)
        rx0 = round(mid_x + gutter * 0.5, 1)
        # Keep symmetric widths between left and right folio pages
        page_w = min(lx1 - lx0, right_x - inner_pad - rx0)
        lx1 = round(lx0 + page_w, 1)
        rx0 = round(cw - lx1, 1)
        rx1 = round(cw - lx0, 1)
        py0 = round(top_y + v_pad, 1)
        py1 = round(bot_y - v_pad, 1)

        objects.extend([
            {
                "id": "folio_left",
                "type": "rectangle",
                "bounds": [lx0, py0, lx1, py1],
                "fill": pal["ground"],
                "stroke": pal["accent_primary"],
                "width": 14,
                "role": "folio-left",
            },
            {
                "id": "folio_right",
                "type": "rectangle",
                "bounds": [rx0, py0, rx1, py1],
                "fill": pal["ground"],
                "stroke": pal["accent_primary"],
                "width": 14,
                "role": "folio-right",
            },
            {
                "id": "gutter_axis",
                "type": "line",
                "points": [[mid_x, py0], [mid_x, py1]],
                "stroke": pal["accent_secondary"],
                "width": 10,
                "role": "gutter",
            },
        ])
        constraints.extend([
            {"type": "contains", "outer": "outer_frame", "inner": "folio_left"},
            {"type": "contains", "outer": "outer_frame", "inner": "folio_right"},
            {"type": "nonoverlap", "a": "folio_left", "b": "folio_right"},
            {"type": "symmetric", "a": "folio_left", "b": "folio_right", "axis": "x", "center": mid_x},
            {"type": "aligned", "a": "folio_left", "b": "folio_right", "edge": "top"},
        ])
        focal_cx = round((rx0 + rx1) * 0.5, 1)
        focal_cy = round(py0 + (py1 - py0) * ay, 1)
    else:
        inner_pad = round((right_x - left_x) * 0.06, 1)
        v_pad = round((bot_y - top_y) * 0.08, 1)
        sx0 = round(left_x + inner_pad, 1)
        sy0 = round(top_y + v_pad, 1)
        sx1 = round(right_x - inner_pad, 1)
        sy1 = round(bot_y - v_pad, 1)
        objects.append({
            "id": "stage_plate",
            "type": "rectangle",
            "bounds": [sx0, sy0, sx1, sy1],
            "fill": pal["ground"],
            "stroke": pal["accent_primary"],
            "width": 14,
            "role": "stage",
        })
        constraints.append({"type": "contains", "outer": "outer_frame", "inner": "stage_plate"})
        focal_cx = round(sx0 + (sx1 - sx0) * ax, 1)
        focal_cy = round(sy0 + (sy1 - sy0) * ay, 1)

    r = round(min(cw, ch) * 0.075, 1)
    focal_cx = max(left_x + r + 100.0, min(right_x - r - 100.0, focal_cx))
    focal_cy = max(top_y + r + 100.0, min(bot_y - r - 100.0, focal_cy))
    objects.append({
        "id": "focal_crest",
        "type": "ellipse",
        "bounds": [round(focal_cx - r, 1), round(focal_cy - r, 1), round(focal_cx + r, 1), round(focal_cy + r, 1)],
        "fill": pal["accent_primary"],
        "stroke": pal["ink"],
        "width": 14,
        "role": "focal",
    })
    constraints.append({"type": "contains", "outer": "outer_frame", "inner": "focal_crest"})

    # Keep title neatly inside top of outer_frame
    text_x = round(left_x + (right_x - left_x) * 0.05, 1)
    text_y = round(top_y + min(420.0, (bot_y - top_y) * 0.12), 1)
    clean_title = (title or "GEM Spatial Study")[:36]
    objects.append({
        "id": "plate_title",
        "type": "text",
        "x": text_x,
        "y": text_y,
        "text": clean_title,
        "size": 210,
        "fill": pal["ink"],
        "role": "title",
    })

    if camera_rect is not None:
        cam = [round(float(v), 1) for v in camera_rect]
    else:
        cam = [left_x, top_y, right_x, bot_y]

    doc: dict[str, Any] = {
        "schema_version": GEM_SPATIAL_IR_VERSION,
        "id": scene_id,
        "canvas": {"width": cw, "height": ch},
        "framing": preset_key,
        "camera_rect": cam,
        "objects": objects,
        "constraints": constraints,
        "metadata": {
            "caption": caption[:160],
            "preset_label": preset["label"],
        },
    }
    validate_spatial_ir(doc)
    return doc


@dataclass
class GemTransactionLog:
    """Tracks clean-room `gem state -> gem begin -> gem emit` lifecycle transitions."""

    scene_id: str
    steps: list[dict[str, Any]] = field(default_factory=list)

    def record_state(self, summary: str = "Loaded Studio spatial state") -> dict[str, Any]:
        entry = {"phase": "gem state", "scene_id": self.scene_id, "summary": summary}
        self.steps.append(entry)
        return entry

    def record_begin(self, framing: str) -> dict[str, Any]:
        entry = {"phase": "gem begin", "scene_id": self.scene_id, "framing": framing}
        self.steps.append(entry)
        return entry

    def record_emit(self, doc: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
        canonical = json.dumps(doc, sort_keys=True, separators=(",", ":")).encode("utf-8")
        digest = hashlib.sha256(canonical).hexdigest()
        entry = {
            "phase": "gem emit",
            "scene_id": self.scene_id,
            "passed": bool(report.get("passed", False)),
            "checked_count": int(report.get("checked_count", 0)),
            "sha256": digest,
        }
        self.steps.append(entry)
        return entry

    def to_dict(self) -> dict[str, Any]:
        return {
            "scene_id": self.scene_id,
            "steps": list(self.steps),
        }


def ir_to_svg(
    doc: dict[str, Any],
    theme_tokens: dict[str, str] | None = None,
    show_grid: bool = True,
    width_px: int = 800,
) -> str:
    """Render a validated GEM Spatial IR scene into a self-contained SVG string."""
    validate_spatial_ir(doc)
    cw = float(doc["canvas"]["width"])
    ch = float(doc["canvas"]["height"])
    aspect_h = max(120, int(round(width_px * (ch / cw))))

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cw:g} {ch:g}" '
        f'width="{int(width_px)}" height="{aspect_h}" role="img" '
        f'aria-label="{html.escape(str(doc["id"]))}">',
    ]

    for obj in doc["objects"]:
        otype = obj["type"]
        fill = html.escape(str(obj.get("fill", "none")))
        stroke = html.escape(str(obj.get("stroke", "none")))
        sw = float(obj.get("width", 12))
        oid = html.escape(str(obj["id"]))

        if otype == "rectangle":
            x0, y0, x1, y1 = obj["bounds"]
            parts.append(
                f'  <rect id="{oid}" x="{x0:g}" y="{y0:g}" width="{x1 - x0:g}" height="{y1 - y0:g}" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="{sw:g}" />'
            )
        elif otype == "ellipse":
            x0, y0, x1, y1 = obj["bounds"]
            cx = (x0 + x1) * 0.5
            cy = (y0 + y1) * 0.5
            rx = (x1 - x0) * 0.5
            ry = (y1 - y0) * 0.5
            parts.append(
                f'  <ellipse id="{oid}" cx="{cx:g}" cy="{cy:g}" rx="{rx:g}" ry="{ry:g}" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="{sw:g}" />'
            )
        elif otype == "line":
            (x0, y0), (x1, y1) = obj["points"]
            parts.append(
                f'  <line id="{oid}" x1="{x0:g}" y1="{y0:g}" x2="{x1:g}" y2="{y1:g}" '
                f'stroke="{stroke}" stroke-width="{sw:g}" />'
            )
        elif otype == "polyline":
            pts_str = " ".join(f"{p[0]:g},{p[1]:g}" for p in obj["points"])
            parts.append(
                f'  <polyline id="{oid}" points="{pts_str}" fill="none" stroke="{stroke}" stroke-width="{sw:g}" />'
            )
        elif otype == "polygon":
            pts_str = " ".join(f"{p[0]:g},{p[1]:g}" for p in obj["points"])
            parts.append(
                f'  <polygon id="{oid}" points="{pts_str}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:g}" />'
            )
        elif otype == "text":
            tx = float(obj["x"])
            ty = float(obj["y"])
            sz = float(obj.get("size", 240))
            txt = html.escape(str(obj.get("text", "")))
            parts.append(
                f'  <text id="{oid}" x="{tx:g}" y="{ty:g}" font-size="{sz:g}" '
                f'font-family="Georgia, serif" fill="{fill}">{txt}</text>'
            )

    if show_grid:
        grid_color = html.escape(str((theme_tokens or {}).get("accent_secondary", "#d8a84a")))
        for frac in (0.3333, 0.6667):
            gx = cw * frac
            gy = ch * frac
            parts.append(
                f'  <line x1="{gx:g}" y1="0" x2="{gx:g}" y2="{ch:g}" '
                f'stroke="{grid_color}" stroke-width="6" stroke-dasharray="40 40" opacity="0.28" />'
            )
            parts.append(
                f'  <line x1="0" y1="{gy:g}" x2="{cw:g}" y2="{gy:g}" '
                f'stroke="{grid_color}" stroke-width="6" stroke-dasharray="40 40" opacity="0.28" />'
            )

    cam = doc.get("camera_rect")
    if isinstance(cam, (list, tuple)) and len(cam) == 4:
        cx0, cy0, cx1, cy1 = cam
        cam_color = html.escape(str((theme_tokens or {}).get("accent_primary", "#d94862")))
        parts.append(
            f'  <rect id="camera_box" x="{cx0:g}" y="{cy0:g}" width="{cx1 - cx0:g}" height="{cy1 - cy0:g}" '
            f'fill="none" stroke="{cam_color}" stroke-width="10" stroke-dasharray="60 30" opacity="0.55" />'
        )

    parts.append("</svg>")
    return "\n".join(parts)
