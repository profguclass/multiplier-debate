"""
Fiscal_Shock model: Python port of Fiscal_Shock.mod and CalibrationSS.m.

Variables follow the Dynare declaration order. Variables that enter the .mod
file as exp(x) are stored in logs (so deviations are log-deviations); R, pi,
b, tau_c, tau_i, tau_LS are stored in levels, exactly as in Dynare.
"""
import numpy as np

VARS = ["y", "c", "inve", "h", "k", "rk", "w", "R", "pi", "g",
        "tau_c", "tau_i", "b", "tax", "tau_LS", "llambda", "mmu", "llambda_mmu"]
IDX = {v: i for i, v in enumerate(VARS)}
NV = len(VARS)
SHOCKS = ["epsi_g"]
NE = len(SHOCKS)

LOG_VARS = {"y", "c", "inve", "h", "k", "rk", "w", "g", "tax",
            "llambda", "mmu", "llambda_mmu"}

# Standard deviation of epsi_g in the .mod file: stderr log(1.1)
SIGMA_G = np.log(1.1)


def calibration(**over):
    """Replicates CalibrationSS.m (plus the parameters set inside the .mod).

    Keyword overrides allow sensitivity experiments. Two optional extensions
    that are *not* in the original code default to the original behaviour:
      rho_g        persistence of log g (0 = original, i.i.d. shock)
      depr_fix     False = original capital Euler equation; True = Euler
                   equation consistent with the aggregate resource constraint
    """
    p = dict(sigma=1.0, zeta=10000.0, beta=0.993, tau_i=0.216, gamma_g=0.23,
             theta=0.9, tau_c=0.173, h=0.2343, gamma_b=4 * 0.48, varphi=1.0,
             alpha=0.41, kappa=2.5, delta=0.018, gamma_br=0.15,
             rho_tauc1=0.9, rho_taui1=0.9,   # declared but unused in the .mod
             rho_g=0.0, depr_fix=False, sigma_g=SIGMA_G)
    for key, val in over.items():
        if key not in p:
            raise KeyError(key)
        p[key] = val

    b_, d_, ti = p["beta"], p["delta"], p["tau_i"]
    a, h, s = p["alpha"], p["h"], p["sigma"]
    R = 1 / b_
    if p["depr_fix"]:
        rk = d_ + (1 - b_) / (b_ * (1 - ti))
    else:
        rk = d_ + (1 - b_ * (1 - d_)) / (b_ * (1 - ti))
    mc = 1.0
    w = (mc / ((1 / (1 - a)) ** (1 - a) * (1 / a) ** a * rk ** a)) ** (1 / (1 - a))
    k = a / (1 - a) * w / rk * h
    y = k ** a * h ** (1 - a)
    d = y - w * h - rk * k
    i = d_ * k
    g = p["gamma_g"] * y
    c = y - i - g
    lam = (1 - b_ * p["theta"]) * ((1 - p["theta"]) * c) ** (-s) / (1 + p["tau_c"])
    mu = lam
    alpha_ell = lam * w * (1 - ti) / h ** (1 / p["varphi"])
    b = p["gamma_b"] * y
    tau_LS = g + (1 - 1 / R) * b - p["tau_c"] * c - ((rk - d_) * k + w * h + d) * ti
    tax = p["tau_c"] * c + ((rk - d_) * k + w * h) * ti + tau_LS

    p.update(R=R, rk=rk, mc=mc, w=w, k=k, y=y, d=d, i=i, g=g, c=c, lam=lam,
             mu=mu, alpha_ell=alpha_ell, b=b, tau_LS=tau_LS, tax=tax)
    return p


def steady_state(p):
    """Analytic steady state in the model's variable units (Dynare order)."""
    ss = np.zeros(NV)
    ss[IDX["y"]] = np.log(p["y"])
    ss[IDX["c"]] = np.log(p["c"])
    ss[IDX["inve"]] = np.log(p["i"])
    ss[IDX["h"]] = np.log(p["h"])
    ss[IDX["k"]] = np.log(p["k"])
    ss[IDX["rk"]] = np.log(p["rk"])
    ss[IDX["w"]] = np.log(p["w"])
    ss[IDX["R"]] = p["R"]
    ss[IDX["pi"]] = 1.0
    ss[IDX["g"]] = np.log(p["g"])
    ss[IDX["tau_c"]] = p["tau_c"]
    ss[IDX["tau_i"]] = p["tau_i"]
    ss[IDX["b"]] = p["b"]
    ss[IDX["tax"]] = np.log(p["tax"])
    ss[IDX["tau_LS"]] = p["tau_LS"]
    ss[IDX["llambda"]] = np.log(p["lam"])
    ss[IDX["mmu"]] = np.log(p["mu"])
    ss[IDX["llambda_mmu"]] = 0.0
    return ss


def residuals(xm, x, xp, e, p):
    """18 equilibrium conditions f(x_{t-1}, x_t, x_{t+1}, e_t) = 0 (.mod order)."""
    V = lambda v: x[IDX[v]]
    L = lambda v: xm[IDX[v]]
    F = lambda v: xp[IDX[v]]
    E = np.exp
    bet, sig, th = p["beta"], p["sigma"], p["theta"]
    dl, kap, al = p["delta"], p["kappa"], p["alpha"]
    gss, bss = p["g"], p["b"]

    xi = E(V("inve")) / E(L("inve"))       # i_t / i_{t-1}
    xip = E(F("inve")) / E(V("inve"))      # i_{t+1} / i_t
    tax_base = (E(V("rk")) - dl) * E(L("k")) + E(V("w")) * E(V("h"))
    taxes = V("tau_c") * E(V("c")) + tax_base * V("tau_i") + V("tau_LS")
    depr_term = dl if p["depr_fix"] else 0.0

    r = np.empty(NV)
    # --- Households
    r[0] = ((E(V("c")) - th * E(L("c"))) ** (-sig)
            - bet * th * (E(F("c")) - th * E(V("c"))) ** (-sig)
            - (1 + V("tau_c")) * E(V("llambda")))
    r[1] = p["alpha_ell"] * E(V("h")) ** (1 / p["varphi"]) - E(V("llambda")) * E(V("w")) * (1 - V("tau_i"))
    r[2] = E(V("llambda")) - bet * E(F("llambda")) * V("R") / F("pi")
    r[3] = E(V("mmu")) - bet * ((1 - dl) * E(F("mmu"))
                                + E(F("llambda")) * ((E(F("rk")) - dl) * (1 - F("tau_i")) + depr_term))
    r[4] = (E(V("llambda"))
            - E(V("mmu")) * (1 - kap / 2 * (xi - 1) ** 2 - kap * (xi - 1) * xi)
            - bet * E(F("mmu")) * (kap * (xip - 1) * xip ** 2))
    r[5] = E(V("k")) - (1 - kap / 2 * (xi - 1) ** 2) * E(V("inve")) - (1 - dl) * E(L("k"))
    r[6] = E(V("llambda_mmu")) - E(V("llambda")) / E(V("mmu"))
    # --- Firms
    r[7] = E(V("w")) - (1 - al) * (E(L("k")) / E(V("h"))) ** al
    r[8] = E(V("rk")) - al * (E(V("h")) / E(L("k"))) ** (1 - al)
    r[9] = V("pi") - 1
    # --- Government
    r[10] = E(V("g")) + L("b") / V("pi") - V("b") / V("R") - taxes
    rho = p["rho_g"]
    r[11] = E(V("g")) - (gss ** (1 - rho) * E(L("g")) ** rho
                         * ((1 + L("b")) / (1 + bss)) ** (-p["gamma_br"]) * (1 + e[0]))
    r[12] = E(V("tax")) - taxes
    r[13] = V("tau_LS") - p["tau_LS"]
    r[14] = V("tau_c") - p["tau_c"]
    r[15] = V("tau_i") - p["tau_i"]
    # --- Aggregates
    r[16] = E(V("y")) - E(V("c")) - E(V("inve")) - E(V("g"))
    r[17] = E(V("y")) - E(L("k")) ** al * E(V("h")) ** (1 - al)
    return r
