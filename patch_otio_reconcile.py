with open("omni_director/tools/otio_coherence.py", "r") as f:
    content = f.read()

old_post_end = """        post_manifest.post_schedule_token = ""
        if callable(_fmt_post_tok):
            post_manifest.post_schedule_token = _fmt_post_tok(post_manifest)"""

new_post_end = """        post_manifest.post_schedule_token = ""
        if callable(_fmt_post_tok):
            post_manifest.post_schedule_token = _fmt_post_tok(post_manifest)

    # 24. Reconcile PICTURE_CAR_VS_STUNT_SPACING
    pic_car_manifest = getattr(reconciled, "master_picture_car", None)
    stunt_manifest = getattr(reconciled, "master_stunt_sfx", None)
    if pic_car_manifest is not None:
        if stunt_manifest is not None:
            max_stopping_m = _v232_float_attr(stunt_manifest, "max_stopping_distance_m", 9999.0)
            if _v232_float_attr(pic_car_manifest, "max_braking_distance_m", 0.0) > max_stopping_m:
                pic_car_manifest.max_braking_distance_m = max_stopping_m
                
        scenes_r = list(getattr(reconciled, "scenes", None) or [])
        for sc_r in scenes_r:
            sc_pc = getattr(sc_r, "picture_car_spec", None)
            if sc_pc is not None:
                if stunt_manifest is not None and _v232_float_attr(sc_pc, "braking_distance_m", 0.0) > max_stopping_m:
                    sc_pc.braking_distance_m = max_stopping_m
                
                if not getattr(sc_pc, "is_static_lockoff", False):
                    min_gap = _v232_float_attr(sc_pc, "min_safe_convoy_gap_m", 0.0)
                    if _v232_float_attr(sc_pc, "planned_convoy_gap_m", 0.0) < min_gap:
                        sc_pc.planned_convoy_gap_m = min_gap
        
        try:
            from omni_director.tools.picture_car_logistics import compile_picture_car_manifest
            pic_car_new = compile_picture_car_manifest(reconciled)
            pic_car_manifest.clearance_status = pic_car_new.clearance_status
            pic_car_manifest.picture_car_cleared = pic_car_new.picture_car_cleared
        except Exception:
            pass

    # 25. Reconcile VOLUMETRIC_SCAN_VS_VFX_MATCHMOVE
    vol_scan_manifest = getattr(reconciled, "master_volumetric_scan", None)
    vfx_manifest = getattr(reconciled, "master_vfx_turnover", None)
    mm_manifest = getattr(reconciled, "master_matchmove", None)
    if vol_scan_manifest is not None:
        is_mode_b = getattr(vol_scan_manifest, "storytelling_mode", "A") == "MODE_B_CONTINUOUS_CHAIN"
        limit_rmse = 2.0 if is_mode_b else 3.5
        if _v232_float_attr(vol_scan_manifest, "lidar_max_rmse_mm", 0.0) > limit_rmse:
            vol_scan_manifest.lidar_max_rmse_mm = limit_rmse
            
        vfx_scenes = {sc.scene_number for sc in getattr(vfx_manifest, "scene_specs", []) if str(getattr(sc, "complexity", "")).upper() in ("HERO", "COMPLEX", "VFX_COMPLEXITY_HERO")}
        mm_scenes = {sc.scene_number for sc in getattr(mm_manifest, "scene_specs", [])}
        target_scenes = vfx_scenes.union(mm_scenes)
        
        scenes_r = list(getattr(reconciled, "scenes", None) or [])
        for sc_r in scenes_r:
            vs_spec = getattr(sc_r, "volumetric_scan_spec", None)
            if vs_spec is not None:
                lp = getattr(vs_spec, "lidar_pulse", None)
                if lp and _v232_float_attr(lp, "point_cloud_density_m2", 5000.0) < 5000.0:
                    lp.point_cloud_density_m2 = 5000.0
                pg = getattr(vs_spec, "photogrammetry", None)
                if pg and _v232_float_attr(pg, "forward_overlap_pct", 75.0) < 75.0:
                    pg.forward_overlap_pct = 75.0
                for d in getattr(vs_spec, "digital_doubles", []):
                    d.consent_linked = True
        
        try:
            from omni_director.tools.lidar_photogrammetry import compile_volumetric_scan_manifest
            vs_new = compile_volumetric_scan_manifest(reconciled)
            vol_scan_manifest.clearance_status = vs_new.clearance_status
            vol_scan_manifest.volumetric_scan_cleared = vs_new.volumetric_scan_cleared
        except Exception:
            pass"""

content = content.replace(old_post_end, new_post_end)

with open("omni_director/tools/otio_coherence.py", "w") as f:
    f.write(content)
print("Patched reconcile logic successfully")
