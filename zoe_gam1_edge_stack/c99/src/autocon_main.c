/*
 * Zoe Swellmark GAM-1 Production Autonomy Edge Stack - Zero-Heap C99 autocon
 * Exact PL/M-80 fixed-point parity CLI for .P and .PBIN files.
 * Non-clinical computational research & instrumentation prototype.
 * advisory_only=true, clinical_action_authorized=false, actuator_command_issued=false
 */

#include "zoe_edge.h"

#include <stdio.h>
#include <string.h>

static void print_summary(const ZoeAutoconStats *st) {
    printf("SUMMARY N=%u MEAN_P=%u A_050=%u A_070=%u A_085=%u MIN_P=%u MAX_P=%u "
           "ADVISORY_ONLY=%d CLINICAL_ACTION_AUTHORIZED=%d\n",
           (unsigned)st->n,
           (unsigned)st->mean_p,
           (unsigned)st->a_050,
           (unsigned)st->a_070,
           (unsigned)st->a_085,
           (unsigned)st->min_p,
           (unsigned)st->max_p,
           ZOE_ADVISORY_ONLY,
           ZOE_CLINICAL_ACTION_AUTHORIZED);
}

static void print_hist(const ZoeAutoconStats *st) {
    printf("HIST B0=%u B1=%u B2=%u B3=%u B4=%u B5=%u B6=%u B7=%u B8=%u B9=%u "
           "ADVISORY_ONLY=%d CLINICAL_ACTION_AUTHORIZED=%d\n",
           (unsigned)st->hist[0],
           (unsigned)st->hist[1],
           (unsigned)st->hist[2],
           (unsigned)st->hist[3],
           (unsigned)st->hist[4],
           (unsigned)st->hist[5],
           (unsigned)st->hist[6],
           (unsigned)st->hist[7],
           (unsigned)st->hist[8],
           (unsigned)st->hist[9],
           ZOE_ADVISORY_ONLY,
           ZOE_CLINICAL_ACTION_AUTHORIZED);
}

static void print_k_uniform(const ZoeAutoconStats *st) {
    uint32_t k_uni = zoe_autocon_compute_k_uniform(st);
    printf("K_UNIFORM=%u ADVISORY_ONLY=%d CLINICAL_ACTION_AUTHORIZED=%d\n",
           (unsigned)k_uni,
           ZOE_ADVISORY_ONLY,
           ZOE_CLINICAL_ACTION_AUTHORIZED);
}

int main(int argc, char **argv) {
    if (argc != 3) {
        fprintf(stderr, "Usage: autocon <summary|hist|k_uniform|all> <file.p|file.pbin>\n");
        return 1;
    }
    const char *cmd = argv[1];
    const char *path = argv[2];

    bool do_summary = (strcmp(cmd, "summary") == 0);
    bool do_hist = (strcmp(cmd, "hist") == 0);
    bool do_k = (strcmp(cmd, "k_uniform") == 0);
    bool do_all = (strcmp(cmd, "all") == 0);

    if (!do_summary && !do_hist && !do_k && !do_all) {
        fprintf(stderr, "Unknown autocon command: %s\n", cmd);
        return 1;
    }

    ZoeAutoconStats st;
    if (!zoe_autocon_run_file(path, &st)) {
        fprintf(stderr, "Failed to parse autonomy log: %s\n", path);
        return 2;
    }

    if (do_summary || do_all) {
        print_summary(&st);
    }
    if (do_hist || do_all) {
        print_hist(&st);
    }
    if (do_k || do_all) {
        print_k_uniform(&st);
    }
    return 0;
}
