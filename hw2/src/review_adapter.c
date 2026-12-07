/* Adapter: exact upstream procedure in review/external.c; see review/source.md.
 * Promote its float tokens to double to meet the course's double tolerance.
 * This changes precision transparently, not the deposition/synchronization algorithm.
 */
#include <limits.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <omp.h>
#include "review_adapter.h"
#define float double
#include "../review/external.c"
#undef float

int review_deposit_2d(int m, long np, const double *x, const double *y, double *rho)
{
    const int tile = 16, idimp = 2;
    int side = (m + tile - 1) / tile, ntile = side * side;
    if (np < 1 || np > INT_MAX || m < 1) return 1;
    int *counts = calloc((size_t)ntile, sizeof *counts);
    int *next = calloc((size_t)ntile, sizeof *next);
    if (!counts || !next) { free(counts); free(next); return 1; }
    for (long p = 0; p < np; ++p)
        ++counts[(int)x[p]/tile + side*((int)y[p]/tile)];
    int nppmx = 1;
    for (int t = 0; t < ntile; ++t) if (counts[t] > nppmx) nppmx = counts[t];
    /* Upstream indexing expressions are int, even on a 64-bit machine. */
    if (nppmx > INT_MAX / idimp / ntile) {
        fprintf(stderr, "external CIC: padded particle array exceeds upstream int indexing\n");
        free(counts); free(next); return 1;
    }
    size_t packed_count = (size_t)idimp * nppmx * ntile;
    size_t guarded_count = (size_t)(m+1)*(m+1);
    double *packed = calloc(packed_count, sizeof *packed);
    double *guarded = calloc(guarded_count, sizeof *guarded);
    if (!packed || !guarded) {
        free(packed); free(guarded); free(counts); free(next); return 1;
    }
    for (long p = 0; p < np; ++p) {
        int t = (int)x[p]/tile + side*((int)y[p]/tile);
        size_t k = idimp*((size_t)nppmx*t + next[t]++);
        packed[k] = x[p]; packed[k+1] = y[p];
    }
    cgppost2l(packed, guarded, counts, 1.0, nppmx, idimp,
               tile, tile, m+1, m+1, side, ntile);
    /* Upstream grid is q[x+(m+1)*y], with one guard row/column.
     * Course grid is rho[x*m+y], periodic, with no guards.
     */
#pragma omp parallel for default(none) shared(rho,guarded) firstprivate(m) schedule(static)
    for (int i = 0; i < m; ++i)
        for (int j = 0; j < m; ++j) {
            double sum = guarded[i+(size_t)(m+1)*j];
            if (i == 0) sum += guarded[m+(size_t)(m+1)*j];
            if (j == 0) sum += guarded[i+(size_t)(m+1)*m];
            if (i == 0 && j == 0) sum += guarded[m+(size_t)(m+1)*m];
            rho[(size_t)i*m+j] += sum;
        }
    free(packed); free(guarded); free(counts); free(next);
    return 0;
}
