#include <GraphMol/PeriodicTable.h>
#include <cstdio>
#include <cstdlib>
int main(int argc,char**argv){
 if(argc!=2)return 1;
 int z=atoi(argv[1]); if(z<1||z>118)return 2;
 printf("%.12g\n",RDKit::PeriodicTable::getTable()->getAtomicWeight(z));
}
