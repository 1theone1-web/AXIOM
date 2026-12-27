// Directed dyadic bounds, never converted to machine doubles.
#include <stdio.h>
#include <mpfr.h>
int main(void) {
    mpfr_t x;
    mpfr_init2(x, 704);
    mpz_t z;
    mpz_init(z);
    puts(mpfr_get_version());
    for (int k=0; k<=228; ++k) {
        for (int side=0; side<2; ++side) {
            mpfr_rnd_t rnd = side ? MPFR_RNDU : MPFR_RNDD;
            if (k==0) mpfr_const_euler(x,rnd);
            else if (k==1) {
                mpfr_const_pi(x,rnd);
                mpfr_log(x,x,rnd);
            } else if (k<=129) mpfr_log_ui(x,k-1,rnd);
            else mpfr_zeta_ui(x,k-128,rnd);
            if (!mpfr_number_p(x)) return 2;
            mpfr_mul_2ui(x,x,640,rnd);
            mpfr_get_z(z,x,rnd);
            gmp_printf("%Zd%c",z,side?'\n':' ');
        }
    }
    mpfr_clear(x);
    mpz_clear(z);
    mpfr_free_cache();
    return 0;
}
