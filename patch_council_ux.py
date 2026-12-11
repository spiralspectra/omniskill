with open("omni_director/agents/council.py", "r") as f:
    content = f.read()

old_ux = """        post_ux = getattr(bible, "master_post_schedule_cpm", None)
        if post_ux is not None:
            ps_clr_ux = bool(getattr(post_ux, "all_milestones_cleared", False))
            ps_bud_ux = bool(getattr(post_ux, "within_aicp_post_budget", False))
            ps_mk_ux = _v231_float_or_fail(getattr(post_ux, "total_makespan_hours", None), 9999.0)
            ps_win_ux = _v231_float_or_fail(getattr(post_ux, "target_window_hours", None), 0.0)
            ps_buf_ux = _v231_float_or_fail(getattr(post_ux, "air_date_buffer_hours", None), -999.0)
            ps_tasks_ux = list(getattr(post_ux, "tasks", None) or [])
            ps_crit_ux = list(getattr(post_ux, "critical_path_task_ids", None) or [])
            ps_stat_ux = str(getattr(getattr(post_ux, "schedule_status", None), "value", getattr(post_ux, "schedule_status", "")) or "").lower()
            if (
                not ps_clr_ux
                or not ps_bud_ux
                or len(ps_tasks_ux) < 12
                or not ps_crit_ux
                or ps_mk_ux > ps_win_ux + 1e-6
                or ps_buf_ux < 24.0
                or ps_stat_ux != PostScheduleStatusEnum.ON_SCHEDULE.value
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_post_schedule_cpm_readiness",
                    message=(
                        f"Post-Production CPM Finishing Schedule UX telemetry flagged issue (cleared={ps_clr_ux}, "
                        f"tasks={len(ps_tasks_ux)}, crit={len(ps_crit_ux)}, makespan={ps_mk_ux:.1f}h/{ps_win_ux:.1f}h, "
                        f"buffer={ps_buf_ux:+.1f}h, within_budget={ps_bud_ux}, status={ps_stat_ux})."
                    ),
                    suggested_fix="Ensure 12-milestone CPM schedule is on_schedule with >=24h air-date buffer and within AICP post budget.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_post_schedule_cpm_readiness",
                    message=(
                        f"Post-Production CPM Finishing Schedule UX telemetry verified "
                        f"(tasks={len(ps_tasks_ux)}, crit={len(ps_crit_ux)}, makespan={ps_mk_ux:.1f}h/{ps_win_ux:.1f}h, buffer={ps_buf_ux:+.1f}h)."
                    ),
                ))

        score = max(0.0, min(25.0, round(score, 2)))"""

new_ux = """        post_ux = getattr(bible, "master_post_schedule_cpm", None)
        if post_ux is not None:
            ps_clr_ux = bool(getattr(post_ux, "all_milestones_cleared", False))
            ps_bud_ux = bool(getattr(post_ux, "within_aicp_post_budget", False))
            ps_mk_ux = _v231_float_or_fail(getattr(post_ux, "total_makespan_hours", None), 9999.0)
            ps_win_ux = _v231_float_or_fail(getattr(post_ux, "target_window_hours", None), 0.0)
            ps_buf_ux = _v231_float_or_fail(getattr(post_ux, "air_date_buffer_hours", None), -999.0)
            ps_tasks_ux = list(getattr(post_ux, "tasks", None) or [])
            ps_crit_ux = list(getattr(post_ux, "critical_path_task_ids", None) or [])
            ps_stat_ux = str(getattr(getattr(post_ux, "schedule_status", None), "value", getattr(post_ux, "schedule_status", "")) or "").lower()
            if (
                not ps_clr_ux
                or not ps_bud_ux
                or len(ps_tasks_ux) < 12
                or not ps_crit_ux
                or ps_mk_ux > ps_win_ux + 1e-6
                or ps_buf_ux < 24.0
                or ps_stat_ux != PostScheduleStatusEnum.ON_SCHEDULE.value
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_post_schedule_cpm_readiness",
                    message=(
                        f"Post-Production CPM Finishing Schedule UX telemetry flagged issue (cleared={ps_clr_ux}, "
                        f"tasks={len(ps_tasks_ux)}, crit={len(ps_crit_ux)}, makespan={ps_mk_ux:.1f}h/{ps_win_ux:.1f}h, "
                        f"buffer={ps_buf_ux:+.1f}h, within_budget={ps_bud_ux}, status={ps_stat_ux})."
                    ),
                    suggested_fix="Ensure 12-milestone CPM schedule is on_schedule with >=24h air-date buffer and within AICP post budget.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_post_schedule_cpm_readiness",
                    message=(
                        f"Post-Production CPM Finishing Schedule UX telemetry verified "
                        f"(tasks={len(ps_tasks_ux)}, crit={len(ps_crit_ux)}, makespan={ps_mk_ux:.1f}h/{ps_win_ux:.1f}h, buffer={ps_buf_ux:+.1f}h)."
                    ),
                ))

        pic_car_ux = getattr(bible, "master_picture_car", None)
        if pic_car_ux is not None:
            pc_clr = bool(getattr(pic_car_ux, "picture_car_cleared", False))
            if not pc_clr:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_picture_car_readiness",
                    message="Picture Car Fleet UX telemetry flagged issue (cleared=False).",
                    suggested_fix="Ensure picture_car_cleared=True.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_picture_car_readiness",
                    message="Picture Car Fleet UX telemetry verified.",
                ))
                
        vol_scan_ux = getattr(bible, "master_volumetric_scan", None)
        if vol_scan_ux is not None:
            vs_clr = bool(getattr(vol_scan_ux, "volumetric_scan_cleared", False))
            if not vs_clr:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_volumetric_scan_readiness",
                    message="Volumetric Scan UX telemetry flagged issue (cleared=False).",
                    suggested_fix="Ensure volumetric_scan_cleared=True.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_volumetric_scan_readiness",
                    message="Volumetric Scan UX telemetry verified.",
                ))

        score = max(0.0, min(25.0, round(score, 2)))"""
content = content.replace(old_ux, new_ux)

with open("omni_director/agents/council.py", "w") as f:
    f.write(content)
print("Patched council UX successfully")
