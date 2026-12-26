"""How long a scenario takes to run, and how much memory it needs."""

from socio_sim.config import RunConfig
from socio_sim.pipeline import REPLAY_AGENT_LIMIT
from socio_sim.scenario.compile import HOURS_PER_WEEK

# Fitted to timed runs on one computer; the tables are in AUDIT_LOG.md (OD-6, ST3).
SECONDS_PER_PERSON_WEEK = 0.017
MB_PER_PERSON_WEEK = 0.12
MB_AT_START = 120


def is_repeated(cfg: RunConfig, wanted: bool = True) -> bool:
    """Is it run a second time, to check that it repeats exactly? Large runs are not."""
    return wanted and cfg.n_agents <= REPLAY_AGENT_LIMIT


def expected_load(cfg: RunConfig, repeat: bool = True) -> tuple[float, float]:
    """Minutes and gigabytes. A guide: other computers and settings differ."""
    size = cfg.n_agents * cfg.n_ticks / HOURS_PER_WEEK
    twice = is_repeated(cfg, repeat)
    minutes = size * SECONDS_PER_PERSON_WEEK / 60 * (2 if twice else 1)
    megabytes = MB_AT_START + size * MB_PER_PERSON_WEEK * (1.5 if twice else 1)
    return minutes, megabytes / 1024
