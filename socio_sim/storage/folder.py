"""Where SocioSim keeps a person's plans, runs and pictures."""

from __future__ import annotations

import os
from pathlib import Path


def data_folder() -> Path:
    """The same folder however SocioSim is started. SOCIOSIM_DATA names another one."""
    # Not %LOCALAPPDATA%: a Python from the Microsoft Store is quietly given another one.
    chosen = os.environ.get("SOCIOSIM_DATA", "").strip()
    return Path(chosen) if chosen else Path.home() / "SocioSim"


def default_db() -> Path:
    return data_folder() / "sociosim.db"
