#include <array>
#include <cmath>
#include <iostream>
#include <random>
#include <vector>
#include <iomanip>
#include <cstdlib>
#include <algorithm>
using namespace std;
// Unit quaternions. Scalar part = half the fundamental trace.
struct Q{
 double a=1,x=0,y=0,z=0;
 Q inv()const{return {a,-x,-y,-z};}
 Q operator*(Q b)const{return {a*b.a-x*b.x-y*b.y-z*b.z,
 a*b.x+x*b.a+y*b.z-z*b.y,a*b.y+y*b.a+z*b.x-x*b.z,a*b.z+z*b.a+x*b.y-y*b.x};}
 Q operator+(Q b)const{return {a+b.a,x+b.x,y+b.y,z+b.z};}
 double dot(Q b)const{return x*b.x+y*b.y+z*b.z;}
 double norm2()const{return a*a+dot(*this);}
 Q normalized()const{double r=sqrt(norm2());return {a/r,x/r,y/r,z/r};}
};
struct Grid{
 int L,T,V,S;
 vector<array<int,8>> nb;
 vector<array<Q,4>> u;
 mt19937 gen;
 normal_distribution<double> normal;
 double uniform(){return (gen()+0.5)/4294967296.;}
 Q haar(){return Q{normal(gen),normal(gen),normal(gen),normal(gen)}.normalized();}
 Grid(int l,int t,unsigned seed):L(l),T(t),V(l*l*l*t),S(l*l*l),nb(V),u(V),gen(seed){
  for(int i=0;i<V;i++)for(int d=0,k=1;d<4;d++,k*=L){
   int n=d==3?T:L,c=i/k%n;
   nb[i][d]=i+(c==n-1?1-n:1)*k;
   nb[i][d+4]=i+(c==0?n-1:-1)*k;
  }
 }
 Q step(int &i,int d)const{
  int j=i;i=nb[i][d];
  return d<4?u[j][d]:u[i][d-4].inv();
 }
 Q rect(int i,int d,int e,int w=1,int h=1)const{
  Q p;
  for(int dir:{d,e,d^4,e^4})
   for(int j=0;j<((dir&3)==(d&3)?w:h);j++)p=p*step(i,dir);
  return p;
 }
 Q staple(int i,int d)const{
  Q s{0,0,0,0};
  for(int e=0;e<8;e++)if((e&3)!=d){
   int j=nb[i][d];Q v=step(j,e);v=v*step(j,d+4);v=v*step(j,e^4);s=s+v;
  }
  return s;
 }
 double sweep(double beta){
  int count=0;
  for(int i=0;i<V;i++)for(int d=0;d<4;d++){
   Q s=staple(i,d),old=u[i][d];
   // Symmetric small rotation about an isotropic axis.
   Q axis=Q{0,normal(gen),normal(gen),normal(gen)}.normalized();
   Q rot{sqrt(0.84),.4*axis.x,.4*axis.y,.4*axis.z};
   Q next=(rot*old).normalized();
   if(log(uniform())<beta*((next*s).a-(old*s).a)){u[i][d]=next;count++;}
  }
  return count/(4.*V);
 }
 vector<double> measure()const{
  vector<double> m(4+6*T);
  for(int i=0;i<V;i++){
   for(int d=0;d<4;d++)for(int e=d+1;e<4;e++)
    for(int j=0;j<4;j++)m[j]+=rect(i,d,e,1+j%2,1+j/2).a/(6.*V);
   Q b[3];
   for(int k=0;k<3;k++){
    int d=(k+1)%3,e=(k+2)%3;
    b[k]=rect(i,d,e)+rect(i,e,d+4)+rect(i,d+4,e+4)+rect(i,e+4,d);
   }
   double x=b[0].dot(b[0]),y=b[1].dot(b[1]),z=b[2].dot(b[2]);
   double *r=&m[4+6*(i/S)];
   r[0]+=(x+y+z)/sqrt(3.);
   r[1]+=(x-y)/sqrt(2.);r[2]+=(x+y-2*z)/sqrt(6.);
   for(int k=0;k<3;k++)r[3+k]+=sqrt(2.)*b[k].dot(b[(k+1)%3]);
  }
  for(size_t k=4;k<m.size();k++)m[k]/=16.*S;
  return m;
 }
 bool check(){
  for(int i=0;i<V;i++)for(int d=0;d<8;d++)if(nb[nb[i][d]][d^4]!=i)return false;
  auto cold=measure();
  for(int k=0;k<4;k++)if(abs(cold[k]-1)>1e-10)return false;
  for(auto &site:u)for(auto &q:site)q=haar();
  auto a=measure();Q s=staple(0,0),old=u[0][0],q=haar();u[0][0]=q;
  if(abs((measure()[0]-a[0])*6*V-((q*s).a-(old*s).a))>1e-9)return false;
  u[0][0]=old;
  vector<Q> g(V);for(auto &v:g)v=haar();
  for(int i=0;i<V;i++)for(int d=0;d<4;d++)u[i][d]=g[i]*u[i][d]*g[nb[i][d]].inv();
  auto b=measure();
  for(size_t j=0;j<a.size();j++)if(abs(a[j]-b[j])>1e-10)return false;
  return true;
 }
};
int main(int argc,char**v){
 if(argc!=9)return 1;
 int L=atoi(v[1]),T=atoi(v[2]),warm=atoi(v[5]),n=atoi(v[6]),stride=atoi(v[7]);
 double beta=atof(v[3]);
 if((L!=4&&L!=6)||(T!=8&&T!=12))return 1;
 if(!Grid(L,T,17).check())return 2;
 Grid grid(L,T,strtoul(v[4],nullptr,10));
 if(atoi(v[8]))for(auto &site:grid.u)for(auto &link:site)link=grid.haar();
 cout<<setprecision(17);
 for(int i=0;i<warm;i++)grid.sweep(beta);
 for(int i=0;i<n;i++){
  double accept=0;
  for(int j=0;j<stride;j++)accept+=grid.sweep(beta)/stride;
  cout<<accept;
  for(double x:grid.measure())cout<<" "<<x;
  cout<<"\n";
 }
 for(auto &site:grid.u)for(auto q:site)if(!(abs(q.norm2()-1)<1e-12))return 3;
}
