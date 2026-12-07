/* Exact periodic boundaries and adjacent tile edges, without changing the generator. */
#define main course_cic_main
#include "../src/cic.c"
#undef main

int main(void)
{
    const double points[] = {0.0, 0.25, 15.75, 16.0, 16.25, 31.75,
                             32.0, 47.75, 48.0, 63.75};
    for (int dim = 1; dim <= 2; ++dim) {
        double x[100], y[100], ref[4096] = {0}, out[4096];
        problem_t p = {.dim=dim, .m=64, .np=100, .x=x, .y=dim==2 ? y : NULL,
                       .ng=dim==1 ? 64 : 4096};
        for (int i = 0; i < 100; ++i) {
            x[i] = points[i%10]; y[i] = points[i/10];
        }
        if (dep_seq(&p,ref)) return 1;
        for (int k = 1; k < NMETH; ++k) {
            memset(out,0,sizeof out);
            int rc = FNS[k](&p,out);
            if (rc == NOT_IMPL && dim == 1 && k == 5) continue;
            if (rc || max_diff(&p,out,ref) > 1e-10) {
                fprintf(stderr,"boundary check failed: dim=%d method=%s\n",dim,NAMES[k]);
                return 1;
            }
            double charge = 0.0;
            for (size_t g=0;g<p.ng;++g) charge += out[g];
            if (fabs(charge-p.np)>1e-10) return 1;
        }
    }
    puts("OK periodic CIC and tile boundaries");
    return 0;
}
