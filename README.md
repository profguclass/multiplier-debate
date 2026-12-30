# Schools of Macroeconomics Simulator

An interactive page, in English and Korean, that hits the RBC, New Keynesian (NK) and post-Keynesian (PK1-PK3) models
with the same shock and shows where they agree, where they differ, and which component makes the difference. The layout
follows the [Fiscal Policy PBL Simulator](https://github.com/profguclass/Fiscal-Policy-Simulator); the models are
those of parts 1, 2 and 4 of the research project.

The [GitHub repository](https://github.com/profguclass/multiplier-debate) holds only this app. `docs/` contains copies of
the model files, so the page is complete; `test_schools.py` and `build_stlite.py` need the full project folder.

## Open it

**Live page: <https://profguclass.github.io/multiplier-debate/>**

Or run it on your own computer:

```sh
python -m http.server 8000 --directory docs
```

Then open `http://localhost:8000`. The page needs an internet connection: the browser downloads a Python runtime and
solves the models itself, which takes about half a minute the first time. Opening `docs/index.html` by double-click
does not work, because browsers block it from loading the other files.

## What it shows

| Part | Contents |
|---|---|
| Control Panel | A: schools. B: shock (government spending, productivity, monetary policy, thrift), size, persistence. C: debt rule and interest-rate rule. D: habits, labor supply, stickiness, rule-of-thumb share, accelerator |
| What Is Being Compared | Each school's assumptions side by side |
| S1 | Average responses, whether the schools move in the same direction, and a similarity score for each pair |
| S2 | Responses quarter by quarter |
| S3 | Government-spending multipliers |
| S4 | One school with components switched on or off, compared with another school |
| Appendix | Every equation with a representative paper, every parameter and steady-state value, the shocks and policy choices, and the solution method (separate window) |

The defaults are the paper's Section 12. With lump-sum taxes, one common interest-rate rule and another shock, the page
shows Section 13. The similarity score is a summary made for this page, 100 x (1 - sum|a-b| / sum(|a|+|b|)) averaged
over seven variables; the paper does not use it.

## Files

| File | Purpose |
|---|---|
| `app.py`, `appendix.py` | The page (Streamlit) |
| `schools.py` | Solves the schools with the project's own model files; no equations of its own |
| `test_schools.py` | Checks the results against the numbers behind Sections 12 and 13 |
| `build_stlite.py` | Copies the app and the model files to `docs/` |
| `docs/` | The generated site; do not edit by hand |
| `kgu_emblem.png` | Emblem, from the template |

After changing the app or a model file of parts 1, 2 or 4:

```sh
python test_schools.py && python build_stlite.py
```

Then commit and push: GitHub Pages serves `docs/` from the `main` branch.
