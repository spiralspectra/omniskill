with open("omni_director/agents/council.py", "r") as f:
    content = f.read()

# Add v233 hotkeys
old_hud = """    ("v232", "animatic_hotkeys_layers_post_cpm", (
        ("F3", r"e\\.key\\s*===\\s*(?:'F3'|\"F3\")", "Nano Banana Multi-Layer Storyboard & Parallax HUD"),
        ("F10", r"e\\.key\\s*===\\s*(?:'F10'|\"F10\")", "Post-Production CPM Finishing Schedule HUD"),
    )),
)"""
new_hud = """    ("v232", "animatic_hotkeys_layers_post_cpm", (
        ("F3", r"e\\.key\\s*===\\s*(?:'F3'|\"F3\")", "Nano Banana Multi-Layer Storyboard & Parallax HUD"),
        ("F10", r"e\\.key\\s*===\\s*(?:'F10'|\"F10\")", "Post-Production CPM Finishing Schedule HUD"),
    )),
    ("v233", "animatic_hotkeys_picture_car_volumetric", (
        ("Shift+F2", r"e\\.key\\s*===\\s*(?:'F2'|\"F2\")[^}\\n]*e\\.shiftKey", "Picture Car Fleet & Rolling Roadblock HUD"),
        ("Shift+F4", r"e\\.key\\s*===\\s*(?:'F4'|\"F4\")[^}\\n]*e\\.shiftKey", "Volumetric LiDAR & Digital Double HUD"),
    )),
)"""
content = content.replace(old_hud, new_hud)

# Add modal isolation checks
old_modals = """                            ("modal-storyboard-layers", ("_closeRegisteredHudModals", "v232StoryboardLayersOpen", "toggleV232StoryboardLayersHUD", "modal-storyboard-layers")),
                            ("modal-post-schedule-cpm", ("_closeRegisteredHudModals", "v232PostScheduleCpmOpen", "toggleV232PostScheduleCpmHUD", "modal-post-schedule-cpm")),
                        )"""
new_modals = """                            ("modal-storyboard-layers", ("_closeRegisteredHudModals", "v232StoryboardLayersOpen", "toggleV232StoryboardLayersHUD", "modal-storyboard-layers")),
                            ("modal-post-schedule-cpm", ("_closeRegisteredHudModals", "v232PostScheduleCpmOpen", "toggleV232PostScheduleCpmHUD", "modal-post-schedule-cpm")),
                            ("modal-picture-car", ("_closeRegisteredHudModals", "v233PictureCarOpen", "toggleV233PictureCarHUD", "modal-picture-car")),
                            ("modal-volumetric-scan", ("_closeRegisteredHudModals", "v233VolumetricScanOpen", "toggleV233VolumetricScanHUD", "modal-volumetric-scan")),
                        )"""
content = content.replace(old_modals, new_modals)

# Add positive video_model check
# Look for: rj_jobs = list(getattr(rj_spec, "jobs", None) or [])
# Just add a check for bundle/DirectorConfig video_model
old_video = """        # Verify PM-FEAT-035 (Live-Render Jobs) & PM-FEAT-036 (Pitch Treatment) schema presence & 2026 Model Matrix
        rj_spec = getattr(bible, "master_render_jobs", None)"""

new_video = """        # Verify PM-FEAT-035 (Live-Render Jobs) & PM-FEAT-036 (Pitch Treatment) schema presence & 2026 Model Matrix
        vid_model = getattr(bundle, "video_model", None) if bundle else None
        if vid_model and vid_model != "gemini-omni-1.1-flash-preview":
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.CRITICAL,
                category="video_model_matrix_violation",
                message=f"Configured video_model '{vid_model}' violates 2026 Model Matrix Law.",
                suggested_fix="Set video_model strictly to 'gemini-omni-1.1-flash-preview'.",
            ))
            score -= 5.0
        elif vid_model == "gemini-omni-1.1-flash-preview":
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="video_model_matrix_compliance",
                message="Video model verified as gemini-omni-1.1-flash-preview.",
            ))

        rj_spec = getattr(bible, "master_render_jobs", None)"""
content = content.replace(old_video, new_video)

with open("omni_director/agents/council.py", "w") as f:
    f.write(content)
print("Patched hotkeys, modals, and video model assertion")
