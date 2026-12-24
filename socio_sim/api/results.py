"""Shape a finished run into the JSON payload the console renders and stores."""

from __future__ import annotations

import math

import numpy as np

from socio_sim import (NO_REAL_PERSON_DATA_NOTICE, NOT_LEGAL_ADVICE_NOTICE,
                       RESEARCH_USE_NOTICE)
from socio_sim.analytics.lens import run_lens
from socio_sim.analytics.metrics import cascade_sizes, cascade_tree
from socio_sim.api.metadata import seed_protocol_status
from socio_sim.api.run_request import normalize_campaign_specs
from socio_sim.config import HARMFUL_CATEGORIES, RunConfig
from socio_sim.evidence import targets_metadata_complete
from socio_sim.pipeline import Analysis

def jsonable(obj):
    if isinstance(obj, dict):
        return {str(k): jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [jsonable(v) for v in obj]
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    if isinstance(obj, (np.floating, float)):
        f = float(obj)
        return f if math.isfinite(f) else None
    if isinstance(obj, (np.integer, int)):
        return int(obj)
    return obj


def chart_data(result, summary) -> dict:
    """Compact, JSON-safe series for the dashboard charts."""
    cfg = result.config
    posts = result.log.by_kind("post")

    # diurnal posting (24 bins, hour of day)
    diurnal = [0] * 24
    for e in posts:
        diurnal[(e["tick"] * cfg.tick_hours) % 24] += 1

    # activity timeline: posts & removals bucketed into <=48 points
    nb = min(48, cfg.n_ticks)
    width = max(cfg.n_ticks / nb, 1)
    posts_t = [0] * nb
    removed_t = [0] * nb
    for e in posts:
        posts_t[min(int(e["tick"] / width), nb - 1)] += 1
    for e in result.log.by_kind("moderation"):
        if e["data"].get("action") in ("remove", "downrank"):
            removed_t[min(int(e["tick"] / width), nb - 1)] += 1

    # cascade size histogram
    sizes = cascade_sizes(result.log)
    smax = max(sizes) if sizes else 1
    chist = [0] * smax
    for s in sizes:
        chist[s - 1] += 1
    cascade = [[i + 1, c] for i, c in enumerate(chist)]

    graph_stats = result.graph_stats.get("final", result.graph_stats)
    return {
        "diurnal": diurnal,
        "degree_hist": graph_stats.get("degree_hist", []),
        "cascade": cascade,
        "timeline_posts": posts_t,
        "timeline_removed": removed_t,
        "timeline_buckets": nb,
        "cascade_tree": cascade_tree(result.log),
    }


_STANCE_WORDS = ["Critical", "Skeptical", "Measured", "Hopeful", "Enthusiastic"]


def sample_feed(result, limit: int = 9) -> list:
    """A diverse, representative slice of generated content for the Feed
    preview: persona, topic, moderation outcome, and (LLM mode) real text."""
    from socio_sim.content.generate import TOPICS
    personas = result.personas
    posts = [e for e in result.log.by_kind("post")
             if e["data"].get("parent_id") is None]
    # text previews (LLM mode) keyed by content id
    text_by_id = {e["content_id"]: e["data"].get("text_preview")
                  for e in result.log.by_kind("llm_call")}
    action_by_id = {}
    for e in result.log.by_kind("moderation"):
        a = e["data"].get("action")
        if a in ("remove", "downrank", "label", "add_platform_label"):
            action_by_id.setdefault(e["content_id"], a)

    # rank for diversity: prefer harmful, ai-generated, and acted-on items
    harmful = set(HARMFUL_CATEGORIES)

    def score(e):
        cats = set(e["data"].get("true_categories", []))
        return (bool(cats & harmful) * 2 + e["data"].get("ai_generated", False)
                + (e["content_id"] in action_by_id) * 2)
    posts = sorted(posts, key=score, reverse=True)

    out, seen_authors = [], set()
    for e in posts:
        aid = e["actor_id"]
        if aid in seen_authors and len(out) > 3:
            continue
        seen_authors.add(aid)
        d = e["data"]
        topic = TOPICS[d.get("topic", 0) % len(TOPICS)]
        stance = d.get("stance", 0.0)
        sw = _STANCE_WORDS[min(int((stance + 1) / 2 * 5), 4)]
        text = text_by_id.get(e["content_id"]) or f"{sw} take on {topic}."
        ideo = float(personas.ideology[aid, 0]) if 0 <= aid < personas.n else 0.0
        out.append({
            "id": e["content_id"], "author": aid,
            "age": str(personas.age_group[aid]) if 0 <= aid < personas.n else "?",
            "ideology": "left" if ideo < -0.2 else ("right" if ideo > 0.2 else "center"),
            "topic": topic, "stance": round(stance, 2), "text": text,
            "categories": sorted(d.get("true_categories", [])),
            "ai_generated": bool(d.get("ai_generated")),
            "media_type": d.get("media_type", "text"),
            "action": action_by_id.get(e["content_id"], "none"),
            # real event time, for the feed card timestamp (never fabricated)
            "tick": int(e["tick"]),
        })
        if len(out) >= limit:
            break
    return out


def build_payload(analysis: Analysis, cfg: RunConfig, body: dict,
                  n_replicates: int, elapsed_s: float) -> dict:
    result = analysis.result
    llm_calls = result.log.by_kind("llm_call")
    # Kind-stratified event sample for the in-UI audit-log explorer (up to
    # 60 per kind, in order). The full log is on disk at out_dir/events.jsonl.
    ev_sample, _per_kind = [], {}
    for e in result.log.events:
        c = _per_kind.get(e["kind"], 0)
        if c < 60:
            ev_sample.append(e)
            _per_kind[e["kind"]] = c + 1
    return jsonable({
        "summary": analysis.summary,
        "charts": chart_data(result, analysis.summary),
        "feed": sample_feed(result),
        "report_md": analysis.report_md,
        "lens": run_lens(cfg.to_dict(), analysis.summary),
        "manifest": result.manifest.__dict__,
        "config": cfg.to_dict(),
        "campaign_specs": normalize_campaign_specs(body),
        "observed": analysis.observed,
        "targets": analysis.targets,
        "targets_metadata_complete": targets_metadata_complete(analysis.targets),
        # Multi-seed honesty: which protocol group this run's seed is in
        # and the committed holdout verdict for the aggregate profile.
        "seed_protocol": seed_protocol_status(cfg.root_seed),
        # per-rate event support (numerator/denominator/interval/
        # min-support): a z-distance is not meaningful for a rate
        # without adequate event support (audit Phase 5)
        "rate_support": analysis.rate_support,
        "implausibility": analysis.implausibility,
        "implausibility_components": analysis.implausibility_components,
        "implausibility_dominant_metric": analysis.implausibility_dominant_metric,
        "replay": analysis.replay,
        "mc": analysis.mc,
        "n_replicates": n_replicates,
        "mode": "research" if n_replicates > 1 else "preview",
        "transparency": analysis.transparency,
        "research_use_notice": RESEARCH_USE_NOTICE,
        "not_legal_advice": NOT_LEGAL_ADVICE_NOTICE,
        "no_real_person_data": NO_REAL_PERSON_DATA_NOTICE,
        "component_scope": (
            "SocioSim is a synthetic scenario simulator. Component benchmark "
            "metrics do not make run outputs predictions of real platforms."
        ),
        "event_sample": ev_sample,
        "event_kinds": sorted(_per_kind),
        "elapsed_s": round(elapsed_s, 2),
        "n_events": len(result.log.events),
        "content_mode": cfg.content_mode,
        "n_llm_calls": len(llm_calls),
        # Transport-side usage diagnostics (calls/latency/tokens);
        # deliberately outside the hashed event stream.
        "llm_usage": result.llm_usage,
        "n_degradations": len(result.log.by_kind("degradation")),
        "sample_post": (llm_calls[0]["data"]["text_preview"]
                        if llm_calls else None),
        "out_dir": cfg.out_dir,
    })
