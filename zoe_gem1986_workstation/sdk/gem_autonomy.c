/*
 * gem_autonomy.c  (AUTONOMY.APP)
 * Authentic Digital Research GEM (1986) VDI/AES Computational Biomechanics
 * Research Workstation (advisory only; not a cleared medical device).
 *
 * Implements the graphical advisory research viewer for Autonomy Cartridge v1 (*.P)
 * following Phillip Balma & William Fitler, "Programmer's Guide to GEM"
 * (SYBEX, 1986):
 *   - GEMAIN() entry point, appl_init(), graf_handle(), v_opnvwk() with RC=2
 *   - Cooperative evnt_multi(MU_MESAG | MU_TIMER | MU_KEYBD) event loop
 *   - Dirty-rectangle clipping via wind_update(BEG_UPDATE) & WF_FIRSTXYWH/WF_NEXTXYWH
 *   - Monochrome-safe VDI charting: vsf_interior(FIS_PATTERN/FIS_HATCH) + v_bar()
 *     for A_tau thresholds & p(x) distribution, and v_pline() survival curve
 *   - fsel_input() Item Selector for removable cartridge *.P files
 *   - form_alert() advisory decision-support modals ([3] STOP S1, [2] WAIT Q1, [1] NOTE P1)
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#include "autonomy_core.h"
#include "portab_gem_shim.h"

#ifndef GEM_HOST_SELFTEST
/* Native DRI GEM wind_set string helper using LLOWD/LHIWD far pointers (Ch. 4 p. 256) */
static VOID wind_set_str(WORD wh, WORD field, const char *str) {
    LONG addr = ADDR(str);
    wind_set(wh, field, LLOWD(addr), LHIWD(addr), 0, 0);
}
#endif

/* Global GEM Workstation & Application State (zero dynamic allocation) */
static WORD       gl_apid;
static WORD       vdi_handle;
static WORD       gl_wchar, gl_hchar, gl_wbox, gl_hbox;
static WORD       wh_main = -1;
static GEMPTR     ad_menu = 0;

static char       g_cart_dir[512] = "autonomy_data/cpm_gem_p_files";
static char       g_patient[64]   = "subj07";
static char       g_session[64]   = "week3_day2";
static char       g_ptype[64]     = "knee_gait";
static RehabPhase g_phase         = REHAB_PHASE_EARLY;
static double     g_pvals[AUTONOMY_MAX_EVENTS];
static int        g_n_events      = 0;

static char       g_win_title[256] = " AUTONOMY.APP - [No Cartridge Loaded] ";
static char       g_win_info[256]  = " Ready | Mount Cartridge (*.P) or Run Live Telemetry ";

static SlidingWindowMonitor g_live_mon;
static int                  g_live_tick = 0;

/* Standard GEM rectangle intersection helper (Balma & Fitler Ch. 4, p. 262) */
static BOOLEAN rc_intersect(const GRECT *p1, GRECT *p2) {
    WORD tx = (p2->g_x > p1->g_x) ? p2->g_x : p1->g_x;
    WORD ty = (p2->g_y > p1->g_y) ? p2->g_y : p1->g_y;
    WORD tw = ((p2->g_x + p2->g_w) < (p1->g_x + p1->g_w))
              ? (p2->g_x + p2->g_w) : (p1->g_x + p1->g_w);
    WORD th = ((p2->g_y + p2->g_h) < (p1->g_y + p1->g_h))
              ? (p2->g_y + p2->g_h) : (p1->g_y + p1->g_h);
    p2->g_x = tx;
    p2->g_y = ty;
    p2->g_w = tw - tx;
    p2->g_h = th - ty;
    return (BOOLEAN)((tw > tx) && (th > ty));
}

static VOID g_rect_to_pxy(const GRECT *r, WORD pxy[4]) {
    pxy[0] = r->g_x;
    pxy[1] = r->g_y;
    pxy[2] = (WORD)(r->g_x + r->g_w - 1);
    pxy[3] = (WORD)(r->g_y + r->g_h - 1);
}

static VOID refresh_window_headers(VOID) {
    const char *ph_str = (g_phase == REHAB_PHASE_EARLY) ? "EARLY" :
                         (g_phase == REHAB_PHASE_MIDDLE) ? "MIDDLE" : "LATE";
    double taus[3] = {0.50, 0.70, 0.85};
    ATauEntry at[3];
    compute_A_tau(g_pvals, g_n_events, taus, 3, at);
    double k_val = compute_K_phi_exact(
        g_pvals, g_n_events,
        (g_phase == REHAB_PHASE_LATE) ? phi_rehab_late : phi_rehab_early
    );

    snprintf(g_win_title, sizeof(g_win_title),
             " AUTONOMY.APP | %s | %s (%s) ", g_patient, g_session, g_ptype);
    snprintf(g_win_info, sizeof(g_win_info),
             " N=%d | Lens=%s | A.50=%.0f%% A.70=%.0f%% A.85=%.0f%% | K_phi=%.3f ",
             g_n_events, ph_str,
             100.0 * at[0].fraction, 100.0 * at[1].fraction, 100.0 * at[2].fraction,
             k_val);

    if (wh_main > 0) {
        wind_set_str(wh_main, WF_NAME, g_win_title);
        wind_set_str(wh_main, WF_INFO, g_win_info);
    }
}

/*
 * Renders the advisory research dashboard inside the current VDI clip rectangle:
 *   Left Pane  : Hatched VDI v_bar() A_tau(p) threshold bars (tau=0.50, 0.70, 0.85)
 *   Right Pane : Monochrome VDI v_pline() Survival Curve A_tau(p) for tau in [0,1]
 *   Footer Bar : Summary K_phi readouts (Uniform, Early, Late)
 */
static VOID draw_autonomy_workarea(const GRECT *work) {
    WORD pxy[4];
    double taus[3] = {0.50, 0.70, 0.85};
    ATauEntry at[3];
    compute_A_tau(g_pvals, g_n_events, taus, 3, at);

    /* 1. Clear work area background to clean white (color 0) */
    vswr_mode(vdi_handle, MD_REPLACE);
    vsf_interior(vdi_handle, FIS_SOLID);
    vsf_color(vdi_handle, 0);
    vsf_perimeter(vdi_handle, FALSE);
    g_rect_to_pxy(work, pxy);
    v_bar(vdi_handle, pxy);

    vst_color(vdi_handle, 1);
    vsl_color(vdi_handle, 1);
    vsf_color(vdi_handle, 1);
    vsf_perimeter(vdi_handle, TRUE);

    /* 2. Left Pane: Hatched VDI v_bar() A_tau Threshold Coverage */
    WORD left_x = (WORD)(work->g_x + 20);
    WORD base_y = (WORD)(work->g_y + work->g_h - 68);
    WORD max_bar_h = (WORD)(work->g_h - 125);
    if (max_bar_h < 60) max_bar_h = 60;

    v_gtext(vdi_handle, left_x, (WORD)(work->g_y + 24), "ACCESSIBLE VOLUME A_tau(p)");

    /* Monochrome-distinct fill styles (Balma & Fitler Ch. 3 pp. 201-203) */
    const WORD bar_styles[3] = {4, 9, 2};
    const char *bar_lbls[3]  = {"t=.50", "t=.70", "t=.85"};

    for (int i = 0; i < 3; ++i) {
        WORD bx0 = (WORD)(left_x + i * 74);
        WORD bx1 = (WORD)(bx0 + 48);
        WORD bh  = (WORD)round(at[i].fraction * (double)max_bar_h);
        WORD by0 = (WORD)(base_y - bh);

        /* Outer full-height reference frame (hollow) */
        vsf_interior(vdi_handle, FIS_HOLLOW);
        pxy[0] = bx0; pxy[1] = (WORD)(base_y - max_bar_h);
        pxy[2] = bx1; pxy[3] = base_y;
        v_bar(vdi_handle, pxy);

        /* Filled hatched/patterned bar */
        if (bh > 0) {
            vsf_interior(vdi_handle, (i == 1) ? FIS_HATCH : FIS_PATTERN);
            vsf_style(vdi_handle, bar_styles[i]);
            pxy[0] = bx0; pxy[1] = by0;
            pxy[2] = bx1; pxy[3] = base_y;
            v_bar(vdi_handle, pxy);
        }

        char pct_buf[24];
        snprintf(pct_buf, sizeof(pct_buf), "%3.0f%%", 100.0 * at[i].fraction);
        v_gtext(vdi_handle, bx0, (WORD)(base_y + 18), bar_lbls[i]);
        v_gtext(vdi_handle, bx0, (WORD)(base_y + 34), pct_buf);
    }

    /* 3. Right Pane: VDI v_pline() Empirical Survival Curve tau -> A_tau(p) */
    WORD plot_x0 = (WORD)(work->g_x + 270);
    WORD plot_w  = (WORD)(work->g_w - 294);
    if (plot_w > 100) {
        WORD plot_y0 = (WORD)(base_y - max_bar_h);
        v_gtext(vdi_handle, plot_x0, (WORD)(work->g_y + 24), "SURVIVAL PROFILE p(x) > tau");

        /* Draw plot frame */
        vsf_interior(vdi_handle, FIS_HOLLOW);
        pxy[0] = plot_x0; pxy[1] = plot_y0;
        pxy[2] = (WORD)(plot_x0 + plot_w); pxy[3] = base_y;
        v_bar(vdi_handle, pxy);

        /* Dashed vertical reference lines at tau = 0.50, 0.70, 0.85 */
        vsl_type(vdi_handle, LT_DOTTED);
        vsl_width(vdi_handle, 1);
        for (int i = 0; i < 3; ++i) {
            WORD tx = (WORD)(plot_x0 + round(taus[i] * (double)plot_w));
            WORD guide[4] = {tx, plot_y0, tx, base_y};
            v_pline(vdi_handle, 2, guide);
        }

        /* 21-point survival curve polyline */
        WORD curve_pts[42];
        double grid_taus[21];
        ATauEntry grid_at[21];
        for (int k = 0; k <= 20; ++k) grid_taus[k] = 0.05 * (double)k;
        compute_A_tau(g_pvals, g_n_events, grid_taus, 21, grid_at);

        for (int k = 0; k <= 20; ++k) {
            curve_pts[2 * k]     = (WORD)(plot_x0 + round(grid_taus[k] * (double)plot_w));
            curve_pts[2 * k + 1] = (WORD)(base_y - round(grid_at[k].fraction * (double)max_bar_h));
        }
        vsl_type(vdi_handle, LT_SOLID);
        vsl_width(vdi_handle, 3);
        v_pline(vdi_handle, 21, curve_pts);
        vsl_width(vdi_handle, 1);
    }

    /* 4. Footer Band: Normalized Layer-Cake K_phi Summary */
    double ku = compute_K_phi_exact(g_pvals, g_n_events, phi_uniform);
    double ke = compute_K_phi_exact(g_pvals, g_n_events, phi_rehab_early);
    double kl = compute_K_phi_exact(g_pvals, g_n_events, phi_rehab_late);
    char footer[128];
    snprintf(footer, sizeof(footer),
             "Layer-Cake K_phi:  Uniform=%.4f  |  Early(Safety)=%.4f  |  Late(Mastery)=%.4f",
             ku, ke, kl);
    v_gtext(vdi_handle, left_x, (WORD)(work->g_y + work->g_h - 14), footer);
}

/*
 * Walks the AES window rectangle list (WF_FIRSTXYWH -> WF_NEXTXYWH)
 * so overlapping Desk Accessories or alerts are never overwritten (Ch. 4 p. 264).
 */
static VOID do_redraw(WORD wh, const GRECT *dirty) {
    GRECT work, box;
    WORD clip_pxy[4];

    wind_update(BEG_UPDATE);
    graf_mouse(M_OFF, 0);

    wind_get(wh, WF_WORKXYWH, &work.g_x, &work.g_y, &work.g_w, &work.g_h);
    wind_get(wh, WF_FIRSTXYWH, &box.g_x, &box.g_y, &box.g_w, &box.g_h);

    while (box.g_w > 0 && box.g_h > 0) {
        if (rc_intersect(dirty, &box)) {
            g_rect_to_pxy(&box, clip_pxy);
            vs_clip(vdi_handle, TRUE, clip_pxy);
            draw_autonomy_workarea(&work);
            vs_clip(vdi_handle, FALSE, clip_pxy);
        }
        wind_get(wh, WF_NEXTXYWH, &box.g_x, &box.g_y, &box.g_w, &box.g_h);
    }

    graf_mouse(M_ON, 0);
    wind_update(END_UPDATE);
}

static BOOLEAN probe_cartridge_file(const char *dir) {
    if (!dir || dir[0] == '\0') return FALSE;
    char probe[600];
    snprintf(probe, sizeof(probe), "%s/S07W3D2K.P", dir);
    FILE *fp = fopen(probe, "r");
    if (fp) {
        fclose(fp);
        return TRUE;
    }
    return FALSE;
}

static VOID resolve_cartridge_dir(VOID) {
    const char *env_dir = getenv("AUTONOMY_DATA_DIR");
    if (env_dir && env_dir[0] != '\0') {
        char sub[512];
        snprintf(sub, sizeof(sub), "%s/cpm_gem_p_files", env_dir);
        if (probe_cartridge_file(sub)) {
            snprintf(g_cart_dir, sizeof(g_cart_dir), "%s", sub);
            return;
        }
        if (probe_cartridge_file(env_dir)) {
            snprintf(g_cart_dir, sizeof(g_cart_dir), "%s", env_dir);
            return;
        }
    }
    static const char *candidates[3] = {
        "autonomy_data/cpm_gem_p_files",
        "sdk/autonomy_data/cpm_gem_p_files",
        "../sdk/autonomy_data/cpm_gem_p_files"
    };
    for (int i = 0; i < 3; ++i) {
        if (probe_cartridge_file(candidates[i])) {
            snprintf(g_cart_dir, sizeof(g_cart_dir), "%s", candidates[i]);
            return;
        }
    }
}

/* Opens a *.P file from the removable cartridge via GEM's Item Selector */
static VOID handle_open_cartridge_p(VOID) {
    char in_path[528];
    char in_sel[64] = "S07W3D2K.P";
    WORD button = 0;

    resolve_cartridge_dir();
    snprintf(in_path, sizeof(in_path), "%s\\*.P", g_cart_dir);
    fsel_input(ADDR(in_path), ADDR(in_sel), &button);
    if (button != 1 || in_sel[0] == '\0') return;

    char fullpath[600];
    snprintf(fullpath, sizeof(fullpath), "%s/%s", g_cart_dir, in_sel);

    double tmp[AUTONOMY_MAX_EVENTS];
    char pat[64] = "subj07", ses[64] = "session", ptype[64] = "knee_gait";
    RehabPhase ph = g_phase;
    int n = read_cartridge_p_file(fullpath, pat, ses, ptype, &ph, tmp, AUTONOMY_MAX_EVENTS);
    if (n > 0) {
        snprintf(g_patient, sizeof(g_patient), "%s", pat);
        snprintf(g_session, sizeof(g_session), "%s", ses);
        snprintf(g_ptype, sizeof(g_ptype), "%s", ptype);
        g_phase = ph;
        memcpy(g_pvals, tmp, (size_t)n * sizeof(double));
        g_n_events = n;
        window_init(&g_live_mon, 10);
        for (int i = 0; i < n; ++i) {
            (void)window_push(&g_live_mon, g_pvals[i], (g_pvals[i] <= 0.0), g_phase);
        }
        refresh_window_headers();
    } else {
        form_alert(1, ADDR("[3][Cartridge Read Error:|Cannot open selected *.P file.|Verify SD/Floppy media.][Retry|Cancel]"));
    }
}

/* Processes one live telemetry sample on MU_TIMER and fires GEM form_alert if needed */
static VOID handle_live_timer_step(VOID) {
    g_live_tick++;
    bool instab = (g_live_tick == 5); /* deterministic test fault on 5th timer tick */
    KneeGaitCycle cyc = {
        .speed_m_s = instab ? 0.28 : 0.61,
        .target_speed_m_s = 0.60,
        .step_len_paretic_m = 0.54,
        .step_len_nonparetic_m = 0.57,
        .peak_knee_moment_norm = 0.86,
        .user_effort_proxy = 0.50,
        .phase_error = 0.04,
        .comfort_rating = 0.84,
        .pain_rating = 0.08,
        .stability_flag = instab,
        .aborted = false,
        .rehab_phase = g_phase
    };
    AutonomyScore sc = score_knee_gait_cycle(&cyc);
    if (g_n_events < AUTONOMY_MAX_EVENTS) {
        g_pvals[g_n_events++] = sc.value;
    }
    LiveAlert al = window_push(&g_live_mon, sc.value, instab, g_phase);
    refresh_window_headers();

    if (al.severity != ALERT_NONE && al.gem_alert[0] != '\0') {
        form_alert(1, ADDR(al.gem_alert));
    }
}

/* Standard DRI GEM Entry Point (Balma & Fitler Ch. 3, p. 142) */
VOID GEMAIN(VOID) {
    WORD work_in[11], work_out[57];
    GRECT desk;

    gl_apid = appl_init();
    if (gl_apid < 0) return;

    WORD phys_handle = graf_handle(&gl_wchar, &gl_hchar, &gl_wbox, &gl_hbox);
    (void)phys_handle;

    for (int i = 0; i < 10; ++i) work_in[i] = 1;
    work_in[10] = 2; /* Raster Coordinates (RC) required for GEM window manager */
    v_opnvwk(work_in, &vdi_handle, work_out);

    if (rsrc_load("AUTONOMY.RSC")) {
        rsrc_gaddr(R_TREE, 0, &ad_menu);
        menu_bar(ad_menu, TRUE);
    }

    graf_mouse(ARROW, 0);
    resolve_cartridge_dir();
    window_init(&g_live_mon, 20);

    wind_get(0, WF_WORKXYWH, &desk.g_x, &desk.g_y, &desk.g_w, &desk.g_h);
    wh_main = wind_create(NAME | CLOSER | FULLER | MOVER | INFO | SIZER,
                          desk.g_x, desk.g_y, desk.g_w, desk.g_h);
    refresh_window_headers();
    wind_open(wh_main, (WORD)(desk.g_x + 20), (WORD)(desk.g_y + 18),
              (WORD)(desk.g_w - 40), (WORD)(desk.g_h - 36));

    BOOLEAN done = FALSE;
    WORD msg[8], mx, my, mb, ks, kr, bc;

    while (!done) {
        WORD ev = evnt_multi(
            MU_MESAG | MU_TIMER | MU_KEYBD,
            1, 1, 1,
            0, 0, 0, 0, 0,
            0, 0, 0, 0, 0,
            msg, 1000, 0,
            &mx, &my, &mb, &ks, &kr, &bc
        );

        if (ev & MU_MESAG) {
            switch (msg[0]) {
                case MN_SELECTED:
                    if (msg[4] == MENU_ITEM_ABOUT) {
                        form_alert(1, ADDR("[1][AUTONOMY.APP v1.0 (DRI GEM)|Computational Biomechanics|Research Prototype (Advisory)][ OK ]"));
                    } else if (msg[4] == MENU_ITEM_OPEN_P) {
                        handle_open_cartridge_p();
                    } else if (msg[4] == MENU_ITEM_EARLY) {
                        g_phase = REHAB_PHASE_EARLY;
                        refresh_window_headers();
                    } else if (msg[4] == MENU_ITEM_LATE) {
                        g_phase = REHAB_PHASE_LATE;
                        refresh_window_headers();
                    } else if (msg[4] == MENU_ITEM_QUIT) {
                        done = TRUE;
                    }
                    menu_tnormal(ad_menu, msg[3], TRUE);
                    break;

                case WM_REDRAW: {
                    GRECT dirty = {msg[4], msg[5], msg[6], msg[7]};
                    do_redraw(msg[3], &dirty);
                    break;
                }
                case WM_CLOSED:
                    done = TRUE;
                    break;
                default:
                    break;
            }
        }

        if ((ev & MU_TIMER) && !done) {
            handle_live_timer_step();
        }
    }

    if (wh_main > 0) {
        wind_close(wh_main);
        wind_delete(wh_main);
    }
    if (ad_menu) {
        menu_bar(ad_menu, FALSE);
        rsrc_free();
    }
    v_clsvwk(vdi_handle);
    appl_exit();
}

#ifdef GEM_HOST_SELFTEST
int main(void) {
    GEMAIN();

    printf("=== AUTONOMY.APP (DRI GEM 1986 VDI/AES) Host Verification ===\n");
    printf("  VDI Workstation open/close : %d / %d\n", g_shim.vdi_opened, g_shim.vdi_closed);
    printf("  AES Windows create/close   : %d / %d\n", g_shim.windows_created, g_shim.windows_closed);
    printf("  fsel_input() Cartridge load: %d (N=%d events loaded)\n", g_shim.fsel_calls, g_n_events);
    printf("  Dirty-Rect Clips Redrawn   : %d (simulated overlapping ACC)\n", g_shim.redraw_clips_drawn);
    printf("  VDI Primitives Executed    : v_bar=%d, v_pline=%d, v_gtext=%d\n",
           g_shim.v_bar_calls, g_shim.v_pline_calls, g_shim.v_gtext_calls);
    printf("  Window Title               :%s\n", g_shim.active_title);
    printf("  Window Info Line           :%s\n", g_shim.active_info);
    printf("  form_alert() Dialogs Fired : %d\n", g_shim.form_alerts_shown);
    printf("  Last GEM Alert String      : %s\n", g_shim.last_alert);

    if (g_shim.vdi_opened != 1 || g_shim.vdi_closed != 1) return 1;
    if (g_shim.windows_created != 1 || g_shim.windows_closed != 1) return 2;
    if (g_n_events < 60) return 3;
    if (g_shim.redraw_clips_drawn != 2) return 4;
    if (g_shim.v_bar_calls < 10 || g_shim.v_pline_calls < 4) return 5;
    if (g_shim.form_alerts_shown < 1 || strncmp(g_shim.last_alert, "[3][", 4) != 0) return 6;
    AutonomyConstitution con = autonomy_get_constitution();
    if (!con.advisory_only || con.clinical_action_authorized || con.cure_claim ||
        !con.wet_lab_validation_required || con.sentience_claimed ||
        con.zoe_clone_claimed || con.l5_agi_qualified) return 7;

    printf("ALL DRI GEM VDI/AES SELFTEST ASSERTIONS PASSED.\n");
    return 0;
}
#endif
