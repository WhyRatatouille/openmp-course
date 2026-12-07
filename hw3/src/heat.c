/* heat.c — ДЗ3: явная схема для u_t = a (u_xx + u_yy) на [0,1]^2.
 * Варианты A/B и адаптер external; последовательная схема сохранена.
 *
 * Сетка: узлы x_i = i h, i = 0..N, h = 1/N (так же по y).
 * Граничные условия (по варианту):
 *   D — Дирихле u = 0 на всей границе; точное решение
 *       u = exp(-lam t) sin(k1 pi x) sin(k2 pi y),  lam = a pi^2 (k1^2 + k2^2);
 *   M — смешанные: u = 0 при x = 0 и y = 0, du/dn = 0 при x = 1 и y = 1
 *       (фиктивные узлы N+1: u[N+1] = u[N-1], второй порядок);
 *       u = exp(-lam t) sin(m1 pi x) sin(m2 pi y), m = k - 1/2.
 * Шаг по времени tau = 0.2 h^2 / a (устойчивость: tau <= h^2 / (4a)).
 *
 *   ./heat V method N [steps]
 *     method: seq | A | B | external — решатель (external: адаптер CSC)
 *             test             — сравнение A и B с seq (побитово) + порядок сходимости
 *             conv             — порядок сходимости seq на N, 2N, 4N
 *     N:      размер сетки; «strong» — N из варианта для сильного масштабирования;
 *             «weak» — N = Nw * sqrt(число потоков) для слабого масштабирования
 *     steps:  число шагов (для замеров); 0 или нет — до t = T = 0.5/lam (верификация)
 *
 * Вывод: RESULT <max|u - u_точн|>, TIME <с> (только шаги по времени),
 *        а также Mupd/с и ГБ/с по модели 24 байта на узел за шаг.
 */
#include <math.h>
#include <omp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif
#define NOT_IMPL 2

typedef struct { char bc; int k1, k2; double a; int ns, nw; } variant_t;
static const variant_t VARIANTS[18] = {
    {0, 0, 0, 0, 0, 0},
    {'D', 1, 1, 1.0, 2048, 1024}, {'D', 1, 2, 0.5, 3072, 1024}, {'D', 2, 1, 2.0, 4096, 1448},
    {'D', 2, 3, 1.0, 2048, 1448}, {'D', 3, 2, 0.5, 3072, 2048}, {'D', 1, 1, 2.0, 4096, 1024},
    {'D', 2, 2, 1.0, 3072, 1448}, {'D', 3, 1, 0.5, 2048, 2048},
    {'M', 1, 1, 1.0, 2048, 1024}, {'M', 1, 2, 0.5, 3072, 1024}, {'M', 2, 1, 2.0, 4096, 1448},
    {'M', 2, 2, 1.0, 2048, 1448}, {'M', 1, 3, 0.5, 3072, 2048}, {'M', 3, 1, 2.0, 4096, 1024},
    {'M', 2, 3, 1.0, 3072, 1448}, {'M', 3, 2, 0.5, 2048, 2048}, {'M', 1, 1, 2.0, 4096, 1448}};

typedef struct {
    int n;            /* узлы 0..n */
    int last;         /* последний неизвестный индекс: n-1 (D) или n (M) */
    int ld;           /* длина строки массива: n + 2 (есть фиктивный слой n+1) */
    char bc;
    double a, h, tau, r, w1, w2, lam;
} grid_t;

#define AT(g, u, i, j) (u)[(size_t)(i) * (g)->ld + (j)]

static grid_t make_grid(const variant_t *v, int n)
{
    grid_t g;
    g.n = n; g.bc = v->bc; g.a = v->a; g.ld = n + 2;
    g.last = (v->bc == 'D') ? n - 1 : n;
    g.h = 1.0 / n;
    double s = (v->bc == 'D') ? 0.0 : 0.5;
    g.w1 = (v->k1 - s) * M_PI;
    g.w2 = (v->k2 - s) * M_PI;
    g.lam = v->a * (g.w1 * g.w1 + g.w2 * g.w2);
    g.tau = 0.2 * g.h * g.h / v->a;
    g.r = v->a * g.tau / (g.h * g.h);
    return g;
}

static double exact(const grid_t *g, int i, int j, double t)
{
    return exp(-g->lam * t) * sin(g->w1 * i * g->h) * sin(g->w2 * j * g->h);
}

/* начальные данные; первое касание — параллельно, тем же разбиением по строкам */
static void init(const grid_t *g, double *u, double *un)
{
    #pragma omp parallel for schedule(static)
    for (int i = 0; i <= g->n + 1; i++)
        for (int j = 0; j <= g->n + 1; j++) {
            double v = (i <= g->n && j <= g->n) ? exact(g, i, j, 0.0) : 0.0;
            AT(g, u, i, j) = v;
            AT(g, un, i, j) = v;
        }
}

/* фиктивные узлы для условия Неймана: O(N) работы на шаг */
static void ghosts_seq(const grid_t *g, double *u)
{
    if (g->bc != 'M') return;
    int n = g->n;
    for (int k = 0; k <= n; k++) {
        AT(g, u, n + 1, k) = AT(g, u, n - 1, k);
        AT(g, u, k, n + 1) = AT(g, u, k, n - 1);
    }
}

static inline void update_row(const grid_t *g, const double *u, double *un, int i)
{
    const double r = g->r;
    const double *up = &AT(g, u, i - 1, 0), *uc = &AT(g, u, i, 0), *ud = &AT(g, u, i + 1, 0);
    double *o = &AT(g, un, i, 0);
    for (int j = 1; j <= g->last; j++)
        o[j] = uc[j] + r * (up[j] + ud[j] + uc[j - 1] + uc[j + 1] - 4.0 * uc[j]);
}

static double *solve_seq(const grid_t *g, int steps, double *u, double *un)
{
    for (int s = 0; s < steps; s++) {
        ghosts_seq(g, u);
        for (int i = 1; i <= g->last; i++) update_row(g, u, un, i);
        double *t = u; u = un; un = t;
    }
    return u;
}

/* A: отдельный parallel for на каждом шаге; swap вне региона. */
static double *solve_A(const grid_t *g, int steps, double *u, double *un)
{
    for (int s = 0; s < steps; s++) {
        if (g->bc == 'M') {
            #pragma omp parallel for schedule(static)
            for (int k = 0; k <= g->n; k++) {
                AT(g, u, g->n + 1, k) = AT(g, u, g->n - 1, k);
                AT(g, u, k, g->n + 1) = AT(g, u, k, g->n - 1);
            }
        }
        #pragma omp parallel for schedule(static)
        for (int i = 1; i <= g->last; i++) update_row(g, u, un, i);
        double *t = u; u = un; un = t;
    }
    return u;
}

/* B: данные общие, копии указателей и счётчик времени приватные.
   Барьер omp for завершает слой до чтений на следующем шаге.
   Сам swap локален и дополнительного барьера не требует. */
static double *solve_B(const grid_t *g, int steps, double *u0, double *un0)
{
    #pragma omp parallel default(none) shared(g, steps, u0, un0)
    {
        double *u = u0, *un = un0;
        for (int s = 0; s < steps; s++) {
            if (g->bc == 'M') {
                #pragma omp for schedule(static)
                for (int k = 0; k <= g->n; k++) {
                    AT(g, u, g->n + 1, k) = AT(g, u, g->n - 1, k);
                    AT(g, u, k, g->n + 1) = AT(g, u, k, g->n - 1);
                }
            }
            #pragma omp for schedule(static)
            for (int i = 1; i <= g->last; i++) update_row(g, u, un, i);
            double *t = u; u = un; un = t;
        }
    }
    /* Все потоки сделали одинаковое число локальных обменов. */
    return (steps % 2) ? un0 : u0;
}

/* Адаптация CSC Training, adv-par-prog, openmp/heat/c/solution.
   MIT, copyright (c) 2018 CSC Training; лицензия в review/LICENSE.
   Сохранены две вторые разности и single со сменой общих указателей.
   Отличия от оригинала и точная версия перечислены в SOURCES.md. */
static double *solve_external(const grid_t *g, int steps, double *u, double *un)
{
    #pragma omp parallel default(none) shared(g, steps, u, un)
    {
        for (int s = 0; s < steps; s++) {
            if (g->bc == 'M') {
                #pragma omp for schedule(static)
                for (int k = 0; k <= g->n; k++) {
                    AT(g, u, g->n + 1, k) = AT(g, u, g->n - 1, k);
                    AT(g, u, k, g->n + 1) = AT(g, u, k, g->n - 1);
                }
            }
            #pragma omp for schedule(static)
            for (int i = 1; i <= g->last; i++) {
                for (int j = 1; j <= g->last; j++) {
                    AT(g, un, i, j) = AT(g, u, i, j) + g->a * g->tau *
                        ((AT(g, u, i + 1, j) - 2.0 * AT(g, u, i, j) +
                          AT(g, u, i - 1, j)) / (g->h * g->h) +
                         (AT(g, u, i, j + 1) - 2.0 * AT(g, u, i, j) +
                          AT(g, u, i, j - 1)) / (g->h * g->h));
                }
            }
            #pragma omp single
            { double *t = u; u = un; un = t; }
        }
    }
    return u;
}

static double max_error(const grid_t *g, const double *u, double t)
{
    double err = 0.0;
    #pragma omp parallel for reduction(max : err) schedule(static)
    for (int i = 0; i <= g->n; i++)
        for (int j = 0; j <= g->n; j++)
            err = fmax(err, fabs(AT(g, u, i, j) - exact(g, i, j, t)));
    return err;
}

typedef double *(*solver_t)(const grid_t *, int, double *, double *);

/* прогон: steps <= 0 — до T = 0.5/lam; возвращает ошибку, время — через *time */
static double run(const variant_t *v, int n, int steps, solver_t solve, double *time,
                  double **field_out)
{
    grid_t g = make_grid(v, n);
    if (steps <= 0) {
        double T = 0.5 / g.lam;
        steps = (int)ceil(T / g.tau);
        g.tau = T / steps;
        g.r = g.a * g.tau / (g.h * g.h);
    }
    size_t sz = (size_t)g.ld * g.ld;
    double *u = malloc(sz * sizeof *u), *un = malloc(sz * sizeof *un);
    init(&g, u, un);
    double t0 = omp_get_wtime();
    double *res = solve(&g, steps, u, un);
    *time = omp_get_wtime() - t0;
    double err = (res == NULL) ? -1.0 : max_error(&g, res, steps * g.tau);
    if (field_out && res) {
        *field_out = malloc(sz * sizeof **field_out);
        memcpy(*field_out, res, sz * sizeof **field_out);
    }
    free(u); free(un);
    return err;
}

/* порядок сходимости на n, 2n, 4n */
static double convergence(const variant_t *v, int n0)
{
    double e[3], t;
    for (int k = 0; k < 3; k++) {
        e[k] = run(v, n0 << k, 0, solve_seq, &t, NULL);
        printf("  N = %5d  max ошибка = %.4e", n0 << k, e[k]);
        if (k) printf("  порядок %.3f", log2(e[k - 1] / e[k]));
        printf("\n");
    }
    return log2(e[1] / e[2]);
}

int main(int argc, char **argv)
{
    if (argc < 3) {
        fprintf(stderr, "использование: %s V seq|A|B|external|test|conv [N|strong|weak] [steps]\n", argv[0]);
        return 2;
    }
    int V = atoi(argv[1]);
    if (V < 1 || V > 17) { fprintf(stderr, "V должен быть 1..17\n"); return 2; }
    const variant_t *v = &VARIANTS[V];
    const char *method = argv[2];
    int nt = omp_get_max_threads();
    int n = (strcmp(method, "test") == 0) ? 64 : 256;
    if (argc > 3) {
        if (strcmp(argv[3], "strong") == 0) n = v->ns;
        else if (strcmp(argv[3], "weak") == 0) n = (int)lround(v->nw * sqrt((double)nt));
        else n = atoi(argv[3]);
    }
    int steps = (argc > 4) ? atoi(argv[4]) : 0;
    printf("V=%d: ГУ %c, мода (%d,%d), a = %g, N = %d, потоков %d\n",
           V, v->bc, v->k1, v->k2, v->a, n, nt);

    if (strcmp(method, "conv") == 0) {
        double p = convergence(v, n > 0 ? n : 32);
        printf("RESULT %.4f\n", p);
        return 0;
    }
    if (strcmp(method, "test") == 0) {
        int nn = n, st = (steps > 0) ? steps : 50;
        double t, *ref = NULL, *fa = NULL, *fb = NULL, *fe = NULL;
        double es = run(v, nn, st, solve_seq, &t, &ref);
        run(v, nn, st, solve_A, &t, &fa);
        run(v, nn, st, solve_B, &t, &fb);
        run(v, nn, st, solve_external, &t, &fe);
        size_t sz = (size_t)(nn + 2) * (nn + 2) * sizeof(double);
        int okA = fa && memcmp(ref, fa, sz) == 0, okB = fb && memcmp(ref, fb, sz) == 0;
        printf("seq: ошибка %.3e\nA:   %s\nB:   %s\n", es,
               fa ? (okA ? "совпадает с seq побитово" : "ОТЛИЧАЕТСЯ от seq") : "не реализовано",
               fb ? (okB ? "совпадает с seq побитово" : "ОТЛИЧАЕТСЯ от seq") : "не реализовано");
        double diff = 0.0;
        int okE = fe != NULL;
        for (size_t k = 0; okE && k < sz / sizeof(double); k++) {
            double d = fabs(ref[k] - fe[k]);
            if (!isfinite(d)) okE = 0;
            else diff = fmax(diff, d);
        }
        okE = okE && diff <= 1e-12;
        printf("external: max|seq - external| = %.3e, допуск 1e-12: %s\n",
               diff, okE ? "OK" : "ОШИБКА");
        printf("сходимость seq:\n");
        double p = convergence(v, 16);
        int okp = fabs(p - 2.0) < 0.15;
        printf("порядок %.3f: %s\n", p, okp ? "OK" : "ОШИБКА (ожидается 2)");
        free(ref); free(fa); free(fb); free(fe);
        return (okA && okB && okE && okp) ? 0 : 1;
    }

    solver_t solve = NULL;
    if (strcmp(method, "seq") == 0) solve = solve_seq;
    else if (strcmp(method, "A") == 0) solve = solve_A;
    else if (strcmp(method, "B") == 0) solve = solve_B;
    else if (strcmp(method, "external") == 0) solve = solve_external;
    else { fprintf(stderr, "неизвестный метод %s\n", method); return 2; }

    double t;
    double err = run(v, n, steps, solve, &t, NULL);
    if (err < 0) { printf("%s: не реализовано\n", method); return 1; }
    grid_t g = make_grid(v, n);
    if (steps <= 0) steps = (int)ceil(0.5 / g.lam / g.tau);
    double upd = (double)(g.last) * g.last * steps;
    printf("%s: %.4f с, %.1f Mupd/с, %.2f ГБ/с (24 Б/узел), ошибка %.3e\n",
           method, t, upd / t / 1e6, 24.0 * upd / t / 1e9, err);
    printf("RESULT %.10e\nTIME %.6f\n", err, t);
    return 0;
}
