"""Turn the JSON a client posts into a validated RunConfig and campaigns."""

from __future__ import annotations

import time
import uuid
from dataclasses import fields as dc_fields

from socio_sim.ads import markets
from socio_sim.ads.auction import RESERVE_PRICE
from socio_sim.ads.campaigns import Campaign
from socio_sim.config import (ADVERSARIES, CATEGORIES,
                              DEFAULT_CLASSIFIER_PRECISION,
                              DEFAULT_CLASSIFIER_RECALL,
                              HARMFUL_CATEGORIES, RunConfig)
from socio_sim.security import validate_llm_url

#: Scenario-assumption defaults (A-01/A-02/A-03): illustrative synthetic
#: operating points, NOT measured classifier benchmarks, DSA/industry
#: statistics, or advertising benchmarks -- they merely resemble such
#: figures. Each has a per-default provenance entry in
#: socio_sim/data/scenario_assumptions.json (see SOURCE_LEDGER.md).
#: Values are DERIVED from their canonical definitions (config.py /
#: the Campaign dataclass) rather than hand-copied, so they cannot drift.
_RUNCONFIG_DEFAULTS = RunConfig()
DEFAULT_EU_OPTOUT_RATE = _RUNCONFIG_DEFAULTS.eu_optout_rate
DEFAULT_HUMAN_REVIEW_ACCURACY = _RUNCONFIG_DEFAULTS.human_review_accuracy
DEFAULT_APPEAL_GRANT_FP_RATE = _RUNCONFIG_DEFAULTS.appeal_grant_fp_rate

_CAMPAIGN_FIELD_DEFAULTS = {f.name: f.default for f in dc_fields(Campaign)}
CAMPAIGN_ECON_DEFAULTS = {
    # Web campaign-editor pre-fills (registry entry
    # assumption.web.campaign_editor_defaults): bid and base_ctr mirror the
    # brand-general demo campaign; base_ctr 0.012 is deliberately distinct
    # from the Campaign dataclass fallback 0.01
    # (assumption.campaign.base_ctr) -- a blank editor field means "use the
    # demo-like example", not "use the engine fallback".
    "bid": 2.0, "budget": 100.0, "base_ctr": 0.012,
    # The rest are the Campaign dataclass fallbacks (single source).
    "base_cvr": _CAMPAIGN_FIELD_DEFAULTS["base_cvr"],
    "conversion_value": _CAMPAIGN_FIELD_DEFAULTS["conversion_value"],
    "ltv_multiplier": _CAMPAIGN_FIELD_DEFAULTS["ltv_multiplier"],
    "attribution_window_ticks": _CAMPAIGN_FIELD_DEFAULTS["attribution_window_ticks"],
}

_MISSING = object()
#: Publicly selectable profiles. "calibrated" is intentionally absent: it is
#: not advertised or accepted as a fresh choice, only migrated (see
#: _migrate_legacy_profile) when an old saved request/script still sends it.
_PROFILE_FACTORIES = {
    "quick": RunConfig.quick,
    "test": RunConfig.test,
    "standard": RunConfig.standard,
    "aggregate_matched_prototype": RunConfig.aggregate_matched_prototype,
}
PROFILES = set(_PROFILE_FACTORIES)

_GRAPH_KINDS = {"ba", "plc", "ws", "sbm", "cm"}
_AGE_SEGMENTS = {"13-17", "18-24", "25-34", "35-49", "50-64", "65+"}


def profile_scales() -> dict:
    """Per-profile scale (n_agents/n_ticks) derived from the RunConfig
    factories -- the single source of truth (A-05). Hand-copied scale dicts
    here previously duplicated the factories and could silently drift,
    mis-sizing SBM blocks and mislabeling the UI."""
    return {name: {"n_agents": f().n_agents, "n_ticks": f().n_ticks}
            for name, f in _PROFILE_FACTORIES.items()}


def _f(body, key, default):
    v = body.get(key, _MISSING)
    if v is _MISSING or v is None or v == "":
        return default
    try:
        return type(default)(v)
    except (TypeError, ValueError):
        raise ValueError(f"{key}: expected {type(default).__name__}")


def _bool(body, key, default: bool) -> bool:
    v = body.get(key, _MISSING)
    if v is _MISSING or v is None or v == "":
        return default
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        lowered = v.strip().lower()
        if lowered in {"true", "1", "yes", "on"}:
            return True
        if lowered in {"false", "0", "no", "off"}:
            return False
    raise ValueError(f"{key}: expected boolean")


def _choice(body, key, default, allowed: set):
    v = body.get(key, default)
    if v not in allowed:
        raise ValueError(f"{key}: expected one of {sorted(allowed)}")
    return v


def _choice_list(body, key, default, allowed: set) -> tuple:
    v = body.get(key, _MISSING)
    if v is _MISSING:
        vals = list(default)
    elif isinstance(v, (list, tuple)):
        vals = list(v)
    else:
        raise ValueError(f"{key}: expected a list")
    if not vals:
        raise ValueError(f"{key}: must include at least one value")
    unknown = set(vals) - allowed
    if unknown:
        raise ValueError(f"{key}: unknown values {sorted(unknown)}")
    return tuple(vals)


def _migrate_legacy_profile(raw: str) -> str:
    """Explicit migration path for old saved requests/scripts that still send
    profile=='calibrated'. Not advertised in PROFILES or the UI; exists only
    so a stale client doesn't hard-fail. Maps to the current, honestly-named
    equivalent (RunConfig.aggregate_matched_prototype)."""
    return "aggregate_matched_prototype" if raw == "calibrated" else raw


def build_config(body: dict) -> RunConfig:
    """Map the granular web form into a validated RunConfig.

    Fields are organised by concept (network / content / classifier / policy /
    moderation / feed / ads). A profile sets the scale baseline; explicit
    agents/ticks override it.
    """
    body = dict(body)
    body["profile"] = _migrate_legacy_profile(body.get("profile", "quick"))
    profile = _choice(body, "profile", "quick", PROFILES)
    factory = _PROFILE_FACTORIES[profile]

    jurisdictions = _choice_list(body, "jurisdictions", ["EU"], {"US", "EU", "CN"})
    raw_red_team = body.get("red_team", [])
    red_team = _choice_list(body, "red_team", raw_red_team, set(ADVERSARIES)) \
        if raw_red_team else ()

    # classifier: global precision/recall applied to every category
    classifier_mode = _choice(
        body, "classifier_mode", "synthetic_noise_classifier",
        {"synthetic_noise_classifier", "synthetic_template_classifier"})
    prec = _f(body, "classifier_precision", DEFAULT_CLASSIFIER_PRECISION)
    rec = _f(body, "classifier_recall", DEFAULT_CLASSIFIER_RECALL)
    classifier_targets = {c: {"precision": prec, "recall": rec}
                          for c in CATEGORIES}
    if classifier_mode == "synthetic_template_classifier":
        classifier_targets = RunConfig().classifier_targets

    # content prevalence: per-harmful-category base rates (others keep defaults)
    base_rates = dict(RunConfig().category_base_rates)
    for cat in HARMFUL_CATEGORIES + ("ai_generated",):
        if f"rate_{cat}" in body:
            base_rates[cat] = _f(body, f"rate_{cat}", base_rates.get(cat, 0.0))

    # Graph defaults come from the profile FACTORY (single source): the
    # aggregate profile previously defaulted to a plc approximation with
    # homophily 0.15 here, silently building a config that was NOT the
    # profile it was labelled as (the real one is cm + homophily 0).
    _prof_cfg = factory()
    graph_kind = _choice(body, "graph_kind", _prof_cfg.graph_kind, _GRAPH_KINDS)
    _prof_gp = dict(_prof_cfg.graph_params) if _prof_cfg.graph_kind == graph_kind else {}
    # SBM blocks must sum to the agent count (else the graph has a different node
    # count than n_agents -> engine indexing error). Derive from the effective n.
    _scale = profile_scales()[profile]           # A-05: factory-derived
    _prof_n = _scale["n_agents"]
    _prof_ticks = _scale["n_ticks"]
    _n = _f(body, "n_agents", _prof_n)
    _half = _n // 2
    if graph_kind == "ba":
        graph_params = {"m": int(_f(body, "graph_m", _prof_gp.get("m", 5)))}
    elif graph_kind == "plc":
        graph_params = {"m": int(_f(body, "graph_m", _prof_gp.get("m", 5))),
                        "p": _f(body, "graph_plc_p", _prof_gp.get("p", 0.7))}
    elif graph_kind == "ws":
        graph_params = {"k": int(_f(body, "graph_k", 10)),
                        "p": _f(body, "graph_p", 0.05)}
    elif graph_kind == "cm":
        graph_params = {
            "gamma": _f(body, "graph_gamma", _prof_gp.get("gamma", 2.3)),
            "min_degree": int(_f(body, "graph_min_degree",
                                 _prof_gp.get("min_degree", 2))),
            "triangle_swaps": _f(body, "graph_swaps",
                                 _prof_gp.get("triangle_swaps", 8.0))}
    else:  # sbm
        graph_params = {"block_sizes": [_half, _n - _half],
                        "p_matrix": [[0.02, 0.002], [0.002, 0.02]]}

    ads_enabled = _bool(body, "ads_enabled", True)
    holdout_fraction = _f(body, "holdout_fraction", 0.10)
    # D-01: lift/p-value/BH-FDR outputs are causal claims that need a control
    # group. Reject a zero/negative holdout while ads are enabled instead of
    # emitting significance language with no experimental design behind it.
    if ads_enabled and holdout_fraction <= 0:
        raise ValueError(
            "holdout_fraction: ad lift/significance require a non-empty "
            "holdout; set holdout_fraction > 0 or ads_enabled=false")

    overrides = dict(
        jurisdictions=jurisdictions,
        ftc_enabled=_bool(body, "ftc_enabled", True),
        feed_strategy=body.get("feed_strategy", "personalized"),
        eu_optout_rate=_f(body, "eu_optout_rate", DEFAULT_EU_OPTOUT_RATE),
        exploration_epsilon=_f(body, "exploration_epsilon", 0.10),
        feed_size=int(_f(body, "feed_size", 20)),
        ad_slot_interval=int(_f(body, "ad_slot_interval", 5)),
        n_replicates=int(_f(body, "n_replicates", 1)),
        content_mode=body.get("content_mode", "template"),
        classifier_mode=classifier_mode,
        benchmark=body.get("benchmark", "default"),
        follow_rate=_f(body, "follow_rate", 0.0),
        unfollow_rate=_f(body, "unfollow_rate", 0.0),
        churn_rate=_f(body, "churn_rate", 0.0),
        n_topics=int(_f(body, "n_topics", 8)),
        classifier_targets=classifier_targets,
        category_base_rates=base_rates,
        ads_enabled=ads_enabled,
        holdout_fraction=holdout_fraction,
        ad_frequency_cap_per_day=int(_f(body, "ad_frequency_cap_per_day", 4)),
        ftc_compliance=_bool(body, "ftc_compliance", True),
        graph_kind=graph_kind,
        graph_params=graph_params,
        homophily_rewire_fraction=_f(body, "homophily_rewire_fraction",
                                     _prof_cfg.homophily_rewire_fraction),
        human_review_accuracy=_f(body, "human_review_accuracy",
                                 DEFAULT_HUMAN_REVIEW_ACCURACY),
        human_review_delay_ticks=int(_f(body, "human_review_delay_ticks", 6)),
        appeal_grant_fp_rate=_f(body, "appeal_grant_fp_rate",
                                DEFAULT_APPEAL_GRANT_FP_RATE),
        red_team=red_team,
        root_seed=int(_f(body, "root_seed", 42)),
        tick_hours=int(_f(body, "tick_hours", 1)),
        # F-01: whole-second timestamps collide when two jobs start in the
        # same second, interleaving their events.jsonl/manifest.json audit
        # records -- suffix with a uuid so every job gets its own directory.
        out_dir=f"out/web/{int(time.time())}-{uuid.uuid4().hex[:8]}",
    )
    if body.get("n_agents"):
        overrides["n_agents"] = _f(body, "n_agents", _prof_n)
    if body.get("n_ticks"):
        overrides["n_ticks"] = _f(body, "n_ticks", _prof_ticks)
    if body.get("llm_model"):
        overrides["llm_model"] = str(body["llm_model"])
    if body.get("llm_base_url"):
        overrides["llm_base_url"] = str(body["llm_base_url"])
    validate_llm_url(overrides.get("llm_base_url", ""))   # SSRF guard (A10/CWE-918)
    return factory(**overrides).validate()


def normalize_campaign_specs(body: dict) -> list[dict]:
    """Normalize the web campaign-editor rows into Campaign constructor args."""
    specs = body.get("campaigns")
    if not specs:
        return []
    if not isinstance(specs, list):
        raise ValueError("campaigns: expected a list")
    clean = []
    for idx, s in enumerate(specs):
        if not isinstance(s, dict):
            raise ValueError(f"campaigns[{idx}]: expected an object")

        def c_float(key, default):
            raw = s.get(key, default)
            if raw in (None, ""):        # blank = adopt the default/anchor
                raw = default
            try:
                return float(raw)
            except (TypeError, ValueError):
                raise ValueError(f"campaigns[{idx}].{key}: expected number")

        def c_int(key, default):
            try:
                return int(s.get(key, default))
            except (TypeError, ValueError):
                raise ValueError(f"campaigns[{idx}].{key}: expected integer")

        try:
            # Creative-studio targeting: a 'segment' (audience age group) and
            # 'market' (topic/vertical) map into the engine's Campaign.targeting,
            # so each variant reaches a real audience -> a genuine A/B by segment.
            targeting = {}
            seg = str(s.get("segment", "") or "")
            if seg and seg.lower() != "all":
                if seg not in _AGE_SEGMENTS:
                    raise ValueError(f"campaigns[{idx}].segment: unknown age segment")
                targeting["age_groups"] = [seg]
            mkt = s.get("market", "")
            if mkt not in (None, "", "any"):
                try:
                    topic = int(mkt)
                except (TypeError, ValueError):
                    raise ValueError(f"campaigns[{idx}].market: expected topic number")
                if topic < 0:
                    raise ValueError(f"campaigns[{idx}].market: expected non-negative topic")
                targeting["topics"] = [topic]
            d = CAMPAIGN_ECON_DEFAULTS
            # Optional advertiser vertical: adopting one anchors base_ctr to
            # the SOURCE-VERIFIED per-vertical display CTR (iPinYou Table 3;
            # see socio_sim/ads/markets.py for the honesty boundary). An
            # explicit base_ctr from the user always wins over the anchor.
            vertical = str(s.get("vertical", "") or "")
            if vertical and vertical not in markets.ADVERTISER_VERTICALS:
                raise ValueError(
                    f"campaigns[{idx}].vertical: unknown advertiser vertical "
                    f"(known: {sorted(markets.ADVERTISER_VERTICALS)})")
            ctr_default = (markets.vertical_base_ctr(vertical)
                           if vertical else d["base_ctr"])
            bid = c_float("bid", d["bid"])
            budget = c_float("budget", d["budget"])
            base_ctr = c_float("base_ctr", ctr_default)
            base_cvr = c_float("base_cvr", d["base_cvr"])
            conversion_value = c_float("conversion_value", d["conversion_value"])
            ltv_multiplier = c_float("ltv_multiplier", d["ltv_multiplier"])
            attribution_window_ticks = c_int(
                "attribution_window_ticks", d["attribution_window_ticks"])
            # A-03: record, per economics field, whether the value came from
            # the user, a scenario-assumption default, or (base_ctr only) a
            # sourced vertical anchor -- these numbers resemble industry
            # benchmarks and must not masquerade as such.
            provenance = {
                f: ("user_supplied" if s.get(f) not in (None, "")
                    else "scenario_assumption_default")
                for f in CAMPAIGN_ECON_DEFAULTS
            }
            if vertical and s.get("base_ctr") in (None, ""):
                provenance["base_ctr"] = f"sourced_vertical_anchor:{vertical}"
            # Audit F1: a bid or budget below the auction reserve can never
            # win an impression -- the campaign would report an empty
            # exposed arm instead of measurements. Reject it up front.
            if bid < RESERVE_PRICE:
                raise ValueError(
                    f"campaigns[{idx}].bid: must be at least the auction "
                    f"reserve price ({RESERVE_PRICE})")
            if budget < RESERVE_PRICE:
                raise ValueError(
                    f"campaigns[{idx}].budget: must be at least the auction "
                    f"reserve price ({RESERVE_PRICE})")
            if not 0.0 <= base_ctr <= 1.0:
                raise ValueError(f"campaigns[{idx}].base_ctr: must be in [0, 1]")
            if not 0.0 <= base_cvr <= 1.0:
                raise ValueError(f"campaigns[{idx}].base_cvr: must be in [0, 1]")
            if conversion_value < 0:
                raise ValueError(f"campaigns[{idx}].conversion_value: must be non-negative")
            if ltv_multiplier < 0:
                raise ValueError(f"campaigns[{idx}].ltv_multiplier: must be non-negative")
            if attribution_window_ticks <= 0:
                raise ValueError(
                    f"campaigns[{idx}].attribution_window_ticks: must be positive")
            clean.append(dict(
                id=str(s.get("id") or f"camp{len(clean) + 1}"),
                vertical=vertical or None,
                advertiser=str(s.get("advertiser") or "Advertiser"),
                bid=bid,
                budget=budget,
                base_ctr=base_ctr,
                base_cvr=base_cvr,
                conversion_value=conversion_value,
                ltv_multiplier=ltv_multiplier,
                attribution_window_ticks=attribution_window_ticks,
                targeting=targeting,
                economics_provenance=provenance,
            ))
        except (TypeError, ValueError):
            raise
    return clean


def campaigns_fn(body: dict):
    """Build a campaigns factory from a web `campaigns` spec list, or None to
    use the default campaigns. The factory returns FRESH Campaign objects each
    call (budgets mutate during a run; Monte Carlo needs independent copies)."""
    clean = normalize_campaign_specs(body)
    if not clean:
        return None
    # economics_provenance and vertical are payload metadata (A-03), not
    # Campaign constructor fields.
    _meta_keys = ("economics_provenance", "vertical")
    return lambda cfg: [
        Campaign(**{k: v for k, v in c.items() if k not in _meta_keys})
        for c in clean]
