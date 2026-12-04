/*
 * portab_gem_shim.h
 * Digital Research GEM (1986) Portability Macros & Headless Host Verification Shim.
 *
 * Reference: Phillip Balma & William Fitler, "Programmer's Guide to GEM",
 * SYBEX Inc., 1986 (Ch. 1 p. 22; Ch. 2 pp. 31-122; Ch. 3 pp. 142-219;
 * Ch. 4 pp. 248-269; Appendix D pp. 430-436).
 *
 * - On native DRI GEM targets (PC-DOS Lattice/High C or Atari ST 68000):
 *   compile without GEM_HOST_SELFTEST to include native <portab.h>,
 *   <machine.h>, <obdefs.h>, and <gembind.h>.
 * - On modern C99 hosts: compile with -DGEM_HOST_SELFTEST to run a full
 *   deterministic verification of the AES event loop, multi-rectangle
 *   clipping redraw, fsel_input() cartridge load, and form_alert() S1-P3 rules.
 */

#ifndef PORTAB_GEM_SHIM_H
#define PORTAB_GEM_SHIM_H

#ifndef GEM_HOST_SELFTEST

#include "portab.h"
#include "machine.h"
#include "obdefs.h"
#include "gembind.h"

#else /* GEM_HOST_SELFTEST */

#include <stdint.h>
#include <stdio.h>
#include <string.h>

/* PORTAB.H standard types (Balma & Fitler App. D, pp. 430-432) */
typedef signed char    BYTE;
typedef unsigned char  UBYTE;
typedef int16_t        WORD;
typedef uint16_t       UWORD;
typedef int32_t        LONG;
typedef int16_t        BOOLEAN;
#define VOID           void
#define TRUE           (1)
#define FALSE          (0)
#define FOREVER        for(;;)

/* MACHINE.H pointer/word macros (64-bit host safe table-indexed handles) */
typedef uintptr_t      GEMPTR;
#define ADDR(p)        ((GEMPTR)(uintptr_t)(p))
#define LLOWD(x)       ((UWORD)((uintptr_t)(x) & 0xFFFFu))
#define LHIWD(x)       ((UWORD)(((uintptr_t)(x) >> 16) & 0xFFFFu))

/* OBDEFS.H & GEMBIND.H geometry and AES/VDI constants */
typedef struct {
    WORD g_x;
    WORD g_y;
    WORD g_w;
    WORD g_h;
} GRECT;

/* AES Event multi flags */
#define MU_KEYBD       0x0001
#define MU_BUTTON      0x0002
#define MU_M1          0x0004
#define MU_M2          0x0008
#define MU_MESAG       0x0010
#define MU_TIMER       0x0020

/* Predefined 16-byte AES message types (msg_buff[0]) */
#define MN_SELECTED    10
#define WM_REDRAW      20
#define WM_TOPPED      21
#define WM_CLOSED      22
#define WM_FULLED      23
#define WM_ARROWED     24
#define WM_HSLID       25
#define WM_VSLID       26
#define WM_SIZED       27
#define WM_MOVED       28

/* Window feature bitflags */
#define NAME           0x0001
#define CLOSER         0x0002
#define FULLER         0x0004
#define MOVER          0x0008
#define INFO           0x0010
#define SIZER          0x0020

/* wind_get / wind_set field selectors */
#define WF_WORKXYWH    4
#define WF_CURRXYWH    5
#define WF_PREVXYWH    6
#define WF_FULLXYWH    7
#define WF_FIRSTXYWH   11
#define WF_NEXTXYWH    12
#define WF_NAME        2
#define WF_INFO        3
#define WF_TOP         10

/* wind_update flags */
#define END_UPDATE     0
#define BEG_UPDATE     1

/* graf_mouse forms */
#define ARROW          0
#define HOURGLASS      2
#define M_OFF          256
#define M_ON           257

/* VDI writing modes, fill styles, and line types (Ch. 3 pp. 185-206) */
#define MD_REPLACE     1
#define MD_TRANS       2
#define FIS_HOLLOW     0
#define FIS_SOLID      1
#define FIS_PATTERN    2
#define FIS_HATCH      3

#define LT_SOLID       1
#define LT_LONGDASH    2
#define LT_DOTTED      3
#define LT_DASHDOT     4
#define LT_DASHED      5

/* Resource types */
#define R_TREE         0

/* Menu item IDs for AUTONOMY.RSC */
#define MENU_TITLE_DESK      3
#define MENU_TITLE_CARTRIDGE 4
#define MENU_TITLE_DOMAIN    5
#define MENU_TITLE_PHASE     6
#define MENU_ITEM_ABOUT      9
#define MENU_ITEM_OPEN_P     18
#define MENU_ITEM_QUIT       20
#define MENU_ITEM_KNEE       22
#define MENU_ITEM_ANKLE      23
#define MENU_ITEM_ARM        24
#define MENU_ITEM_TASK       25
#define MENU_ITEM_EARLY      27
#define MENU_ITEM_LATE       28
#define MENU_ITEM_SIM_ALERT  29

/* Host Shim Telemetry Counters for Automated Verification */
typedef struct {
    int vdi_opened;
    int vdi_closed;
    int windows_created;
    int windows_closed;
    int redraw_clips_drawn;
    int v_bar_calls;
    int v_pline_calls;
    int v_gtext_calls;
    int fsel_calls;
    int form_alerts_shown;
    char last_alert[192];
    char active_title[256];
    char active_info[256];
} GemShimStats;

static GemShimStats g_shim = {0};
static int g_rect_iter = 0;
static int g_sim_step = 0;

static inline WORD appl_init(VOID) { return 1; }
static inline WORD appl_exit(VOID) { return 1; }

static inline WORD graf_handle(WORD *wchar, WORD *hchar, WORD *wbox, WORD *hbox) {
    *wchar = 8; *hchar = 16; *wbox = 18; *hbox = 18;
    return 1;
}

static inline VOID v_opnvwk(WORD work_in[11], WORD *handle, WORD work_out[57]) {
    (void)work_in;
    *handle = 101;
    memset(work_out, 0, sizeof(WORD) * 57);
    work_out[0] = 639; /* Atari ST SM124 Monochrome 640x400 */
    work_out[1] = 399;
    work_out[13] = 2;  /* 2 pens (1-bit monochrome) */
    g_shim.vdi_opened++;
}

static inline VOID v_clsvwk(WORD handle) {
    (void)handle;
    g_shim.vdi_closed++;
}

static inline WORD rsrc_load(const char *fname) { (void)fname; return 1; }
static inline WORD rsrc_free(VOID) { return 1; }
static inline WORD rsrc_gaddr(WORD type, WORD idx, GEMPTR *addr) {
    (void)type; (void)idx;
    static WORD dummy_tree = 1;
    *addr = ADDR(&dummy_tree);
    return 1;
}

static inline WORD menu_bar(GEMPTR tree, WORD show) { (void)tree; (void)show; return 1; }
static inline WORD menu_tnormal(GEMPTR tree, WORD title, WORD normal) {
    (void)tree; (void)title; (void)normal; return 1;
}
static inline WORD menu_icheck(GEMPTR tree, WORD item, WORD check) {
    (void)tree; (void)item; (void)check; return 1;
}

static inline WORD graf_mouse(WORD monumber, GEMPTR mofaddr) {
    (void)monumber; (void)mofaddr; return 1;
}

static inline WORD wind_get(WORD wh, WORD field, WORD *x, WORD *y, WORD *w, WORD *h) {
    if (wh == 0 && field == WF_WORKXYWH) {
        *x = 0; *y = 19; *w = 640; *h = 381;
        return 1;
    }
    if (field == WF_WORKXYWH || field == WF_CURRXYWH) {
        *x = 24; *y = 38; *w = 592; *h = 340;
        return 1;
    }
    /* Simulate an overlapping Desk Accessory splitting visible area into 2 rectangles */
    if (field == WF_FIRSTXYWH) {
        g_rect_iter = 1;
        *x = 24; *y = 38; *w = 420; *h = 340;
        return 1;
    }
    if (field == WF_NEXTXYWH) {
        if (g_rect_iter == 1) {
            g_rect_iter = 2;
            *x = 444; *y = 120; *w = 172; *h = 258;
            return 1;
        }
        *x = 0; *y = 0; *w = 0; *h = 0;
        return 1;
    }
    return 1;
}

static inline WORD wind_create(WORD kind, WORD x, WORD y, WORD w, WORD h) {
    (void)kind; (void)x; (void)y; (void)w; (void)h;
    g_shim.windows_created++;
    return 1;
}

static inline WORD wind_open(WORD wh, WORD x, WORD y, WORD w, WORD h) {
    (void)wh; (void)x; (void)y; (void)w; (void)h; return 1;
}

static inline WORD wind_close(WORD wh) { (void)wh; g_shim.windows_closed++; return 1; }
static inline WORD wind_delete(WORD wh) { (void)wh; return 1; }
static inline WORD wind_update(WORD beg_end) { (void)beg_end; return 1; }

static inline VOID wind_set_str(WORD wh, WORD field, const char *str) {
    (void)wh;
    if (field == WF_NAME) {
        snprintf(g_shim.active_title, sizeof(g_shim.active_title), "%s", str);
    } else if (field == WF_INFO) {
        snprintf(g_shim.active_info, sizeof(g_shim.active_info), "%s", str);
    }
}

/* VDI Drawing Primitives */
static inline VOID vs_clip(WORD handle, WORD clip_flag, WORD pxy[4]) {
    (void)handle; (void)pxy;
    if (clip_flag) g_shim.redraw_clips_drawn++;
}
static inline VOID vswr_mode(WORD handle, WORD mode) { (void)handle; (void)mode; }
static inline VOID vsf_interior(WORD handle, WORD style) { (void)handle; (void)style; }
static inline VOID vsf_style(WORD handle, WORD idx) { (void)handle; (void)idx; }
static inline VOID vsf_color(WORD handle, WORD idx) { (void)handle; (void)idx; }
static inline VOID vsf_perimeter(WORD handle, WORD vis) { (void)handle; (void)vis; }
static inline VOID vsl_type(WORD handle, WORD style) { (void)handle; (void)style; }
static inline VOID vsl_width(WORD handle, WORD width) { (void)handle; (void)width; }
static inline VOID vsl_color(WORD handle, WORD idx) { (void)handle; (void)idx; }
static inline VOID vst_color(WORD handle, WORD idx) { (void)handle; (void)idx; }

static inline VOID v_bar(WORD handle, WORD pxy[4]) {
    (void)handle; (void)pxy;
    g_shim.v_bar_calls++;
}
static inline VOID v_pline(WORD handle, WORD count, WORD *pxy) {
    (void)handle; (void)count; (void)pxy;
    g_shim.v_pline_calls++;
}
static inline VOID v_gtext(WORD handle, WORD x, WORD y, const char *str) {
    (void)handle; (void)x; (void)y; (void)str;
    g_shim.v_gtext_calls++;
}

static inline WORD fsel_input(GEMPTR pipath, GEMPTR pisel, WORD *pbutton) {
    char *path = (char *)(uintptr_t)pipath;
    char *sel  = (char *)(uintptr_t)pisel;
    (void)path;
    snprintf(sel, 64, "%s", "S07W3D2K.P");
    *pbutton = 1;
    g_shim.fsel_calls++;
    return 1;
}

static inline WORD form_alert(WORD defbut, GEMPTR palert) {
    (void)defbut;
    const char *s = (const char *)(uintptr_t)palert;
    snprintf(g_shim.last_alert, sizeof(g_shim.last_alert), "%s", s);
    g_shim.form_alerts_shown++;
    return 1;
}

/* Deterministic scripted AES event stream for headless test */
static inline WORD evnt_multi(
    WORD flags, WORD bclk, WORD bmsk, WORD bst,
    WORD m1flags, WORD m1x, WORD m1y, WORD m1w, WORD m1h,
    WORD m2flags, WORD m2x, WORD m2y, WORD m2w, WORD m2h,
    WORD msgpbuff[8], WORD tlocount, WORD thicount,
    WORD *pmx, WORD *pmy, WORD *pbutton, WORD *pkstate, WORD *pkreturn, WORD *pbclicks
) {
    (void)flags; (void)bclk; (void)bmsk; (void)bst;
    (void)m1flags; (void)m1x; (void)m1y; (void)m1w; (void)m1h;
    (void)m2flags; (void)m2x; (void)m2y; (void)m2w; (void)m2h;
    (void)tlocount; (void)thicount;
    *pmx = 100; *pmy = 100; *pbutton = 0; *pkstate = 0; *pkreturn = 0; *pbclicks = 0;
    memset(msgpbuff, 0, sizeof(WORD) * 8);

    g_sim_step++;
    if (g_sim_step == 1) {
        /* Open .P file from Cartridge via Menu */
        msgpbuff[0] = MN_SELECTED;
        msgpbuff[3] = MENU_TITLE_CARTRIDGE;
        msgpbuff[4] = MENU_ITEM_OPEN_P;
        return MU_MESAG;
    } else if (g_sim_step == 2) {
        /* Switch Phase Lens to Late */
        msgpbuff[0] = MN_SELECTED;
        msgpbuff[3] = MENU_TITLE_PHASE;
        msgpbuff[4] = MENU_ITEM_LATE;
        return MU_MESAG;
    } else if (g_sim_step == 3) {
        /* Dirty-rectangle Window Redraw */
        msgpbuff[0] = WM_REDRAW;
        msgpbuff[3] = 1;
        msgpbuff[4] = 24; msgpbuff[5] = 38; msgpbuff[6] = 592; msgpbuff[7] = 340;
        return MU_MESAG;
    } else if (g_sim_step >= 4 && g_sim_step <= 8) {
        /* Live telemetry timer ticks (step 8 injects instability -> S1 STOP alert!) */
        return MU_TIMER;
    } else {
        /* Close workstation cleanly */
        msgpbuff[0] = WM_CLOSED;
        msgpbuff[3] = 1;
        return MU_MESAG;
    }
}

#endif /* GEM_HOST_SELFTEST */

#endif /* PORTAB_GEM_SHIM_H */
