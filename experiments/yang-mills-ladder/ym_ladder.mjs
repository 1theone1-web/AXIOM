// Exact SU(2) 1-plaquette and 2-plaquette Kogut-Susskind ladder test.
// Basis: |n1, n2, nr> with ni = 2*ji (integers >= 0).
// Triangle rule: |n1-n2| <= nr <= n1+n2, (n1+n2+nr) even.
// Normalization matches the 1-plaquette toy model:
//   H_E(1p) = n1*(n1+2)
//   H_E(2p) = (3*n1*(n1+2) + 3*n2*(n2+2) + nr*(nr+2)) / 4
//   H_B     = -t * (chi_{1/2}(U1) + chi_{1/2}(U2))

const FACT = [1n];
for (let i = 1; i <= 60; i++) FACT.push(FACT[i - 1] * BigInt(i));

function triOk(a, b, c) {
  return (a + b + c) % 2 === 0 && c >= Math.abs(a - b) && c <= a + b;
}

// Exact Racah formula for Wigner 6j symbol {a/2 b/2 c/2; d/2 e/2 f/2}
// using doubled integers (a..f >= 0).
function deltaSqNumDen(a, b, c) {
  const i1 = (a + b - c) / 2;
  const i2 = (a - b + c) / 2;
  const i3 = (-a + b + c) / 2;
  const i4 = (a + b + c) / 2 + 1;
  return [FACT[i1] * FACT[i2] * FACT[i3], FACT[i4]];
}

function wigner6j(a, b, c, d, e, f) {
  if (!triOk(a, b, c) || !triOk(a, e, f) || !triOk(d, b, f) || !triOk(d, e, c)) return 0;
  const [n1, d1] = deltaSqNumDen(a, b, c);
  const [n2, d2] = deltaSqNumDen(a, e, f);
  const [n3, d3] = deltaSqNumDen(d, b, f);
  const [n4, d4] = deltaSqNumDen(d, e, c);

  const a1 = (a + b + c) / 2;
  const a2 = (a + e + f) / 2;
  const a3 = (d + b + f) / 2;
  const a4 = (d + e + c) / 2;
  const b1 = (a + b + d + e) / 2;
  const b2 = (b + c + e + f) / 2;
  const b3 = (c + a + f + d) / 2;

  const tMin = Math.max(a1, a2, a3, a4);
  const tMax = Math.min(b1, b2, b3);
  if (tMin > tMax) return 0;

  let sum = 0;
  for (let t = tMin; t <= tMax; t++) {
    const num = FACT[t + 1];
    const den =
      FACT[t - a1] * FACT[t - a2] * FACT[t - a3] * FACT[t - a4] *
      FACT[b1 - t] * FACT[b2 - t] * FACT[b3 - t];
    // Convert ratio carefully using BigInt -> scaled float
    const sign = (t % 2 === 0) ? 1 : -1;
    sum += sign * Number(num) / Number(den);
  }
  const pref = Math.sqrt(Number(n1 * n2 * n3 * n4) / Number(d1 * d2 * d3 * d4));
  return pref * sum;
}

function matElU1(s, sp, usePhase) {
  // U1 shifts n1 and nr by +-1, keeping n2 fixed
  if (s.n2 !== sp.n2) return 0;
  if (Math.abs(s.n1 - sp.n1) !== 1 || Math.abs(s.nr - sp.nr) !== 1) return 0;
  const w = wigner6j(s.n1, sp.n1, 1, sp.nr, s.nr, s.n2);
  const dimFactor = Math.sqrt((s.n1 + 1) * (sp.n1 + 1) * (s.nr + 1) * (sp.nr + 1));
  const phase = usePhase ? (((s.n1 + sp.n1 + s.nr + sp.nr) / 2 + s.n2) % 2 === 0 ? 1 : -1) : 1;
  return phase * dimFactor * w * w;
}

function matElU2(s, sp, usePhase) {
  // Swap (n1, n2)
  return matElU1({ n1: s.n2, n2: s.n1, nr: s.nr }, { n1: sp.n2, n2: sp.n1, nr: sp.nr }, usePhase);
}

// Re-orthogonalized Lanczos for lowest k eigenvalues of a symmetric matrix (sparse matvec)
function lanczosLowest(n, matvec, k = 3, maxIter = 80) {
  const m = Math.min(maxIter, n);
  // Deterministic starting vector favoring low-energy states
  const V = [];
  const v0 = new Float64Array(n);
  let norm = 0;
  for (let i = 0; i < n; i++) {
    v0[i] = 1.0 / (1 + i * 0.17) + (i === 0 ? 0.5 : 0);
    norm += v0[i] * v0[i];
  }
  norm = Math.sqrt(norm);
  for (let i = 0; i < n; i++) v0[i] /= norm;
  V.push(v0);

  const alpha = new Float64Array(m);
  const beta = new Float64Array(m);
  let steps = 0;
  for (let j = 0; j < m; j++) {
    const w = matvec(V[j]);
    let a = 0;
    for (let i = 0; i < n; i++) a += V[j][i] * w[i];
    alpha[j] = a;
    for (let i = 0; i < n; i++) {
      w[i] -= a * V[j][i] + (j > 0 ? beta[j - 1] * V[j - 1][i] : 0);
    }
    // Full re-orthogonalization (twice for machine precision)
    for (let pass = 0; pass < 2; pass++) {
      for (let p = 0; p <= j; p++) {
        let dot = 0;
        for (let i = 0; i < n; i++) dot += V[p][i] * w[i];
        for (let i = 0; i < n; i++) w[i] -= dot * V[p][i];
      }
    }
    let b = 0;
    for (let i = 0; i < n; i++) b += w[i] * w[i];
    b = Math.sqrt(b);
    beta[j] = b;
    steps = j + 1;
    if (b < 1e-13 || j + 1 >= m) break;
    for (let i = 0; i < n; i++) w[i] /= b;
    V.push(w);
  }
  return tridiagEigenvalues(alpha, beta, steps).slice(0, k);
}

// Symmetric tridiagonal eigenvalue solver (implicit QL shift)
function tridiagEigenvalues(alpha, beta, n) {
  const d = Array.from(alpha.slice(0, n));
  const e = new Array(n).fill(0);
  for (let i = 0; i < n - 1; i++) e[i] = beta[i];
  e[n - 1] = 0;

  for (let l = 0; l < n; l++) {
    let iter = 0;
    while (true) {
      let m = l;
      for (; m < n - 1; m++) {
        const dd = Math.abs(d[m]) + Math.abs(d[m + 1]);
        if (Math.abs(e[m]) + dd === dd) break;
      }
      if (m === l) break;
      if (++iter > 100) throw new Error('QL did not converge');
      let g = (d[l + 1] - d[l]) / (2 * e[l]);
      let r = Math.hypot(g, 1);
      g = d[m] - d[l] + e[l] / (g + (g >= 0 ? r : -r));
      let s = 1, c = 1, p = 0;
      let i = m - 1;
      for (; i >= l; i--) {
        let f = s * e[i];
        let b = c * e[i];
        r = Math.hypot(f, g);
        e[i + 1] = r;
        if (r === 0) {
          d[i + 1] -= p;
          e[m] = 0;
          break;
        }
        s = f / r;
        c = g / r;
        g = d[i + 1] - p;
        r = (d[i] - g) * s + 2 * c * b;
        p = s * r;
        d[i + 1] = g + p;
        g = c * r - b;
      }
      if (r === 0 && i >= l) continue;
      d[l] -= p;
      e[l] = g;
      e[m] = 0;
    }
  }
  return d.sort((x, y) => x - y);
}

// ---------- 1-plaquette verification & Gershgorin comparison ----------
function runOnePlaquette(N = 64) {
  const ts = [0, 0.5, 1.0, 1.5, 2.0, 3.0, 5.0, 8.0, 12.0];
  const rows = [];
  for (const t of ts) {
    const a = new Float64Array(N);
    const b = new Float64Array(N);
    for (let n = 0; n < N; n++) {
      a[n] = n * (n + 2);
      if (n < N - 1) b[n] = -t;
    }
    const ev = tridiagEigenvalues(a, b, N);
    const gap = ev[1] - ev[0];
    const oldBound = 3 - 2 * t;
    const gershBound = Math.min(3 - t, 8 - 2 * t);
    rows.push({ t, E0: ev[0], E1: ev[1], gap, oldBound, gershBound });
  }
  return rows;
}

// ---------- 2-plaquette basis & sparse operator builder ----------
function buildTwoPlaquette(nMax, usePhase = false) {
  const basis = [];
  const index = new Map();
  for (let n1 = 0; n1 <= nMax; n1++) {
    for (let n2 = 0; n2 <= nMax; n2++) {
      for (let nr = Math.abs(n1 - n2); nr <= Math.min(nMax, n1 + n2); nr++) {
        if ((n1 + n2 + nr) % 2 !== 0) continue;
        const key = `${n1},${n2},${nr}`;
        index.set(key, basis.length);
        const HE = (3 * n1 * (n1 + 2) + 3 * n2 * (n2 + 2) + nr * (nr + 2)) / 4;
        basis.push({ n1, n2, nr, HE });
      }
    }
  }
  const adj1 = Array.from({ length: basis.length }, () => []);
  const adj2 = Array.from({ length: basis.length }, () => []);
  for (let i = 0; i < basis.length; i++) {
    const s = basis[i];
    for (const d1 of [-1, 1]) {
      for (const dr of [-1, 1]) {
        const key = `${s.n1 + d1},${s.n2},${s.nr + dr}`;
        const j = index.get(key);
        if (j === undefined) continue;
        const val = matElU1(s, basis[j], usePhase);
        if (Math.abs(val) > 1e-15) adj1[i].push([j, val]);
      }
    }
    for (const d2 of [-1, 1]) {
      for (const dr of [-1, 1]) {
        const key = `${s.n1},${s.n2 + d2},${s.nr + dr}`;
        const j = index.get(key);
        if (j === undefined) continue;
        const val = matElU2(s, basis[j], usePhase);
        if (Math.abs(val) > 1e-15) adj2[i].push([j, val]);
      }
    }
  }
  return { basis, index, adj1, adj2 };
}

function checkCommutationAndNorm(sys) {
  const { basis, adj1, adj2 } = sys;
  let maxComm = 0;
  let maxNormErr = 0;
  let tested = 0;
  const maxN = Math.max(...basis.map(s => Math.max(s.n1, s.n2, s.nr)));
  for (let i = 0; i < basis.length; i++) {
    const s = basis[i];
    // Interior states away from truncation cutoff (need margin 2 for [U1, U2] and U1^2)
    if (s.n1 + 2 > maxN || s.n2 + 2 > maxN || s.nr + 2 > maxN) continue;
    tested++;
    // Compute ||U1 |i>||^2 -> expected 1 if n1==0 else 2
    let normSq = 0;
    for (const [, v] of adj1[i]) normSq += v * v;
    const expected = s.n1 === 0 ? 1 : 2;
    maxNormErr = Math.max(maxNormErr, Math.abs(normSq - expected));

    // Compute (U1 U2 - U2 U1) |i>
    const map12 = new Map();
    for (const [k, v2] of adj2[i]) {
      for (const [j, v1] of adj1[k]) {
        map12.set(j, (map12.get(j) || 0) + v1 * v2);
      }
    }
    for (const [k, v1] of adj1[i]) {
      for (const [j, v2] of adj2[k]) {
        map12.set(j, (map12.get(j) || 0) - v2 * v1);
      }
    }
    for (const diff of map12.values()) maxComm = Math.max(maxComm, Math.abs(diff));
  }
  return { tested, maxNormErr, maxComm };
}

console.log('=== 1-PLAQUETTE SU(2) (N=64) ===');
for (const r of runOnePlaquette(64)) {
  console.log(
    `t=${r.t.toFixed(1).padStart(4)} | E0=${r.E0.toFixed(6).padStart(11)} | E1=${r.E1.toFixed(6).padStart(11)} | gap=${r.gap.toFixed(6).padStart(10)} | old=${r.oldBound.toFixed(1).padStart(5)} | gersh=${r.gershBound.toFixed(1).padStart(5)}`
  );
}

console.log('\n=== OPERATOR CHECKS (2-PLAQUETTE, nMax=6) ===');
for (const usePhase of [false, true]) {
  const sys = buildTwoPlaquette(6, usePhase);
  const chk = checkCommutationAndNorm(sys);
  console.log(`usePhase=${usePhase} | dim=${sys.basis.length} | interior=${chk.tested} | maxNormErr=${chk.maxNormErr.toExponential(2)} | max|[U1,U2]|=${chk.maxComm.toExponential(2)}`);
}

// Use whichever passes exact commutation test (verify manually in output first)
const sysCheck = buildTwoPlaquette(6, false);
const chk0 = checkCommutationAndNorm(sysCheck);
const usePhaseBest = chk0.maxComm < 1e-10 ? false : true;
console.log(`\nSelected usePhase=${usePhaseBest}`);

const ts = [0, 0.5, 1.0, 1.5, 2.0, 3.0, 5.0, 8.0];
for (const nMax of [4, 6, 8]) {
  const sys = buildTwoPlaquette(nMax, usePhaseBest);
  console.log(`\n=== 2-PLAQUETTE SU(2) LADDER (nMax=${nMax}, dim=${sys.basis.length}) ===`);
  for (const t of ts) {
    const matvec = (x) => {
      const y = new Float64Array(x.length);
      for (let i = 0; i < x.length; i++) {
        let sum = sys.basis[i].HE * x[i];
        for (const [j, v] of sys.adj1[i]) sum -= t * v * x[j];
        for (const [j, v] of sys.adj2[i]) sum -= t * v * x[j];
        y[i] = sum;
      }
      return y;
    };
    const ev = lanczosLowest(sys.basis.length, matvec, 3, Math.min(100, sys.basis.length));
    console.log(
      `t=${t.toFixed(1).padStart(4)} | E0=${ev[0].toFixed(6).padStart(11)} | E1=${ev[1].toFixed(6).padStart(11)} | E2=${ev[2].toFixed(6).padStart(11)} | gap=${(ev[1]-ev[0]).toFixed(6).padStart(10)}`
    );
  }
}
