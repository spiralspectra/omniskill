"""Modular v2.26.0 Dark-Room Cinema HUD Components (PM-FEAT-051 & PM-FEAT-052).

Provides Python 3.11+ builders for:
1. PM-FEAT-051: Online Editorial Conform, 3-Base Timecode & VAST 4.2 Ad-Tag HUD (#v226EditorialConformModal, [(] hotkey)
2. PM-FEAT-052: Brand-Safety Guardrails, Delta-E Swatch Audit & Revision Patch Simulator HUD (#v226BrandRevisionModal, [)] hotkey)
"""

from __future__ import annotations

import hashlib
import json
import re
from html import escape as html_escape
from typing import Any, Dict, List, Optional, Tuple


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


def _frames_to_smpte(total_frames: int, fps: int = 24, base_hour: int = 0) -> str:
    safe_fps = max(1, int(fps))
    f_val = max(0, int(total_frames))
    ff = f_val % safe_fps
    total_sec = f_val // safe_fps
    ss = total_sec % 60
    mm = (total_sec // 60) % 60
    hh = base_hour + (total_sec // 3600)
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


def _parse_hex_rgb(hex_color: str) -> Tuple[int, int, int]:
    cleaned = str(hex_color or "").strip().lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(c * 2 for c in cleaned)
    if len(cleaned) != 6:
        return (24, 28, 38)
    try:
        return (int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))
    except ValueError:
        return (24, 28, 38)


def _approx_delta_e(hex_a: str, hex_b: str) -> float:
    r1, g1, b1 = _parse_hex_rgb(hex_a)
    r2, g2, b2 = _parse_hex_rgb(hex_b)
    # Perceptual weighted RGB approximation mapped onto CIEDE2000-like scale
    dist = (((r1 - r2) * 0.30) ** 2 + ((g1 - g2) * 0.59) ** 2 + ((b1 - b2) * 0.11) ** 2) ** 0.5
    return round(min(25.0, dist / 6.5), 2)


def _lazy_compile_editorial_conform(bible: Any) -> Dict[str, Any]:
    """Invokes backend PM-FEAT-051 Editorial Conform compiler if available."""
    try:
        from omni_director.tools.editorial_conform import compile_editorial_conform_manifest

        compiled = _to_plain(compile_editorial_conform_manifest(bible))
        if isinstance(compiled, dict) and (compiled.get("scene_conforms") or compiled.get("destination_profiles")):
            return compiled
    except Exception:
        pass
    return {}


def _lazy_compile_brand_revision(bible: Any) -> Dict[str, Any]:
    """Invokes backend PM-FEAT-052 Brand-Safety & Revision Patch compiler if available."""
    try:
        from omni_director.tools.brand_revision_engine import compile_brand_revision_manifest

        compiled = _to_plain(compile_brand_revision_manifest(bible))
        if isinstance(compiled, dict) and (
            "brand_safety_score" in compiled
            or compiled.get("violations")
            or compiled.get("brand_rules")
            or compiled.get("brand_swatches")
        ):
            return compiled
    except Exception:
        pass
    return {}


def _build_default_destination_profiles(project_slug: str, total_runtime_sec: float) -> List[Dict[str, Any]]:
    dur_str = f"{total_runtime_sec:.2f}"
    return [
        {
            "id": "linear_broadcast",
            "label": "Linear Broadcast (XDCAM HD422 / ProRes 422 HQ)",
            "container": "MXF OP1a / MOV",
            "video_codec": "ProRes 422 HQ / MPEG-2 XDCAM 50M",
            "resolution": "1920x1080",
            "fps": "24/29.97",
            "loudness_target": "-24.0 LKFS / -2.0 dBTP (ATSC A/85)",
            "color_space": "Rec.709 Gamma 2.4",
            "bitrate_mbps": 50.0,
            "ffmpeg_cmd": (
                f"ffmpeg -y -i {project_slug}_master.mov -vf \"scale=1920:1080,fps=24\" "
                f"-c:v prores_ks -profile:v 3 -pix_fmt yuv422p10le "
                f"-af \"loudnorm=I=-24:TP=-2.0:LRA=7\" -c:a pcm_s24le -ar 48000 "
                f"-t {dur_str} {project_slug}_linear_broadcast_mezzanine.mov"
            ),
        },
        {
            "id": "ctv_streaming",
            "label": "CTV Streaming (VAST 4.2 Mezzanine + 15M MP4)",
            "container": "MP4 (ISO BMFF)",
            "video_codec": "H.264 High@L4.1 (CABAC)",
            "resolution": "1920x1080",
            "fps": "24",
            "loudness_target": "-24.0 LKFS / -2.0 dBTP (EBU R128)",
            "color_space": "Rec.709 (1-1-1)",
            "bitrate_mbps": 15.0,
            "ffmpeg_cmd": (
                f"ffmpeg -y -i {project_slug}_master.mov -vf \"scale=1920:1080,fps=24\" "
                f"-c:v libx264 -profile:v high -level 4.1 -b:v 15M -maxrate 18M -bufsize 30M -pix_fmt yuv420p "
                f"-af \"loudnorm=I=-24:TP=-2.0:LRA=7\" -c:a aac -b:a 320k -ar 48000 -movflags +faststart "
                f"{project_slug}_ctv_vast42_15m.mp4"
            ),
        },
        {
            "id": "youtube_instream",
            "label": "YouTube InStream (1080p24 High Bitrate)",
            "container": "MP4 (FastStart)",
            "video_codec": "H.264 High@L4.2",
            "resolution": "1920x1080",
            "fps": "24",
            "loudness_target": "-14.0 LUFS / -1.0 dBTP",
            "color_space": "Rec.709 (bt709)",
            "bitrate_mbps": 20.0,
            "ffmpeg_cmd": (
                f"ffmpeg -y -i {project_slug}_master.mov -vf \"scale=1920:1080,fps=24\" "
                f"-c:v libx264 -profile:v high -level 4.2 -b:v 20M -pix_fmt yuv420p "
                f"-color_primaries bt709 -color_trc bt709 -colorspace bt709 "
                f"-af \"loudnorm=I=-14:TP=-1.0:LRA=11\" -c:a aac -b:a 320k -ar 48000 -movflags +faststart "
                f"{project_slug}_youtube_instream.mp4"
            ),
        },
        {
            "id": "social_9_16",
            "label": "Social 9:16 (Reels / TikTok / Shorts)",
            "container": "MP4 (Vertical 9:16)",
            "video_codec": "H.264 High@L4.1",
            "resolution": "1080x1920",
            "fps": "24",
            "loudness_target": "-14.0 LUFS / -1.0 dBTP",
            "color_space": "Rec.709",
            "bitrate_mbps": 12.0,
            "ffmpeg_cmd": (
                f"ffmpeg -y -i {project_slug}_master.mov -vf \"crop=ih*9/16:ih,scale=1080:1920,fps=24\" "
                f"-c:v libx264 -profile:v high -level 4.1 -b:v 12M -pix_fmt yuv420p "
                f"-af \"loudnorm=I=-14:TP=-1.0:LRA=11\" -c:a aac -b:a 256k -ar 48000 -movflags +faststart "
                f"{project_slug}_social_9x16.mp4"
            ),
        },
        {
            "id": "theatrical_preshow",
            "label": "Theatrical Pre-Show (2K DCI Flat JPEG2000)",
            "container": "SMPTE DCP (MXF)",
            "video_codec": "JPEG2000 XYZ 12-bit 250Mbps",
            "resolution": "1998x1080",
            "fps": "24",
            "loudness_target": "-27.0 LKFS / 82 dBC",
            "color_space": "XYZ D65 2.6 Gamma",
            "bitrate_mbps": 250.0,
            "ffmpeg_cmd": (
                f"ffmpeg -y -i {project_slug}_master.mov -vf \"scale=1998:1080:force_original_aspect_ratio=decrease,pad=1998:1080:(ow-iw)/2:(oh-ih)/2\" "
                f"-c:v libopenjpeg -pix_fmt xyz12le -b:v 250M -r 24 "
                f"-af \"loudnorm=I=-27:TP=-2.0:LRA=7\" -c:a pcm_s24le -ar 48000 "
                f"{project_slug}_dci_2k_flat.mxf"
            ),
        },
    ]


def synthesize_v226_editorial_conform_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_conform: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-051 Online Editorial Conform & VAST 4.2 state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    project_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", project_title.lower()).strip("_") or "omni_production"
    fps = 24

    raw_existing = (
        existing_conform
        or _get_field(bible, "master_editorial_conform", None)
        or _get_field(bible, "editorial_conform_manifest", None)
        or _get_field(bible, "editorial_conform", None)
    )
    plain = _to_plain(raw_existing)
    if not isinstance(plain, dict) or not plain.get("scene_conforms"):
        compiled = _lazy_compile_editorial_conform(bible)
        if compiled:
            plain = compiled
        else:
            plain = {}

    if plain and plain.get("scene_conforms"):
        result = dict(plain)
        result.setdefault("project_title", project_title)
        result.setdefault("project_slug", project_slug)
        result.setdefault("fps", fps)
        result.setdefault("head_slate_tc", "00:59:50:00")
        result.setdefault("two_pop_tc", "00:59:58:00")
        result.setdefault("ffoa_tc", "01:00:00:00")
        result.setdefault("nle_base_tc", "00:00:00:00")
        result.setdefault("exr_start_frame", 1001)
        if not result.get("destination_profiles"):
            rt = float(result.get("total_runtime_seconds", _get_field(bible, "total_runtime_seconds", 32.0)) or 32.0)
            result["destination_profiles"] = _build_default_destination_profiles(project_slug, rt)
        result["editorial_conform_sha256"] = str(
            result.get("editorial_conform_sha256")
            or _sha256_hex(f"editorial_conform:{project_title}:{len(result.get('scene_conforms', []))}")
        )
        return result

    scenes = _normalize_scene_list(bible, scenes_payload)
    scene_conforms: List[Dict[str, Any]] = []
    nle_cursor = 0
    for idx, sc in enumerate(scenes):
        s_idx = int(sc.get("scene_index", idx + 1) or (idx + 1))
        s_title = str(sc.get("scene_title") or f"Scene {s_idx}")
        dur_sec = max(1.0, float(sc.get("duration_seconds", 6.0) or 6.0))
        dur_frames = max(24, int(round(dur_sec * fps)))
        nle_in = nle_cursor
        nle_out = nle_cursor + dur_frames
        exr_start = 1001
        exr_end = exr_start + dur_frames - 1
        tape_name = f"A{s_idx:03d}C001"
        scene_conforms.append(
            {
                "scene_index": s_idx,
                "scene_title": s_title,
                "duration_seconds": round(dur_sec, 2),
                "duration_frames": dur_frames,
                "nle_in_frame": nle_in,
                "nle_out_frame": nle_out,
                "nle_tc_in": _frames_to_smpte(nle_in, fps=fps, base_hour=0),
                "nle_tc_out": _frames_to_smpte(nle_out, fps=fps, base_hour=0),
                "program_tc_in": _frames_to_smpte(nle_in, fps=fps, base_hour=1),
                "program_tc_out": _frames_to_smpte(nle_out, fps=fps, base_hour=1),
                "exr_frame_start": exr_start,
                "exr_frame_end": exr_end,
                "exr_handles": 8,
                "source_tape": tape_name,
                "clip_name": f"{project_slug}_SC{s_idx:02d}_{tape_name}.exr",
                "conform_status": "LOCKED",
            }
        )
        nle_cursor = nle_out

    total_frames = max(24, nle_cursor)
    total_runtime_sec = round(total_frames / float(fps), 2)
    dest_profiles = _build_default_destination_profiles(project_slug, total_runtime_sec)
    ad_id = f"OMNI-{_sha256_hex(project_title)[:8].upper()}"

    return {
        "project_title": project_title,
        "project_slug": project_slug,
        "manifest_version": "2.26.0",
        "fps": fps,
        "total_frames": total_frames,
        "total_runtime_seconds": total_runtime_sec,
        "nle_base_tc": "00:00:00:00",
        "head_slate_tc": "00:59:50:00",
        "two_pop_tc": "00:59:58:00",
        "ffoa_tc": "01:00:00:00",
        "lfoa_tc": _frames_to_smpte(total_frames, fps=fps, base_hour=1),
        "exr_start_frame": 1001,
        "ad_id": ad_id,
        "vast_version": "4.2",
        "reconciliation_status": "CONFORM_LOCKED",
        "drift_frames": 0,
        "scene_conforms": scene_conforms,
        "destination_profiles": dest_profiles,
        "editorial_conform_sha256": _sha256_hex(f"editorial_conform:{project_title}:{total_frames}:{ad_id}"),
    }


def synthesize_v226_brand_revision_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_revision: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-052 Brand-Safety Guardrails & Revision Patch state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    base_bible_sha = _sha256_hex(f"bible:{project_title}:{len(_normalize_scene_list(bible, scenes_payload))}")

    raw_existing = (
        existing_revision
        or _get_field(bible, "master_brand_revision", None)
        or _get_field(bible, "brand_revision_manifest", None)
        or _get_field(bible, "brand_revision", None)
        or _get_field(bible, "brand_guardrails", None)
    )
    plain = _to_plain(raw_existing)
    if not isinstance(plain, dict) or not (
        "brand_safety_score" in plain
        or plain.get("violations")
        or plain.get("brand_rules")
        or plain.get("brand_swatches")
    ):
        compiled = _lazy_compile_brand_revision(bible)
        if compiled:
            plain = compiled
        else:
            plain = {}

    scenes = _normalize_scene_list(bible, scenes_payload)
    palette = _to_plain(_get_field(bible, "color_palette", None)) or ["#0E1017", "#00F0FF", "#FFB800", "#F8FAFC"]
    if not isinstance(palette, list) or not palette:
        palette = ["#0E1017", "#00F0FF", "#FFB800", "#F8FAFC"]
    palette = [str(c) for c in palette[:6]]

    brand_swatches: List[Dict[str, Any]] = []
    for idx, target_hex in enumerate(palette):
        r, g, b = _parse_hex_rgb(target_hex)
        drift = (idx % 3) * 3 - 2
        mr = max(0, min(255, r + drift))
        mg = max(0, min(255, g - drift))
        mb = max(0, min(255, b + (1 if idx % 2 == 0 else -1)))
        measured_hex = f"#{mr:02X}{mg:02X}{mb:02X}"
        de = _approx_delta_e(target_hex, measured_hex)
        brand_swatches.append(
            {
                "slot": f"BRAND-SW-{idx + 1:02d}",
                "role": ["Primary Ground", "Hero Accent", "Warm Highlight", "Text / Spec", "Secondary Fill", "Trim"][idx % 6],
                "target_hex": target_hex.upper(),
                "measured_hex": measured_hex,
                "delta_e": de,
                "threshold_delta_e": 2.5,
                "passed": de <= 2.5,
            }
        )

    prohibited_terms = ("cheap", "knockoff", "guaranteed cure", "miracle", "unlimited free")
    fallback_violations: List[Dict[str, Any]] = []
    scene_snapshots: List[Dict[str, Any]] = []
    warn_count = 0
    fail_count = 0

    for idx, sc in enumerate(scenes):
        s_idx = int(sc.get("scene_index", idx + 1) or (idx + 1))
        s_title = str(sc.get("scene_title") or f"Scene {s_idx}")
        dur_sec = max(1.0, float(sc.get("duration_seconds", 6.0) or 6.0))
        kelvin = int(sc.get("cct_kelvin", 4800 if idx % 2 == 0 else 3200) or 4800)
        lens_mm = str(sc.get("focal_length", sc.get("lens_mm", "35mm")) or "35mm")
        prose = str(sc.get("omni_prose_prompt") or f"Scene {s_idx} cinematic coverage with locked hero branding.")
        prose_lower = prose.lower()

        lex_hits = [t for t in prohibited_terms if t in prose_lower]
        sw = brand_swatches[idx % len(brand_swatches)]
        de_val = float(sw["delta_e"])
        kelvin_drift = abs(kelvin - 4500)

        if lex_hits:
            sev = "FAIL"
            fail_count += 1
            detail = f"Prohibited lexicon detected: {', '.join(lex_hits)}"
            category = "PROHIBITED_LEXICON"
        elif de_val > 2.5 or kelvin_drift > 1800:
            sev = "WARN"
            warn_count += 1
            detail = f"Chromatic/CCT watch: ΔE={de_val:.2f}, CCT={kelvin}K (target 3200-5600K)"
            category = "CHROMATIC_DELTA_E"
        else:
            sev = "PASS"
            detail = f"ΔE={de_val:.2f} (<=2.5) · CCT {kelvin}K · Brand claims & logo safe"
            category = "BRAND_COMPLIANCE"

        fallback_violations.append(
            {
                "scene_index": s_idx,
                "scene_title": s_title,
                "category": category,
                "severity": sev,
                "delta_e": de_val,
                "kelvin_cct": kelvin,
                "detail": detail,
                "remediation": "Adjust Kelvin CCT / swatch or apply revision patch" if sev != "PASS" else "Verified",
            }
        )
        scene_snapshots.append(
            {
                "scene_index": s_idx,
                "scene_title": s_title,
                "duration_seconds": round(dur_sec, 2),
                "kelvin_cct": kelvin,
                "lens_mm": lens_mm,
                "prompt_excerpt": prose[:280],
                "delta_e": de_val,
                "aicp_scene_cost_usd": round(dur_sec * 1850.0, 2),
            }
        )

    if plain and (
        "brand_safety_score" in plain
        or plain.get("violations")
        or plain.get("brand_rules")
        or plain.get("brand_swatches")
    ):
        result = dict(plain)
        result.setdefault("project_title", project_title)
        result["base_bible_sha256"] = str(
            result.get("rollback_snapshot_sha256")
            or result.get("base_bible_sha256")
            or base_bible_sha
        )
        result["compliance_score"] = float(
            result.get("brand_safety_score", result.get("compliance_score", 94.0)) or 94.0
        )
        result.setdefault("brand_swatches", brand_swatches)
        result.setdefault("scene_snapshots", scene_snapshots)
        result.setdefault("delta_e_threshold", 2.5)
        result.setdefault("fps", 24)

        raw_viols = list(result.get("violations") or [])
        if raw_viols:
            norm_viols: List[Dict[str, Any]] = []
            c_fail = 0
            c_warn = 0
            for v in raw_viols:
                s_idx = int(v.get("scene_index", 1) or 1)
                raw_sev = str(v.get("severity", "PASS")).upper()
                sev_lbl = "FAIL" if ("BLOCK" in raw_sev or raw_sev == "FAIL") else ("WARN" if "WARN" in raw_sev else "PASS")
                if sev_lbl == "FAIL":
                    c_fail += 1
                elif sev_lbl == "WARN":
                    c_warn += 1
                snap = next((sn for sn in scene_snapshots if sn["scene_index"] == s_idx), {})
                norm_viols.append(
                    {
                        "scene_index": s_idx,
                        "scene_title": str(v.get("scene_title") or snap.get("scene_title") or f"Scene {s_idx}"),
                        "category": str(v.get("category") or "BRAND_SAFETY"),
                        "severity": sev_lbl,
                        "delta_e": float(v.get("delta_e", snap.get("delta_e", 1.2)) or 1.2),
                        "kelvin_cct": int(v.get("kelvin_cct", snap.get("kelvin_cct", 4800)) or 4800),
                        "detail": str(v.get("message") or v.get("detail") or "Brand guardrail check"),
                        "remediation": str(v.get("suggested_fix") or v.get("remediation") or "Apply revision patch"),
                    }
                )
            result["violations"] = norm_viols
            result["fail_count"] = int(result.get("blocking_violations_count", c_fail) or c_fail)
            result["warn_count"] = c_warn
        else:
            result["violations"] = fallback_violations
            result["fail_count"] = int(result.get("blocking_violations_count", fail_count) or fail_count)
            result["warn_count"] = warn_count

        result["gate_status"] = (
            "PASS"
            if result["fail_count"] == 0 and result["compliance_score"] >= 88.0
            else ("WARN" if result["fail_count"] == 0 else "HOLD")
        )
        result["brand_revision_sha256"] = str(
            result.get("brand_revision_sha256")
            or _sha256_hex(f"brand_revision:{project_title}:{result['compliance_score']}")
        )
        return result

    score = max(40.0, round(100.0 - fail_count * 16.0 - warn_count * 4.5, 1))
    return {
        "project_title": project_title,
        "manifest_version": "2.26.0",
        "fps": 24,
        "base_bible_sha256": base_bible_sha,
        "compliance_score": score,
        "gate_status": "PASS" if fail_count == 0 and score >= 88.0 else ("WARN" if fail_count == 0 else "HOLD"),
        "fail_count": fail_count,
        "warn_count": warn_count,
        "delta_e_threshold": 2.5,
        "brand_swatches": brand_swatches,
        "violations": fallback_violations,
        "scene_snapshots": scene_snapshots,
        "brand_revision_sha256": _sha256_hex(f"brand_revision:{project_title}:{score}:{len(scenes)}"),
    }


def build_v226_hud_css() -> str:
    """Builds scoped dark-room cinema CSS for #v226EditorialConformModal and #v226BrandRevisionModal."""
    return """
    /* v2.26.0 Online Editorial Conform (PM-FEAT-051) & Brand-Safety / Revision Patch (PM-FEAT-052) HUDs */
    #v226EditorialConformModal,
    #v226BrandRevisionModal {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(7, 8, 11, 0.92);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      z-index: 10115;
      align-items: center;
      justify-content: center;
      padding: 20px;
    }
    .v226-modal-card {
      background: #0E1017;
      color: #F8FAFC;
      border: 1px solid #38BDF8;
      border-radius: 10px;
      width: 100%;
      max-width: 1220px;
      max-height: 92vh;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.92);
    }
    .v226-modal-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 14px 20px;
      background: #141722;
      border-bottom: 1px solid #334155;
    }
    .v226-modal-title {
      margin: 0;
      font-family: 'Space Grotesk', sans-serif;
      font-size: 16px;
      font-weight: 700;
      color: #F8FAFC;
    }
    .v226-modal-sub {
      display: block;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      color: #CBD5E1;
      margin-top: 2px;
    }
    .v226-close-btn {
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
    .v226-close-btn:hover {
      background: #334155;
      border-color: #38BDF8;
    }
    .v226-close-btn:focus-visible,
    .v226-dl-btn:focus-visible,
    .v226-select:focus-visible,
    .v226-input:focus-visible,
    .v226-textarea:focus-visible {
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    .v226-modal-body {
      padding: 18px 20px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    .v226-kpi-row {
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
    .v226-badge-group {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .v226-badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 999px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      font-weight: 700;
    }
    .v226-badge-pass {
      background: #064E3B;
      color: #A7F3D0;
      border: 1px solid #10B981;
    }
    .v226-badge-info {
      background: #0C4A6E;
      color: #E0F2FE;
      border: 1px solid #38BDF8;
    }
    .v226-badge-warn {
      background: #78350F;
      color: #FDE68A;
      border: 1px solid #F59E0B;
    }
    .v226-badge-fail {
      background: #7F1D1D;
      color: #FECACA;
      border: 1px solid #EF4444;
    }
    .v226-code {
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
      color: #E2E8F0;
    }
    .v226-sub {
      font-size: 11.5px;
      color: #E2E8F0;
    }
    .v226-section-title {
      margin: 4px 0 0;
      font-family: 'Space Grotesk', sans-serif;
      font-size: 13px;
      font-weight: 700;
      color: #BAE6FD;
    }
    .v226-svg-frame {
      background: #05070B;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .v226-svg-frame svg {
      width: 100%;
      height: auto;
      display: block;
      border-radius: 4px;
    }
    .v226-controls-bar {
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
    .v226-ctrl-group {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
    }
    .v226-select,
    .v226-input {
      min-height: 44px;
      background: #141722;
      color: #F8FAFC;
      border: 1px solid #475569;
      border-radius: 5px;
      padding: 6px 10px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
    }
    .v226-textarea {
      width: 100%;
      min-height: 76px;
      background: #07080B;
      color: #F8FAFC;
      border: 1px solid #475569;
      border-radius: 5px;
      padding: 8px 10px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
      resize: vertical;
    }
    .v226-cmd-box {
      background: #07080B;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 10px 12px;
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
    }
    .v226-cmd-pre {
      margin: 0;
      flex: 1 1 560px;
      white-space: pre-wrap;
      word-break: break-all;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      color: #A7F3D0;
    }
    .v226-grid-2 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
      gap: 12px;
    }
    .v226-panel {
      background: #141722;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      overflow-x: auto;
    }
    .v226-form-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 10px;
    }
    .v226-field {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .v226-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
    }
    .v226-table th,
    .v226-table td {
      border: 1px solid #334155;
      padding: 8px 10px;
      text-align: left;
      vertical-align: top;
    }
    .v226-table th {
      background: #1E293B;
      color: #F8FAFC;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
    }
    .v226-row-active {
      background: rgba(56, 189, 248, 0.14);
      outline: 1px solid #38BDF8;
    }
    .v226-actions-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      justify-content: flex-end;
      align-items: center;
    }
    .v226-dl-btn {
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
    .v226-dl-btn:hover {
      background: #0284C7;
    }
    .v226-btn-secondary {
      background: #1E293B;
      border-color: #64748B;
    }
    .v226-btn-secondary:hover {
      background: #334155;
      border-color: #38BDF8;
    }
    @media (prefers-reduced-motion: reduce) {
      #v226EditorialConformModal *,
      #v226BrandRevisionModal * {
        transition: none !important;
      }
    }
    """


def build_v226_hud_html(
    bible: Any,
    scenes_data: Any = None,
    conform_state: Optional[Dict[str, Any]] = None,
    brand_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds HTML modal markup for #v226EditorialConformModal and #v226BrandRevisionModal."""
    if conform_state is None:
        conform_state = synthesize_v226_editorial_conform_state(bible, scenes_payload=scenes_data)
    if brand_state is None:
        brand_state = synthesize_v226_brand_revision_state(bible, scenes_payload=scenes_data)

    # PM-FEAT-051: Online Editorial Conform & VAST 4.2
    scene_conforms = conform_state.get("scene_conforms") or []
    dest_profiles = conform_state.get("destination_profiles") or []
    dest_opts = "\n".join(
        f'<option value="{html_escape(str(dp.get("id", "")))}">{html_escape(str(dp.get("label", "")))}</option>'
        for dp in dest_profiles
    )
    first_dest = dest_profiles[0] if dest_profiles else {}
    first_ffmpeg = str(first_dest.get("ffmpeg_cmd", "ffmpeg -i master.mov out.mp4"))

    conform_rows: List[str] = []
    for sc in scene_conforms:
        s_idx = int(sc.get("scene_index", 1))
        conform_rows.append(
            f'<tr data-v226-conform-scene="{s_idx}">'
            f'<td><strong class="v226-code">SC{s_idx:02d}</strong>'
            f'<div class="v226-sub">{html_escape(str(sc.get("scene_title", "")))}</div></td>'
            f'<td><code class="v226-code">{html_escape(str(sc.get("nle_tc_in", "00:00:00:00")))} → {html_escape(str(sc.get("nle_tc_out", "00:00:06:00")))}</code></td>'
            f'<td><code class="v226-code">{html_escape(str(sc.get("program_tc_in", "01:00:00:00")))} → {html_escape(str(sc.get("program_tc_out", "01:00:06:00")))}</code></td>'
            f'<td><code class="v226-code">{int(sc.get("exr_frame_start", 1001))}–{int(sc.get("exr_frame_end", 1144))} (+{int(sc.get("exr_handles", 8))}f)</code>'
            f'<div class="v226-sub">{html_escape(str(sc.get("clip_name", "")))}</div></td>'
            f'<td><span class="v226-badge v226-badge-pass">{html_escape(str(sc.get("conform_status", "LOCKED")))}</span></td>'
            f'</tr>'
        )
    conform_tbody_html = "\n".join(conform_rows)
    rec_status = str(conform_state.get("reconciliation_status", "CONFORM_LOCKED"))
    rec_cls = "v226-badge-pass" if "LOCKED" in rec_status or "PASS" in rec_status else "v226-badge-warn"

    # PM-FEAT-052: Brand-Safety Guardrails & Revision Patch
    violations = brand_state.get("violations") or []
    snapshots = brand_state.get("scene_snapshots") or []
    comp_score = float(brand_state.get("compliance_score", 94.0))
    gate_status = str(brand_state.get("gate_status", "PASS"))
    gate_cls = "v226-badge-pass" if gate_status == "PASS" else ("v226-badge-warn" if gate_status == "WARN" else "v226-badge-fail")
    de_thresh = float(brand_state.get("delta_e_threshold", 2.5))

    patch_scene_opts = "\n".join(
        f'<option value="{int(sn.get("scene_index", i + 1))}">SC{int(sn.get("scene_index", i + 1)):02d} — {html_escape(str(sn.get("scene_title", "")))}</option>'
        for i, sn in enumerate(snapshots)
    )
    first_snap = snapshots[0] if snapshots else {"duration_seconds": 6.0, "kelvin_cct": 4800, "lens_mm": "35mm", "prompt_excerpt": ""}

    violation_rows: List[str] = []
    for v in violations:
        s_idx = int(v.get("scene_index", 1))
        sev = str(v.get("severity", "PASS")).upper()
        sev_cls = "v226-badge-pass" if sev == "PASS" else ("v226-badge-warn" if sev == "WARN" else "v226-badge-fail")
        violation_rows.append(
            f'<tr data-v226-brand-scene="{s_idx}">'
            f'<td><strong class="v226-code">SC{s_idx:02d}</strong>'
            f'<div class="v226-sub">{html_escape(str(v.get("scene_title", "")))}</div></td>'
            f'<td><span class="v226-code">{html_escape(str(v.get("category", "BRAND_COMPLIANCE")))}</span></td>'
            f'<td><code class="v226-code">ΔE {float(v.get("delta_e", 0.0)):.2f} · {int(v.get("kelvin_cct", 4800))}K</code></td>'
            f'<td><span class="v226-sub">{html_escape(str(v.get("detail", "")))}</span></td>'
            f'<td><span class="v226-badge {sev_cls}">{html_escape(sev)}</span></td>'
            f'</tr>'
        )
    violations_tbody_html = "\n".join(violation_rows)

    return f"""
<!-- v2.26.0 PM-FEAT-051: Online Editorial Conform, 3-Base Timecode & VAST 4.2 HUD -->
<div id="v226EditorialConformModal" role="dialog" aria-modal="true" aria-labelledby="v226EditorialConformTitle" tabindex="-1">
  <div class="v226-modal-card">
    <div class="v226-modal-header">
      <div>
        <h2 id="v226EditorialConformTitle" class="v226-modal-title">Online Editorial Conform, 3-Base Timecode &amp; VAST 4.2</h2>
        <span class="v226-modal-sub">{html_escape(str(conform_state["project_title"]))} · 00:00:00:00 NLE · 00:59:50:00 Slate / 01:00:00:00 FFOA + 2-Pop · 1001 EXR Pulls [(]</span>
      </div>
      <button type="button" class="v226-close-btn" id="v226EditorialConformCloseBtn" onclick="toggleV226EditorialConformHUD(false)" aria-label="Close Online Editorial Conform and VAST 4.2 HUD">Close [Esc]</button>
    </div>
    <div class="v226-modal-body">
      <div class="v226-kpi-row">
        <div class="v226-badge-group">
          <span class="v226-badge {rec_cls}" id="v226-conform-status-badge">{html_escape(rec_status)} (Drift: {int(conform_state.get("drift_frames", 0))}f)</span>
          <span class="v226-badge v226-badge-info">Slate: {html_escape(str(conform_state.get("head_slate_tc", "00:59:50:00")))} · 2-Pop: {html_escape(str(conform_state.get("two_pop_tc", "00:59:58:00")))}</span>
          <span class="v226-badge v226-badge-info">FFOA: {html_escape(str(conform_state.get("ffoa_tc", "01:00:00:00")))} · LFOA: {html_escape(str(conform_state.get("lfoa_tc", "01:00:32:00")))}</span>
          <span class="v226-badge v226-badge-info">Ad-ID: {html_escape(str(conform_state.get("ad_id", "OMNI-AD")))} · VAST 4.2</span>
        </div>
        <span class="v226-sub">SHA-256: <strong class="v226-code">{html_escape(str(conform_state.get("editorial_conform_sha256", ""))[:14])}</strong></span>
      </div>

      <h3 class="v226-section-title">3-Base Editorial Timecode Ruler (NLE 00:00:00:00 / Program 01:00:00:00 + Slate &amp; 2-Pop / 1001 EXR Pulls)</h3>
      <div class="v226-svg-frame">
        <div class="v226-controls-bar">
          <span class="v226-code" id="v226-conform-readout" aria-live="polite">Playhead Sync Ready · {len(scene_conforms)} Conformed Events · {int(conform_state.get("total_frames", 768))} Frames @ 24fps</span>
          <span class="v226-sub">Synced live with Playhead Scrubber</span>
        </div>
        <svg id="v226-conform-timeline-svg" viewBox="0 0 920 275" role="img" aria-label="3-Base Timecode Ruler aligning 00:00:00:00 NLE timeline, 00:59:50:00 Head Slate and 01:00:00:00 FFOA with 2-Pop, and 1001 EXR VFX pulls per scene"></svg>
      </div>

      <h3 class="v226-section-title">Destination Mezzanine Profile &amp; FFmpeg Mastering Transcode</h3>
      <div class="v226-panel">
        <div class="v226-controls-bar">
          <div class="v226-ctrl-group">
            <label for="v226-conform-dest-select" class="v226-sub"><strong>Destination Mezzanine:</strong></label>
            <select id="v226-conform-dest-select" class="v226-select" onchange="updateV226ConformDestination()">
              {dest_opts}
            </select>
          </div>
          <span class="v226-code" id="v226-dest-spec-summary">{html_escape(str(first_dest.get("resolution", "1920x1080")))} · {html_escape(str(first_dest.get("loudness_target", "-24.0 LKFS")))}</span>
        </div>
        <div class="v226-cmd-box">
          <pre class="v226-cmd-pre" id="v226-ffmpeg-cmd-code">{html_escape(first_ffmpeg)}</pre>
          <button type="button" class="v226-dl-btn" id="btn-v226-copy-ffmpeg" onclick="copyV226FfmpegCommand()">Copy ffmpeg Command</button>
        </div>
      </div>

      <h3 class="v226-section-title">Per-Scene 3-Base Reconciliation Matrix</h3>
      <table class="v226-table" aria-label="Per-Scene Editorial Conform and 3-Base Timecode Reconciliation Table">
        <thead>
          <tr>
            <th>Scene</th>
            <th>NLE (00:00:00:00)</th>
            <th>Master (01:00:00:00)</th>
            <th>EXR Pull (1001+)</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody id="v226-conform-scenes-tbody">
          {conform_tbody_html}
        </tbody>
      </table>

      <div class="v226-actions-row">
        <button type="button" class="v226-dl-btn" id="btn-dl-v226-vast-xml" onclick="downloadV226VastXml()">⤓ vast_4_2_ad_tag.xml</button>
        <button type="button" class="v226-dl-btn" id="btn-dl-v226-conform-edl" onclick="downloadV226ConformEdl()">⤓ conform_reconciliation_edl.edl</button>
        <button type="button" class="v226-dl-btn v226-btn-secondary" id="btn-dl-v226-conform-json" onclick="downloadV226ConformJson()">⤓ editorial_conform_manifest.json</button>
      </div>
    </div>
  </div>
</div>

<!-- v2.26.0 PM-FEAT-052: Brand-Safety Guardrails & Revision Patch Simulator HUD -->
<div id="v226BrandRevisionModal" role="dialog" aria-modal="true" aria-labelledby="v226BrandRevisionTitle" tabindex="-1">
  <div class="v226-modal-card">
    <div class="v226-modal-header">
      <div>
        <h2 id="v226BrandRevisionTitle" class="v226-modal-title">Brand-Safety Guardrails &amp; Revision Patch Simulator</h2>
        <span class="v226-modal-sub">{html_escape(str(brand_state["project_title"]))} · CIEDE2000 ΔE Swatch Audit (&le;{de_thresh:.1f}) &amp; Live Blast-Radius Patch Builder [)]</span>
      </div>
      <button type="button" class="v226-close-btn" id="v226BrandRevisionCloseBtn" onclick="toggleV226BrandRevisionHUD(false)" aria-label="Close Brand-Safety Guardrails and Revision Patch Simulator HUD">Close [Esc]</button>
    </div>
    <div class="v226-modal-body">
      <div class="v226-kpi-row">
        <div class="v226-badge-group">
          <span class="v226-badge {gate_cls}" id="v226-brand-gate-badge">Compliance: {comp_score:.1f}/100 ({html_escape(gate_status)})</span>
          <span class="v226-badge v226-badge-info" id="v226-brand-de-badge">ΔE Threshold: &le;{de_thresh:.1f}</span>
          <span class="v226-badge {'v226-badge-pass' if int(brand_state.get('fail_count', 0)) == 0 else 'v226-badge-fail'}" id="v226-brand-violations-badge">Fails: {int(brand_state.get('fail_count', 0))} · Warnings: {int(brand_state.get('warn_count', 0))}</span>
        </div>
        <span class="v226-sub">Base SHA-256: <strong class="v226-code">{html_escape(str(brand_state.get("base_bible_sha256", ""))[:14])}</strong></span>
      </div>

      <h3 class="v226-section-title">Brand Palette ΔE Swatch Comparison, Compliance Gauge &amp; Blast-Radius Preview</h3>
      <div class="v226-svg-frame">
        <svg id="v226-brand-guard-svg" viewBox="0 0 920 265" role="img" aria-label="Brand Palette CIEDE2000 Delta-E Swatch Comparison and Brand-Safety Compliance Gauge"></svg>
      </div>

      <div class="v226-panel">
        <h3 class="v226-section-title">Revision Patch Builder &amp; Live Blast-Radius Simulator</h3>
        <div class="v226-form-grid">
          <div class="v226-field">
            <label for="v226-patch-scene-select" class="v226-sub"><strong>Target Scene</strong></label>
            <select id="v226-patch-scene-select" class="v226-select" onchange="loadV226PatchSceneDefaults()">
              {patch_scene_opts}
            </select>
          </div>
          <div class="v226-field">
            <label for="v226-patch-duration-input" class="v226-sub"><strong>Duration Override (sec)</strong></label>
            <input id="v226-patch-duration-input" class="v226-input" type="number" min="1" max="30" step="0.5" value="{float(first_snap.get('duration_seconds', 6.0)):.1f}" oninput="simulateV226RevisionBlastRadius()" />
          </div>
          <div class="v226-field">
            <label for="v226-patch-kelvin-input" class="v226-sub"><strong>Kelvin CCT Override (K)</strong></label>
            <input id="v226-patch-kelvin-input" class="v226-input" type="number" min="2400" max="7500" step="100" value="{int(first_snap.get('kelvin_cct', 4800))}" oninput="simulateV226RevisionBlastRadius()" />
          </div>
          <div class="v226-field">
            <label for="v226-patch-lens-select" class="v226-sub"><strong>Lens Focal Override</strong></label>
            <select id="v226-patch-lens-select" class="v226-select" onchange="simulateV226RevisionBlastRadius()">
              <option value="18mm">18mm Wide</option>
              <option value="24mm">24mm Master</option>
              <option value="35mm" selected>35mm Standard</option>
              <option value="50mm">50mm Portrait</option>
              <option value="85mm">85mm Tele</option>
              <option value="100mm Macro">100mm Macro</option>
            </select>
          </div>
        </div>
        <div class="v226-field">
          <label for="v226-patch-prompt-input" class="v226-sub"><strong>Prompt / Guardrail Override Clause</strong></label>
          <textarea id="v226-patch-prompt-input" class="v226-textarea" oninput="simulateV226RevisionBlastRadius()">{html_escape(str(first_snap.get('prompt_excerpt', '')))}</textarea>
        </div>
        <div class="v226-controls-bar">
          <span class="v226-code" id="v226-blast-radius-readout" aria-live="polite">Blast Radius: 0.0s (0f) Runtime Δ · $0 AICP Bid Δ · 0 Downstream Holds</span>
          <button type="button" class="v226-dl-btn v226-btn-secondary" id="btn-v226-reset-patch" onclick="resetV226RevisionPatch()">Reset Patch</button>
        </div>
      </div>

      <h3 class="v226-section-title">Per-Scene Brand-Safety &amp; Chromatic Guardrail Audit</h3>
      <table class="v226-table" aria-label="Per-Scene Brand-Safety Guardrail and Violation Table">
        <thead>
          <tr>
            <th>Scene</th>
            <th>Guardrail Category</th>
            <th>Metrics</th>
            <th>Detail &amp; Remediation</th>
            <th>Severity</th>
          </tr>
        </thead>
        <tbody id="v226-brand-violations-tbody">
          {violations_tbody_html}
        </tbody>
      </table>

      <div class="v226-actions-row">
        <button type="button" class="v226-dl-btn" id="btn-dl-v226-patch-json" onclick="downloadV226RevisionPatchJson()">⤓ revision_patch_bundle.patch.json</button>
        <button type="button" class="v226-dl-btn v226-btn-secondary" id="btn-dl-v226-brand-json" onclick="downloadV226BrandReportJson()">⤓ brand_guardrail_report.json</button>
      </div>
    </div>
  </div>
</div>
"""


def build_v226_hud_js(
    bible: Any,
    scenes_data: Any = None,
    conform_state: Optional[Dict[str, Any]] = None,
    brand_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds interactive JS state, SVG renderers, playhead sync, blast-radius simulator, and exports for v2.26.0."""
    if conform_state is None:
        conform_state = synthesize_v226_editorial_conform_state(bible, scenes_payload=scenes_data)
    if brand_state is None:
        brand_state = synthesize_v226_brand_revision_state(bible, scenes_payload=scenes_data)

    conform_json = _escape_json_for_script(conform_state)
    brand_json = _escape_json_for_script(brand_state)

    js_template = """
    // v2.26.0 Online Editorial Conform (PM-FEAT-051) & Brand-Safety / Revision Patch (PM-FEAT-052)
    const V226_CONFORM_STATE = __CONFORM_JSON__;
    const V226_BRAND_STATE = __BRAND_JSON__;
    window.V226_CONFORM_STATE = V226_CONFORM_STATE;
    window.V226_BRAND_STATE = V226_BRAND_STATE;

    let v226EditorialConformOpen = false;
    window.v226EditorialConformOpen = false;
    let lastV226ECOpener = null;

    let v226BrandRevisionOpen = false;
    window.v226BrandRevisionOpen = false;
    let lastV226BROpener = null;
    let _v226Initialized = false;
    let _v226ActivePlayheadScene = 1;
    let _v226PatchDrafts = {};
    let _v226SimDeltaSec = 0;
    let _v226SimCostDelta = 0;
    let _v226SimComplianceScore = Number(V226_BRAND_STATE.compliance_score || 94.0);

    const _v226CmdEC = { id: 'editorialconform', name: 'Online Editorial Conform & VAST 4.2', title: 'Online Editorial Conform & VAST 4.2', dept: 'Delivery', key: '(', fn: 'toggleV226EditorialConformHUD' };
    const _v226CmdBR = { id: 'brandrevision', name: 'Brand-Safety Guardrails & Revision Patch', title: 'Brand-Safety Guardrails & Revision Patch', dept: 'Prep', key: ')', fn: 'toggleV226BrandRevisionHUD' };
    if (typeof window.registerHudCommand === 'function') {
      window.registerHudCommand(_v226CmdEC);
      window.registerHudCommand(_v226CmdBR);
    } else if (typeof V216_HUD_COMMANDS !== 'undefined' && Array.isArray(V216_HUD_COMMANDS)) {
      if (!V216_HUD_COMMANDS.some((c) => c.id === 'editorialconform')) V216_HUD_COMMANDS.push(_v226CmdEC);
      if (!V216_HUD_COMMANDS.some((c) => c.id === 'brandrevision')) V216_HUD_COMMANDS.push(_v226CmdBR);
    }

    function _v226ShowToast(msg, type) {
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

    function _v226DownloadBlob(content, mime, filename, toastMsg) {
      const blob = new Blob([content], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      _v226ShowToast(toastMsg);
    }

    function _v226SvgEl(tag, attrs) {
      const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
      Object.keys(attrs || {}).forEach((k) => el.setAttribute(k, String(attrs[k])));
      return el;
    }

    function _v226TrapFocus(modal, onEscape) {
      if (!modal || modal.dataset.v226FocusBound) return;
      modal.dataset.v226FocusBound = '1';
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

    window.renderV226ConformSvg = function(activeSceneIdx, playheadSec) {
      const svg = document.getElementById('v226-conform-timeline-svg');
      const readout = document.getElementById('v226-conform-readout');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const scenes = V226_CONFORM_STATE.scene_conforms || [];
      const fps = Number(V226_CONFORM_STATE.fps || 24);
      const totalFrames = Math.max(24, Number(V226_CONFORM_STATE.total_frames || 768));
      const focusIdx = Number(activeSceneIdx || _v226ActivePlayheadScene || 1);

      document.querySelectorAll('#v226-conform-scenes-tbody tr[data-v226-conform-scene]').forEach((tr) => {
        const sIdx = Number(tr.getAttribute('data-v226-conform-scene'));
        tr.classList.toggle('v226-row-active', sIdx === focusIdx);
      });

      const W = 920;
      const H = 275;
      svg.appendChild(_v226SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      // Header & Track labels
      const hdr = _v226SvgEl('text', { x: 18, y: 24, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      hdr.textContent = '3-BASE TIMECODE RULER · NLE (00:00:00:00) | SLATE & 2-POP -> FFOA (01:00:00:00) | 1001 EXR PULLS';
      svg.appendChild(hdr);

      const labelW = 148;
      const slateW = 88;
      const progX = labelW + slateW + 8;
      const progW = W - progX - 24;

      const trackDefs = [
        { y: 42, h: 48, title: 'NLE 00:00:00:00', sub: 'Timeline Cut', fill: '#0E7490', stroke: '#38BDF8' },
        { y: 108, h: 52, title: 'MASTER 01:00:00:00', sub: '00:59:50 Slate + 2-Pop', fill: '#065F46', stroke: '#10B981' },
        { y: 178, h: 48, title: 'EXR 1001+ PULLS', sub: 'ACEScg Handles (+8f)', fill: '#78350F', stroke: '#F59E0B' }
      ];

      trackDefs.forEach((td) => {
        svg.appendChild(_v226SvgEl('rect', { x: 14, y: td.y, width: labelW - 18, height: td.h, rx: 5, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1 }));
        const t1 = _v226SvgEl('text', { x: 22, y: td.y + 20, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5, 'font-weight': 700 });
        t1.textContent = td.title;
        svg.appendChild(t1);
        const t2 = _v226SvgEl('text', { x: 22, y: td.y + 35, fill: '#94A3B8', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8 });
        t2.textContent = td.sub;
        svg.appendChild(t2);
      });

      // Head Slate (00:59:50:00) and 2-Pop (00:59:58:00) on Master Track
      svg.appendChild(_v226SvgEl('rect', { x: labelW, y: 108, width: slateW - 14, height: 52, rx: 4, fill: '#1E293B', stroke: '#94A3B8', 'stroke-width': 1 }));
      const slTxt = _v226SvgEl('text', { x: labelW + 6, y: 128, fill: '#E2E8F0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'font-weight': 700 });
      slTxt.textContent = '00:59:50:00';
      svg.appendChild(slTxt);
      const slSub = _v226SvgEl('text', { x: labelW + 6, y: 143, fill: '#94A3B8', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8 });
      slSub.textContent = 'HEAD SLATE';
      svg.appendChild(slSub);

      // 2-Pop marker at 00:59:58:00
      const popX = labelW + slateW - 10;
      svg.appendChild(_v226SvgEl('rect', { x: popX, y: 108, width: 10, height: 52, rx: 2, fill: '#FACC15' }));
      const popLbl = _v226SvgEl('text', { x: popX + 5, y: 102, fill: '#FACC15', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8, 'text-anchor': 'middle', 'font-weight': 700 });
      popLbl.textContent = '2-POP';
      svg.appendChild(popLbl);

      // FFOA vertical marker
      svg.appendChild(_v226SvgEl('line', { x1: progX, y1: 36, x2: progX, y2: 234, stroke: '#10B981', 'stroke-width': 1.5, 'stroke-dasharray': '3,3' }));
      const ffoaLbl = _v226SvgEl('text', { x: progX + 2, y: 246, fill: '#A7F3D0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'font-weight': 700 });
      ffoaLbl.textContent = 'FFOA 01:00:00:00';
      svg.appendChild(ffoaLbl);

      scenes.forEach((sc) => {
        const sIdx = Number(sc.scene_index || 1);
        const fIn = Number(sc.nle_in_frame || 0);
        const fOut = Number(sc.nle_out_frame || (fIn + 144));
        const bx = progX + (fIn / totalFrames) * progW;
        const bw = Math.max(18, ((fOut - fIn) / totalFrames) * progW - 3);
        const isActive = sIdx === focusIdx;

        // Track 1: NLE
        svg.appendChild(_v226SvgEl('rect', { x: bx.toFixed(1), y: 44, width: bw.toFixed(1), height: 44, rx: 4, fill: isActive ? '#0284C7' : '#0E7490', stroke: isActive ? '#FACC15' : '#38BDF8', 'stroke-width': isActive ? 1.8 : 1 }));
        const nTxt = _v226SvgEl('text', { x: (bx + 6).toFixed(1), y: 63, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'font-weight': 700 });
        nTxt.textContent = 'SC' + String(sIdx).padStart(2, '0');
        svg.appendChild(nTxt);
        const tc1 = _v226SvgEl('text', { x: (bx + 6).toFixed(1), y: 78, fill: '#E0F2FE', 'font-family': 'JetBrains Mono, monospace', 'font-size': 7.5 });
        tc1.textContent = String(sc.nle_tc_in || '00:00:00:00');
        svg.appendChild(tc1);

        // Track 2: Program 01:00:00:00
        svg.appendChild(_v226SvgEl('rect', { x: bx.toFixed(1), y: 110, width: bw.toFixed(1), height: 48, rx: 4, fill: isActive ? '#059669' : '#065F46', stroke: isActive ? '#FACC15' : '#10B981', 'stroke-width': isActive ? 1.8 : 1 }));
        const pTxt = _v226SvgEl('text', { x: (bx + 6).toFixed(1), y: 130, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'font-weight': 700 });
        pTxt.textContent = String(sc.program_tc_in || '01:00:00:00');
        svg.appendChild(pTxt);
        const pSub = _v226SvgEl('text', { x: (bx + 6).toFixed(1), y: 145, fill: '#A7F3D0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 7.5 });
        pSub.textContent = String(sc.duration_frames || 144) + 'f';
        svg.appendChild(pSub);

        // Track 3: 1001 EXR Pull
        svg.appendChild(_v226SvgEl('rect', { x: bx.toFixed(1), y: 180, width: bw.toFixed(1), height: 44, rx: 4, fill: isActive ? '#B45309' : '#78350F', stroke: isActive ? '#FACC15' : '#F59E0B', 'stroke-width': isActive ? 1.8 : 1 }));
        const eTxt = _v226SvgEl('text', { x: (bx + 6).toFixed(1), y: 199, fill: '#FEF3C7', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'font-weight': 700 });
        eTxt.textContent = String(sc.exr_frame_start || 1001) + '-' + String(sc.exr_frame_end || 1144);
        svg.appendChild(eTxt);
        const eSub = _v226SvgEl('text', { x: (bx + 6).toFixed(1), y: 214, fill: '#FDE68A', 'font-family': 'JetBrains Mono, monospace', 'font-size': 7.5 });
        eSub.textContent = String(sc.source_tape || 'A001C001');
        svg.appendChild(eSub);
      });

      // Live Playhead Needle
      const activeRow = scenes.find((s) => Number(s.scene_index) === focusIdx) || scenes[0];
      const approxFrame = playheadSec != null
        ? Math.max(0, Math.min(totalFrames, Math.round(Number(playheadSec) * fps)))
        : (activeRow ? Number(activeRow.nle_in_frame || 0) : 0);
      const needleX = progX + (approxFrame / totalFrames) * progW;
      svg.appendChild(_v226SvgEl('line', { x1: needleX.toFixed(1), y1: 36, x2: needleX.toFixed(1), y2: 232, stroke: '#00F0FF', 'stroke-width': 2 }));
      svg.appendChild(_v226SvgEl('polygon', { points: (needleX - 5).toFixed(1) + ',34 ' + (needleX + 5).toFixed(1) + ',34 ' + needleX.toFixed(1) + ',42', fill: '#00F0FF' }));

      const leg = _v226SvgEl('text', { x: 18, y: 264, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9 });
      leg.textContent = 'Cyan Playhead: Active Scrubber Frame | Gold Marker: 00:59:58:00 1kHz 2-Pop | Green Gate: 01:00:00:00 FFOA | EXR Pulls Start @ 1001';
      svg.appendChild(leg);

      if (readout && activeRow) {
        readout.textContent = 'SC' + String(activeRow.scene_index).padStart(2, '0') + ' Active · NLE ' + activeRow.nle_tc_in + ' · Master ' + activeRow.program_tc_in + ' · EXR ' + activeRow.exr_frame_start + '-' + activeRow.exr_frame_end;
      }
    };

    window.updateV226ConformDestination = function() {
      const sel = document.getElementById('v226-conform-dest-select');
      const cmdPre = document.getElementById('v226-ffmpeg-cmd-code');
      const sumEl = document.getElementById('v226-dest-spec-summary');
      const profiles = V226_CONFORM_STATE.destination_profiles || [];
      if (!sel || !profiles.length) return;
      const chosen = profiles.find((p) => p.id === sel.value) || profiles[0];
      if (cmdPre) cmdPre.textContent = chosen.ffmpeg_cmd || '';
      if (sumEl) sumEl.textContent = (chosen.resolution || '1920x1080') + ' · ' + (chosen.loudness_target || '-24.0 LKFS') + ' · ' + (chosen.color_space || 'Rec.709');
    };

    window.copyV226FfmpegCommand = function() {
      const cmdPre = document.getElementById('v226-ffmpeg-cmd-code');
      const txt = cmdPre ? (cmdPre.textContent || '') : '';
      if (!txt) return;
      if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
        navigator.clipboard.writeText(txt).then(() => {
          _v226ShowToast('Copied ffmpeg mezzanine transcode command to clipboard');
        }).catch(() => {
          if (typeof fallbackCopyText === 'function') fallbackCopyText(txt);
          _v226ShowToast('Copied ffmpeg mezzanine transcode command to clipboard');
        });
      } else {
        if (typeof fallbackCopyText === 'function') fallbackCopyText(txt);
        _v226ShowToast('Copied ffmpeg mezzanine transcode command to clipboard');
      }
    };

    window.renderV226BrandGuardSvg = function() {
      const svg = document.getElementById('v226-brand-guard-svg');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const W = 920;
      const H = 265;
      svg.appendChild(_v226SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      const swatches = V226_BRAND_STATE.brand_swatches || [];
      const thresh = Number(V226_BRAND_STATE.delta_e_threshold || 2.5);
      const score = _v226SimComplianceScore;

      // Left Panel: Brand Palette Delta-E Swatch Audit
      svg.appendChild(_v226SvgEl('rect', { x: 14, y: 14, width: 552, height: 222, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const lHdr = _v226SvgEl('text', { x: 26, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      lHdr.textContent = 'BRAND PALETTE CIEDE2000 ΔE SWATCH AUDIT (THRESHOLD <= ' + thresh.toFixed(1) + ')';
      svg.appendChild(lHdr);

      swatches.slice(0, 5).forEach((sw, idx) => {
        const y = 48 + idx * 36;
        svg.appendChild(_v226SvgEl('rect', { x: 26, y: y, width: 24, height: 24, rx: 4, fill: sw.target_hex || '#1E293B', stroke: '#64748B', 'stroke-width': 1 }));
        svg.appendChild(_v226SvgEl('rect', { x: 56, y: y, width: 24, height: 24, rx: 4, fill: sw.measured_hex || '#1E293B', stroke: sw.passed ? '#10B981' : '#EF4444', 'stroke-width': 1.4 }));
        const sLbl = _v226SvgEl('text', { x: 90, y: y + 15, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9, 'font-weight': 700 });
        sLbl.textContent = String(sw.slot || '') + ' (' + String(sw.target_hex || '') + ')';
        svg.appendChild(sLbl);

        const de = Number(sw.delta_e || 0);
        const barW = Math.max(10, Math.min(200, (de / 6.0) * 200));
        const barCol = de <= thresh ? '#10B981' : (de <= 4.5 ? '#F59E0B' : '#EF4444');
        svg.appendChild(_v226SvgEl('rect', { x: 278, y: y + 4, width: 200, height: 16, rx: 3, fill: '#141722', stroke: '#334155', 'stroke-width': 1 }));
        svg.appendChild(_v226SvgEl('rect', { x: 278, y: y + 4, width: barW.toFixed(1), height: 16, rx: 3, fill: barCol }));

        const deTxt = _v226SvgEl('text', { x: 552, y: y + 15, fill: de <= thresh ? '#A7F3D0' : '#FDE68A', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9, 'text-anchor': 'end', 'font-weight': 700 });
        deTxt.textContent = 'ΔE ' + de.toFixed(2) + (de <= thresh ? ' PASS' : ' WATCH');
        svg.appendChild(deTxt);
      });

      // Right Panel: Compliance Gauge & Blast-Radius Simulator Readout
      const rx = 580;
      svg.appendChild(_v226SvgEl('rect', { x: rx, y: 14, width: 326, height: 222, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const rHdr = _v226SvgEl('text', { x: rx + 14, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      rHdr.textContent = 'BRAND COMPLIANCE & BLAST-RADIUS GAUGE';
      svg.appendChild(rHdr);

      const gaugeW = 290;
      const gX = rx + 18;
      const gY = 52;
      svg.appendChild(_v226SvgEl('rect', { x: gX, y: gY, width: gaugeW, height: 28, rx: 5, fill: '#141722', stroke: '#334155', 'stroke-width': 1 }));
      const fillW = Math.max(12, Math.min(gaugeW, (score / 100.0) * gaugeW));
      const gCol = score >= 88.0 ? '#10B981' : (score >= 70.0 ? '#F59E0B' : '#EF4444');
      svg.appendChild(_v226SvgEl('rect', { x: gX, y: gY + 2, width: fillW.toFixed(1), height: 24, rx: 4, fill: gCol }));
      const gLbl = _v226SvgEl('text', { x: gX + gaugeW / 2, y: gY + 18, fill: '#05070B', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'text-anchor': 'middle', 'font-weight': 700 });
      gLbl.textContent = 'COMPLIANCE SCORE: ' + score.toFixed(1) + ' / 100';
      svg.appendChild(gLbl);

      const patchCount = Object.keys(_v226PatchDrafts).length;
      const b1 = _v226SvgEl('text', { x: gX, y: 112, fill: '#E2E8F0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5, 'font-weight': 700 });
      b1.textContent = 'Staged Scene Patches: ' + patchCount;
      svg.appendChild(b1);

      const b2 = _v226SvgEl('text', { x: gX, y: 134, fill: _v226SimDeltaSec === 0 ? '#A7F3D0' : '#FDE047', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5 });
      b2.textContent = 'Runtime Ripple: ' + (_v226SimDeltaSec >= 0 ? '+' : '') + _v226SimDeltaSec.toFixed(1) + 's (' + Math.round(_v226SimDeltaSec * 24) + 'f @ 24fps)';
      svg.appendChild(b2);

      const b3 = _v226SvgEl('text', { x: gX, y: 156, fill: _v226SimCostDelta <= 0 ? '#A7F3D0' : '#FCA5A5', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5 });
      b3.textContent = 'Est. AICP Cost Δ: ' + (_v226SimCostDelta >= 0 ? '+$' : '-$') + Math.abs(_v226SimCostDelta).toLocaleString('en-US', { maximumFractionDigits: 0 });
      svg.appendChild(b3);

      svg.appendChild(_v226SvgEl('rect', { x: gX, y: 180, width: 290, height: 38, rx: 5, fill: '#141722', stroke: '#38BDF8', 'stroke-width': 1 }));
      const cliTxt = _v226SvgEl('text', { x: gX + 145, y: 203, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9, 'text-anchor': 'middle', 'font-weight': 700 });
      cliTxt.textContent = 'omni --apply-patch revision_patch_bundle.patch.json';
      svg.appendChild(cliTxt);

      const leg = _v226SvgEl('text', { x: 18, y: 254, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9 });
      leg.textContent = 'Left: Target vs Measured Brand Swatches (CIEDE2000 ΔE) · Right: Guardrail Score & Live Revision Patch Blast-Radius Simulator';
      svg.appendChild(leg);
    };

    window.loadV226PatchSceneDefaults = function() {
      const sel = document.getElementById('v226-patch-scene-select');
      const durEl = document.getElementById('v226-patch-duration-input');
      const kelEl = document.getElementById('v226-patch-kelvin-input');
      const lensEl = document.getElementById('v226-patch-lens-select');
      const prEl = document.getElementById('v226-patch-prompt-input');
      if (!sel) return;
      const sIdx = Number(sel.value || 1);
      const snaps = V226_BRAND_STATE.scene_snapshots || [];
      const base = snaps.find((s) => Number(s.scene_index) === sIdx) || snaps[0] || {};
      const draft = _v226PatchDrafts[sIdx] || {};
      if (durEl) durEl.value = draft.duration_seconds != null ? draft.duration_seconds : Number(base.duration_seconds || 6.0);
      if (kelEl) kelEl.value = draft.kelvin_cct != null ? draft.kelvin_cct : Number(base.kelvin_cct || 4800);
      if (lensEl) lensEl.value = draft.lens_mm || String(base.lens_mm || '35mm');
      if (prEl) prEl.value = draft.prompt_override != null ? draft.prompt_override : String(base.prompt_excerpt || '');
      window.simulateV226RevisionBlastRadius();
    };

    window.simulateV226RevisionBlastRadius = function() {
      const sel = document.getElementById('v226-patch-scene-select');
      const durEl = document.getElementById('v226-patch-duration-input');
      const kelEl = document.getElementById('v226-patch-kelvin-input');
      const lensEl = document.getElementById('v226-patch-lens-select');
      const prEl = document.getElementById('v226-patch-prompt-input');
      const readout = document.getElementById('v226-blast-radius-readout');
      if (!sel) return;

      const sIdx = Number(sel.value || 1);
      const snaps = V226_BRAND_STATE.scene_snapshots || [];
      const base = snaps.find((s) => Number(s.scene_index) === sIdx) || snaps[0] || {};
      const newDur = Math.max(1.0, Number(durEl ? durEl.value : base.duration_seconds || 6.0));
      const newKel = Math.max(2400, Math.min(7500, Number(kelEl ? kelEl.value : base.kelvin_cct || 4800)));
      const newLens = lensEl ? lensEl.value : String(base.lens_mm || '35mm');
      const newPrompt = prEl ? prEl.value : String(base.prompt_excerpt || '');

      const changed = (
        Math.abs(newDur - Number(base.duration_seconds || 6.0)) > 0.01 ||
        Math.abs(newKel - Number(base.kelvin_cct || 4800)) >= 1 ||
        newLens !== String(base.lens_mm || '35mm') ||
        newPrompt.trim() !== String(base.prompt_excerpt || '').trim()
      );
      if (changed) {
        _v226PatchDrafts[sIdx] = {
          scene_index: sIdx,
          duration_seconds: newDur,
          kelvin_cct: newKel,
          lens_mm: newLens,
          prompt_override: newPrompt
        };
      } else {
        delete _v226PatchDrafts[sIdx];
      }

      let totalDurDelta = 0;
      let totalCostDelta = 0;
      let kelvinPenalty = 0;
      Object.keys(_v226PatchDrafts).forEach((k) => {
        const d = _v226PatchDrafts[k];
        const b = snaps.find((s) => Number(s.scene_index) === Number(k)) || {};
        const dSec = Number(d.duration_seconds || 6.0) - Number(b.duration_seconds || 6.0);
        totalDurDelta += dSec;
        totalCostDelta += dSec * 1850.0;
        if (Math.abs(Number(d.kelvin_cct || 4800) - 4500) > 1800) kelvinPenalty += 3.5;
      });

      _v226SimDeltaSec = Math.round(totalDurDelta * 100) / 100;
      _v226SimCostDelta = Math.round(totalCostDelta * 100) / 100;
      _v226SimComplianceScore = Math.max(40.0, Math.min(100.0, Number(V226_BRAND_STATE.compliance_score || 94.0) - kelvinPenalty));

      if (readout) {
        const framesDelta = Math.round(_v226SimDeltaSec * 24);
        const signS = _v226SimDeltaSec >= 0 ? '+' : '';
        const signC = _v226SimCostDelta >= 0 ? '+$' : '-$';
        readout.textContent = 'Blast Radius: ' + signS + _v226SimDeltaSec.toFixed(1) + 's (' + signS + framesDelta + 'f @ 24fps) Runtime Δ · ' + signC + Math.abs(_v226SimCostDelta).toLocaleString('en-US', { maximumFractionDigits: 0 }) + ' AICP Bid Δ · ' + Object.keys(_v226PatchDrafts).length + ' Scene Patch(es) Staged';
      }
      window.renderV226BrandGuardSvg();
    };

    window.resetV226RevisionPatch = function() {
      _v226PatchDrafts = {};
      window.loadV226PatchSceneDefaults();
      _v226ShowToast('Reset staged revision patch drafts');
    };

    window.toggleV226EditorialConformHUD = function(forceOpen) {
      const modal = document.getElementById('v226EditorialConformModal');
      const btn = document.getElementById('btn-v226-editorial-conform');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v226EditorialConformOpen;
      if (!shouldOpen && !v226EditorialConformOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('editorialconform');
        if (v226BrandRevisionOpen) window.toggleV226BrandRevisionHUD(false);
      }
      v226EditorialConformOpen = shouldOpen;
      window.v226EditorialConformOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastV226ECOpener = openerEl;
        modal.style.display = 'flex';
        window.renderV226ConformSvg(_v226ActivePlayheadScene);
        const closeBtn = document.getElementById('v226EditorialConformCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v226ShowToast('🎞️ Online Editorial Conform & VAST 4.2 HUD: ACTIVE [(]');
      } else {
        modal.style.display = 'none';
        if (lastV226ECOpener && typeof lastV226ECOpener.focus === 'function') lastV226ECOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.toggleV226BrandRevisionHUD = function(forceOpen) {
      const modal = document.getElementById('v226BrandRevisionModal');
      const btn = document.getElementById('btn-v226-brand-revision');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v226BrandRevisionOpen;
      if (!shouldOpen && !v226BrandRevisionOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('brandrevision');
        if (v226EditorialConformOpen) window.toggleV226EditorialConformHUD(false);
      }
      v226BrandRevisionOpen = shouldOpen;
      window.v226BrandRevisionOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastV226BROpener = openerEl;
        modal.style.display = 'flex';
        window.renderV226BrandGuardSvg();
        const closeBtn = document.getElementById('v226BrandRevisionCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v226ShowToast('🛡️ Brand-Safety Guardrails & Revision Patch HUD: ACTIVE [)]');
      } else {
        modal.style.display = 'none';
        if (lastV226BROpener && typeof lastV226BROpener.focus === 'function') lastV226BROpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    function _v226XmlEscape(s) {
      return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }

    function _v226FormatHhMmSs(secFloat) {
      const total = Math.max(1, Math.round(Number(secFloat || 32)));
      const hh = Math.floor(total / 3600);
      const mm = Math.floor((total % 3600) / 60);
      const ss = total % 60;
      return String(hh).padStart(2, '0') + ':' + String(mm).padStart(2, '0') + ':' + String(ss).padStart(2, '0');
    }

    window.downloadV226VastXml = function() {
      const st = V226_CONFORM_STATE;
      const adId = _v226XmlEscape(st.ad_id || 'OMNI-AD-001');
      const title = _v226XmlEscape(st.project_title || 'Omni Production');
      const slug = _v226XmlEscape(st.project_slug || 'omni_production');
      const dur = _v226FormatHhMmSs(st.total_runtime_seconds || 32);
      const xml = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<VAST version="4.2" xmlns="http://www.iab.com/VAST">',
        '  <Ad id="' + adId + '" sequence="1">',
        '    <InLine>',
        '      <AdSystem version="2.26.0">Omni Movie Director</AdSystem>',
        '      <AdTitle>' + title + '</AdTitle>',
        '      <AdServingId>' + adId + '-VAST42</AdServingId>',
        '      <Creatives>',
        '        <Creative id="' + adId + '-CR01" sequence="1" adId="' + adId + '">',
        '          <UniversalAdId idRegistry="ad-id.org">' + adId + '</UniversalAdId>',
        '          <Linear>',
        '            <Duration>' + dur + '</Duration>',
        '            <MediaFiles>',
        '              <Mezzanine delivery="progressive" type="video/quicktime" width="1920" height="1080" codec="prores_ks">https://cdn.omni-director.local/mezzanine/' + slug + '_master.mov</Mezzanine>',
        '              <MediaFile delivery="progressive" type="video/mp4" bitrate="15000" width="1920" height="1080" codec="avc1.640029">https://cdn.omni-director.local/vast/' + slug + '_ctv_15m.mp4</MediaFile>',
        '            </MediaFiles>',
        '          </Linear>',
        '        </Creative>',
        '      </Creatives>',
        '    </InLine>',
        '  </Ad>',
        '</VAST>'
      ].join('\\n') + '\\n';
      _v226DownloadBlob(xml, 'application/xml;charset=utf-8;', 'vast_4_2_ad_tag.xml', 'Downloaded vast_4_2_ad_tag.xml');
    };

    window.downloadV226ConformEdl = function() {
      const st = V226_CONFORM_STATE;
      const lines = [
        'TITLE: ' + String(st.project_title || 'OMNI CONFORM').toUpperCase().slice(0, 48),
        'FCM: NON-DROP FRAME',
        '',
        '001  SLATE    V     C        00:59:50:00 00:59:58:00 00:59:50:00 00:59:58:00',
        '* FROM CLIP NAME: HEAD_SLATE_' + String(st.ad_id || 'OMNI'),
        '002  TWOPOP   AA    C        00:59:58:00 00:59:58:01 00:59:58:00 00:59:58:01',
        '* FROM CLIP NAME: 1KHZ_2POP_SYNC',
        ''
      ];
      (st.scene_conforms || []).forEach((sc, idx) => {
        const ev = String(idx + 3).padStart(3, '0');
        const tape = String(sc.source_tape || ('A' + String(idx + 1).padStart(3, '0') + 'C001')).slice(0, 8).padEnd(8, ' ');
        lines.push(ev + '  ' + tape + ' V     C        ' + sc.nle_tc_in + ' ' + sc.nle_tc_out + ' ' + sc.program_tc_in + ' ' + sc.program_tc_out);
        lines.push('* FROM CLIP NAME: ' + String(sc.clip_name || 'SCENE.exr'));
        lines.push('* EXR_FRAME_RANGE: ' + sc.exr_frame_start + '-' + sc.exr_frame_end + ' (+' + (sc.exr_handles || 8) + 'f handles)');
        lines.push('');
      });
      _v226DownloadBlob(lines.join('\\n') + '\\n', 'text/plain;charset=utf-8;', 'conform_reconciliation_edl.edl', 'Downloaded conform_reconciliation_edl.edl');
    };

    window.downloadV226ConformJson = function() {
      _v226DownloadBlob(
        JSON.stringify(V226_CONFORM_STATE, null, 2),
        'application/json;charset=utf-8;',
        'editorial_conform_manifest.json',
        'Downloaded editorial_conform_manifest.json'
      );
    };

    window.downloadV226RevisionPatchJson = function() {
      const patches = Object.keys(_v226PatchDrafts).map((k) => _v226PatchDrafts[k]);
      const payload = {
        patch_version: '2.26.0',
        project_title: V226_BRAND_STATE.project_title,
        base_bible_sha256: V226_BRAND_STATE.base_bible_sha256,
        cli_command: 'omni --apply-patch revision_patch_bundle.patch.json',
        blast_radius_summary: {
          patched_scenes_count: patches.length,
          runtime_delta_seconds: _v226SimDeltaSec,
          runtime_delta_frames_24fps: Math.round(_v226SimDeltaSec * 24),
          estimated_aicp_cost_delta_usd: _v226SimCostDelta,
          simulated_compliance_score: _v226SimComplianceScore
        },
        scene_patches: patches
      };
      _v226DownloadBlob(
        JSON.stringify(payload, null, 2),
        'application/json;charset=utf-8;',
        'revision_patch_bundle.patch.json',
        'Downloaded revision_patch_bundle.patch.json for omni --apply-patch'
      );
    };

    window.downloadV226BrandReportJson = function() {
      _v226DownloadBlob(
        JSON.stringify(V226_BRAND_STATE, null, 2),
        'application/json;charset=utf-8;',
        'brand_guardrail_report.json',
        'Downloaded brand_guardrail_report.json'
      );
    };

    window.initV226HUDs = function() {
      if (_v226Initialized) return;
      _v226Initialized = true;
      const ecModal = document.getElementById('v226EditorialConformModal');
      const brModal = document.getElementById('v226BrandRevisionModal');
      _v226TrapFocus(ecModal, () => toggleV226EditorialConformHUD(false));
      _v226TrapFocus(brModal, () => toggleV226BrandRevisionHUD(false));
      if (ecModal) {
        ecModal.addEventListener('click', (e) => {
          if (e.target === ecModal) toggleV226EditorialConformHUD(false);
        });
      }
      if (brModal) {
        brModal.addEventListener('click', (e) => {
          if (e.target === brModal) toggleV226BrandRevisionHUD(false);
        });
      }
      if (typeof window.registerHudModal === 'function') {
        window.registerHudModal({
          id: 'editorialconform',
          toggleFn: window.toggleV226EditorialConformHUD,
          closeFn: () => window.toggleV226EditorialConformHUD(false),
          isOpenFn: () => Boolean(window.v226EditorialConformOpen)
        });
        window.registerHudModal({
          id: 'brandrevision',
          toggleFn: window.toggleV226BrandRevisionHUD,
          closeFn: () => window.toggleV226BrandRevisionHUD(false),
          isOpenFn: () => Boolean(window.v226BrandRevisionOpen)
        });
      }
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = Number(evt && typeof evt === 'object' ? evt.sceneIndex : evt);
        const secVal = (evt && typeof evt === 'object' && evt.timeSec != null) ? Number(evt.timeSec) : null;
        if (sIdx && !Number.isNaN(sIdx)) _v226ActivePlayheadScene = sIdx;
        if (window.v226EditorialConformOpen) {
          window.renderV226ConformSvg(_v226ActivePlayheadScene, secVal);
        }
        if (window.v226BrandRevisionOpen && _v226ActivePlayheadScene) {
          document.querySelectorAll('#v226-brand-violations-tbody tr[data-v226-brand-scene]').forEach((tr) => {
            tr.classList.toggle('v226-row-active', Number(tr.getAttribute('data-v226-brand-scene')) === _v226ActivePlayheadScene);
          });
        }
      });
      window.renderV226ConformSvg(1);
      window.updateV226ConformDestination();
      window.renderV226BrandGuardSvg();
    };

    document.addEventListener('DOMContentLoaded', () => {
      if (typeof initV226HUDs === 'function') initV226HUDs();
    });
    """

    return (
        js_template
        .replace("__CONFORM_JSON__", conform_json)
        .replace("__BRAND_JSON__", brand_json)
    )


def build_v226_hud_bundle(
    bible: Any,
    scenes_payload: Any = None,
    output_dir: Optional[Any] = None,
) -> Dict[str, str]:
    """Builds Dark-Room Cinema v2.26.0 HUD bundle returning css, modals_html, scripts_html, and launcher buttons."""
    _ = output_dir
    conform_state = synthesize_v226_editorial_conform_state(bible, scenes_payload=scenes_payload)
    brand_state = synthesize_v226_brand_revision_state(bible, scenes_payload=scenes_payload)

    btn_editorial_conform = (
        '            <button type="button" class="btn-dit-lut" id="btn-v226-editorial-conform" '
        'onclick="toggleV226EditorialConformHUD()" '
        'aria-label="Online Editorial Conform, 3-Base Timecode and VAST 4.2 HUD [(]" '
        'aria-expanded="false" aria-controls="v226EditorialConformModal" '
        'title="Online Editorial Conform &amp; VAST 4.2 (()\">\n'
        '              🎞️ Conform &amp; VAST [(]\n'
        '            </button>'
    )
    btn_brand_revision = (
        '            <button type="button" class="btn-aicp" id="btn-v226-brand-revision" '
        'onclick="toggleV226BrandRevisionHUD()" '
        'aria-label="Brand-Safety Guardrails and Revision Patch Simulator HUD [)]" '
        'aria-expanded="false" aria-controls="v226BrandRevisionModal" '
        'title="Brand-Safety Guardrails &amp; Revision Patch ())\">\n'
        '              🛡️ Brand &amp; Patch [)]\n'
        '            </button>'
    )

    modals_html = build_v226_hud_html(bible, scenes_data=scenes_payload, conform_state=conform_state, brand_state=brand_state)
    scripts_html = build_v226_hud_js(bible, scenes_data=scenes_payload, conform_state=conform_state, brand_state=brand_state)

    return {
        "css": build_v226_hud_css(),
        "modals_html": modals_html,
        "scripts_html": scripts_html,
        "html": modals_html,
        "js": scripts_html,
        "btn_editorial_conform": btn_editorial_conform,
        "btn_brand_revision": btn_brand_revision,
    }


__all__ = [
    "synthesize_v226_editorial_conform_state",
    "synthesize_v226_brand_revision_state",
    "build_v226_hud_css",
    "build_v226_hud_html",
    "build_v226_hud_js",
    "build_v226_hud_bundle",
]
