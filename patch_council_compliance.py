with open("omni_director/agents/council.py", "r") as f:
    content = f.read()

old_compliance = """            if not non_layers_scenes and not non_post_cpm_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_storyboard_layers_and_post_schedule_compliance",
                    message=f"Bundle audit_reports verified storyboard_layers_compliant=True and post_schedule_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))"""

new_compliance = """            non_pic_car_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not bool(
                    getattr(
                        rep,
                        "picture_car_compliant",
                        (getattr(rep, "details", None) or {}).get("picture_car_compliant", True),
                    )
                )
            ]
            non_vol_scan_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not bool(
                    getattr(
                        rep,
                        "volumetric_scan_compliant",
                        (getattr(rep, "details", None) or {}).get("volumetric_scan_compliant", True),
                    )
                )
            ]
            
            if non_pic_car_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_picture_car_non_compliant",
                    message=f"Bundle audit_reports flagged picture_car_compliant=False on scene(s): {non_pic_car_scenes}.",
                    suggested_fix="Attach [PICTURE_CAR:] telemetry token and resolve spacing bounds.",
                ))
                penalty_points += 2.0
            if non_vol_scan_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_volumetric_scan_non_compliant",
                    message=f"Bundle audit_reports flagged volumetric_scan_compliant=False on scene(s): {non_vol_scan_scenes}.",
                    suggested_fix="Attach [VOLUMETRIC_SCAN:] telemetry token and resolve VFX matchmove bounds.",
                ))
                penalty_points += 2.0
                
            if not non_layers_scenes and not non_post_cpm_scenes and not non_pic_car_scenes and not non_vol_scan_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_all_features_compliance",
                    message=f"Bundle audit_reports verified compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))"""
content = content.replace(old_compliance, new_compliance)

with open("omni_director/agents/council.py", "w") as f:
    f.write(content)
print("Patched council.py for picture car and volumetric scan compliant scenes")
