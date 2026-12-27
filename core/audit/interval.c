// Independent Arb endpoint enclosures for monotone and corner-extremal operations.
#if __has_include(<flint/arb.h>)
#include <flint/arb.h>
#else
#include <arb.h>
#endif
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

int main(int argc, char **argv) {
    if (argc != 6) return 2;
    const slong prec = 256;
    double a[3], b[2];
    for (int i=0; i<2; i++) {
        a[i]=strtod(argv[i+2],NULL);
        b[i]=strtod(argv[i+4],NULL);
        if (!isfinite(a[i]) || !isfinite(b[i])) return 2;
    }
    const char *op=argv[1];
    int count=2;
    if (!strcmp(op,"sqr") && a[0]<0 && a[1]>0) a[count++]=0;
    arb_t x,y,z;
    arf_t lo,hi;
    arb_init(x); arb_init(y); arb_init(z);
    arf_init(lo); arf_init(hi);
    for (int i=0;i<count;i++) for(int j=0;j<2;j++) {
        arb_set_d(x,a[i]); arb_set_d(y,b[j]);
        if (!strcmp(op,"add")) arb_add(z,x,y,prec);
        else if (!strcmp(op,"sub")) arb_sub(z,x,y,prec);
        else if (!strcmp(op,"mul")) arb_mul(z,x,y,prec);
        else if (!strcmp(op,"div")) arb_div(z,x,y,prec);
        else if (!strcmp(op,"sqr")) arb_mul(z,x,x,prec);
        else if (!strcmp(op,"sqrt")) arb_sqrt(z,x,prec);
        else return 2;
        if (!arb_is_finite(z)) return 3;
        arb_get_interval_arf(lo,hi,z,prec);
        printf("%.17g %.17g\n",arf_get_d(lo,ARF_RND_FLOOR),arf_get_d(hi,ARF_RND_CEIL));
    }
    arb_clear(x); arb_clear(y); arb_clear(z); arf_clear(lo); arf_clear(hi);
    flint_cleanup();
    return 0;
}
