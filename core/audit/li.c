#if __has_include(<flint/arb_poly.h>)
#include <flint/arb_poly.h>
#else
#include <arb_poly.h>
#endif
#include <stdio.h>
// n [z^n] log(2 xi(1/(1-z))). Higher powers cannot affect n.
int main(void){
 const slong N=101,P=384;
 arb_poly_t s,t,g,h,u;
 arb_poly_init(s);arb_poly_init(t);arb_poly_init(g);arb_poly_init(h);arb_poly_init(u);
 arb_t a,b;arb_init(a);arb_init(b);arb_one(a);
 for(int i=0;i<N;i++) arb_poly_set_coeff_si(s,i,1);
 arb_poly_zeta_series(t,s,a,1,N,P);
 arb_poly_set(u,s);arb_poly_set_coeff_si(u,0,0);
 arb_poly_mullow(h,t,u,N,P);arb_poly_set_coeff_si(h,0,1);
 arb_poly_log_series(t,h,N,P);
 arb_poly_scalar_mul_2exp_si(u,s,-1);
 arb_poly_lgamma_series(g,u,N,P);
 arb_const_pi(a,P);arb_log(a,a,P);
 arb_poly_scalar_mul(h,u,a,P);
 arb_poly_sub(g,g,h,P);arb_poly_add(g,g,t,P);
 for(int i=1;i<N;i++){
  arb_poly_get_coeff_arb(b,g,i);arb_mul_ui(b,b,i,P);arb_add_ui(b,b,1,P);
  if(!arb_is_finite(b))return 2;
  printf("%d ",i);arb_printn(b,32,0);puts("");
 }
 arb_clear(a);arb_clear(b);arb_poly_clear(s);arb_poly_clear(t);arb_poly_clear(g);arb_poly_clear(h);arb_poly_clear(u);flint_cleanup();
}
