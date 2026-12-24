"""The licence report must name a licence for every package this project needs."""

import importlib.metadata as md

from scripts.license_inventory import license_of

RUNTIME = ("numpy", "networkx", "scipy", "PyYAML", "fastapi", "uvicorn")


def test_every_runtime_package_has_a_licence_in_the_report():
    found = {name: license_of(md.metadata(name)) for name in RUNTIME}
    assert all(found.values()), found
    assert found["fastapi"] == "MIT"
