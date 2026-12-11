with open("omni_director/tools/otio_coherence.py", "r") as f:
    content = f.read()

# Add CHK-24 and CHK-25 evaluate logic
old_checks_end = """            remediation_action=(
                "Expand target_window_hours for >=24h buffer, normalize rush_multiplier to 1.0, align finishing suite cost within AICP post budget, and refresh CPM tokens."
                if post_conflict
                else ""
            ),
        )
    )

    return checks"""

new_checks = """            remediation_action=(
                "Expand target_window_hours for >=24h buffer, normalize rush_multiplier to 1.0, align finishing suite cost within AICP post budget, and refresh CPM tokens."
                if post_conflict
                else ""
            ),
        )
    )

    # 24. PICTURE_CAR_VS_STUNT_SPACING (CHK-24-PICTURE-CAR-STUNT-SPACING)
    pic_car_m = getattr(bible, "master_picture_car", None)
    stunt_m = getattr(bible, "master_stunt_sfx", None)
    pic_car_issues = []
    pic_car_measured = "N/A"
    
    if pic_car_m is not None:
        if str(getattr(pic_car_m, "clearance_status", "")).upper() == "REJECTED":
            pic_car_issues.append("master_picture_car clearance_status is REJECTED")
        if float(getattr(pic_car_m, "min_effective_mu", 1.0)) < 0.10:
            pic_car_issues.append("min_effective_mu is critically low (< 0.10)")
            
        if stunt_m is not None:
            max_braking = float(getattr(pic_car_m, "max_braking_distance_m", 0.0))
            max_stopping = float(getattr(stunt_m, "max_stopping_distance_m", 9999.0))
            if max_braking > max_stopping:
                pic_car_issues.append(f"max_braking_distance_m ({max_braking}m) > stunt max_stopping_distance_m ({max_stopping}m)")
                
        scene_gaps_ok = True
        for sc in (getattr(bible, "scenes", None) or []):
            sc_pc = getattr(sc, "picture_car_spec", None)
            if sc_pc is not None and not getattr(sc_pc, "is_static_lockoff", False):
                if float(getattr(sc_pc, "planned_convoy_gap_m", 0.0)) < float(getattr(sc_pc, "min_safe_convoy_gap_m", 0.0)):
                    scene_gaps_ok = False
        if not scene_gaps_ok:
            pic_car_issues.append("One or more scenes have planned_convoy_gap_m < min_safe_convoy_gap_m")
            
        pic_car_measured = f"mu={getattr(pic_car_m, 'min_effective_mu', 0.0):.2f}, max_braking={getattr(pic_car_m, 'max_braking_distance_m', 0.0):.2f}m"
        
    pic_car_conflict = bool(pic_car_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-24-PICTURE-CAR-STUNT-SPACING",
            pair=CoherenceDomainPairEnum.KINETIC_VS_STUNT_RIGGING,
            status=CoherenceCheckStatusEnum.CONFLICT if pic_car_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_picture_car (PM-FEAT-065)",
            target_spec="master_stunt_sfx",
            delta_summary="; ".join(pic_car_issues) if pic_car_issues else ("Picture Car tracking aligned" if pic_car_m else "No picture car manifest"),
            measured_value=pic_car_measured,
            expected_bound="min_effective_mu >= 0.10, braking <= stunt_max_stopping, planned_gap >= min_safe_gap",
            auto_reconcilable=True,
            remediation_action="Cap convoy speed & gap to clear stunt_sfx bounds" if pic_car_conflict else ""
        )
    )
    
    # 25. VOLUMETRIC_SCAN_VS_VFX_MATCHMOVE (CHK-25-VOLUMETRIC-SCAN-VFX-MATCHMOVE)
    vol_scan_m = getattr(bible, "master_volumetric_scan", None)
    vfx_m = getattr(bible, "master_vfx_turnover", None)
    matchmove_m = getattr(bible, "master_matchmove", None)
    vol_scan_issues = []
    vol_scan_measured = "N/A"
    
    if vol_scan_m is not None:
        if str(getattr(vol_scan_m, "clearance_status", "")).upper() == "REJECTED":
            vol_scan_issues.append("master_volumetric_scan clearance_status is REJECTED")
            
        vfx_scenes = {sc.scene_number for sc in getattr(vfx_m, "scene_specs", []) if str(getattr(sc, "complexity", "")).upper() in ("HERO", "COMPLEX", "VFX_COMPLEXITY_HERO")}
        mm_scenes = {sc.scene_number for sc in getattr(matchmove_m, "scene_specs", [])}
        target_scenes = vfx_scenes.union(mm_scenes)
        
        for sc in (getattr(bible, "scenes", None) or []):
            if sc.scene_index in target_scenes:
                vs_spec = getattr(sc, "volumetric_scan_spec", None)
                if not vs_spec:
                    vol_scan_issues.append(f"Scene {sc.scene_index} needs volumetric scan for VFX/Matchmove")
                else:
                    lp = getattr(vs_spec, "lidar_pulse", None)
                    if lp and float(getattr(lp, "point_cloud_density_m2", 5000.0)) < 5000.0:
                        vol_scan_issues.append(f"Scene {sc.scene_index} point_cloud_density_m2 < 5000")
                    pg = getattr(vs_spec, "photogrammetry", None)
                    if pg and float(getattr(pg, "forward_overlap_pct", 75.0)) < 75.0:
                        vol_scan_issues.append(f"Scene {sc.scene_index} forward_overlap_pct < 75%")
                    for d in getattr(vs_spec, "digital_doubles", []):
                        if not getattr(d, "consent_linked", False):
                            vol_scan_issues.append(f"Scene {sc.scene_index} missing digital double consent")
                            
        rmse = float(getattr(vol_scan_m, "lidar_max_rmse_mm", 0.0))
        is_mode_b = getattr(vol_scan_m, "storytelling_mode", "A") == "MODE_B_CONTINUOUS_CHAIN"
        limit_rmse = 2.0 if is_mode_b else 3.5
        if rmse > limit_rmse:
            vol_scan_issues.append(f"lidar_max_rmse_mm ({rmse}) > {limit_rmse}")
            
        vol_scan_measured = f"density={getattr(vol_scan_m, 'lidar_mean_density_m2', 0.0):.1f}, overlap={getattr(vol_scan_m, 'photogrammetry_overlap_pct', 0.0):.1f}%, rmse={rmse:.2f}mm"
        
    vol_scan_conflict = bool(vol_scan_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-25-VOLUMETRIC-SCAN-VFX-MATCHMOVE",
            pair=CoherenceDomainPairEnum.VFX_TURN_VS_MATCHMOVE,
            status=CoherenceCheckStatusEnum.CONFLICT if vol_scan_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_volumetric_scan (PM-FEAT-066)",
            target_spec="master_vfx_turnover / master_matchmove",
            delta_summary="; ".join(vol_scan_issues) if vol_scan_issues else ("Volumetric scans aligned with VFX" if vol_scan_m else "No volumetric scan manifest"),
            measured_value=vol_scan_measured,
            expected_bound="density>=5000, overlap>=75%, consent=True, rmse bounds",
            auto_reconcilable=True,
            remediation_action="Raise overlap/density & clamp RMSE" if vol_scan_conflict else ""
        )
    )

    return checks"""
content = content.replace(old_checks_end, new_checks)

with open("omni_director/tools/otio_coherence.py", "w") as f:
    f.write(content)
print("Patched evaluate_cross_department_coherence successfully")
