"""CLI diagnostics honesty (run.py): audit findings C-01, C-02, A-04.

C-01: a 2-replicate percentile range must not be labeled "95%".
C-02: the CLI must apply the same targets_metadata_complete gate the web
      layer uses before printing observed-vs-target comparisons (every
      bundled target's evidence is 'unsupported').
A-04: the implausibility cutoff must carry its provenance label.
"""

import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import run as run_cli

ROOT = Path(__file__).resolve().parents[1]


def _fake_analysis(**over):
    base = dict(
        observed={"degree_tail": 2.5},
        targets={"degree_tail": {"value": 2.3, "tolerance": 0.4}},
        implausibility=1.2,
        mc={"harmful_rate": {"median": 0.05, "ci": (0.01, 0.09)}},
        transparency=None,
    )
    base.update(over)
    return SimpleNamespace(**base)


def test_c02_cli_suppresses_unsupported_target_comparison(capsys):
    # Fake targets carry no evidence_id -> same as the bundled targets:
    # metadata incomplete -> the target-distance table must be suppressed.
    run_cli._print_diagnostics(_fake_analysis(), n_replicates=1)
    out = capsys.readouterr().out
    assert "suppressed" in out, "CLI must state the comparison was suppressed"
    assert "+/-" not in out, "no observed-vs-target distance rows"
    assert "observed" in out, "observed values themselves are still shown"


def test_c01_small_replicate_count_not_labeled_95pct(capsys):
    run_cli._print_diagnostics(_fake_analysis(), n_replicates=2)
    out = capsys.readouterr().out
    assert "95%" not in out, "a 2-point range is not a 95% interval"
    assert "N=2" in out


def test_c01_large_replicate_count_keeps_95pct_label(capsys):
    run_cli._print_diagnostics(_fake_analysis(), n_replicates=50)
    out = capsys.readouterr().out
    assert "95%" in out


def test_a04_implausibility_cutoff_carries_provenance_label(capsys):
    run_cli._print_diagnostics(_fake_analysis(), n_replicates=1)
    out = capsys.readouterr().out
    assert "3-sigma" in out, "cutoff 3.0 must cite its convention, not read as measured"


def test_every_option_is_in_the_usage_page():
    source = (ROOT / "run.py").read_text(encoding="utf-8")
    usage = (ROOT / "docs" / "usage.md").read_text(encoding="utf-8")
    options = re.findall(r'add_argument\("(--[a-z-]+)"', source)
    assert options and [o for o in options if f"`{o}`" not in usage] == []


def test_every_run_gets_a_folder_of_its_own(tmp_path):
    root = tmp_path / "out"
    assert [run_cli.new_run_folder(root, "shoe").name for _ in range(3)] == ["shoe", "shoe-2", "shoe-3"]
    assert run_cli.new_run_folder(root, "\u00c9t\u00e9 \u9774 2027").is_dir()
    with ThreadPoolExecutor(8) as pool:
        folders = list(pool.map(lambda _: run_cli.new_run_folder(root, "sock"), range(8)))
    assert len(set(folders)) == 8 and all(f.is_dir() for f in folders)
