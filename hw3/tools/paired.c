/* Within-process A/B control on the required small grid. Pool is reused;
   alternate the order to reduce drift between separate process batches. */
#define main heat_cli_main
#include "../src/heat.c"
#undef main

int main(void)
{
    const solver_t solvers[2] = {solve_A, solve_B};
    const char *names[2] = {"A", "B"};
    double time;
    for (int method = 0; method < 2; method++)
        run(&VARIANTS[7], 128, 5000, solvers[method], &time, NULL);
    printf("threads,method,rep,time,result\n");
    for (int rep = 1; rep <= 10; rep++) {
        for (int position = 0; position < 2; position++) {
            int method = (position + rep) % 2;
            double error = run(&VARIANTS[7], 128, 5000, solvers[method], &time, NULL);
            if (!isfinite(error) || error > 0.01) return 1;
            printf("%d,%s,%d,%.9f,%.10e\n", omp_get_max_threads(),
                   names[method], rep, time, error);
            fflush(stdout);
        }
    }
    return 0;
}
