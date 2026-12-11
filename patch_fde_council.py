with open("omni_director/agents/council.py", "r") as f:
    content = f.read()

old_fde = """                    category="post_schedule_cpm_schema",
                    message=(
                        f"MasterPostScheduleCpmManifest invalid (cleared={ps_clr_f}, tasks={len(ps_tasks_f)}, "
                        f"crit={len(ps_crit_f)}, scenes={len(ps_scs_f)}, makespan={ps_mk_f:.1f}h/{ps_win_f:.1f}h, "
                        f"buffer={ps_buf_f:+.1f}h, budget_ok={ps_bud_f}, status={ps_stat_f})."
                    ),
                    suggested_fix="Ensure 12-milestone critical-path with >=24h air-date buffer, valid AICP budget, and all_milestones_cleared=True.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="post_schedule_cpm_schema",
                    message=(
                        f"MasterPostScheduleCpmManifest verified (tasks={len(ps_tasks_f)}, crit={len(ps_crit_f)}, "
                        f"makespan={ps_mk_f:.1f}h/{ps_win_f:.1f}h, buffer={ps_buf_f:+.1f}h, budget_ok={ps_bud_f}, cleared={ps_clr_f})."
                    ),
                ))"""

new_fde = """                    category="post_schedule_cpm_schema",
                    message=(
                        f"MasterPostScheduleCpmManifest invalid (cleared={ps_clr_f}, tasks={len(ps_tasks_f)}, "
                        f"crit={len(ps_crit_f)}, scenes={len(ps_scs_f)}, makespan={ps_mk_f:.1f}h/{ps_win_f:.1f}h, "
                        f"buffer={ps_buf_f:+.1f}h, budget_ok={ps_bud_f}, status={ps_stat_f})."
                    ),
                    suggested_fix="Ensure 12-milestone critical-path with >=24h air-date buffer, valid AICP budget, and all_milestones_cleared=True.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="post_schedule_cpm_schema",
                    message=(
                        f"MasterPostScheduleCpmManifest verified (tasks={len(ps_tasks_f)}, crit={len(ps_crit_f)}, "
                        f"makespan={ps_mk_f:.1f}h/{ps_win_f:.1f}h, buffer={ps_buf_f:+.1f}h, budget_ok={ps_bud_f}, cleared={ps_clr_f})."
                    ),
                ))

        pic_car_fde = getattr(bible, "master_picture_car", None)
        if pic_car_fde is not None:
            if not getattr(pic_car_fde, "picture_car_cleared", False):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="picture_car_schema",
                    message="MasterPictureCarManifest invalid (picture_car_cleared=False).",
                    suggested_fix="Ensure picture_car_cleared=True via compile_picture_car_manifest().",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="picture_car_schema",
                    message="MasterPictureCarManifest verified.",
                ))

        vol_scan_fde = getattr(bible, "master_volumetric_scan", None)
        if vol_scan_fde is not None:
            if not getattr(vol_scan_fde, "volumetric_scan_cleared", False):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="volumetric_scan_schema",
                    message="MasterVolumetricScanManifest invalid (volumetric_scan_cleared=False).",
                    suggested_fix="Ensure volumetric_scan_cleared=True via compile_volumetric_scan_manifest().",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="volumetric_scan_schema",
                    message="MasterVolumetricScanManifest verified.",
                ))"""

content = content.replace(old_fde, new_fde)

with open("omni_director/agents/council.py", "w") as f:
    f.write(content)
print("Patched FDE schema check")
