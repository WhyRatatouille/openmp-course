/* Adapter only. review/external.c is the unmodified upstream file.
 * One particle belongs to exactly one cell; all cell pairs are included.
 * Infinite cutoff and a huge box reproduce the assignment's unbounded LJ model.
 */
#include "review_adapter.h"
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wattributes"
#pragma GCC diagnostic ignored "-Wunused-result"
#pragma GCC diagnostic ignored "-Wunused-parameter"
#pragma GCC diagnostic ignored "-Wunused-but-set-variable"
#define main upstream_ljmd_main
#include "../review/external.c"
#undef main
#pragma GCC diagnostic pop

static void *review_alloc(size_t count, size_t size)
{
    void *p = calloc(count, size);
    if (!p) { fprintf(stderr, "review adapter: out of memory\n"); exit(1); }
    return p;
}

double review_forces_lj(int n, const double *x, const double *y, const double *z,
                        double *fx, double *fy, double *fz)
{
    mdsys_t sys = {0};
    int dynamic = omp_get_dynamic();
    omp_set_dynamic(0);
#pragma omp parallel default(none) shared(sys)
    {
#pragma omp single
        sys.nthreads = omp_get_num_threads();
    }
    sys.natoms = n;
    sys.epsilon = sys.sigma = 1.0;
    sys.box = 1e100;
    sys.rcut = HUGE_VAL;
    sys.ncell = n < 64 ? n : 64;
    sys.npair = sys.ncell * (sys.ncell - 1) / 2;
    sys.pos = review_alloc((size_t)3 * n, sizeof *sys.pos);
    sys.frc = review_alloc((size_t)3 * n * sys.nthreads, sizeof *sys.frc);
    sys.clist = review_alloc((size_t)sys.ncell, sizeof *sys.clist);
    sys.plist = review_alloc((size_t)2 * (sys.npair ? sys.npair : 1), sizeof *sys.plist);
    for (int c = 0; c < sys.ncell; ++c)
        sys.clist[c].idxlist = review_alloc((size_t)(n / sys.ncell + 1), sizeof(int));
    for (int i = 0; i < n; ++i) {
        sys.pos[i] = x[i]; sys.pos[n+i] = y[i]; sys.pos[2*n+i] = z[i];
        cell_t *cell = sys.clist + i % sys.ncell;
        cell->idxlist[cell->natoms++] = i;
    }
    int k = 0;
    for (int a = 0; a < sys.ncell; ++a)
        for (int b = a + 1; b < sys.ncell; ++b) {
            sys.plist[2*k] = a; sys.plist[2*k+1] = b; ++k;
        }
    force(&sys);
    for (int i = 0; i < n; ++i) {
        fx[i] = sys.frc[i]; fy[i] = sys.frc[n+i]; fz[i] = sys.frc[2*n+i];
    }
    double energy = sys.epot;
    for (int c = 0; c < sys.ncell; ++c) free(sys.clist[c].idxlist);
    free(sys.clist); free(sys.plist); free(sys.pos); free(sys.frc);
    omp_set_dynamic(dynamic);
    return energy;
}
