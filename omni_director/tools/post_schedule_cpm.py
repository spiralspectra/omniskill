"""Post-Production Critical-Path (CPM) Finishing Schedule, Suite Bookings & Air-Date Engine (PM-FEAT-064).

Pure-Python deterministic post-production scheduling & finishing-suite booking engine synthesizing:
- 12-milestone commercial post-production dependency DAG (Ingest -> Offline Assembly -> Director Cut
  -> Agency/Client Cut -> Picture Lock -> parallel VFX / HDR Color / Atmos Sound Mix / DCO Graphics
  -> Online Conform QC -> Clearcast Legal Approval -> Master Trafficking Air-Date).
- Exact Kahn topological sort with cycle detection & dangling-predecessor rejection, forward pass
  (ES/EF), backward pass (LS/LF anchored to makespan), slack, and ordered critical path IDs.
- Mode A parallel domain concurrency vs Mode B continuous-chain serialized VFX (`concurrency=1`)
  plus +25% color/stabilization buffer.
- AICP post-production budget ceiling verification, rush overtime surcharge calculation, RFC 5545
  iCalendar (.ics) suite booking export (CRLF injection hardened), Gantt CSV (formula-neutralized),
  strict finite JSON, and Markdown post calendar.
"""

from __future__ import annotations

import csv
import io
import json
import math
import re
from collections import deque
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    MasterPostScheduleCpmManifest,
    MasterProductionBible,
    PostMilestoneStageEnum,
    PostScheduleStatusEnum,
    PostSuiteTypeEnum,
    PostTaskNodeSpec,
    ScenePostFinishingSpec,
    ScenePromptSpec,
    StorytellingMode,
)

MIN_SAFE_BUFFER_HOURS: float = 24.0
DEFAULT_SHOOT_WRAP_ISO: str = "2026-06-01T18:00:00Z"

_FALLBACK_DOMAIN_POST_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "target_window_hours": 168.0,
        "domain_concurrency": 3,
        "aicp_post_budget_fallback_usd": 39520.0,
        "base_vfx_hours": 36.0,
        "base_color_hours": 14.0,
        "base_audio_hours": 12.0,
        "base_gfx_hours": 10.0,
        "suite_rates": {
            PostSuiteTypeEnum.OFFLINE_EDIT_BAY: 120.0,
            PostSuiteTypeEnum.VFX_FARM_COMP: 185.0,
            PostSuiteTypeEnum.COLOR_HDR_SUITE: 260.0,
            PostSuiteTypeEnum.ATMOS_MIX_STAGE: 220.0,
            PostSuiteTypeEnum.ONLINE_CONFORM_QC: 195.0,
            PostSuiteTypeEnum.LEGAL_CLEARCAST_GATE: 95.0,
            PostSuiteTypeEnum.TRAFFICKING_MASTERING: 135.0,
        },
    },
    "culinary_asmr": {
        "target_window_hours": 144.0,
        "domain_concurrency": 2,
        "aicp_post_budget_fallback_usd": 14820.0,
        "base_vfx_hours": 14.0,
        "base_color_hours": 10.0,
        "base_audio_hours": 12.0,
        "base_gfx_hours": 8.0,
        "suite_rates": {
            PostSuiteTypeEnum.OFFLINE_EDIT_BAY: 65.0,
            PostSuiteTypeEnum.VFX_FARM_COMP: 95.0,
            PostSuiteTypeEnum.COLOR_HDR_SUITE: 130.0,
            PostSuiteTypeEnum.ATMOS_MIX_STAGE: 115.0,
            PostSuiteTypeEnum.ONLINE_CONFORM_QC: 105.0,
            PostSuiteTypeEnum.LEGAL_CLEARCAST_GATE: 55.0,
            PostSuiteTypeEnum.TRAFFICKING_MASTERING: 75.0,
        },
    },
    "luxury_fashion": {
        "target_window_hours": 156.0,
        "domain_concurrency": 2,
        "aicp_post_budget_fallback_usd": 24700.0,
        "base_vfx_hours": 22.0,
        "base_color_hours": 14.0,
        "base_audio_hours": 10.0,
        "base_gfx_hours": 8.0,
        "suite_rates": {
            PostSuiteTypeEnum.OFFLINE_EDIT_BAY: 90.0,
            PostSuiteTypeEnum.VFX_FARM_COMP: 135.0,
            PostSuiteTypeEnum.COLOR_HDR_SUITE: 195.0,
            PostSuiteTypeEnum.ATMOS_MIX_STAGE: 155.0,
            PostSuiteTypeEnum.ONLINE_CONFORM_QC: 145.0,
            PostSuiteTypeEnum.LEGAL_CLEARCAST_GATE: 75.0,
            PostSuiteTypeEnum.TRAFFICKING_MASTERING: 105.0,
        },
    },
    "kinetic_action": {
        "target_window_hours": 168.0,
        "domain_concurrency": 3,
        "aicp_post_budget_fallback_usd": 32110.0,
        "base_vfx_hours": 32.0,
        "base_color_hours": 12.0,
        "base_audio_hours": 14.0,
        "base_gfx_hours": 10.0,
        "suite_rates": {
            PostSuiteTypeEnum.OFFLINE_EDIT_BAY: 105.0,
            PostSuiteTypeEnum.VFX_FARM_COMP: 165.0,
            PostSuiteTypeEnum.COLOR_HDR_SUITE: 215.0,
            PostSuiteTypeEnum.ATMOS_MIX_STAGE: 190.0,
            PostSuiteTypeEnum.ONLINE_CONFORM_QC: 170.0,
            PostSuiteTypeEnum.LEGAL_CLEARCAST_GATE: 85.0,
            PostSuiteTypeEnum.TRAFFICKING_MASTERING: 115.0,
        },
    },
    "tech_hardware": {
        "target_window_hours": 156.0,
        "domain_concurrency": 2,
        "aicp_post_budget_fallback_usd": 23465.0,
        "base_vfx_hours": 24.0,
        "base_color_hours": 12.0,
        "base_audio_hours": 10.0,
        "base_gfx_hours": 12.0,
        "suite_rates": {
            PostSuiteTypeEnum.OFFLINE_EDIT_BAY: 85.0,
            PostSuiteTypeEnum.VFX_FARM_COMP: 135.0,
            PostSuiteTypeEnum.COLOR_HDR_SUITE: 180.0,
            PostSuiteTypeEnum.ATMOS_MIX_STAGE: 150.0,
            PostSuiteTypeEnum.ONLINE_CONFORM_QC: 140.0,
            PostSuiteTypeEnum.LEGAL_CLEARCAST_GATE: 75.0,
            PostSuiteTypeEnum.TRAFFICKING_MASTERING: 100.0,
        },
    },
    "architectural_sanctuary": {
        "target_window_hours": 144.0,
        "domain_concurrency": 2,
        "aicp_post_budget_fallback_usd": 17290.0,
        "base_vfx_hours": 16.0,
        "base_color_hours": 12.0,
        "base_audio_hours": 10.0,
        "base_gfx_hours": 8.0,
        "suite_rates": {
            PostSuiteTypeEnum.OFFLINE_EDIT_BAY: 70.0,
            PostSuiteTypeEnum.VFX_FARM_COMP: 105.0,
            PostSuiteTypeEnum.COLOR_HDR_SUITE: 145.0,
            PostSuiteTypeEnum.ATMOS_MIX_STAGE: 125.0,
            PostSuiteTypeEnum.ONLINE_CONFORM_QC: 115.0,
            PostSuiteTypeEnum.LEGAL_CLEARCAST_GATE: 60.0,
            PostSuiteTypeEnum.TRAFFICKING_MASTERING: 80.0,
        },
    },
}


def _to_plain(obj: Any) -> Any:
    if obj is None:
        return None
    if hasattr(obj, "value"):
        return obj.value
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    return obj


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _try_float(val: Any) -> Tuple[bool, float]:
    if isinstance(val, bool) or val is None:
        return (False, 0.0)
    try:
        f = float(val)
    except (TypeError, ValueError):
        return (False, 0.0)
    if not math.isfinite(f):
        return (False, 0.0)
    return (True, f)


def _safe_float(val: Any, fallback: float, min_val: Optional[float] = None) -> float:
    ok, f = _try_float(val)
    if not ok:
        return fallback
    if min_val is not None and f < min_val:
        return fallback
    return f


def _safe_csv_cell(val: Any) -> str:
    """Neutralizes spreadsheet formula injection (including leading whitespace, tabs & CR) for CSV cells."""
    raw = str(val if val is not None else "")
    had_leading_ctrl = bool(raw) and raw[0] in ("\t", "\r")
    text = re.sub(r"[\r\n\x00-\x1f]+", " ", raw).strip()
    if not text:
        return ""
    stripped_lead = text.lstrip(" \t\r\n")
    if not stripped_lead:
        return ""
    if stripped_lead[0] in ("=", "+", "-", "@") or had_leading_ctrl:
        if not had_leading_ctrl and re.match(r"^[+-]?\d+(?:\.\d+)?$", stripped_lead):
            return stripped_lead
        return "'" + stripped_lead
    return stripped_lead


_csv_cell = _safe_csv_cell


def _escape_ics_text(val: Any) -> str:
    """Escapes RFC 5545 text property values and eliminates raw CR/LF injection vectors."""
    raw = str(val if val is not None else "")
    # Normalize CRLF / CR / LF first, escape backslashes, semicolons, commas, then encode newlines as literal \n
    normalized = raw.replace("\r\n", "\n").replace("\r", "\n")
    normalized = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", normalized)
    escaped = (
        normalized.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )
    return escaped


def _fold_ics_line(line: str, max_octets: int = 75) -> str:
    """Folds a single RFC 5545 §3.1 content line so no physical line exceeds ``max_octets`` UTF-8 octets."""
    limit = max(2, int(max_octets))
    if len(line.encode("utf-8")) <= limit:
        return line
    parts: List[str] = []
    buf: List[str] = []
    cur_octets = 0
    first = True
    for ch in line:
        ch_octets = len(ch.encode("utf-8"))
        cap = limit if first else (limit - 1)
        if buf and cur_octets + ch_octets > cap:
            parts.append("".join(buf))
            buf = [ch]
            cur_octets = ch_octets
            first = False
        else:
            buf.append(ch)
            cur_octets += ch_octets
    if buf:
        parts.append("".join(buf))
    return "\r\n ".join(parts)


def _sanitize_ics_uid(raw: Any, domain: str = "omnidirector.local") -> str:
    raw_str = str(raw or "").strip()
    if raw_str.endswith(f"@{domain}"):
        local_raw = raw_str[: -(len(domain) + 1)]
    elif raw_str.endswith("@omni-director.local"):
        local_raw = raw_str[: -len("@omni-director.local")]
    else:
        local_raw = raw_str
    local_no_at = local_raw.replace("@", "-")
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "-", local_no_at).strip("-")
    cleaned = re.sub(r"-{2,}", "-", cleaned) or "task"
    return f"{cleaned}@{domain}"


def _resolve_out_file(out_path: Union[str, Path], default_filename: str) -> Path:
    p = Path(out_path)
    expected_suffix = Path(default_filename).suffix.lower()
    if p.exists() and p.is_dir():
        p.mkdir(parents=True, exist_ok=True)
        return p / default_filename
    if p.exists() and p.is_file():
        return p
    if not p.suffix or (expected_suffix and p.suffix.lower() != expected_suffix):
        p.mkdir(parents=True, exist_ok=True)
        return p / default_filename
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _resolve_domain_key(bible: Any, domain_profile: Optional[Dict[str, Any]] = None) -> str:
    raw = domain_profile.get("domain_archetype") if isinstance(domain_profile, dict) else None
    if not raw:
        raw = _get(bible, "domain_archetype", None) or _get(bible, "commercial_domain", None)
    arch_str = str(_to_plain(raw) or "").strip().lower()
    if arch_str in _FALLBACK_DOMAIN_POST_PROFILES:
        return arch_str
    corpus = f"{_get(bible, 'project_title', '')} {_get(bible, 'logline', '')}".lower()
    if any(k in corpus for k in ("car", "auto", "vehicle", "robot", "ev ", "motor", "hypercar")):
        return "automotive_robotics"
    if any(k in corpus for k in ("food", "culinary", "kitchen", "coffee", "chef", "matcha", "pour")):
        return "culinary_asmr"
    if any(k in corpus for k in ("fashion", "luxury", "couture", "perfume", "watch", "silk")):
        return "luxury_fashion"
    if any(k in corpus for k in ("stunt", "parkour", "action", "sport", "sprint", "kinetic")):
        return "kinetic_action"
    if any(k in corpus for k in ("phone", "laptop", "chip", "hardware", "device", "tech", "silicon")):
        return "tech_hardware"
    return "architectural_sanctuary"


def _parse_iso_utc(iso_str: str) -> datetime:
    raw = str(iso_str or DEFAULT_SHOOT_WRAP_ISO).strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return datetime(2026, 6, 1, 18, 0, 0, tzinfo=timezone.utc)


def _format_iso_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def solve_cpm_dag(
    tasks: List[Dict[str, Any]],
    target_window_hours: Optional[float] = None,
) -> Tuple[List[Dict[str, Any]], float, List[str]]:
    """Solves a post-production Critical Path Method (CPM) dependency DAG.

    Validates finite positive ``duration_hours > 0.0``, rejects unknown/dangling predecessor IDs
    and cyclic graphs via Kahn's topological sort with ``ValueError``. Computes forward pass
    (``early_start_h``, ``early_finish_h``), exact makespan, backward pass (``late_start_h``,
    ``late_finish_h`` relative to makespan so critical tasks have ``slack_hours == 0.0``),
    ``is_critical``, and ordered ``critical_path_task_ids``.
    """
    if target_window_hours is not None:
        ok_tw, tw_val = _try_float(target_window_hours)
        if not ok_tw or tw_val <= 0.0:
            raise ValueError("target_window_hours must be a finite positive float")

    if not tasks:
        return ([], 0.0, [])

    normalized: List[Dict[str, Any]] = []
    by_id: Dict[str, Dict[str, Any]] = {}
    durations: Dict[str, float] = {}
    preds_map: Dict[str, List[str]] = {}
    succs_map: Dict[str, List[str]] = {}

    for raw_t in tasks:
        t_dict = raw_t.model_dump(mode="python") if hasattr(raw_t, "model_dump") else dict(raw_t)
        tid = str(t_dict.get("task_id") or "").strip()
        if not tid:
            raise ValueError("Every CPM task must define a non-empty task_id")
        if tid in by_id:
            raise ValueError(f"Duplicate task_id '{tid}' in post-production CPM DAG")

        ok_d, dur = _try_float(t_dict.get("duration_hours"))
        if not ok_d or dur <= 0.0:
            raise ValueError(
                f"Task '{tid}' has invalid duration_hours={t_dict.get('duration_hours')!r}; must be finite and > 0.0"
            )

        dur_norm = round(dur, 4)
        if dur_norm <= 0.0:
            dur_norm = dur
        t_dict["task_id"] = tid
        t_dict["duration_hours"] = dur_norm
        p_list = [str(p).strip() for p in list(t_dict.get("predecessor_ids") or []) if str(p).strip()]
        t_dict["predecessor_ids"] = p_list

        normalized.append(t_dict)
        by_id[tid] = t_dict
        durations[tid] = dur_norm
        preds_map[tid] = p_list
        succs_map[tid] = []

    in_degree: Dict[str, int] = {tid: 0 for tid in by_id}
    for tid, p_list in preds_map.items():
        seen_p: set = set()
        for pid in p_list:
            if pid not in by_id:
                raise ValueError(f"Task '{tid}' references unknown predecessor_id '{pid}'")
            if pid == tid:
                raise ValueError("Cyclic dependency detected in post-production CPM DAG")
            if pid not in seen_p:
                seen_p.add(pid)
                succs_map[pid].append(tid)
                in_degree[tid] += 1

    # Kahn's topological sort for exact cycle detection
    queue: deque = deque([t["task_id"] for t in normalized if in_degree[t["task_id"]] == 0])
    topo_order: List[str] = []
    while queue:
        curr = queue.popleft()
        topo_order.append(curr)
        for nxt in succs_map[curr]:
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                queue.append(nxt)

    if len(topo_order) != len(normalized):
        raise ValueError("Cyclic dependency detected in post-production CPM DAG")

    # Forward pass
    early_start: Dict[str, float] = {}
    early_finish: Dict[str, float] = {}
    for tid in topo_order:
        es = max((early_finish[p] for p in preds_map[tid]), default=0.0)
        ef = es + durations[tid]
        early_start[tid] = es
        early_finish[tid] = ef

    makespan = max(early_finish.values(), default=0.0)

    # Backward pass anchored to makespan (guarantees critical path slack == 0.0)
    late_start: Dict[str, float] = {}
    late_finish: Dict[str, float] = {}
    for tid in reversed(topo_order):
        lf = min((late_start[s] for s in succs_map[tid]), default=makespan)
        ls = lf - durations[tid]
        late_finish[tid] = lf
        late_start[tid] = ls

    critical_ids: List[str] = []
    for tid in topo_order:
        slack_raw = max(0.0, late_start[tid] - early_start[tid])
        is_crit = slack_raw <= 1e-6
        if is_crit:
            critical_ids.append(tid)
        node = by_id[tid]
        node["early_start_h"] = round(early_start[tid], 4)
        node["early_finish_h"] = round(early_finish[tid], 4)
        node["late_start_h"] = round(late_start[tid], 4)
        node["late_finish_h"] = round(late_finish[tid], 4)
        if is_crit:
            node["slack_hours"] = 0.0
        else:
            slack_r4 = round(slack_raw, 4)
            node["slack_hours"] = slack_r4 if slack_r4 > 0.0 else round(slack_raw, 6)
        node["is_critical"] = is_crit

    return (normalized, round(makespan, 4), critical_ids)


def compute_suite_rush_surcharge_usd(tasks: List[Any]) -> float:
    """Computes total overtime/rush surcharge in USD across finishing tasks (multiplier > 1.0)."""
    total_surcharge = 0.0
    for t in tasks or []:
        ok_d, dur = _try_float(_get(t, "duration_hours", 0.0))
        ok_r, rate = _try_float(_get(t, "suite_rate_usd_per_hr", 0.0))
        ok_m, mult = _try_float(_get(t, "rush_multiplier", 1.0))
        if not (ok_d and ok_r and ok_m):
            continue
        if dur <= 0.0 or rate <= 0.0 or mult <= 1.0:
            continue
        total_surcharge += dur * rate * (mult - 1.0)
    return round(total_surcharge, 2)


def format_post_schedule_token(
    spec_or_manifest: Any,
    bible: Optional[MasterProductionBible] = None,
) -> str:
    """Formats the machine-parseable ``[POST_CPM: ...]`` telemetry token (PM-FEAT-064)."""
    if isinstance(spec_or_manifest, MasterPostScheduleCpmManifest):
        if spec_or_manifest.post_schedule_token:
            return spec_or_manifest.post_schedule_token
        st_val = (
            spec_or_manifest.schedule_status.value
            if hasattr(spec_or_manifest.schedule_status, "value")
            else str(spec_or_manifest.schedule_status)
        )
        buf_sign = "+" if float(spec_or_manifest.air_date_buffer_hours) >= 0.0 else ""
        return (
            f"[POST_CPM: MAKESPAN={float(spec_or_manifest.total_makespan_hours):.1f}h | "
            f"WINDOW={float(spec_or_manifest.target_window_hours):.1f}h | "
            f"BUFFER={buf_sign}{float(spec_or_manifest.air_date_buffer_hours):.1f}h | "
            f"CRIT={int(spec_or_manifest.critical_path_count)} | "
            f"SUITE=${float(spec_or_manifest.total_suite_cost_usd):.0f} | {st_val}]"
        )

    if isinstance(spec_or_manifest, ScenePostFinishingSpec):
        if spec_or_manifest.post_schedule_token:
            return spec_or_manifest.post_schedule_token
        master_st = PostScheduleStatusEnum.ON_SCHEDULE.value
        if bible is not None:
            m_post = _get(bible, "master_post_schedule_cpm", None)
            if m_post is not None:
                raw_st = _get(m_post, "schedule_status", master_st)
                master_st = raw_st.value if hasattr(raw_st, "value") else str(raw_st)
        rush_flag = "YES" if spec_or_manifest.rush_shift_required else "NO"
        return (
            f"[POST_CPM: SC{int(spec_or_manifest.scene_number):02d} | "
            f"TOT={float(spec_or_manifest.total_scene_post_hours):.1f}h | "
            f"BOTTLENECK={spec_or_manifest.critical_bottleneck_dept} | "
            f"RUSH={rush_flag} | {master_st}]"
        )

    if isinstance(spec_or_manifest, MasterProductionBible):
        existing = _get(spec_or_manifest, "master_post_schedule_cpm", None)
        manifest = (
            existing
            if isinstance(existing, MasterPostScheduleCpmManifest)
            else compile_post_schedule_manifest(spec_or_manifest)
        )
        return format_post_schedule_token(manifest)

    sc_spec = _get(spec_or_manifest, "post_finishing_spec", None) or _get(
        spec_or_manifest, "post_schedule_spec", None
    )
    if isinstance(sc_spec, ScenePostFinishingSpec):
        return format_post_schedule_token(sc_spec, bible=bible)

    sc_idx = int(_get(spec_or_manifest, "scene_index", None) or _get(spec_or_manifest, "scene_number", 1) or 1)
    if bible is not None:
        existing = _get(bible, "master_post_schedule_cpm", None)
        manifest = (
            existing
            if isinstance(existing, MasterPostScheduleCpmManifest)
            else compile_post_schedule_manifest(bible)
        )
        matched = next((s for s in manifest.scene_specs if int(s.scene_number) == sc_idx), None)
        if matched is not None:
            return format_post_schedule_token(matched, bible=bible)

    return "[POST_CPM: MAKESPAN=92.0h | WINDOW=156.0h | BUFFER=+64.0h | CRIT=9 | SUITE=$14200 | on_schedule]"


def _extract_aicp_post_budget(bible: Any, fallback_usd: float) -> float:
    bid = _get(bible, "master_aicp_bid", None) or _get(bible, "aicp_bid", None)
    if bid is not None:
        ts = _get(bid, "top_sheet", None)
        ok_p, post_usd = _try_float(_get(ts, "post_production_costs_usd", 0.0))
        if ok_p and post_usd > 0.0:
            return round(post_usd, 2)
        sec_totals = _get(ts, "section_totals", None)
        if isinstance(sec_totals, dict):
            jkl = sum(
                _try_float(sec_totals.get(code, 0.0))[1]
                for code in ("J", "K", "L")
            )
            if jkl > 0.0:
                return round(jkl, 2)
    return round(max(1000.0, fallback_usd), 2)


def compile_post_schedule_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterPostScheduleCpmManifest:
    """Compiles ``MasterPostScheduleCpmManifest`` with exact 12-node CPM schedule & AICP budget QA."""
    arch = _resolve_domain_key(bible, domain_profile)
    base_prof = dict(_FALLBACK_DOMAIN_POST_PROFILES[arch])
    override = dict(domain_profile or {})
    merged = {**base_prof, **override}
    dur_overrides = dict(override.get("task_duration_overrides") or {})

    title = str(_get(bible, "project_title", "Omni Production") or "Omni Production")
    mode_obj = _get(bible, "storytelling_mode", StorytellingMode.MODE_A_PARALLEL_CUT)
    mode_val = mode_obj.value if hasattr(mode_obj, "value") else str(mode_obj)
    is_mode_b = (
        mode_obj == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        or str(mode_val).lower() == StorytellingMode.MODE_B_CONTINUOUS_CHAIN.value
    )

    scenes = list(_get(bible, "scenes", None) or [])
    attach_scenes = bool(scenes)
    if not scenes:
        scenes = [
            ScenePromptSpec(
                scene_index=1,
                timestamp_range="00:00 - 00:08",
                scene_title="Primary Finishing Sequence",
                omni_prose_prompt=f"{title} post-production editorial and finishing sequence.",
            )
        ]
    n_scenes = len(scenes)

    # Pull upstream subsystem drivers
    vfx_turnover = _get(bible, "master_vfx_turnover", None)
    audio_turnover = _get(bible, "master_audio_turnover", None)
    dco_matrix = _get(bible, "master_dco_matrix", None)
    editorial_conform = _get(bible, "master_editorial_conform", None)

    vfx_mandays_raw = _try_float(_get(vfx_turnover, "total_mandays", 0.0))[1] if vfx_turnover is not None else 0.0
    bwf_clips_raw = int(_try_float(_get(audio_turnover, "total_bwf_clips", 0))[1]) if audio_turnover is not None else 0
    dco_units_raw = int(_try_float(_get(dco_matrix, "unique_render_units", 0))[1]) if dco_matrix is not None else 0
    conform_channels_raw = len(list(_get(editorial_conform, "trafficking_channels", None) or [])) if editorial_conform is not None else 0

    domain_concurrency = max(
        1,
        int(_safe_float(merged.get("domain_concurrency"), float(base_prof["domain_concurrency"]), min_val=1.0)),
    )

    # Derive realistic branch durations (hours) with strict finite-float guards
    base_vfx_h = _safe_float(merged.get("base_vfx_hours"), float(base_prof["base_vfx_hours"]), min_val=0.01)
    if vfx_mandays_raw > 0.0:
        vfx_effort_h = max(12.0, min(72.0, vfx_mandays_raw * 6.0))
    else:
        vfx_effort_h = base_vfx_h

    mode_a_vfx_h = max(8.0, min(42.0, vfx_effort_h / max(1, domain_concurrency)))
    if is_mode_b:
        # Mode B serializes continuous-chain VFX (concurrency=1) with +15% seamless continuity overhead,
        # ensuring Mode B VFX is never shorter than Mode A even when domain_concurrency == 1.
        serialized_vfx_h = min(48.0, vfx_effort_h * 1.15)
        vfx_branch_h = round(max(14.0, mode_a_vfx_h * 1.15, serialized_vfx_h), 2)
    else:
        vfx_branch_h = round(mode_a_vfx_h, 2)

    base_color_h = _safe_float(merged.get("base_color_hours"), float(base_prof["base_color_hours"]), min_val=0.01)
    color_branch_h = round(base_color_h * (1.25 if is_mode_b else 1.0), 2)

    base_audio_h = _safe_float(merged.get("base_audio_hours"), float(base_prof["base_audio_hours"]), min_val=0.01)
    audio_branch_h = round(min(24.0, base_audio_h + (0.25 * min(24, bwf_clips_raw))), 2)

    base_gfx_h = _safe_float(merged.get("base_gfx_hours"), float(base_prof["base_gfx_hours"]), min_val=0.01)
    gfx_branch_h = round(min(22.0, base_gfx_h + (0.4 * min(16, dco_units_raw))), 2)

    online_qc_h = round(6.0 + min(4.0, 0.5 * max(0, conform_channels_raw)), 2)

    target_window_h = _safe_float(
        merged.get("target_window_hours"),
        float(base_prof["target_window_hours"]),
        min_val=0.01,
    )
    if is_mode_b and "target_window_hours" not in override:
        target_window_h = max(target_window_h, 168.0)

    aicp_fallback_usd = _safe_float(
        merged.get("aicp_post_budget_fallback_usd"),
        float(base_prof["aicp_post_budget_fallback_usd"]),
        min_val=0.0,
    )
    if "aicp_post_budget_usd" in override:
        ok_b, aicp_budget = _try_float(override.get("aicp_post_budget_usd"))
        aicp_post_budget_usd = round(max(0.0, aicp_budget), 2) if ok_b else 0.0
    else:
        aicp_post_budget_usd = _extract_aicp_post_budget(bible, aicp_fallback_usd)

    suite_rates = dict(base_prof["suite_rates"])
    if isinstance(override.get("suite_rates"), dict):
        for k, v in override["suite_rates"].items():
            ok_rv, rv_f = _try_float(v)
            if ok_rv and rv_f >= 0.0:
                if isinstance(k, PostSuiteTypeEnum):
                    suite_rates[k] = rv_f
                else:
                    try:
                        suite_rates[PostSuiteTypeEnum(str(k).strip().lower())] = rv_f
                    except ValueError:
                        pass

    ok_rm, global_rush = _try_float(override.get("rush_multiplier", 1.0))
    rush_mult = max(1.0, global_rush) if ok_rm else 1.0

    raw_task_defs: List[Dict[str, Any]] = [
        {
            "task_id": "T01_INGEST",
            "stage": PostMilestoneStageEnum.INGEST_DAILIES,
            "title": "Dailies Ingest, ASC-MHL Checksum & Proxy Sync",
            "suite_type": PostSuiteTypeEnum.OFFLINE_EDIT_BAY,
            "owner_role": "Assistant Editor / DIT",
            "duration_hours": 4.0,
            "predecessor_ids": [],
            "linked_subsystem": "master_script_supervisor",
        },
        {
            "task_id": "T02_OFFLINE",
            "stage": PostMilestoneStageEnum.OFFLINE_ASSEMBLY,
            "title": "Offline Editorial Assembly & Rhythm Pass",
            "suite_type": PostSuiteTypeEnum.OFFLINE_EDIT_BAY,
            "owner_role": "Lead Commercial Editor",
            "duration_hours": 10.0,
            "predecessor_ids": ["T01_INGEST"],
            "linked_subsystem": "master_otio_coherence",
        },
        {
            "task_id": "T03_DIR_CUT",
            "stage": PostMilestoneStageEnum.DIRECTOR_CUT,
            "title": "Director's Cut Refinement & Storyboard Beat Lock",
            "suite_type": PostSuiteTypeEnum.OFFLINE_EDIT_BAY,
            "owner_role": "Director / Editor",
            "duration_hours": 8.0,
            "predecessor_ids": ["T02_OFFLINE"],
            "linked_subsystem": "master_storyboard_layers",
        },
        {
            "task_id": "T04_CLIENT_CUT",
            "stage": PostMilestoneStageEnum.AGENCY_CLIENT_CUT,
            "title": "Agency & Brand Client Review Cut Consolidation",
            "suite_type": PostSuiteTypeEnum.OFFLINE_EDIT_BAY,
            "owner_role": "Executive Producer / Agency Producer",
            "duration_hours": 8.0,
            "predecessor_ids": ["T03_DIR_CUT"],
            "linked_subsystem": "master_client_review",
        },
        {
            "task_id": "T05_PIC_LOCK",
            "stage": PostMilestoneStageEnum.PICTURE_LOCK,
            "title": "Picture Lock Turnover (EDL/FCPXML/AAF/VFX Pulls)",
            "suite_type": PostSuiteTypeEnum.OFFLINE_EDIT_BAY,
            "owner_role": "Post Producer",
            "duration_hours": 4.0,
            "predecessor_ids": ["T04_CLIENT_CUT"],
            "linked_subsystem": "master_editorial_conform",
        },
        {
            "task_id": "T06_VFX",
            "stage": PostMilestoneStageEnum.VFX_FINAL_DELIVERY,
            "title": "VFX Compositing, Cleanplates & Final Shot Delivery",
            "suite_type": PostSuiteTypeEnum.VFX_FARM_COMP,
            "owner_role": "VFX Supervisor",
            "duration_hours": vfx_branch_h,
            "predecessor_ids": ["T05_PIC_LOCK"],
            "linked_subsystem": "master_vfx_turnover",
        },
        {
            "task_id": "T07_COLOR",
            "stage": PostMilestoneStageEnum.COLOR_HDR_GRADE,
            "title": "ACES / HDR10 & Rec.709 Master Color Grade",
            "suite_type": PostSuiteTypeEnum.COLOR_HDR_SUITE,
            "owner_role": "Senior Finishing Colorist",
            "duration_hours": color_branch_h,
            "predecessor_ids": ["T05_PIC_LOCK"],
            "linked_subsystem": "master_color_scopes",
        },
        {
            "task_id": "T08_AUDIO",
            "stage": PostMilestoneStageEnum.SOUND_MIX_MNE,
            "title": "Dolby Atmos / EBU R128 Sound Mix & M&E Stems",
            "suite_type": PostSuiteTypeEnum.ATMOS_MIX_STAGE,
            "owner_role": "Re-Recording Mixer",
            "duration_hours": audio_branch_h,
            "predecessor_ids": ["T05_PIC_LOCK"],
            "linked_subsystem": "master_audio_turnover",
        },
        {
            "task_id": "T09_GFX_DCO",
            "stage": PostMilestoneStageEnum.GRAPHICS_DCO_VERSIONING,
            "title": "Motion Graphics Supers, Endcards & DCO Cutdowns",
            "suite_type": PostSuiteTypeEnum.VFX_FARM_COMP,
            "owner_role": "Motion Graphics Lead",
            "duration_hours": gfx_branch_h,
            "predecessor_ids": ["T05_PIC_LOCK"],
            "linked_subsystem": "master_dco_matrix",
        },
        {
            "task_id": "T10_ONLINE_QC",
            "stage": PostMilestoneStageEnum.ONLINE_CONFORM_QC,
            "title": "Online Flame Conform, Harding PSE & Broadcast QC",
            "suite_type": PostSuiteTypeEnum.ONLINE_CONFORM_QC,
            "owner_role": "Online Finishing Artist",
            "duration_hours": online_qc_h,
            "predecessor_ids": ["T06_VFX", "T07_COLOR", "T08_AUDIO", "T09_GFX_DCO"],
            "linked_subsystem": "master_broadcast_qc",
        },
        {
            "task_id": "T11_CLEARCAST",
            "stage": PostMilestoneStageEnum.CLEARCAST_LEGAL_APPROVAL,
            "title": "Clearcast / Network Legal & Claims Approval Gate",
            "suite_type": PostSuiteTypeEnum.LEGAL_CLEARCAST_GATE,
            "owner_role": "Business Affairs / Legal Counsel",
            "duration_hours": 8.0,
            "predecessor_ids": ["T10_ONLINE_QC"],
            "linked_subsystem": "master_rights_claims",
        },
        {
            "task_id": "T12_TRAFFICKING",
            "stage": PostMilestoneStageEnum.MASTER_TRAFFICKING_AIRDATE,
            "title": "Ad-ID Slate, IMF/ProRes Mastering & Broadcaster Trafficking",
            "suite_type": PostSuiteTypeEnum.TRAFFICKING_MASTERING,
            "owner_role": "Delivery & Trafficking Coordinator",
            "duration_hours": 4.0,
            "predecessor_ids": ["T11_CLEARCAST"],
            "linked_subsystem": "master_imf_dcp",
        },
    ]

    # Apply explicit duration overrides if passed in domain_profile
    if "vfx_duration_hours" in override:
        ok_vd, vd_f = _try_float(override["vfx_duration_hours"])
        if ok_vd and vd_f > 0.0:
            dur_overrides["T06_VFX"] = vd_f
    for tdef in raw_task_defs:
        tid = tdef["task_id"]
        if tid in dur_overrides:
            ok_ov, ov_f = _try_float(dur_overrides[tid])
            if ok_ov and ov_f > 0.0:
                ov_r = round(ov_f, 4)
                tdef["duration_hours"] = ov_r if ov_r > 0.0 else ov_f
        st = tdef["suite_type"]
        rate = float(suite_rates.get(st, 100.0))
        tdef["suite_rate_usd_per_hr"] = round(rate, 2)
        tdef["rush_multiplier"] = round(rush_mult, 3)
        tdef["estimated_suite_cost_usd"] = round(tdef["duration_hours"] * rate * rush_mult, 2)

    solved_dicts, makespan_h, critical_ids = solve_cpm_dag(raw_task_defs, target_window_hours=target_window_h)

    tasks: List[PostTaskNodeSpec] = [PostTaskNodeSpec(**d) for d in solved_dicts]
    total_suite_cost = round(sum(t.estimated_suite_cost_usd for t in tasks), 2)
    rush_surcharge = compute_suite_rush_surcharge_usd(tasks)

    air_date_buffer_h = round(target_window_h - makespan_h, 2)
    within_budget = total_suite_cost <= aicp_post_budget_usd + 1e-6

    compliance_notes: List[str] = []
    if air_date_buffer_h < 0.0:
        schedule_status = PostScheduleStatusEnum.AIR_DATE_SLIP_HOLD
        compliance_notes.append(
            f"HOLD: Post makespan {makespan_h:.1f}h exceeds target air-date window {target_window_h:.1f}h by {abs(air_date_buffer_h):.1f}h."
        )
    elif air_date_buffer_h < MIN_SAFE_BUFFER_HOURS:
        schedule_status = PostScheduleStatusEnum.TIGHT_FLOAT_WARN
        compliance_notes.append(
            f"WARN: Air-date buffer {air_date_buffer_h:.1f}h is below {MIN_SAFE_BUFFER_HOURS:.0f}h commercial safety cushion."
        )
    else:
        schedule_status = PostScheduleStatusEnum.ON_SCHEDULE

    if not within_budget:
        schedule_status = PostScheduleStatusEnum.AIR_DATE_SLIP_HOLD
        compliance_notes.append(
            f"HOLD: Finishing suite cost ${total_suite_cost:,.2f} exceeds AICP post budget ${aicp_post_budget_usd:,.2f}."
        )

    all_milestones_cleared = (schedule_status == PostScheduleStatusEnum.ON_SCHEDULE) and within_budget
    if not compliance_notes:
        compliance_notes.append(
            f"All 12 post-production milestones cleared on schedule (makespan={makespan_h:.1f}h, "
            f"buffer=+{air_date_buffer_h:.1f}h, suite cost=${total_suite_cost:,.2f} <= AICP ${aicp_post_budget_usd:,.2f})."
        )

    # Synthesize per-scene finishing allocations
    task_by_id = {t.task_id: t for t in tasks}
    vfx_h_tot = float(task_by_id["T06_VFX"].duration_hours)
    color_h_tot = float(task_by_id["T07_COLOR"].duration_hours)
    audio_h_tot = float(task_by_id["T08_AUDIO"].duration_hours)
    gfx_h_tot = float(task_by_id["T09_GFX_DCO"].duration_hours)

    scene_specs: List[ScenePostFinishingSpec] = []
    for idx, sc in enumerate(scenes, start=1):
        sc_num = int(_get(sc, "scene_index", idx) or idx)
        sc_vfx = round(vfx_h_tot / max(1, n_scenes), 2)
        sc_col = round(color_h_tot / max(1, n_scenes), 2)
        sc_aud = round(audio_h_tot / max(1, n_scenes), 2)
        sc_gfx = round(gfx_h_tot / max(1, n_scenes), 2)
        sc_tot = round(sc_vfx + sc_col + sc_aud + sc_gfx, 2)
        dept_hours = {
            PostSuiteTypeEnum.VFX_FARM_COMP.value: sc_vfx,
            PostSuiteTypeEnum.COLOR_HDR_SUITE.value: sc_col,
            PostSuiteTypeEnum.ATMOS_MIX_STAGE.value: sc_aud,
            "graphics_dco_versioning": sc_gfx,
        }
        bottleneck_dept = max(dept_hours.items(), key=lambda kv: kv[1])[0]
        rush_req = (rush_mult > 1.0) or (schedule_status != PostScheduleStatusEnum.ON_SCHEDULE)

        sc_spec = ScenePostFinishingSpec(
            scene_number=sc_num,
            vfx_finishing_hours=sc_vfx,
            color_grade_hours=sc_col,
            audio_mix_hours=sc_aud,
            graphics_dco_hours=sc_gfx,
            total_scene_post_hours=sc_tot,
            critical_bottleneck_dept=bottleneck_dept,
            rush_shift_required=rush_req,
            post_schedule_token="",
        )
        sc_spec.post_schedule_token = (
            f"[POST_CPM: SC{sc_num:02d} | TOT={sc_tot:.1f}h | BOTTLENECK={bottleneck_dept} | "
            f"RUSH={'YES' if rush_req else 'NO'} | {schedule_status.value}]"
        )
        scene_specs.append(sc_spec)
        if attach_scenes and isinstance(sc, ScenePromptSpec):
            sc.post_finishing_spec = sc_spec

    wrap_dt = _parse_iso_utc(str(override.get("shoot_wrap_iso") or DEFAULT_SHOOT_WRAP_ISO))
    air_dt = wrap_dt + timedelta(hours=target_window_h)

    manifest = MasterPostScheduleCpmManifest(
        project_title=title,
        domain_archetype=arch,
        storytelling_mode=mode_val,
        shoot_wrap_iso=_format_iso_utc(wrap_dt),
        target_air_date_iso=_format_iso_utc(air_dt),
        target_window_hours=round(target_window_h, 2),
        total_makespan_hours=makespan_h,
        air_date_buffer_hours=air_date_buffer_h,
        critical_path_task_ids=critical_ids,
        critical_path_count=len(critical_ids),
        total_suite_cost_usd=total_suite_cost,
        rush_overtime_surcharge_usd=rush_surcharge,
        aicp_post_budget_usd=aicp_post_budget_usd,
        within_aicp_post_budget=within_budget,
        schedule_status=schedule_status,
        all_milestones_cleared=all_milestones_cleared,
        tasks=tasks,
        scene_specs=scene_specs,
        post_schedule_token="",
        compliance_notes=compliance_notes,
    )
    manifest.post_schedule_token = format_post_schedule_token(manifest)
    return manifest


synthesize_post_schedule_manifest = compile_post_schedule_manifest


def _resolve_manifest(
    manifest_or_bible: Union[MasterPostScheduleCpmManifest, MasterProductionBible],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterPostScheduleCpmManifest:
    if isinstance(manifest_or_bible, MasterPostScheduleCpmManifest):
        return manifest_or_bible
    existing = _get(manifest_or_bible, "master_post_schedule_cpm", None)
    if isinstance(existing, MasterPostScheduleCpmManifest) and existing.tasks:
        return existing
    return compile_post_schedule_manifest(manifest_or_bible, domain_profile=domain_profile)


def export_post_schedule_json(
    manifest: Union[MasterPostScheduleCpmManifest, MasterProductionBible],
    output_dir: Union[str, Path],
) -> Path:
    """Exports ``MasterPostScheduleCpmManifest`` to strict finite JSON (``allow_nan=False``)."""
    resolved = _resolve_manifest(manifest)
    target = _resolve_out_file(output_dir, "post_schedule_manifest.json")
    payload = json.dumps(resolved.model_dump(mode="json"), indent=2, allow_nan=False)
    target.write_text(payload, encoding="utf-8")
    return target


def export_post_critical_path_csv(
    manifest: Union[MasterPostScheduleCpmManifest, MasterProductionBible],
    output_dir: Union[str, Path],
) -> Path:
    """Exports the 12-milestone CPM Gantt schedule & suite costs to ``post_critical_path_gantt.csv``."""
    resolved = _resolve_manifest(manifest)
    target = _resolve_out_file(output_dir, "post_critical_path_gantt.csv")
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "task_id",
        "stage",
        "title",
        "suite_type",
        "owner_role",
        "duration_hours",
        "predecessor_ids",
        "early_start_h",
        "early_finish_h",
        "late_start_h",
        "late_finish_h",
        "slack_hours",
        "is_critical",
        "suite_rate_usd_per_hr",
        "rush_multiplier",
        "estimated_suite_cost_usd",
        "linked_subsystem",
    ])
    for task in resolved.tasks:
        stage_val = task.stage.value if hasattr(task.stage, "value") else str(task.stage)
        suite_val = task.suite_type.value if hasattr(task.suite_type, "value") else str(task.suite_type)
        writer.writerow([
            _safe_csv_cell(task.task_id),
            _safe_csv_cell(stage_val),
            _safe_csv_cell(task.title),
            _safe_csv_cell(suite_val),
            _safe_csv_cell(task.owner_role),
            f"{float(task.duration_hours):.2f}",
            _safe_csv_cell(";".join(task.predecessor_ids)),
            f"{float(task.early_start_h):.2f}",
            f"{float(task.early_finish_h):.2f}",
            f"{float(task.late_start_h):.2f}",
            f"{float(task.late_finish_h):.2f}",
            f"{float(task.slack_hours):.2f}",
            str(bool(task.is_critical)),
            f"{float(task.suite_rate_usd_per_hr):.2f}",
            f"{float(task.rush_multiplier):.2f}",
            f"{float(task.estimated_suite_cost_usd):.2f}",
            _safe_csv_cell(task.linked_subsystem),
        ])
    target.write_text(buf.getvalue(), encoding="utf-8")
    return target


def export_finishing_suite_bookings_ics(
    manifest: Union[MasterPostScheduleCpmManifest, MasterProductionBible],
    output_dir: Union[str, Path],
) -> Path:
    """Exports RFC 5545 iCalendar finishing suite bookings with CRLF line endings & injection hardening."""
    resolved = _resolve_manifest(manifest)
    target = _resolve_out_file(output_dir, "finishing_suite_bookings.ics")
    base_dt = _parse_iso_utc(resolved.shoot_wrap_iso)
    stamp_str = base_dt.strftime("%Y%m%dT%H%M%SZ")

    lines: List[str] = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//OmniMovieDirector//PostScheduleCPM//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_escape_ics_text(resolved.project_title + ' Post Finishing Schedule')}",
    ]

    for task in resolved.tasks:
        start_offset_s = int(round(max(0.0, float(task.early_start_h)) * 3600.0))
        dur_seconds = max(1, int(round(max(0.0, float(task.duration_hours)) * 3600.0)))
        end_offset_s = max(
            start_offset_s + dur_seconds,
            int(round(max(0.0, float(task.early_finish_h)) * 3600.0)),
        )
        start_dt = base_dt + timedelta(seconds=start_offset_s)
        end_dt = base_dt + timedelta(seconds=end_offset_s)
        suite_val = task.suite_type.value if hasattr(task.suite_type, "value") else str(task.suite_type)
        stage_val = task.stage.value if hasattr(task.stage, "value") else str(task.stage)
        crit_label = "[CRITICAL] " if task.is_critical else ""

        uid_local = f"{task.task_id}-{resolved.project_title[:24]}".replace("@", "-")
        uid = _sanitize_ics_uid(uid_local, domain="omnidirector.local")
        summary = _escape_ics_text(f"{crit_label}{task.task_id}: {task.title} ({suite_val})")
        description = _escape_ics_text(
            f"Project: {resolved.project_title} | Stage: {stage_val} | Owner: {task.owner_role} | "
            f"Duration: {float(task.duration_hours):.1f}h | Slack: {float(task.slack_hours):.1f}h | "
            f"Suite Cost: ${float(task.estimated_suite_cost_usd):.2f}"
        )

        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTAMP:{stamp_str}",
            f"DTSTART:{start_dt.strftime('%Y%m%dT%H%M%SZ')}",
            f"DTEND:{end_dt.strftime('%Y%m%dT%H%M%SZ')}",
            f"SUMMARY:{summary}",
            f"DESCRIPTION:{description}",
            f"LOCATION:{_escape_ics_text(suite_val)}",
            "STATUS:CONFIRMED",
            "END:VEVENT",
        ])

    lines.append("END:VCALENDAR")
    folded_lines = [_fold_ics_line(ln, max_octets=75) for ln in lines]
    content = "\r\n".join(folded_lines) + "\r\n"
    target.write_bytes(content.encode("utf-8"))
    return target


def export_post_production_calendar_md(
    manifest: Union[MasterPostScheduleCpmManifest, MasterProductionBible],
    output_dir: Union[str, Path],
) -> Path:
    """Exports Markdown post-production critical-path calendar to ``post_production_calendar.md``."""
    resolved = _resolve_manifest(manifest)
    target = _resolve_out_file(output_dir, "post_production_calendar.md")
    st_val = (
        resolved.schedule_status.value
        if hasattr(resolved.schedule_status, "value")
        else str(resolved.schedule_status)
    )
    lines = [
        f"# Post-Production CPM Finishing Calendar — {resolved.project_title}",
        "",
        f"- **Domain Archetype:** `{resolved.domain_archetype}`",
        f"- **Storytelling Mode:** `{resolved.storytelling_mode}`",
        f"- **Shoot Wrap (UTC):** `{resolved.shoot_wrap_iso}`",
        f"- **Target Air Date (UTC):** `{resolved.target_air_date_iso}`",
        f"- **Target Window:** {resolved.target_window_hours:.1f}h",
        f"- **CPM Makespan:** {resolved.total_makespan_hours:.1f}h",
        f"- **Air-Date Buffer:** {resolved.air_date_buffer_hours:+.1f}h",
        f"- **Critical Path Tasks ({resolved.critical_path_count}):** `{', '.join(resolved.critical_path_task_ids)}`",
        f"- **Total Suite Cost:** ${resolved.total_suite_cost_usd:,.2f} (Rush Surcharge: ${resolved.rush_overtime_surcharge_usd:,.2f})",
        f"- **AICP Post Budget Ceiling:** ${resolved.aicp_post_budget_usd:,.2f} (`within_aicp_post_budget={resolved.within_aicp_post_budget}`)",
        f"- **Schedule Status:** `{st_val}`",
        f"- **Telemetry Token:** `{resolved.post_schedule_token}`",
        "",
        "## 12-Milestone CPM Finishing DAG",
        "",
        "| Task | Stage | Suite | Dur (h) | ES -> EF | LS -> LF | Slack (h) | Critical | Cost (USD) |",
        "|---|---|---|---:|---:|---:|---:|:---:|---:|",
    ]
    for task in resolved.tasks:
        stage_val = task.stage.value if hasattr(task.stage, "value") else str(task.stage)
        suite_val = task.suite_type.value if hasattr(task.suite_type, "value") else str(task.suite_type)
        lines.append(
            f"| `{task.task_id}` | `{stage_val}` | `{suite_val}` | {task.duration_hours:.1f} | "
            f"{task.early_start_h:.1f} -> {task.early_finish_h:.1f} | "
            f"{task.late_start_h:.1f} -> {task.late_finish_h:.1f} | {task.slack_hours:.1f} | "
            f"{'YES' if task.is_critical else 'NO'} | ${task.estimated_suite_cost_usd:,.2f} |"
        )
    if resolved.compliance_notes:
        lines.extend(["", "## Compliance Notes", ""])
        for note in resolved.compliance_notes:
            lines.append(f"- {note}")

    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def export_post_schedule_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterPostScheduleCpmManifest] = None,
) -> Dict[str, Path]:
    """Exports the complete PM-FEAT-064 post-production CPM schedule artifact bundle."""
    resolved = manifest if isinstance(manifest, MasterPostScheduleCpmManifest) else _resolve_manifest(bible, domain_profile)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    return {
        "post_schedule_manifest_json": export_post_schedule_json(resolved, out_dir),
        "post_critical_path_gantt_csv": export_post_critical_path_csv(resolved, out_dir),
        "finishing_suite_bookings_ics": export_finishing_suite_bookings_ics(resolved, out_dir),
        "post_production_calendar_md": export_post_production_calendar_md(resolved, out_dir),
    }
