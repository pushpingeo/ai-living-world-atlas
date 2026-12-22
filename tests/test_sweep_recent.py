"""The sweep keeps 30 days of checks per endpoint in its state (atlas/health.py add_check; standing step 4)."""
from datetime import date

import pandas as pd

from atlas import sweep


def test_the_sweep_keeps_them():
    cols = ["uid", "dataset_id", "service_url", "protocol", "match_key", "orig_title", "orig_abstract"]
    svc = "https://h{}.example/arcgis/rest/services/S/MapServer"
    pop = pd.DataFrame([(f"u{i}", f"d{i}", svc.format(i), "arcgis-mapserver", f"u{i}", "t", "a") for i in range(2)], columns=cols)
    row = {**dict.fromkeys(sweep.STATE_COLS), "uid": "u0", "status": "ok", "retired": False, "fails_in_row": 0, "recent": "261215+"}
    res = {(svc.format(0), "arcgis-mapserver"): ("fail", "timeout", [], None, None)}
    out = sweep.apply(pop, pd.DataFrame([row], columns=sweep.STATE_COLS), res, date(2026, 12, 22))[0].set_index("uid")
    assert out.loc["u0", "recent"] == "261215+ 261222-" and not isinstance(out.loc["u1", "recent"], str)
