#ifndef THREAD_STATS_H
#define THREAD_STATS_H
#include <omp.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct { double seconds; long work; } thread_stat_t;
static thread_stat_t *thread_stats;
static int thread_stats_count;
static double thread_region_seconds;

static void thread_stats_prepare(void)
{
    free(thread_stats);
    thread_stats = calloc((size_t)omp_get_max_threads(), sizeof *thread_stats);
    if (!thread_stats) { fprintf(stderr, "thread statistics: out of memory\n"); exit(1); }
    thread_stats_count = 0;
    thread_region_seconds = 0.0;
}

/* Each worker writes its own slot; the caller prints after the region ends. */
static void thread_stats_record(double seconds, long work)
{
    int tid = omp_get_thread_num();
    thread_stats[tid].seconds = seconds;
    thread_stats[tid].work = work;
    if (tid == 0) thread_stats_count = omp_get_num_threads();
}

static void thread_stats_print(const char *label)
{
    double longest = 0.0;
    for (int t = 0; t < thread_stats_count; ++t) {
        printf("THREAD %s %d TIME %.9f WORK %ld\n", label, t,
               thread_stats[t].seconds, thread_stats[t].work);
        if (thread_stats[t].seconds > longest) longest = thread_stats[t].seconds;
    }
    if (thread_stats_count) {
        double remainder = thread_region_seconds - longest;
        printf("REGION %s TIME %.9f LOOP_MAX %.9f OVERHEAD_ESTIMATE %.9f\n",
               label, thread_region_seconds, longest, remainder > 0.0 ? remainder : 0.0);
    }
    free(thread_stats);
    thread_stats = NULL;
    thread_stats_count = 0;
}
#endif
