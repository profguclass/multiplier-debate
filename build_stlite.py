"""Build a static, server-free copy of the app in docs/ with stlite (Streamlit running in the browser).

    python build_stlite.py
    python -m http.server 8000 --directory docs     # preview locally

The project's model files stay the single source: docs/ holds generated copies. Rebuild after changing any of them.
"""
import hashlib
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT, OUT = HERE.parent, HERE / "docs"
FILES = [HERE / "app.py", HERE / "appendix.py", HERE / "schools.py", HERE / "kgu_emblem.png",
         ROOT / "1_DSGE_RBC_model/python_replication/rbc_model.py",
         ROOT / "1_DSGE_RBC_model/python_replication/rbc_solver.py",
         ROOT / "2_DSGE_NK_model/nk_model.py", ROOT / "4_RBC_NK_PK_comparison/pk_model.py",
         ROOT / "4_RBC_NK_PK_comparison/component_swaps/hybrid_model.py"]
STLITE = "0.75.0"
HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Schools of Macroeconomics Simulator</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@stlite/mountable@{v}/build/stlite.css" />
</head>
<body>
  <div id="root">Loading the models (the first visit downloads the Python runtime and can take a minute)...</div>
  <script src="https://cdn.jsdelivr.net/npm/@stlite/mountable@{v}/build/stlite.js"></script>
  <script>
    stlite.mount({{
      requirements: ["numpy", "scipy", "pandas", "plotly"],
      entrypoint: "app.py",
      files: {{
{files}
      }},
    }}, document.getElementById("root"));
  </script>
</body>
</html>
"""

OUT.mkdir(exist_ok=True)
for f in FILES:
    shutil.copy(f, OUT / f.name)
# a content hash in each URL makes browsers fetch a file again as soon as it changes
entries = ",\n".join(f'        "{f.name}": {{ url: "./{f.name}?v={hashlib.sha256(f.read_bytes()).hexdigest()[:10]}" }}'
                     for f in FILES)
(OUT / "index.html").write_text(HTML.format(v=STLITE, files=entries), encoding="utf-8")
print(f"Wrote {OUT / 'index.html'} and {len(FILES)} files")
