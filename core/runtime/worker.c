#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <mujoco/mujoco.h>
extern void *basic_new_heap(void);
extern int basic_parse(void*,const char*),basic_expand(void*,void*);
extern char *basic_str(void*);
extern int sol_newSolution(const char*,const char*,const char*),sol_thermo(int),thermo_setTemperature(int,double),thermo_setPressure(int,double);
extern double thermo_density(int);
int main(int argc,char**argv){
 if(argc!=3)return 2;
 int n=atoi(argv[2]);double x=0;
 switch(argv[1][0]){
 case 's':{
 char buf[64];snprintf(buf,sizeof buf,"(x+1)^%d",n);
 void *a=basic_new_heap(),*b=basic_new_heap();
 if(basic_parse(a,buf)||basic_expand(b,a))return 3;
 puts(basic_str(b));return 0;}
 case 'm':{
 char error[512];
 mjSpec *s=mj_parseXMLString("<mujoco><option timestep='0.001' gravity='0 0 -9.81'/><worldbody><body><freejoint/><geom type='sphere' size='0.1'/></body></worldbody></mujoco>",NULL,error,sizeof error);
 if(!s)return 4;
 mjModel *m=mj_compile(s,NULL);if(!m)return 5;
 mjData *d=mj_makeData(m);if(!d)return 6;
 for(int i=0;i<n;i++)mj_step(m,d);
 x=d->qvel[2];if(fabs(x+0.00981*n)>1e-7)return 7;
 break;}
 case 'c':{
 int h=sol_newSolution("air.yaml","air","none");if(h<0)return 8;
 int t=sol_thermo(h);
 if(t<0||thermo_setTemperature(t,n)<0||thermo_setPressure(t,101325)<0)return 9;
 x=thermo_density(t);if(x<=0)return 10;break;}
 default:return 11;}
 if(!isfinite(x))return 12;
 printf("%.16g\n",x);return 0;}
