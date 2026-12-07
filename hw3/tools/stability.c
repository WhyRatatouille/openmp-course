/* Verification helper; the production solver keeps r=0.2 unchanged. */
#define main heat_cli_main
#include "../src/heat.c"
#undef main

int main(void)
{
    const int n = 64, steps = 200;
    int ok = 1;
    for (int trial = 0; trial < 2; trial++) {
        grid_t g = make_grid(&VARIANTS[7], n);
        g.r = trial ? 0.3 : 0.2;
        g.tau = g.r * g.h * g.h / g.a;
        size_t count = (size_t)g.ld * g.ld;
        double *u = malloc(count * sizeof *u);
        double *un = malloc(count * sizeof *un);
        if (!u || !un) { free(u); free(un); return 1; }
        init(&g, u, un);
        /* A controlled high-frequency perturbation exposes the unstable
           mode; a pure low-frequency sine can hide it for a short run. */
        for (int i = 1; i < n; i++)
            for (int j = 1; j < n; j++) {
                double perturb = 1e-12 * sin((n - 1) * M_PI * i / n) *
                                             sin((n - 1) * M_PI * j / n);
                AT(&g, u, i, j) += perturb;
                AT(&g, un, i, j) += perturb;
            }
        double gain = 1.0 - 8.0 * g.r * pow(cos(M_PI / (2.0 * n)), 2);
        printf("r=%.1f, N=%d, initial perturbation=1e-12, high-mode gain=%.8f\n",
               g.r, n, gain);
        for (int s = 1; s <= steps; s++) {
            double *res = solve_seq(&g, 1, u, un);
            un = u; u = res;
            if (s % 25 == 0)
                printf("  step=%d max_error=%.10e\n", s, max_error(&g, u, s * g.tau));
        }
        double error = max_error(&g, u, steps * g.tau);
        ok = ok && isfinite(error) && (trial ? error > 1.0 : error < 0.01);
        free(u); free(un);
    }
    printf("stability verification: %s\n", ok ? "OK" : "FAIL");
    return ok ? 0 : 1;
}
