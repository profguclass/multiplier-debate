"""
RBC model of Fiscal_Shock.mod extended with three mechanisms of Botta, Caverzasi and Russo (2025),
each switchable, so that their contribution to the effects of a government-spending shock can be
measured inside one rational-expectations system (solved with the same perturbation/QZ code).
The mechanisms are post-Keynesian, hence PK1-PK3 (earlier versions called them M1-M3 and the model "hybrid");
the savers keep the RBC model's optimizing choices.

  PK1  Demand-led production and involuntary unemployment (Botta Section 3.2.1, eq. 1/B4 and 7/B9):
      firms plan output from lagged demand, y_t = y_{t-1} + nu (d_{t-1} - y_{t-1}); hours are what the
      plan requires, h_t = (y_t / k_{t-1}^alpha)^(1/(1-alpha)); the labour-supply condition is dropped
      (workers are rationed: unemployment = 1 - h_t/h_max). Workers follow Botta's consumption function
      (eq. 16/B23): spending = c_w * net wages + c_r * interest income + c_n * own lagged spending
      + c_wealth * net financial wealth, and hold deposits (claims on government bonds); savers keep the
      original habit-forming optimisation. Unsold output lowers firm profit (d_t - y_t), paid to savers.
      Because output no longer clears the goods market, the savers' budget is redundant (Walras) and
      the interest rate must be set by policy, as in Botta: a wage Phillips curve in unemployment
      (B13, in deviations from zero steady-state inflation) and the inertial Taylor rule (eq. 24).
  PK2  Accelerator investment (Botta eq. 12-14/B15-B17): i_t = k_{t-1}[g1 + g2 Pi_{t-1}/y_{t-1}
      + g3 (u_{t-1} - u_N)], with Pi = sales - wage bill and u = y / (X^K k_{t-1}) (Botta B10);
      replaces the q-theory investment decision (and its adjustment cost).
  PK3  Financial feedback (Botta Sections 3.1 items 5-7, 3.2.4, B36-B43): workers borrow; a share phi_t
      of due principal defaults, rising with unemployment; defaults are losses on the loan fund held by
      savers (lower future repayments); credit capacity falls with the NPL ratio (B40).

All flags off reproduces the RBC model (1_DSGE_RBC_model/python_replication/rbc_model.py) exactly (tested).
Variable conventions as in rbc_model.py: names in
LOG_VARS are stored in logs, the others in levels.
"""
import sys
from pathlib import Path

import numpy as np
from scipy import optimize

# the RBC model of part 1 is the base that the mechanisms are added to
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "1_DSGE_RBC_model" / "python_replication"))
import rbc_model as M                  # noqa: E402
from rbc_solver import solve_linear    # noqa: E402

LOG_VARS = set(M.LOG_VARS) | {"cs", "cw", "d", "lh"}   # 'aw' (worker deposits) in levels


def calibration(**over):
    """Base calibration (rbc_model.calibration) plus the parameters of the three mechanisms.
    Mechanism parameters follow Botta et al. (2025) Table A1 unless stated."""
    extra = dict(
        PK1=False, PK2=False, PK3=False,
        nu=0.5,            # upsilon_1: adjustment of production plans to the demand gap (Table A1)
        c_w=0.65,          # workers' propensity to consume out of net wage income (Table A1)
        c_r=0.40,          # ... out of financial income (Table A1)
        c_n=0.30,          # weight on lagged consumption, 'socially determined' (Table A1)
        c_wealth=0.0248,   # ... out of net financial wealth (not reported; ABM calibration, see Section 10)
        util_ss=0.805,     # steady-state capacity utilisation Y/(X^K K) (Botta Fig. 5); fixes X^K
        omega1=0.005, omega2=0.05,   # Phillips curve (Table A1, B13)
        rho_T=0.8, rho_pi=0.8,       # Taylor rule gradualism and inflation response (Table A1, eq. 24)
        u_bar=0.085,       # steady-state unemployment rate (Botta baseline, Fig. 7) -> h_max
        # Accelerator: Botta's gamma2 = 0.1, gamma3 = 0.3 are per ABM period with K/Y ~ 0.7; transplanted
        # literally into a quarterly RBC (K/Y ~ 8) the accelerator would be ~6 times stronger. We keep
        # Botta's ELASTICITIES of desired investment, measured in our ABM implementation:
        #   d ln(I/K) / d ln u = gamma3 * u / (I/K) = 2.363,  d ln(I/K) / d ln(Pi/Y) = 0.137.
        elas_u=2.363, elas_prof=0.1372,
        gamma2=None, gamma3=None,   # derived below unless set explicitly
        eps_l=0.1,         # epsilon: share of principal due each period (Table A1)
        iota_h=0.3,        # household loan-rate mark-up sensitivity (Table A1)
        phi_bar=0.042,     # steady-state NPL / due instalments (Botta Fig. 10)
        eta_d=2.9,         # elasticity of the default share to unemployment (ABM: pooled log-log OLS, 8 seeds)
        kappa_l=0.29,      # household debt / disposable (net wage) income (Botta Fig. 12)
        psi_c=2.0,         # credit capacity response to the NPL ratio: psi1/Psi_min = 0.1/0.05 (B39-B40)
    )
    base_keys = {k: v for k, v in over.items() if k not in extra}
    p = M.calibration(**base_keys)
    for k, v in over.items():
        if k in extra:
            extra[k] = v
    p.update(extra)
    if p["PK3"] and not p["PK1"]:
        raise ValueError("PK3 (financial feedback) needs PK1 (rationed workers)")
    # derived steady-state objects
    p["h_max"] = p["h"] / (1.0 - p["u_bar"])
    p["x_k"] = p["y"] / (p["util_ss"] * p["k"])
    p["prof_ss"] = p["alpha"]                       # (sales - wage bill)/y with sales = y
    if p["gamma3"] is None:
        p["gamma3"] = p["elas_u"] * p["delta"] / p["util_ss"]
    if p["gamma2"] is None:
        p["gamma2"] = p["elas_prof"] * p["delta"] / p["prof_ss"]
    p["gamma1"] = p["delta"] - p["gamma2"] * p["prof_ss"]   # i/k = delta in steady state, u = u_N
    p["yw"] = (1 - p["tau_i"]) * p["w"] * p["h"]   # net wage income
    p["iL_ss"] = (p["R"] - 1.0) * (1 + p["iota_h"] * p["kappa_l"])
    p["lh"] = p["kappa_l"] * p["yw"] if p["PK3"] else 0.0
    net_debt_service = (p["iL_ss"] - p["phi_bar"] * p["eps_l"]) * p["lh"]
    # workers: budget x = yw + (R-1) a - ds and consumption rule (1-c_n) x = c_w yw + c_r (R-1) a
    # + c_wealth (a - lh) give their steady-state deposits a and spending x = (1+tau_c) cw
    Rm1 = p["R"] - 1.0
    a = (((p["c_w"] - (1 - p["c_n"])) * p["yw"] + (1 - p["c_n"]) * net_debt_service - p["c_wealth"] * p["lh"])
         / ((1 - p["c_n"] - p["c_r"]) * Rm1 - p["c_wealth"]))
    p["aw"] = a if p["PK1"] else 0.0
    p["cw"] = (p["yw"] + Rm1 * a - net_debt_service) / (1 + p["tau_c"]) if p["PK1"] else 0.0
    if p["PK1"] and not (0 < p["aw"] < p["b"] / p["R"]):
        raise ValueError("worker deposits outside (0, government debt)")
    p["cs"] = p["c"] - p["cw"] if p["PK1"] else p["c"]
    if p["cs"] <= 0:
        raise ValueError("saver consumption non-positive in steady state")
    # savers' marginal utility (habit FOC with the savers' consumption)
    p["lam"] = (1 - p["beta"] * p["theta"]) * ((1 - p["theta"]) * p["cs"]) ** (-p["sigma"]) / (1 + p["tau_c"])
    p["mu"] = p["lam"]
    return p


def var_names(p):
    v = ["y", "c", "inve", "h", "k", "rk", "w", "R", "pi", "g",
         "tau_c", "tau_i", "b", "tax", "tau_LS", "llambda"]
    if not p["PK2"]:
        v += ["mmu", "llambda_mmu"]
    if p["PK1"]:
        v += ["cs", "cw", "d", "aw"]
    if p["PK2"]:
        v += ["prof", "util"]
    if p["PK3"]:
        v += ["lh", "phi"]
    return v


def steady_state(p, names):
    lv = dict(y=p["y"], c=p["c"], inve=p["i"], h=p["h"], k=p["k"], rk=p["rk"], w=p["w"], R=p["R"], pi=1.0,
              g=p["g"], tau_c=p["tau_c"], tau_i=p["tau_i"], b=p["b"], tax=p["tax"], tau_LS=p["tau_LS"],
              llambda=p["lam"], mmu=p["mu"], llambda_mmu=1.0, cs=p["cs"], cw=p["cw"], d=p["y"],
              prof=p["prof_ss"], util=p["util_ss"], lh=p["lh"], phi=p["phi_bar"], aw=p["aw"])
    return np.array([np.log(lv[n]) if n in LOG_VARS else lv[n] for n in names])


def residuals(xm, x, xp, e, p, names, idx):
    def mk(vec):
        return lambda n: np.exp(vec[idx[n]]) if n in LOG_VARS else vec[idx[n]]
    V, L, F = mk(x), mk(xm), mk(xp)
    bet, sig, th = p["beta"], p["sigma"], p["theta"]
    dl, kap, al = p["delta"], p["kappa"], p["alpha"]
    PK1, PK2, PK3 = p["PK1"], p["PK2"], p["PK3"]
    cname = "cs" if PK1 else "c"
    r = []
    # (A) savers' consumption FOC with internal habits
    r.append((V(cname) - th * L(cname)) ** (-sig) - bet * th * (F(cname) - th * V(cname)) ** (-sig)
             - (1 + V("tau_c")) * V("llambda"))
    # (B) labour supply (RBC) or production plan from lagged demand (PK1)
    if PK1:
        r.append(V("y") - L("y") - p["nu"] * (L("d") - L("y")))
    else:
        r.append(p["alpha_ell"] * V("h") ** (1 / p["varphi"]) - V("llambda") * V("w") * (1 - V("tau_i")))
    # (C) bond Euler equation
    r.append(V("llambda") - bet * F("llambda") * V("R") / F("pi"))
    # (D)-(G) investment block
    if PK2:
        r.append(V("inve") - L("k") * (p["gamma1"] + p["gamma2"] * L("prof")
                                        + p["gamma3"] * (L("util") - p["util_ss"])))
        r.append(V("k") - (1 - dl) * L("k") - V("inve"))
    else:
        D = dl if p["depr_fix"] else 0.0
        r.append(V("mmu") - bet * ((1 - dl) * F("mmu")
                                   + F("llambda") * ((F("rk") - dl) * (1 - F("tau_i")) + D)))
        xi, xip = V("inve") / L("inve"), F("inve") / V("inve")
        r.append(V("llambda") - V("mmu") * (1 - kap / 2 * (xi - 1) ** 2 - kap * (xi - 1) * xi)
                 - bet * F("mmu") * (kap * (xip - 1) * xip ** 2))
        r.append(V("k") - (1 - kap / 2 * (xi - 1) ** 2) * V("inve") - (1 - dl) * L("k"))
        r.append(V("llambda_mmu") - V("llambda") / V("mmu"))
    # (H) factor prices, inflation
    r.append(V("w") - (1 - al) * (L("k") / V("h")) ** al)
    r.append(V("rk") - al * (V("h") / L("k")) ** (1 - al))
    if PK1:
        unemp = 1.0 - V("h") / p["h_max"]
        w_ss = p["omega1"] / (p["omega2"] + p["u_bar"])
        r.append(V("pi") - 1 - (p["omega1"] / (p["omega2"] + unemp) - w_ss) - w_ss * (L("pi") - 1))
        r.append(V("R") - p["R"] - p["rho_T"] * (L("R") - p["R"])
                 - (1 - p["rho_T"]) * (1 + p["rho_pi"]) * (V("pi") - 1))
    else:
        r.append(V("pi") - 1)
    # (J)-(L) government
    tax_base = (V("rk") - dl) * L("k") + V("w") * V("h")
    taxes = V("tau_c") * V("c") + tax_base * V("tau_i") + V("tau_LS")
    r.append(V("g") + L("b") / V("pi") - V("b") / V("R") - taxes)
    rho = p["rho_g"]
    r.append(V("g") - (p["g"] ** (1 - rho) * L("g") ** rho
                       * ((1 + L("b")) / (1 + p["b"])) ** (-p["gamma_br"]) * (1 + e[0])))
    r.append(V("tax") - taxes)
    r.append(V("tau_LS") - p["tau_LS"])
    r.append(V("tau_c") - p["tau_c"])
    r.append(V("tau_i") - p["tau_i"])
    # (M) goods market: clears in the RBC; with PK1 unsold output is the residual (d - y)
    if not PK1:
        r.append(V("y") - V("c") - V("inve") - V("g"))
    # (N) production function (with PK1 it determines the hours firms need)
    r.append(V("y") - L("k") ** al * V("h") ** (1 - al))
    # PK1: two household types, demand, savers' budget
    if PK1:
        yw = (1 - V("tau_i")) * V("w") * V("h")
        loans_w = loans_s = 0.0
        if PK3:
            iL = (L("R") - 1.0) * (1 + p["iota_h"] * p["kappa_l"])
            # workers: new net borrowing - interest - repayments (nominal claims deflated by pi_t);
            # defaults are not repaid
            loans_w = V("lh") - ((1 + iL) - V("phi") * p["eps_l"]) * L("lh") / V("pi")
            loans_s = -loans_w                       # the savers' loan fund is the counterpart
        r.append(V("c") - V("cs") - V("cw"))
        r.append(V("d") - V("c") - V("inve") - V("g"))
        # workers: deposits evolve with saving; spending follows Botta's consumption function
        xw, xw_lag = (1 + V("tau_c")) * V("cw"), (1 + L("tau_c")) * L("cw")
        r.append(V("aw") - (yw + L("R") * L("aw") / V("pi") + loans_w - xw))
        lh_lag = L("lh") if PK3 else 0.0
        r.append(xw - (p["c_w"] * yw + p["c_r"] * (L("R") - 1.0) * L("aw") + p["c_n"] * xw_lag
                       + p["c_wealth"] * (L("aw") - lh_lag)))
        # savers' budget is implied by the others (Walras); see savers_budget_residual()
    # PK2: profit share and capacity utilisation
    if PK2:
        sales = V("d") if PK1 else V("y")
        r.append(V("prof") - (sales - V("w") * V("h")) / V("y"))
        r.append(V("util") - V("y") / (p["x_k"] * L("k")))
    # PK3: defaults and credit capacity
    if PK3:
        unemp = 1.0 - V("h") / p["h_max"]
        r.append(V("phi") - p["phi_bar"] * (unemp / p["u_bar"]) ** p["eta_d"])
        kappa_t = p["kappa_l"] * (1.0 - p["psi_c"] * (V("phi") - p["phi_bar"]))
        r.append(V("lh") - kappa_t * (1 - V("tau_i")) * V("w") * V("h"))
    return np.array(r)


def savers_budget_residual(xm, x, xp, p, names, idx):
    """Savers' budget constraint (redundant under PK1 by Walras' law); used as an accounting test."""
    mk = lambda vec: (lambda n: np.exp(vec[idx[n]]) if n in LOG_VARS else vec[idx[n]])
    V, L = mk(x), mk(xm)
    dl = p["delta"]
    loans_s = 0.0
    if p["PK3"]:
        iL = (L("R") - 1.0) * (1 + p["iota_h"] * p["kappa_l"])
        loans_s = -(V("lh") - ((1 + iL) - V("phi") * p["eps_l"]) * L("lh") / V("pi"))
    profit = V("d") - V("y")
    return ((1 + V("tau_c")) * V("cs") + V("inve") + V("b") / V("R") - V("aw")
            - ((1 - V("tau_i")) * (V("rk") - dl) * L("k") + dl * L("k") + profit
               + L("b") / V("pi") - L("R") * L("aw") / V("pi") - V("tau_LS") + loans_s))


class Variant:
    """Calibrated, solved variant: P, Q decision rule as in solver.Solution."""

    def __init__(self, **over):
        self.p = p = calibration(**over)
        self.names = var_names(p)
        self.idx = {n: i for i, n in enumerate(self.names)}
        self.n = len(self.names)
        ss0 = steady_state(p, self.names)
        f = lambda x: residuals(x, x, x, np.zeros(1), p, self.names, self.idx)
        self.ss_resid = float(np.max(np.abs(f(ss0))))
        if self.ss_resid > 1e-9:
            sol = optimize.root(f, ss0, tol=1e-13)
            if not sol.success:
                raise RuntimeError("steady state not found")
            ss0 = sol.x
        self.ss = ss0
        self.Fm, self.F0, self.Fp, self.Fe = self._jac()
        self.P, self.Q, self.roots = solve_linear(self.Fm, self.F0, self.Fp, self.Fe)

    def _jac(self, h=1e-6):
        ss, n, e0 = self.ss, self.n, np.zeros(1)
        res = lambda a, b, c, e: residuals(a, b, c, e, self.p, self.names, self.idx)
        out = []
        for which, dim in [(0, n), (1, n), (2, n), (3, 1)]:
            J = np.zeros((n, dim))
            for j in range(dim):
                up = [ss.copy(), ss.copy(), ss.copy(), e0.copy()]
                dn = [ss.copy(), ss.copy(), ss.copy(), e0.copy()]
                up[which][j] += h; dn[which][j] -= h
                J[:, j] = (res(*up) - res(*dn)) / (2 * h)
            out.append(J)
        return out

    def level(self, name):
        v = self.ss[self.idx[name]]
        return np.exp(v) if name in LOG_VARS else v

    def irf(self, T=40, size=0.10):
        X = np.zeros((T, self.n))
        X[0] = self.Q[:, 0] * size
        for t in range(1, T):
            X[t] = self.P @ X[t - 1]
        return X

    def goods_response(self, X, name):
        """Change in a quantity as % of steady-state output (log or level variables)."""
        if name not in self.idx:
            return np.zeros(len(X))
        x = X[:, self.idx[name]]
        if name in LOG_VARS:
            return 100 * self.level(name) * x / self.level("y")
        return 100 * x / self.level("y")
