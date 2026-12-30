"""
Component swaps between the RBC, New Keynesian (NK) and post-Keynesian (PK) models.

Hybrid takes the equations of ../../2_DSGE_NK_model/nk_model.py (kind "nk", which also nests the RBC model) or
../pk_model.py (kind "pk"), replaces single equations, and solves the result to first order. Neither model file
is changed. With no swap it reproduces the original models (checked in run_component_swaps.py).

Swaps
  accelerator  "nk" only: PK2's accelerator investment rule instead of Tobin's q (for "pk" use PK2=True)
  clear        PK1: firms meet current demand, y_t = d_t, instead of adjusting to last quarter's demand
  optimizing   PK1: workers' consumption moves with the savers' and their deposits stay constant
  real_peg     x: real rate R_t/pi_{t+1} = Rbar (1 + x (pi_t - 1)) instead of the Taylor rule
  tax_rule     x: lump-sum taxes respond to debt, tau_LS = taubar + x (b_{t-1} - bbar); spending does not
Shocks (persistence 0.9 except the monetary shock): g, tfp (technology), mon (policy rate), thrift (preferences).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import run_rbc_nk_pk_comparison as CMP   # noqa: E402  (also puts parts 1 and 2 on the path)
from rbc_solver import solve_linear      # noqa: E402

NK, PKM = CMP.NK, CMP.PKM
# shock sizes: +10% spending, +1% technology, +100 bp annualized policy rate, -10% weight on current consumption
SIZES = {"g": 0.10, "tfp": 0.01, "mon": 0.0025, "thrift": -0.10}
SHOCKS = list(SIZES)
RHO_A = RHO_Z = 0.9


class Hybrid:
    def __init__(self, kind, params=None, accelerator=False, clear=False, optimizing=False,
                 real_peg=None, tax_rule=None, elas_u=2.363):
        kw = {"rho_g": CMP.RHO_G, **(params or {})}
        if tax_rule is not None:
            kw["gamma_br"] = 0.0
        # position in the residual vector of each equation that may be replaced
        if kind == "nk":
            p = NK.calibration(**kw)
            names, ss, logs = list(NK.VARS), NK.steady_state(p), set(NK.LOG_VARS)
            base = lambda a, b, c, eg: NK.residuals(a, b, c, np.array([eg, 0.0]), p)
            i_w, i_y, i_R, i_tax, saver = 6, 8, 21, 25, "co"
        else:
            p = PKM.calibration(elas_u=elas_u, **kw)
            names = PKM.var_names(p)
            ss, logs = PKM.steady_state(p, names), set(PKM.LOG_VARS)
            pk_names, pk_idx = list(names), {n: i for i, n in enumerate(names)}
            base = lambda a, b, c, eg: PKM.residuals(a, b, c, np.array([eg]), p, pk_names, pk_idx)
            i_w = 5 if p["PK2"] else 7
            i_R = i_w + 3 if p["PK1"] else None          # the RBC version has no policy rule
            i_tax = i_w + (7 if p["PK1"] else 6)
            i_y = i_tax + (3 if p["PK1"] else 4)
            saver = "cs" if p["PK1"] else "c"
        n0 = len(names)
        al, th, sg, be, dl = p["alpha"], p["theta"], p["sigma"], p["beta"], p["delta"]
        if accelerator:                                   # same elasticities as pk_model.py
            q = PKM.calibration()
            u_ss, pr_ss = q["util_ss"], 1 - p["w"] * p["h"] / p["y"]
            x_k = p["y"] / (u_ss * p["k"])
            g3, g2 = elas_u * dl / u_ss, q["elas_prof"] * dl / pr_ss
            g1 = dl - g2 * pr_ss
            names += ["util", "prof"]
            ss = np.r_[ss, u_ss, pr_ss]
        names += ["A", "Z"]
        logs |= {"A", "Z"}
        ss = np.r_[ss, 0.0, 0.0]
        self.p, self.ss, self.n = p, ss, len(names)
        self.idx = idx = {n: i for i, n in enumerate(names)}

        def at(vec):
            return lambda n: np.exp(vec[idx[n]]) if n in logs else vec[idx[n]]

        def f(xm, x, xp, e):
            r = np.array(base(xm[:n0], x[:n0], xp[:n0], e[0]))
            V, L, F = at(x), at(xm), at(xp)
            mc, disp = (V("mc"), V("vp")) if kind == "nk" else (1.0, 1.0)
            # preference shock Z in the consumption condition; technology A in factor prices and production
            r[0] = (V("Z") * (V(saver) - th * L(saver)) ** -sg
                    - be * th * F("Z") * (F(saver) - th * V(saver)) ** -sg - (1 + V("tau_c")) * V("llambda"))
            r[i_w] = V("w") - V("A") * mc * (1 - al) * (L("k") / V("h")) ** al
            r[i_w + 1] = V("rk") - V("A") * mc * al * (V("h") / L("k")) ** (1 - al)
            r[i_y] = V("y") * disp - V("A") * L("k") ** al * V("h") ** (1 - al)
            if i_R is not None:
                r[i_R] -= e[2]
            if real_peg is not None:
                r[i_R] = V("R") / F("pi") - p["R"] * (1 + real_peg * (V("pi") - 1))
            if tax_rule is not None:
                r[i_tax] = V("tau_LS") - p["tau_LS"] - tax_rule * (L("b") - p["b"])
            if clear:
                r[1] = V("y") - V("d")
            if optimizing:                                # workers' budget and consumption function
                j = n0 - 2 * p["PK2"] - 2 * p["PK3"]
                r[j - 2] = V("aw") - p["aw"]
                r[j - 1] = V("cw") - V("cs") * p["cw"] / p["cs"]
            if accelerator:                               # replaces the q condition and its adjustment cost
                r[3] = V("inve") - L("k") * (g1 + g2 * L("prof") + g3 * (L("util") - u_ss))
                r[4] = V("k") - (1 - dl) * L("k") - V("inve")
                r = np.r_[r, V("util") - V("y") / (x_k * L("k")), V("prof") - 1 + V("w") * V("h") / V("y")]
            return np.r_[r, np.log(V("A")) - RHO_A * np.log(L("A")) - e[1],
                         np.log(V("Z")) - RHO_Z * np.log(L("Z")) - e[3]]

        point = [ss, ss, ss, np.zeros(len(SHOCKS))]
        if np.max(np.abs(f(*point))) > 1e-9:
            raise RuntimeError("steady state is not a solution")
        jac, step = [], 1e-6
        for which, x0 in enumerate(point):
            J = np.zeros((self.n, len(x0)))
            for j in range(len(x0)):
                up, dn = [v.copy() for v in point], [v.copy() for v in point]
                up[which][j] += step
                dn[which][j] -= step
                J[:, j] = (f(*up) - f(*dn)) / (2 * step)
            jac.append(J)
        self.P, self.Q, self.roots = solve_linear(*jac)   # RuntimeError if there is no unique stable solution

    def responses(self, shock="g", T=CMP.T):
        """y, c, inve, g in % of steady-state output; h in %; pi, real in annualized percentage points."""
        X = np.zeros((T, self.n))
        X[0] = self.Q[:, SHOCKS.index(shock)] * SIZES[shock]
        for t in range(1, T):
            X[t] = self.P @ X[t - 1]
        level = lambda n: np.exp(self.ss[self.idx[n]])
        out = {n: 100 * level(n) * X[:, self.idx[n]] / level("y") for n in ("y", "c", "inve", "g")}
        out["h"] = 100 * X[:, self.idx["h"]]
        out["pi"] = 400 * X[:, self.idx["pi"]]
        out["real"] = 400 * X[:, self.idx["R"]] - np.r_[out["pi"][1:], 0.0]
        return pd.DataFrame(out)
