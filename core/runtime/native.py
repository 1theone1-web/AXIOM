"""Linux glibc workers. The Rust adapter checks all ranges before dispatch."""
import sys
from importlib.metadata import version


def compute(engine, n):
    if engine == "symengine":
        from symengine import Symbol, expand
        return expand((Symbol("x") + 1) ** n)
    if engine == "mujoco":
        import mujoco as mj
        model = mj.MjModel.from_xml_string(
            '<mujoco><option timestep="0.001" gravity="0 0 -9.81"/>'
            '<worldbody><body><freejoint/><geom type="sphere" size="0.1"/>'
            '</body></worldbody></mujoco>')
        state = mj.MjData(model)
        mj.mj_step(model, state, nstep=n)
        velocity = float(state.qvel[2])
        if abs(velocity + 0.00981 * n) > 1e-7:
            raise ValueError("Free fall check failed")
        return velocity
    if engine == "cantera":
        import cantera as ct
        gas = ct.Solution("air.yaml", "air")
        gas.TP = n, 101325
        return gas.density
    if engine == "rdkit":
        from rdkit import Chem
        return Chem.GetPeriodicTable().GetAtomicWeight(n)
    raise ValueError("Unknown engine")


if __name__ == "__main__":
    engine, arg = sys.argv[1:]
    value = compute(engine, int(arg))
    print(version(engine))
    print(value)
