/* Controlled explicit merge of three N-component arrays per thread.
 * This is a warm-data model, not a timer inside GCC's generated reduction.
 */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <omp.h>
int main(int argc, char **argv)
{
    int n = argc > 1 ? atoi(argv[1]) : 13824;
    int repeat = argc > 2 ? atoi(argv[2]) : 100;
    int nt = 1;
#pragma omp parallel default(none) shared(nt)
    {
#pragma omp single
        nt = omp_get_num_threads();
    }
    if (n < 1 || repeat < 1) return 1;
    size_t width = (size_t)3*n;
    double *copies = malloc(width * nt * sizeof *copies);
    double *result = malloc(width * sizeof *result);
    if (!copies || !result) return 1;
#pragma omp parallel for default(none) shared(copies) firstprivate(width, nt) schedule(static)
    for (size_t i = 0; i < width*(size_t)nt; ++i) copies[i] = 1.0/nt;
    double start = omp_get_wtime();
#pragma omp parallel default(none) shared(copies, result) firstprivate(width, nt, repeat)
    {
        for (int rep = 0; rep < repeat; ++rep) {
#pragma omp for schedule(static)
            for (size_t i = 0; i < width; ++i) {
                double sum = 0.0;
                for (int t = 0; t < nt; ++t) sum += copies[(size_t)t*width+i];
                result[i] = sum;
            }
        }
    }
    double elapsed = (omp_get_wtime()-start)/repeat;
    double max_error = 0.0;
    for (size_t i = 0; i < width; ++i)
        if (fabs(result[i]-1.0) > max_error) max_error = fabs(result[i]-1.0);
    printf("RESULT %.12e\nTIME %.9f\n", max_error, elapsed);
    free(copies); free(result);
    return max_error > 1e-12;
}
