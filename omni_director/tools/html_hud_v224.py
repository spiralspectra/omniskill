"""Modular v2.24.0 Dark-Room Cinema HUD Components (PM-FEAT-047 & PM-FEAT-048).

Provides Python 3.11+ builders for:
1. PM-FEAT-047: Commercial Rights, Legal Disclaimer Supers & Music/Talent Clearance (#v224RightsClaimsModal, [$] hotkey)
2. PM-FEAT-048: Set Power Load, DMX512 Patching & Carbon Sustainability Telemetry (#v224PowerDmxModal, [*] hotkey)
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


def _lazy_compile_rights_claims(bible: Any) -> Dict[str, Any]:
    """Invokes backend PM-FEAT-047 Rights & Claims compiler if available."""
    try:
        from omni_director.tools.rights_claims_clearance import compile_rights_claims_manifest

        compiled = _to_plain(compile_rights_claims_manifest(bible))
        if isinstance(compiled, dict) and compiled.get("scene_clearances"):
            return compiled
    except Exception:
        pass
    return {}


def _lazy_compile_power_dmx(bible: Any) -> Dict[str, Any]:
    """Invokes backend PM-FEAT-048 Power, DMX512 & Carbon compiler if available."""
    try:
        from omni_director.tools.power_dmx_sustainability import compile_power_dmx_manifest

        compiled = _to_plain(compile_power_dmx_manifest(bible))
        if isinstance(compiled, dict) and compiled.get("scene_specs"):
            return compiled
    except Exception:
        pass
    return {}


def synthesize_v224_rights_claims_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_rights: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-047 Commercial Rights & Legal Supers state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    domain_arch = str(
        _to_plain(_get_field(bible, "domain_archetype", "architectural_sanctuary"))
        or "architectural_sanctuary"
    ).lower()

    raw_existing = (
        existing_rights
        or _get_field(bible, "master_rights_claims", None)
        or _get_field(bible, "rights_claims_manifest", None)
    )
    plain = _to_plain(raw_existing)
    if not isinstance(plain, dict) or not plain.get("scene_clearances"):
        compiled = _lazy_compile_rights_claims(bible)
        if compiled:
            plain = compiled
        else:
            plain = {}

    if plain and plain.get("scene_clearances"):
        result = dict(plain)
        result.setdefault("project_title", project_title)
        result.setdefault("domain_archetype", domain_arch)
        result.setdefault("regulatory_body", "FTC / Clearcast / ASA")
        result.setdefault("fps", 24)
        result["rights_sha256"] = str(
            result.get("rights_sha256")
            or _sha256_hex(f"rights:{project_title}:{result.get('compliance_token', '')}")
        )
        return result

    scenes = _normalize_scene_list(bible, scenes_payload)
    scene_clearances: List[Dict[str, Any]] = []
    for idx, sc in enumerate(scenes):
        s_idx = int(sc.get("scene_index") or (idx + 1))
        s_title = str(sc.get("scene_title") or f"Scene {s_idx}")
        claim_text = "Dramatization shown. Features and specifications illustrative."
        word_count = len(claim_text.split())
        req_hold = round(max(2.0, (word_count / 3.0) + 1.0), 2)
        alloc_hold = round(req_hold + 0.7, 2)
        disc = {
            "super_id": f"SUP_SC{s_idx:02d}_01",
            "scene_index": s_idx,
            "claim_text": claim_text,
            "substantiation_doc_ref": f"SUBST-OMNI-{s_idx:02d}",
            "risk_tier": "low_observational",
            "word_count": word_count,
            "required_min_hold_sec": req_hold,
            "allocated_hold_sec": alloc_hold,
            "font_height_pct_frame": 3.0,
            "rendered_px_1080p": 32.4,
            "readability_passed": True,
            "approval_status": "cleared",
        }
        scene_clearances.append(
            {
                "scene_index": s_idx,
                "scene_title": s_title,
                "regulatory_framework": "FTC / Clearcast / ASA",
                "disclaimers": [disc],
                "talent_rights_refs": ["Principal Talent (Composite)"],
                "music_cue_id": "CUE_01",
                "hold_time_deficit_sec": 0.0,
                "clearance_status": "cleared",
                "rights_token": f"[RIGHTS_CLAIMS: SC{s_idx:02d} | sup=1/1 | hold={alloc_hold:.2f}s/{req_hold:.2f}s | status=cleared]",
            }
        )

    talent_rights = [
        {
            "talent_role": "Principal Talent (Composite)",
            "union_status": "Non-Union / AI Composite Disclosure",
            "territories": ["global_digital", "north_america_broadcast", "eu_uk_clearcast"],
            "term_months": 24,
            "expiry_date": "2028-12-31",
            "buyout_fee_usd": 2500.0,
            "c2pa_consent_aligned": True,
        }
    ]
    music_licenses = [
        {
            "cue_id": "CUE_01",
            "cue_title": "Omni Original Score",
            "rights_type": "original_commissioned_work_for_hire",
            "master_owner": "Omni Production Studio",
            "publisher": "Omni Score Publishing",
            "pro_society": "ASCAP",
            "territories": ["global_digital", "north_america_broadcast", "eu_uk_clearcast"],
            "term_months": 24,
            "sync_fee_usd": 1500.0,
            "master_fee_usd": 1500.0,
            "cleared": True,
        }
    ]
    total_claims = len(scene_clearances)
    return {
        "project_title": project_title,
        "manifest_version": "2.24.0",
        "domain_archetype": domain_arch,
        "regulatory_body": "FTC / Clearcast / ASA",
        "total_claims_count": total_claims,
        "readable_supers_count": total_claims,
        "blocked_scenes_count": 0,
        "total_talent_buyout_usd": 2500.0,
        "total_music_licensing_usd": 3000.0,
        "earliest_expiry_date": "2028-12-31",
        "talent_rights": talent_rights,
        "music_licenses": music_licenses,
        "scene_clearances": scene_clearances,
        "compliance_token": f"[RIGHTS_CLAIMS_MASTER: claims={total_claims} | readable={total_claims}/{total_claims} | blocked=0 | buyout=$5500 | exp=2028-12-31]",
        "fps": 24,
        "rights_sha256": _sha256_hex(f"rights:{project_title}:{total_claims}"),
    }


def synthesize_v224_power_dmx_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_power: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-048 Power, DMX512 & Carbon Telemetry state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    domain_arch = str(
        _to_plain(_get_field(bible, "domain_archetype", "architectural_sanctuary"))
        or "architectural_sanctuary"
    ).lower()

    raw_existing = (
        existing_power
        or _get_field(bible, "master_power_dmx", None)
        or _get_field(bible, "power_dmx_manifest", None)
    )
    plain = _to_plain(raw_existing)
    if not isinstance(plain, dict) or not plain.get("scene_specs"):
        compiled = _lazy_compile_power_dmx(bible)
        if compiled:
            plain = compiled
        else:
            plain = {}

    if plain and plain.get("scene_specs"):
        result = dict(plain)
        result.setdefault("project_title", project_title)
        result.setdefault("domain_archetype", domain_arch)
        result.setdefault("fps", 24)
        result["power_dmx_sha256"] = str(
            result.get("power_dmx_sha256")
            or _sha256_hex(f"power:{project_title}:{result.get('sustainability_token', '')}")
        )
        return result

    scenes = _normalize_scene_list(bible, scenes_payload)
    scene_specs: List[Dict[str, Any]] = []
    total_kwh = 0.0
    total_co2 = 0.0
    diesel_total = 0.0

    for idx, sc in enumerate(scenes):
        s_idx = int(sc.get("scene_index") or (idx + 1))
        s_title = str(sc.get("scene_title") or f"Scene {s_idx}")
        patches = [
            {
                "fixture_id": f"FX_SC{s_idx:02d}_01",
                "fixture_name": "ARRI SkyPanel S60-C (Key)",
                "scene_index": s_idx,
                "dmx_universe": 1,
                "start_channel": 1 + (idx * 48) % 400,
                "channel_footprint": 16,
                "end_channel": 16 + (idx * 48) % 400,
                "protocol": "dmx512_a_5pin",
                "watt_draw": 420.0,
                "assigned_phase_leg": "A",
            },
            {
                "fixture_id": f"FX_SC{s_idx:02d}_02",
                "fixture_name": "Creamsource Vortex8 (Fill)",
                "scene_index": s_idx,
                "dmx_universe": 1,
                "start_channel": 17 + (idx * 48) % 400,
                "channel_footprint": 16,
                "end_channel": 32 + (idx * 48) % 400,
                "protocol": "dmx512_a_5pin",
                "watt_draw": 650.0,
                "assigned_phase_leg": "B",
            },
            {
                "fixture_id": f"FX_SC{s_idx:02d}_03",
                "fixture_name": "Astera Titan Tube Set (Rim)",
                "scene_index": s_idx,
                "dmx_universe": 1,
                "start_channel": 33 + (idx * 48) % 400,
                "channel_footprint": 16,
                "end_channel": 48 + (idx * 48) % 400,
                "protocol": "crmx_wireless",
                "watt_draw": 288.0,
                "assigned_phase_leg": "C",
            },
        ]
        lighting_w = 1358.0
        moco_w = 1200.0
        total_w = lighting_w + moco_w
        kwh = round((total_w / 1000.0) * 2.0, 3)
        co2 = round(kwh * 0.08, 3)
        diesel = round(kwh * 0.78, 3)
        total_kwh += kwh
        total_co2 += co2
        diesel_total += diesel
        scene_specs.append(
            {
                "scene_index": s_idx,
                "scene_title": s_title,
                "voltage_system": "v208_three_phase_wye",
                "power_source": "bess_lithium_battery",
                "lighting_watts": lighting_w,
                "vp_led_watts": 0.0,
                "moco_aux_watts": moco_w,
                "total_watts": total_w,
                "phase_balance": {
                    "leg_a_amps": 7.9,
                    "leg_b_amps": 7.4,
                    "leg_c_amps": 7.1,
                    "neutral_estimate_amps": 0.7,
                    "phase_imbalance_pct": 5.3,
                    "total_kva": 2.69,
                    "nec_80pct_headroom_pct": 90.1,
                    "breaker_safe": True,
                },
                "dmx_patches": patches,
                "dmx_collision_count": 0,
                "scene_kwh": kwh,
                "scene_co2e_kg": co2,
                "power_dmx_token": f"[POWER_DMX: SC{s_idx:02d} | 2.69kVA | A/B/C=7.9/7.4/7.1A | NEC=90.1% | dmx_col=0]",
            }
        )

    savings_pct = round(((diesel_total - total_co2) / diesel_total * 100.0) if diesel_total else 89.7, 2)
    return {
        "project_title": project_title,
        "manifest_version": "2.24.0",
        "domain_archetype": domain_arch,
        "primary_power_source": "bess_lithium_battery",
        "recommended_generator_kva": 15.0,
        "bess_battery_kwh": 40.0,
        "total_kwh": round(total_kwh, 3),
        "total_co2e_kg": round(total_co2, 3),
        "co2e_per_finished_second": round(total_co2 / max(1.0, len(scene_specs) * 6.0), 4),
        "diesel_baseline_co2e_kg": round(diesel_total, 3),
        "carbon_savings_pct": savings_pct,
        "green_certification_tier": "ema_gold_seal",
        "dmx_universes_used": 1,
        "total_dmx_collisions": 0,
        "all_phases_nec_safe": True,
        "scene_specs": scene_specs,
        "sustainability_token": f"[POWER_DMX_MASTER: kwh={total_kwh:.2f} | co2e={total_co2:.2f}kg | savings={savings_pct:.1f}%]",
        "fps": 24,
        "power_dmx_sha256": _sha256_hex(f"power:{project_title}:{len(scene_specs)}"),
    }


def build_v224_hud_css() -> str:
    """Builds scoped dark-room cinema CSS for #v224RightsClaimsModal and #v224PowerDmxModal."""
    return """
    /* v2.24.0 Commercial Rights/Claims (PM-FEAT-047) & Power/DMX/Sustainability (PM-FEAT-048) HUDs */
    #v224RightsClaimsModal,
    #v224PowerDmxModal {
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
    .v224-modal-card {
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
    .v224-modal-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 14px 20px;
      background: #141722;
      border-bottom: 1px solid #334155;
    }
    .v224-modal-title {
      margin: 0;
      font-family: 'Space Grotesk', sans-serif;
      font-size: 16px;
      font-weight: 700;
      color: #F8FAFC;
    }
    .v224-modal-sub {
      display: block;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      color: #CBD5E1;
      margin-top: 2px;
    }
    .v224-close-btn {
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
    .v224-close-btn:hover {
      background: #334155;
      border-color: #38BDF8;
    }
    .v224-close-btn:focus-visible {
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    .v224-modal-body {
      padding: 18px 20px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    .v224-kpi-row {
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
    .v224-badge-group {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .v224-badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 999px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      font-weight: 700;
    }
    .v224-badge-pass {
      background: #064E3B;
      color: #A7F3D0;
      border: 1px solid #10B981;
    }
    .v224-badge-info {
      background: #0C4A6E;
      color: #E0F2FE;
      border: 1px solid #38BDF8;
    }
    .v224-badge-warn {
      background: #78350F;
      color: #FDE68A;
      border: 1px solid #F59E0B;
    }
    .v224-badge-fail {
      background: #7F1D1D;
      color: #FECACA;
      border: 1px solid #EF4444;
    }
    .v224-code {
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
      color: #E2E8F0;
    }
    .v224-sub {
      font-size: 11.5px;
      color: #E2E8F0;
    }
    .v224-section-title {
      margin: 4px 0 0;
      font-family: 'Space Grotesk', sans-serif;
      font-size: 13px;
      font-weight: 700;
      color: #BAE6FD;
    }
    .v224-svg-frame {
      background: #05070B;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .v224-svg-frame svg {
      width: 100%;
      height: auto;
      display: block;
      border-radius: 4px;
    }
    .v224-controls-bar {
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
    .v224-ctrl-group {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
    }
    .v224-select {
      min-height: 44px;
      background: #141722;
      color: #F8FAFC;
      border: 1px solid #475569;
      border-radius: 5px;
      padding: 6px 10px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
    }
    .v224-grid-2 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
      gap: 12px;
    }
    .v224-panel {
      background: #141722;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      overflow-x: auto;
    }
    .v224-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
    }
    .v224-table th,
    .v224-table td {
      border: 1px solid #334155;
      padding: 8px 10px;
      text-align: left;
      vertical-align: top;
    }
    .v224-table th {
      background: #1E293B;
      color: #F8FAFC;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
    }
    .v224-row-active {
      background: rgba(56, 189, 248, 0.14);
      outline: 1px solid #38BDF8;
    }
    .v224-actions-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      justify-content: flex-end;
      align-items: center;
    }
    .v224-dl-btn {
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
    .v224-dl-btn:hover {
      background: #0284C7;
    }
    .v224-select:focus-visible,
    .v224-dl-btn:focus-visible {
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    @media (prefers-reduced-motion: reduce) {
      #v224RightsClaimsModal *,
      #v224PowerDmxModal * {
        transition: none !important;
      }
    }
    """


def build_v224_hud_html(
    bible: Any,
    scenes_data: Any = None,
    rights_state: Optional[Dict[str, Any]] = None,
    power_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds HTML modal markup for #v224RightsClaimsModal and #v224PowerDmxModal."""
    if rights_state is None:
        rights_state = synthesize_v224_rights_claims_state(bible, scenes_payload=scenes_data)
    if power_state is None:
        power_state = synthesize_v224_power_dmx_state(bible, scenes_payload=scenes_data)

    # PM-FEAT-047 Rights & Claims Prep
    sc_clearances = rights_state.get("scene_clearances") or []
    rights_scene_opts = '<option value="all">All Scenes (Overview)</option>\n' + "\n".join(
        f'<option value="{int(s["scene_index"])}">SC{int(s["scene_index"]):02d} — {html_escape(str(s.get("scene_title", "")))}</option>'
        for s in sc_clearances
    )
    total_claims = int(rights_state.get("total_claims_count", 0))
    readable_claims = int(rights_state.get("readable_supers_count", 0))
    blocked_cnt = int(rights_state.get("blocked_scenes_count", 0))
    rights_read_cls = "v224-badge-pass" if blocked_cnt == 0 and readable_claims >= total_claims else "v224-badge-fail"

    talent_rows: List[str] = []
    for t in rights_state.get("talent_rights") or []:
        terrs = ", ".join(str(x).replace("_", " ").upper() for x in (t.get("territories") or []))
        c2pa_ok = bool(t.get("c2pa_consent_aligned", True))
        c2pa_cls = "v224-badge-pass" if c2pa_ok else "v224-badge-warn"
        c2pa_lbl = "C2PA ALIGNED" if c2pa_ok else "EXPIRY MISMATCH"
        talent_rows.append(
            f"<tr>"
            f"<td><strong>{html_escape(str(t.get('talent_role', '')))}</strong><div class=\"v224-sub\">{html_escape(str(t.get('union_status', '')))}</div></td>"
            f"<td><span class=\"v224-sub\">{html_escape(terrs)}</span></td>"
            f"<td><code class=\"v224-code\">{int(t.get('term_months', 12))}m · exp {html_escape(str(t.get('expiry_date', '')))}</code></td>"
            f"<td><code class=\"v224-code\">${float(t.get('buyout_fee_usd', 0.0)):,.0f}</code></td>"
            f"<td><span class=\"v224-badge {c2pa_cls}\">{c2pa_lbl}</span></td>"
            f"</tr>"
        )
    talent_tbody_html = "\n".join(talent_rows)

    music_rows: List[str] = []
    for m in rights_state.get("music_licenses") or []:
        cleared = bool(m.get("cleared", True))
        m_cls = "v224-badge-pass" if cleared else "v224-badge-fail"
        total_fee = float(m.get("sync_fee_usd", 0.0)) + float(m.get("master_fee_usd", 0.0))
        music_rows.append(
            f"<tr>"
            f"<td><strong class=\"v224-code\">{html_escape(str(m.get('cue_id', 'CUE_01')))}</strong><div class=\"v224-sub\">{html_escape(str(m.get('cue_title', '')))}</div></td>"
            f"<td><span class=\"v224-sub\">{html_escape(str(m.get('rights_type', '')).replace('_', ' '))}</span><div class=\"v224-sub\">PRO: {html_escape(str(m.get('pro_society', 'ASCAP')))}</div></td>"
            f"<td><span class=\"v224-sub\">{html_escape(str(m.get('master_owner', '')))} / {html_escape(str(m.get('publisher', '')))}</span></td>"
            f"<td><code class=\"v224-code\">${total_fee:,.0f}</code></td>"
            f"<td><span class=\"v224-badge {m_cls}\">{'CLEARED' if cleared else 'PENDING'}</span></td>"
            f"</tr>"
        )
    music_tbody_html = "\n".join(music_rows)

    supers_rows: List[str] = []
    for sc in sc_clearances:
        s_idx = int(sc.get("scene_index", 1))
        for d in sc.get("disclaimers") or []:
            st_val = str(d.get("approval_status", "cleared"))
            st_cls = "v224-badge-pass" if st_val == "cleared" else ("v224-badge-warn" if st_val == "pending_legal_review" else "v224-badge-fail")
            supers_rows.append(
                f'<tr data-v224-rights-scene="{s_idx}">'
                f'<td><strong class="v224-code">SC{s_idx:02d}</strong><div class="v224-sub">{html_escape(str(d.get("super_id", "")))}</div></td>'
                f'<td><span class="v224-sub">{html_escape(str(d.get("claim_text", "")))}</span><div class="v224-sub">Ref: <code class="v224-code">{html_escape(str(d.get("substantiation_doc_ref", "")))}</code></div></td>'
                f'<td><code class="v224-code">{float(d.get("allocated_hold_sec", 0.0)):.2f}s / {float(d.get("required_min_hold_sec", 2.0)):.2f}s</code></td>'
                f'<td><code class="v224-code">{float(d.get("rendered_px_1080p", 32.4)):.1f}px ({float(d.get("font_height_pct_frame", 3.0)):.1f}%)</code></td>'
                f'<td><span class="v224-badge {st_cls}">{html_escape(st_val.upper())}</span></td>'
                f'</tr>'
            )
    supers_tbody_html = "\n".join(supers_rows)

    # PM-FEAT-048 Power, DMX512 & Sustainability Prep
    sc_power = power_state.get("scene_specs") or []
    power_scene_opts = "\n".join(
        f'<option value="{int(s["scene_index"])}">SC{int(s["scene_index"]):02d} — {html_escape(str(s.get("scene_title", "")))}</option>'
        for s in sc_power
    )
    nec_safe = bool(power_state.get("all_phases_nec_safe", True))
    nec_cls = "v224-badge-pass" if nec_safe else "v224-badge-fail"
    dmx_cols = int(power_state.get("total_dmx_collisions", 0))
    dmx_cls = "v224-badge-pass" if dmx_cols == 0 else "v224-badge-fail"
    cert_raw = str(power_state.get("green_certification_tier", "ema_gold_seal"))
    cert_label = cert_raw.replace("_", " ").upper()
    cert_cls = "v224-badge-pass" if "unrated" not in cert_raw else "v224-badge-warn"
    src_label = str(power_state.get("primary_power_source", "bess_lithium_battery")).replace("_", " ").upper()

    dmx_rows: List[str] = []
    for sc in sc_power:
        s_idx = int(sc.get("scene_index", 1))
        for p in sc.get("dmx_patches") or []:
            dmx_rows.append(
                f'<tr data-v224-power-scene="{s_idx}">'
                f'<td><strong class="v224-code">SC{s_idx:02d}</strong><div class="v224-sub">{html_escape(str(p.get("fixture_id", "")))}</div></td>'
                f'<td>{html_escape(str(p.get("fixture_name", "")))}</td>'
                f'<td><code class="v224-code">U{int(p.get("dmx_universe", 1))} · Ch {int(p.get("start_channel", 1)):03d}–{int(p.get("end_channel", 16)):03d} ({int(p.get("channel_footprint", 16))}ch)</code></td>'
                f'<td><span class="v224-badge v224-badge-info">{html_escape(str(p.get("protocol", "")).upper())}</span></td>'
                f'<td><code class="v224-code">{float(p.get("watt_draw", 0.0)):.0f}W · Leg {html_escape(str(p.get("assigned_phase_leg", "A")))}</code></td>'
                f'</tr>'
            )
    dmx_tbody_html = "\n".join(dmx_rows)

    return f"""
<!-- v2.24.0 PM-FEAT-047: Commercial Rights, Legal Disclaimer Supers & Music/Talent Clearance HUD -->
<div id="v224RightsClaimsModal" role="dialog" aria-modal="true" aria-labelledby="v224RightsClaimsTitle" tabindex="-1">
  <div class="v224-modal-card">
    <div class="v224-modal-header">
      <div>
        <h2 id="v224RightsClaimsTitle" class="v224-modal-title">Commercial Rights, Legal Supers &amp; Music/Talent Clearance</h2>
        <span class="v224-modal-sub">{html_escape(str(rights_state["project_title"]))} · Clearcast/FTC Readability Gate (&ge; 30.0px @ 1080p) · C2PA Consent Alignment [$]</span>
      </div>
      <button type="button" class="v224-close-btn" id="v224RightsClaimsCloseBtn" onclick="toggleV224RightsClaimsHUD(false)" aria-label="Close Commercial Rights, Legal Supers and Clearance HUD">Close [Esc]</button>
    </div>
    <div class="v224-modal-body">
      <div class="v224-kpi-row">
        <div class="v224-badge-group">
          <span class="v224-badge v224-badge-info" id="v224-rights-framework-badge">BLA: {html_escape(str(rights_state.get("regulatory_body", "FTC / Clearcast / ASA")))}</span>
          <span class="v224-badge {rights_read_cls}" id="v224-rights-readable-badge">Readable Supers: {readable_claims}/{total_claims} (&ge; 30px)</span>
          <span class="v224-badge {'v224-badge-pass' if blocked_cnt == 0 else 'v224-badge-fail'}" id="v224-rights-blocked-badge">Blocked Scenes: {blocked_cnt}</span>
          <span class="v224-badge v224-badge-info">Buyout + Sync: ${float(rights_state.get("total_talent_buyout_usd", 0.0)) + float(rights_state.get("total_music_licensing_usd", 0.0)):,.0f}</span>
          <span class="v224-badge v224-badge-pass">Earliest Expiry: {html_escape(str(rights_state.get("earliest_expiry_date", "2028-12-31")))}</span>
        </div>
        <span class="v224-sub">SHA-256: <strong class="v224-code">{html_escape(str(rights_state.get("rights_sha256", ""))[:14])}</strong></span>
      </div>

      <h3 class="v224-section-title">Clearcast / FTC Disclaimer Hold-Time &amp; 1080p Readability Telemetry</h3>
      <div class="v224-svg-frame">
        <div class="v224-controls-bar">
          <div class="v224-ctrl-group">
            <label for="v224-rights-scene-select" class="v224-sub"><strong>Scene Focus:</strong></label>
            <select id="v224-rights-scene-select" class="v224-select" onchange="renderV224RightsClaimsSvg()">
              {rights_scene_opts}
            </select>
          </div>
          <span class="v224-code" id="v224-rights-readout" aria-live="polite">{readable_claims}/{total_claims} Supers Cleared · {html_escape(str(rights_state.get("regulatory_body", "")))}</span>
        </div>
        <svg id="v224-rights-claims-svg" viewBox="0 0 920 295" role="img" aria-label="Clearcast and FTC Disclaimer Hold Duration vs Required Minimum Hold and 1080p Pixel Height Gate"></svg>
      </div>

      <div class="v224-grid-2">
        <div class="v224-panel">
          <h3 class="v224-section-title">Talent Usage Buyout &amp; C2PA Expiry Alignment</h3>
          <table class="v224-table" aria-label="Talent Usage Buyout and C2PA Consent Alignment Table">
            <thead>
              <tr>
                <th>Talent / Union</th>
                <th>Territories</th>
                <th>Term / Expiry</th>
                <th>Buyout</th>
                <th>C2PA</th>
              </tr>
            </thead>
            <tbody id="v224-talent-tbody">
              {talent_tbody_html}
            </tbody>
          </table>
        </div>
        <div class="v224-panel">
          <h3 class="v224-section-title">Music Sync &amp; Master Cue Licensing Status</h3>
          <table class="v224-table" aria-label="Music Sync and Master Cue Licensing Table">
            <thead>
              <tr>
                <th>Cue</th>
                <th>Rights / PRO</th>
                <th>Master / Pub</th>
                <th>Fee</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody id="v224-music-tbody">
              {music_tbody_html}
            </tbody>
          </table>
        </div>
      </div>

      <h3 class="v224-section-title">Per-Scene Legal Disclaimer Supers Clearance Matrix</h3>
      <table class="v224-table" aria-label="Per-Scene Legal Disclaimer Supers Clearance Matrix">
        <thead>
          <tr>
            <th>Scene / Super</th>
            <th>Disclaimer Claim &amp; Substantiation</th>
            <th>Hold (Alloc / Min)</th>
            <th>1080p Height</th>
            <th>Clearance</th>
          </tr>
        </thead>
        <tbody id="v224-supers-tbody">
          {supers_tbody_html}
        </tbody>
      </table>

      <div class="v224-actions-row">
        <button type="button" class="v224-dl-btn" id="btn-dl-v224-rights-json" onclick="downloadV224RightsClaimsJSON()">⤓ rights_claims_manifest.json</button>
        <button type="button" class="v224-dl-btn" id="btn-dl-v224-supers-csv" onclick="downloadV224LegalSupersCSV()">⤓ legal_supers_clearance.csv</button>
        <button type="button" class="v224-dl-btn" id="btn-dl-v224-music-talent-csv" onclick="downloadV224MusicTalentCSV()">⤓ music_talent_licensing_schedule.csv</button>
        <button type="button" class="v224-dl-btn" id="btn-dl-v224-bla-md" onclick="downloadV224BlaClearcastMD()">⤓ bla_clearcast_compliance_report.md</button>
      </div>
    </div>
  </div>
</div>

<!-- v2.24.0 PM-FEAT-048: Set Power Load, DMX512 Patching & Carbon Sustainability Telemetry HUD -->
<div id="v224PowerDmxModal" role="dialog" aria-modal="true" aria-labelledby="v224PowerDmxTitle" tabindex="-1">
  <div class="v224-modal-card">
    <div class="v224-modal-header">
      <div>
        <h2 id="v224PowerDmxTitle" class="v224-modal-title">Set Power Load, DMX512 Patching &amp; Carbon Sustainability Telemetry</h2>
        <span class="v224-modal-sub">{html_escape(str(power_state["project_title"]))} · 3-Phase Leg Balance, NEC 80% Headroom, DMX512 Universes &amp; BAFTA Albert / EMA Carbon Audit [*]</span>
      </div>
      <button type="button" class="v224-close-btn" id="v224PowerDmxCloseBtn" onclick="toggleV224PowerDmxHUD(false)" aria-label="Close Set Power Load, DMX512 Patching and Sustainability HUD">Close [Esc]</button>
    </div>
    <div class="v224-modal-body">
      <div class="v224-kpi-row">
        <div class="v224-badge-group">
          <span class="v224-badge v224-badge-info" id="v224-power-source-badge">Source: {html_escape(src_label)}</span>
          <span class="v224-badge {nec_cls}" id="v224-nec-safe-badge">NEC 80% Breaker: {'SAFE' if nec_safe else 'OVERLOAD'}</span>
          <span class="v224-badge {dmx_cls}" id="v224-dmx-col-badge">DMX512 Collisions: {dmx_cols} ({int(power_state.get("dmx_universes_used", 1))}U)</span>
          <span class="v224-badge {cert_cls}" id="v224-green-cert-badge">{html_escape(cert_label)} · -{float(power_state.get("carbon_savings_pct", 0.0)):.1f}% CO2e</span>
          <span class="v224-badge v224-badge-info">Gen/BESS: {float(power_state.get("recommended_generator_kva", 15.0)):.1f} kVA / {float(power_state.get("bess_battery_kwh", 40.0)):.0f} kWh</span>
        </div>
        <span class="v224-sub">SHA-256: <strong class="v224-code">{html_escape(str(power_state.get("power_dmx_sha256", ""))[:14])}</strong></span>
      </div>

      <h3 class="v224-section-title">3-Phase Leg A/B/C + Neutral Load Balance, NEC 80% Headroom &amp; Carbon Savings</h3>
      <div class="v224-svg-frame">
        <div class="v224-controls-bar">
          <div class="v224-ctrl-group">
            <label for="v224-power-scene-select" class="v224-sub"><strong>Scene Rig:</strong></label>
            <select id="v224-power-scene-select" class="v224-select" onchange="renderV224PowerDmxSvg()">
              {power_scene_opts}
            </select>
          </div>
          <span class="v224-code" id="v224-power-readout" aria-live="polite">Total {float(power_state.get("total_kwh", 0.0)):.2f} kWh · {float(power_state.get("total_co2e_kg", 0.0)):.2f} kgCO2e vs {float(power_state.get("diesel_baseline_co2e_kg", 0.0)):.2f} kg Diesel</span>
        </div>
        <svg id="v224-power-dmx-svg" viewBox="0 0 920 300" role="img" aria-label="3-Phase Leg A B C and Neutral Load Balance Meter, NEC 80 Percent Headroom Indicator, and Carbon Savings vs Diesel Baseline"></svg>
      </div>

      <h3 class="v224-section-title">Conflict-Free DMX512 Universe &amp; Channel Patch Map</h3>
      <table class="v224-table" aria-label="Conflict-Free DMX512 Universe and Channel Patch Map">
        <thead>
          <tr>
            <th>Scene / Fixture ID</th>
            <th>Fixture</th>
            <th>DMX Universe &amp; Address</th>
            <th>Protocol</th>
            <th>Load &amp; Phase Leg</th>
          </tr>
        </thead>
        <tbody id="v224-dmx-patch-tbody">
          {dmx_tbody_html}
        </tbody>
      </table>

      <div class="v224-actions-row">
        <button type="button" class="v224-dl-btn" id="btn-dl-v224-power-json" onclick="downloadV224PowerDmxJSON()">⤓ power_dmx_sustainability.json</button>
        <button type="button" class="v224-dl-btn" id="btn-dl-v224-dmx-csv" onclick="downloadV224DmxPatchCSV()">⤓ dmx512_universe_patch.csv</button>
        <button type="button" class="v224-dl-btn" id="btn-dl-v224-phase-csv" onclick="downloadV224PowerPhaseCSV()">⤓ power_load_phase_schedule.csv</button>
        <button type="button" class="v224-dl-btn" id="btn-dl-v224-carbon-md" onclick="downloadV224CarbonAuditMD()">⤓ green_production_carbon_audit.md</button>
      </div>
    </div>
  </div>
</div>
"""


def build_v224_hud_js(
    bible: Any,
    scenes_data: Any = None,
    rights_state: Optional[Dict[str, Any]] = None,
    power_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds interactive JS state, SVG renderers, focus trap, registry hooks, playhead sync & downloads for v2.24.0 HUDs."""
    if rights_state is None:
        rights_state = synthesize_v224_rights_claims_state(bible, scenes_payload=scenes_data)
    if power_state is None:
        power_state = synthesize_v224_power_dmx_state(bible, scenes_payload=scenes_data)

    rights_json = _escape_json_for_script(rights_state)
    power_json = _escape_json_for_script(power_state)

    js_template = """
    // v2.24.0 Commercial Rights/Claims (PM-FEAT-047) & Set Power/DMX/Carbon Sustainability (PM-FEAT-048)
    const V224_RIGHTS_CLAIMS_STATE = __RIGHTS_JSON__;
    const V224_POWER_DMX_STATE = __POWER_JSON__;
    window.V224_RIGHTS_CLAIMS_STATE = V224_RIGHTS_CLAIMS_STATE;
    window.V224_POWER_DMX_STATE = V224_POWER_DMX_STATE;

    let v224RightsClaimsOpen = false;
    window.v224RightsClaimsOpen = false;
    let lastV224RCOpener = null;

    let v224PowerDmxOpen = false;
    window.v224PowerDmxOpen = false;
    let lastV224PDOpener = null;
    let _v224Initialized = false;

    const _v224CmdRC = { id: 'rightsclaims', name: 'Commercial Rights, Legal Supers & Licensing', dept: 'Prep', key: '$', fn: 'toggleV224RightsClaimsHUD' };
    const _v224CmdPD = { id: 'powerdmx', name: 'Set Power Load, DMX512 & Sustainability', dept: 'Camera', key: '*', fn: 'toggleV224PowerDmxHUD' };
    if (typeof window.registerHudCommand === 'function') {
      window.registerHudCommand(_v224CmdRC);
      window.registerHudCommand(_v224CmdPD);
    } else if (typeof V216_HUD_COMMANDS !== 'undefined' && Array.isArray(V216_HUD_COMMANDS)) {
      if (!V216_HUD_COMMANDS.some((c) => c.id === 'rightsclaims')) V216_HUD_COMMANDS.push(_v224CmdRC);
      if (!V216_HUD_COMMANDS.some((c) => c.id === 'powerdmx')) V216_HUD_COMMANDS.push(_v224CmdPD);
    }

    function _v224ShowToast(msg, type) {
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

    function _v224DownloadBlob(content, mime, filename, toastMsg) {
      const blob = new Blob([content], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      _v224ShowToast(toastMsg);
    }

    function _v224SvgEl(tag, attrs) {
      const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
      Object.keys(attrs || {}).forEach((k) => el.setAttribute(k, String(attrs[k])));
      return el;
    }

    function _v224TrapFocus(modal, onEscape) {
      if (!modal || modal.dataset.v224FocusBound) return;
      modal.dataset.v224FocusBound = '1';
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

    window.renderV224RightsClaimsSvg = function() {
      const svg = document.getElementById('v224-rights-claims-svg');
      const selEl = document.getElementById('v224-rights-scene-select');
      const readoutEl = document.getElementById('v224-rights-readout');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const W = 920;
      const H = 295;
      svg.appendChild(_v224SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      const clearances = V224_RIGHTS_CLAIMS_STATE.scene_clearances || [];
      const activeScene = selEl && selEl.value !== 'all' ? Number(selEl.value) : null;

      // Highlight matching table rows
      document.querySelectorAll('#v224-supers-tbody tr[data-v224-rights-scene]').forEach((tr) => {
        const sIdx = Number(tr.getAttribute('data-v224-rights-scene'));
        tr.classList.toggle('v224-row-active', activeScene !== null && sIdx === activeScene);
      });

      const items = [];
      clearances.forEach((sc) => {
        if (activeScene !== null && Number(sc.scene_index) !== activeScene) return;
        (sc.disclaimers || []).forEach((d) => {
          items.push({
            scene_index: Number(sc.scene_index),
            super_id: String(d.super_id || ('SUP_SC' + String(sc.scene_index).padStart(2, '0'))),
            alloc: Number(d.allocated_hold_sec || 3.0),
            req: Number(d.required_min_hold_sec || 2.0),
            px1080: Number(d.rendered_px_1080p || 32.4),
            passed: Boolean(d.readability_passed !== false && String(d.approval_status || 'cleared') === 'cleared')
          });
        });
      });

      // Left Panel: Clearcast/FTC Hold Duration Bar Chart
      svg.appendChild(_v224SvgEl('rect', { x: 14, y: 14, width: 520, height: 248, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const lHdr = _v224SvgEl('text', { x: 28, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      lHdr.textContent = 'CLEARCAST / FTC HOLD DURATION (ALLOCATED vs REQUIRED MIN SEC)';
      svg.appendChild(lHdr);

      const maxHold = Math.max(8.0, ...items.map((i) => Math.max(i.alloc, i.req) + 1.0));
      const barX = 115;
      const barMaxW = 310;
      const shown = items.slice(0, 6);
      shown.forEach((it, idx) => {
        const y = 52 + idx * 32;
        const lbl = _v224SvgEl('text', { x: 26, y: y + 15, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10, 'font-weight': 700 });
        lbl.textContent = 'SC' + String(it.scene_index).padStart(2, '0') + ' ' + it.super_id.slice(-4);
        svg.appendChild(lbl);

        svg.appendChild(_v224SvgEl('rect', { x: barX, y: y + 2, width: barMaxW, height: 18, rx: 3, fill: '#141722', stroke: '#334155', 'stroke-width': 1 }));
        const allocW = Math.max(8, Math.min(barMaxW, (it.alloc / maxHold) * barMaxW));
        const reqX = barX + Math.max(6, Math.min(barMaxW - 2, (it.req / maxHold) * barMaxW));
        const holdOk = it.alloc >= it.req;
        svg.appendChild(_v224SvgEl('rect', { x: barX, y: y + 2, width: allocW.toFixed(1), height: 18, rx: 3, fill: holdOk ? '#10B981' : '#EF4444', 'fill-opacity': '0.86' }));
        svg.appendChild(_v224SvgEl('line', { x1: reqX.toFixed(1), y1: y - 1, x2: reqX.toFixed(1), y2: y + 23, stroke: '#FACC15', 'stroke-width': 2, 'stroke-dasharray': '3,2' }));

        const valT = _v224SvgEl('text', { x: barX + barMaxW + 8, y: y + 15, fill: holdOk ? '#A7F3D0' : '#FECACA', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5, 'font-weight': 700 });
        valT.textContent = it.alloc.toFixed(1) + 's / ' + it.req.toFixed(1) + 's';
        svg.appendChild(valT);
      });

      // Right Panel: 1080p Pixel Height Gate (>= 30.0px)
      const rx = 550;
      svg.appendChild(_v224SvgEl('rect', { x: rx, y: 14, width: 356, height: 248, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const rHdr = _v224SvgEl('text', { x: rx + 14, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      rHdr.textContent = '1080p SUPER HEIGHT (>= 30.0px FLOOR)';
      svg.appendChild(rHdr);

      const chartX = rx + 26;
      const chartY = 56;
      const chartW = 304;
      const chartH = 160;
      svg.appendChild(_v224SvgEl('rect', { x: chartX, y: chartY, width: chartW, height: chartH, rx: 4, fill: '#141722', stroke: '#334155', 'stroke-width': 1 }));
      const maxPx = 48.0;
      const floorY = chartY + chartH - (30.0 / maxPx) * chartH;
      svg.appendChild(_v224SvgEl('line', { x1: chartX, y1: floorY.toFixed(1), x2: chartX + chartW, y2: floorY.toFixed(1), stroke: '#FACC15', 'stroke-width': 1.8, 'stroke-dasharray': '5,3' }));
      const flLbl = _v224SvgEl('text', { x: chartX + chartW - 4, y: (floorY - 5).toFixed(1), fill: '#FDE047', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9, 'text-anchor': 'end', 'font-weight': 700 });
      flLbl.textContent = '30.0px MIN LEGIBILITY GATE';
      svg.appendChild(flLbl);

      const pxW = Math.max(22, Math.floor((chartW - 24) / Math.max(1, shown.length)) - 8);
      shown.forEach((it, idx) => {
        const bx = chartX + 12 + idx * (pxW + 8);
        const clamped = Math.max(8, Math.min(maxPx, it.px1080));
        const bh = (clamped / maxPx) * chartH;
        const by = chartY + chartH - bh;
        const pxOk = it.px1080 >= 30.0;
        svg.appendChild(_v224SvgEl('rect', { x: bx, y: by.toFixed(1), width: pxW, height: bh.toFixed(1), rx: 3, fill: pxOk ? '#38BDF8' : '#EF4444', 'fill-opacity': '0.88' }));
        const pTxt = _v224SvgEl('text', { x: bx + pxW / 2, y: Math.max(chartY + 14, by - 4).toFixed(1), fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'text-anchor': 'middle' });
        pTxt.textContent = it.px1080.toFixed(1) + 'px';
        svg.appendChild(pTxt);
        const sTxt = _v224SvgEl('text', { x: bx + pxW / 2, y: chartY + chartH + 14, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'text-anchor': 'middle' });
        sTxt.textContent = 'S' + String(it.scene_index).padStart(2, '0');
        svg.appendChild(sTxt);
      });

      if (readoutEl) {
        const passCnt = items.filter((i) => i.passed).length;
        readoutEl.textContent = (activeScene ? ('SC' + String(activeScene).padStart(2, '0') + ' · ') : 'All Scenes · ') + passCnt + '/' + items.length + ' Supers Pass Hold & >=30.0px @ 1080p';
      }

      const leg = _v224SvgEl('text', { x: 18, y: 282, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5 });
      leg.textContent = 'Left: Allocated Hold vs Dashed Gold Required Min (words/3 + 1.0s, 2.0s floor) · Right: 1080p Font Height vs 30.0px Gate';
      svg.appendChild(leg);
    };

    window.renderV224PowerDmxSvg = function() {
      const svg = document.getElementById('v224-power-dmx-svg');
      const selEl = document.getElementById('v224-power-scene-select');
      const readoutEl = document.getElementById('v224-power-readout');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const W = 920;
      const H = 300;
      svg.appendChild(_v224SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      const specs = V224_POWER_DMX_STATE.scene_specs || [];
      const activeIdx = selEl ? Number(selEl.value || 1) : (specs[0] ? Number(specs[0].scene_index) : 1);
      const active = specs.find((s) => Number(s.scene_index) === activeIdx) || specs[0] || {
        scene_index: 1,
        scene_title: 'Scene 1',
        total_watts: 2558,
        scene_kwh: 5.1,
        scene_co2e_kg: 0.41,
        phase_balance: { leg_a_amps: 7.9, leg_b_amps: 7.4, leg_c_amps: 7.1, neutral_estimate_amps: 0.7, phase_imbalance_pct: 5.3, total_kva: 2.69, nec_80pct_headroom_pct: 90.1, breaker_safe: true }
      };

      document.querySelectorAll('#v224-dmx-patch-tbody tr[data-v224-power-scene]').forEach((tr) => {
        const sIdx = Number(tr.getAttribute('data-v224-power-scene'));
        tr.classList.toggle('v224-row-active', sIdx === Number(active.scene_index));
      });

      const pb = active.phase_balance || {};
      // Left Panel: 3-Phase Leg A/B/C + Neutral & NEC 80% Headroom
      svg.appendChild(_v224SvgEl('rect', { x: 14, y: 14, width: 520, height: 252, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const lHdr = _v224SvgEl('text', { x: 28, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      lHdr.textContent = 'SC' + String(active.scene_index).padStart(2, '0') + ' · 3-PHASE LEG BALANCE (A/B/C + NEUTRAL) & NEC 80% HEADROOM';
      svg.appendChild(lHdr);

      const legs = [
        { label: 'LEG A (L1)', amps: Number(pb.leg_a_amps || 0), color: '#EF4444' },
        { label: 'LEG B (L2)', amps: Number(pb.leg_b_amps || 0), color: '#38BDF8' },
        { label: 'LEG C (L3)', amps: Number(pb.leg_c_amps || 0), color: '#10B981' },
        { label: 'NEUTRAL (N)', amps: Number(pb.neutral_estimate_amps || 0), color: '#A78BFA' }
      ];
      const maxLegAmps = Math.max(Number(pb.leg_a_amps || 0), Number(pb.leg_b_amps || 0), Number(pb.leg_c_amps || 0));
      const headroom = Number(pb.nec_80pct_headroom_pct != null ? pb.nec_80pct_headroom_pct : 90.0);
      const usedRatio = Math.max(0.01, (100.0 - headroom) / 100.0);
      const necLimitAmps = headroom < 99.0 && maxLegAmps > 0 ? Math.max(80.0, Math.round(maxLegAmps / usedRatio)) : 80.0;
      const feederAmps = Math.round(necLimitAmps / 0.80);
      const scaleMaxAmps = Math.max(necLimitAmps * 1.1, ...legs.map((l) => l.amps * 1.25));
      const meterX = 128;
      const meterW = 290;
      const necLimitX = meterX + Math.min(1.0, necLimitAmps / scaleMaxAmps) * meterW;

      legs.forEach((lg, idx) => {
        const y = 52 + idx * 36;
        const lTxt = _v224SvgEl('text', { x: 26, y: y + 16, fill: '#E2E8F0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10, 'font-weight': 700 });
        lTxt.textContent = lg.label;
        svg.appendChild(lTxt);

        svg.appendChild(_v224SvgEl('rect', { x: meterX, y: y + 2, width: meterW, height: 20, rx: 4, fill: '#141722', stroke: '#334155', 'stroke-width': 1 }));
        const fw = Math.max(6, Math.min(meterW, (lg.amps / scaleMaxAmps) * meterW));
        svg.appendChild(_v224SvgEl('rect', { x: meterX, y: y + 2, width: fw.toFixed(1), height: 20, rx: 4, fill: lg.color, 'fill-opacity': '0.88' }));

        const aTxt = _v224SvgEl('text', { x: meterX + meterW + 10, y: y + 16, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10, 'font-weight': 700 });
        aTxt.textContent = lg.amps.toFixed(2) + ' A';
        svg.appendChild(aTxt);
      });

      svg.appendChild(_v224SvgEl('line', { x1: necLimitX.toFixed(1), y1: 48, x2: necLimitX.toFixed(1), y2: 194, stroke: '#FACC15', 'stroke-width': 1.8, 'stroke-dasharray': '4,3' }));
      const necLbl = _v224SvgEl('text', { x: necLimitX.toFixed(1), y: 208, fill: '#FDE047', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9, 'text-anchor': 'middle', 'font-weight': 700 });
      necLbl.textContent = 'NEC 80% CONT LIMIT (' + necLimitAmps + 'A / ' + feederAmps + 'A)';
      svg.appendChild(necLbl);

      const safe = Boolean(pb.breaker_safe !== false);
      svg.appendChild(_v224SvgEl('rect', { x: 26, y: 220, width: 492, height: 32, rx: 5, fill: safe ? '#064E3B' : '#7F1D1D', stroke: safe ? '#10B981' : '#EF4444', 'stroke-width': 1.2 }));
      const hdTxt = _v224SvgEl('text', { x: 272, y: 240, fill: safe ? '#A7F3D0' : '#FECACA', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'text-anchor': 'middle', 'font-weight': 700 });
      hdTxt.textContent = 'IMBALANCE ' + Number(pb.phase_imbalance_pct || 0).toFixed(1) + '% · NEC HEADROOM ' + headroom.toFixed(1) + '% · ' + Number(pb.total_kva || 0).toFixed(2) + ' kVA (' + (safe ? 'SAFE' : 'OVERLOAD') + ')';
      svg.appendChild(hdTxt);

      // Right Panel: BAFTA Albert / EMA Green Production Carbon Savings vs Diesel Baseline
      const rx = 550;
      svg.appendChild(_v224SvgEl('rect', { x: rx, y: 14, width: 356, height: 252, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const rHdr = _v224SvgEl('text', { x: rx + 14, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      rHdr.textContent = 'BAFTA ALBERT / EMA CARBON AUDIT (kgCO2e)';
      svg.appendChild(rHdr);

      const dieselKg = Math.max(0.01, Number(V224_POWER_DMX_STATE.diesel_baseline_co2e_kg || 10.0));
      const actualKg = Math.max(0.0, Number(V224_POWER_DMX_STATE.total_co2e_kg || 1.2));
      const savPct = Number(V224_POWER_DMX_STATE.carbon_savings_pct || 0.0);

      const cBarX = rx + 36;
      const cBarY = 58;
      const cBarH = 148;
      const dH = cBarH;
      const aH = Math.max(10, Math.min(cBarH, (actualKg / dieselKg) * cBarH));

      // Tier-4 Diesel Baseline Bar
      svg.appendChild(_v224SvgEl('rect', { x: cBarX + 26, y: cBarY, width: 78, height: dH, rx: 4, fill: '#EF4444', 'fill-opacity': '0.78', stroke: '#FCA5A5', 'stroke-width': 1 }));
      const dLbl = _v224SvgEl('text', { x: cBarX + 65, y: cBarY + dH + 16, fill: '#FCA5A5', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5, 'text-anchor': 'middle', 'font-weight': 700 });
      dLbl.textContent = 'DIESEL ' + dieselKg.toFixed(2) + 'kg';
      svg.appendChild(dLbl);

      // Active Clean Rig Bar
      svg.appendChild(_v224SvgEl('rect', { x: cBarX + 162, y: (cBarY + cBarH - aH).toFixed(1), width: 78, height: aH.toFixed(1), rx: 4, fill: '#10B981', 'fill-opacity': '0.88', stroke: '#A7F3D0', 'stroke-width': 1 }));
      const aLbl = _v224SvgEl('text', { x: cBarX + 201, y: cBarY + cBarH + 16, fill: '#A7F3D0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5, 'text-anchor': 'middle', 'font-weight': 700 });
      aLbl.textContent = 'CLEAN ' + actualKg.toFixed(2) + 'kg';
      svg.appendChild(aLbl);

      svg.appendChild(_v224SvgEl('rect', { x: rx + 24, y: 230, width: 308, height: 24, rx: 4, fill: '#064E3B', stroke: '#10B981', 'stroke-width': 1 }));
      const cStat = _v224SvgEl('text', { x: rx + 178, y: 246, fill: '#A7F3D0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10, 'text-anchor': 'middle', 'font-weight': 700 });
      cStat.textContent = savPct.toFixed(1) + '% CARBON REDUCTION · ' + Number(V224_POWER_DMX_STATE.co2e_per_finished_second || 0).toFixed(3) + ' kg/s';
      svg.appendChild(cStat);

      if (readoutEl) {
        readoutEl.textContent = 'SC' + String(active.scene_index).padStart(2, '0') + ' · ' + Number(active.total_watts || 0).toFixed(0) + 'W · A/B/C ' + Number(pb.leg_a_amps || 0).toFixed(1) + '/' + Number(pb.leg_b_amps || 0).toFixed(1) + '/' + Number(pb.leg_c_amps || 0).toFixed(1) + 'A · ' + savPct.toFixed(1) + '% CO2e Saved';
      }

      const leg = _v224SvgEl('text', { x: 18, y: 286, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5 });
      leg.textContent = 'Left: 3-Phase Leg A/B/C + Neutral Balance & NEC 80% Continuous-Load Gate · Right: Tier-4 Diesel Baseline vs Clean BESS/Grid Emissions';
      svg.appendChild(leg);
    };

    window.toggleV224RightsClaimsHUD = function(forceOpen) {
      const modal = document.getElementById('v224RightsClaimsModal');
      const btn = document.getElementById('btn-v224-rights-claims');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v224RightsClaimsOpen;
      if (!shouldOpen && !v224RightsClaimsOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('rightsclaims');
        if (v224PowerDmxOpen) window.toggleV224PowerDmxHUD(false);
      }
      v224RightsClaimsOpen = shouldOpen;
      window.v224RightsClaimsOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastV224RCOpener = openerEl;
        modal.style.display = 'flex';
        window.renderV224RightsClaimsSvg();
        const closeBtn = document.getElementById('v224RightsClaimsCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v224ShowToast('⚖️ Commercial Rights, Legal Supers & Licensing HUD: ACTIVE [$]');
      } else {
        modal.style.display = 'none';
        if (lastV224RCOpener && typeof lastV224RCOpener.focus === 'function') lastV224RCOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.toggleV224PowerDmxHUD = function(forceOpen) {
      const modal = document.getElementById('v224PowerDmxModal');
      const btn = document.getElementById('btn-v224-power-dmx');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v224PowerDmxOpen;
      if (!shouldOpen && !v224PowerDmxOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('powerdmx');
        if (v224RightsClaimsOpen) window.toggleV224RightsClaimsHUD(false);
      }
      v224PowerDmxOpen = shouldOpen;
      window.v224PowerDmxOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastV224PDOpener = openerEl;
        modal.style.display = 'flex';
        window.renderV224PowerDmxSvg();
        const closeBtn = document.getElementById('v224PowerDmxCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v224ShowToast('⚡ Set Power Load, DMX512 & Carbon Sustainability HUD: ACTIVE [*]');
      } else {
        modal.style.display = 'none';
        if (lastV224PDOpener && typeof lastV224PDOpener.focus === 'function') lastV224PDOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    function _csvCellV224(val) {
      const s = String(val == null ? '' : val);
      return '"' + s.replace(/"/g, '""') + '"';
    }

    window.downloadV224RightsClaimsJSON = function() {
      _v224DownloadBlob(
        JSON.stringify(V224_RIGHTS_CLAIMS_STATE, null, 2),
        'application/json;charset=utf-8;',
        'rights_claims_manifest.json',
        'Downloaded rights_claims_manifest.json'
      );
    };

    window.downloadV224LegalSupersCSV = function() {
      const rows = [['super_id', 'scene_index', 'claim_text', 'substantiation_doc_ref', 'risk_tier', 'word_count', 'required_min_hold_sec', 'allocated_hold_sec', 'font_height_pct_frame', 'rendered_px_1080p', 'readability_passed', 'approval_status']];
      (V224_RIGHTS_CLAIMS_STATE.scene_clearances || []).forEach((sc) => {
        (sc.disclaimers || []).forEach((d) => {
          rows.push([
            d.super_id,
            d.scene_index,
            d.claim_text,
            d.substantiation_doc_ref,
            d.risk_tier,
            d.word_count,
            d.required_min_hold_sec,
            d.allocated_hold_sec,
            d.font_height_pct_frame,
            d.rendered_px_1080p,
            d.readability_passed ? 'true' : 'false',
            d.approval_status
          ]);
        });
      });
      _v224DownloadBlob(rows.map((r) => r.map(_csvCellV224).join(',')).join('\\n') + '\\n', 'text/csv;charset=utf-8;', 'legal_supers_clearance.csv', 'Downloaded legal_supers_clearance.csv');
    };

    window.downloadV224MusicTalentCSV = function() {
      const st = V224_RIGHTS_CLAIMS_STATE;
      const rows = [['record_type', 'identifier_or_role', 'union_or_rights_type', 'territories', 'term_months', 'expiry_date', 'fee_total_usd', 'clearance_or_c2pa_aligned']];
      (st.talent_rights || []).forEach((t) => {
        rows.push([
          'TALENT',
          t.talent_role,
          t.union_status,
          (t.territories || []).join(';'),
          t.term_months,
          t.expiry_date,
          Number(t.buyout_fee_usd || 0).toFixed(2),
          t.c2pa_consent_aligned ? 'true' : 'false'
        ]);
      });
      (st.music_licenses || []).forEach((m) => {
        rows.push([
          'MUSIC',
          String(m.cue_id || '') + ':' + String(m.cue_title || ''),
          String(m.rights_type || '') + ' (' + String(m.pro_society || '') + ')',
          (m.territories || []).join(';'),
          m.term_months,
          st.earliest_expiry_date || '2028-12-31',
          (Number(m.sync_fee_usd || 0) + Number(m.master_fee_usd || 0)).toFixed(2),
          m.cleared ? 'true' : 'false'
        ]);
      });
      _v224DownloadBlob(rows.map((r) => r.map(_csvCellV224).join(',')).join('\\n') + '\\n', 'text/csv;charset=utf-8;', 'music_talent_licensing_schedule.csv', 'Downloaded music_talent_licensing_schedule.csv');
    };

    window.downloadV224BlaClearcastMD = function() {
      const st = V224_RIGHTS_CLAIMS_STATE;
      const lines = [
        '# Broadcast Legal & Clearcast Substantiation Report — ' + String(st.project_title || 'Omni Production'),
        '',
        '- **Regulatory Body**: `' + String(st.regulatory_body || 'FTC / Clearcast / ASA') + '`',
        '- **Total Legal Claims**: `' + Number(st.total_claims_count || 0) + '` (`' + Number(st.readable_supers_count || 0) + '` readable >= 30.0px @ 1080p)',
        '- **Blocked Scenes**: `' + Number(st.blocked_scenes_count || 0) + '`',
        '- **Earliest Rights Expiry**: `' + String(st.earliest_expiry_date || '2028-12-31') + '`',
        '',
        '## Per-Scene Legal Super Readability Gate',
        '| Scene | Super ID | Words | Min Hold (s) | Alloc Hold (s) | 1080p Height (px) | Status |',
        '|---|---|---:|---:|---:|---:|---|'
      ];
      (st.scene_clearances || []).forEach((sc) => {
        (sc.disclaimers || []).forEach((d) => {
          lines.push('| SC' + String(sc.scene_index).padStart(2, '0') + ' (' + String(sc.scene_title || '') + ') | `' + d.super_id + '` | ' + d.word_count + ' | ' + Number(d.required_min_hold_sec || 0).toFixed(2) + ' | ' + Number(d.allocated_hold_sec || 0).toFixed(2) + ' | ' + Number(d.rendered_px_1080p || 0).toFixed(1) + ' | `' + d.approval_status + '` |');
        });
      });
      _v224DownloadBlob(lines.join('\\n') + '\\n', 'text/markdown;charset=utf-8;', 'bla_clearcast_compliance_report.md', 'Downloaded bla_clearcast_compliance_report.md');
    };

    window.downloadV224PowerDmxJSON = function() {
      _v224DownloadBlob(
        JSON.stringify(V224_POWER_DMX_STATE, null, 2),
        'application/json;charset=utf-8;',
        'power_dmx_sustainability.json',
        'Downloaded power_dmx_sustainability.json'
      );
    };

    window.downloadV224DmxPatchCSV = function() {
      const rows = [['scene_index', 'fixture_id', 'fixture_name', 'dmx_universe', 'start_channel', 'channel_footprint', 'end_channel', 'protocol', 'watt_draw', 'assigned_phase_leg']];
      (V224_POWER_DMX_STATE.scene_specs || []).forEach((sc) => {
        (sc.dmx_patches || []).forEach((p) => {
          rows.push([
            p.scene_index,
            p.fixture_id,
            p.fixture_name,
            p.dmx_universe,
            p.start_channel,
            p.channel_footprint,
            p.end_channel,
            p.protocol,
            p.watt_draw,
            p.assigned_phase_leg
          ]);
        });
      });
      _v224DownloadBlob(rows.map((r) => r.map(_csvCellV224).join(',')).join('\\n') + '\\n', 'text/csv;charset=utf-8;', 'dmx512_universe_patch.csv', 'Downloaded dmx512_universe_patch.csv');
    };

    window.downloadV224PowerPhaseCSV = function() {
      const rows = [['scene_index', 'scene_title', 'voltage_system', 'power_source', 'total_watts', 'leg_a_amps', 'leg_b_amps', 'leg_c_amps', 'neutral_estimate_amps', 'phase_imbalance_pct', 'total_kva', 'nec_80pct_headroom_pct', 'breaker_safe', 'dmx_collision_count', 'scene_kwh', 'scene_co2e_kg']];
      (V224_POWER_DMX_STATE.scene_specs || []).forEach((sc) => {
        const pb = sc.phase_balance || {};
        rows.push([
          sc.scene_index,
          sc.scene_title,
          sc.voltage_system,
          sc.power_source,
          sc.total_watts,
          pb.leg_a_amps,
          pb.leg_b_amps,
          pb.leg_c_amps,
          pb.neutral_estimate_amps,
          pb.phase_imbalance_pct,
          pb.total_kva,
          pb.nec_80pct_headroom_pct,
          pb.breaker_safe ? 'true' : 'false',
          sc.dmx_collision_count,
          sc.scene_kwh,
          sc.scene_co2e_kg
        ]);
      });
      _v224DownloadBlob(rows.map((r) => r.map(_csvCellV224).join(',')).join('\\n') + '\\n', 'text/csv;charset=utf-8;', 'power_load_phase_schedule.csv', 'Downloaded power_load_phase_schedule.csv');
    };

    window.downloadV224CarbonAuditMD = function() {
      const st = V224_POWER_DMX_STATE;
      const lines = [
        '# Green Production Carbon & Electrical Distribution Audit — ' + String(st.project_title || 'Omni Production'),
        '',
        '- **Primary Power Source**: `' + String(st.primary_power_source || 'bess_lithium_battery') + '`',
        '- **Recommended Generator / BESS**: `' + Number(st.recommended_generator_kva || 15).toFixed(2) + ' kVA` / `' + Number(st.bess_battery_kwh || 40).toFixed(1) + ' kWh`',
        '- **Total Energy / CO2e**: `' + Number(st.total_kwh || 0).toFixed(3) + ' kWh` / `' + Number(st.total_co2e_kg || 0).toFixed(3) + ' kg CO2e`',
        '- **Tier-4 Diesel Baseline / Savings**: `' + Number(st.diesel_baseline_co2e_kg || 0).toFixed(3) + ' kg CO2e` (`' + Number(st.carbon_savings_pct || 0).toFixed(1) + '%` reduction)',
        '- **Certification Tier**: `' + String(st.green_certification_tier || 'ema_gold_seal') + '`',
        '',
        '## Per-Scene Electrical Load & Carbon Summary',
        '| Scene | Watts | kVA | Imbalance % | NEC Headroom % | Safe | DMX Collisions | kWh | CO2e (kg) |',
        '|---|---:|---:|---:|---:|---|---:|---:|---:|'
      ];
      (st.scene_specs || []).forEach((sc) => {
        const pb = sc.phase_balance || {};
        lines.push('| SC' + String(sc.scene_index).padStart(2, '0') + ' (' + String(sc.scene_title || '') + ') | ' + Number(sc.total_watts || 0).toFixed(0) + ' | ' + Number(pb.total_kva || 0).toFixed(2) + ' | ' + Number(pb.phase_imbalance_pct || 0).toFixed(1) + '% | ' + Number(pb.nec_80pct_headroom_pct || 0).toFixed(1) + '% | `' + (pb.breaker_safe ? 'true' : 'false') + '` | ' + Number(sc.dmx_collision_count || 0) + ' | ' + Number(sc.scene_kwh || 0).toFixed(3) + ' | ' + Number(sc.scene_co2e_kg || 0).toFixed(3) + ' |');
      });
      _v224DownloadBlob(lines.join('\\n') + '\\n', 'text/markdown;charset=utf-8;', 'green_production_carbon_audit.md', 'Downloaded green_production_carbon_audit.md');
    };

    window.initV224HUDs = function() {
      if (_v224Initialized) return;
      _v224Initialized = true;
      const rcModal = document.getElementById('v224RightsClaimsModal');
      const pdModal = document.getElementById('v224PowerDmxModal');
      _v224TrapFocus(rcModal, () => toggleV224RightsClaimsHUD(false));
      _v224TrapFocus(pdModal, () => toggleV224PowerDmxHUD(false));
      if (rcModal) {
        rcModal.addEventListener('click', (e) => {
          if (e.target === rcModal) toggleV224RightsClaimsHUD(false);
        });
      }
      if (pdModal) {
        pdModal.addEventListener('click', (e) => {
          if (e.target === pdModal) toggleV224PowerDmxHUD(false);
        });
      }
      if (typeof window.registerHudModal === 'function') {
        window.registerHudModal({
          id: 'rightsclaims',
          toggleFn: window.toggleV224RightsClaimsHUD,
          closeFn: () => window.toggleV224RightsClaimsHUD(false),
          isOpenFn: () => Boolean(window.v224RightsClaimsOpen)
        });
        window.registerHudModal({
          id: 'powerdmx',
          toggleFn: window.toggleV224PowerDmxHUD,
          closeFn: () => window.toggleV224PowerDmxHUD(false),
          isOpenFn: () => Boolean(window.v224PowerDmxOpen)
        });
      }
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = Number(evt && typeof evt === 'object' ? evt.sceneIndex : evt);
        if (!sIdx || Number.isNaN(sIdx)) return;
        if (window.v224RightsClaimsOpen) {
          const rcSel = document.getElementById('v224-rights-scene-select');
          if (rcSel && Array.from(rcSel.options).some((o) => o.value === String(sIdx)) && rcSel.value !== String(sIdx)) {
            rcSel.value = String(sIdx);
            window.renderV224RightsClaimsSvg();
          }
        }
        if (window.v224PowerDmxOpen) {
          const pdSel = document.getElementById('v224-power-scene-select');
          if (pdSel && Array.from(pdSel.options).some((o) => o.value === String(sIdx)) && pdSel.value !== String(sIdx)) {
            pdSel.value = String(sIdx);
            window.renderV224PowerDmxSvg();
          }
        }
      });
      window.renderV224RightsClaimsSvg();
      window.renderV224PowerDmxSvg();
    };

    document.addEventListener('DOMContentLoaded', () => {
      if (typeof initV224HUDs === 'function') initV224HUDs();
    });
    """

    return (
        js_template
        .replace("__RIGHTS_JSON__", rights_json)
        .replace("__POWER_JSON__", power_json)
    )


def build_v224_hud_bundle(
    bible: Any,
    output_dir: Optional[Any] = None,
    scenes_payload: Any = None,
) -> Dict[str, str]:
    """Builds Dark-Room Cinema v2.24.0 HUD bundle returning css, html, js, and launcher buttons."""
    _ = output_dir
    rights_state = synthesize_v224_rights_claims_state(bible, scenes_payload=scenes_payload)
    power_state = synthesize_v224_power_dmx_state(bible, scenes_payload=scenes_payload)

    btn_rights_claims = (
        '            <button type="button" class="btn-dit-lut" id="btn-v224-rights-claims" '
        'onclick="toggleV224RightsClaimsHUD()" '
        'aria-label="Commercial Rights, Legal Disclaimer Supers and Clearance HUD [$]" '
        'aria-expanded="false" aria-controls="v224RightsClaimsModal" '
        'title="Rights, Legal Supers &amp; Clearances ($)">\n'
        '              ⚖️ Rights &amp; Claims [$]\n'
        '            </button>'
    )
    btn_power_dmx = (
        '            <button type="button" class="btn-dof" id="btn-v224-power-dmx" '
        'onclick="toggleV224PowerDmxHUD()" '
        'aria-label="Set Power Load, DMX512 Patching and Sustainability HUD [*]" '
        'aria-expanded="false" aria-controls="v224PowerDmxModal" '
        'title="Set Power, DMX512 &amp; Carbon Audit (*)">\n'
        '              ⚡ Power &amp; DMX [*]\n'
        '            </button>'
    )

    return {
        "css": build_v224_hud_css(),
        "html": build_v224_hud_html(bible, scenes_data=scenes_payload, rights_state=rights_state, power_state=power_state),
        "js": build_v224_hud_js(bible, scenes_data=scenes_payload, rights_state=rights_state, power_state=power_state),
        "btn_rights_claims": btn_rights_claims,
        "btn_power_dmx": btn_power_dmx,
    }


__all__ = [
    "synthesize_v224_rights_claims_state",
    "synthesize_v224_power_dmx_state",
    "build_v224_hud_css",
    "build_v224_hud_html",
    "build_v224_hud_js",
    "build_v224_hud_bundle",
]
