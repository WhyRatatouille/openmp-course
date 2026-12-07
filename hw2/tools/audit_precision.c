/* Independent audit of the UNMODIFIED float kernel and its explicit double adapter. */
#define main hw2_cic_driver_main
#include "../src/cic.c"
#undef main
#define cgppost2l audit_float_cgppost2l
#include "../review/external.c"
#undef cgppost2l

int main(int argc, char **argv)
{
    int v=argc>1 ? atoi(argv[1]) : 10;
    long np=argc>2 ? atol(argv[2]) : 20000;
    if ((v!=9 && v!=10) || np<1 || np>1000000) return 1;
    int m=64, tile=16, side=4, ntile=16, counts[16]={0}, next[16]={0};
    double *x=malloc(np*sizeof *x), *y=malloc(np*sizeof *y);
    double *xq=malloc(np*sizeof *xq), *yq=malloc(np*sizeof *yq);
    double *ref=calloc(4096,sizeof *ref), *qref=calloc(4096,sizeof *qref);
    double *dbl=calloc(4096,sizeof *dbl), *flt=calloc(4096,sizeof *flt);
    float *q=calloc(65*65,sizeof *q);
    if(!x||!y||!xq||!yq||!ref||!qref||!dbl||!flt||!q)return 1;
    for(long p=0;p<np;++p) {
        x[p]=coord(p,0,m,VARIANTS[v].dist,0.02);
        y[p]=coord(p,1,m,VARIANTS[v].dist,0.02);
        float a=(float)x[p], b=(float)y[p];
        if(a>=m)a=nextafterf((float)m,0.0f);
        if(b>=m)b=nextafterf((float)m,0.0f);
        xq[p]=a; yq[p]=b;
        ++counts[(int)a/tile+side*((int)b/tile)];
    }
    int nppmx=1;
    for(int t=0;t<ntile;++t)if(counts[t]>nppmx)nppmx=counts[t];
    float *packed=calloc((size_t)2*nppmx*ntile,sizeof *packed);
    if(!packed)return 1;
    for(long p=0;p<np;++p) {
        int t=(int)xq[p]/tile+side*((int)yq[p]/tile);
        size_t k=2*((size_t)nppmx*t+next[t]++);
        packed[k]=(float)xq[p]; packed[k+1]=(float)yq[p];
    }
    problem_t original={2,m,np,x,y,4096}, quantized={2,m,np,xq,yq,4096};
    dep_seq(&original,ref); dep_seq(&quantized,qref);
    if(dep_custom(&original,dbl))return 1;
    audit_float_cgppost2l(packed,q,counts,1.0f,nppmx,2,tile,tile,m+1,m+1,side,ntile);
    for(int i=0;i<m;++i)for(int j=0;j<m;++j) {
        double sum=q[i+65*j];
        if(i==0)sum+=q[m+65*j];
        if(j==0)sum+=q[i+65*m];
        if(i==0 && j==0)sum+=q[m+65*m];
        flt[i*m+j]=sum;
    }
    double tol=1e-12*np+1e-9;
    printf("%d,%d,%ld,%.12e,%.12e,%.12e,%.12e\n",v,omp_get_max_threads(),np,
        max_diff(&original,flt,ref),max_diff(&original,flt,qref),max_diff(&original,dbl,ref),tol);
    int bad=max_diff(&original,dbl,ref)>tol;
    free(x);free(y);free(xq);free(yq);free(ref);free(qref);free(dbl);free(flt);free(q);free(packed);
    return bad;
}
