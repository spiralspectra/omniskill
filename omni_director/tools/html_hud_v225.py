"""Modular v2.25.0 Dark-Room Cinema HUD Components (PM-FEAT-049 & PM-FEAT-050).

Provides Python 3.11+ builders for:
1. PM-FEAT-049: VFX Shot Turnover, Handle-Pull ALE & ShotGrid Vendor Bid (#v225VfxTurnoverModal, [!] hotkey)
2. PM-FEAT-050: Production Insurance COI/E&O, Guild Fringe & Wrap Cost Variance (#v225InsuranceWrapModal, [_] hotkey)
"""

from __future__ import annotations

import hashlib
import json
import re
from html import escape as html_escape
from typing import Any, Dict, List, Optional


def _escape_json_for_script(payload: Any) -> str:
    """Serializes JSON safely for embedding inside HTML <script> tags."""
    return re.sub(r"</(script)", r"<\/\1", json.dumps(payload), flags=re.IGNORECASE)


def _to_plain(obj: Any) -> Any:
    """Converts Pydantic models, enums, or nested objects into JSON-safe Python structures."""
    if obj is None:
        return None
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    if hasattr(obj, "value"):
        return obj.value
    if isinstance(obj, dict):
        return {str(k): _to_plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_to_plain(v) for v in obj]
    return obj


def _get_field(obj: Any, key: str, default: Any = None) -> Any:
    """Safely extracts a field from a dict or object attribute."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _sha256_hex(seed_text: str) -> str:
    return hashlib.sha256(seed_text.encode("utf-8")).hexdigest()


def _normalize_scene_list(bible: Any, scenes_payload: Any = None) -> List[Dict[str, Any]]:
    raw = scenes_payload if scenes_payload is not None else _get_field(bible, "scenes", [])
    plain = _to_plain(raw) or []
    if isinstance(plain, list) and plain:
        return [sc if isinstance(sc, dict) else {"scene_index": i + 1} for i, sc in enumerate(plain)]
    return [
        {"scene_index": 1, "scene_title": "Opening Establishing Plate", "duration_seconds": 6.0},
        {"scene_index": 2, "scene_title": "Hero Precision Coverage", "duration_seconds": 6.0},
    ]


def _frames_to_smpte(total_frames: int, fps: int = 24, base_hour: int = 1) -> str:
    safe_fps = max(1, int(fps))
    f_val = max(0, int(total_frames))
    ff = f_val % safe_fps
    total_sec = f_val // safe_fps
    ss = total_sec % 60
    mm = (total_sec // 60) % 60
    hh = base_hour + (total_sec // 3600)
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


def _lazy_compile_vfx_turnover(bible: Any) -> Dict[str, Any]:
    """Invokes backend PM-FEAT-049 VFX Turnover compiler if available."""
    try:
        from omni_director.tools.vfx_turnover import compile_vfx_turnover_manifest

        compiled = _to_plain(compile_vfx_turnover_manifest(bible))
        if isinstance(compiled, dict) and compiled.get("shot_specs"):
            return compiled
    except Exception:
        pass
    return {}


def _lazy_compile_insurance_wrap(bible: Any) -> Dict[str, Any]:
    """Invokes backend PM-FEAT-050 Insurance & Wrap compiler if available."""
    try:
        from omni_director.tools.insurance_wrap_actuals import compile_insurance_wrap_manifest

        compiled = _to_plain(compile_insurance_wrap_manifest(bible))
        if isinstance(compiled, dict) and (compiled.get("variance_lines") or compiled.get("coi_policies")):
            return compiled
    except Exception:
        pass
    return {}


def synthesize_v225_vfx_turnover_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_turnover: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-049 VFX Shot Turnover & Plate Pull state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    domain_key = str(
        _to_plain(_get_field(bible, "domain_archetype", "architectural_sanctuary"))
        or "architectural_sanctuary"
    ).lower()

    raw_existing = (
        existing_turnover
        or _get_field(bible, "master_vfx_turnover", None)
        or _get_field(bible, "vfx_turnover_manifest", None)
        or _get_field(bible, "vfx_turnover", None)
    )
    plain = _to_plain(raw_existing)
    if not isinstance(plain, dict) or not plain.get("shot_specs"):
        compiled = _lazy_compile_vfx_turnover(bible)
        if compiled:
            plain = compiled
        else:
            plain = {}

    if plain and plain.get("shot_specs"):
        result = dict(plain)
        result.setdefault("project_title", project_title)
        result.setdefault("domain_key", domain_key)
        result.setdefault("default_handles_frames", 8)
        result.setdefault("fps", 24)
        result["vfx_turnover_sha256"] = str(
            result.get("vfx_turnover_sha256")
            or _sha256_hex(f"vfx_turnover:{project_title}:{result.get('turnover_token', '')}")
        )
        return result

    scenes = _normalize_scene_list(bible, scenes_payload)
    tier_cycle = [
        ("COMP_CLEANUP", "Compositing", 1.5, "Edge grain match, wire removal & reflection cleanup"),
        ("SCREEN_INSERT_2D", "2D Paint / Planar", 2.0, "Mocha planar track, screen replacement & lens defocus"),
        ("PAINT_RIG_REMOVAL", "Roto / Paint", 1.5, "MoCo dolly track & C-stand rig paint-out"),
        ("CG_ASSET_INTEGRATION", "Lighting / LookDev", 3.5, "ACEScg IBL dome relight, Cryptomatte contact shadow"),
        ("FX_SIM_HERO", "FX / CFX", 4.5, "Particulate volumetric sim & optical motion-blur comp"),
    ]
    handles = 8
    fps = 24
    shot_specs: List[Dict[str, Any]] = []
    running_cut_frame = 0
    total_mandays = 0.0
    total_bid_usd = 0.0

    for idx, sc in enumerate(scenes):
        s_idx = int(sc.get("scene_index") or (idx + 1))
        s_title = str(sc.get("scene_title") or f"Scene {s_idx}")
        dur_sec = float(sc.get("duration_seconds") or 6.0)
        frame_len = max(48, int(round(dur_sec * fps)))
        tier_name, dept_name, base_md, task_desc = tier_cycle[idx % len(tier_cycle)]
        if "tech" in domain_key and idx % 2 == 1:
            tier_name, dept_name, base_md, task_desc = tier_cycle[1]
        elif "kinetic" in domain_key and idx % 2 == 1:
            tier_name, dept_name, base_md, task_desc = tier_cycle[3]

        cut_in = running_cut_frame
        cut_out = cut_in + frame_len
        running_cut_frame = cut_out
        pull_start = 1001
        pull_end = pull_start + frame_len + (handles * 2) - 1
        day_rate = 1200.0
        shot_cost = round(base_md * day_rate, 2)
        total_mandays = round(total_mandays + base_md, 2)
        total_bid_usd = round(total_bid_usd + shot_cost, 2)
        shot_id = f"OMN_SC{s_idx:02d}_010"
        req_lidar = tier_name in ("CG_ASSET_INTEGRATION", "FX_SIM_HERO")
        shot_specs.append(
            {
                "shot_id": shot_id,
                "scene_index": s_idx,
                "scene_title": s_title,
                "complexity_tier": tier_name,
                "task_summary": task_desc,
                "cut_in_frame": cut_in,
                "cut_out_frame": cut_out,
                "head_handle_frames": handles,
                "tail_handle_frames": handles,
                "pull_start_frame": pull_start,
                "pull_end_frame": pull_end,
                "source_tc_in": _frames_to_smpte(cut_in, fps=fps),
                "source_tc_out": _frames_to_smpte(cut_out, fps=fps),
                "source_tape_name": f"A00{((idx // 4) + 1)}C{s_idx:03d}",
                "working_colorspace": "ACEScg / AP1 16-bit Half EXR",
                "plate_resolution": "4096x2160",
                "requires_hdri_dome": True,
                "requires_macbeth_chart": True,
                "requires_cleanplate": True,
                "requires_lidar_scan": req_lidar,
                "requires_matchmove_chan": True,
                "estimated_mandays": base_md,
                "blended_day_rate_usd": day_rate,
                "estimated_shot_cost_usd": shot_cost,
                "vendor_department": dept_name,
                "delivery_milestone": "FINAL_EXR",
                "vfx_token": f"[VFX_TURNOVER: {shot_id} | {tier_name} | +{handles}f | ${shot_cost:,.0f}]",
            }
        )

    aicp_alloc = round(max(total_bid_usd * 1.18, 12000.0), 2)
    raw_aicp = _to_plain(_get_field(bible, "master_aicp_budget", None) or _get_field(bible, "aicp_budget", None))
    if isinstance(raw_aicp, dict):
        sec_k = ((raw_aicp.get("top_sheet") or {}).get("section_totals") or {}).get("K")
        if sec_k and float(sec_k) > 0:
            aicp_alloc = round(max(float(sec_k), total_bid_usd * 1.05), 2)

    delta_usd = round(total_bid_usd - aicp_alloc, 2)
    within_budget = total_bid_usd <= aicp_alloc
    return {
        "project_title": project_title,
        "manifest_version": "2.25.0",
        "domain_key": domain_key,
        "default_handles_frames": handles,
        "shot_specs": shot_specs,
        "total_vfx_shots": len(shot_specs),
        "total_mandays": total_mandays,
        "total_vendor_bid_usd": total_bid_usd,
        "aicp_vfx_allocation_usd": aicp_alloc,
        "bid_vs_aicp_delta_usd": delta_usd,
        "within_aicp_vfx_budget": within_budget,
        "missing_reference_plates_count": 0,
        "turnover_token": (
            f"[VFX_TURNOVER_MASTER: shots={len(shot_specs)} | md={total_mandays:.1f} | "
            f"bid=${total_bid_usd:,.0f}/${aicp_alloc:,.0f} | handles=+{handles}f]"
        ),
        "fps": fps,
        "vfx_turnover_sha256": _sha256_hex(f"vfx_turnover:{project_title}:{len(shot_specs)}:{total_bid_usd}"),
    }


def synthesize_v225_insurance_wrap_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_wrap: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-050 Insurance COI/E&O, Guild Fringe & Wrap Variance state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    domain_key = str(
        _to_plain(_get_field(bible, "domain_archetype", "architectural_sanctuary"))
        or "architectural_sanctuary"
    ).lower()

    raw_existing = (
        existing_wrap
        or _get_field(bible, "master_insurance_wrap", None)
        or _get_field(bible, "insurance_wrap_manifest", None)
        or _get_field(bible, "insurance_wrap", None)
    )
    plain = _to_plain(raw_existing)
    if not isinstance(plain, dict) or not (plain.get("variance_lines") or plain.get("coi_policies")):
        compiled = _lazy_compile_insurance_wrap(bible)
        if compiled:
            plain = compiled
        else:
            plain = {}

    if plain and (plain.get("variance_lines") or plain.get("coi_policies")):
        result = dict(plain)
        result.setdefault("project_title", project_title)
        result.setdefault("domain_key", domain_key)
        result.setdefault("contingency_buffer_pct", 10.0)
        result.setdefault("fps", 24)
        result["insurance_wrap_sha256"] = str(
            result.get("insurance_wrap_sha256")
            or _sha256_hex(f"insurance_wrap:{project_title}:{result.get('wrap_compliance_token', '')}")
        )
        return result

    scenes = _normalize_scene_list(bible, scenes_payload)
    scene_cnt = max(1, len(scenes))
    has_drone = bool(_get_field(bible, "master_drone_flight", None)) or "kinetic" in domain_key or "auto" in domain_key
    has_stunt = "kinetic" in domain_key

    coi_policies: List[Dict[str, Any]] = [
        {
            "policy_type": "GENERAL_LIABILITY",
            "required_limit_usd": 2000000.0,
            "premium_estimate_usd": 1450.0,
            "additional_insured_entity": "Agency & Location Owner",
            "linked_risk_source": "Base Stage & Set Operations",
            "endorsement_cleared": True,
            "blocking_reason": "",
        },
        {
            "policy_type": "EQUIPMENT_FLOATER",
            "required_limit_usd": 750000.0,
            "premium_estimate_usd": 980.0,
            "additional_insured_entity": "Camera & MoCo Rental House",
            "linked_risk_source": "ARRI / Bolt CineBot Package",
            "endorsement_cleared": True,
            "blocking_reason": "",
        },
        {
            "policy_type": "ERRORS_AND_OMISSIONS_EO",
            "required_limit_usd": 3000000.0,
            "premium_estimate_usd": 1650.0,
            "additional_insured_entity": "Brand Advertiser & Broadcast Clearcast",
            "linked_risk_source": "Claims Substantiation & Music/Talent Clearance",
            "endorsement_cleared": True,
            "blocking_reason": "",
        },
    ]
    if has_drone:
        coi_policies.append(
            {
                "policy_type": "AVIATION_DRONE_UAV",
                "required_limit_usd": 5000000.0,
                "premium_estimate_usd": 1150.0,
                "additional_insured_entity": "FAA Part 107 Flight Operations & Venue",
                "linked_risk_source": "FPV / Heavy-Lift Cinema Drone",
                "endorsement_cleared": True,
                "blocking_reason": "",
            }
        )
    if has_stunt:
        coi_policies.append(
            {
                "policy_type": "STUNT_PYRO_ENDORSEMENT",
                "required_limit_usd": 5000000.0,
                "premium_estimate_usd": 1350.0,
                "additional_insured_entity": "Stunt Coordinator & Stage Fire Marshal",
                "linked_risk_source": "High-Kinetic Choreography",
                "endorsement_cleared": True,
                "blocking_reason": "",
            }
        )

    guild_fringes: List[Dict[str, Any]] = [
        {
            "union": "DGA_COMMERCIAL",
            "signatory_active": True,
            "gross_scale_wages_usd": 18000.0,
            "pension_health_rate_pct": 18.5,
            "payroll_tax_fringe_pct": 10.5,
            "overtime_exposure_hours": 0.0,
            "fringe_total_usd": 5220.0,
        },
        {
            "union": "IATSE_AICP",
            "signatory_active": True,
            "gross_scale_wages_usd": 16000.0,
            "pension_health_rate_pct": 15.0,
            "payroll_tax_fringe_pct": 8.5,
            "overtime_exposure_hours": 1.5,
            "fringe_total_usd": round(16000.0 * 0.235 + 1.5 * 165.0, 2),
        },
        {
            "union": "SAG_AFTRA_COMMERCIAL",
            "signatory_active": True,
            "gross_scale_wages_usd": 4200.0,
            "pension_health_rate_pct": 19.0,
            "payroll_tax_fringe_pct": 9.5,
            "overtime_exposure_hours": 0.0,
            "fringe_total_usd": 1197.0,
        },
    ]
    total_fringe_usd = round(sum(float(g["fringe_total_usd"]) for g in guild_fringes), 2)
    coi_premium_total = round(sum(float(c["premium_estimate_usd"]) for c in coi_policies), 2)

    variance_lines: List[Dict[str, Any]] = [
        {
            "category": "AICP_BASE_PRODUCTION",
            "budgeted_usd": 78500.0,
            "actual_committed_usd": 77401.0,
            "variance_usd": -1099.0,
            "variance_pct": -1.4,
            "owner": "Line Producer",
        },
        {
            "category": "GUILD_FRINGES",
            "budgeted_usd": round(total_fringe_usd * 1.04, 2),
            "actual_committed_usd": total_fringe_usd,
            "variance_usd": round(total_fringe_usd - round(total_fringe_usd * 1.04, 2), 2),
            "variance_pct": -3.85,
            "owner": "Payroll Accountant",
        },
        {
            "category": "VFX_VENDOR_TURNOVER",
            "budgeted_usd": 6200.0,
            "actual_committed_usd": 5950.0,
            "variance_usd": -250.0,
            "variance_pct": -4.03,
            "owner": "VFX Producer",
        },
        {
            "category": "RIGHTS_TALENT_MUSIC_BUYOUT",
            "budgeted_usd": 6386.0,
            "actual_committed_usd": 6200.0,
            "variance_usd": -186.0,
            "variance_pct": -2.91,
            "owner": "Business Affairs",
        },
        {
            "category": "RENDER_AI_COMPUTE",
            "budgeted_usd": 50.0,
            "actual_committed_usd": 12.5,
            "variance_usd": -37.5,
            "variance_pct": -75.0,
            "owner": "AI Technical Director",
        },
        {
            "category": "INSURANCE_COI_EO",
            "budgeted_usd": round(max(coi_premium_total * 1.04, 3000.0), 2),
            "actual_committed_usd": coi_premium_total,
            "variance_usd": round(coi_premium_total - round(max(coi_premium_total * 1.04, 3000.0), 2), 2),
            "variance_pct": -3.85,
            "owner": "Production Risk / Broker",
        },
        {
            "category": "DPR_DELAY_CONTINGENCY",
            "budgeted_usd": 9200.0,
            "actual_committed_usd": 0.0,
            "variance_usd": -9200.0,
            "variance_pct": -100.0,
            "owner": "1st AD / UPM",
        },
    ]

    total_budgeted = round(sum(float(v["budgeted_usd"]) for v in variance_lines), 2)
    total_actual = round(sum(float(v["actual_committed_usd"]) for v in variance_lines), 2)
    net_var = round(total_actual - total_budgeted, 2)
    net_var_pct = round((net_var / total_budgeted) * 100.0, 2) if total_budgeted else 0.0
    wrap_status = "UNDER_BUDGET" if net_var <= 0 else ("WITHIN_CONTINGENCY" if net_var_pct <= 10.0 else "OVERRUN_HOLD")

    return {
        "project_title": project_title,
        "manifest_version": "2.25.0",
        "domain_key": domain_key,
        "coi_policies": coi_policies,
        "all_coi_eo_cleared": True,
        "open_coi_blocks_count": 0,
        "guild_fringes": guild_fringes,
        "total_fringe_usd": total_fringe_usd,
        "variance_lines": variance_lines,
        "total_budgeted_usd": total_budgeted,
        "total_actual_committed_usd": total_actual,
        "net_variance_usd": net_var,
        "net_variance_pct": net_var_pct,
        "contingency_buffer_pct": 10.0,
        "wrap_status": wrap_status,
        "wrap_compliance_token": (
            f"[INSURANCE_WRAP: coi={len(coi_policies)}/{len(coi_policies)} | "
            f"fringe=${total_fringe_usd:,.0f} | var={net_var_pct:+.2f}% | status={wrap_status}]"
        ),
        "fps": 24,
        "insurance_wrap_sha256": _sha256_hex(f"insurance_wrap:{project_title}:{total_actual}:{total_fringe_usd}"),
    }


def build_v225_hud_css() -> str:
    """Builds scoped dark-room cinema CSS for #v225VfxTurnoverModal and #v225InsuranceWrapModal."""
    return """
    /* v2.25.0 VFX Shot Turnover (PM-FEAT-049) & Insurance COI/Wrap Variance (PM-FEAT-050) HUDs */
    #v225VfxTurnoverModal,
    #v225InsuranceWrapModal {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(7, 8, 11, 0.92);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      z-index: 10110;
      align-items: center;
      justify-content: center;
      padding: 20px;
    }
    .v225-modal-card {
      background: #0E1017;
      color: #F8FAFC;
      border: 1px solid #38BDF8;
      border-radius: 10px;
      width: 100%;
      max-width: 1200px;
      max-height: 92vh;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.92);
    }
    .v225-modal-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 14px 20px;
      background: #141722;
      border-bottom: 1px solid #334155;
    }
    .v225-modal-title {
      margin: 0;
      font-family: 'Space Grotesk', sans-serif;
      font-size: 16px;
      font-weight: 700;
      color: #F8FAFC;
    }
    .v225-modal-sub {
      display: block;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      color: #CBD5E1;
      margin-top: 2px;
    }
    .v225-close-btn {
      min-width: 44px;
      min-height: 44px;
      padding: 8px 14px;
      background: #1E293B;
      color: #F8FAFC;
      border: 1px solid #475569;
      border-radius: 6px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
    }
    .v225-close-btn:hover {
      background: #334155;
      border-color: #38BDF8;
    }
    .v225-close-btn:focus-visible {
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    .v225-modal-body {
      padding: 18px 20px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    .v225-kpi-row {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
      background: #141722;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 10px 14px;
    }
    .v225-badge-group {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .v225-badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 999px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      font-weight: 700;
    }
    .v225-badge-pass {
      background: #064E3B;
      color: #A7F3D0;
      border: 1px solid #10B981;
    }
    .v225-badge-info {
      background: #0C4A6E;
      color: #E0F2FE;
      border: 1px solid #38BDF8;
    }
    .v225-badge-warn {
      background: #78350F;
      color: #FDE68A;
      border: 1px solid #F59E0B;
    }
    .v225-badge-fail {
      background: #7F1D1D;
      color: #FECACA;
      border: 1px solid #EF4444;
    }
    .v225-code {
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
      color: #E2E8F0;
    }
    .v225-sub {
      font-size: 11.5px;
      color: #E2E8F0;
    }
    .v225-section-title {
      margin: 4px 0 0;
      font-family: 'Space Grotesk', sans-serif;
      font-size: 13px;
      font-weight: 700;
      color: #BAE6FD;
    }
    .v225-svg-frame {
      background: #05070B;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .v225-svg-frame svg {
      width: 100%;
      height: auto;
      display: block;
      border-radius: 4px;
    }
    .v225-controls-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: center;
      justify-content: space-between;
      background: #0B1120;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 10px 12px;
    }
    .v225-ctrl-group {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
    }
    .v225-select {
      min-height: 44px;
      background: #141722;
      color: #F8FAFC;
      border: 1px solid #475569;
      border-radius: 5px;
      padding: 6px 10px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
    }
    .v225-grid-2 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
      gap: 12px;
    }
    .v225-panel {
      background: #141722;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      overflow-x: auto;
    }
    .v225-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
    }
    .v225-table th,
    .v225-table td {
      border: 1px solid #334155;
      padding: 8px 10px;
      text-align: left;
      vertical-align: top;
    }
    .v225-table th {
      background: #1E293B;
      color: #F8FAFC;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
    }
    .v225-row-active {
      background: rgba(56, 189, 248, 0.14);
      outline: 1px solid #38BDF8;
    }
    .v225-actions-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      justify-content: flex-end;
      align-items: center;
    }
    .v225-dl-btn {
      min-width: 44px;
      min-height: 44px;
      background: #0369A1;
      color: #FFFFFF;
      border: 1px solid #38BDF8;
      border-radius: 5px;
      padding: 8px 14px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
      font-weight: 700;
      cursor: pointer;
    }
    .v225-dl-btn:hover {
      background: #0284C7;
    }
    .v225-select:focus-visible,
    .v225-dl-btn:focus-visible {
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    @media (prefers-reduced-motion: reduce) {
      #v225VfxTurnoverModal *,
      #v225InsuranceWrapModal * {
        transition: none !important;
      }
    }
    """


def build_v225_hud_html(
    bible: Any,
    scenes_data: Any = None,
    vfx_state: Optional[Dict[str, Any]] = None,
    wrap_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds HTML modal markup for #v225VfxTurnoverModal and #v225InsuranceWrapModal."""
    if vfx_state is None:
        vfx_state = synthesize_v225_vfx_turnover_state(bible, scenes_payload=scenes_data)
    if wrap_state is None:
        wrap_state = synthesize_v225_insurance_wrap_state(bible, scenes_payload=scenes_data)

    # PM-FEAT-049: VFX Shot Turnover & Handle-Pull ALE
    shot_specs = vfx_state.get("shot_specs") or []
    seen_scenes: List[int] = []
    vfx_scene_opts_list: List[str] = ['<option value="all">All Shots (Full Turnover)</option>']
    for sh in shot_specs:
        s_idx = int(sh.get("scene_index", 1))
        if s_idx not in seen_scenes:
            seen_scenes.append(s_idx)
            vfx_scene_opts_list.append(
                f'<option value="{s_idx}">SC{s_idx:02d} — {html_escape(str(sh.get("scene_title", "")))}</option>'
            )
    vfx_scene_opts = "\n".join(vfx_scene_opts_list)

    within_vfx_cap = bool(vfx_state.get("within_aicp_vfx_budget", True))
    vfx_cap_cls = "v225-badge-pass" if within_vfx_cap else "v225-badge-fail"
    missing_refs = int(vfx_state.get("missing_reference_plates_count", 0))
    ref_cls = "v225-badge-pass" if missing_refs == 0 else "v225-badge-warn"
    total_shots = int(vfx_state.get("total_vfx_shots", len(shot_specs)))
    total_md = float(vfx_state.get("total_mandays", 0.0))
    total_bid = float(vfx_state.get("total_vendor_bid_usd", 0.0))
    aicp_cap = float(vfx_state.get("aicp_vfx_allocation_usd", 0.0))

    vfx_rows: List[str] = []
    for sh in shot_specs:
        s_idx = int(sh.get("scene_index", 1))
        tier = str(sh.get("complexity_tier", "COMP_CLEANUP"))
        tier_cls = (
            "v225-badge-warn"
            if tier in ("CG_ASSET_INTEGRATION", "FX_SIM_HERO")
            else "v225-badge-info"
        )
        refs: List[str] = []
        if sh.get("requires_hdri_dome", True):
            refs.append("HDRI")
        if sh.get("requires_cleanplate", True):
            refs.append("Cleanplate")
        if sh.get("requires_matchmove_chan", True):
            refs.append(".chan")
        if sh.get("requires_macbeth_chart", True):
            refs.append("Macbeth")
        if sh.get("requires_lidar_scan", False):
            refs.append("LiDAR")
        vfx_rows.append(
            f'<tr data-v225-vfx-scene="{s_idx}">'
            f'<td><strong class="v225-code">{html_escape(str(sh.get("shot_id", "")))}</strong>'
            f'<div class="v225-sub">SC{s_idx:02d} · {html_escape(str(sh.get("source_tape_name", "")))}</div></td>'
            f'<td><span class="v225-badge {tier_cls}">{html_escape(tier)}</span>'
            f'<div class="v225-sub">{html_escape(str(sh.get("task_summary", "")))}</div></td>'
            f'<td><code class="v225-code">{int(sh.get("cut_in_frame", 0))}–{int(sh.get("cut_out_frame", 144))} '
            f'(+{int(sh.get("head_handle_frames", 8))}/+{int(sh.get("tail_handle_frames", 8))}f)</code>'
            f'<div class="v225-sub">Pull: {int(sh.get("pull_start_frame", 1001))}–{int(sh.get("pull_end_frame", 1160))} · '
            f'{html_escape(str(sh.get("source_tc_in", "01:00:00:00")))}</div></td>'
            f'<td><span class="v225-sub">{html_escape(" · ".join(refs))}</span>'
            f'<div class="v225-sub">{html_escape(str(sh.get("plate_resolution", "4096x2160")))} ACEScg</div></td>'
            f'<td><code class="v225-code">{float(sh.get("estimated_mandays", 2.0)):.1f} md · '
            f'${float(sh.get("estimated_shot_cost_usd", 0.0)):,.0f}</code>'
            f'<div class="v225-sub">{html_escape(str(sh.get("vendor_department", "Compositing")))}</div></td>'
            f'</tr>'
        )
    vfx_tbody_html = "\n".join(vfx_rows)

    # PM-FEAT-050: Insurance COI/E&O, Guild Fringe & Wrap Variance
    coi_list = wrap_state.get("coi_policies") or []
    fringe_list = wrap_state.get("guild_fringes") or []
    var_lines = wrap_state.get("variance_lines") or []

    all_coi_ok = bool(wrap_state.get("all_coi_eo_cleared", True))
    open_blocks = int(wrap_state.get("open_coi_blocks_count", 0))
    coi_badge_cls = "v225-badge-pass" if (all_coi_ok and open_blocks == 0) else "v225-badge-fail"
    wrap_status = str(wrap_state.get("wrap_status", "WITHIN_CONTINGENCY"))
    wrap_cls = (
        "v225-badge-pass"
        if wrap_status == "UNDER_BUDGET"
        else ("v225-badge-info" if wrap_status == "WITHIN_CONTINGENCY" else "v225-badge-fail")
    )
    net_var_usd = float(wrap_state.get("net_variance_usd", 0.0))
    net_var_pct = float(wrap_state.get("net_variance_pct", 0.0))
    cont_pct = float(wrap_state.get("contingency_buffer_pct", 10.0))

    wrap_cat_opts = '<option value="all">All Cost Centers (Waterfall)</option>\n' + "\n".join(
        f'<option value="{idx}">{html_escape(str(vl.get("category", "")))}</option>'
        for idx, vl in enumerate(var_lines)
    )

    coi_rows: List[str] = []
    for c in coi_list:
        cleared = bool(c.get("endorsement_cleared", True))
        c_cls = "v225-badge-pass" if cleared else "v225-badge-fail"
        c_lbl = "CLEARED" if cleared else "BLOCKED"
        coi_rows.append(
            f"<tr>"
            f"<td><strong class=\"v225-code\">{html_escape(str(c.get('policy_type', '')).replace('_', ' '))}</strong>"
            f"<div class=\"v225-sub\">{html_escape(str(c.get('linked_risk_source', '')))}</div></td>"
            f"<td><code class=\"v225-code\">${float(c.get('required_limit_usd', 0.0)):,.0f}</code>"
            f"<div class=\"v225-sub\">Prem: ${float(c.get('premium_estimate_usd', 0.0)):,.0f}</div></td>"
            f"<td><span class=\"v225-sub\">{html_escape(str(c.get('additional_insured_entity', '')))}</span></td>"
            f"<td><span class=\"v225-badge {c_cls}\">{c_lbl}</span></td>"
            f"</tr>"
        )
    coi_tbody_html = "\n".join(coi_rows)

    fringe_rows: List[str] = []
    for g in fringe_list:
        sig = bool(g.get("signatory_active", True))
        g_cls = "v225-badge-pass" if sig else "v225-badge-info"
        fringe_rows.append(
            f"<tr>"
            f"<td><strong class=\"v225-code\">{html_escape(str(g.get('union', '')).replace('_', ' '))}</strong>"
            f"<div class=\"v225-sub\"><span class=\"v225-badge {g_cls}\">{'SIGNATORY' if sig else 'NON-UNION'}</span></div></td>"
            f"<td><code class=\"v225-code\">${float(g.get('gross_scale_wages_usd', 0.0)):,.0f}</code></td>"
            f"<td><code class=\"v225-code\">{float(g.get('pension_health_rate_pct', 0.0)):.1f}% + {float(g.get('payroll_tax_fringe_pct', 0.0)):.1f}%</code></td>"
            f"<td><code class=\"v225-code\">${float(g.get('fringe_total_usd', 0.0)):,.0f}</code></td>"
            f"</tr>"
        )
    fringe_tbody_html = "\n".join(fringe_rows)

    var_rows: List[str] = []
    for idx, vl in enumerate(var_lines):
        v_pct = float(vl.get("variance_pct", 0.0))
        v_usd = float(vl.get("variance_usd", 0.0))
        v_cls = "v225-badge-pass" if v_usd <= 0 else ("v225-badge-warn" if abs(v_pct) <= cont_pct else "v225-badge-fail")
        var_rows.append(
            f'<tr data-v225-wrap-idx="{idx}">'
            f'<td><strong>{html_escape(str(vl.get("category", "")))}</strong>'
            f'<div class="v225-sub">Owner: {html_escape(str(vl.get("owner", "Line Producer")))}</div></td>'
            f'<td><code class="v225-code">${float(vl.get("budgeted_usd", 0.0)):,.0f}</code></td>'
            f'<td><code class="v225-code">${float(vl.get("actual_committed_usd", 0.0)):,.0f}</code></td>'
            f'<td><span class="v225-badge {v_cls}">${v_usd:+,.0f} ({v_pct:+.2f}%)</span></td>'
            f'</tr>'
        )
    var_tbody_html = "\n".join(var_rows)

    return f"""
<!-- v2.25.0 PM-FEAT-049: VFX Shot Turnover, Handle-Pull ALE & ShotGrid Vendor Bid HUD -->
<div id="v225VfxTurnoverModal" role="dialog" aria-modal="true" aria-labelledby="v225VfxTurnoverTitle" tabindex="-1">
  <div class="v225-modal-card">
    <div class="v225-modal-header">
      <div>
        <h2 id="v225VfxTurnoverTitle" class="v225-modal-title">VFX Shot Turnover, Handle-Pull ALE &amp; ShotGrid Vendor Bid</h2>
        <span class="v225-modal-sub">{html_escape(str(vfx_state["project_title"]))} · +{int(vfx_state.get("default_handles_frames", 8))}f Head/Tail Handles · 16-bit ACEScg EXR Pulls &amp; Reference Plates [!]</span>
      </div>
      <button type="button" class="v225-close-btn" id="v225VfxTurnoverCloseBtn" onclick="toggleV225VfxTurnoverHUD(false)" aria-label="Close VFX Shot Turnover and Plate Pull List HUD">Close [Esc]</button>
    </div>
    <div class="v225-modal-body">
      <div class="v225-kpi-row">
        <div class="v225-badge-group">
          <span class="v225-badge v225-badge-info" id="v225-vfx-shots-badge">Turnover Shots: {total_shots} · {total_md:.1f} Mandays</span>
          <span class="v225-badge {vfx_cap_cls}" id="v225-vfx-cap-badge">Vendor Bid: ${total_bid:,.0f} / AICP Cap ${aicp_cap:,.0f}</span>
          <span class="v225-badge v225-badge-info">Handles: +{int(vfx_state.get("default_handles_frames", 8))}f Head/Tail</span>
          <span class="v225-badge {ref_cls}" id="v225-vfx-ref-badge">Missing Ref Plates: {missing_refs}</span>
        </div>
        <span class="v225-sub">SHA-256: <strong class="v225-code">{html_escape(str(vfx_state.get("vfx_turnover_sha256", ""))[:14])}</strong></span>
      </div>

      <h3 class="v225-section-title">Shot Cut Bars, Head/Tail +Handle Pull Extensions &amp; AICP VFX Budget Gauge</h3>
      <div class="v225-svg-frame">
        <div class="v225-controls-bar">
          <div class="v225-ctrl-group">
            <label for="v225-vfx-scene-select" class="v225-sub"><strong>Scene Filter:</strong></label>
            <select id="v225-vfx-scene-select" class="v225-select" onchange="renderV225VfxTurnoverSvg()">
              {vfx_scene_opts}
            </select>
          </div>
          <span class="v225-code" id="v225-vfx-readout" aria-live="polite">{total_shots} Shots · {total_md:.1f} Mandays · Bid ${total_bid:,.0f} vs Cap ${aicp_cap:,.0f}</span>
        </div>
        <svg id="v225-vfx-timeline-svg" viewBox="0 0 920 310" role="img" aria-label="VFX Shot Cut Bars with Head and Tail Frame Handle Extensions, Reference Plate Indicators, and AICP VFX Cap Gauge"></svg>
      </div>

      <h3 class="v225-section-title">Per-Shot Plate Pull, Reference Elements &amp; ShotGrid Bid Matrix</h3>
      <table class="v225-table" aria-label="Per-Shot VFX Turnover and Plate Pull List">
        <thead>
          <tr>
            <th>Shot / Tape</th>
            <th>Complexity &amp; Task</th>
            <th>Cut &amp; +Handle Pull</th>
            <th>Ref Elements</th>
            <th>Mandays &amp; Bid</th>
          </tr>
        </thead>
        <tbody id="v225-vfx-tbody">
          {vfx_tbody_html}
        </tbody>
      </table>

      <div class="v225-actions-row">
        <button type="button" class="v225-dl-btn" id="btn-dl-v225-vfx-ale" onclick="downloadV225VfxPullALE()">⤓ vfx_pull_list.ale</button>
        <button type="button" class="v225-dl-btn" id="btn-dl-v225-vfx-csv" onclick="downloadV225ShotGridCSV()">⤓ vfx_shotgrid_bids.csv</button>
        <button type="button" class="v225-dl-btn" id="btn-dl-v225-vfx-json" onclick="downloadV225VfxTurnoverJSON()">⤓ vfx_turnover_manifest.json</button>
        <button type="button" class="v225-dl-btn" id="btn-dl-v225-vfx-md" onclick="downloadV225VfxTurnoverMD()">⤓ vfx_turnover_brief.md</button>
      </div>
    </div>
  </div>
</div>

<!-- v2.25.0 PM-FEAT-050: Production Insurance COI/E&O, Guild Fringe & Wrap Cost Variance HUD -->
<div id="v225InsuranceWrapModal" role="dialog" aria-modal="true" aria-labelledby="v225InsuranceWrapTitle" tabindex="-1">
  <div class="v225-modal-card">
    <div class="v225-modal-header">
      <div>
        <h2 id="v225InsuranceWrapTitle" class="v225-modal-title">Production Insurance COI/E&amp;O, Guild Fringe &amp; Wrap Variance</h2>
        <span class="v225-modal-sub">{html_escape(str(wrap_state["project_title"]))} · Additional Insured Clearance, SAG/IATSE/DGA P&amp;H &amp; &plusmn;{cont_pct:.0f}% Contingency Waterfall [_]</span>
      </div>
      <button type="button" class="v225-close-btn" id="v225InsuranceWrapCloseBtn" onclick="toggleV225InsuranceWrapHUD(false)" aria-label="Close Production Insurance COI, Guild Fringe and Wrap Variance HUD">Close [Esc]</button>
    </div>
    <div class="v225-modal-body">
      <div class="v225-kpi-row">
        <div class="v225-badge-group">
          <span class="v225-badge {coi_badge_cls}" id="v225-coi-status-badge">COI/E&amp;O: {'ALL CLEARED' if all_coi_ok and open_blocks == 0 else f'{open_blocks} BLOCKED'} ({len(coi_list)})</span>
          <span class="v225-badge v225-badge-info" id="v225-fringe-total-badge">Guild Fringes: ${float(wrap_state.get("total_fringe_usd", 0.0)):,.0f}</span>
          <span class="v225-badge v225-badge-info">Committed: ${float(wrap_state.get("total_actual_committed_usd", 0.0)):,.0f} / ${float(wrap_state.get("total_budgeted_usd", 0.0)):,.0f}</span>
          <span class="v225-badge {wrap_cls}" id="v225-wrap-status-badge">{html_escape(wrap_status)} ({net_var_pct:+.2f}%)</span>
        </div>
        <span class="v225-sub">SHA-256: <strong class="v225-code">{html_escape(str(wrap_state.get("insurance_wrap_sha256", ""))[:14])}</strong></span>
      </div>

      <h3 class="v225-section-title">Budgeted vs. Committed Wrap Variance Waterfall (&plusmn;{cont_pct:.0f}% Contingency Band) &amp; COI Clearance</h3>
      <div class="v225-svg-frame">
        <div class="v225-controls-bar">
          <div class="v225-ctrl-group">
            <label for="v225-wrap-category-select" class="v225-sub"><strong>Cost Center Focus:</strong></label>
            <select id="v225-wrap-category-select" class="v225-select" onchange="renderV225InsuranceWrapSvg()">
              {wrap_cat_opts}
            </select>
          </div>
          <span class="v225-code" id="v225-wrap-readout" aria-live="polite">Net Variance: ${net_var_usd:+,.0f} ({net_var_pct:+.2f}%) vs &plusmn;{cont_pct:.0f}% Contingency</span>
        </div>
        <svg id="v225-wrap-variance-svg" viewBox="0 0 920 315" role="img" aria-label="Budgeted vs Actual Committed USD Variance Waterfall across Cost Centers against Contingency Band and COI Clearance Grid"></svg>
      </div>

      <div class="v225-grid-2">
        <div class="v225-panel">
          <h3 class="v225-section-title">COI &amp; E&amp;O Policy Endorsement Clearance</h3>
          <table class="v225-table" aria-label="Certificate of Insurance and E&O Policy Clearance Table">
            <thead>
              <tr>
                <th>Policy / Risk Source</th>
                <th>Limit &amp; Prem</th>
                <th>Additional Insured</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody id="v225-coi-tbody">
              {coi_tbody_html}
            </tbody>
          </table>
        </div>
        <div class="v225-panel">
          <h3 class="v225-section-title">Guild Signatory P&amp;H &amp; Payroll Fringe Schedule</h3>
          <table class="v225-table" aria-label="Guild Signatory P&H and Payroll Tax Fringe Breakdown">
            <thead>
              <tr>
                <th>Union / Status</th>
                <th>Scale Wages</th>
                <th>P&amp;H + Tax</th>
                <th>Fringe USD</th>
              </tr>
            </thead>
            <tbody id="v225-fringe-tbody">
              {fringe_tbody_html}
            </tbody>
          </table>
        </div>
      </div>

      <h3 class="v225-section-title">AICP Cost-Center Budgeted vs. Actual Committed Wrap Ledger</h3>
      <table class="v225-table" aria-label="AICP Cost-Center Budgeted vs Actual Committed Wrap Ledger">
        <thead>
          <tr>
            <th>Cost Center &amp; Owner</th>
            <th>Budgeted USD</th>
            <th>Committed USD</th>
            <th>Variance</th>
          </tr>
        </thead>
        <tbody id="v225-variance-tbody">
          {var_tbody_html}
        </tbody>
      </table>

      <div class="v225-actions-row">
        <button type="button" class="v225-dl-btn" id="btn-dl-v225-wrap-json" onclick="downloadV225InsuranceWrapJSON()">⤓ insurance_wrap_manifest.json</button>
        <button type="button" class="v225-dl-btn" id="btn-dl-v225-wrap-csv" onclick="downloadV225WrapVarianceCSV()">⤓ wrap_actuals_variance.csv</button>
        <button type="button" class="v225-dl-btn" id="btn-dl-v225-wrap-md" onclick="downloadV225GuildCoiMD()">⤓ guild_fringe_coi_checklist.md</button>
      </div>
    </div>
  </div>
</div>
"""


def build_v225_hud_js(
    bible: Any,
    scenes_data: Any = None,
    vfx_state: Optional[Dict[str, Any]] = None,
    wrap_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds interactive JS state, SVG renderers, focus trap, registry hooks, playhead sync & downloads for v2.25.0 HUDs."""
    if vfx_state is None:
        vfx_state = synthesize_v225_vfx_turnover_state(bible, scenes_payload=scenes_data)
    if wrap_state is None:
        wrap_state = synthesize_v225_insurance_wrap_state(bible, scenes_payload=scenes_data)

    vfx_json = _escape_json_for_script(vfx_state)
    wrap_json = _escape_json_for_script(wrap_state)

    js_template = """
    // v2.25.0 VFX Shot Turnover (PM-FEAT-049) & Production Insurance COI/Wrap Variance (PM-FEAT-050)
    const V225_VFX_TURNOVER_STATE = __VFX_JSON__;
    const V225_INSURANCE_WRAP_STATE = __WRAP_JSON__;
    window.V225_VFX_TURNOVER_STATE = V225_VFX_TURNOVER_STATE;
    window.V225_INSURANCE_WRAP_STATE = V225_INSURANCE_WRAP_STATE;

    let v225VfxTurnoverOpen = false;
    window.v225VfxTurnoverOpen = false;
    let lastV225VTOpener = null;

    let v225InsuranceWrapOpen = false;
    window.v225InsuranceWrapOpen = false;
    let lastV225IWOpener = null;
    let _v225Initialized = false;

    const _v225CmdVT = { id: 'vfxturnover', name: 'VFX Shot Turnover & Plate Pull List', dept: 'Delivery', key: '!', fn: 'toggleV225VfxTurnoverHUD' };
    const _v225CmdIW = { id: 'insurancewrap', name: 'Insurance COI/E&O, Guild Fringe & Wrap Variance', dept: 'Prep', key: '_', fn: 'toggleV225InsuranceWrapHUD' };
    if (typeof window.registerHudCommand === 'function') {
      window.registerHudCommand(_v225CmdVT);
      window.registerHudCommand(_v225CmdIW);
    } else if (typeof V216_HUD_COMMANDS !== 'undefined' && Array.isArray(V216_HUD_COMMANDS)) {
      if (!V216_HUD_COMMANDS.some((c) => c.id === 'vfxturnover')) V216_HUD_COMMANDS.push(_v225CmdVT);
      if (!V216_HUD_COMMANDS.some((c) => c.id === 'insurancewrap')) V216_HUD_COMMANDS.push(_v225CmdIW);
    }

    function _v225ShowToast(msg, type) {
      if (typeof window.showToast === 'function') {
        window.showToast(msg, type);
        return;
      }
      if (typeof showToast === 'function') {
        showToast(msg, type);
        return;
      }
      const toast = document.createElement('div');
      toast.className = 'cinema-toast show';
      toast.textContent = msg;
      toast.style.position = 'fixed';
      toast.style.bottom = '20px';
      toast.style.right = '20px';
      toast.style.background = '#0F172A';
      toast.style.color = '#F8FAFC';
      toast.style.padding = '10px 16px';
      toast.style.borderRadius = '6px';
      toast.style.border = '1px solid #38BDF8';
      toast.style.zIndex = '10200';
      document.body.appendChild(toast);
      setTimeout(() => toast.remove(), 2600);
    }

    function _v225DownloadBlob(content, mime, filename, toastMsg) {
      const blob = new Blob([content], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      _v225ShowToast(toastMsg);
    }

    function _v225SvgEl(tag, attrs) {
      const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
      Object.keys(attrs || {}).forEach((k) => el.setAttribute(k, String(attrs[k])));
      return el;
    }

    function _v225TrapFocus(modal, onEscape) {
      if (!modal || modal.dataset.v225FocusBound) return;
      modal.dataset.v225FocusBound = '1';
      modal.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
          e.stopPropagation();
          onEscape();
          return;
        }
        if (e.key !== 'Tab') return;
        if (typeof _handleModalTabFocusTrap === 'function') return;
        const focusables = modal.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])');
        if (!focusables.length) return;
        const firstEl = focusables[0];
        const lastEl = focusables[focusables.length - 1];
        if (e.shiftKey && document.activeElement === firstEl) {
          lastEl.focus();
          e.preventDefault();
        } else if (!e.shiftKey && document.activeElement === lastEl) {
          firstEl.focus();
          e.preventDefault();
        }
      });
    }

    window.renderV225VfxTurnoverSvg = function() {
      const svg = document.getElementById('v225-vfx-timeline-svg');
      const selEl = document.getElementById('v225-vfx-scene-select');
      const readoutEl = document.getElementById('v225-vfx-readout');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const W = 920;
      const H = 310;
      svg.appendChild(_v225SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      const shots = V225_VFX_TURNOVER_STATE.shot_specs || [];
      const activeScene = selEl && selEl.value !== 'all' ? Number(selEl.value) : null;

      document.querySelectorAll('#v225-vfx-tbody tr[data-v225-vfx-scene]').forEach((tr) => {
        const sIdx = Number(tr.getAttribute('data-v225-vfx-scene'));
        tr.classList.toggle('v225-row-active', activeScene !== null && sIdx === activeScene);
      });

      const filtered = activeScene !== null ? shots.filter((s) => Number(s.scene_index) === activeScene) : shots;
      const shown = filtered.slice(0, 6);

      // Left Panel: Shot Cut Bars + Head/Tail Handles + Reference Plate Indicators
      svg.appendChild(_v225SvgEl('rect', { x: 14, y: 14, width: 572, height: 262, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const lHdr = _v225SvgEl('text', { x: 26, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      lHdr.textContent = 'SHOT CUT TIMELINE + HEAD/TAIL HANDLES & REFERENCE PLATES';
      svg.appendChild(lHdr);

      const maxPullSpan = Math.max(160, ...shown.map((s) => Math.max(48, Number(s.cut_out_frame || 144) - Number(s.cut_in_frame || 0)) + Number(s.head_handle_frames || 8) + Number(s.tail_handle_frames || 8)));
      const trackX = 132;
      const trackW = 248;

      shown.forEach((sh, idx) => {
        const y = 50 + idx * 36;
        const idTxt = _v225SvgEl('text', { x: 24, y: y + 14, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5, 'font-weight': 700 });
        idTxt.textContent = String(sh.shot_id || ('SC' + String(sh.scene_index).padStart(2, '0')));
        svg.appendChild(idTxt);

        const tierShort = String(sh.complexity_tier || 'COMP').replace(/_/g, ' ').slice(0, 14);
        const tierTxt = _v225SvgEl('text', { x: 24, y: y + 25, fill: '#94A3B8', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8 });
        tierTxt.textContent = tierShort;
        svg.appendChild(tierTxt);

        svg.appendChild(_v225SvgEl('rect', { x: trackX, y: y + 2, width: trackW, height: 20, rx: 3, fill: '#141722', stroke: '#334155', 'stroke-width': 1 }));

        const cutLen = Math.max(24, Number(sh.cut_out_frame || 144) - Number(sh.cut_in_frame || 0));
        const headF = Number(sh.head_handle_frames != null ? sh.head_handle_frames : 8);
        const tailF = Number(sh.tail_handle_frames != null ? sh.tail_handle_frames : 8);
        const headW = Math.max(12, Math.min(34, (headF / maxPullSpan) * trackW));
        const tailW = Math.max(12, Math.min(34, (tailF / maxPullSpan) * trackW));
        const cutW = Math.max(48, Math.min(trackW - headW - tailW - 8, (cutLen / maxPullSpan) * trackW));
        const startX = trackX + 6;

        // Head handle wing
        svg.appendChild(_v225SvgEl('rect', { x: startX, y: y + 4, width: headW.toFixed(1), height: 16, rx: 2, fill: '#F59E0B', 'fill-opacity': '0.88' }));
        // Core cut bar
        svg.appendChild(_v225SvgEl('rect', { x: (startX + headW + 1).toFixed(1), y: y + 3, width: cutW.toFixed(1), height: 18, rx: 2, fill: '#38BDF8', 'fill-opacity': '0.88' }));
        // Tail handle wing
        svg.appendChild(_v225SvgEl('rect', { x: (startX + headW + cutW + 2).toFixed(1), y: y + 4, width: tailW.toFixed(1), height: 16, rx: 2, fill: '#F59E0B', 'fill-opacity': '0.88' }));

        const fTxt = _v225SvgEl('text', { x: (startX + headW + cutW / 2 + 1).toFixed(1), y: y + 15, fill: '#05070B', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'text-anchor': 'middle', 'font-weight': 700 });
        fTxt.textContent = '+' + headF + 'f | ' + cutLen + 'f | +' + tailF + 'f';
        svg.appendChild(fTxt);

        // Reference element pills: HDRI / Cleanplate / Matchmove
        const refBadges = [
          { lbl: 'HDRI', ok: Boolean(sh.requires_hdri_dome !== false) },
          { lbl: 'CLN', ok: Boolean(sh.requires_cleanplate !== false) },
          { lbl: 'MM', ok: Boolean(sh.requires_matchmove_chan !== false) }
        ];
        refBadges.forEach((rb, rIdx) => {
          const bx = trackX + trackW + 10 + rIdx * 42;
          svg.appendChild(_v225SvgEl('rect', { x: bx, y: y + 3, width: 38, height: 18, rx: 3, fill: rb.ok ? '#064E3B' : '#1E293B', stroke: rb.ok ? '#10B981' : '#475569', 'stroke-width': 1 }));
          const rTxt = _v225SvgEl('text', { x: bx + 19, y: y + 15, fill: rb.ok ? '#A7F3D0' : '#94A3B8', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8, 'text-anchor': 'middle', 'font-weight': 700 });
          rTxt.textContent = rb.lbl;
          svg.appendChild(rTxt);
        });

        const costTxt = _v225SvgEl('text', { x: 576, y: y + 15, fill: '#E2E8F0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9, 'text-anchor': 'end', 'font-weight': 700 });
        costTxt.textContent = '$' + Number(sh.estimated_shot_cost_usd || 0).toLocaleString('en-US', { maximumFractionDigits: 0 });
        svg.appendChild(costTxt);
      });

      // Right Panel: AICP VFX Cap Gauge
      const rx = 600;
      svg.appendChild(_v225SvgEl('rect', { x: rx, y: 14, width: 306, height: 262, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const rHdr = _v225SvgEl('text', { x: rx + 14, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      rHdr.textContent = 'AICP VFX BUDGET CAP GAUGE';
      svg.appendChild(rHdr);

      const bidTotal = Number(V225_VFX_TURNOVER_STATE.total_vendor_bid_usd || 0);
      const aicpCap = Math.max(1, Number(V225_VFX_TURNOVER_STATE.aicp_vfx_allocation_usd || 12000));
      const focusBid = filtered.reduce((acc, s) => acc + Number(s.estimated_shot_cost_usd || 0), 0);
      const focusMd = filtered.reduce((acc, s) => acc + Number(s.estimated_mandays || 0), 0);
      const ratio = Math.min(1.25, bidTotal / aicpCap);
      const withinCap = bidTotal <= aicpCap;

      const gaugeX = rx + 24;
      const gaugeY = 58;
      const gaugeW = 258;
      const gaugeH = 34;
      svg.appendChild(_v225SvgEl('rect', { x: gaugeX, y: gaugeY, width: gaugeW, height: gaugeH, rx: 4, fill: '#141722', stroke: '#334155', 'stroke-width': 1 }));
      const capLineX = gaugeX + gaugeW * 0.80;
      const fillW = Math.max(10, Math.min(gaugeW, ratio * (gaugeW * 0.80)));
      svg.appendChild(_v225SvgEl('rect', { x: gaugeX, y: gaugeY + 2, width: fillW.toFixed(1), height: gaugeH - 4, rx: 3, fill: withinCap ? '#10B981' : '#EF4444', 'fill-opacity': '0.88' }));
      svg.appendChild(_v225SvgEl('line', { x1: capLineX.toFixed(1), y1: gaugeY - 4, x2: capLineX.toFixed(1), y2: gaugeY + gaugeH + 6, stroke: '#FACC15', 'stroke-width': 2, 'stroke-dasharray': '4,3' }));

      const capLbl = _v225SvgEl('text', { x: capLineX.toFixed(1), y: gaugeY + gaugeH + 18, fill: '#FDE047', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'text-anchor': 'middle', 'font-weight': 700 });
      capLbl.textContent = 'AICP CAP $' + aicpCap.toLocaleString('en-US', { maximumFractionDigits: 0 });
      svg.appendChild(capLbl);

      const bidLbl = _v225SvgEl('text', { x: gaugeX, y: gaugeY + gaugeH + 38, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10, 'font-weight': 700 });
      bidLbl.textContent = 'Total Vendor Bid: $' + bidTotal.toLocaleString('en-US', { maximumFractionDigits: 0 }) + ' (' + ((bidTotal / aicpCap) * 100).toFixed(1) + '%)';
      svg.appendChild(bidLbl);

      const focLbl = _v225SvgEl('text', { x: gaugeX, y: gaugeY + gaugeH + 56, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5 });
      focLbl.textContent = 'Active Selection: ' + filtered.length + ' shot(s) · ' + focusMd.toFixed(1) + ' md · $' + focusBid.toLocaleString('en-US', { maximumFractionDigits: 0 });
      svg.appendChild(focLbl);

      const csLbl = _v225SvgEl('text', { x: gaugeX, y: gaugeY + gaugeH + 76, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9 });
      csLbl.textContent = 'Color: ACEScg / AP1 16-bit Half EXR';
      svg.appendChild(csLbl);

      const deltaUsd = bidTotal - aicpCap;
      svg.appendChild(_v225SvgEl('rect', { x: rx + 20, y: 226, width: 266, height: 34, rx: 5, fill: withinCap ? '#064E3B' : '#7F1D1D', stroke: withinCap ? '#10B981' : '#EF4444', 'stroke-width': 1.2 }));
      const stTxt = _v225SvgEl('text', { x: rx + 153, y: 247, fill: withinCap ? '#A7F3D0' : '#FECACA', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10, 'text-anchor': 'middle', 'font-weight': 700 });
      stTxt.textContent = (withinCap ? 'UNDER AICP CAP ' : 'OVER AICP CAP ') + (deltaUsd >= 0 ? '+$' : '-$') + Math.abs(deltaUsd).toLocaleString('en-US', { maximumFractionDigits: 0 });
      svg.appendChild(stTxt);

      if (readoutEl) {
        readoutEl.textContent = (activeScene ? ('SC' + String(activeScene).padStart(2, '0') + ' · ') : 'All Shots · ') + filtered.length + ' Shots · ' + focusMd.toFixed(1) + ' md · $' + focusBid.toLocaleString('en-US', { maximumFractionDigits: 0 }) + ' / Cap $' + aicpCap.toLocaleString('en-US', { maximumFractionDigits: 0 });
      }

      const leg = _v225SvgEl('text', { x: 18, y: 296, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5 });
      leg.textContent = 'Amber Wings: +Head/+Tail Frame Handles · Cyan Bar: Cut Duration · Green Pills: HDRI/Cleanplate/Matchmove · Right: AICP VFX Budget Cap';
      svg.appendChild(leg);
    };

    window.renderV225InsuranceWrapSvg = function() {
      const svg = document.getElementById('v225-wrap-variance-svg');
      const selEl = document.getElementById('v225-wrap-category-select');
      const readoutEl = document.getElementById('v225-wrap-readout');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const W = 920;
      const H = 315;
      svg.appendChild(_v225SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      const vLines = V225_INSURANCE_WRAP_STATE.variance_lines || [];
      const coiList = V225_INSURANCE_WRAP_STATE.coi_policies || [];
      const activeIdx = selEl && selEl.value !== 'all' ? Number(selEl.value) : null;

      document.querySelectorAll('#v225-variance-tbody tr[data-v225-wrap-idx]').forEach((tr) => {
        const idx = Number(tr.getAttribute('data-v225-wrap-idx'));
        tr.classList.toggle('v225-row-active', activeIdx !== null && idx === activeIdx);
      });

      const contPct = Number(V225_INSURANCE_WRAP_STATE.contingency_buffer_pct || 10.0);

      // Left Panel: Budgeted vs Committed Variance Waterfall (+/-10% Contingency Band)
      svg.appendChild(_v225SvgEl('rect', { x: 14, y: 14, width: 560, height: 266, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const lHdr = _v225SvgEl('text', { x: 26, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      lHdr.textContent = 'COST-CENTER VARIANCE WATERFALL vs +/-' + contPct.toFixed(0) + '% CONTINGENCY BAND';
      svg.appendChild(lHdr);

      const axisCenterX = 355;
      const halfRangeW = 140;
      const scalePct = Math.max(15.0, contPct * 1.5, ...vLines.map((v) => Math.abs(Number(v.variance_pct || 0)) + 2.0));
      const bandLeftX = axisCenterX - (contPct / scalePct) * halfRangeW;
      const bandRightX = axisCenterX + (contPct / scalePct) * halfRangeW;

      // Contingency band shading
      svg.appendChild(_v225SvgEl('rect', { x: bandLeftX.toFixed(1), y: 46, width: (bandRightX - bandLeftX).toFixed(1), height: 210, fill: '#FACC15', 'fill-opacity': '0.07' }));
      svg.appendChild(_v225SvgEl('line', { x1: bandLeftX.toFixed(1), y1: 46, x2: bandLeftX.toFixed(1), y2: 256, stroke: '#FACC15', 'stroke-width': 1.4, 'stroke-dasharray': '4,3' }));
      svg.appendChild(_v225SvgEl('line', { x1: bandRightX.toFixed(1), y1: 46, x2: bandRightX.toFixed(1), y2: 256, stroke: '#FACC15', 'stroke-width': 1.4, 'stroke-dasharray': '4,3' }));
      svg.appendChild(_v225SvgEl('line', { x1: axisCenterX, y1: 44, x2: axisCenterX, y2: 258, stroke: '#64748B', 'stroke-width': 1.2 }));

      const bLblL = _v225SvgEl('text', { x: bandLeftX.toFixed(1), y: 268, fill: '#FDE047', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'text-anchor': 'middle' });
      bLblL.textContent = '-' + contPct.toFixed(0) + '%';
      svg.appendChild(bLblL);
      const bLbl0 = _v225SvgEl('text', { x: axisCenterX, y: 268, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'text-anchor': 'middle' });
      bLbl0.textContent = '0%';
      svg.appendChild(bLbl0);
      const bLblR = _v225SvgEl('text', { x: bandRightX.toFixed(1), y: 268, fill: '#FDE047', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'text-anchor': 'middle' });
      bLblR.textContent = '+' + contPct.toFixed(0) + '%';
      svg.appendChild(bLblR);

      vLines.slice(0, 7).forEach((vl, idx) => {
        const y = 52 + idx * 29;
        const isFocused = activeIdx === null || activeIdx === idx;
        const catTxt = _v225SvgEl('text', { x: 24, y: y + 14, fill: isFocused ? '#F8FAFC' : '#64748B', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9, 'font-weight': 700 });
        catTxt.textContent = String(vl.category || '').slice(0, 26);
        svg.appendChild(catTxt);

        const vPct = Number(vl.variance_pct || 0);
        const vUsd = Number(vl.variance_usd || 0);
        const barLen = Math.max(8, Math.min(halfRangeW, (Math.abs(vPct) / scalePct) * halfRangeW));
        const bx = vPct >= 0 ? axisCenterX : axisCenterX - barLen;
        const barColor = vPct <= 0 ? '#10B981' : (vPct <= contPct ? '#38BDF8' : '#EF4444');
        svg.appendChild(_v225SvgEl('rect', { x: bx.toFixed(1), y: y + 2, width: barLen.toFixed(1), height: 18, rx: 3, fill: barColor, 'fill-opacity': isFocused ? '0.9' : '0.35', stroke: activeIdx === idx ? '#FACC15' : 'none', 'stroke-width': activeIdx === idx ? 1.5 : 0 }));

        const valTxt = _v225SvgEl('text', { x: 562, y: y + 14, fill: isFocused ? '#E2E8F0' : '#64748B', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'text-anchor': 'end', 'font-weight': 700 });
        valTxt.textContent = (vUsd >= 0 ? '+$' : '-$') + Math.abs(vUsd).toLocaleString('en-US', { maximumFractionDigits: 0 }) + ' (' + (vPct >= 0 ? '+' : '') + vPct.toFixed(1) + '%)';
        svg.appendChild(valTxt);
      });

      // Right Panel: COI & E&O Clearance Badge Grid
      const rx = 588;
      svg.appendChild(_v225SvgEl('rect', { x: rx, y: 14, width: 318, height: 266, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const rHdr = _v225SvgEl('text', { x: rx + 14, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      rHdr.textContent = 'COI / E&O CLEARANCE & WRAP STATUS';
      svg.appendChild(rHdr);

      coiList.slice(0, 6).forEach((c, idx) => {
        const col = idx % 2;
        const row = Math.floor(idx / 2);
        const cx = rx + 16 + col * 146;
        const cy = 50 + row * 56;
        const ok = Boolean(c.endorsement_cleared !== false);
        svg.appendChild(_v225SvgEl('rect', { x: cx, y: cy, width: 138, height: 48, rx: 5, fill: ok ? '#064E3B' : '#7F1D1D', stroke: ok ? '#10B981' : '#EF4444', 'stroke-width': 1.1 }));
        const pTxt = _v225SvgEl('text', { x: cx + 8, y: cy + 17, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'font-weight': 700 });
        pTxt.textContent = String(c.policy_type || '').replace(/_/g, ' ').slice(0, 18);
        svg.appendChild(pTxt);
        const lTxt = _v225SvgEl('text', { x: cx + 8, y: cy + 33, fill: ok ? '#A7F3D0' : '#FECACA', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8 });
        lTxt.textContent = '$' + (Number(c.required_limit_usd || 0) / 1000000).toFixed(1) + 'M · ' + (ok ? 'CLEARED' : 'BLOCKED');
        svg.appendChild(lTxt);
      });

      const netUsd = Number(V225_INSURANCE_WRAP_STATE.net_variance_usd || 0);
      const netPct = Number(V225_INSURANCE_WRAP_STATE.net_variance_pct || 0);
      const wStat = String(V225_INSURANCE_WRAP_STATE.wrap_status || 'WITHIN_CONTINGENCY');
      const wOk = wStat !== 'OVERRUN_HOLD';
      svg.appendChild(_v225SvgEl('rect', { x: rx + 16, y: 228, width: 286, height: 38, rx: 5, fill: wOk ? '#0C4A6E' : '#7F1D1D', stroke: wOk ? '#38BDF8' : '#EF4444', 'stroke-width': 1.2 }));
      const wTxt = _v225SvgEl('text', { x: rx + 159, y: 251, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5, 'text-anchor': 'middle', 'font-weight': 700 });
      wTxt.textContent = wStat + ' · NET ' + (netUsd >= 0 ? '+$' : '-$') + Math.abs(netUsd).toLocaleString('en-US', { maximumFractionDigits: 0 }) + ' (' + (netPct >= 0 ? '+' : '') + netPct.toFixed(2) + '%)';
      svg.appendChild(wTxt);

      if (readoutEl) {
        if (activeIdx !== null && vLines[activeIdx]) {
          const fl = vLines[activeIdx];
          readoutEl.textContent = String(fl.category || '') + ' · Budget $' + Number(fl.budgeted_usd || 0).toLocaleString('en-US', { maximumFractionDigits: 0 }) + ' vs Committed $' + Number(fl.actual_committed_usd || 0).toLocaleString('en-US', { maximumFractionDigits: 0 }) + ' (' + (Number(fl.variance_pct || 0) >= 0 ? '+' : '') + Number(fl.variance_pct || 0).toFixed(2) + '%)';
        } else {
          readoutEl.textContent = 'Net Variance: ' + (netUsd >= 0 ? '+$' : '-$') + Math.abs(netUsd).toLocaleString('en-US', { maximumFractionDigits: 0 }) + ' (' + (netPct >= 0 ? '+' : '') + netPct.toFixed(2) + '%) vs +/-' + contPct.toFixed(0) + '% Contingency';
        }
      }

      const leg = _v225SvgEl('text', { x: 18, y: 300, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5 });
      leg.textContent = 'Left: Budgeted vs Committed Variance Waterfall vs +/-' + contPct.toFixed(0) + '% Gold Contingency Band · Right: COI & E&O Endorsement Clearance Grid';
      svg.appendChild(leg);
    };

    window.toggleV225VfxTurnoverHUD = function(forceOpen) {
      const modal = document.getElementById('v225VfxTurnoverModal');
      const btn = document.getElementById('btn-v225-vfx-turnover');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v225VfxTurnoverOpen;
      if (!shouldOpen && !v225VfxTurnoverOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('vfxturnover');
        if (v225InsuranceWrapOpen) window.toggleV225InsuranceWrapHUD(false);
      }
      v225VfxTurnoverOpen = shouldOpen;
      window.v225VfxTurnoverOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastV225VTOpener = openerEl;
        modal.style.display = 'flex';
        window.renderV225VfxTurnoverSvg();
        const closeBtn = document.getElementById('v225VfxTurnoverCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v225ShowToast('🎞️ VFX Shot Turnover & Plate Pull List HUD: ACTIVE [!]');
      } else {
        modal.style.display = 'none';
        if (lastV225VTOpener && typeof lastV225VTOpener.focus === 'function') lastV225VTOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.toggleV225InsuranceWrapHUD = function(forceOpen) {
      const modal = document.getElementById('v225InsuranceWrapModal');
      const btn = document.getElementById('btn-v225-insurance-wrap');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v225InsuranceWrapOpen;
      if (!shouldOpen && !v225InsuranceWrapOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('insurancewrap');
        if (v225VfxTurnoverOpen) window.toggleV225VfxTurnoverHUD(false);
      }
      v225InsuranceWrapOpen = shouldOpen;
      window.v225InsuranceWrapOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastV225IWOpener = openerEl;
        modal.style.display = 'flex';
        window.renderV225InsuranceWrapSvg();
        const closeBtn = document.getElementById('v225InsuranceWrapCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v225ShowToast('🛡️ Production Insurance COI/E&O & Wrap Variance HUD: ACTIVE [_]');
      } else {
        modal.style.display = 'none';
        if (lastV225IWOpener && typeof lastV225IWOpener.focus === 'function') lastV225IWOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    function _csvCellV225(val) {
      const s = String(val == null ? '' : val);
      return '"' + s.replace(/"/g, '""') + '"';
    }

    window.downloadV225VfxPullALE = function() {
      const st = V225_VFX_TURNOVER_STATE;
      const fps = Number(st.fps || 24);
      const lines = [
        'Heading',
        'FIELD_DELIM\\tTABS',
        'VIDEO_FORMAT\\t1080',
        'FPS\\t' + fps,
        '',
        'Column',
        'Name\\tTape\\tStart\\tEnd\\tTracks\\tVFX_Shot_ID\\tComplexity_Tier\\tHandles\\tColor_Space',
        '',
        'Data'
      ];
      (st.shot_specs || []).forEach((sh) => {
        const handlesStr = '+' + Number(sh.head_handle_frames || 8) + '/+' + Number(sh.tail_handle_frames || 8) + 'f';
        lines.push([
          sh.scene_title || sh.shot_id,
          sh.source_tape_name || 'A001C001',
          sh.source_tc_in || '01:00:00:00',
          sh.source_tc_out || '01:00:06:00',
          'V1',
          sh.shot_id,
          sh.complexity_tier,
          handlesStr,
          sh.working_colorspace || 'ACEScg / AP1 16-bit Half EXR'
        ].join('\\t'));
      });
      _v225DownloadBlob(lines.join('\\n') + '\\n', 'text/plain;charset=utf-8;', 'vfx_pull_list.ale', 'Downloaded vfx_pull_list.ale');
    };

    window.downloadV225ShotGridCSV = function() {
      const rows = [['shot_id', 'scene_index', 'scene_title', 'complexity_tier', 'vendor_department', 'cut_in_frame', 'cut_out_frame', 'head_handle_frames', 'tail_handle_frames', 'pull_start_frame', 'pull_end_frame', 'source_tc_in', 'source_tc_out', 'source_tape_name', 'plate_resolution', 'working_colorspace', 'estimated_mandays', 'blended_day_rate_usd', 'estimated_shot_cost_usd', 'delivery_milestone']];
      (V225_VFX_TURNOVER_STATE.shot_specs || []).forEach((sh) => {
        rows.push([
          sh.shot_id,
          sh.scene_index,
          sh.scene_title,
          sh.complexity_tier,
          sh.vendor_department,
          sh.cut_in_frame,
          sh.cut_out_frame,
          sh.head_handle_frames,
          sh.tail_handle_frames,
          sh.pull_start_frame,
          sh.pull_end_frame,
          sh.source_tc_in,
          sh.source_tc_out,
          sh.source_tape_name,
          sh.plate_resolution,
          sh.working_colorspace,
          sh.estimated_mandays,
          sh.blended_day_rate_usd,
          sh.estimated_shot_cost_usd,
          sh.delivery_milestone
        ]);
      });
      _v225DownloadBlob(rows.map((r) => r.map(_csvCellV225).join(',')).join('\\n') + '\\n', 'text/csv;charset=utf-8;', 'vfx_shotgrid_bids.csv', 'Downloaded vfx_shotgrid_bids.csv');
    };

    window.downloadV225VfxTurnoverJSON = function() {
      _v225DownloadBlob(
        JSON.stringify(V225_VFX_TURNOVER_STATE, null, 2),
        'application/json;charset=utf-8;',
        'vfx_turnover_manifest.json',
        'Downloaded vfx_turnover_manifest.json'
      );
    };

    window.downloadV225VfxTurnoverMD = function() {
      const st = V225_VFX_TURNOVER_STATE;
      const lines = [
        '# VFX Shot Turnover & Plate Pull Brief — ' + String(st.project_title || 'Omni Production'),
        '',
        '- **Total VFX Shots**: `' + Number(st.total_vfx_shots || 0) + '`',
        '- **Total Mandays**: `' + Number(st.total_mandays || 0).toFixed(1) + '`',
        '- **Vendor Bid vs AICP Cap**: `$' + Number(st.total_vendor_bid_usd || 0).toFixed(2) + '` / `$' + Number(st.aicp_vfx_allocation_usd || 0).toFixed(2) + '` (`' + (st.within_aicp_vfx_budget ? 'WITHIN CAP' : 'OVER CAP') + '`)',
        '- **Default Handles**: `+' + Number(st.default_handles_frames || 8) + 'f` head/tail',
        '',
        '## Per-Shot Turnover Matrix',
        '| Shot ID | Scene | Tier | Cut | Pull Range | Mandays | Bid USD |',
        '|---|---:|---|---|---|---:|---:|'
      ];
      (st.shot_specs || []).forEach((sh) => {
        lines.push('| `' + sh.shot_id + '` | SC' + String(sh.scene_index).padStart(2, '0') + ' | `' + sh.complexity_tier + '` | ' + sh.cut_in_frame + '–' + sh.cut_out_frame + ' | ' + sh.pull_start_frame + '–' + sh.pull_end_frame + ' | ' + Number(sh.estimated_mandays || 0).toFixed(1) + ' | $' + Number(sh.estimated_shot_cost_usd || 0).toFixed(2) + ' |');
      });
      _v225DownloadBlob(lines.join('\\n') + '\\n', 'text/markdown;charset=utf-8;', 'vfx_turnover_brief.md', 'Downloaded vfx_turnover_brief.md');
    };

    window.downloadV225InsuranceWrapJSON = function() {
      _v225DownloadBlob(
        JSON.stringify(V225_INSURANCE_WRAP_STATE, null, 2),
        'application/json;charset=utf-8;',
        'insurance_wrap_manifest.json',
        'Downloaded insurance_wrap_manifest.json'
      );
    };

    window.downloadV225WrapVarianceCSV = function() {
      const rows = [['category', 'owner', 'budgeted_usd', 'actual_committed_usd', 'variance_usd', 'variance_pct']];
      (V225_INSURANCE_WRAP_STATE.variance_lines || []).forEach((vl) => {
        rows.push([
          vl.category,
          vl.owner,
          vl.budgeted_usd,
          vl.actual_committed_usd,
          vl.variance_usd,
          vl.variance_pct
        ]);
      });
      _v225DownloadBlob(rows.map((r) => r.map(_csvCellV225).join(',')).join('\\n') + '\\n', 'text/csv;charset=utf-8;', 'wrap_actuals_variance.csv', 'Downloaded wrap_actuals_variance.csv');
    };

    window.downloadV225GuildCoiMD = function() {
      const st = V225_INSURANCE_WRAP_STATE;
      const lines = [
        '# Production Insurance COI/E&O, Guild Fringe & Wrap Checklist — ' + String(st.project_title || 'Omni Production'),
        '',
        '- **COI/E&O Cleared**: `' + (st.all_coi_eo_cleared ? 'ALL CLEARED' : 'OPEN BLOCKS') + '` (`' + Number(st.open_coi_blocks_count || 0) + '` open blocks)',
        '- **Total Guild Fringes**: `$' + Number(st.total_fringe_usd || 0).toFixed(2) + '`',
        '- **Budgeted vs Committed**: `$' + Number(st.total_budgeted_usd || 0).toFixed(2) + '` / `$' + Number(st.total_actual_committed_usd || 0).toFixed(2) + '`',
        '- **Net Variance**: `$' + Number(st.net_variance_usd || 0).toFixed(2) + '` (`' + Number(st.net_variance_pct || 0).toFixed(2) + '%` · `' + String(st.wrap_status || 'WITHIN_CONTINGENCY') + '`)',
        '',
        '## COI & E&O Endorsements',
        '| Policy | Limit USD | Premium USD | Additional Insured | Cleared |',
        '|---|---:|---:|---|---|'
      ];
      (st.coi_policies || []).forEach((c) => {
        lines.push('| `' + c.policy_type + '` | $' + Number(c.required_limit_usd || 0).toFixed(0) + ' | $' + Number(c.premium_estimate_usd || 0).toFixed(2) + ' | ' + String(c.additional_insured_entity || '') + ' | `' + (c.endorsement_cleared ? 'true' : 'false') + '` |');
      });
      lines.push('', '## Guild Signatory Fringes', '| Union | Scale Wages | P&H % | Tax % | Fringe USD |', '|---|---:|---:|---:|---:|');
      (st.guild_fringes || []).forEach((g) => {
        lines.push('| `' + g.union + '` | $' + Number(g.gross_scale_wages_usd || 0).toFixed(2) + ' | ' + Number(g.pension_health_rate_pct || 0).toFixed(1) + '% | ' + Number(g.payroll_tax_fringe_pct || 0).toFixed(1) + '% | $' + Number(g.fringe_total_usd || 0).toFixed(2) + ' |');
      });
      _v225DownloadBlob(lines.join('\\n') + '\\n', 'text/markdown;charset=utf-8;', 'guild_fringe_coi_checklist.md', 'Downloaded guild_fringe_coi_checklist.md');
    };

    window.initV225HUDs = function() {
      if (_v225Initialized) return;
      _v225Initialized = true;
      const vtModal = document.getElementById('v225VfxTurnoverModal');
      const iwModal = document.getElementById('v225InsuranceWrapModal');
      _v225TrapFocus(vtModal, () => toggleV225VfxTurnoverHUD(false));
      _v225TrapFocus(iwModal, () => toggleV225InsuranceWrapHUD(false));
      if (vtModal) {
        vtModal.addEventListener('click', (e) => {
          if (e.target === vtModal) toggleV225VfxTurnoverHUD(false);
        });
      }
      if (iwModal) {
        iwModal.addEventListener('click', (e) => {
          if (e.target === iwModal) toggleV225InsuranceWrapHUD(false);
        });
      }
      if (typeof window.registerHudCommand === 'function') {
        window.registerHudCommand(_v225CmdVT);
        window.registerHudCommand(_v225CmdIW);
      } else if (typeof V216_HUD_COMMANDS !== 'undefined' && Array.isArray(V216_HUD_COMMANDS)) {
        if (!V216_HUD_COMMANDS.some((c) => c.id === 'vfxturnover')) V216_HUD_COMMANDS.push(_v225CmdVT);
        if (!V216_HUD_COMMANDS.some((c) => c.id === 'insurancewrap')) V216_HUD_COMMANDS.push(_v225CmdIW);
      }
      if (typeof window.registerHudModal === 'function') {
        window.registerHudModal({
          id: 'vfxturnover',
          toggleFn: window.toggleV225VfxTurnoverHUD,
          closeFn: () => window.toggleV225VfxTurnoverHUD(false),
          isOpenFn: () => Boolean(window.v225VfxTurnoverOpen)
        });
        window.registerHudModal({
          id: 'insurancewrap',
          toggleFn: window.toggleV225InsuranceWrapHUD,
          closeFn: () => window.toggleV225InsuranceWrapHUD(false),
          isOpenFn: () => Boolean(window.v225InsuranceWrapOpen)
        });
      }
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = Number(evt && typeof evt === 'object' ? evt.sceneIndex : evt);
        if (!sIdx || Number.isNaN(sIdx)) return;
        if (window.v225VfxTurnoverOpen) {
          const vtSel = document.getElementById('v225-vfx-scene-select');
          if (vtSel && Array.from(vtSel.options).some((o) => o.value === String(sIdx)) && vtSel.value !== String(sIdx)) {
            vtSel.value = String(sIdx);
            window.renderV225VfxTurnoverSvg();
          }
        }
        if (window.v225InsuranceWrapOpen) {
          const wrapReadout = document.getElementById('v225-wrap-readout');
          if (wrapReadout) {
            const netUsd = Number(V225_INSURANCE_WRAP_STATE.net_variance_usd || 0);
            const netPct = Number(V225_INSURANCE_WRAP_STATE.net_variance_pct || 0);
            wrapReadout.textContent = 'SC' + String(sIdx).padStart(2, '0') + ' Active · Net Variance: ' + (netUsd >= 0 ? '+$' : '-$') + Math.abs(netUsd).toLocaleString('en-US', { maximumFractionDigits: 0 }) + ' (' + (netPct >= 0 ? '+' : '') + netPct.toFixed(2) + '%)';
          }
        }
      });
      window.renderV225VfxTurnoverSvg();
      window.renderV225InsuranceWrapSvg();
    };

    document.addEventListener('DOMContentLoaded', () => {
      if (typeof initV225HUDs === 'function') initV225HUDs();
    });
    """

    return (
        js_template
        .replace("__VFX_JSON__", vfx_json)
        .replace("__WRAP_JSON__", wrap_json)
    )


def build_v225_hud_bundle(
    bible: Any,
    scenes_payload: Any = None,
    output_dir: Optional[Any] = None,
) -> Dict[str, str]:
    """Builds Dark-Room Cinema v2.25.0 HUD bundle returning css, modals_html, scripts_html, and launcher buttons."""
    _ = output_dir
    vfx_state = synthesize_v225_vfx_turnover_state(bible, scenes_payload=scenes_payload)
    wrap_state = synthesize_v225_insurance_wrap_state(bible, scenes_payload=scenes_payload)

    btn_vfx_turnover = (
        '            <button type="button" class="btn-vfx" id="btn-v225-vfx-turnover" '
        'onclick="toggleV225VfxTurnoverHUD()" '
        'aria-label="VFX Shot Turnover, Handle-Pull ALE and ShotGrid Bid HUD [!]" '
        'aria-expanded="false" aria-controls="v225VfxTurnoverModal" '
        'title="VFX Shot Turnover &amp; Plate Pull List (!)">\n'
        '              🎞️ VFX Turnover [!]\n'
        '            </button>'
    )
    btn_insurance_wrap = (
        '            <button type="button" class="btn-aicp" id="btn-v225-insurance-wrap" '
        'onclick="toggleV225InsuranceWrapHUD()" '
        'aria-label="Production Insurance COI, E&amp;O, Guild Fringe and Wrap Variance HUD [_]" '
        'aria-expanded="false" aria-controls="v225InsuranceWrapModal" '
        'title="Insurance COI/E&amp;O, Guild Fringe &amp; Wrap Variance (_)">\n'
        '              🛡️ COI &amp; Wrap [_]\n'
        '            </button>'
    )

    modals_html = build_v225_hud_html(bible, scenes_data=scenes_payload, vfx_state=vfx_state, wrap_state=wrap_state)
    scripts_html = build_v225_hud_js(bible, scenes_data=scenes_payload, vfx_state=vfx_state, wrap_state=wrap_state)

    return {
        "css": build_v225_hud_css(),
        "modals_html": modals_html,
        "scripts_html": scripts_html,
        "html": modals_html,
        "js": scripts_html,
        "btn_vfx_turnover": btn_vfx_turnover,
        "btn_insurance_wrap": btn_insurance_wrap,
    }


__all__ = [
    "synthesize_v225_vfx_turnover_state",
    "synthesize_v225_insurance_wrap_state",
    "build_v225_hud_css",
    "build_v225_hud_html",
    "build_v225_hud_js",
    "build_v225_hud_bundle",
]
