/* affinity.c — где реально работают потоки.
 *
 *   OMP_NUM_THREADS=4 OMP_PROC_BIND=close  OMP_PLACES=cores ./affinity
 *   OMP_NUM_THREADS=4 OMP_PROC_BIND=spread OMP_PLACES=cores ./affinity
 *   OMP_DISPLAY_AFFINITY=true ./affinity      — то же глазами runtime
 *   OMP_DISPLAY_ENV=true ./affinity           — все настройки runtime
 *
 * Для каждого потока печатается место (place), логические CPU этого места
 * и, на Linux, CPU, на котором поток работает сейчас (sched_getcpu).
 * На macOS привязка потоков не поддерживается: мест нет, place = -1.
 */
#ifdef __linux__
#define _GNU_SOURCE
#include <sched.h>
#endif
#include <omp.h>
#include <stdio.h>

static const char *bind_name(omp_proc_bind_t b)
{
    switch ((int)b) {
    case 0: return "false";
    case 1: return "true";
    case 2: return "primary";
    case 3: return "close";
    case 4: return "spread";
    default: return "?";
    }
}

int main(void)
{
    printf("OMP_PROC_BIND = %s, мест (OMP_PLACES): %d\n",
           bind_name(omp_get_proc_bind()), omp_get_num_places());
    #pragma omp parallel
    {
        int cpu = -1, place = omp_get_place_num();
#ifdef __linux__
        cpu = sched_getcpu();
#endif
        char ids[128] = "-";
        if (place >= 0) {
            int np = omp_get_place_num_procs(place), id[64], len = 0;
            if (np > 64) np = 64;
            omp_get_place_proc_ids(place, id);
            for (int k = 0; k < np && len < 120; k++)
                len += snprintf(ids + len, sizeof ids - len, k ? ",%d" : "{%d", id[k]);
            if (len < 126) snprintf(ids + len, sizeof ids - len, "}");
        }
        #pragma omp critical
        printf("поток %2d: место %2d = CPU %-8s сейчас на CPU %3d\n",
               omp_get_thread_num(), place, ids, cpu);
    }
    return 0;
}
