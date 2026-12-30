"""
Model side of the web app (no UI code): solves the RBC, NK and PK models under common settings.

The equations are not repeated here. They come from the project's own model files (rbc_model.py, rbc_solver.py,
nk_model.py, pk_model.py, hybrid_model.py), which build_stlite.py copies next to this file for the browser.
test_schools.py checks the results against the numbers behind the paper.
"""
import sys
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
for part in ("2_DSGE_NK_model", "4_RBC_NK_PK_comparison", "4_RBC_NK_PK_comparison/component_swaps"):
    if (ROOT / part).is_dir():               # in the browser all files sit in one folder instead
        sys.path.append(str(ROOT / part))
import nk_model    # noqa: E402
import pk_model    # noqa: E402

# hybrid_model.py takes these names from run_rbc_nk_pk_comparison.py, which also needs Matplotlib and the paper's
# folders. This stand-in provides them without either; the test checks that they equal the originals.
CMP = ModuleType("run_rbc_nk_pk_comparison")
CMP.NK, CMP.PKM, CMP.RHO_G, CMP.T = nk_model, pk_model, 0.9, 200
CMP.NK_FLEX = dict(nominal=False, theta_p=0.0, theta_w=0.0, mu_p=1.0, mu_w=1.0, omega=0.0)
sys.modules.setdefault(CMP.__name__, CMP)
from hybrid_model import SIZES, Hybrid    # noqa: E402

FLEX = {k: v for k, v in CMP.NK_FLEX.items() if k not in ("nominal", "omega")}
# components of each school: sticky prices and wages, rule-of-thumb households, demand-led output (PK1),
# accelerator investment, credit with defaults
SCHOOLS = {"RBC": set(), "NK": {"sticky"}, "NK+ROT": {"sticky", "rot"}, "PK1": {"demand"},
           "PK2": {"demand", "accelerator"}, "PK3": {"demand", "accelerator", "credit"}}
# components that can be added (+) or removed (-) one at a time, for models without and with demand-led output
SWAPS = {"main": ("sticky", "rot", "accelerator"),
         "pk": ("accelerator", "credit", "current_demand", "optimizing")}
DEFAULTS = dict(rho_g=0.9, tax_rule=False, common_rule=False, phi_pi=1.8, theta=0.9, varphi=1.0, sticky=0.75,
                omega=0.3, elas_u=2.363)
HORIZONS = (4, 8, 12, 20)
VARIABLES = ("y", "c", "inve", "g", "h", "w", "pi", "R", "real", "b")


def swaps_for(school):
    return SWAPS["pk" if "demand" in SCHOOLS[school] else "main"]


def solve(components, s):
    """Solve the model with these components under settings s (keys of DEFAULTS).
    RuntimeError: no unique stable path; ValueError: no steady state."""
    par = dict(rho_g=s["rho_g"], theta=s["theta"], varphi=s["varphi"])
    acc, tax_rule = "accelerator" in components, 0.05 if s["tax_rule"] else None
    if "demand" in components:
        par.update(PK1=True, PK2=acc, PK3="credit" in components)
        if s["common_rule"]:
            par["rho_pi"] = s["phi_pi"] - 1
        return Hybrid("pk", par, clear="current_demand" in components, optimizing="optimizing" in components,
                      tax_rule=tax_rule, elas_u=s["elas_u"])
    if "sticky" in components:
        par.update(theta_p=s["sticky"], theta_w=s["sticky"])
    else:
        par.update(FLEX, nominal=s["common_rule"])
    if s["common_rule"]:
        par.update(phi_pi=s["phi_pi"], phi_y=0.0)
    par["omega"] = s["omega"] if "rot" in components else 0.0
    return Hybrid("nk", par, accelerator=acc, tax_rule=tax_rule, elas_u=s["elas_u"])


def responses(v, shock, scale=1.0):
    """Paths of VARIABLES: y, c, inve, g in % of steady-state output; h, w in %; pi, R, real in annual percentage
    points; public debt b in % of steady-state annual output."""
    out = v.responses(shock)
    X = np.zeros((len(out), v.n))
    X[0] = v.Q[:, list(SIZES).index(shock)] * SIZES[shock]
    for t in range(1, len(X)):
        X[t] = v.P @ X[t - 1]
    out["w"] = 100 * X[:, v.idx["w"]]
    out["R"] = 400 * X[:, v.idx["R"]]
    out["b"] = 25 * X[:, v.idx["b"]] / np.exp(v.ss[v.idx["y"]])
    return (scale * out[list(VARIABLES)]).round(10) + 0.0      # + 0.0 turns -0.0 into 0.0


def multipliers(r, R):
    """dY/dG on impact and cumulated in present value, as in run_rbc_nk_pk_comparison.py. NaN once the debt rule
    has reversed most of the discounted spending."""
    disc = R ** -np.arange(len(r))
    cy, cg = np.cumsum(disc * r.y.values), np.cumsum(disc * r.g.values)
    return {0: r.y[0] / r.g[0],
            **{h: cy[h - 1] / cg[h - 1] if abs(cg[h - 1]) >= 0.5 * np.abs(cg[:h]).max() else np.nan for h in HORIZONS}}


def distance(a, b):
    """0 if two paths are identical; 1 if they never move in the same direction."""
    a, b = np.asarray(a), np.asarray(b)
    total = np.sum(np.abs(a) + np.abs(b))
    return float(np.sum(np.abs(a - b)) / total) if total > 1e-8 else 0.0


def similarity(ra, rb, variables, n):
    """100 = identical paths over n quarters, 0 = never the same direction; the average over the variables."""
    return 100 * (1 - np.mean([distance(ra[x][:n], rb[x][:n]) for x in variables]))
