#include <btBulletDynamicsCommon.h>
#include <ginac/ginac.h>
#include <mutex>
// Falling sphere in vacuum. Return vertical velocity after n fixed steps.
extern "C" double fall(double g, double t, int n) noexcept {
 try {
  btDefaultCollisionConfiguration cfg;
  btCollisionDispatcher dispatcher(&cfg);
  btDbvtBroadphase broad;
  btSequentialImpulseConstraintSolver solver;
  btDiscreteDynamicsWorld world(&dispatcher,&broad,&solver,&cfg);
  world.setGravity(btVector3(0,-g,0));
  btSphereShape sphere(1);
  btVector3 inertia;
  sphere.calculateLocalInertia(1,inertia);
  btRigidBody body(1,nullptr,&sphere,inertia);
  body.setActivationState(DISABLE_DEACTIVATION);
  world.addRigidBody(&body);
  for(int i=0;i<n;i++) world.stepSimulation(t/n,0);
  double v=body.getLinearVelocity().y();
  world.removeRigidBody(&body);
  return v;
 } catch(...) {return NAN;}
}
// Exact polynomial identity, ascending integer coefficients.
extern "C" int identity(const int* a,int n,const int* b,int m) noexcept {
 try {
  static std::mutex lock;
  std::lock_guard<std::mutex> guard(lock);
  using namespace GiNaC;
  symbol x("x");
  ex lhs=0,rhs=0;
  while(n) lhs=lhs*x+a[--n];
  while(m) rhs+=numeric(b[m-1])*pow(x,m-1),--m;
  return (lhs-rhs).expand().is_zero();
 } catch(...) {return -1;}
}
