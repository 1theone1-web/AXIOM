// Appended to the unchanged Grid definition in su2.cpp by su2_signal.py.
Grid smooth(Grid g){
 for(int round=0;round<4;round++){
  auto next=g.u;
  for(int i=0;i<g.V;i++)for(int d=0;d<3;d++){
   Q link=g.u[i][d],sum=link+link+link+link;
   for(int e:{0,1,2,4,5,6})if((e&3)!=d){
    int j=i;
    Q path=g.step(j,e);
    path=path*g.step(j,d);
    path=path*g.step(j,e^4);
    sum=sum+path;
   }
   if(!(sum.norm2()>1e-24))exit(4);
   next[i][d]=sum.normalized();
  }
  g.u.swap(next);
 }
 return g;
}
bool check_ape(){
 Grid a(4,8,91);
 for(auto &site:a.u)for(auto &q:site)q=a.haar();
 Grid b=a;
 vector<Q> h(a.V);
 for(auto &q:h)q=a.haar();
 for(int i=0;i<a.V;i++)for(int d=0;d<4;d++)
  b.u[i][d]=h[i]*a.u[i][d]*h[a.nb[i][d]].inv();
 auto x=smooth(a),y=smooth(b);
 for(int i=0;i<a.V;i++)for(int d=0;d<4;d++){
  Q p=x.u[i][d],r=h[i]*p*h[a.nb[i][d]].inv();
  if(abs(p.norm2()-1)>1e-12||abs((r*y.u[i][d].inv()).a-1)>1e-12)return false;
  if(d==3&&abs((p*a.u[i][d].inv()).a-1)>1e-12)return false;
 }
 return true;
}
int main(int argc,char**v){
 if(argc!=9||!check_ape())return 1;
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
  for(double x:smooth(grid).measure())cout<<" "<<x;
  cout<<"\n";
 }
 for(auto &site:grid.u)for(auto q:site)if(!(abs(q.norm2()-1)<1e-12))return 3;
}
