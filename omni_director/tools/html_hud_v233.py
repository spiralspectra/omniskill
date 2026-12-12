"""Modular Dark-Room Cinema HUD Components for PM-FEAT-065 (Picture Car Fleet & Rolling Roadblock)
and PM-FEAT-066 (Volumetric LiDAR Scanning, Photogrammetry & Digital Double Acquisition).
"""

from __future__ import annotations

import json
import math
import re
from html import escape as html_escape
from typing import Any, Dict, List

from omni_director.schemas import MasterProductionBible, __version__


def _sanitize_csv_cell(value: Any) -> str:
    """Neutralizes CSV formula injection (including leading whitespace/tabs/CR) without mutating benign text."""
    if value is None:
        return ""
    raw = str(value)
    stripped = raw.lstrip(" \t\r\n")
    if stripped.startswith(("=", "+", "-", "@")) or raw.startswith(("\t", "\r")):
        return "'" + raw
    return raw


def _finite_float(value: Any, default: float = 0.0) -> float:
    """Preserves exact 0.0 values while replacing None/NaN/Inf with finite default."""
    if value is None or isinstance(value, bool):
        return default
    try:
        f = float(value)
        return f if math.isfinite(f) else default
    except (ValueError, TypeError):
        return default


def _sanitize_json_value(obj: Any) -> Any:
    """Recursively replaces non-finite floats (NaN/Inf) with finite 0.0."""
    if isinstance(obj, float):
        return 0.0 if (math.isnan(obj) or math.isinf(obj)) else obj
    if isinstance(obj, dict):
        return {str(k): _sanitize_json_value(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_json_value(v) for v in obj]
    return obj


def _escape_json_for_script(payload: Any) -> str:
    """Serializes JSON safely for embedding inside HTML <script> blocks using single-pass regex."""
    serialized = json.dumps(_sanitize_json_value(payload), allow_nan=False)
    subs = {
        "</": r"<\/",
        "<!--": r"<\!--",
        "-->": r"--\>",
        "\u2028": r"\u2028",
        "\u2029": r"\u2029",
    }
    return re.sub(r"</|<!--|-->|\u2028|\u2029", lambda m: subs[m.group(0)], serialized)


def synthesize_v233_picture_car_state(bible: MasterProductionBible) -> Dict[str, Any]:
    """Synthesizes real Picture Car Fleet, Insert Trailer & Rolling Roadblock state from the bible."""
    manifest = getattr(bible, "master_picture_car", None)
    if manifest is None:
        from omni_director.tools.picture_car_logistics import compile_picture_car_manifest

        manifest = compile_picture_car_manifest(bible)

    itc = getattr(manifest, "roadblock_itc", None)
    scenes_payload: List[Dict[str, Any]] = []
    for sp in list(getattr(manifest, "scene_specs", None) or []):
        pl = getattr(sp, "towing_payload", None)
        cls_obj = getattr(sp, "picture_car_class", "")
        st_obj = getattr(sp, "clearance_status", "CLEARED")
        scenes_payload.append({
            "scene_index": int(getattr(sp, "scene_index", 1)),
            "picture_car_class": getattr(cls_obj, "value", str(cls_obj)),
            "is_static_lockoff": bool(getattr(sp, "is_static_lockoff", False)),
            "convoy_speed_mps": round(_finite_float(getattr(sp, "convoy_speed_mps", 0.0), 0.0), 2),
            "reaction_time_sec": round(_finite_float(getattr(sp, "reaction_time_sec", 0.75), 0.75), 2),
            "effective_friction_mu": round(_finite_float(getattr(sp, "effective_friction_mu", 0.0), 0.0), 4),
            "braking_distance_m": round(_finite_float(getattr(sp, "braking_distance_m", 0.0), 0.0), 2),
            "min_safe_convoy_gap_m": round(_finite_float(getattr(sp, "min_safe_convoy_gap_m", 0.0), 0.0), 2),
            "planned_convoy_gap_m": round(_finite_float(getattr(sp, "planned_convoy_gap_m", 0.0), 0.0), 2),
            "mode_b_continuous_lock": bool(getattr(sp, "mode_b_continuous_lock", False)),
            "clearance_status": getattr(st_obj, "value", str(st_obj)),
            "tow_vehicle_model": str(getattr(pl, "tow_vehicle_model", "") if pl is not None else ""),
            "trailer_type": str(getattr(pl, "trailer_type", "") if pl is not None else ""),
            "payload_kg": round(_finite_float(getattr(pl, "payload_kg", 0.0) if pl is not None else 0.0, 0.0), 1),
            "tow_rating_kg": round(_finite_float(getattr(pl, "tow_rating_kg", 0.0) if pl is not None else 0.0, 0.0), 1),
            "drawbar_safety_factor": round(_finite_float(getattr(pl, "drawbar_safety_factor", 0.0) if pl is not None else 0.0, 0.0), 2),
        })

    st_m = getattr(manifest, "clearance_status", "CLEARED")
    return {
        "picture_car_token": str(getattr(manifest, "picture_car_token", "")),
        "domain_archetype": str(getattr(manifest, "domain_archetype", "")),
        "storytelling_mode": str(getattr(manifest, "storytelling_mode", "A")),
        "fleet_unit_count": int(getattr(manifest, "fleet_unit_count", len(scenes_payload))),
        "convoy_max_speed_mps": round(_finite_float(getattr(manifest, "convoy_max_speed_mps", 0.0), 0.0), 2),
        "max_braking_distance_m": round(_finite_float(getattr(manifest, "max_braking_distance_m", 0.0), 0.0), 2),
        "trailer_payload_kg": round(_finite_float(getattr(manifest, "trailer_payload_kg", 0.0), 0.0), 1),
        "min_effective_mu": round(_finite_float(getattr(manifest, "min_effective_mu", 0.0), 0.0), 4),
        "itc_clearance_passed": bool(getattr(manifest, "itc_clearance_passed", True)),
        "picture_car_cleared": bool(getattr(manifest, "picture_car_cleared", True)),
        "clearance_status": getattr(st_m, "value", str(st_m)),
        "itc": {
            "itc_required": bool(getattr(itc, "itc_required", False)) if itc is not None else False,
            "permit_authority": str(getattr(itc, "permit_authority", "") if itc is not None else ""),
            "escort_motor_units": int(getattr(itc, "escort_motor_units", 0) if itc is not None else 0),
            "lockup_window_minutes": round(_finite_float(getattr(itc, "lockup_window_minutes", 0.0) if itc is not None else 0.0, 0.0), 1),
            "closure_corridor_km": round(_finite_float(getattr(itc, "closure_corridor_km", 0.0) if itc is not None else 0.0, 0.0), 2),
            "itc_radio_channel": str(getattr(itc, "itc_radio_channel", "") if itc is not None else ""),
        },
        "violations": [str(v) for v in list(getattr(manifest, "violations", None) or [])],
        "scenes": scenes_payload,
    }


def synthesize_v233_volumetric_scan_state(bible: MasterProductionBible) -> Dict[str, Any]:
    """Synthesizes real Volumetric LiDAR, Photogrammetry & Digital Double state from the bible."""
    manifest = getattr(bible, "master_volumetric_scan", None)
    if manifest is None:
        from omni_director.tools.lidar_photogrammetry import compile_volumetric_scan_manifest

        manifest = compile_volumetric_scan_manifest(bible)

    scenes_payload: List[Dict[str, Any]] = []
    for sp in list(getattr(manifest, "scene_specs", None) or []):
        lp = getattr(sp, "lidar_pulse", None)
        pg = getattr(sp, "photogrammetry", None)
        mod_obj = getattr(sp, "scan_modality", "")
        st_obj = getattr(sp, "clearance_status", "CLEARED")
        dds_payload = []
        for dd in list(getattr(sp, "digital_doubles", None) or []):
            cm_obj = getattr(dd, "capture_modality", "")
            dds_payload.append({
                "subject_id": str(getattr(dd, "subject_id", "")),
                "subject_name": str(getattr(dd, "subject_name", "")),
                "capture_modality": getattr(cm_obj, "value", str(cm_obj)),
                "rig_camera_count": int(getattr(dd, "rig_camera_count", 0)),
                "albedo_bit_depth": int(getattr(dd, "albedo_bit_depth", 16)),
                "blendshape_count": int(getattr(dd, "blendshape_count", 0)),
                "consent_linked": bool(getattr(dd, "consent_linked", False)),
            })
        scenes_payload.append({
            "scene_index": int(getattr(sp, "scene_index", 1)),
            "scan_modality": getattr(mod_obj, "value", str(mod_obj)),
            "scanner_model": str(getattr(lp, "scanner_model", "") if lp is not None else ""),
            "laser_pulse_rate_hz": round(_finite_float(getattr(lp, "laser_pulse_rate_hz", 0.0) if lp is not None else 0.0, 0.0), 1),
            "scan_duration_s": round(_finite_float(getattr(lp, "scan_duration_s", 0.0) if lp is not None else 0.0, 0.0), 1),
            "scan_area_m2": round(_finite_float(getattr(lp, "scan_area_m2", 0.0) if lp is not None else 0.0, 0.0), 1),
            "surface_reflectivity_albedo": round(_finite_float(getattr(lp, "surface_reflectivity_albedo", 0.0) if lp is not None else 0.0, 0.0), 3),
            "point_cloud_density_m2": round(_finite_float(getattr(lp, "point_cloud_density_m2", 0.0) if lp is not None else 0.0, 0.0), 1),
            "registration_rmse_mm": round(_finite_float(getattr(lp, "registration_rmse_mm", 0.0) if lp is not None else 0.0, 0.0), 2),
            "forward_overlap_pct": round(_finite_float(getattr(pg, "forward_overlap_pct", 0.0) if pg is not None else 0.0, 0.0), 1),
            "side_overlap_pct": round(_finite_float(getattr(pg, "side_overlap_pct", 0.0) if pg is not None else 0.0, 0.0), 1),
            "cross_polarized_enabled": bool(getattr(pg, "cross_polarized_enabled", False) if pg is not None else False),
            "specular_suppression_pct": round(_finite_float(getattr(pg, "specular_suppression_pct", 0.0) if pg is not None else 0.0, 0.0), 1),
            "ground_sampling_distance_mm": round(_finite_float(getattr(pg, "ground_sampling_distance_mm", 0.0) if pg is not None else 0.0, 0.0), 2),
            "vfx_matchmove_linked": bool(getattr(sp, "vfx_matchmove_linked", False)),
            "usd_stage_aligned": bool(getattr(sp, "usd_stage_aligned", False)),
            "clearance_status": getattr(st_obj, "value", str(st_obj)),
            "digital_doubles": dds_payload,
        })

    st_m = getattr(manifest, "clearance_status", "CLEARED")
    return {
        "volumetric_scan_token": str(getattr(manifest, "volumetric_scan_token", "")),
        "domain_archetype": str(getattr(manifest, "domain_archetype", "")),
        "storytelling_mode": str(getattr(manifest, "storytelling_mode", "A")),
        "total_scan_stations": int(getattr(manifest, "total_scan_stations", len(scenes_payload))),
        "lidar_mean_density_m2": round(_finite_float(getattr(manifest, "lidar_mean_density_m2", 0.0), 0.0), 1),
        "photogrammetry_overlap_pct": round(_finite_float(getattr(manifest, "photogrammetry_overlap_pct", 0.0), 0.0), 1),
        "lidar_max_rmse_mm": round(_finite_float(getattr(manifest, "lidar_max_rmse_mm", 0.0), 0.0), 2),
        "digital_doubles_count": int(getattr(manifest, "digital_doubles_count", 0)),
        "cross_polarized_verified": bool(getattr(manifest, "cross_polarized_verified", True)),
        "volumetric_scan_cleared": bool(getattr(manifest, "volumetric_scan_cleared", True)),
        "clearance_status": getattr(st_m, "value", str(st_m)),
        "violations": [str(v) for v in list(getattr(manifest, "violations", None) or [])],
        "scenes": scenes_payload,
    }


def build_v233_hud_css() -> str:
    return """
    /* V233 Picture Car Fleet & Volumetric LiDAR HUD CSS */
    #modal-picture-car, #modal-volumetric-scan {
      display: none; position: fixed; z-index: 10050; left: 0; top: 0; width: 100%; height: 100%;
      background-color: rgba(8, 10, 16, 0.88); backdrop-filter: blur(10px);
    }
    #modal-picture-car.open, #modal-volumetric-scan.open {
      display: flex; align-items: center; justify-content: center;
    }
    .v233-dialog {
      background: #12151f; color: #f1f5f9; padding: 22px 24px; border-radius: 10px;
      border: 1px solid #2a3347; width: min(920px, 92vw); max-height: 88vh; overflow: auto;
      box-shadow: 0 24px 64px rgba(0, 0, 0, 0.65);
    }
    .v233-dialog:focus-visible, .v233-btn:focus-visible, .v233-scene-select:focus-visible {
      outline: 2px solid #38bdf8; outline-offset: 2px;
    }
    .v233-header {
      display: flex; justify-content: space-between; align-items: center; gap: 12px;
      border-bottom: 1px solid #243045; padding-bottom: 12px; margin-bottom: 14px;
    }
    .v233-title { margin: 0; font-size: 16px; font-weight: 700; letter-spacing: 0.03em; }
    .v233-meta-row {
      display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; font-size: 12px;
      font-family: var(--font-mono, monospace);
    }
    .v233-pill {
      padding: 4px 10px; border-radius: 999px; background: #1e293b; border: 1px solid #334155;
      color: #e2e8f0;
    }
    .v233-pill.ok { border-color: #10b981; color: #6ee7b7; }
    .v233-pill.warn { border-color: #ef4444; color: #fca5a5; }
    .v233-svg-wrap {
      background: #0b0e15; border: 1px solid #1f2937; border-radius: 8px; padding: 12px;
      margin-bottom: 14px; overflow-x: auto;
    }
    .v233-actions {
      display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between;
    }
    .v233-btn {
      background: #1e293b; color: #f8fafc; border: 1px solid #334155; border-radius: 6px;
      padding: 6px 12px; font-size: 12px; cursor: pointer; font-family: var(--font-mono, monospace);
    }
    .v233-btn:hover { background: #334155; border-color: #38bdf8; }
    .v233-scene-select {
      background: #0f172a; color: #f8fafc; border: 1px solid #334155; border-radius: 6px;
      padding: 5px 10px; font-size: 12px; font-family: var(--font-mono, monospace);
    }
    """


def build_v233_hud_html(pic_state: Dict[str, Any], vol_state: Dict[str, Any]) -> str:
    pic_tok = html_escape(str(pic_state.get("picture_car_token", "")))
    pic_status = html_escape(str(pic_state.get("clearance_status", "CLEARED")))
    pic_cls = "ok" if pic_state.get("picture_car_cleared", True) else "warn"
    pic_speed = _finite_float(pic_state.get("convoy_max_speed_mps", 0.0), 0.0)
    pic_brake = _finite_float(pic_state.get("max_braking_distance_m", 0.0), 0.0)
    pic_mu = _finite_float(pic_state.get("min_effective_mu", 0.0), 0.0)
    pic_payload = _finite_float(pic_state.get("trailer_payload_kg", 0.0), 0.0)
    pic_itc = pic_state.get("itc", {}) or {}
    pic_auth = html_escape(str(pic_itc.get("permit_authority", "")))

    vol_tok = html_escape(str(vol_state.get("volumetric_scan_token", "")))
    vol_status = html_escape(str(vol_state.get("clearance_status", "CLEARED")))
    vol_cls = "ok" if vol_state.get("volumetric_scan_cleared", True) else "warn"
    vol_dens = _finite_float(vol_state.get("lidar_mean_density_m2", 0.0), 0.0)
    vol_ovl = _finite_float(vol_state.get("photogrammetry_overlap_pct", 0.0), 0.0)
    vol_rmse = _finite_float(vol_state.get("lidar_max_rmse_mm", 0.0), 0.0)
    vol_dd = int(vol_state.get("digital_doubles_count", 0))

    pic_opts = "".join(
        f'<option value="{int(sc.get("scene_index", i))}">Scene {int(sc.get("scene_index", i))} '
        f'({html_escape(str(sc.get("picture_car_class", "")))})</option>'
        for i, sc in enumerate(pic_state.get("scenes", []) or [], start=1)
    )
    vol_opts = "".join(
        f'<option value="{int(sc.get("scene_index", i))}">Scene {int(sc.get("scene_index", i))} '
        f'({html_escape(str(sc.get("scan_modality", "")))})</option>'
        for i, sc in enumerate(vol_state.get("scenes", []) or [], start=1)
    )

    return f"""
    <!-- Picture Car Fleet & Rolling Roadblock HUD (PM-FEAT-065) -->
    <div id="modal-picture-car" role="dialog" aria-modal="true" aria-labelledby="pic-car-title" aria-live="polite" tabindex="-1">
      <div class="v233-dialog" role="document" tabindex="0">
        <div class="v233-header">
          <h2 id="pic-car-title" class="v233-title">Picture Car Fleet, Insert Trailer &amp; Rolling Roadblock ITC [Shift+F2]</h2>
          <button type="button" class="v233-btn" onclick="closeV233HUDs('', true)" aria-label="Close Picture Car HUD">Close</button>
        </div>
        <div class="v233-meta-row">
          <span class="v233-pill {pic_cls}">Status: {pic_status}</span>
          <span class="v233-pill">Token: {pic_tok}</span>
          <span class="v233-pill">Max Speed: {pic_speed:.2f} m/s</span>
          <span class="v233-pill">Max Brake: {pic_brake:.2f} m</span>
          <span class="v233-pill">Min &mu;: {pic_mu:.3f}</span>
          <span class="v233-pill">Payload: {pic_payload:.1f} kg</span>
          <span class="v233-pill">ITC: {pic_auth}</span>
        </div>
        <div class="v233-svg-wrap">
          <svg id="picture-car-convoy-svg" viewBox="0 0 760 210" width="100%" height="210" role="img" aria-label="Picture Car Convoy Spacing and Braking Physics Diagram"></svg>
        </div>
        <div class="v233-actions">
          <label for="v233-piccar-scene-select">Scene:
            <select id="v233-piccar-scene-select" class="v233-scene-select" onchange="renderV233PictureCarSVG(parseInt(this.value, 10))">{pic_opts}</select>
          </label>
          <div>
            <button type="button" class="v233-btn" onclick="window.downloadV233PicCarCSV()">Download Convoy CSV</button>
            <button type="button" class="v233-btn" onclick="window.downloadV233PicCarJSON()">Download Manifest JSON</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Volumetric LiDAR, Photogrammetry & Digital Double HUD (PM-FEAT-066) -->
    <div id="modal-volumetric-scan" role="dialog" aria-modal="true" aria-labelledby="vol-scan-title" aria-live="polite" tabindex="-1">
      <div class="v233-dialog" role="document" tabindex="0">
        <div class="v233-header">
          <h2 id="vol-scan-title" class="v233-title">Volumetric LiDAR, Cross-Polarized Photogrammetry &amp; 4D Digital Doubles [Shift+F4]</h2>
          <button type="button" class="v233-btn" onclick="closeV233HUDs('', true)" aria-label="Close Volumetric LiDAR HUD">Close</button>
        </div>
        <div class="v233-meta-row">
          <span class="v233-pill {vol_cls}">Status: {vol_status}</span>
          <span class="v233-pill">Token: {vol_tok}</span>
          <span class="v233-pill">Mean Density: {vol_dens:.1f} pts/m&sup2;</span>
          <span class="v233-pill">Overlap: {vol_ovl:.1f}%</span>
          <span class="v233-pill">Max RMSE: {vol_rmse:.2f} mm</span>
          <span class="v233-pill">4D Doubles: {vol_dd}</span>
        </div>
        <div class="v233-svg-wrap">
          <svg id="lidar-point-cloud-svg" viewBox="0 0 760 220" width="100%" height="220" role="img" aria-label="Volumetric LiDAR Point Cloud Density and Overlap Diagram"></svg>
        </div>
        <div class="v233-actions">
          <label for="v233-volscan-scene-select">Scene:
            <select id="v233-volscan-scene-select" class="v233-scene-select" onchange="renderV233VolumetricScanSVG(parseInt(this.value, 10))">{vol_opts}</select>
          </label>
          <div>
            <button type="button" class="v233-btn" onclick="window.downloadV233VolScanCSV()">Download Density CSV</button>
            <button type="button" class="v233-btn" onclick="window.downloadV233VolScanJSON()">Download Manifest JSON</button>
          </div>
        </div>
      </div>
    </div>
    """


def build_v233_hud_js(pic_state: Dict[str, Any], vol_state: Dict[str, Any]) -> str:
    js_template = r"""
    window.v233PicCarData = __PICTURE_CAR_JSON__;
    window.v233VolScanData = __VOLUMETRIC_SCAN_JSON__;
    window.v233AppVersion = __APP_VERSION__;

    window.v233PicCarOpen = false;
    window.v233VolScanOpen = false;
    window.v233LastFocus = null;
    window._v233Initialized = false;

    function _v233Esc(val) {
      return String(val == null ? '' : val)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    function _v233IsInsideV233Modal(el) {
      if (!el || typeof el.closest !== 'function') return false;
      return Boolean(el.closest('#modal-picture-car') || el.closest('#modal-volumetric-scan'));
    }

    function _v233CaptureOpenerFocus() {
      const active = document.activeElement;
      if (active && !_v233IsInsideV233Modal(active)) {
        window.v233LastFocus = active;
      }
    }

    function _v233RestoreOpenerFocus() {
      const target = window.v233LastFocus;
      window.v233LastFocus = null;
      if (target && typeof target.focus === 'function' && document.contains(target) && !_v233IsInsideV233Modal(target)) {
        try { target.focus(); } catch (_) {}
      }
    }

    function _v233Notify(msg) {
      if (typeof window.showToast === 'function') {
        window.showToast(msg);
      } else {
        const toast = document.createElement('div');
        toast.className = 'cinema-toast';
        toast.textContent = msg;
        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), 2200);
      }
    }

    function renderV233PictureCarSVG(sceneIdx) {
      const svg = document.getElementById('picture-car-convoy-svg');
      if (!svg) return;
      const scenes = (window.v233PicCarData && window.v233PicCarData.scenes) || [];
      const sc = scenes.find((s) => s.scene_index === sceneIdx) || scenes[0];
      if (!sc) {
        svg.innerHTML = '<text x="20" y="105" fill="#94a3b8" font-size="13">No convoy scenes configured</text>';
        return;
      }
      const speed = Number(sc.convoy_speed_mps) || 0;
      const brake = Number(sc.braking_distance_m) || 0;
      const minGap = Number(sc.min_safe_convoy_gap_m) || 0;
      const planGap = Number(sc.planned_convoy_gap_m) || 0;
      const mu = Number(sc.effective_friction_mu) || 0;
      const payload = Number(sc.payload_kg) || 0;
      const maxScale = Math.max(planGap, minGap, brake, 40);
      const brakeW = Math.min(340, Math.round((brake / maxScale) * 340));
      const minGapW = Math.min(340, Math.round((minGap / maxScale) * 340));
      const planGapW = Math.min(340, Math.round((planGap / maxScale) * 340));
      const cleared = String(sc.clearance_status || '').toUpperCase() !== 'REJECTED';
      const badgeColor = cleared ? '#10b981' : '#ef4444';
      const modeLabel = sc.is_static_lockoff ? 'STATIC LOCK-OFF (0.0 m/s)' : (sc.mode_b_continuous_lock ? 'MODE B CONTINUOUS CONVOY' : 'MODE A DYNAMIC CONVOY');
      svg.innerHTML =
        '<rect x="0" y="0" width="760" height="210" fill="#0b0e15"/>' +
        '<line x1="30" y1="138" x2="730" y2="138" stroke="#334155" stroke-width="2" stroke-dasharray="8 6"/>' +
        '<text x="24" y="26" fill="#38bdf8" font-size="13" font-family="monospace">SCENE ' + _v233Esc(sc.scene_index) + ' | ' + _v233Esc(modeLabel) + ' | ' + _v233Esc(sc.picture_car_class) + '</text>' +
        '<rect x="610" y="10" width="126" height="24" rx="12" fill="' + badgeColor + '" fill-opacity="0.2" stroke="' + badgeColor + '"/>' +
        '<text x="673" y="26" text-anchor="middle" fill="' + badgeColor + '" font-size="11" font-family="monospace">' + _v233Esc(sc.clearance_status) + '</text>' +
        '<rect x="44" y="96" width="128" height="36" rx="6" fill="#1e293b" stroke="#38bdf8" stroke-width="1.5"/>' +
        '<text x="108" y="118" text-anchor="middle" fill="#e2e8f0" font-size="11" font-family="monospace">INSERT TRAILER</text>' +
        '<rect x="' + (196 + Math.min(260, planGapW)) + '" y="98" width="122" height="34" rx="6" fill="#1e293b" stroke="#f59e0b" stroke-width="1.5"/>' +
        '<text x="' + (257 + Math.min(260, planGapW)) + '" y="119" text-anchor="middle" fill="#fde68a" font-size="11" font-family="monospace">HERO VEHICLE</text>' +
        '<rect x="44" y="54" width="' + Math.max(4, brakeW) + '" height="12" rx="3" fill="#ef4444" fill-opacity="0.8"/>' +
        '<text x="44" y="49" fill="#fca5a5" font-size="11" font-family="monospace">Braking Dist: ' + brake.toFixed(2) + 'm (v=' + speed.toFixed(1) + 'm/s, mu=' + mu.toFixed(3) + ')</text>' +
        '<rect x="44" y="72" width="' + Math.max(4, minGapW) + '" height="10" rx="3" fill="#38bdf8" fill-opacity="0.85"/>' +
        '<text x="400" y="81" fill="#bae6fd" font-size="11" font-family="monospace">Min Gap: ' + minGap.toFixed(1) + 'm | Planned Gap: ' + planGap.toFixed(1) + 'm</text>' +
        '<text x="24" y="172" fill="#cbd5e1" font-size="11" font-family="monospace">Tow Rig: ' + _v233Esc(sc.tow_vehicle_model) + ' | Payload: ' + payload.toFixed(1) + ' / ' + _v233Esc(sc.tow_rating_kg) + ' kg</text>' +
        '<text x="24" y="192" fill="#94a3b8" font-size="11" font-family="monospace">Trailer: ' + _v233Esc(sc.trailer_type) + ' | Drawbar SF: ' + _v233Esc(sc.drawbar_safety_factor) + 'x</text>';
    }

    function renderV233VolumetricScanSVG(sceneIdx) {
      const svg = document.getElementById('lidar-point-cloud-svg');
      if (!svg) return;
      const scenes = (window.v233VolScanData && window.v233VolScanData.scenes) || [];
      const sc = scenes.find((s) => s.scene_index === sceneIdx) || scenes[0];
      if (!sc) {
        svg.innerHTML = '<text x="20" y="110" fill="#94a3b8" font-size="13">No volumetric LiDAR scenes configured</text>';
        return;
      }
      const density = Number(sc.point_cloud_density_m2) || 0;
      const fwd = Number(sc.forward_overlap_pct) || 0;
      const side = Number(sc.side_overlap_pct) || 0;
      const rmse = Number(sc.registration_rmse_mm) || 0;
      const xpol = Number(sc.specular_suppression_pct) || 0;
      const cleared = String(sc.clearance_status || '').toUpperCase() === 'CLEARED';
      const badgeColor = cleared ? '#10b981' : '#ef4444';
      const fwdW = Math.min(240, Math.round((fwd / 100) * 240));
      const sideW = Math.min(240, Math.round((side / 100) * 240));
      const rmseW = Math.min(240, Math.round((Math.min(rmse, 4.0) / 4.0) * 240));
      const dds = sc.digital_doubles || [];
      const ddSummary = dds.length
        ? dds.map((d) => d.subject_id + ' (' + (d.consent_linked ? 'CONSENT OK' : 'NO CONSENT') + ')').join(', ')
        : 'Environment/Prop Scan Only';
      svg.innerHTML =
        '<rect x="0" y="0" width="760" height="220" fill="#0b0e15"/>' +
        '<text x="24" y="26" fill="#38bdf8" font-size="13" font-family="monospace">SCENE ' + _v233Esc(sc.scene_index) + ' | ' + _v233Esc(sc.scan_modality) + '</text>' +
        '<rect x="610" y="10" width="126" height="24" rx="12" fill="' + badgeColor + '" fill-opacity="0.2" stroke="' + badgeColor + '"/>' +
        '<text x="673" y="26" text-anchor="middle" fill="' + badgeColor + '" font-size="11" font-family="monospace">' + _v233Esc(sc.clearance_status) + '</text>' +
        '<circle cx="110" cy="118" r="64" fill="none" stroke="#1e293b" stroke-width="2"/>' +
        '<circle cx="110" cy="118" r="44" fill="none" stroke="#38bdf8" stroke-dasharray="4 4" stroke-width="1.5"/>' +
        '<circle cx="110" cy="118" r="22" fill="#38bdf8" fill-opacity="0.18" stroke="#38bdf8"/>' +
        '<text x="110" y="114" text-anchor="middle" fill="#f8fafc" font-size="11" font-family="monospace">' + Math.round(density) + '</text>' +
        '<text x="110" y="128" text-anchor="middle" fill="#94a3b8" font-size="9" font-family="monospace">pts/m2</text>' +
        '<text x="210" y="64" fill="#cbd5e1" font-size="11" font-family="monospace">Forward Overlap: ' + fwd.toFixed(1) + '% (min 75%)</text>' +
        '<rect x="210" y="70" width="' + Math.max(4, fwdW) + '" height="10" rx="3" fill="#10b981"/>' +
        '<text x="210" y="102" fill="#cbd5e1" font-size="11" font-family="monospace">Side Overlap: ' + side.toFixed(1) + '% (min 75%)</text>' +
        '<rect x="210" y="108" width="' + Math.max(4, sideW) + '" height="10" rx="3" fill="#38bdf8"/>' +
        '<text x="210" y="140" fill="#cbd5e1" font-size="11" font-family="monospace">Registration RMSE: ' + rmse.toFixed(2) + 'mm | X-Pol Albedo: ' + xpol.toFixed(1) + '%</text>' +
        '<rect x="210" y="146" width="' + Math.max(4, rmseW) + '" height="10" rx="3" fill="' + (rmse <= 2.0 ? '#10b981' : '#f59e0b') + '"/>' +
        '<text x="210" y="182" fill="#e2e8f0" font-size="11" font-family="monospace">Scanner: ' + _v233Esc(sc.scanner_model) + '</text>' +
        '<text x="210" y="202" fill="#94a3b8" font-size="11" font-family="monospace">4D Digital Doubles: ' + _v233Esc(ddSummary) + '</text>';
    }

    function toggleV233PictureCarHUD(force, restoreFocus) {
      const modal = document.getElementById('modal-picture-car');
      if (!modal) return;
      const willOpen = force !== undefined ? Boolean(force) : !window.v233PicCarOpen;
      if (willOpen && !window.v233PicCarOpen) {
        _v233CaptureOpenerFocus();
        closeV233HUDs('piccar', false);
        window.v233PicCarOpen = true;
        modal.classList.add('open');
        const sel = document.getElementById('v233-piccar-scene-select');
        renderV233PictureCarSVG(sel ? parseInt(sel.value, 10) : 1);
        const dlg = modal.querySelector('.v233-dialog');
        if (dlg) dlg.focus();
      } else if (!willOpen && window.v233PicCarOpen) {
        window.v233PicCarOpen = false;
        modal.classList.remove('open');
        if (restoreFocus !== false && !isV233HudOpen()) {
          _v233RestoreOpenerFocus();
        }
      }
    }

    function toggleV233VolumetricScanHUD(force, restoreFocus) {
      const modal = document.getElementById('modal-volumetric-scan');
      if (!modal) return;
      const willOpen = force !== undefined ? Boolean(force) : !window.v233VolScanOpen;
      if (willOpen && !window.v233VolScanOpen) {
        _v233CaptureOpenerFocus();
        closeV233HUDs('volscan', false);
        window.v233VolScanOpen = true;
        modal.classList.add('open');
        const sel = document.getElementById('v233-volscan-scene-select');
        renderV233VolumetricScanSVG(sel ? parseInt(sel.value, 10) : 1);
        const dlg = modal.querySelector('.v233-dialog');
        if (dlg) dlg.focus();
      } else if (!willOpen && window.v233VolScanOpen) {
        window.v233VolScanOpen = false;
        modal.classList.remove('open');
        if (restoreFocus !== false && !isV233HudOpen()) {
          _v233RestoreOpenerFocus();
        }
      }
    }

    function isV233HudOpen() {
      return Boolean(window.v233PicCarOpen || window.v233VolScanOpen);
    }

    function closeV233HUDs(except, restoreFocus) {
      const shouldRestore = restoreFocus !== false;
      if (except !== 'piccar' && window.v233PicCarOpen) toggleV233PictureCarHUD(false, false);
      if (except !== 'volscan' && window.v233VolScanOpen) toggleV233VolumetricScanHUD(false, false);
      if (shouldRestore && !isV233HudOpen()) {
        _v233RestoreOpenerFocus();
      }
    }

    function sanitizeCsvV233(val) {
      const raw = String(val == null ? '' : val);
      const trimmed = raw.replace(/^[ \t\r\n]+/, '');
      const needsPrefix =
        (trimmed.length > 0 && (trimmed[0] === '=' || trimmed[0] === '+' || trimmed[0] === '-' || trimmed[0] === '@')) ||
        raw.startsWith('\t') ||
        raw.startsWith('\r');
      const safe = needsPrefix ? ("'" + raw) : raw;
      if (/[",\r\n]/.test(safe)) {
        return '"' + safe.replace(/"/g, '""') + '"';
      }
      return safe;
    }

    function _v233DownloadBlob(filename, content, mimeType) {
      try {
        const blob = new Blob([content], { type: mimeType });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      } catch (_) {}
    }

    window.downloadV233PicCarCSV = function() {
      const scenes = (window.v233PicCarData && window.v233PicCarData.scenes) || [];
      const header = ['Scene', 'Class', 'Speed(m/s)', 'EffMu', 'Braking(m)', 'MinGap(m)', 'PlannedGap(m)', 'Payload(kg)', 'Status'];
      const rows = [header.map(sanitizeCsvV233).join(',')];
      scenes.forEach((s) => {
        rows.push([
          s.scene_index, s.picture_car_class, s.convoy_speed_mps, s.effective_friction_mu,
          s.braking_distance_m, s.min_safe_convoy_gap_m, s.planned_convoy_gap_m, s.payload_kg, s.clearance_status
        ].map(sanitizeCsvV233).join(','));
      });
      _v233DownloadBlob('convoy_spacing_physics.csv', rows.join('\n'), 'text/csv;charset=utf-8');
      _v233Notify('Exported convoy_spacing_physics.csv');
    };

    window.downloadV233PicCarJSON = function() {
      _v233DownloadBlob('picture_car_manifest.json', JSON.stringify(window.v233PicCarData || {}, null, 2), 'application/json;charset=utf-8');
      _v233Notify('Exported picture_car_manifest.json');
    };

    window.downloadV233VolScanCSV = function() {
      const scenes = (window.v233VolScanData && window.v233VolScanData.scenes) || [];
      const header = ['Scene', 'Modality', 'Scanner', 'Density(pts/m2)', 'FwdOverlap(%)', 'SideOverlap(%)', 'RMSE(mm)', 'XPol(%)', 'Status'];
      const rows = [header.map(sanitizeCsvV233).join(',')];
      scenes.forEach((s) => {
        rows.push([
          s.scene_index, s.scan_modality, s.scanner_model, s.point_cloud_density_m2,
          s.forward_overlap_pct, s.side_overlap_pct, s.registration_rmse_mm, s.specular_suppression_pct, s.clearance_status
        ].map(sanitizeCsvV233).join(','));
      });
      _v233DownloadBlob('point_cloud_density_matrix.csv', rows.join('\n'), 'text/csv;charset=utf-8');
      _v233Notify('Exported point_cloud_density_matrix.csv');
    };

    window.downloadV233VolScanJSON = function() {
      _v233DownloadBlob('volumetric_scan_manifest.json', JSON.stringify(window.v233VolScanData || {}, null, 2), 'application/json;charset=utf-8');
      _v233Notify('Exported volumetric_scan_manifest.json');
    };

    function initV233HUDs() {
      if (window._v233Initialized) return;
      window._v233Initialized = true;

      renderV233PictureCarSVG(1);
      renderV233VolumetricScanSVG(1);

      window.__omniHudModals = window.__omniHudModals || [];
      const modalEntries = [
        {
          id: 'modal-picture-car',
          open: () => toggleV233PictureCarHUD(true),
          close: () => toggleV233PictureCarHUD(false),
          isOpen: () => Boolean(window.v233PicCarOpen),
          toggleFn: toggleV233PictureCarHUD,
          closeFn: () => toggleV233PictureCarHUD(false),
          isOpenFn: () => Boolean(window.v233PicCarOpen)
        },
        {
          id: 'modal-volumetric-scan',
          open: () => toggleV233VolumetricScanHUD(true),
          close: () => toggleV233VolumetricScanHUD(false),
          isOpen: () => Boolean(window.v233VolScanOpen),
          toggleFn: toggleV233VolumetricScanHUD,
          closeFn: () => toggleV233VolumetricScanHUD(false),
          isOpenFn: () => Boolean(window.v233VolScanOpen)
        }
      ];
      if (typeof window.registerHudModal === 'function') {
        modalEntries.forEach((m) => window.registerHudModal(m));
      } else {
        modalEntries.forEach((m) => {
          const idx = window.__omniHudModals.findIndex((e) => e && e.id === m.id);
          if (idx >= 0) window.__omniHudModals[idx] = m;
          else window.__omniHudModals.push(m);
        });
      }

      if (typeof window.registerHudCommand === 'function') {
        window.registerHudCommand({
          id: 'picturecar',
          name: 'Picture Car Fleet & Rolling Roadblock HUD',
          label: 'Picture Car Fleet & Rolling Roadblock ITC',
          fn: 'toggleV233PictureCarHUD',
          key: 'Shift+F2',
          shortcut: 'Shift+F2',
          dept: 'Safety',
          category: 'Prep & Safety',
          action: () => toggleV233PictureCarHUD()
        });
        window.registerHudCommand({
          id: 'volumetricscan',
          name: 'Volumetric LiDAR & Digital Double HUD',
          label: 'Volumetric LiDAR & Digital Double Acquisition',
          fn: 'toggleV233VolumetricScanHUD',
          key: 'Shift+F4',
          shortcut: 'Shift+F4',
          dept: 'VFX',
          category: 'VFX & Capture',
          action: () => toggleV233VolumetricScanHUD()
        });
      }
    }

    window.toggleV233PictureCarHUD = toggleV233PictureCarHUD;
    window.toggleV233VolumetricScanHUD = toggleV233VolumetricScanHUD;
    window.isV233HudOpen = isV233HudOpen;
    window.closeV233HUDs = closeV233HUDs;
    window.initV233HUDs = initV233HUDs;
    """

    subs = {
        "__PICTURE_CAR_JSON__": _escape_json_for_script(pic_state),
        "__VOLUMETRIC_SCAN_JSON__": _escape_json_for_script(vol_state),
        "__APP_VERSION__": _escape_json_for_script(__version__),
    }
    return re.sub(
        r"__(?:PICTURE_CAR_JSON|VOLUMETRIC_SCAN_JSON|APP_VERSION)__",
        lambda m: subs[m.group(0)],
        js_template,
    )


def build_v233_hud_assets(bible: Any) -> Dict[str, str]:
    pic_state = synthesize_v233_picture_car_state(bible)
    vol_state = synthesize_v233_volumetric_scan_state(bible)

    btn_pic_car = (
        '<button type="button" class="btn-animatic" id="btn-picture-car-animatic" '
        'onclick="toggleV233PictureCarHUD()" title="Picture Car Fleet &amp; Rolling Roadblock ITC (Shift+F2)">'
        "Pic Car [Shift+F2]</button>"
    )
    btn_vol_scan = (
        '<button type="button" class="btn-animatic" id="btn-volumetric-animatic" '
        'onclick="toggleV233VolumetricScanHUD()" title="Volumetric LiDAR &amp; Digital Double HUD (Shift+F4)">'
        "LiDAR [Shift+F4]</button>"
    )

    return {
        "css": build_v233_hud_css(),
        "launcher_picture_car": btn_pic_car,
        "launcher_volumetric_scan": btn_vol_scan,
        "modals_html": build_v233_hud_html(pic_state, vol_state),
        "js": build_v233_hud_js(pic_state, vol_state),
    }


__all__ = [
    "synthesize_v233_picture_car_state",
    "synthesize_v233_volumetric_scan_state",
    "build_v233_hud_css",
    "build_v233_hud_html",
    "build_v233_hud_js",
    "build_v233_hud_assets",
]
