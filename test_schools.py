"""The web app's models against the numbers behind the paper. Run from this folder: python test_schools.py"""
import unittest

import numpy as np
import pandas as pd

import schools as S

P4 = S.ROOT / "4_RBC_NK_PK_comparison"
D = S.DEFAULTS


class TestSchools(unittest.TestCase):
    def test_names_shared_with_the_comparison_script(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("original", P4 / "run_rbc_nk_pk_comparison.py")
        orig = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(orig)
        self.assertEqual((orig.RHO_G, orig.T, orig.NK_FLEX, orig.HZ), (S.CMP.RHO_G, S.CMP.T, S.CMP.NK_FLEX, S.HORIZONS))

    def test_multipliers_of_section_12(self):
        saved = pd.read_csv(P4 / "results" / "cmp_multipliers.csv").set_index("model")
        for name, comp in S.SCHOOLS.items():
            v = S.solve(comp, D)
            m = S.multipliers(S.responses(v, "g"), v.p["R"])
            row = saved.loc["NK + rule of thumb" if name == "NK+ROT" else name]
            np.testing.assert_allclose([m[0]] + [m[h] for h in S.HORIZONS],
                                       [row["impact"]] + [row[str(h)] for h in S.HORIZONS], atol=1e-7, err_msg=name)

    def test_component_swaps(self):
        saved = pd.read_csv(P4 / "component_swaps" / "results" / "swap_multipliers.csv")
        for model, change, extra in [("RBC", "accelerator", {"accelerator"}), ("NK", "accelerator", {"accelerator"}),
                                     ("NK+ROT", "accelerator", {"accelerator"}),
                                     ("PK1", "meets current demand", {"current_demand"}),
                                     ("PK2", "optimizing", {"optimizing"}),
                                     ("PK1", "optimizing, meets current demand", {"optimizing", "current_demand"})]:
            v = S.solve(S.SCHOOLS[model] | extra, D)
            m = S.multipliers(S.responses(v, "g"), v.p["R"])
            row = saved[(saved.model == model) & (saved.change == change)].iloc[0]
            np.testing.assert_allclose([m[0], m[4], m[8], m[12]], row[["impact", "q4", "q8", "q12"]].astype(float),
                                       atol=1e-7, err_msg=f"{model} {change}")

    def test_other_shocks_of_section_13(self):
        saved = pd.read_csv(P4 / "component_swaps" / "results" / "other_shocks.csv")
        saved = saved[saved.case == "baseline"].set_index(["shock", "model"])
        s = {**D, "tax_rule": True, "common_rule": True}
        for name, comp in S.SCHOOLS.items():
            v = S.solve(comp, s)
            for shock in ("tfp", "mon", "thrift"):
                r, row = S.responses(v, shock)[:8].mean(), saved.loc[(shock, name)]
                np.testing.assert_allclose(r[["y", "c", "inve", "h", "pi", "real"]],
                                           row[["y8", "c8", "i8", "h8", "pi8", "real8"]].astype(float), atol=1e-7,
                                           err_msg=f"{name} {shock}")

    def test_similarity(self):
        a = pd.DataFrame({"y": [1.0, 2.0]})
        self.assertAlmostEqual(S.similarity(a, a, ["y"], 2), 100)
        self.assertAlmostEqual(S.similarity(a, -a, ["y"], 2), 0)


if __name__ == "__main__":
    unittest.main()
