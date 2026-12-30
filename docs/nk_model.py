"""
Medium-scale New Keynesian version of the RBC model of part 1 (Fiscal_Shock.mod).

Added to the RBC model (habits, investment adjustment costs, distortionary taxes, debt-financed spending rule):
  * monopolistic competition: intermediate firms with price elasticity eps_p (price markup mu_p) and real
    marginal cost mc_t;
  * Calvo prices with partial indexation to last period's inflation (theta_p, iota_p), written recursively
    with the auxiliary sums x1, x2, the optimal relative reset price p*_t and price dispersion v_p;
  * Calvo wages set by a union for differentiated labour (Erceg, Henderson and Levin 2000), with partial
    indexation (theta_w, iota_w), wage elasticity eps_w (markup mu_w), the auxiliary sums G1, G2 and the
    optimal real reset wage w*_t;
  * rule-of-thumb households (Gali, Lopez-Salido and Valles 2007), share omega, who spend their current
    after-tax wage income; the union weighs both types' marginal utilities; savers pay all lump-sum taxes;
  * an inertial Taylor rule with a monetary shock (nominal=True); with nominal=False the price level is
    constant, pi_t = 1, as in part 1.

With theta_p = theta_w = 0, mu_p = mu_w = 1, omega = 0 and nominal=False the model is part 1's RBC model
(tested). Government bonds are nominal: b_{t-1}/pi_t, as in part 1. Variables in LOG_VARS are stored in logs.
"""
import sys
from pathlib import Path

import numpy as np
from scipy import optimize

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "1_DSGE_RBC_model" / "python_replication"))
import rbc_model as M                  # noqa: E402  (part 1: base parameters)
from rbc_solver import solve_linear    # noqa: E402

VARS = ["y", "c", "inve", "h", "k", "rk", "w", "R", "pi", "g", "tau_c", "tau_i", "b", "tax", "tau_LS",
        "llambda", "mmu", "llambda_mmu",                      # part 1's 18 variables
        "mc", "pstar", "x1", "x2", "vp",                      # price setting
        "wstar", "G1", "G2",                                  # wage setting
        "co", "cr", "lamr"]                                   # optimizers' and rule-of-thumb consumption
IDX = {v: i for i, v in enumerate(VARS)}
NV = len(VARS)
SHOCKS = ["epsi_g", "epsi_R"]
LOG_VARS = set(M.LOG_VARS) | {"mc", "pstar", "x1", "x2", "vp", "wstar", "G1", "G2", "co", "cr", "lamr"}

NK = dict(
    nominal=True,              # Taylor rule (True) or constant price level (False, part 1)
    eps_p=6.0, mu_p=None,      # price elasticity; markup eps/(eps-1) = 1.2 unless set
    theta_p=0.75, iota_p=0.5,  # Calvo: average price duration 4 quarters; partial indexation
    eps_w=6.0, mu_w=None,      # wage elasticity; markup 1.2 unless set
    theta_w=0.75, iota_w=0.5,  # Calvo wages
    omega=0.0,                 # share of rule-of-thumb households (0.3 when switched on)
    rho_R=0.8, phi_pi=1.5, phi_y=0.125,   # inertial Taylor rule (quarterly; output relative to steady state)
)


def calibration(**over):
    """Part 1's calibration (CalibrationSS.m) with NK steady-state markups and household shares."""
    nk = dict(NK)
    for key in list(over):
        if key in nk:
            nk[key] = over.pop(key)
    p = M.calibration(**over)
    p.update(nk)
    p["mu_p"] = p["eps_p"] / (p["eps_p"] - 1) if p["mu_p"] is None else p["mu_p"]
    p["mu_w"] = p["eps_w"] / (p["eps_w"] - 1) if p["mu_w"] is None else p["mu_w"]
    b_, d_, ti, tc, a, h, s = (p["beta"], p["delta"], p["tau_i"], p["tau_c"], p["alpha"], p["h"], p["sigma"])
    mc = 1 / p["mu_p"]
    rk = p["rk"]                                    # from the capital Euler equation, unchanged
    w = (mc / ((1 / (1 - a)) ** (1 - a) * (1 / a) ** a * rk ** a)) ** (1 / (1 - a))
    k = a / (1 - a) * w / rk * h
    y = k ** a * h ** (1 - a)
    d = y - w * h - rk * k                          # monopoly profits, (1 - mc) y
    i = d_ * k
    g = p["gamma_g"] * y
    c = y - i - g
    om = p["omega"]
    cr = (1 - ti) * w * h / (1 + tc)
    co = (c - om * cr) / (1 - om)
    if co <= 0 or cr <= 0:
        raise ValueError("non-positive consumption in steady state")
    lam = (1 - b_ * p["theta"]) * ((1 - p["theta"]) * co) ** (-s) / (1 + tc)
    lamr = cr ** (-s) / (1 + tc)
    lbar = (1 - om) * lam + om * lamr
    alpha_ell = lbar * w * (1 - ti) / (p["mu_w"] * h ** (1 / p["varphi"]))   # hours stay at part 1's level
    b = p["gamma_b"] * y
    tau_LS = g + (1 - 1 / p["R"]) * b - tc * c - ((rk - d_) * k + w * h + d) * ti
    tax = tc * c + ((rk - d_) * k + w * h + d) * ti + tau_LS
    p.update(mc=mc, w=w, k=k, y=y, d=d, i=i, g=g, c=c, co=co, cr=cr, lam=lam, mu=lam, lamr=lamr, lbar=lbar,
             alpha_ell=alpha_ell, b=b, tau_LS=tau_LS, tax=tax)
    p["x1"] = lam * mc * y / (1 - b_ * p["theta_p"])
    p["x2"] = lam * y / (1 - b_ * p["theta_p"])
    p["G1"] = alpha_ell * h ** (1 + 1 / p["varphi"]) / (1 - b_ * p["theta_w"])
    p["G2"] = lbar * (1 - ti) * h / (1 - b_ * p["theta_w"])
    return p


def steady_state(p):
    lv = dict(y=p["y"], c=p["c"], inve=p["i"], h=p["h"], k=p["k"], rk=p["rk"], w=p["w"], R=p["R"], pi=1.0,
              g=p["g"], tau_c=p["tau_c"], tau_i=p["tau_i"], b=p["b"], tax=p["tax"], tau_LS=p["tau_LS"],
              llambda=p["lam"], mmu=p["mu"], llambda_mmu=1.0, mc=p["mc"], pstar=1.0, x1=p["x1"], x2=p["x2"],
              vp=1.0, wstar=p["w"], G1=p["G1"], G2=p["G2"], co=p["co"], cr=p["cr"], lamr=p["lamr"])
    return np.array([np.log(lv[n]) if n in LOG_VARS else lv[n] for n in VARS])


def residuals(xm, x, xp, e, p):
    """29 equilibrium conditions f(x_{t-1}, x_t, x_{t+1}, e_t) = 0."""
    def mk(vec):
        return lambda n: np.exp(vec[IDX[n]]) if n in LOG_VARS else vec[IDX[n]]
    V, L, F = mk(x), mk(xm), mk(xp)
    bet, sig, th = p["beta"], p["sigma"], p["theta"]
    dl, kap, al = p["delta"], p["kappa"], p["alpha"]
    ep, tp, ip = p["eps_p"], p["theta_p"], p["iota_p"]
    ew, tw, iw, phi = p["eps_w"], p["theta_w"], p["iota_w"], p["varphi"]
    om = p["omega"]
    r = []
    # --- optimizing households (part 1's conditions, with their own consumption co)
    r.append((V("co") - th * L("co")) ** (-sig) - bet * th * (F("co") - th * V("co")) ** (-sig)
             - (1 + V("tau_c")) * V("llambda"))
    r.append(V("llambda") - bet * F("llambda") * V("R") / F("pi"))
    D = dl if p["depr_fix"] else 0.0
    r.append(V("mmu") - bet * ((1 - dl) * F("mmu") + F("llambda") * ((F("rk") - dl) * (1 - F("tau_i")) + D)))
    xi, xip = V("inve") / L("inve"), F("inve") / V("inve")
    r.append(V("llambda") - V("mmu") * (1 - kap / 2 * (xi - 1) ** 2 - kap * (xi - 1) * xi)
             - bet * F("mmu") * (kap * (xip - 1) * xip ** 2))
    r.append(V("k") - (1 - kap / 2 * (xi - 1) ** 2) * V("inve") - (1 - dl) * L("k"))
    r.append(V("llambda_mmu") - V("llambda") / V("mmu"))
    # --- firms: factor demands at marginal cost, production net of price dispersion
    r.append(V("w") - V("mc") * (1 - al) * (L("k") / V("h")) ** al)
    r.append(V("rk") - V("mc") * al * (V("h") / L("k")) ** (1 - al))
    r.append(V("y") * V("vp") - L("k") ** al * V("h") ** (1 - al))
    # --- Calvo prices with indexation
    ind, indp = V("pi") ** ip / F("pi"), L("pi") ** ip / V("pi")
    r.append(V("x1") - V("llambda") * V("mc") * V("y") - bet * tp * ind ** (-ep) * F("x1"))
    r.append(V("x2") - V("llambda") * V("y") - bet * tp * ind ** (1 - ep) * F("x2"))
    r.append(V("pstar") * V("x2") - p["mu_p"] * V("x1"))
    r.append(1 - tp * indp ** (1 - ep) - (1 - tp) * V("pstar") ** (1 - ep))
    r.append(V("vp") - (1 - tp) * V("pstar") ** (-ep) - tp * indp ** (-ep) * L("vp"))
    # --- Calvo wages (union), marginal utility averaged over the two household types
    lbar = (1 - om) * V("llambda") + om * V("lamr")
    indw, indwp = V("pi") ** iw / F("pi"), L("pi") ** iw / V("pi")
    rel = (V("w") / V("wstar")) ** ew * V("h")                     # hours of a resetting union
    r.append(V("wstar") * V("G2") - p["mu_w"] * V("G1"))
    r.append(V("G1") - p["alpha_ell"] * rel ** (1 + 1 / phi)
             - bet * tw * indw ** (-ew * (1 + 1 / phi)) * (F("wstar") / V("wstar")) ** (ew * (1 + 1 / phi)) * F("G1"))
    r.append(V("G2") - lbar * (1 - V("tau_i")) * rel
             - bet * tw * indw ** (1 - ew) * (F("wstar") / V("wstar")) ** ew * F("G2"))
    r.append(V("w") ** (1 - ew) - (1 - tw) * V("wstar") ** (1 - ew) - tw * (L("w") * indwp) ** (1 - ew))
    # --- rule-of-thumb households and aggregate consumption
    r.append((1 + V("tau_c")) * V("cr") - (1 - V("tau_i")) * V("w") * V("h"))
    r.append((1 + V("tau_c")) * V("lamr") - V("cr") ** (-sig))
    r.append(V("c") - (1 - om) * V("co") - om * V("cr"))
    # --- monetary policy
    if p["nominal"]:
        r.append(np.log(V("R")) - p["rho_R"] * np.log(L("R")) - (1 - p["rho_R"]) * np.log(p["R"])
                 - (1 - p["rho_R"]) * (p["phi_pi"] * np.log(V("pi")) + p["phi_y"] * np.log(V("y") / p["y"]))
                 - e[1])
    else:
        r.append(V("pi") - 1)
    # --- government (part 1), profits in the income-tax base
    profits = V("y") - V("w") * V("h") - V("rk") * L("k")
    taxes = V("tau_c") * V("c") + ((V("rk") - dl) * L("k") + V("w") * V("h") + profits) * V("tau_i") + V("tau_LS")
    r.append(V("g") + L("b") / V("pi") - V("b") / V("R") - taxes)
    rho = p["rho_g"]
    r.append(V("g") - (p["g"] ** (1 - rho) * L("g") ** rho
                       * ((1 + L("b")) / (1 + p["b"])) ** (-p["gamma_br"]) * (1 + e[0])))
    r.append(V("tax") - taxes)
    r.append(V("tau_LS") - p["tau_LS"])
    r.append(V("tau_c") - p["tau_c"])
    r.append(V("tau_i") - p["tau_i"])
    # --- goods market
    r.append(V("y") - V("c") - V("inve") - V("g"))
    return np.array(r)


class Variant:
    """Calibrated NK variant with its first-order decision rule x_t - ss = P (x_{t-1} - ss) + Q e_t."""

    def __init__(self, **over):
        self.p = p = calibration(**over)
        self.names, self.idx, self.n = VARS, IDX, NV
        ss = steady_state(p)
        f = lambda x: residuals(x, x, x, np.zeros(len(SHOCKS)), p)
        if np.max(np.abs(f(ss))) > 1e-10:
            sol = optimize.root(f, ss, tol=1e-14)
            if np.max(np.abs(f(sol.x))) > 1e-9:
                raise RuntimeError("steady state not found")
            ss = sol.x
        self.ss = ss
        self.ss_resid = float(np.max(np.abs(f(ss))))
        self.Fm, self.F0, self.Fp, self.Fe = self.jacobians()
        self.P, self.Q, self.roots = solve_linear(self.Fm, self.F0, self.Fp, self.Fe)

    def jacobians(self, h=1e-6):
        ss, n, ne = self.ss, self.n, len(SHOCKS)
        e0 = np.zeros(ne)
        out = []
        for which, dim in [(0, n), (1, n), (2, n), (3, ne)]:
            J = np.zeros((n, dim))
            for j in range(dim):
                up = [ss.copy(), ss.copy(), ss.copy(), e0.copy()]
                dn = [ss.copy(), ss.copy(), ss.copy(), e0.copy()]
                up[which][j] += h
                dn[which][j] -= h
                J[:, j] = (residuals(*up, self.p) - residuals(*dn, self.p)) / (2 * h)
            out.append(J)
        return out

    def level(self, name):
        v = self.ss[self.idx[name]]
        return np.exp(v) if name in LOG_VARS else v

    def irf(self, shock="epsi_g", T=40, size=0.10):
        X = np.zeros((T, self.n))
        X[0] = self.Q[:, SHOCKS.index(shock)] * size
        for t in range(1, T):
            X[t] = self.P @ X[t - 1]
        return X

    def goods_response(self, X, name):
        """Change in a quantity as % of steady-state output."""
        x = X[:, self.idx[name]]
        if name in LOG_VARS:
            return 100 * self.level(name) * x / self.level("y")
        return 100 * x / self.level("y")
