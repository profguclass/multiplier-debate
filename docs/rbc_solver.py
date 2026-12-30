"""
First-order perturbation solver (Dynare stoch_simul, order=1 equivalent).

Solves  E_t f(x_{t-1}, x_t, x_{t+1}, e_t) = 0  for the linear decision rule
    x_t - xbar = P (x_{t-1} - xbar) + Q e_t
using a generalized Schur (QZ) decomposition, and computes impulse responses,
HP-filtered theoretical moments and stochastic simulations.
"""
import numpy as np
from scipy import linalg, optimize, sparse
from scipy.sparse.linalg import spsolve

import rbc_model as M


def solve_steady_state(p, tol=1e-12):
    """Numerically solve the static model starting from the analytic values."""
    ss0 = M.steady_state(p)
    e0 = np.zeros(M.NE)
    f = lambda x: M.residuals(x, x, x, e0, p)
    sol = optimize.root(f, ss0, method="hybr", tol=tol)
    if not sol.success or np.max(np.abs(f(sol.x))) > 1e-9:
        raise RuntimeError("steady state not found: " + sol.message)
    return sol.x, np.max(np.abs(f(ss0)))


def jacobians(p, ss, h=1e-6):
    """Central-difference Jacobians F_-, F_0, F_+, F_e at the steady state."""
    e0 = np.zeros(M.NE)
    n = M.NV

    def jac(which, dim):
        J = np.zeros((n, dim))
        for j in range(dim):
            args_p = [ss.copy(), ss.copy(), ss.copy(), e0.copy()]
            args_m = [ss.copy(), ss.copy(), ss.copy(), e0.copy()]
            args_p[which][j] += h
            args_m[which][j] -= h
            J[:, j] = (M.residuals(*args_p, p) - M.residuals(*args_m, p)) / (2 * h)
        return J

    return jac(0, n), jac(1, n), jac(2, n), jac(3, M.NE)


def solve_linear(Fm, F0, Fp, Fe):
    """QZ solution of Fm x_{t-1} + F0 x_t + Fp E x_{t+1} + Fe e_t = 0.

    Stack z_t = [x_{t-1}; x_t] so that  A E z_{t+1} = B z_t  with
        A = [[I, 0], [F0, Fp]],   B = [[0, I], [-Fm, 0]].
    Generalized eigenvalues of (B, A) inside the unit circle are ordered first;
    a unique stable solution requires exactly n of them (Blanchard-Kahn).
    """
    n = Fm.shape[0]
    I, Z0 = np.eye(n), np.zeros((n, n))
    A = np.block([[I, Z0], [F0, Fp]])
    B = np.block([[Z0, I], [-Fm, Z0]])
    BB, AA, alpha, beta, Qz, Z = linalg.ordqz(B, A, sort="iuc", output="complex")
    with np.errstate(divide="ignore", invalid="ignore"):
        eig = np.abs(alpha / beta)
    n_stable = int(np.sum(eig < 1))
    if n_stable != n:
        raise RuntimeError(f"Blanchard-Kahn violated: {n_stable} stable roots, {n} needed")
    Z11, Z21 = Z[:n, :n], Z[n:, :n]
    P = np.real(Z21 @ np.linalg.inv(Z11))
    P[np.abs(P) < 1e-13] = 0.0
    Q = -np.linalg.solve(F0 + Fp @ P, Fe)
    finite = eig[np.isfinite(eig) & (eig > 1e-10)]
    return P, Q, np.sort(finite)


class Solution:
    """Convenience bundle: calibration, steady state and decision rule."""

    def __init__(self, **over):
        self.p = M.calibration(**over)
        self.ss, self.ss_resid_analytic = solve_steady_state(self.p)
        self.Fm, self.F0, self.Fp, self.Fe = jacobians(self.p, self.ss)
        self.P, self.Q, self.roots = solve_linear(self.Fm, self.F0, self.Fp, self.Fe)
        self.Sigma = np.array([[self.p["sigma_g"] ** 2]])

    def irf(self, T=20, size=None):
        """Dynare-style IRF to a one-standard-deviation epsi_g shock."""
        size = self.p["sigma_g"] if size is None else size
        X = np.zeros((T, M.NV))
        X[0] = self.Q[:, 0] * size
        for t in range(1, T):
            X[t] = self.P @ X[t - 1]
        X[np.abs(X) < 1e-14] = 0.0
        return X

    def state_columns(self):
        return [j for j in range(M.NV) if np.any(np.abs(self.Fm[:, j]) > 0)]

    def simulate(self, T, seed=0, burn=200):
        rng = np.random.default_rng(seed)
        e = rng.standard_normal(T + burn) * self.p["sigma_g"]
        X = np.zeros((T + burn, M.NV))
        for t in range(1, T + burn):
            X[t] = self.P @ X[t - 1] + self.Q[:, 0] * e[t]
        return X[burn:], e[burn:]

    def hp_moments(self, lam=1600, ngrid=512, nar=5):
        """HP-filtered theoretical autocovariances, as in Dynare's
        th_autocovariances.m: filter the spectral density on a 512-point grid
        and invert with an FFT."""
        n = M.NV
        P, Q, S = self.P, self.Q, self.Sigma
        freqs = np.arange(ngrid) * 2 * np.pi / ngrid
        gain = 4 * lam * (1 - np.cos(freqs)) ** 2 / (1 + 4 * lam * (1 - np.cos(freqs)) ** 2)
        spec = np.zeros((ngrid, n, n), dtype=complex)
        I = np.eye(n)
        for j, w in enumerate(freqs):
            H = np.linalg.solve(I - P * np.exp(-1j * w), Q)
            spec[j] = gain[j] ** 2 * (H @ S @ H.conj().T) / (2 * np.pi)
        acov = np.real(np.fft.ifft(spec, axis=0)) * 2 * np.pi
        Gamma0 = acov[0]
        sd = np.sqrt(np.clip(np.diag(Gamma0), 0, None))
        keep = sd > 1e-10
        corr = np.full((n, n), np.nan)
        corr[np.ix_(keep, keep)] = Gamma0[np.ix_(keep, keep)] / np.outer(sd[keep], sd[keep])
        ac = np.full((n, nar), np.nan)
        for k in range(1, nar + 1):
            ac[keep, k - 1] = np.diag(acov[k])[keep] / sd[keep] ** 2
        return dict(sd=sd, var=sd ** 2, corr=corr, autocorr=ac, keep=keep)


def hp_filter(x, lam=1600):
    """Cyclical component of the HP filter (columns of x)."""
    T = x.shape[0]
    D = sparse.diags([np.ones(T - 2), -2 * np.ones(T - 2), np.ones(T - 2)],
                     [0, 1, 2], shape=(T - 2, T))
    A = (sparse.eye(T) + lam * D.T @ D).tocsc()
    trend = np.column_stack([spsolve(A, x[:, j]) for j in range(x.shape[1])])
    return x - trend
