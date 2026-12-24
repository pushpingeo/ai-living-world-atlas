"""atlas/sweep_probe.py asks as the sweep does, and runs with nothing installed."""
import subprocess
import sys

from atlas import net, sweep_probe


def test_the_probe_sends_the_sweeps_own_headers():
    assert sweep_probe.USER_AGENT == net.USER_AGENT and sweep_probe.VIEWER_ORIGIN == net.VIEWER_ORIGIN


def test_it_imports_without_the_repos_packages():
    code = "import sys; sys.modules['aiohttp'] = None; sys.modules['pandas'] = None; import atlas.sweep_probe"
    assert subprocess.run([sys.executable, "-c", code], capture_output=True).returncode == 0


def test_what_counts_as_an_answer():
    ok = {"code": "200", "start": '{"currentVersion":11.5,"layers":[]}'}
    assert sweep_probe.answered(ok, "arcgis-mapserver")
    assert not sweep_probe.answered({"code": "200", "start": '{"error":{"code":499,"message":"Token Required"}}'}, "arcgis-mapserver")
    assert not sweep_probe.answered({"code": "200", "start": "<!doctype html><html>"}, "wms")
    assert sweep_probe.answered({"code": "200", "start": "<?xml version='1.0'?> <WMS_Capabilities"}, "wms")
    assert not sweep_probe.answered({"code": "403", "start": ""}, "wms")
