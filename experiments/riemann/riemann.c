#include <flint/arb.h>
#include <flint/fmpz.h>
#include <stdio.h>
#include <flint/acb_dirichlet.h>
int main(){
arb_t t,count;arb_init(t);arb_init(count);arb_set_ui(t,1000);
acb_dirichlet_zeta_nzeros(count,t,128);
fmpz_t n;fmpz_init(n);
if(!arb_get_unique_fmpz(n,count))return 1;
long len=fmpz_get_si(n);fprintf(stderr,"N(1000)=%ld\n",len);
if(len<=0||len>2000)return 2;
arb_ptr roots=_arb_vec_init(len);fmpz_one(n);
acb_dirichlet_hardy_z_zeros(roots,n,len,96);
puts("index,imaginary_part_interval");
for(long i=0;i<len;i++){
if(!arb_is_positive(roots+i)||!arb_lt(roots+i,t)||(i&&!arb_lt(roots+i-1,roots+i)))return 3;
printf("%ld,",i+1);arb_printn(roots+i,24,0);puts("");
}
fprintf(stderr,"Verified %ld disjoint intervals on critical line\n",len);}
