// ============================================================================
// Zoe Swellmark AM-1 Autonomy Monitor - Rev A Parametric Enclosure
// ============================================================================
// Non-clinical computational research and instrumentation prototype.
// advisory_only = true | clinical_action_authorized = false | cure_claim = false
// wet_lab_validation_required = true | sentience_claimed = false
// zoe_clone_claimed = false | l5_agi_qualified = false
//
// Outer Envelope: 200.0 x 150.0 x 60.0 mm (Wall = 3.0 mm)
// Body: Z in [0, 57], Lid Top Plate: Z in [57, 60], Lip: Z in [54, 57]
// ============================================================================

$fn = 48;

// -- Part selector: "assembled", "body", "lid", "exploded" --
PART = "assembled";

// -- Enclosure Outer & Wall Dimensions (mm) --
OUTER_X = 200.0;
OUTER_Y = 150.0;
OUTER_Z = 60.0;
WALL = 3.0;
FLOOR_Z = 3.0;
BODY_Z = 57.0;
LID_Z_MIN = 57.0;
LID_THICK = 3.0;
LIP_Z_MIN = 54.0;
LIP_WALL = 2.0;
LIP_CLEAR = 0.4;

// -- Corner M3 Screw Bosses --
BOSS_OFFSET = 9.0;
BOSS_R_OUTER = 4.5;
BOSS_R_BORE = 1.6;
BOSS_COORDS = [
    [BOSS_OFFSET, BOSS_OFFSET],
    [OUTER_X - BOSS_OFFSET, BOSS_OFFSET],
    [BOSS_OFFSET, OUTER_Y - BOSS_OFFSET],
    [OUTER_X - BOSS_OFFSET, OUTER_Y - BOSS_OFFSET]
];
LIP_NOTCH_CLEAR_R = 5.5; // >= 5.0 mm radial clearance around boss centers

// -- RPi 4B (Rotated 90 deg: 56 mm X by 85 mm Y, short port edge at +Y) --
RPI_X0 = 43.0;
RPI_Y0 = 59.0;
RPI_W = 56.0;
RPI_L = 85.0;
STANDOFF_H = 6.0;
STANDOFF_R_OUTER = 3.0;
STANDOFF_R_BORE = 1.35; // M2.5 tap/insert
RPI_STANDOFFS = [
    [46.5, 62.5],
    [95.5, 62.5],
    [46.5, 120.5],
    [95.5, 120.5]
];

// -- Front Panel Cutouts (Y = 0..3 mm, center Z = 28.0 mm) --
FRONT_Z = 28.0;
PWR_BTN_X = 28.0;
PWR_BTN_DIA = 16.2;

LED_XS = [52.0, 64.0, 76.0]; // POWER, LOG, CART
LED_DIA = 5.2;

USBA_X = 104.0;
USBA_W = 15.5;
USBA_H = 8.0;

DB9_X = 140.0;
DB9_W = 31.0;
DB9_H = 12.5;

DC_JACK_X = 174.0;
DC_JACK_DIA = 12.2;

// -- Rear Panel RJ45 Cutout (Y = 147..150 mm) --
RJ45_X = 88.5;
RJ45_Z = 19.0;
RJ45_W = 17.0;
RJ45_H = 14.5;

// -- Bottom Cart-Mount Bracket Slots (Z = 0..3 mm) --
SLOT_W = 20.0;
SLOT_H = 6.0;
SLOT_CENTERS = [
    [45.0, 45.0],
    [155.0, 45.0]
];

module front_rect_cutout(cx, cz, w, h) {
    translate([cx - w / 2, -0.5, cz - h / 2])
        cube([w, WALL + 1.0, h]);
}

module front_circ_cutout(cx, cz, dia) {
    translate([cx, -0.5, cz])
        rotate([-90, 0, 0])
            cylinder(d = dia, h = WALL + 1.0);
}

module am1_body() {
    difference() {
        union() {
            // Outer shell minus interior cavity
            difference() {
                cube([OUTER_X, OUTER_Y, BODY_Z]);
                translate([WALL, WALL, FLOOR_Z])
                    cube([OUTER_X - 2 * WALL, OUTER_Y - 2 * WALL, BODY_Z - FLOOR_Z + 0.5]);
            }
            // 4 Corner M3 bosses (Z = 3..57)
            for (pt = BOSS_COORDS) {
                translate([pt[0], pt[1], FLOOR_Z])
                    cylinder(r = BOSS_R_OUTER, h = BODY_Z - FLOOR_Z);
            }
            // 4 RPi 4B M2.5 standoffs (Z = 3..9)
            for (pt = RPI_STANDOFFS) {
                translate([pt[0], pt[1], FLOOR_Z])
                    cylinder(r = STANDOFF_R_OUTER, h = STANDOFF_H);
            }
        }

        // Corner M3 bores
        for (pt = BOSS_COORDS) {
            translate([pt[0], pt[1], FLOOR_Z])
                cylinder(r = BOSS_R_BORE, h = BODY_Z - FLOOR_Z + 0.5);
        }

        // RPi standoff M2.5 bores
        for (pt = RPI_STANDOFFS) {
            translate([pt[0], pt[1], FLOOR_Z])
                cylinder(r = STANDOFF_R_BORE, h = STANDOFF_H + 0.5);
        }

        // Front panel cutouts (Y = 0..3, Z = 28)
        front_circ_cutout(PWR_BTN_X, FRONT_Z, PWR_BTN_DIA);
        for (lx = LED_XS) {
            front_circ_cutout(lx, FRONT_Z, LED_DIA);
        }
        front_rect_cutout(USBA_X, FRONT_Z, USBA_W, USBA_H);
        front_rect_cutout(DB9_X, FRONT_Z, DB9_W, DB9_H);
        front_circ_cutout(DC_JACK_X, FRONT_Z, DC_JACK_DIA);

        // Rear panel RJ45 cutout (Y = 147..150)
        translate([RJ45_X - RJ45_W / 2, OUTER_Y - WALL - 0.5, RJ45_Z - RJ45_H / 2])
            cube([RJ45_W, WALL + 1.0, RJ45_H]);

        // Bottom cart-mount bracket slots (Z = 0..3)
        for (sc = SLOT_CENTERS) {
            translate([sc[0] - SLOT_W / 2, sc[1] - SLOT_H / 2, -0.5])
                cube([SLOT_W, SLOT_H, FLOOR_Z + 1.0]);
        }
    }
}

module am1_lid() {
    lip_x0 = WALL + LIP_CLEAR;
    lip_y0 = WALL + LIP_CLEAR;
    lip_w = OUTER_X - 2 * lip_x0;
    lip_l = OUTER_Y - 2 * lip_y0;

    difference() {
        union() {
            // Top lid plate (Z = 57..60)
            translate([0, 0, LID_Z_MIN])
                cube([OUTER_X, OUTER_Y, LID_THICK]);

            // Notched inward lip (Z = 54..57)
            difference() {
                translate([lip_x0, lip_y0, LIP_Z_MIN])
                    cube([lip_w, lip_l, LID_Z_MIN - LIP_Z_MIN]);
                translate([lip_x0 + LIP_WALL, lip_y0 + LIP_WALL, LIP_Z_MIN - 0.5])
                    cube([lip_w - 2 * LIP_WALL, lip_l - 2 * LIP_WALL, (LID_Z_MIN - LIP_Z_MIN) + 1.0]);
                // Corner notches clearing corner M3 bosses by >= 5.0 mm
                for (pt = BOSS_COORDS) {
                    translate([pt[0], pt[1], LIP_Z_MIN - 0.5])
                        cylinder(r = LIP_NOTCH_CLEAR_R, h = (LID_Z_MIN - LIP_Z_MIN) + 1.0);
                }
            }
        }

        // 4 Corner M3 lid screw holes + countersink recess
        for (pt = BOSS_COORDS) {
            translate([pt[0], pt[1], LID_Z_MIN - 0.5])
                cylinder(r = BOSS_R_BORE + 0.1, h = LID_THICK + 1.0);
            translate([pt[0], pt[1], OUTER_Z - 1.2])
                cylinder(r1 = BOSS_R_BORE + 0.1, r2 = 3.2, h = 1.3);
        }
    }
}

// Reference component keep-out ghosts (preview only)
module internal_keepouts_ghost() {
    // RPi 4B PCB: X in [43, 99], Y in [59, 144], Z in [9, 11]
    %translate([RPI_X0, RPI_Y0, FLOOR_Z + STANDOFF_H])
        cube([RPI_W, RPI_L, 2.0]);
    // Waveshare RS485 CAN HAT: X in [43, 99], Y in [59, 124], Z in [21, 39]
    %translate([RPI_X0, RPI_Y0, 21.0])
        cube([56.0, 65.0, 18.0]);
    // Murata OKI-78SR-5/3.0 carrier: X in [125, 160], Y in [85, 107], Z in [3, 24]
    %translate([125.0, 85.0, 3.0])
        cube([35.0, 22.0, 21.0]);
}

if (PART == "body") {
    am1_body();
} else if (PART == "lid") {
    am1_lid();
} else if (PART == "exploded") {
    am1_body();
    translate([0, 0, 20.0]) am1_lid();
    internal_keepouts_ghost();
} else {
    am1_body();
    am1_lid();
    internal_keepouts_ghost();
}
