#if __has_include(<flint/arb_poly.h>)
#include <flint/arb_poly.h>
#else
#include <arb_poly.h>
#endif
#include <stdio.h>
// c_k = [t^k] log(xi(1+t)); lambda_n = sum k binom(n,k)c_k
int main(void) {
    const int P=512, N=101;
    arb_poly_t s,z,h,g;
    arb_poly_init(s); arb_poly_init(z); arb_poly_init(h); arb_poly_init(g);
    arb_t a,b,sum;
    arb_init(a); arb_init(b); arb_init(sum); arb_one(a);
    arb_poly_set_coeff_si(s,0,1); arb_poly_set_coeff_si(s,1,1);
    arb_poly_zeta_series(z,s,a,1,N-1,P);
    arb_poly_shift_left(h,z,1); arb_poly_set_coeff_si(h,0,1);
    arb_poly_log_series(z,h,N,P);
    arb_poly_set_coeff_si(s,0,3);
    arb_poly_scalar_mul_2exp_si(h,s,-1);
    arb_poly_lgamma_series(g,h,N,P);
    arb_poly_add(h,z,g,P);
    arb_const_pi(a,P); arb_log(a,a,P); arb_mul_2exp_si(a,a,-1);
    fmpz_t w; fmpz_init(w);
    for(int n=1;n<N;n++){
        arb_mul_si(sum,a,-n,P);
        for(int k=1;k<=n;k++){
            fmpz_bin_uiui(w,n,k); fmpz_mul_ui(w,w,k);
            arb_poly_get_coeff_arb(b,h,k);
            arb_addmul_fmpz(sum,b,w,P);
        }
        if(!arb_is_positive(sum)) return 2;
        arb_printn(sum,60,0); puts("");
    }
    fmpz_clear(w); arb_clear(a); arb_clear(b); arb_clear(sum);
    arb_poly_clear(s); arb_poly_clear(z); arb_poly_clear(h); arb_poly_clear(g);
    flint_cleanup();
}
