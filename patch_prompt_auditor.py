import re

with open("omni_director/tools/prompt_auditor.py", "r") as f:
    content = f.read()

# 1. Update _MACHINE_TELEMETRY_TOKEN_RE
old_re = r"""    r"POST[-_ ]CPM(?:[-_ ]MASTER)?)\s*:[^\]]*\]\.?","""
new_re = r"""    r"POST[-_ ]CPM(?:[-_ ]MASTER)?|"
    r"PICTURE[-_ ]CAR(?:[-_ ]MASTER)?|"
    r"VOLUMETRIC[-_ ]SCAN(?:[-_ ]MASTER)?)\s*:[^\]]*\]\.?","""
content = content.replace(old_re, new_re)

# 2. Add compliance checks to audit_omni_scene_prompt
import textwrap

audit_insertion_point = """    # Post-Production Critical-Path (CPM) Schedule & Air-Date Compliance (PM-FEAT-064)"""
new_audit_logic = """    # Picture Car Fleet & Rolling Roadblock Logistics (PM-FEAT-065)
    pic_car_scene = getattr(scene, "picture_car_spec", None) if isinstance(scene, ScenePromptSpec) else None
    pic_car_master = getattr(bible_ctx, "master_picture_car", None) if bible_ctx else None
    pic_car_matches = re.finditer(r"\\[PICTURE[-_ ]CAR[^\\]]*\\]", prompt, re.IGNORECASE)
    pic_car_errors = []
    
    if pic_car_scene is not None:
        if str(getattr(pic_car_scene, "clearance_status", "")).upper() == "REJECTED":
            pic_car_errors.append("Picture car scene spec is REJECTED.")
        if float(getattr(pic_car_scene, "effective_friction_mu", 1.0)) < 0.10:
            pic_car_errors.append("effective_friction_mu < 0.10.")
        if not getattr(pic_car_scene, "is_static_lockoff", False):
            if float(getattr(pic_car_scene, "planned_convoy_gap_m", 0.0)) < float(getattr(pic_car_scene, "min_safe_convoy_gap_m", 0.0)):
                pic_car_errors.append("planned_convoy_gap_m < min_safe_convoy_gap_m.")
                
    if pic_car_master is not None:
        if str(getattr(pic_car_master, "clearance_status", "")).upper() == "REJECTED":
            pic_car_errors.append("Picture car master spec is REJECTED.")
            
    has_leaked_pic_car = False
    for m in pic_car_matches:
        if m.group(0):
            has_leaked_pic_car = True
            
    if pic_car_errors or has_leaked_pic_car:
        details["picture_car_compliant"] = False
        if pic_car_errors:
            warnings.append(f"Picture Car Warning: {' '.join(pic_car_errors)}")
        if has_leaked_pic_car:
            errors.append("Prompt contains raw leaked [PICTURE_CAR: ...] telemetry token in prose.")
    else:
        details["picture_car_compliant"] = True

    # Volumetric LiDAR Scanning & Digital Double (PM-FEAT-066)
    vol_scan_scene = getattr(scene, "volumetric_scan_spec", None) if isinstance(scene, ScenePromptSpec) else None
    vol_scan_master = getattr(bible_ctx, "master_volumetric_scan", None) if bible_ctx else None
    vol_scan_matches = re.finditer(r"\\[VOLUMETRIC[-_ ]SCAN[^\\]]*\\]", prompt, re.IGNORECASE)
    vol_scan_errors = []
    
    if vol_scan_scene is not None:
        if str(getattr(vol_scan_scene, "clearance_status", "")).upper() == "REJECTED":
            vol_scan_errors.append("Volumetric scan scene spec is REJECTED.")
        lp = getattr(vol_scan_scene, "lidar_pulse", None)
        if lp and float(getattr(lp, "point_cloud_density_m2", 5000.0)) < 5000.0:
            vol_scan_errors.append("point_cloud_density_m2 < 5000.")
        pg = getattr(vol_scan_scene, "photogrammetry", None)
        if pg and float(getattr(pg, "forward_overlap_pct", 75.0)) < 75.0:
            vol_scan_errors.append("forward_overlap_pct < 75%.")
        dds = getattr(vol_scan_scene, "digital_doubles", [])
        if any(not getattr(d, "consent_linked", False) for d in dds):
            vol_scan_errors.append("Digital double consent missing.")
            
    if vol_scan_master is not None:
        if str(getattr(vol_scan_master, "clearance_status", "")).upper() == "REJECTED":
            vol_scan_errors.append("Volumetric scan master spec is REJECTED.")
            
    has_leaked_vol_scan = False
    for m in vol_scan_matches:
        if m.group(0):
            has_leaked_vol_scan = True
            
    if vol_scan_errors or has_leaked_vol_scan:
        details["volumetric_scan_compliant"] = False
        if vol_scan_errors:
            warnings.append(f"Volumetric Scan Warning: {' '.join(vol_scan_errors)}")
        if has_leaked_vol_scan:
            errors.append("Prompt contains raw leaked [VOLUMETRIC_SCAN: ...] telemetry token in prose.")
    else:
        details["volumetric_scan_compliant"] = True

    # Post-Production Critical-Path (CPM) Schedule & Air-Date Compliance (PM-FEAT-064)"""
content = content.replace(audit_insertion_point, new_audit_logic)


# 3. Add to early exit injection guards in heal_omni_scene_prompt()
# Find needs_post_schedule_injection
old_early = """    needs_post_schedule_injection = bool(
        (post_heal_init is not None or master_post_heal_init is not None)
        and (
            not getattr(current_audit, "post_schedule_compliant", True)
            or not re.search(r"\\[POST[-_ ]CPM(?:[-_ ]MASTER)?:?", current_prompt, re.IGNORECASE)
        )
    )

    if (
        current_audit.passed"""

new_early = """    needs_post_schedule_injection = bool(
        (post_heal_init is not None or master_post_heal_init is not None)
        and (
            not getattr(current_audit, "post_schedule_compliant", True)
            or not re.search(r"\\[POST[-_ ]CPM(?:[-_ ]MASTER)?:?", current_prompt, re.IGNORECASE)
        )
    )
    needs_picture_car_injection = bool(not getattr(current_audit, "picture_car_compliant", True))
    needs_volumetric_scan_injection = bool(not getattr(current_audit, "volumetric_scan_compliant", True))

    if (
        current_audit.passed"""
content = content.replace(old_early, new_early)

old_early_2 = """        and not needs_storyboard_layers_injection
        and not needs_post_schedule_injection
    ):
        return current_prompt, current_audit, applied_patches"""

new_early_2 = """        and not needs_storyboard_layers_injection
        and not needs_post_schedule_injection
        and not needs_picture_car_injection
        and not needs_volumetric_scan_injection
    ):
        return current_prompt, current_audit, applied_patches"""
content = content.replace(old_early_2, new_early_2)

old_early_3 = """        needs_post_schedule_still = bool(
            (
                (post_heal is not None or master_post_heal is not None)
                and not re.search(r"\\[POST[-_ ]CPM(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "post_schedule_compliant", True)
        )
        if ("""

new_early_3 = """        needs_post_schedule_still = bool(
            (
                (post_heal is not None or master_post_heal is not None)
                and not re.search(r"\\[POST[-_ ]CPM(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "post_schedule_compliant", True)
        )
        needs_picture_car_still = bool(not getattr(current_audit, "picture_car_compliant", True))
        needs_volumetric_scan_still = bool(not getattr(current_audit, "volumetric_scan_compliant", True))
        
        if ("""
content = content.replace(old_early_3, new_early_3)

old_early_4 = """            and not needs_attention_saliency_still
            and not needs_storyboard_layers_still
            and not needs_post_schedule_still
        ):
            final_audit = audit_omni_scene_prompt("""

new_early_4 = """            and not needs_attention_saliency_still
            and not needs_storyboard_layers_still
            and not needs_post_schedule_still
            and not needs_picture_car_still
            and not needs_volumetric_scan_still
        ):
            final_audit = audit_omni_scene_prompt("""
content = content.replace(old_early_4, new_early_4)

with open("omni_director/tools/prompt_auditor.py", "w") as f:
    f.write(content)
print("Patched prompt_auditor.py successfully")
