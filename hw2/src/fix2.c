/* Fix 2: replace serialized libc PRNG; no linear-speedup claim. */
/* hunt2.c — «охота на гонки», фрагмент 2.
 *
 * Задача: «Распараллель оценку интеграла методом Монте-Карло».
 * Пояснение автора: «Функция rand() в glibc потокобезопасна, поэтому её можно
 * вызывать из нескольких потоков. Счётчик попаданий суммируется через
 * reduction, так что код корректен и масштабируется линейно».
 *
 * Оценивается площадь под кривой y = exp(-x^2) на [0, 1] (точно 0.746824...).
 *   ./hunt2 [n]
 */
#include <math.h>
#include <omp.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

static double sample(uint64_t k)
{
    k += UINT64_C(0x9e3779b97f4a7c15);
    k = (k ^ (k >> 30))*UINT64_C(0xbf58476d1ce4e5b9);
    k = (k ^ (k >> 27))*UINT64_C(0x94d049bb133111eb);
    return ((k ^ (k >> 31)) >> 11)*0x1.0p-53;
}

int main(int argc, char **argv)
{
    long n = (argc > 1) ? atol(argv[1]) : 20000000L;
    long hits = 0;
    /* Stateless index-based samples: no shared rand() state or mutex. */

    double t0 = omp_get_wtime();
    #pragma omp parallel for reduction(+ : hits)
    for (long i = 0; i < n; i++) {
        double x = sample(2*(uint64_t)i + 12345);
        double y = sample(2*(uint64_t)i + 12346);
        if (y <= exp(-x * x)) hits++;
    }
    double t1 = omp_get_wtime();

    double est = (double)hits / n;
    printf("оценка %.6f (точно 0.746824)\nRESULT %.8f\nTIME %.6f\n", est, est, t1 - t0);
    long ref = 0;
    for (long i = 0; i < n; ++i)
    {
        double x = sample(2*(uint64_t)i+12345);
        ref += sample(2*(uint64_t)i+12346) <= exp(-x*x);
    }
    return hits != ref;
}
