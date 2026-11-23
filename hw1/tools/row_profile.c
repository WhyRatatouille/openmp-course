/* Deterministic row work, using the unchanged sequential Newton reference. */
#define main hw1_newton_main
#include "../src/newton.c"
#undef main

int main(int argc, char **argv)
{
    int nx = argc > 1 ? atoi(argv[1]) : 4000;
    int ny = nx;
    if (nx < 1) return 1;
    size_t count = (size_t)nx * ny;
    signed char *roots = malloc(count);
    unsigned short *iters = malloc(count * sizeof *iters);
    int *owner = malloc((size_t)ny * sizeof *owner);
    if (!roots || !iters || !owner) return 1;
    variant_t p = variant(7);
    basins_seq(p, nx, ny, roots, iters);
#pragma omp parallel for default(none) shared(owner) firstprivate(ny) schedule(static)
    for (int j = 0; j < ny; ++j) owner[j] = omp_get_thread_num();
    puts("row,y,iterations,not_converged,static_thread");
    for (int j = 0; j < ny; ++j) {
        long work = 0, bad = 0;
        for (int i = 0; i < nx; ++i) {
            work += iters[(size_t)j * nx + i];
            bad += roots[(size_t)j * nx + i] < 0;
        }
        printf("%d,%.12g,%ld,%ld,%d\n", j,
               p.cy-p.w+2.0*p.w*(j+0.5)/ny, work, bad, owner[j]);
    }
    free(roots); free(iters); free(owner);
    return 0;
}
