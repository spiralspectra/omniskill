"""Comprehensive Test Suite for Omni Movie Director 2.0.

Validates:
1. Strict Model Matrix (Rejection of deprecated 3.1 models, mandatory 2026 models)
2. Pydantic V2 State Contracts (3-image ceiling, 3-beat cap, wardrobe polarity)
3. 7-Point Prompt Auditor (Markdown header rejection, speed lock, contact chain)
4. Golden Presets Integrity (IKEA ASMR, Sephora London Pulse, 40s Oner, Kinetic Fabric)
5. End-to-End Multi-Agent Pipeline (Mode A Montage & Mode B Extension Chain)
6. Skill and Reference Guide Presence
"""

from pathlib import Path
import pytest
from pydantic import ValidationError

from omni_director.agents import DirectorPipeline
from omni_director.config import DirectorConfig, validate_no_legacy_3_1_models
from omni_director.presets import (
    IKEA_ASMR_BIBLE,
    KINETIC_FABRIC_BIBLE,
    PRESETS,
    SEPHORA_EXTENSION_40S_BIBLE,
    SEPHORA_PULSE_BIBLE,
    get_preset_bible,
)
from omni_director.schemas import (
    ActionBeatSpec,
    AspectRatio,
    CharacterTurnaroundSpec,
    CraftCameraSpec,
    DiegeticSonicSpec,
    MasterBgmSpec,
    MasterEnvironmentSpec,
    MasterProductionBible,
    NanoBananaReference,
    ProductionBundle,
    RegimeType,
    ScenePromptSpec,
    StorytellingMode,
)
from omni_director.tools.prompt_auditor import audit_omni_scene_prompt


# ==============================================================================
# 1. Strict Model Tiering Matrix & Deprecation Tests
# ==============================================================================
class TestModelTieringMatrix:
    """Verifies strict 2026 DeepMind model standards and rejection of legacy 3.1 models."""

    def test_default_models_are_2026_standards(self):
        cfg = DirectorConfig()
        assert cfg.director_model == "gemini-4-argon"
        assert cfg.fast_model == "gemini-3.8-flash"
        assert cfg.image_model == "gemini-3-pro-image"
        assert cfg.video_model == "gemini-omni-1.1-flash-preview"

    @pytest.mark.parametrize(
        "forbidden_model",
        [
            "gemini-3.1-pro",
            "gemini-3.1-flash",
            "veo-3.1",
            "veo-3.1-generate",
            "gemini-3.1",
            "gemini_3.1",
        ],
    )
    def test_rejection_of_legacy_3_1_models(self, forbidden_model):
        with pytest.raises(ValueError, match="Legacy 3.1 model detected"):
            validate_no_legacy_3_1_models(forbidden_model)

    def test_config_validation_catches_legacy_model(self):
        with pytest.raises(ValidationError):
            DirectorConfig(director_model="gemini-3.1-pro")

        with pytest.raises(ValidationError):
            DirectorConfig(video_model="veo-3.1")


# ==============================================================================
# 2. Pydantic State Contracts & Guardrails
# ==============================================================================
class TestStateContracts:
    """Tests Pydantic V2 schemas for reference ceiling, action beats, and wardrobe polarity."""

    def test_reference_image_ceiling_enforces_max_3(self):
        """Gemini Omni enforces an architectural ceiling of at most 3 image references."""
        refs = [
            NanoBananaReference(
                asset_id=f"<image_{i}>",
                job_description="Anchor",
                exclusion_clause="None",
                generation_prompt="Prompt",
            )
            for i in range(1, 5)  # 4 references exceeds ceiling
        ]

        with pytest.raises(ValidationError, match=r"(Reference ceiling exceeded|too_long)"):
            MasterProductionBible(
                project_title="Ceiling Test",
                logline="Testing 3-image ceiling",
                creative_regime=RegimeType.REGIME_2_KINETIC,
                storytelling_mode=StorytellingMode.MODE_A_PARALLEL_CUT,
                aspect_ratio=AspectRatio.RATIO_16_9,
                environment=MasterEnvironmentSpec(
                    location_name="Test Loc",
                    spatial_architecture="Room",
                    lighting_setup="Daylight",
                    atmospheric_particles="None",
                ),
                sonic_blueprint=DiegeticSonicSpec(room_acoustics="Silent"),
                master_bgm=MasterBgmSpec(
                    track_title="Test Score",
                    genre_style="Ambient",
                    tempo_bpm=120,
                    key_signature="C Major",
                    dynamic_arc="Flat",
                    lyria_prompt="Lyria prompt",
                ),
                nano_banana_assets=refs,
                scenes=[],
            )

    def test_action_beats_cap_enforces_max_3_per_scene(self):
        """ScenePromptSpec strictly enforces max 3 action beats per 10s window."""
        with pytest.raises(ValidationError, match=r"(Action beats cap exceeded|too_long)"):
            ScenePromptSpec(
                scene_index=1,
                timestamp_range="00:00 - 00:08",
                scene_title="Too Many Beats",
                regime=RegimeType.REGIME_2_KINETIC,
                action_beats=[
                    "Beat 1: Run",
                    "Beat 2: Jump",
                    "Beat 3: Fall",
                    "Beat 4: Roll",  # 4 beats exceeds cap!
                ],
                omni_prose_prompt="Natural prose prompt at 1.0x real-time speed with audio.",
            )

    def test_wardrobe_polarity_enforcement_for_multi_character(self):
        """When 2+ characters are present, high-contrast wardrobe polarity must be distinct."""
        char1 = CharacterTurnaroundSpec(
            name="Alice",
            silhouette="Tall",
            wardrobe_polarity="Black leather jacket",
            movement_signature="Fast",
        )
        char2 = CharacterTurnaroundSpec(
            name="Bob",
            silhouette="Athletic",
            wardrobe_polarity="Black leather jacket",  # Collision with Alice!
            movement_signature="Slow",
        )

        with pytest.raises(ValidationError, match="High-contrast wardrobe polarity collision"):
            MasterProductionBible(
                project_title="Polarity Collision Test",
                logline="Testing polarity collision",
                creative_regime=RegimeType.REGIME_2_KINETIC,
                storytelling_mode=StorytellingMode.MODE_A_PARALLEL_CUT,
                aspect_ratio=AspectRatio.RATIO_16_9,
                characters=[char1, char2],
                environment=MasterEnvironmentSpec(
                    location_name="Test Loc",
                    spatial_architecture="Room",
                    lighting_setup="Daylight",
                    atmospheric_particles="None",
                ),
                sonic_blueprint=DiegeticSonicSpec(room_acoustics="Silent"),
                master_bgm=MasterBgmSpec(
                    track_title="Test",
                    genre_style="Jazz",
                    tempo_bpm=100,
                    key_signature="F",
                    dynamic_arc="Arc",
                    lyria_prompt="Lyria",
                ),
                nano_banana_assets=[],
                scenes=[],
            )


# ==============================================================================
# 3. 7-Point Prompt Auditor Verification
# ==============================================================================
class TestPromptAuditor:
    """Verifies the 7-Point Gemini Omni Prompt Auditor checklist."""

    def test_rule_1_rejects_markdown_headers_inside_prompt(self):
        scene = ScenePromptSpec(
            scene_index=1,
            timestamp_range="00:00 - 00:08",
            scene_title="Header Violation",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=["Beat 1", "Beat 2"],
            omni_prose_prompt="### Camera Action\nThe camera tracks at 1.0x real-time speed. Foley sound thuds.",
            kinetic_contact_chain="1 -> 2 -> 3 -> 4 -> 5",
        )
        result = audit_omni_scene_prompt(scene, regime=RegimeType.REGIME_2_KINETIC)
        assert not result.passed
        assert any("Rule 1 Violation" in err for err in result.errors)

    def test_rule_3_rejects_regime_2_without_speed_lock(self):
        scene = ScenePromptSpec(
            scene_index=1,
            timestamp_range="00:00 - 00:08",
            scene_title="Missing Speed Lock",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=["Beat 1", "Beat 2"],
            omni_prose_prompt="The camera floats gracefully through the kitchen with audio hum.",
            kinetic_contact_chain="A -> B -> C -> D -> E",
        )
        result = audit_omni_scene_prompt(scene, regime=RegimeType.REGIME_2_KINETIC)
        assert not result.passed
        assert any("Rule 3 Violation" in err and "1.0x" in err for err in result.errors)

    def test_rule_5_rejects_image_ref_greater_than_3(self):
        scene = ScenePromptSpec(
            scene_index=1,
            timestamp_range="00:00 - 00:08",
            scene_title="Bad Ref",
            regime=RegimeType.REGIME_1_ATMOSPHERIC,
            action_beats=["Beat 1"],
            omni_prose_prompt="The subject matches <image_4> exactly with audio sound tone.",
        )
        result = audit_omni_scene_prompt(scene, regime=RegimeType.REGIME_1_ATMOSPHERIC)
        assert not result.passed
        assert any("Rule 5 Violation" in err for err in result.errors)

    def test_rule_6_rejects_missing_diegetic_audio(self):
        scene = ScenePromptSpec(
            scene_index=1,
            timestamp_range="00:00 - 00:08",
            scene_title="No Audio",
            regime=RegimeType.REGIME_1_ATMOSPHERIC,
            action_beats=["Beat 1"],
            omni_prose_prompt="The camera glides over the silent landscape with visual brilliance.",
        )
        result = audit_omni_scene_prompt(scene, regime=RegimeType.REGIME_1_ATMOSPHERIC)
        assert not result.passed
        assert any("Rule 6 Violation" in err for err in result.errors)


# ==============================================================================
# 4. Golden Presets Integrity
# ==============================================================================
class TestGoldenPresets:
    """Verifies that all built-in golden presets pass schema checks and the 7-Point Auditor."""

    @pytest.mark.parametrize(
        "preset_name",
        ["ikea-asmr", "sephora-pulse", "sephora-extension-40s", "kinetic-fabric"],
    )
    def test_preset_bible_loads_and_passes_all_audits(self, preset_name):
        bible = get_preset_bible(preset_name)
        assert isinstance(bible, MasterProductionBible)
        assert len(bible.scenes) >= 1
        assert len(bible.nano_banana_assets) <= 3

        for scene in bible.scenes:
            result = audit_omni_scene_prompt(scene, regime=bible.creative_regime)
            assert result.passed, f"Preset '{preset_name}' Scene {scene.scene_index} failed audit: {result.errors}"


# ==============================================================================
# 5. End-to-End Pipeline Verification (Dry-Run Mode A & B)
# ==============================================================================
class TestDirectorPipeline:
    """Tests the full multi-agent DirectorPipeline execution in dry-run mode."""

    def test_pipeline_runs_mode_a_montage(self, tmp_path):
        pipeline = DirectorPipeline()
        bundle = pipeline.run(
            preset_name="ikea-asmr",
            output_dir=str(tmp_path),
            render_video=False,
            dry_run=True,
        )

        assert isinstance(bundle, ProductionBundle)
        assert Path(bundle.storyboard_html_path).exists()
        assert Path(bundle.bundle_json_path).exists()
        assert len(bundle.bible.scenes) == 4
        assert len(bundle.audit_reports) == 4
        assert all(r.passed for r in bundle.audit_reports)

        # Inspect generated HTML content
        html_text = Path(bundle.storyboard_html_path).read_text(encoding="utf-8")
        assert "IKEA: The Living Room Unfolds" in html_text
        assert "Omni Movie Director Cinema UI" in html_text

    def test_pipeline_runs_mode_b_continuous_extension(self, tmp_path):
        pipeline = DirectorPipeline()
        bundle = pipeline.run(
            preset_name="sephora-extension-40s",
            output_dir=str(tmp_path),
            render_video=False,
            dry_run=True,
            continuous_mode=True,
        )

        assert isinstance(bundle, ProductionBundle)
        assert Path(bundle.storyboard_html_path).exists()
        assert Path(bundle.bundle_json_path).exists()
        assert bundle.bible.storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        assert all(r.passed for r in bundle.audit_reports)


# ==============================================================================
# 6. Skill and Reference Guides Presence Tests
# ==============================================================================
class TestSkillIntegrity:
    """Verifies that the skill files and reference guides exist and are populated."""

    def test_skills_exist_and_non_empty(self):
        prompting_skill = Path("skills/gemini-omni-prompting/SKILL.md")
        director_skill = Path("skills/omni-movie-director/SKILL.md")

        assert prompting_skill.exists()
        assert len(prompting_skill.read_text(encoding="utf-8")) > 500

        assert director_skill.exists()
        assert len(director_skill.read_text(encoding="utf-8")) > 500

    def test_reference_guides_exist(self):
        ref_dir = Path("skills/omni-movie-director/references")
        expected_guides = [
            "adk-2-architecture.md",
            "director-intake-and-bible.md",
            "golden-demos.md",
            "nano-banana-storyboard-system.md",
        ]
        for guide in expected_guides:
            guide_path = ref_dir / guide
            assert guide_path.exists(), f"Reference guide {guide} missing!"
            assert len(guide_path.read_text(encoding="utf-8")) > 200


# ==============================================================================
# 7. Adversary Review Findings Verification Tests
# ==============================================================================
class TestAdversaryReviewFindings:
    """Verifies all 8 adversary review fixes are locked in."""

    def test_finding_1_gemini_omni_prompting_skill_comprehensiveness(self):
        content = Path("skills/gemini-omni-prompting/SKILL.md").read_text(encoding="utf-8")
        assert "Gemini Omni 1.1 Prompting Handbook" in content
        assert "Seedance 2.5 Kinetic Physics Engine" in content
        assert "Mode A: Atmospheric & World Exploration" in content
        assert "Mode I: Continuous Scene Extension" in content
        assert "7-Item Pre-Output Verification Checklist" in content

    def test_finding_2_module_exports_and_adk2_alignment(self):
        import omni_director
        from omni_director import agents, get_settings
        from omni_director.agents.agent import (
            IntakeAndResearchAgent,
            CreativeDirectorAgent,
            VisualBibleGeneratorAgent,
            StoryboardParallelAgent,
            ScenePromptAgent,
            ParallelScenePromptAgent,
            BGMComposerAgent,
            StoryboardHTMLCompilerAgent,
        )

        # Check export presence on top-level and agents sub-module
        for name in [
            "IntakeAndResearchAgent",
            "CreativeDirectorAgent",
            "VisualBibleGeneratorAgent",
            "StoryboardParallelAgent",
            "ScenePromptAgent",
            "ParallelScenePromptAgent",
            "BGMComposerAgent",
            "StoryboardHTMLCompilerAgent",
            "get_settings",
        ]:
            assert hasattr(omni_director, name), f"Missing {name} in omni_director"
            if "get_settings" not in name:
                assert hasattr(agents, name), f"Missing {name} in omni_director.agents"

        # Check uppercase model property aliases on DirectorConfig / settings
        settings = get_settings()
        assert settings.DIRECTOR_MODEL == settings.director_model
        assert settings.FAST_MODEL == settings.fast_model
        assert settings.IMAGE_MODEL == settings.image_model
        assert settings.OMNI_VIDEO_MODEL == settings.video_model

        # Check agent constructors take name and model_name kwargs without error
        all_agent_classes = [
            IntakeAndResearchAgent,
            CreativeDirectorAgent,
            VisualBibleGeneratorAgent,
            StoryboardParallelAgent,
            ScenePromptAgent,
            ParallelScenePromptAgent,
            BGMComposerAgent,
            StoryboardHTMLCompilerAgent,
        ]
        for cls in all_agent_classes:
            inst = cls(name=f"test_{cls.__name__}", model_name=settings.FAST_MODEL)
            assert inst.name == f"test_{cls.__name__}"
            assert inst.model_name == settings.FAST_MODEL

    def test_finding_round2_custom_prompt_no_keyword_hijacking(self, tmp_path):
        """Custom prompts containing keywords like 'fabric' or 'perfume' must NOT be hijacked into presets."""
        pipeline = DirectorPipeline()
        prompt_with_keywords = "A documentary on silk fabric manufacturing and perfume making with ASMR audio"
        bundle = pipeline.run(
            prompt=prompt_with_keywords,
            output_dir=str(tmp_path),
            render_video=False,
            dry_run=True,
        )
        assert bundle.bible.project_title != "IKEA: The Living Room Unfolds"
        assert bundle.bible.project_title != "Sephora London: Glow In The Rain"
        assert bundle.bible.project_title != "Kinetic Fabric: Silk in Freefall"
        assert bundle.bible.logline == prompt_with_keywords

    def test_finding_round2_vertical_9_16_svg_geometry_strictly_bounded(self, tmp_path):
        """In 9:16 vertical productions, all SVG elements must strictly fit inside viewBox 0 0 1080 1920."""
        import xml.etree.ElementTree as ET
        pipeline = DirectorPipeline()
        bundle = pipeline.run(
            preset_name="sephora-pulse",
            output_dir=str(tmp_path),
            render_video=False,
            dry_run=True,
        )

        svg_files = list((tmp_path / "storyboards").glob("*.svg"))
        assert len(svg_files) >= 3, "Expected storyboard SVGs to be generated"

        for svg_file in svg_files:
            content = svg_file.read_text(encoding="utf-8")
            root = ET.fromstring(content)
            viewbox = root.attrib.get("viewBox", "")
            assert viewbox == "0 0 1080 1920", f"{svg_file.name} unexpected viewBox: {viewbox}"

            # Verify no <rect> exceeds viewBox width (1080) or height (1920)
            for rect in root.iter("{http://www.w3.org/2000/svg}rect"):
                x = float(rect.attrib.get("x", 0))
                y = float(rect.attrib.get("y", 0))
                width = float(rect.attrib.get("width", 0))
                height = float(rect.attrib.get("height", 0))
                assert x + width <= 1080, f"{svg_file.name} rect exceeds viewBox width: x={x}, w={width}, right={x+width}"
                assert y + height <= 1920, f"{svg_file.name} rect exceeds viewBox height: y={y}, h={height}, bottom={y+height}"

    def test_finding_4_render_video_default_hybrid_mode(self, tmp_path):
        from omni_director.agents.agent import OmniVideoRenderAgent
        agent = OmniVideoRenderAgent()
        context = {
            "bible": get_preset_bible("ikea-asmr"),
            "render_video": False,
            "dry_run": True,
            "output_dir": str(tmp_path),
        }
        res = agent.run(context)
        assert len(res["rendered_videos"]) == len(context["bible"].scenes)
        assert res["rendered_videos"][0]["status"] == "skipped_by_default_hybrid_mode"

    def test_finding_6_storyboard_preview_contains_inline_svgs(self, tmp_path):
        pipeline = DirectorPipeline()
        bundle = pipeline.run(
            preset_name="ikea-asmr",
            output_dir=str(tmp_path),
            dry_run=True,
            render_video=False,
        )
        html_content = Path(bundle.storyboard_html_path).read_text(encoding="utf-8")
        assert "<svg" in html_content
        assert '<div class="svg-placeholder">' not in html_content

    def test_finding_7_cli_flags_and_env_var_resolution(self, monkeypatch):
        import os
        from omni_director.config import get_settings
        monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
        monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
        settings = get_settings(reload=True)
        assert settings.api_key == "test-gemini-key"


# ==============================================================================
# 8. V2.1 Doctor, Diagnostics & Structured Telemetry Tests (AC-2, AC-4)
# ==============================================================================
class TestV21DoctorAndTelemetry:
    """Verifies FDE preflight doctor and structured runtime telemetry."""

    def test_run_doctor_valid_environment(self):
        from omni_director.doctor import run_doctor
        report = run_doctor()
        assert report.passed is True
        assert report.exit_code == 0
        assert len(report.checks) >= 4

    def test_run_doctor_rejects_legacy_3_1_models(self):
        from omni_director.doctor import run_doctor
        cfg = DirectorConfig()
        cfg.fast_model = "gemini-3.1-flash"
        report = run_doctor(cfg)
        assert report.passed is False
        assert report.exit_code == 1
        assert any(c.name == "model_matrix_compliance" and c.status.value in ("FAIL", "FAILED") for c in report.checks)

    def test_doctor_cli_subcommands(self):
        from omni_director.cli import main
        assert main(["doctor"]) == 0
        assert main(["--doctor"]) == 0

    def test_runtime_telemetry_emission_and_redaction(self, tmp_path):
        import json
        from omni_director.telemetry import RuntimeTelemetry
        pipeline = DirectorPipeline()
        pipeline.telemetry = RuntimeTelemetry()
        pipeline.telemetry.metadata["api_key"] = "AIzaSyTestSecretKey123456"
        pipeline.telemetry.add_timing(
            "custom_auth",
            5.0,
            details={"token": "sk-secret123", "secret_key": "AIzaSyTestSecretKey123456"},
        )
        bundle = pipeline.run(
            preset_name="ikea-asmr",
            output_dir=str(tmp_path),
            dry_run=True,
            render_video=False,
        )
        telemetry_file = tmp_path / "telemetry.json"
        assert telemetry_file.is_file(), "telemetry.json must be written to output directory"
        data = json.loads(telemetry_file.read_text(encoding="utf-8"))
        for required_key in ["session_id", "model_matrix", "stage_timings", "total_duration_ms", "audit_summary"]:
            assert required_key in data, f"telemetry.json missing key: {required_key}"
        assert data["total_duration_ms"] >= 0
        telemetry_text = telemetry_file.read_text(encoding="utf-8")
        assert "AIzaSyTestSecretKey123456" not in telemetry_text
        assert "sk-secret123" not in telemetry_text
        assert "[REDACTED]" in telemetry_text
        assert data["metadata"]["api_key"] == "[REDACTED]"


# ==============================================================================
# 9. V2.1 Bible Ingestion & Round-Trip Tests (AC-3)
# ==============================================================================
class TestV21BibleRoundTrip:
    """Verifies MasterProductionBible and ProductionBundle JSON serialization/ingestion."""

    def test_load_bible_from_raw_bible_json(self, tmp_path):
        from omni_director.schemas import load_bible_from_json
        bible_path = tmp_path / "raw_bible.json"
        bible_path.write_text(IKEA_ASMR_BIBLE.model_dump_json(indent=2), encoding="utf-8")
        loaded = load_bible_from_json(bible_path)
        assert isinstance(loaded, MasterProductionBible)
        assert loaded.project_title == IKEA_ASMR_BIBLE.project_title
        assert len(loaded.scenes) == len(IKEA_ASMR_BIBLE.scenes)

    def test_load_bible_from_bundle_json(self, tmp_path):
        from omni_director.schemas import load_bible_from_json
        pipeline = DirectorPipeline()
        bundle = pipeline.run(
            preset_name="ikea-asmr",
            output_dir=str(tmp_path),
            dry_run=True,
            render_video=False,
        )
        loaded = load_bible_from_json(bundle.bundle_json_path)
        assert isinstance(loaded, MasterProductionBible)
        assert loaded.project_title == IKEA_ASMR_BIBLE.project_title

    def test_load_bible_from_dict(self):
        from omni_director.schemas import load_bible_from_json
        loaded = load_bible_from_json(IKEA_ASMR_BIBLE.model_dump())
        assert isinstance(loaded, MasterProductionBible)
        assert loaded.project_title == IKEA_ASMR_BIBLE.project_title

    def test_load_bible_invalid_json_raises_value_error(self, tmp_path):
        from omni_director.schemas import load_bible_from_json
        non_existent = tmp_path / "does_not_exist.json"
        with pytest.raises(ValueError):
            load_bible_from_json(non_existent)

        malformed = tmp_path / "malformed.json"
        malformed.write_text('{"project_title": 12345, "invalid": true}', encoding="utf-8")
        with pytest.raises(ValueError):
            load_bible_from_json(malformed)

    def test_pipeline_run_from_bible(self, tmp_path):
        pipeline = DirectorPipeline()
        bundle = pipeline.run_from_bible(
            bible=IKEA_ASMR_BIBLE,
            output_dir=str(tmp_path),
            dry_run=True,
            render_video=False,
        )
        assert isinstance(bundle, ProductionBundle)
        assert Path(bundle.storyboard_html_path).is_file()
        assert Path(bundle.bundle_json_path).is_file()

    def test_cli_bible_file_flag(self, tmp_path):
        from omni_director.cli import main
        bible_path = tmp_path / "cli_bible.json"
        bible_path.write_text(IKEA_ASMR_BIBLE.model_dump_json(), encoding="utf-8")
        out_dir = tmp_path / "cli_out"
        exit_code = main(["--bible-file", str(bible_path), "-o", str(out_dir), "--dry-run"])
        assert exit_code == 0
        assert (out_dir / "storyboard_preview.html").is_file()


# ==============================================================================
# 10. V2.1 Prompt Self-Healing Tests (AC-5)
# ==============================================================================
class TestV21PromptSelfHealing:
    """Verifies prompt self-healing loop repairing all 7-point audit defects."""

    def test_healing_strips_markdown_and_html_headers(self):
        from omni_director.tools.prompt_auditor import heal_omni_scene_prompt
        defective_scene = ScenePromptSpec(
            scene_index=1,
            timestamp_range="00:00 - 00:08",
            scene_title="Header Defect Scene",
            regime=RegimeType.REGIME_1_ATMOSPHERIC,
            action_beats=[
                ActionBeatSpec(beat_index=1, beat_title="Beat 1", action_description="Action 1", timecode="00:00 - 00:08")
            ],
            prompt_text="# SCENE 1: THE REVEAL\n### Camera: 35mm\n<h1>Defective HTML Header</h1>\nObservational wide static shot with natural room tone foley.",
            camera_spec=CraftCameraSpec(
                rig_type="Tripod", focal_length_mm=35, composition="Wide", route="Static", action_anchor="Anchor", focus_axis="Deep", tone_rig="Clean"
            ),
            diegetic_sound=DiegeticSonicSpec(foley_cues=["Natural room tone"], dialogue_lines=[], room_acoustics="Quiet room"),
        )
        initial_audit = audit_omni_scene_prompt(defective_scene, regime=RegimeType.REGIME_1_ATMOSPHERIC)
        assert initial_audit.passed is False
        assert initial_audit.rule_details["rule_1_no_markdown_headers"]["passed"] is False

        healed_scene, healed_audit = heal_omni_scene_prompt(defective_scene, audit_result=initial_audit, regime=RegimeType.REGIME_1_ATMOSPHERIC)
        assert "#" not in healed_scene.prompt_text
        assert "<h1>" not in healed_scene.prompt_text
        assert healed_audit.rule_details["rule_1_no_markdown_headers"]["passed"] is True

    def test_healing_adds_speed_lock_in_regime_2(self):
        from omni_director.tools.prompt_auditor import heal_omni_scene_prompt
        defective_scene = ScenePromptSpec(
            scene_index=1,
            timestamp_range="00:00 - 00:08",
            scene_title="Speed Lock Defect Scene",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                ActionBeatSpec(beat_index=1, beat_title="Beat 1", action_description="Action 1", timecode="00:00 - 00:08")
            ],
            prompt_text="Kinetic camera tracking shot of high-velocity vehicle with loud tire friction foley.",
            camera_spec=CraftCameraSpec(
                rig_type="Russian Arm", focal_length_mm=28, composition="Low tracking", route="Linear", action_anchor="Chassis", focus_axis="Sharp", tone_rig="Kinetic"
            ),
            diegetic_sound=DiegeticSonicSpec(foley_cues=["Loud tire friction"], dialogue_lines=[], room_acoustics="Open road"),
        )
        initial_audit = audit_omni_scene_prompt(defective_scene, regime=RegimeType.REGIME_2_KINETIC)
        assert initial_audit.rule_details["rule_3_speed_lock_regime_2"]["passed"] is False

        healed_scene, healed_audit = heal_omni_scene_prompt(defective_scene, audit_result=initial_audit, regime=RegimeType.REGIME_2_KINETIC)
        assert "1.0x" in healed_scene.prompt_text
        assert healed_audit.rule_details["rule_3_speed_lock_regime_2"]["passed"] is True

    def test_healing_adds_diegetic_foley(self):
        from omni_director.tools.prompt_auditor import heal_omni_scene_prompt
        defective_scene = ScenePromptSpec(
            scene_index=1,
            timestamp_range="00:00 - 00:08",
            scene_title="Silent Scene Defect",
            regime=RegimeType.REGIME_1_ATMOSPHERIC,
            action_beats=[
                ActionBeatSpec(beat_index=1, beat_title="Beat 1", action_description="Action 1", timecode="00:00 - 00:08")
            ],
            prompt_text="Observational wide static shot with zero cues mentioned.",
            camera_spec=CraftCameraSpec(
                rig_type="Tripod", focal_length_mm=35, composition="Wide", route="Static", action_anchor="Anchor", focus_axis="Deep", tone_rig="Clean"
            ),
            diegetic_sound=DiegeticSonicSpec(foley_cues=[], dialogue_lines=[], room_acoustics="Quiet"),
        )
        initial_audit = audit_omni_scene_prompt(defective_scene, regime=RegimeType.REGIME_1_ATMOSPHERIC)
        assert initial_audit.rule_details["rule_6_diegetic_audio_cues"]["passed"] is False

        healed_scene, healed_audit = heal_omni_scene_prompt(defective_scene, audit_result=initial_audit, regime=RegimeType.REGIME_1_ATMOSPHERIC)
        assert healed_audit.rule_details["rule_6_diegetic_audio_cues"]["passed"] is True
        assert len(healed_scene.diegetic_sound.foley_cues) >= 1

    def test_healing_mode_b_continuous_continuity(self):
        from omni_director.tools.prompt_auditor import heal_omni_scene_prompt
        defective_scene = ScenePromptSpec(
            scene_index=2,
            timestamp_range="00:08 - 00:16",
            scene_title="Mode B Discontinuous Scene",
            regime=RegimeType.REGIME_1_ATMOSPHERIC,
            action_beats=[
                ActionBeatSpec(beat_index=1, beat_title="Beat 1", action_description="Action 1", timecode="00:08 - 00:16")
            ],
            prompt_text="A completely disconnected shot of a mountain with birds singing foley.",
            camera_spec=CraftCameraSpec(
                rig_type="Tripod", focal_length_mm=35, composition="Wide", route="Static", action_anchor="Anchor", focus_axis="Deep", tone_rig="Clean"
            ),
            diegetic_sound=DiegeticSonicSpec(foley_cues=["Birds singing"], dialogue_lines=[], room_acoustics="Mountain air"),
        )
        initial_audit = audit_omni_scene_prompt(
            defective_scene,
            regime=RegimeType.REGIME_1_ATMOSPHERIC,
            storytelling_mode=StorytellingMode.MODE_B_CONTINUOUS_CHAIN,
        )
        assert initial_audit.rule_details["rule_7_continuous_continuity"]["passed"] is False

        healed_scene, healed_audit = heal_omni_scene_prompt(
            defective_scene,
            audit_result=initial_audit,
            regime=RegimeType.REGIME_1_ATMOSPHERIC,
            storytelling_mode=StorytellingMode.MODE_B_CONTINUOUS_CHAIN,
        )
        assert healed_audit.rule_details["rule_7_continuous_continuity"]["passed"] is True
        assert healed_audit.score >= 90

    def test_prompt_auditor_agent_auto_heals_failing_scene_in_pipeline(self):
        from omni_director.agents.agent import PromptAuditorAgent
        import copy
        bible = copy.deepcopy(IKEA_ASMR_BIBLE)
        bible.storytelling_mode = StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        # Break scene 1 with markdown headers and missing continuity cues
        bible.scenes[0].prompt_text = "# SCENE 1: BROKEN HEADER\nObservational wide static shot with natural room tone foley. No speed lock."

        agent = PromptAuditorAgent()
        context = agent.run(bible)
        assert context["passed"] is True
        assert context["audit_results"][0].passed is True
        assert context["audit_results"][0].score >= 90.0
        assert "#" not in bible.scenes[0].prompt_text


# ==============================================================================
# 11. V2.1 Autonomous Product Council & Strict Gate Tests (AC-1, AC-6, AC-9)
# ==============================================================================
class TestV21ProductCouncilAndStrictGate:
    """Verifies 4-persona Product Council evaluation, 100-pt rubric, and strict gate enforcement."""

    def test_ac1_all_agents_and_council_instantiation(self):
        from omni_director.agents.agent import (
            BGMComposerAgent,
            CreativeDirectorAgent,
            IntakeAndResearchAgent,
            OmniVideoRenderAgent,
            ParallelScenePromptAgent,
            PromptAuditorAgent,
            ScenePromptAgent,
            StoryboardHTMLCompilerAgent,
            StoryboardParallelAgent,
            VisualBibleGeneratorAgent,
            VisualStoryboardAgent,
        )
        from omni_director.agents.council import ProductCouncilOrchestrator

        agents = [
            IntakeAndResearchAgent(),
            CreativeDirectorAgent(),
            VisualStoryboardAgent(),
            VisualBibleGeneratorAgent(),
            StoryboardParallelAgent(),
            ScenePromptAgent(),
            ParallelScenePromptAgent(),
            BGMComposerAgent(),
            PromptAuditorAgent(),
            OmniVideoRenderAgent(),
            StoryboardHTMLCompilerAgent(),
            ProductCouncilOrchestrator(),
        ]
        assert len(agents) == 12

    def test_council_scores_all_canonical_presets_above_90(self):
        from omni_director.agents.council import ProductCouncilOrchestrator
        orchestrator = ProductCouncilOrchestrator()
        preset_names = ["ikea-asmr", "sephora-pulse", "sephora-extension-40s", "kinetic-fabric"]

        for name in preset_names:
            bible = get_preset_bible(name)
            report = orchestrator.audit(bible)
            assert report.passed is True, f"Preset '{name}' failed council audit"
            assert report.overall_score >= 90.0, f"Preset '{name}' scored {report.overall_score} < 90.0"
            assert report.critical_findings_count == 0, f"Preset '{name}' has critical findings"
            assert len(report.persona_results) == 4

    def test_council_strict_negative_falsification_exit_code_2(self, tmp_path):
        import copy
        from omni_director.cli import main

        defective_bible = copy.deepcopy(IKEA_ASMR_BIBLE)
        # Inject forbidden legacy model to trigger CRITICAL finding and cause score failure
        defective_bible.logline = "Defective run violating 2026 model rules with gemini-3.1-pro."
        defective_path = tmp_path / "defective_strict_bible.json"
        defective_path.write_text(defective_bible.model_dump_json(), encoding="utf-8")

        out_dir = tmp_path / "strict_out"
        exit_code = main(["--bible-file", str(defective_path), "-o", str(out_dir), "--council-strict", "--dry-run"])
        assert exit_code == 2, f"Expected exit code 2 on strict council violation, got {exit_code}"

    def test_ac9_council_artifacts_and_runner_presence(self):
        assert Path("AGENTS.md").is_file(), "AGENTS.md constitutional law must exist"
        assert Path("skills/omni-product-council/SKILL.md").is_file(), "Council skill must exist"
        assert Path("scripts/run_daily_council.py").is_file(), "scripts/run_daily_council.py must exist"


# ==============================================================================
# 12. V2.1 Domain Archetypes & Custom Brief Synthesis Tests (AC-7)
# ==============================================================================
class TestV21DomainArchetypes:
    """Verifies deterministic 6-archetype domain classification, tie-breaking, and synthesis."""

    def test_domain_classification_all_six_archetypes(self):
        from omni_director.presets import classify_brief_domain
        archetype_samples = {
            "automotive_robotics": "Autonomous electric hypercar drone pursuit through neon streets at night",
            "culinary_asmr": "Slow pour matcha latte with frothy steamed oat milk in a minimalist kitchen",
            "luxury_fashion": "High-fashion catwalk runway show with couture velvet gown and diamond jewelry",
            "kinetic_action": "Extreme parkour athlete jumping across skyscraper rooftops with martial arts agility",
            "tech_hardware": "CNC machined aluminum smartphone chassis unibody with cleanroom silicon chip",
            "architectural_sanctuary": "Brutalist concrete museum sanctuary with serene travertine courtyard and pavilion",
        }
        for expected_domain, prompt in archetype_samples.items():
            detected = classify_brief_domain(prompt)
            assert detected == expected_domain, f"Prompt '{prompt}' detected as '{detected}', expected '{expected_domain}'"

    def test_domain_classification_fallback_and_tie_breaking(self):
        from omni_director.presets import classify_brief_domain
        # Zero-keyword fallback to architectural_sanctuary
        assert classify_brief_domain("A completely abstract entity dissolved in empty timeless void") == "architectural_sanctuary"

        # Deterministic tie-breaking: 1 automotive kw vs 1 architectural kw -> automotive_robotics wins priority
        assert classify_brief_domain("Drone pavilion") == "automotive_robotics"

    def test_custom_bible_synthesis_per_domain_without_preset_hijacking(self):
        from omni_director.agents.agent import CreativeDirectorAgent
        agent = CreativeDirectorAgent()
        domain_prompts = [
            ("Hypercar race at dusk", "automotive_robotics"),
            ("Artisanal bread baking in ceramic oven", "culinary_asmr"),
            ("Runway perfume launch with silk wardrobe", "luxury_fashion"),
            ("Boxing athlete heavy bag training workout", "kinetic_action"),
            ("Semiconductor microchip macro probe inspection", "tech_hardware"),
            ("Zen garden stone architecture residence", "architectural_sanctuary"),
        ]
        for prompt, expected_domain in domain_prompts:
            bible = agent.synthesize_custom_bible(prompt)
            assert bible.domain_archetype == expected_domain
            assert "IKEA" not in bible.project_title
            assert "Sephora" not in bible.project_title
            for scene in bible.scenes:
                audit = audit_omni_scene_prompt(scene, regime=bible.creative_regime)
                assert audit.passed is True, f"Scene {scene.scene_index} in synthesized {expected_domain} failed audit: {audit.errors}"


# ==============================================================================
# 13. V2.1 Interactive Animatic HTML Screening Room Tests (AC-8)
# ==============================================================================
class TestV21InteractiveAnimaticHTML:
    """Verifies dark-room cinema animatic transport, SMPTE scrubber, and a11y compliance."""

    def test_animatic_html_contains_all_v21_elements(self, tmp_path):
        pipeline = DirectorPipeline()
        bundle = pipeline.run(
            preset_name="ikea-asmr",
            output_dir=str(tmp_path),
            dry_run=True,
            render_video=False,
        )
        html_content = Path(bundle.storyboard_html_path).read_text(encoding="utf-8")

        assert 'id="btn-play-animatic"' in html_content
        assert 'id="btn-loop-animatic"' in html_content
        assert 'class="hud-hotkeys"' in html_content
        assert 'id="smpte-timecode"' in html_content
        assert 'class="scrubber-track"' in html_content
        assert 'class="audit-drawer"' in html_content
        assert 'id="btn-export-bible"' in html_content
        assert 'aria-live="polite"' in html_content
        assert "alert(" not in html_content

    def test_animatic_html_beat_timecodes_match_scene_action_beats(self, tmp_path):
        import re
        pipeline = DirectorPipeline()
        bundle = pipeline.run(
            preset_name="ikea-asmr",
            output_dir=str(tmp_path),
            dry_run=True,
            render_video=False,
        )
        html_content = Path(bundle.storyboard_html_path).read_text(encoding="utf-8")
        assert "beat-timecode" in html_content
        total_beats = sum(len(s.action_beats) for s in bundle.bible.scenes)
        rendered_beats = len(re.findall(r'data-beat-index="(\d+)"', html_content))
        assert rendered_beats == total_beats

        for scene in bundle.bible.scenes:
            for beat in scene.action_beats:
                assert (beat.beat_title if hasattr(beat, "beat_title") else str(beat)) in html_content

        for preview_file in Path(__file__).parent.parent.glob("examples/*_2_0/storyboard_preview.html"):
            content = preview_file.read_text(encoding="utf-8")
            assert "alert(" not in content, f"alert( found in {preview_file}"

    def test_council_ux_designer_audits_transport_controls(self, tmp_path):
        from omni_director.agents.council import ProductCouncilOrchestrator
        pipeline = DirectorPipeline()
        bundle = pipeline.run(
            preset_name="ikea-asmr",
            output_dir=str(tmp_path),
            dry_run=True,
            render_video=False,
            run_council=True,
        )
        orchestrator = ProductCouncilOrchestrator()
        report = orchestrator.audit(bundle.bible, bundle=bundle)
        ux_review = report.persona_results["council-ux-designer"]
        assert ux_review.score == 25.0
        assert not any(f.category == "animatic_transport" for f in ux_review.findings)
        assert not any(f.category == "animatic_loop_control" for f in ux_review.findings)


# ==============================================================================
# 14. V2.1 Product Council Proposals Tests (AC-4 proposals)
# ==============================================================================
class TestV21CouncilProposals:
    """Verifies the 4 surgical improvements proposed by the autonomous Product Council."""

    def test_telemetry_artifact_checksums_and_verify_bundle(self, tmp_path):
        """FDE proposal: RuntimeTelemetry records sha256 checksums and verify_bundle_checksums detects tampering."""
        from omni_director.telemetry import verify_bundle_checksums
        pipeline = DirectorPipeline()
        bundle = pipeline.run(
            preset_name="ikea-asmr",
            output_dir=str(tmp_path),
            dry_run=True,
            render_video=False,
        )
        # Verify telemetry recorded artifact_checksums in manifest
        manifest_path = tmp_path / "telemetry.json"
        assert manifest_path.is_file()
        assert pipeline.telemetry.artifact_checksums
        assert "storyboard_preview.html" in pipeline.telemetry.artifact_checksums

        # Verify bundle integrity passes
        is_valid, errors = verify_bundle_checksums(tmp_path)
        assert is_valid is True, f"Expected clean bundle verification, got errors: {errors}"
        assert errors == []

        # Tamper with an artifact
        html_file = tmp_path / "storyboard_preview.html"
        html_file.write_text(html_file.read_text(encoding="utf-8") + "<!-- tampered -->", encoding="utf-8")

        # Verify bundle integrity detects mismatch
        is_valid_tampered, errors_tampered = verify_bundle_checksums(tmp_path)
        assert is_valid_tampered is False
        assert any("Checksum mismatch" in err for err in errors_tampered)

    def test_cli_verify_bundle_flag(self, tmp_path):
        """CLI flag --verify-bundle returns 0 on valid bundle and non-zero on tampered bundle."""
        from omni_director.cli import main
        pipeline = DirectorPipeline()
        pipeline.run(
            preset_name="ikea-asmr",
            output_dir=str(tmp_path),
            dry_run=True,
            render_video=False,
        )
        assert main(["--verify-bundle", str(tmp_path)]) == 0

        # Tamper
        (tmp_path / "production_bundle.json").write_text("{}", encoding="utf-8")
        assert main(["--verify-bundle", str(tmp_path)]) == 1

    def test_video_render_agent_blocked_by_failed_audit(self):
        """Agent Engineer proposal: OmniVideoRenderAgent blocks video rendering when prompt audit fails."""
        from omni_director.agents.agent import OmniVideoRenderAgent
        agent = OmniVideoRenderAgent()
        context = {
            "bible": IKEA_ASMR_BIBLE,
            "render_video": True,
            "audit_passed": False,
            "audit_results": [],
        }
        out_ctx = agent.run(context)
        assert out_ctx["video_render_status"] == "blocked_by_failed_audit"
        assert out_ctx["video_manifests"] == []
        assert out_ctx["rendered_videos"] == []

    def test_custom_bible_uses_domain_archetype_defaults(self):
        """Strategist proposal: synthesize_custom_bible incorporates DOMAIN_ARCHETYPES camera, lighting, foley defaults."""
        from omni_director.agents.agent import synthesize_custom_bible
        from omni_director.presets import DOMAIN_ARCHETYPES

        archetype = DOMAIN_ARCHETYPES["automotive_robotics"]
        bible = synthesize_custom_bible("Autonomous electric vehicle robotics pursuit across asphalt with high-torque motor")
        assert bible.domain_archetype == "automotive_robotics"
        assert bible.creative_regime == RegimeType.REGIME_2_KINETIC
        assert bible.camera_rig.rig_type == archetype["default_camera"]
        assert bible.environment.lighting_setup == archetype["default_lighting"]
        assert bible.sonic_blueprint.foley_cues == archetype["default_foley"]
        assert bible.color_palette == archetype["color_palette"]

    def test_html_compiler_beat_row_click_to_seek(self, tmp_path):
        """UX/UI Designer proposal: Animatic .beat-row has interactive click-to-seek, keyboard handling, and jumpToBeat."""
        pipeline = DirectorPipeline()
        bundle = pipeline.run(
            preset_name="ikea-asmr",
            output_dir=str(tmp_path),
            dry_run=True,
            render_video=False,
        )
        html_content = Path(bundle.storyboard_html_path).read_text(encoding="utf-8")

        # Verify interactive attributes on beat-row
        assert 'role="button"' in html_content
        assert 'tabindex="0"' in html_content
        assert 'onclick="jumpToBeat(' in html_content
        assert 'jumpToBeat(' in html_content
        assert 'cursor: pointer;' in html_content

    def test_verify_bundle_checksums_path_traversal_and_directory_guard(self, tmp_path):
        """Verifies verify_bundle_checksums guards against directory paths and path traversal."""
        import json
        from omni_director.telemetry import verify_bundle_checksums

        manifest_traversal = {
            "session_id": "test-session",
            "artifact_checksums": {
                "../../etc/hosts": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
                "/etc/passwd": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
                ".": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            },
        }
        (tmp_path / "telemetry.json").write_text(json.dumps(manifest_traversal), encoding="utf-8")
        is_valid, errors = verify_bundle_checksums(tmp_path)
        assert is_valid is False
        assert any("Path traversal" in err for err in errors)
        assert any("Missing or non-file artifact" in err or "Path traversal" in err for err in errors)

    def test_pipeline_sequential_runs_have_isolated_telemetry(self, tmp_path):
        """Verifies that sequential runs on the same DirectorPipeline instance have isolated telemetry."""
        pipeline = DirectorPipeline()
        dir1 = tmp_path / "run1"
        dir2 = tmp_path / "run2"

        bundle1 = pipeline.run(
            preset_name="ikea-asmr",
            output_dir=str(dir1),
            dry_run=True,
            run_council=True,
        )
        assert len(pipeline.telemetry.stage_timings) == 8
        session1 = pipeline.telemetry.session_id

        bundle2 = pipeline.run(
            preset_name="ikea-asmr",
            output_dir=str(dir2),
            dry_run=True,
            run_council=True,
        )
        assert len(pipeline.telemetry.stage_timings) == 8
        session2 = pipeline.telemetry.session_id
        assert session1 != session2

    def test_production_bundle_persists_telemetry_and_council_report(self, tmp_path):
        """Verifies that production_bundle.json on disk includes telemetry and council_report with valid checksum."""
        import json
        from omni_director.telemetry import verify_bundle_checksums

        pipeline = DirectorPipeline()
        bundle = pipeline.run(
            preset_name="ikea-asmr",
            output_dir=str(tmp_path),
            dry_run=True,
            run_council=True,
        )
        disk_bundle_path = tmp_path / "production_bundle.json"
        assert disk_bundle_path.is_file()
        disk_data = json.loads(disk_bundle_path.read_text(encoding="utf-8"))

        assert disk_data.get("telemetry") is not None
        assert disk_data["telemetry"]["session_id"] == pipeline.telemetry.session_id
        assert disk_data.get("council_report") is not None
        assert disk_data["council_report"]["overall_score"] >= 88.0

        is_valid, errors = verify_bundle_checksums(tmp_path)
        assert is_valid is True, f"Expected valid checksums, got: {errors}"
        assert errors == []

    def test_preset_builders_and_domain_archetypes(self):
        """Verifies preset builder functions and their domain_archetype assignments."""
        from omni_director.presets import (
            build_ikea_asmr_bible,
            build_sephora_pulse_bible,
            build_sephora_extension_40s_bible,
            build_kinetic_fabric_bible,
            build_sephora_london_pulse_bible,
        )

        b1 = build_ikea_asmr_bible()
        assert b1.domain_archetype == "architectural_sanctuary"

        b2 = build_sephora_pulse_bible()
        assert b2.domain_archetype == "luxury_fashion"

        b3 = build_sephora_extension_40s_bible()
        assert b3.domain_archetype == "luxury_fashion"

        b4 = build_kinetic_fabric_bible()
        assert b4.domain_archetype == "kinetic_action"

        b5 = build_sephora_london_pulse_bible()
        assert b5.domain_archetype == "luxury_fashion"


class TestV21CouncilIteration2:
    """Council Iteration 2 Test Suite:
    1. FDE active SHA-256 integrity verification during council review
    2. Agent Systems Engineer prompt healing history telemetry
    3. Agent Strategist 6-domain coverage in daily council showcases
    4. UX/UI Designer animatic loop toggle and copy prompt controls
    """

    def test_fde_council_detects_tampered_artifact_checksum(self, tmp_path):
        from omni_director.agents.agent import DirectorPipeline
        from omni_director.agents.council import ProductCouncilOrchestrator
        from omni_director.schemas import CouncilFindingSeverity

        pipeline = DirectorPipeline()
        bundle = pipeline.run(
            preset_name="ikea-asmr",
            output_dir=str(tmp_path),
            dry_run=True,
            render_video=False,
            run_council=True,
        )

        orchestrator = ProductCouncilOrchestrator()
        clean_report = orchestrator.audit(bundle, output_dir=tmp_path)
        fde_clean = next(r for r in clean_report.reviews if r.persona.value == "council-fde")
        integrity_clean_findings = [f for f in fde_clean.findings if f.category == "artifact_integrity"]
        assert len(integrity_clean_findings) == 0

        # Tamper with an artifact
        html_file = tmp_path / "storyboard_preview.html"
        assert html_file.exists()
        original_content = html_file.read_text(encoding="utf-8")
        html_file.write_text(original_content + "\n<!-- Tampered content by adversary -->\n", encoding="utf-8")

        # Re-audit with tampered artifact
        tampered_report = orchestrator.audit(bundle, output_dir=tmp_path)
        fde_tampered = next(r for r in tampered_report.reviews if r.persona.value == "council-fde")
        integrity_findings = [f for f in fde_tampered.findings if f.category == "artifact_integrity"]
        assert len(integrity_findings) >= 1
        assert any(f.severity == CouncilFindingSeverity.CRITICAL for f in integrity_findings)
        assert any("Checksum mismatch" in f.message for f in integrity_findings)
        assert fde_tampered.score < fde_clean.score

    def test_agent_engineer_prompt_healing_history_telemetry(self):
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt, heal_omni_scene_prompt
        from omni_director.schemas import RegimeType

        unhealed_prompt = (
            "### SCENE 1 - INITIATION\n"
            "Subject standing in room. A dynamic cut to wide angle.\n"
            "* Point 1: Slow camera pan across surface.\n"
            "* Point 2: Visual glance toward horizon.\n"
            "Reference tags: <image_1>, <image_2>, <image_3>, <image_4>."
        )

        initial_audit = audit_omni_scene_prompt(
            scene=unhealed_prompt,
            regime=RegimeType.REGIME_2_KINETIC,
        )
        assert initial_audit.score < 90

        healed_prompt, final_audit = heal_omni_scene_prompt(
            scene=unhealed_prompt,
            regime=RegimeType.REGIME_2_KINETIC,
            max_attempts=3,
        )

        assert "healing_history" in final_audit.details
        history = final_audit.details["healing_history"]
        assert "applied_patches" in history
        assert "attempts_executed" in history
        assert "initial_score" in history
        assert "final_score" in history
        assert "healed" in history

        assert isinstance(history["applied_patches"], list)
        assert len(history["applied_patches"]) > 0
        assert history["attempts_executed"] >= 1
        assert history["final_score"] >= history["initial_score"]
        assert history["healed"] is True

        # Test ScenePromptSpec structural field healing (short kinetic_contact_chain & empty action_beats)
        from omni_director.schemas import ScenePromptSpec
        spec = ScenePromptSpec(
            scene_index=1,
            scene_title="Kinetic Sprint",
            timestamp_range="00:00 - 00:08",
            regime=RegimeType.REGIME_2_KINETIC,
            kinetic_contact_chain="short",
            action_beats=[],
            omni_prose_prompt="Runner accelerates at natural 1.0x real-time speed with solid momentum and ground friction. Synchronized diegetic audio has heavy footsteps.",
        )
        healed_spec, spec_audit = heal_omni_scene_prompt(
            scene=spec,
            regime=RegimeType.REGIME_2_KINETIC,
        )
        spec_history = spec_audit.details.get("healing_history", {})
        assert "repaired_kinetic_contact_chain" in spec_history.get("applied_patches", [])
        assert "populated_action_beats" in spec_history.get("applied_patches", [])
        assert spec_history.get("healed") is True

    def test_strategist_all_six_domains_in_daily_council_showcases(self):
        from scripts.run_daily_council import CANONICAL_SHOWCASES
        from omni_director.presets import DOMAIN_ARCHETYPES, classify_brief_domain, get_preset_bible

        assert len(CANONICAL_SHOWCASES) == 10

        constitutional_domains = set(DOMAIN_ARCHETYPES.keys())
        assert len(constitutional_domains) == 6

        observed_domains = set()
        for item in CANONICAL_SHOWCASES:
            if item.get("preset"):
                bible = get_preset_bible(item["preset"])
                domain = getattr(bible, "domain_archetype", None)
                if not domain:
                    domain = classify_brief_domain(bible.logline)
            else:
                domain = classify_brief_domain(item["brief"])
            observed_domains.add(domain)

        assert observed_domains == constitutional_domains, (
            f"Missing domain coverage! Expected {constitutional_domains}, got {observed_domains}"
        )


class TestV21CouncilIteration3Improvements:
    """Validation suite for Council Iteration 3 enhancements across telemetry, doctor, schemas, tools, and presets."""

    def test_telemetry_safe_keys_preserves_musical_key_and_author(self):
        from omni_director.telemetry import _sanitize_value

        payload = {
            "key_signature": "D Minor",
            "musical_key": "F Minor",
            "author": "Creative Director Agent",
            "authenticity": "verified",
            "api_key": "AIzaSyD-SecretKey123456",
            "secret_token": "sk-test9876543210",
            "nested": {
                "keyframe": "shot_01.svg",
                "auth_token": "bearer xyz123",
            }
        }
        sanitized = _sanitize_value(payload)

        # Legitimate keys preserved
        assert sanitized["key_signature"] == "D Minor"
        assert sanitized["musical_key"] == "F Minor"
        assert sanitized["author"] == "Creative Director Agent"
        assert sanitized["authenticity"] == "verified"
        assert sanitized["nested"]["keyframe"] == "shot_01.svg"

        # Sensitive keys redacted
        assert sanitized["api_key"] == "[REDACTED]"
        assert sanitized["secret_token"] == "[REDACTED]"
        assert sanitized["nested"]["auth_token"] == "[REDACTED]"

    def test_scene_prompt_payload_alias_export(self):
        from omni_director import ScenePromptPayload, ScenePromptSpec
        from omni_director.schemas import ScenePromptPayload as SchemasPayload
        from omni_director.schemas import RegimeType

        assert ScenePromptPayload is ScenePromptSpec
        assert SchemasPayload is ScenePromptSpec

        spec = ScenePromptPayload(
            scene_index=1,
            scene_title="Alias Test Scene",
            timestamp_range="00:00 - 00:05",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=["Beat 1: Acceleration"],
            omni_prose_prompt="A dynamic high-speed camera tracking shot at 1.0x real-time speed.",
        )
        assert isinstance(spec, ScenePromptSpec)
        assert spec.scene_title == "Alias Test Scene"

    def test_heal_omni_scene_prompt_trims_kwargs_action_beats(self):
        from omni_director.tools.prompt_auditor import heal_omni_scene_prompt
        from omni_director.schemas import RegimeType

        raw_prompt = "Camera sweeps across the mountain ridge at 1.0x real-time speed with solid gravity."
        four_beats = ["Beat 1", "Beat 2", "Beat 3", "Beat 4"]

        result = heal_omni_scene_prompt(
            scene=raw_prompt,
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=four_beats,
        )

        assert result.audit.passed
        assert "trimmed_action_beats" in result.audit.details.get("healing_history", {}).get("applied_patches", [])
        assert len(result.audit.details.get("action_beats_count", 0)) if isinstance(result.audit.details.get("action_beats_count"), list) else result.audit.details.get("action_beats_count") <= 3

    def test_synthesize_custom_bible_storytelling_mode_and_bgm_archetypes(self):
        from omni_director.agents.agent import synthesize_custom_bible
        from omni_director.schemas import StorytellingMode, RegimeType

        # 1. Culinary brief should map to culinary_asmr archetype with 68 BPM and C Major
        culinary_bible = synthesize_custom_bible(
            "Slow motion macro pour of ceremonial matcha into hot foaming water with bamboo whisk",
            storytelling_mode=StorytellingMode.MODE_B_CONTINUOUS_CHAIN,
        )
        assert culinary_bible.storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        assert culinary_bible.master_bgm.tempo_bpm == 68
        assert culinary_bible.master_bgm.key_signature == "C Major"
        assert "ASMR" in culinary_bible.master_bgm.genre_style

        # 2. Automotive brief should map to automotive_robotics archetype with 130 BPM and F Minor
        auto_bible = synthesize_custom_bible(
            "Hypercar autonomous pursuit on night race track with telemetry and high-torque electric motor",
        )
        assert auto_bible.creative_regime == RegimeType.REGIME_2_KINETIC
        assert auto_bible.master_bgm.tempo_bpm == 130
        assert auto_bible.master_bgm.key_signature == "F Minor"

    def test_doctor_reports_warn_or_pass_for_core_dependencies(self):
        from omni_director.doctor import run_doctor, CheckStatus

        report = run_doctor()
        assert report.passed
        core_check = next(c for c in report.checks if c.name == "core_dependencies")
        assert core_check.status in (CheckStatus.PASS, CheckStatus.WARN)


class TestV21CouncilIteration4ProductCouncilImprovements:
    """Verifies council iteration 4 audit findings and product improvements."""

    def test_cli_bible_file_nonexistent_returns_exit_1(self, capsys):
        from omni_director.cli import main
        ret = main(["run", "--bible-file", "nonexistent_file_xyz.json"])
        assert ret == 1
        captured = capsys.readouterr()
        assert "does not exist" in captured.err or "does not exist" in captured.out

    def test_cli_verify_bundle_flag_order_disambiguation(self, tmp_path):
        from omni_director.cli import main
        ret = main(["verify-bundle", "--strict", str(tmp_path / "missing")])
        assert ret == 1

    def test_doctor_disk_space_check(self):
        from omni_director.doctor import run_doctor, CheckStatus
        report = run_doctor()
        disk_check = next((c for c in report.checks if c.name == "disk_space"), None)
        assert disk_check is not None
        assert disk_check.status in (CheckStatus.PASS, CheckStatus.WARN)

    def test_telemetry_mandatory_bundle_files_enforced(self, tmp_path):
        import json
        from omni_director.telemetry import verify_bundle_checksums
        manifest = tmp_path / "telemetry.json"
        manifest.write_text(json.dumps({"artifact_checksums": {"dummy.txt": "abc"}}), encoding="utf-8")
        is_valid, errors = verify_bundle_checksums(tmp_path)
        assert not is_valid
        assert any("Mandatory bundle file" in e for e in errors)

    def test_prompt_auditor_zero_image_reference_rejection_and_healing(self):
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt, heal_omni_scene_prompt
        from omni_director.schemas import RegimeType

        prompt_with_zero = "A camera pans across the horizon adhering to character <image_0> at 1.0x real-time speed."
        audit = audit_omni_scene_prompt(prompt_with_zero, regime=RegimeType.REGIME_2_KINETIC)
        assert not audit.passed
        assert any("Rule 5 Violation" in e for e in audit.errors)

        healed = heal_omni_scene_prompt(prompt_with_zero, regime=RegimeType.REGIME_2_KINETIC)
        assert "<image_1>" in healed.healed_prompt
        assert "<image_0>" not in healed.healed_prompt
        assert "capped_image_references" in healed.audit.details.get("healing_history", {}).get("applied_patches", [])

    def test_prompt_healing_sanitizes_negative_constraints(self):
        from omni_director.tools.prompt_auditor import heal_omni_scene_prompt
        from omni_director.schemas import RegimeType

        negative_prompt = "Camera pans across room with no blur and without camera shake at 1.0x real-time speed."
        healed = heal_omni_scene_prompt(negative_prompt, regime=RegimeType.REGIME_2_KINETIC)
        assert "no blur" not in healed.healed_prompt.lower()
        assert "without camera shake" not in healed.healed_prompt.lower()
        assert "sanitized_negative_constraints" in healed.audit.details.get("healing_history", {}).get("applied_patches", [])

    def test_bible_is_mode_b_continuous_property(self):
        from omni_director.presets import SEPHORA_EXTENSION_40S_BIBLE, IKEA_ASMR_BIBLE
        assert SEPHORA_EXTENSION_40S_BIBLE.is_mode_b_continuous is True
        assert IKEA_ASMR_BIBLE.is_mode_b_continuous is False

    def test_agent_model_validation_rejects_legacy_models(self):
        import pytest
        from omni_director.agents.agent import ScenePromptAgent, CreativeDirectorAgent

        with pytest.raises(ValueError, match="not in the approved 2026 model whitelist|deprecated"):
            ScenePromptAgent(scene_index=1, model_name="gemini-1.5-pro")

        with pytest.raises(ValueError, match="not in the approved 2026 model whitelist|deprecated"):
            CreativeDirectorAgent(model_name="gemini-1.0-ultra")

    def test_html_compiler_contrast_and_keyboard_nav(self, tmp_path):
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html

        bundle = ProductionBundle(
            bible=IKEA_ASMR_BIBLE,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )
        html_path = compile_storyboard_html(bundle, output_dir=tmp_path)
        content = Path(html_path).read_text(encoding="utf-8")

        assert "--text-dim: #7E88A4;" in content
        assert "⌨ [Space] Play" in content
        assert "[,/.] Frame" in content
        assert "Home/0" in content
        assert "renderFrame(currentFrame - 1)" in content
        assert "renderFrame(currentFrame + 1)" in content
        assert "renderFrame(0)" in content


class TestV21CouncilIteration5ProductCouncilExcellence:
    """Verifies Council Iteration 5 specialist findings, accessibility, and strategic rigor."""

    def test_doctor_dependency_version_check(self):
        from omni_director.doctor import run_doctor, CheckStatus
        report = run_doctor()
        pyd_check = next((c for c in report.checks if c.name == "pydantic_version"), None)
        assert pyd_check is not None
        assert pyd_check.status == CheckStatus.PASS
        assert pyd_check.details.get("major", 0) >= 2

    def test_verify_bundle_missing_telemetry_diagnostic(self, tmp_path):
        from omni_director.telemetry import verify_bundle_checksums
        empty_dir = tmp_path / "empty_bundle"
        empty_dir.mkdir(parents=True)
        is_valid, errors = verify_bundle_checksums(empty_dir)
        assert not is_valid
        assert any("manifest not found" in e for e in errors)

    def test_prompt_auditor_heals_extended_negative_phrases(self):
        from omni_director.tools.prompt_auditor import heal_omni_scene_prompt
        from omni_director.schemas import RegimeType

        raw_prompt = "Tracking shot with no jitter, without artifacts, and natural speed."
        healed = heal_omni_scene_prompt(raw_prompt, regime=RegimeType.REGIME_2_KINETIC)
        assert "no jitter" not in healed.healed_prompt.lower()
        assert "without artifacts" not in healed.healed_prompt.lower()
        assert "steady and stable motion" in healed.healed_prompt.lower()
        assert "pristine organic texture" in healed.healed_prompt.lower()
        assert "sanitized_negative_constraints" in healed.audit.details.get("healing_history", {}).get("applied_patches", [])

    def test_strategist_mode_b_continuous_narrative_continuity(self):
        from omni_director.agents.council import ProductCouncilOrchestrator
        from omni_director.presets import SEPHORA_EXTENSION_40S_BIBLE
        orchestrator = ProductCouncilOrchestrator()
        review = orchestrator._review_strategist(SEPHORA_EXTENSION_40S_BIBLE)
        assert review.score >= 24.0
        # Check that no narrative continuity defect was found for valid Mode B preset
        continuity_defects = [f for f in review.findings if f.category == "narrative_continuity"]
        assert len(continuity_defects) == 0

    def test_animatic_reduced_motion_and_aria_live_management(self, tmp_path):
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html

        bundle = ProductionBundle(
            bible=IKEA_ASMR_BIBLE,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )
        html_path = compile_storyboard_html(bundle, output_dir=tmp_path)
        content = Path(html_path).read_text(encoding="utf-8")

        # Reduced motion check
        assert "@media (prefers-reduced-motion: reduce)" in content
        # Dynamic ARIA-live management check
        assert "smpteEl.setAttribute('aria-live', 'off')" in content
        assert "smpteEl.setAttribute('aria-live', 'polite')" in content

    def test_all_six_domain_archetypes_sonic_and_visual_integrity(self):
        from omni_director.agents.agent import synthesize_custom_bible
        from omni_director.presets import DOMAIN_ARCHETYPES

        archetype_briefs = {
            "automotive_robotics": "Precision CNC robotics assembling carbon-fiber hypercar chassis on high-speed track",
            "culinary_asmr": "Macro 100mm optics tracking ceremonial matcha powder sifting into black ceramic bowl with steam",
            "luxury_fashion": "Haute couture silk velvet runway fashion campaign in brutalist travertine marble gallery",
            "kinetic_action": "High-speed parkour athletic sprint and acrobatic martial arts stunt sequence with dynamic movement and jumping across rooftops",
            "tech_hardware": "Cleanroom nanoscale silicon wafer positioning under laser etching beams in anodized aluminum cryo-chamber",
            "architectural_sanctuary": "Curved bamboo pavilions and cascading vertical gardens with photovoltaic glass domes in morning mist",
        }

        for domain, brief in archetype_briefs.items():
            bible = synthesize_custom_bible(brief)
            assert bible.domain_archetype == domain
            assert bible.master_bgm.tempo_bpm > 0
            assert len(bible.master_bgm.key_signature) > 0
            assert len(bible.master_bgm.instrumentation) > 0
            assert len(bible.scenes) >= 2
            for scene in bible.scenes:
                assert scene.craft_camera is not None
                assert scene.diegetic_sonic is not None

    def test_svg_vector_plates_all_aspect_ratios(self):
        from omni_director.tools.nano_banana import NanoBananaStoryboardEngine
        from omni_director.schemas import (
            AspectRatio,
            CraftCameraSpec,
            MasterProductionBible,
            RegimeType,
            ScenePromptSpec,
        )

        dummy_scene = ScenePromptSpec(
            scene_index=1,
            scene_title="Sanctuary Arrival",
            timestamp_range="00:00 - 00:08",
            regime=RegimeType.REGIME_1_ATMOSPHERIC,
            action_beats=["Beat 1: Establishing initial movement", "Beat 2: Kinetic culmination"],
            omni_prose_prompt="Wide shot of architectural sanctuary.",
            craft_camera=CraftCameraSpec(
                rig_type="35mm Prime",
                focal_length_mm=35,
                composition="Wide establishing",
                route="Static",
                action_anchor="Center",
                focus_axis="180-degree",
                tone_rig="Cinematic Prime",
            )
        )

        ratios = [
            (AspectRatio.RATIO_16_9, "viewBox=\"0 0 1920 1080\""),
            (AspectRatio.RATIO_9_16, "viewBox=\"0 0 1080 1920\""),
            (AspectRatio.RATIO_1_1, "viewBox=\"0 0 1080 1080\""),
            (AspectRatio.RATIO_2_39_1, "viewBox=\"0 0 2560 1071\""),
        ]

        from omni_director.presets import IKEA_ASMR_BIBLE
        engine = NanoBananaStoryboardEngine()
        for ratio, expected_viewbox in ratios:
            dummy_bible = IKEA_ASMR_BIBLE.model_copy(update={"aspect_ratio": ratio})
            svg = engine.render_scene_keyframe_svg(dummy_bible.scenes[0], dummy_bible, show_safe_guides=True)
            assert expected_viewbox in svg
            assert "safe-guide-action" in svg or 'stroke-dasharray="6,6"' in svg or 'stroke-dasharray="8 6"' in svg
            assert "safe-guide-title" in svg or 'stroke-dasharray="3,3"' in svg or 'stroke-dasharray="4 4"' in svg

    def test_telemetry_redacts_oauth_and_github_tokens(self):
        from omni_director.telemetry import _sanitize_value

        sample_data = {
            "oauth_token": "ya29.a0AfH6SMB_secret_oauth_token_payload",
            "gh_pat": "ghp_1234567890abcdefghijklmnopqrstuvwxyz",
            "fine_grained": "github_pat_11ABCDEF_very_secret_personal_token",
            "api_key": "AIzaSyD-dummy_google_api_key_for_testing",
            "musical_key": "C Major",
            "key_signature": "D Minor",
            "author": "Creative Director",
        }
        sanitized = _sanitize_value(sample_data)
        assert sanitized["oauth_token"] == "[REDACTED]"
        assert sanitized["gh_pat"] == "[REDACTED]"
        assert sanitized["fine_grained"] == "[REDACTED]"
        assert sanitized["api_key"] == "[REDACTED]"
        assert sanitized["musical_key"] == "C Major"
        assert sanitized["key_signature"] == "D Minor"
        assert sanitized["author"] == "Creative Director"

    def test_verify_bundle_detects_zero_byte_corrupted_files(self, tmp_path):
        import hashlib
        import json
        from omni_director.telemetry import verify_bundle_checksums

        bundle_dir = tmp_path / "corrupted_bundle"
        bundle_dir.mkdir(parents=True)
        corrupted_html = bundle_dir / "storyboard_preview.html"
        corrupted_html.touch()  # 0 bytes!

        bundle_json = bundle_dir / "production_bundle.json"
        bundle_json.write_text("{\"test\": 1}", encoding="utf-8")

        telemetry_file = bundle_dir / "telemetry.json"
        telemetry_payload = {
            "artifact_checksums": {
                "production_bundle.json": hashlib.sha256(bundle_json.read_bytes()).hexdigest(),
                "storyboard_preview.html": hashlib.sha256(b"").hexdigest(),
            }
        }
        telemetry_file.write_text(json.dumps(telemetry_payload), encoding="utf-8")

        is_valid, errors = verify_bundle_checksums(bundle_dir)
        assert not is_valid
        assert any("Zero-byte empty artifact" in e for e in errors)

    def test_prompt_healing_preserves_aperture_and_timestamps(self):
        """Verifies prompt self-healing replaces legacy model IDs without corrupting optical apertures or timestamps."""
        from omni_director.tools.prompt_auditor import heal_omni_scene_prompt

        raw_prompt = (
            "Shot on 35mm at f/3.1 aperture with soft bokeh. At 3.1s into the scene, "
            "reference model gemini-3.1-pro or gemini-3.1-flash should not appear. "
            "Do not rotate camera."
        )
        healed_text, result = heal_omni_scene_prompt(
            scene=raw_prompt,
            regime=RegimeType.REGIME_1_ATMOSPHERIC,
            scene_index=1,
            storytelling_mode=StorytellingMode.MODE_A_PARALLEL_CUT,
        )
        # Aperture and timestamps must be strictly preserved
        assert "f/3.1" in healed_text
        assert "3.1s" in healed_text
        # Legacy model IDs must be healed to 2026 standard
        assert "gemini-3.1" not in healed_text
        assert "gemini-4-argon" in healed_text
        # Negative constraint converted affirmatively
        assert "do not rotate" not in healed_text.lower()
        assert "maintain locked static framing" in healed_text.lower()

    def test_craft_camera_focal_length_bounds(self):
        """Verifies CraftCameraSpec enforces optical focal length limits between 10mm and 500mm."""
        # Valid focal lengths
        spec = CraftCameraSpec(
            rig_type="Tripod",
            focal_length_mm=24,
            composition="Centered",
            route="Static",
            action_anchor="Subject",
            focus_axis="180-degree",
            tone_rig="Anamorphic",
        )
        assert spec.focal_length_mm == 24

        spec_tele = CraftCameraSpec(
            rig_type="Technocrane",
            focal_length_mm=400,
            composition="Tight",
            route="Crane Up",
            action_anchor="Subject",
            focus_axis="Locked",
            tone_rig="Spherical",
        )
        assert spec_tele.focal_length_mm == 400

        # Below 10mm
        with pytest.raises(ValidationError):
            CraftCameraSpec(
                rig_type="Tripod",
                focal_length_mm=5,
                composition="Centered",
                route="Static",
                action_anchor="Subject",
                focus_axis="180-degree",
                tone_rig="Anamorphic",
            )

        # Above 500mm
        with pytest.raises(ValidationError):
            CraftCameraSpec(
                rig_type="Tripod",
                focal_length_mm=800,
                composition="Centered",
                route="Static",
                action_anchor="Subject",
                focus_axis="180-degree",
                tone_rig="Anamorphic",
            )

    def test_master_production_bible_mode_b_40s_ceiling(self):
        """Verifies MasterProductionBible enforces a 40-second ceiling on continuous oner Mode B scenes."""
        from omni_director.presets import SEPHORA_EXTENSION_40S_BIBLE

        # 40s Mode B scene is valid
        assert SEPHORA_EXTENSION_40S_BIBLE.storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        assert len(SEPHORA_EXTENSION_40S_BIBLE.scenes) == 4
        assert SEPHORA_EXTENSION_40S_BIBLE.total_runtime_seconds == 40
        assert SEPHORA_EXTENSION_40S_BIBLE.is_mode_b_continuous is True

        # A continuous Mode B scene with total_runtime_seconds > 40 must raise ValidationError
        with pytest.raises(ValidationError, match="40-second ceiling"):
            SEPHORA_EXTENSION_40S_BIBLE.model_validate(
                {**SEPHORA_EXTENSION_40S_BIBLE.model_dump(), "total_runtime_seconds": 45}
            )

    def test_custom_bible_domain_dna_characters_and_invariants(self):
        """Verifies synthesize_custom_bible loads domain-specific characters and invariants."""
        from omni_director.agents.agent import CreativeDirectorAgent

        agent = CreativeDirectorAgent(DirectorConfig())

        # Culinary ASMR domain
        culinary_bible = agent.synthesize_custom_bible(
            project_title="Artisan Truffle Symphony",
            creative_brief="Handcrafted artisanal chocolate truffle dusting and tempering",
            genre="culinary_asmr",
            aspect_ratio=AspectRatio.RATIO_1_1,
            total_runtime_sec=20,
        )
        assert len(culinary_bible.characters) > 0
        char_desc = (culinary_bible.characters[0].name + " " + culinary_bible.characters[0].wardrobe_polarity).lower()
        assert "chef" in char_desc or "apron" in char_desc or "artisan" in char_desc or "hero" in char_desc
        invariants_str = " ".join(culinary_bible.environment.positive_invariants).lower()
        assert "ceramic" in invariants_str or "hinoki" in invariants_str or "rigid" in invariants_str

        # Tech Hardware domain
        tech_bible = agent.synthesize_custom_bible(
            project_title="Neural Core Matrix",
            creative_brief="Quantum silicon chip assembly in cleanroom",
            genre="tech_hardware",
            aspect_ratio=AspectRatio.RATIO_16_9,
            total_runtime_sec=20,
        )
        assert len(tech_bible.characters) > 0
        tech_char = (tech_bible.characters[0].name + " " + tech_bible.characters[0].wardrobe_polarity).lower()
        assert "cleanroom" in tech_char or "bunny suit" in tech_char or "hero" in tech_char or "engineer" in tech_char
        tech_invariants_str = " ".join(tech_bible.environment.positive_invariants).lower()
        assert "cleanroom" in tech_invariants_str or "silicon" in tech_invariants_str or "rigid" in tech_invariants_str

    def test_doctor_model_whitelist_enforcement(self):
        """Verifies doctor preflight fails on unapproved model identifiers."""
        from omni_director.doctor import validate_model_identifier

        # Valid 2026 models
        assert validate_model_identifier("gemini-4-argon") is True
        assert validate_model_identifier("gemini-3.8-flash") is True
        assert validate_model_identifier("gemini-3-pro-image") is True
        assert validate_model_identifier("gemini-omni-1.1-flash-preview") is True

        # Unapproved / legacy models
        assert validate_model_identifier("gemini-3.1-pro") is False
        assert validate_model_identifier("gpt-4o") is False
        assert validate_model_identifier("claude-3-opus") is False


class TestV22ProductManagerFeatures:
    """Verifies v2.2.0 features recommended by the Senior Product Manager (council-product-manager):
    1. NLE Post-Production Exporter (CMX 3600 EDL, FCPXML v1.10, CSV Shot List, Call Sheet MD, CLI omni export)
    2. Dialogue Pacing Guardrail (2.5 WPS ceiling) & Subtitle Compiler (SRT/VTT + Animatic CC HUD)
    3. Multi-Cam Coverage & Conversational Iteration Engine (3-angle coverage + Turn 2-4 deltas + UI tabs)
    4. Senior Product Manager Persona & Daily Council Consultation
    """

    def test_nle_exporter_edl_fcpxml_csv_callsheet(self, tmp_path):
        import xml.etree.ElementTree as ET
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.tools.nle_export import (
            export_all_nle_artifacts,
            export_cmx3600_edl,
            export_fcpxml,
            export_production_callsheet_md,
            export_shot_list_csv,
        )

        # 1. CMX 3600 EDL
        edl_text = export_cmx3600_edl(IKEA_ASMR_BIBLE, fps=24)
        assert "TITLE:" in edl_text
        assert "FCM: NON-DROP FRAME" in edl_text
        assert "001  AX       V     C        00:00:00:00" in edl_text
        assert "* FROM CLIP NAME:" in edl_text

        # 2. FCPXML v1.10
        fcpxml_text = export_fcpxml(IKEA_ASMR_BIBLE, fps=24)
        root = ET.fromstring(fcpxml_text)
        assert root.tag == "fcpxml"
        assert root.attrib.get("version") == "1.10"
        spine_clips = list(root.iter("asset-clip"))
        assert len(spine_clips) == len(IKEA_ASMR_BIBLE.scenes)

        # 3. CSV Shot List
        csv_text = export_shot_list_csv(IKEA_ASMR_BIBLE)
        lines = [line for line in csv_text.strip().splitlines() if line.strip()]
        assert len(lines) == len(IKEA_ASMR_BIBLE.scenes) + 1
        assert "scene_index,timecode_start,timecode_end,rig_type,focal_length_mm,composition,action_beats,audio_cues" in lines[0]

        # 4. Call Sheet Markdown
        md_text = export_production_callsheet_md(IKEA_ASMR_BIBLE)
        assert "# Production Call Sheet:" in md_text
        assert "## 1. Visual Continuity & Lighting Setup" in md_text
        assert "## 3. Scene-by-Scene Shooting Schedule" in md_text

        # 5. Export All Bundle
        artifacts = export_all_nle_artifacts(IKEA_ASMR_BIBLE, tmp_path, fps=24)
        assert {"edl", "fcpxml", "csv", "call_sheet"}.issubset(set(artifacts.keys()))
        for path_str in artifacts.values():
            p = Path(path_str)
            assert p.is_file() and p.stat().st_size > 0

    def test_cli_export_subcommand_all_formats(self, tmp_path):
        from omni_director.cli import main

        ret = main(["export", "--preset", "sephora-pulse", "--format", "all", "-o", str(tmp_path)])
        assert ret == 0
        expected_files = [
            "timeline.edl",
            "sequence.fcpxml",
            "shot_list.csv",
            "call_sheet.md",
            "subtitles.srt",
            "subtitles.vtt",
        ]
        for fname in expected_files:
            fpath = tmp_path / fname
            assert fpath.is_file(), f"Missing exported artifact: {fname}"
            assert fpath.stat().st_size > 0

    def test_dialogue_pacing_guardrail_and_srt_vtt_subtitles(self):
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.tools.dialogue import (
            audit_dialogue_pacing,
            compile_subtitles_srt,
            compile_subtitles_vtt,
        )

        # Clean scene with concise dialogue passes <= 2.5 WPS
        concise_scene = ScenePromptSpec(
            scene_index=1,
            scene_title="Whisper Reveal",
            timestamp_range="00:00 - 00:08",
            regime=RegimeType.REGIME_1_ATMOSPHERIC,
            action_beats=["Beat 1: Slow reveal"],
            omni_prose_prompt="Observational camera captures the quiet room.",
            diegetic_sonic=DiegeticSonicSpec(
                foley_cues=["Soft linen rustle"],
                dialogue_lines=['Narrator: "Welcome home to stillness."'],
                room_acoustics="Warm damped studio",
            ),
        )
        passed_ok, wps_ok, warnings_ok = audit_dialogue_pacing(concise_scene)
        assert passed_ok is True
        assert wps_ok <= 2.5
        assert warnings_ok == []

        # Overloaded dialogue (> 20 words in 8s) triggers pacing violation
        overloaded_scene = concise_scene.model_copy(
            update={
                "diegetic_sonic": DiegeticSonicSpec(
                    foley_cues=["Footsteps"],
                    dialogue_lines=[
                        "Lead: This dialogue line contains far too many spoken words for an eight second cinematic window and will rush lip sync articulation significantly."
                    ],
                    room_acoustics="Hall",
                )
            }
        )
        passed_fail, wps_fail, warnings_fail = audit_dialogue_pacing(overloaded_scene)
        assert passed_fail is False
        assert wps_fail > 2.5
        assert len(warnings_fail) >= 1

        # SRT and WebVTT generation
        srt = compile_subtitles_srt(IKEA_ASMR_BIBLE)
        vtt = compile_subtitles_vtt(IKEA_ASMR_BIBLE)
        assert "00:00:00,000 -->" in srt
        assert "WEBVTT" in vtt
        assert "00:00:00.000 -->" in vtt

    def test_multicam_coverage_and_conversational_deltas(self):
        from omni_director.presets import IKEA_ASMR_BIBLE, KINETIC_FABRIC_BIBLE
        from omni_director.tools.coverage import (
            generate_scene_coverage,
            synthesize_conversational_deltas,
        )
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt

        for bible in (IKEA_ASMR_BIBLE, KINETIC_FABRIC_BIBLE):
            scene = bible.scenes[0]
            variants = generate_scene_coverage(scene, bible)
            assert len(variants) == 3
            assert list(variants.keys()) == ["master", "dynamic", "macro"]

            for v in variants.values():
                # Every coverage variant must pass the 7-Point Gemini Omni Prompting Standard
                variant_scene = scene.model_copy(
                    update={
                        "craft_camera": v.craft_camera,
                        "omni_prose_prompt": v.prompt_text,
                    }
                )
                audit = audit_omni_scene_prompt(
                    variant_scene,
                    regime=bible.creative_regime,
                    storytelling_mode=bible.storytelling_mode,
                )
                assert audit.passed is True, f"Coverage variant {v.coverage_type} failed audit: {audit.errors}"
                assert audit.score >= 90.0

            deltas = synthesize_conversational_deltas(scene, bible)
            assert len(deltas) == 3
            assert any("Turn 2" in d for d in deltas)
            assert any("Turn 3" in d for d in deltas)
            assert any("Turn 4" in d for d in deltas)

    def test_animatic_cc_hud_and_coverage_tabs(self, tmp_path):
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html

        bundle = ProductionBundle(
            bible=IKEA_ASMR_BIBLE,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )
        html_path = compile_storyboard_html(bundle, output_dir=tmp_path)
        content = Path(html_path).read_text(encoding="utf-8")

        # Closed Caption HUD & Toggle
        assert 'id="animatic-cc-hud"' in content
        assert 'id="btn-cc-animatic"' in content
        assert "function toggleCC()" in content
        assert "CC [C]" in content

        # Multi-Cam Coverage Selector Tabs
        assert 'class="coverage-selector"' in content
        assert "function selectCoverage(" in content
        assert "[A: Master 24mm]" in content
        assert "[B: Dynamic Hero]" in content
        assert "[C: Macro 100mm]" in content

    def test_senior_product_manager_persona_and_council_consultation(self):
        from omni_director import (
            ProductCouncilOrchestrator,
            ProductFeatureProposal,
            ProductManagerAgent,
            SENIOR_PM_PERSONA_PROMPT,
            __version__,
        )
        from omni_director.presets import IKEA_ASMR_BIBLE

        assert __version__ in ("2.2.0", "2.3.0", "2.4.0", "2.5.0", "2.6.0", "2.7.0", "2.8.0", "2.9.0", "2.10.0", "2.11.0", "2.12.0", "2.13.0", "2.14.0", "2.15.0", "2.16.0", "2.17.0", "2.18.0", "2.19.0", "2.20.0", "2.21.0", "2.22.0", "2.23.0", "2.24.0", "2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert "world-class senior product manager that recently joined this project from a top software company" in SENIOR_PM_PERSONA_PROMPT

        pm_agent = ProductManagerAgent()
        assert pm_agent.persona_prompt == SENIOR_PM_PERSONA_PROMPT
        proposals = pm_agent.inspect_product(IKEA_ASMR_BIBLE)
        assert len(proposals) >= 3
        assert all(isinstance(p, ProductFeatureProposal) for p in proposals)
        assert {p.feature_id for p in proposals} >= {"PM-FEAT-001", "PM-FEAT-002", "PM-FEAT-003"}

        orchestrator = ProductCouncilOrchestrator()
        report = orchestrator.audit(IKEA_ASMR_BIBLE)
        assert report.version in ("2.2.0", "2.3.0", "2.4.0", "2.5.0", "2.6.0", "2.7.0", "2.8.0", "2.9.0", "2.10.0", "2.11.0", "2.12.0", "2.13.0", "2.14.0", "2.15.0", "2.16.0", "2.17.0", "2.18.0", "2.19.0", "2.20.0", "2.21.0", "2.22.0", "2.23.0", "2.24.0", "2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert report.pm_persona_prompt == SENIOR_PM_PERSONA_PROMPT
        assert len(report.pm_recommendations) >= 3
        md = orchestrator.generate_markdown_report(report)
        assert "Senior Product Manager Roadmap & Feature Inspection" in md
        assert "PM-FEAT-001" in md


class TestV23SchemaAndPromptAuditor:
    """Verifies v2.3.0 schema models, shutter camera grammar, speed-ramp kinetic momentum auditing, and PM proposals."""

    def test_asc_cdl_and_color_look_spec_serialization(self):
        from omni_director.schemas import AscCdlSpec, ColorLookPreset, ColorLookSpec

        cdl = AscCdlSpec(slope=(1.05, 0.98, 0.95), offset=(-0.01, 0.0, 0.02), power=(1.0, 1.02, 1.05), saturation=1.1)
        spec = ColorLookSpec(
            look_preset=ColorLookPreset.KODAK_5219_VISION3,
            working_color_space="ACEScg",
            target_display="Rec.709",
            cdl=cdl,
            contrast_pivot=0.435,
            halation_bloom=0.15,
        )

        dumped = spec.model_dump()
        assert dumped["look_preset"] == "kodak_5219_vision3"
        assert dumped["cdl"]["saturation"] == 1.1
        json_str = spec.model_dump_json()
        assert "kodak_5219_vision3" in json_str

        # Test defaults
        default_look = ColorLookSpec()
        assert default_look.look_preset == ColorLookPreset.REC709_NEUTRAL
        assert default_look.cdl.slope == (1.0, 1.0, 1.0)
        assert default_look.cdl.saturation == 1.0

    def test_speed_ramp_curve_spec(self):
        from omni_director.schemas import SpeedRampCurveSpec, SpeedRampMode

        ramp = SpeedRampCurveSpec(
            mode=SpeedRampMode.PULSE_TIME_DILATION,
            base_fps=24.0,
            peak_capture_fps=120.0,
            shutter_angle_deg=90.0,
            curve_keyframe_points=[(0.0, 1.0), (0.4, 0.2), (0.7, 0.2), (1.0, 1.0)],
            motion_blur_character="crisp staccato action trail",
        )
        assert ramp.mode == SpeedRampMode.PULSE_TIME_DILATION
        assert ramp.peak_capture_fps == 120.0
        assert len(ramp.curve_keyframe_points) == 4

        # Bounds validation
        import pytest
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            SpeedRampCurveSpec(shutter_angle_deg=400.0)

    def test_audio_stem_mixer_spec_and_stem_types(self):
        from omni_director.schemas import AudioStemMixerSpec, StemChannelStrip, StemType

        mixer = AudioStemMixerSpec()
        assert len(mixer.channels) == 4
        assert StemType.DIALOGUE in mixer
        assert StemType.MUSIC in mixer
        assert mixer["dialogue"].target_lufs == -18.0
        assert mixer.master_lufs_target == -23.0

        # String dict input normalization
        custom_mixer = AudioStemMixerSpec(
            master_gain_db=-1.5,
            channels={
                "dialogue": StemChannelStrip(stem=StemType.DIALOGUE, label="Main Vocals", gain_db=-2.0),
                "foley": StemChannelStrip(stem=StemType.FOLEY, label="Foley SFX", gain_db=-6.0),
                "ambience": StemChannelStrip(stem=StemType.AMBIENCE, label="Room Tone", gain_db=-12.0),
                "music": StemChannelStrip(stem=StemType.MUSIC, label="Lyria Score", gain_db=-3.0),
            },
        )
        assert custom_mixer["dialogue"].label == "Main Vocals"
        assert custom_mixer.model_dump()["master_gain_db"] == -1.5

    def test_craft_camera_spec_shutter_angle_extension(self):
        from omni_director.schemas import CraftCameraSpec

        cam = CraftCameraSpec(
            rig_type="Steadicam",
            focal_length_mm=28,
            composition="Dynamic low-angle",
            route="Tracking forward",
            action_anchor="Subject torso",
            focus_axis="Continuous follow",
            tone_rig="Spherical Prime",
            shutter_angle_deg=90.0,
            shutter_timing_token="90° action staccato shutter",
        )
        assert cam.shutter_angle_deg == 90.0
        assert cam.shutter_timing_token == "90° action staccato shutter"

        # Default shutter values
        default_cam = CraftCameraSpec(
            rig_type="Tripod",
            focal_length_mm=50,
            composition="Center",
            route="Static",
            action_anchor="Face",
            focus_axis="Locked",
            tone_rig="Spherical",
        )
        assert default_cam.shutter_angle_deg == 180.0
        assert default_cam.shutter_timing_token is None

    def test_bible_and_scene_spec_v23_fields_integration(self):
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import (
            AudioStemMixerSpec,
            ColorLookPreset,
            ColorLookSpec,
            SpeedRampCurveSpec,
            SpeedRampMode,
        )

        bible = IKEA_ASMR_BIBLE.model_copy(
            update={
                "master_color_look": ColorLookSpec(look_preset=ColorLookPreset.FUJI_ETERNA_500T),
                "master_audio_mixer": AudioStemMixerSpec(),
            }
        )
        assert bible.master_color_look.look_preset == ColorLookPreset.FUJI_ETERNA_500T
        assert len(bible.master_audio_mixer.channels) == 4

        scene = bible.scenes[0].model_copy(
            update={
                "speed_ramp": SpeedRampCurveSpec(mode=SpeedRampMode.DECELERATION_IMPACT),
                "scene_color_look": ColorLookSpec(look_preset=ColorLookPreset.BLEACH_BYPASS_SILVER),
            }
        )
        assert scene.speed_ramp.mode == SpeedRampMode.DECELERATION_IMPACT
        assert scene.scene_color_look.look_preset == ColorLookPreset.BLEACH_BYPASS_SILVER

    def test_prompt_auditor_shutter_recognition_and_reward(self):
        from omni_director.schemas import RegimeType
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt

        prompt_with_shutter = (
            "A fluid Steadicam moves through the rain-swept courtyard at natural 1.0x real-time speed. "
            "Filmed with a 90° staccato shutter angle at 1/48s exposure timing, rendering crisp micro-droplet kinetic contact. "
            "Synchronized diegetic audio captures heavy rhythmic downpour."
        )
        audit = audit_omni_scene_prompt(prompt_with_shutter, regime=RegimeType.REGIME_2_KINETIC)
        assert audit.passed is True
        assert audit.details.get("shutter_angle_compliant") is True
        assert audit.details.get("shutter_angle_reward") == 5.0

    def test_prompt_auditor_speed_ramp_kinetic_momentum_check_and_healing(self):
        from omni_director.schemas import RegimeType, ScenePromptSpec, SpeedRampCurveSpec, SpeedRampMode
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt, heal_omni_scene_prompt

        # Scene with speed ramp but missing kinetic momentum descriptors
        scene = ScenePromptSpec(
            scene_index=1,
            scene_title="Impact Burst",
            timestamp_range="00:00 - 00:05",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=["Beat 1: Explosive burst"],
            omni_prose_prompt="Subject leaps into frame in slow motion with floating drift and disconnected weight.",
            speed_ramp=SpeedRampCurveSpec(mode=SpeedRampMode.DECELERATION_IMPACT, peak_capture_fps=120.0),
        )

        audit = audit_omni_scene_prompt(scene, regime=RegimeType.REGIME_2_KINETIC)
        assert any("kinetic momentum conservation" in e for e in audit.errors)

        healed_scene, healed_audit = heal_omni_scene_prompt(scene, regime=RegimeType.REGIME_2_KINETIC)
        assert "injected_speed_ramp_momentum" in healed_audit.details.get("healing_history", {}).get("applied_patches", [])
        assert healed_audit.passed is True

    def test_senior_pm_proposals_include_v23_roadmap_features(self):
        from omni_director.agents.council import ProductManagerAgent
        from omni_director.presets import IKEA_ASMR_BIBLE

        pm = ProductManagerAgent()
        proposals = pm.inspect_product(IKEA_ASMR_BIBLE)
        feature_ids = {p.feature_id for p in proposals}
        assert {"PM-FEAT-001", "PM-FEAT-002", "PM-FEAT-003", "PM-FEAT-004", "PM-FEAT-005", "PM-FEAT-006"} <= feature_ids

        p4 = next(p for p in proposals if p.feature_id == "PM-FEAT-004")
        assert p4.title == "ASC CDL Color Science, Cinematic Look Presets & SVG Filter Grading Engine"
        assert p4.priority == "P0"

        p5 = next(p for p in proposals if p.feature_id == "PM-FEAT-005")
        assert p5.title == "Dynamic Speed Ramping, Shutter Angle & Motion Timing Engine"
        assert p5.priority == "P0"

        p6 = next(p for p in proposals if p.feature_id == "PM-FEAT-006")
        assert p6.title == "Interactive Diegetic Stem Audio Mixer & Metering Console"
        assert p6.priority == "P0"


class TestV23ToolsAndExports:
    """Tests for PM-FEAT-004, PM-FEAT-005, and PM-FEAT-006 tool and export layers."""

    def test_color_grade_presets_and_cdl_xml(self, tmp_path):
        import xml.etree.ElementTree as ET
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ColorLookPreset
        from omni_director.tools.color_grade import (
            cdl_to_svg_matrix_filter,
            embed_cdl_in_edl,
            export_asc_cdl_file,
            export_asc_cdl_xml,
            get_preset_color_look,
        )

        # 1. Preset look verification for all 6 presets
        presets = [
            ColorLookPreset.REC709_NEUTRAL,
            ColorLookPreset.KODAK_5219_VISION3,
            ColorLookPreset.FUJI_ETERNA_500T,
            ColorLookPreset.BLEACH_BYPASS_SILVER,
            ColorLookPreset.TEAL_AND_ORANGE_BLOCKBUSTER,
            ColorLookPreset.MONOCHROME_PANATOMIC_X,
        ]
        for p in presets:
            look = get_preset_color_look(p)
            assert look.look_preset == p
            assert len(look.cdl.slope) == 3
            assert len(look.cdl.offset) == 3
            assert len(look.cdl.power) == 3
            assert 0.0 <= look.cdl.saturation <= 4.0

        # String lookup check
        look_str = get_preset_color_look("kodak_5219_vision3")
        assert look_str.look_preset == ColorLookPreset.KODAK_5219_VISION3

        # 2. ASC CDL XML export
        cdl_xml = export_asc_cdl_xml(IKEA_ASMR_BIBLE)
        root = ET.fromstring(cdl_xml)
        assert "ColorDecisionList" in root.tag
        decisions = list(root.iter("{urn:ASC:CDL:v1.01}ColorDecision")) or list(root.iter("ColorDecision"))
        assert len(decisions) >= 1

        # File export
        out_cdl = tmp_path / "test_grade.cdl"
        res_path = export_asc_cdl_file(IKEA_ASMR_BIBLE, out_cdl)
        assert res_path.is_file() and res_path.stat().st_size > 0

        # 3. EDL comment injection
        edl_mock = (
            "TITLE: TEST\nFCM: NON-DROP FRAME\n\n"
            "001  AX       V     C        00:00:00:00 00:00:08:00 00:00:00:00 00:00:08:00\n"
            "* FROM CLIP NAME: SCENE_01_PLATE.MP4\n"
        )
        embedded_edl = embed_cdl_in_edl(edl_mock, IKEA_ASMR_BIBLE)
        assert "*ASC_SOP" in embedded_edl
        assert "*ASC_SAT" in embedded_edl

        # 4. SVG matrix filter
        svg_filt = cdl_to_svg_matrix_filter(look_str.cdl, filter_id="custom-filter")
        assert '<filter id="custom-filter"' in svg_filt
        assert "<feColorMatrix" in svg_filt
        assert "<feComponentTransfer" in svg_filt

    def test_speed_ramp_curves_and_fcpxml_timemap(self):
        import xml.etree.ElementTree as ET
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import SpeedRampMode
        from omni_director.tools.speed_ramp import (
            export_fcpxml_timemap,
            format_craft_shutter_tokens,
            synthesize_speed_ramp_curve,
        )

        # 1. Synthesize curves across all modes
        modes = [
            SpeedRampMode.CONSTANT_REALTIME,
            SpeedRampMode.DECELERATION_IMPACT,
            SpeedRampMode.ACCELERATION_BURST,
            SpeedRampMode.SNAP_FREEZE_RESUME,
            SpeedRampMode.PULSE_TIME_DILATION,
        ]
        for m in modes:
            curve = synthesize_speed_ramp_curve(m, base_fps=24, peak_capture_fps=120, shutter_angle_deg=180.0)
            assert curve.mode == m
            assert len(curve.curve_keyframe_points) >= 2
            assert curve.curve_keyframe_points[0][0] == 0.0
            assert curve.curve_keyframe_points[-1][0] == 1.0

        # 2. Shutter token formatting
        token_180 = format_craft_shutter_tokens(180.0, base_fps=24)
        assert token_180 == "180° optical shutter at 1/48s exposure"
        token_90 = format_craft_shutter_tokens(90.0, base_fps=24)
        assert token_90 == "90° optical shutter at 1/96s exposure"

        # 3. FCPXML timemap export
        scene = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        scene.speed_ramp = synthesize_speed_ramp_curve(SpeedRampMode.DECELERATION_IMPACT)
        timemap_xml = export_fcpxml_timemap(scene, sequence_fps=24.0)
        timemap_root = ET.fromstring(timemap_xml.strip())
        assert timemap_root.tag == "timeMap"
        timepts = list(timemap_root.iter("timept"))
        assert len(timepts) >= 2

    def test_audio_mixer_stems_and_loudness(self, tmp_path):
        import json
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.tools.audio_mixer import (
            estimate_broadcast_loudness,
            export_audio_stems_file,
            export_audio_stems_manifest,
            synthesize_default_stem_mixer,
        )

        mixer = synthesize_default_stem_mixer(master_lufs_target=-23.0)
        assert len(mixer.channels) == 4
        assert "dialogue" in mixer.channels
        assert "music" in mixer.channels

        loudness = estimate_broadcast_loudness(mixer)
        assert "integrated_lufs" in loudness
        assert "true_peak_dbfs" in loudness
        assert loudness["integrated_lufs"] < 0.0

        # Export manifest dict
        manifest = export_audio_stems_manifest(IKEA_ASMR_BIBLE)
        assert manifest["project_title"] == IKEA_ASMR_BIBLE.project_title
        assert "stems" in manifest
        assert len(manifest["stems"]) == 4
        assert "fairlight_routing" in manifest
        assert "premiere_layout" in manifest

        # Export file
        out_file = tmp_path / "audio_stems_manifest.json"
        res_file = export_audio_stems_file(IKEA_ASMR_BIBLE, out_file)
        assert res_file.is_file()
        loaded = json.loads(res_file.read_text(encoding="utf-8"))
        assert loaded["project_title"] == IKEA_ASMR_BIBLE.project_title

    def test_nle_export_integration_with_cdl_and_speed_ramp(self, tmp_path):
        import xml.etree.ElementTree as ET
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ColorLookPreset, SpeedRampMode
        from omni_director.tools.color_grade import get_preset_color_look
        from omni_director.tools.nle_export import export_cmx3600_edl, export_fcpxml
        from omni_director.tools.speed_ramp import synthesize_speed_ramp_curve

        bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        bible.master_color_look = get_preset_color_look(ColorLookPreset.KODAK_5219_VISION3)
        bible.scenes[0].speed_ramp = synthesize_speed_ramp_curve(SpeedRampMode.DECELERATION_IMPACT)

        # 1. CMX 3600 EDL embeds CDL
        edl_text = export_cmx3600_edl(bible, fps=24)
        assert "*ASC_SOP" in edl_text
        assert "*ASC_SAT" in edl_text

        # 2. FCPXML embeds timeMap
        fcpxml_text = export_fcpxml(bible, fps=24)
        root = ET.fromstring(fcpxml_text)
        assert root.tag == "fcpxml"
        timemaps = list(root.iter("timeMap"))
        assert len(timemaps) >= 1

    def test_cli_export_cdl_and_stems(self, tmp_path):
        from omni_director.cli import main

        # 1. Export cdl only
        ret_cdl = main(["export", "--preset", "ikea-asmr", "--format", "cdl", "-o", str(tmp_path)])
        assert ret_cdl == 0
        assert (tmp_path / "production_grade.cdl").is_file()

        # 2. Export stems only
        ret_stems = main(["export", "--preset", "ikea-asmr", "--format", "stems", "-o", str(tmp_path)])
        assert ret_stems == 0
        assert (tmp_path / "audio_stems_manifest.json").is_file()


class TestV23DarkRoomCinemaAnimatic:
    """Verifies Council UX Designer v2.3.0 Dark-Room Cinema Animatic features."""

    def test_animatic_svg_cdl_filters_and_look_selector(self, tmp_path):
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.schemas import ProductionBundle, ColorLookPreset
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.tools.color_grade import get_preset_color_look

        bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        bible.master_color_look = get_preset_color_look(ColorLookPreset.KODAK_5219_VISION3)
        bundle = ProductionBundle(
            bible=bible,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )

        html_path = compile_storyboard_html(bundle, output_dir=tmp_path)
        content = Path(html_path).read_text(encoding="utf-8")

        # 1. All 6 SVG CDL Filter definitions present
        assert 'id="cdl-filter-rec709_neutral"' in content
        assert 'id="cdl-filter-kodak_5219_vision3"' in content
        assert 'id="cdl-filter-fuji_eterna_500t"' in content
        assert 'id="cdl-filter-bleach_bypass_silver"' in content
        assert 'id="cdl-filter-teal_and_orange_blockbuster"' in content
        assert 'id="cdl-filter-monochrome_panatomic_x"' in content

        # 2. Transport Look controls
        assert 'id="look-selector"' in content
        assert 'id="look-badge"' in content
        assert 'class="look-grading-controls"' in content

        # 3. Look Switching Logic & Hotkey [L]
        assert "function setLook(preset)" in content
        assert "function cycleLook()" in content
        assert "cycleLook()" in content

    def test_animatic_speed_ramp_badge_and_velocity_track(self, tmp_path):
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.schemas import ProductionBundle, SpeedRampMode
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.tools.speed_ramp import synthesize_speed_ramp_curve

        bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        bible.scenes[0].speed_ramp = synthesize_speed_ramp_curve(
            SpeedRampMode.DECELERATION_IMPACT,
            peak_capture_fps=120,
            shutter_angle_deg=180.0
        )
        bundle = ProductionBundle(
            bible=bible,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )

        html_path = compile_storyboard_html(bundle, output_dir=tmp_path)
        content = Path(html_path).read_text(encoding="utf-8")

        # 1. Velocity track bar inside scrubber track wrap
        assert 'class="velocity-track-container"' in content
        assert 'class="velocity-track-bar"' in content
        assert 'class="velocity-marker' in content
        assert '⚡ S1 120fps' in content

        # 2. Speed ramp badge in scene card header
        assert 'class="badge-speed-ramp"' in content
        assert "120fps Deceleration Impact" in content
        assert "180° Shutter" in content

    def test_animatic_dark_room_audio_mixer_console(self, tmp_path):
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.schemas import ProductionBundle
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.tools.audio_mixer import synthesize_default_stem_mixer

        bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        bible.master_audio_mixer = synthesize_default_stem_mixer()
        bundle = ProductionBundle(
            bible=bible,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )

        html_path = compile_storyboard_html(bundle, output_dir=tmp_path)
        content = Path(html_path).read_text(encoding="utf-8")

        # 1. Mixer Toggle Button in HUD Actions
        assert 'id="btn-toggle-mixer"' in content
        assert 'AUDIO [M]' in content

        # 2. Mixer Slide-out Drawer & Accessibility
        assert 'id="animatic-audio-mixer"' in content
        assert 'role="region"' in content
        assert 'aria-label="Audio Mixing Console"' in content

        # 3. 4 Channel Strips + Master Strip
        assert 'id="strip-dia"' in content
        assert 'id="strip-sfx"' in content
        assert 'id="strip-amb"' in content
        assert 'id="strip-mus"' in content
        assert 'id="strip-master"' in content

        # 4. Faders, Pans, Mutes, Solos, and LUFS readouts
        assert 'id="fader-dia"' in content
        assert 'id="pan-dia"' in content
        assert 'id="mute-dia"' in content
        assert 'id="solo-dia"' in content
        assert 'id="fader-master"' in content
        assert 'id="master-lufs-display"' in content
        assert 'id="val-master-lufs"' in content

        # 5. Dual LED VU meters
        assert 'id="vu-meter-left"' in content
        assert 'id="vu-meter-right"' in content

        # 6. Web Audio tone synthesis engine & hotkey [M]
        assert "function toggleMixer()" in content
        assert "function initWebAudio()" in content
        assert "function toggleAudioPreview()" in content
        assert "function drawVUMeter(canvas, levelDb)" in content
        assert "function startVUMeterLoop()" in content
        assert "function recalcBroadcastLoudness()" in content
        assert "toggleMixer()" in content


class TestCouncilStrategistCommercialDomainAlignment:
    """Verifies Council Strategist domain mapping across all 6 Commercial Domain Archetypes."""

    def test_six_domain_archetypes_return_expected_cdl_looks_and_speed_ramps(self):
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            get_domain_color_look,
            get_domain_speed_ramp,
            get_domain_audio_mixer,
        )
        from omni_director.schemas import ColorLookPreset, SpeedRampMode

        expected_mappings = {
            "automotive_robotics": (ColorLookPreset.BLEACH_BYPASS_SILVER, SpeedRampMode.SNAP_FREEZE_RESUME, 90.0),
            "culinary_asmr": (ColorLookPreset.KODAK_5219_VISION3, SpeedRampMode.DECELERATION_IMPACT, 180.0),
            "luxury_fashion": (ColorLookPreset.FUJI_ETERNA_500T, SpeedRampMode.PULSE_TIME_DILATION, 180.0),
            "kinetic_action": (ColorLookPreset.TEAL_AND_ORANGE_BLOCKBUSTER, SpeedRampMode.ACCELERATION_BURST, 180.0),
            "tech_hardware": (ColorLookPreset.REC709_NEUTRAL, SpeedRampMode.CONSTANT_REALTIME, 180.0),
            "architectural_sanctuary": (ColorLookPreset.REC709_NEUTRAL, SpeedRampMode.CONSTANT_REALTIME, 180.0),
        }

        for domain, (exp_look, exp_ramp, exp_shutter) in expected_mappings.items():
            assert domain in DOMAIN_ARCHETYPES
            arch_meta = DOMAIN_ARCHETYPES[domain]
            assert arch_meta["color_look_preset"] == exp_look
            assert arch_meta["speed_ramp_mode"] == exp_ramp
            assert arch_meta["default_shutter_angle"] == exp_shutter

            look = get_domain_color_look(domain)
            assert look.look_preset == exp_look

            ramp = get_domain_speed_ramp(domain)
            assert ramp.mode == exp_ramp
            assert ramp.shutter_angle_deg == exp_shutter

            mixer = get_domain_audio_mixer(domain)
            assert len(mixer.channels) == 4
            for ch_name in ["dialogue", "foley", "ambience", "music"]:
                assert ch_name in mixer.channels
                assert mixer.channels[ch_name].gain_db == arch_meta["default_stem_levels"][ch_name]["gain_db"]
                assert mixer.channels[ch_name].target_lufs == arch_meta["default_stem_levels"][ch_name]["target_lufs"]

    def test_golden_preset_bibles_have_aligned_domain_specs(self):
        from omni_director.presets import (
            IKEA_ASMR_BIBLE,
            SEPHORA_PULSE_BIBLE,
            SEPHORA_EXTENSION_40S_BIBLE,
            KINETIC_FABRIC_BIBLE,
        )
        from omni_director.schemas import ColorLookPreset, SpeedRampMode

        bibles = [
            (IKEA_ASMR_BIBLE, "architectural_sanctuary", ColorLookPreset.REC709_NEUTRAL, SpeedRampMode.CONSTANT_REALTIME),
            (SEPHORA_PULSE_BIBLE, "luxury_fashion", ColorLookPreset.FUJI_ETERNA_500T, SpeedRampMode.PULSE_TIME_DILATION),
            (SEPHORA_EXTENSION_40S_BIBLE, "luxury_fashion", ColorLookPreset.FUJI_ETERNA_500T, SpeedRampMode.PULSE_TIME_DILATION),
            (KINETIC_FABRIC_BIBLE, "kinetic_action", ColorLookPreset.TEAL_AND_ORANGE_BLOCKBUSTER, SpeedRampMode.ACCELERATION_BURST),
        ]

        for bible, exp_domain, exp_look, exp_ramp in bibles:
            assert bible.domain_archetype == exp_domain
            assert bible.master_color_look is not None
            assert bible.master_color_look.look_preset == exp_look
            assert bible.master_audio_mixer is not None
            for scene in bible.scenes:
                assert scene.speed_ramp is not None
                assert scene.speed_ramp.mode == exp_ramp
                assert scene.scene_color_look is not None
                assert scene.scene_color_look.look_preset == exp_look

    def test_council_strategist_review_awards_full_score_on_aligned_bibles(self):
        from omni_director.agents.council import ProductCouncilOrchestrator
        from omni_director.presets import IKEA_ASMR_BIBLE, SEPHORA_PULSE_BIBLE, KINETIC_FABRIC_BIBLE

        orchestrator = ProductCouncilOrchestrator()
        for bible in [IKEA_ASMR_BIBLE, SEPHORA_PULSE_BIBLE, KINETIC_FABRIC_BIBLE]:
            review = orchestrator._review_strategist(bible)
            assert review.score == 25.0
            assert review.max_score == 25.0
            assert not any(f.severity == "critical" for f in review.findings)
            finding_msgs = [f.message for f in review.findings]
            assert any("Deterministic ASC CDL look preset aligned" in m for m in finding_msgs)
            assert any("Calibrated 4-stem audio mixer verified" in m for m in finding_msgs)
            assert any("Kinetic speed ramp curves verified" in m for m in finding_msgs)

    def test_council_strategist_penalizes_missing_domain_alignment(self):
        from omni_director.agents.council import ProductCouncilOrchestrator
        from omni_director.presets import IKEA_ASMR_BIBLE

        unaligned_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        unaligned_bible.master_color_look = None
        unaligned_bible.master_audio_mixer = None
        for sc in unaligned_bible.scenes:
            sc.speed_ramp = None

        orchestrator = ProductCouncilOrchestrator()
        review = orchestrator._review_strategist(unaligned_bible)
        assert review.score < 25.0
        finding_msgs = [f.message for f in review.findings]
        assert any("Master color look spec missing" in m for m in finding_msgs)
        assert any("Master 4-stem audio mixer missing" in m for m in finding_msgs)
        assert any("lack kinetic speed ramp curves" in m for m in finding_msgs)

    def test_cli_export_cdl_and_stems_for_all_golden_presets(self, tmp_path):
        import json
        from omni_director.cli import main

        for preset_name in ["ikea-asmr", "sephora-pulse", "kinetic-fabric"]:
            target_dir = tmp_path / preset_name
            ret_cdl = main(["export", "--preset", preset_name, "--format", "cdl", "-o", str(target_dir)])
            assert ret_cdl == 0
            cdl_file = target_dir / "production_grade.cdl"
            assert cdl_file.is_file()
            assert "<ColorCorrection" in cdl_file.read_text(encoding="utf-8")

            ret_stems = main(["export", "--preset", preset_name, "--format", "stems", "-o", str(target_dir)])
            assert ret_stems == 0
            stems_file = target_dir / "audio_stems_manifest.json"
            assert stems_file.is_file()
            manifest = json.loads(stems_file.read_text(encoding="utf-8"))
            assert "stems" in manifest
            assert len(manifest["stems"]) == 4
            assert "fairlight_routing" in manifest

    def test_synthesized_custom_bible_domain_alignment_and_council_passing(self, tmp_path):
        from omni_director.agents.agent import synthesize_custom_bible
        from omni_director.agents.council import ProductCouncilOrchestrator
        from omni_director.schemas import ColorLookPreset, SpeedRampMode, ProductionBundle

        custom_brief = "Autonomous electric hypercar pursuit through neo-Tokyo streets with telemetry HUD and ceramic brake glow."
        bible = synthesize_custom_bible(custom_brief)
        assert bible.domain_archetype == "automotive_robotics"
        assert bible.master_color_look is not None
        assert bible.master_color_look.look_preset == ColorLookPreset.BLEACH_BYPASS_SILVER
        assert bible.scenes[0].speed_ramp.mode == SpeedRampMode.SNAP_FREEZE_RESUME

        bundle = ProductionBundle(
            bible=bible,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )
        orchestrator = ProductCouncilOrchestrator()
        report = orchestrator.audit(bundle, bible=bible, auto_heal=True, output_dir=tmp_path)
        assert report.passed is True
        assert report.overall_score >= 90.0
        assert report.critical_findings_count == 0
        assert report.persona_reviews["council-strategist"].score == 25.0


# ==============================================================================
# Optical Lens & Virtual Production Stage Suite (PM-FEAT-007 & PM-FEAT-008)
# ==============================================================================
class TestOpticalLensAndVirtualProduction:
    """Verifies PM-FEAT-007 (Optical Lens Suite) and PM-FEAT-008 (Virtual Production Stage)."""

    def test_optical_lens_schemas_and_fov_calculations(self):
        from omni_director.schemas import (
            AnamorphicSqueeze,
            OpticalLensSpec,
            SensorFormat,
        )
        from omni_director.tools.optical_lens import (
            calculate_hyperfocal_distance,
            calculate_sensor_fov,
            format_optical_prompt_token,
        )

        assert SensorFormat.SUPER_35 == "Super35 (24.89 x 18.66mm)"
        assert SensorFormat.FULL_FRAME == "Full Frame (36.00 x 24.00mm)"
        assert SensorFormat.ARRI_LF == "Large Format / ARRI LF (36.70 x 25.54mm)"
        assert SensorFormat.IMAX_70MM == "IMAX 15/70mm (70.41 x 52.63mm)"
        assert SensorFormat.VISTAVISION == "VistaVision (40.96 x 21.60mm)"
        assert AnamorphicSqueeze.ANAMORPHIC_2_0X == 2.0

        lens = OpticalLensSpec(
            sensor_format=SensorFormat.FULL_FRAME,
            focal_length_mm=35,
            aperture_t_stop=2.8,
            anamorphic_squeeze=1.0,
        )
        hfov, vfov = calculate_sensor_fov(lens.sensor_format, lens.focal_length_mm, lens.anamorphic_squeeze)
        assert hfov == 54.43
        assert vfov == 37.85

        hyperfocal = calculate_hyperfocal_distance(lens.focal_length_mm, lens.aperture_t_stop)
        assert hyperfocal == 14.58

        token = format_optical_prompt_token(lens)
        assert "Full Frame" in token
        assert "35mm T2.8" in token
        assert "spherical" in token

        # Test anamorphic 2.0x on Super35
        lens_ana = OpticalLensSpec(
            sensor_format="super35",
            focal_length_mm=50,
            aperture_t_stop=2.0,
            anamorphic_squeeze=2.0,
            lens_series="Kowa Anamorphic",
        )
        assert lens_ana.sensor_format == SensorFormat.SUPER_35
        h_ana, v_ana = calculate_sensor_fov(lens_ana.sensor_format, lens_ana.focal_length_mm, lens_ana.anamorphic_squeeze)
        assert h_ana > 50.0  # Wider field of view due to 2.0x horizontal squeeze
        token_ana = format_optical_prompt_token(lens_ana)
        assert "2.00x anamorphic squeeze" in token_ana

    def test_lens_metadata_csv_export(self, tmp_path):
        import csv
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.tools.optical_lens import export_lens_metadata_csv, export_lens_metadata_file

        csv_str = export_lens_metadata_csv(IKEA_ASMR_BIBLE)
        assert "scene_index,scene_title,sensor_format" in csv_str
        assert "ARRI Signature Prime" in csv_str

        out_path = tmp_path / "lens_test.csv"
        saved_p = export_lens_metadata_file(IKEA_ASMR_BIBLE, out_path)
        assert saved_p.is_file()

        reader = list(csv.DictReader(saved_p.read_text(encoding="utf-8").splitlines()))
        assert len(reader) == len(IKEA_ASMR_BIBLE.scenes)
        assert float(reader[0]["horizontal_fov_deg"]) > 0.0
        assert float(reader[0]["hyperfocal_distance_m"]) > 0.0

    def test_virtual_production_stage_schemas_and_synthesis(self, tmp_path):
        import json
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import VirtualProductionStageSpec
        from omni_director.tools.virtual_production import (
            export_dmx_patch_csv,
            export_ue_ndisplay_manifest,
            export_virtual_production_bundle,
            synthesize_default_vp_stage,
        )

        stage = synthesize_default_vp_stage("StageCraft Prime")
        assert isinstance(stage, VirtualProductionStageSpec)
        assert stage.stage_name == "StageCraft Prime"
        assert stage.led_wall.diameter_meters == 24.0
        assert len(stage.dmx_lighting_rig) == 4

        # nDisplay JSON manifest
        ndisplay_json = export_ue_ndisplay_manifest(stage)
        data = json.loads(ndisplay_json)
        assert "nDisplay" in data
        assert data["nDisplay"]["cluster"]["master_node"]["id"] == "Node_Primary_Controller"
        assert data["nDisplay"]["projection"]["geometry"]["native_resolution"] == "15360x2880"

        # DMX patch CSV
        dmx_csv = export_dmx_patch_csv(stage)
        assert "KEY_SKY_01" in dmx_csv
        assert "Arri SkyPanel S360-C" in dmx_csv

        # Bundle export
        bundle_out = export_virtual_production_bundle(IKEA_ASMR_BIBLE, tmp_path)
        assert "ndisplay" in bundle_out
        assert "dmx" in bundle_out
        assert "stage_spec" in bundle_out
        assert Path(bundle_out["ndisplay"]).is_file()
        assert Path(bundle_out["dmx"]).is_file()
        assert Path(bundle_out["stage_spec"]).is_file()

    def test_cli_export_lens_and_vp_formats(self, tmp_path):
        from omni_director.cli import main

        # Export lens format
        target_lens = tmp_path / "lens_export"
        ret_lens = main(["export", "--preset", "ikea-asmr", "--format", "lens", "-o", str(target_lens)])
        assert ret_lens == 0
        lens_file = target_lens / "lens_package.csv"
        assert lens_file.is_file()
        assert "horizontal_fov_deg" in lens_file.read_text(encoding="utf-8")

        # Export vp format
        target_vp = tmp_path / "vp_export"
        ret_vp = main(["export", "--preset", "ikea-asmr", "--format", "vp", "-o", str(target_vp)])
        assert ret_vp == 0
        assert (target_vp / "ndisplay_stage_manifest.json").is_file()
        assert (target_vp / "dmx_patch.csv").is_file()
        assert (target_vp / "vp_stage_spec.json").is_file()

        # Export all includes lens and vp
        target_all = tmp_path / "all_export"
        ret_all = main(["export", "--preset", "ikea-asmr", "--format", "all", "-o", str(target_all)])
        assert ret_all == 0
        assert (target_all / "lens_package.csv").is_file()
        assert (target_all / "ndisplay_stage_manifest.json").is_file()
        assert (target_all / "dmx_patch.csv").is_file()

    def test_senior_pm_proposals_include_v24_features(self):
        from omni_director.agents.council import ProductManagerAgent
        from omni_director.presets import IKEA_ASMR_BIBLE

        pm = ProductManagerAgent()
        proposals = pm.inspect_product(bible=IKEA_ASMR_BIBLE)
        p_ids = [p.feature_id for p in proposals]
        assert "PM-FEAT-007" in p_ids
        assert "PM-FEAT-008" in p_ids

        p7 = next(p for p in proposals if p.feature_id == "PM-FEAT-007")
        assert p7.priority == "P0"
        assert p7.status == "implemented"
        assert "Optical Lens" in p7.title

        p8 = next(p for p in proposals if p.feature_id == "PM-FEAT-008")
        assert p8.priority == "P0"
        assert p8.status == "implemented"
        assert "Virtual Production" in p8.title

    def test_domain_optical_lens_and_vp_presets(self):
        from omni_director.presets import (
            get_domain_optical_lens,
            get_domain_virtual_production,
            DOMAINS_6,
        )
        from omni_director.schemas import OpticalLensSpec, VirtualProductionStageSpec

        for domain in DOMAINS_6:
            lens = get_domain_optical_lens(domain)
            assert isinstance(lens, OpticalLensSpec)
            assert lens.focal_length_mm > 0
            assert lens.aperture_t_stop > 0
            assert lens.horizontal_fov_deg is not None
            assert lens.horizontal_fov_deg > 0

            vp = get_domain_virtual_production(domain)
            assert isinstance(vp, VirtualProductionStageSpec)
            assert vp.stage_name
            assert len(vp.dmx_fixtures) > 0

    def test_animatic_viewfinder_and_vp_stage_hud(self, tmp_path):
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html

        bundle = ProductionBundle(
            bible=IKEA_ASMR_BIBLE,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )
        html_path = compile_storyboard_html(bundle, tmp_path)
        assert html_path.is_file()
        content = html_path.read_text(encoding="utf-8")

        # Viewfinder elements
        assert 'id="btn-viewfinder-animatic"' in content
        assert 'id="animatic-viewfinder-overlay"' in content
        assert 'toggleViewfinder()' in content
        assert 'class="badge-lens"' in content
        assert 'class="viewfinder-overlay"' in content

        # Virtual Production Stage elements
        assert 'id="btn-vp-stage-animatic"' in content
        assert 'id="animatic-vp-stage-modal"' in content
        assert 'toggleVPStageModal()' in content
        assert 'class="badge-vp"' in content
        assert 'class="vp-schematic-svg"' in content

    def test_prompt_auditor_optical_and_vp_compliance(self):
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt, heal_omni_scene_prompt
        from omni_director.presets import IKEA_ASMR_BIBLE

        scene = IKEA_ASMR_BIBLE.scenes[0]
        res = audit_omni_scene_prompt(scene)
        assert res.score >= 90.0

        # Test prompt healing injects optical and VP tokens when missing
        test_scene = scene.model_copy(deep=True)
        test_scene.omni_prose_prompt = "A simple camera shot of wooden table with soft light."
        healed_scene, healed_res = heal_omni_scene_prompt(test_scene)
        assert "T" in healed_scene.omni_prose_prompt or "mm" in healed_scene.omni_prose_prompt
        assert healed_res.score >= 90.0

    def test_product_council_v24_audit_pass(self, tmp_path):
        from omni_director.agents.council import ProductCouncilOrchestrator
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html

        bundle = ProductionBundle(
            bible=IKEA_ASMR_BIBLE,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )
        compile_storyboard_html(bundle, tmp_path)

        council = ProductCouncilOrchestrator()
        report = council.convene_council(bible=IKEA_ASMR_BIBLE, bundle=bundle, output_dir=tmp_path)

        assert report.version in ("2.4.0", "2.5.0", "2.6.0", "2.7.0", "2.8.0", "2.9.0", "2.10.0", "2.11.0", "2.12.0", "2.13.0", "2.14.0", "2.15.0", "2.16.0", "2.17.0", "2.18.0", "2.19.0", "2.20.0", "2.21.0", "2.22.0", "2.23.0", "2.24.0", "2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert report.passed is True
        assert report.critical_findings_count == 0
        assert report.overall_score >= 90.0


class TestV25MotionControlAndStudioLightingAnimatic:
    """Verifies PM-FEAT-009 (MoCo Trajectory HUD) and PM-FEAT-010 (Studio Gaffer & Lighting HUD) in animatic HTML."""

    def test_animatic_moco_and_gaffer_hud_elements(self, tmp_path):
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html

        bundle = ProductionBundle(
            bible=IKEA_ASMR_BIBLE,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )
        html_path = compile_storyboard_html(bundle, tmp_path)
        assert html_path.is_file()
        content = html_path.read_text(encoding="utf-8")

        # 1. Transport Bar Buttons & Hotkey Remappings
        assert 'id="btn-moco-animatic"' in content
        assert '🤖 MoCo [K]' in content
        assert 'id="btn-gaffer-animatic"' in content
        assert '💡 Gaffer [G]' in content
        assert 'id="btn-loop-animatic"' in content
        assert '🔁 Loop [O]' in content

        # 2. Header Cheat Sheet includes remapped hotkeys
        assert '[O] Loop' in content
        assert '[K] MoCo' in content
        assert '[G] Gaffer' in content
        assert '[U] Guides' in content

        # 3. Motion Control Trajectory HUD (PM-FEAT-009)
        assert 'id="animatic-moco-hud"' in content
        assert 'role="dialog"' in content
        assert 'aria-modal="true"' in content
        assert 'MOTION CONTROL TRAJECTORY HUD' in content
        assert 'id="moco-val-x"' in content
        assert 'id="moco-val-y"' in content
        assert 'id="moco-val-z"' in content
        assert 'id="moco-val-roll"' in content
        assert 'id="moco-val-pitch"' in content
        assert 'id="moco-val-yaw"' in content
        assert 'id="moco-vel-val"' in content
        assert 'id="moco-vel-bar"' in content
        assert 'id="wp-btn-1"' in content
        assert 'id="wp-btn-2"' in content
        assert 'id="wp-btn-3"' in content
        assert 'id="moco-trajectory-svg"' in content
        assert 'id="moco-rig-indicator"' in content

        # 4. Studio Gaffer & Lighting HUD (PM-FEAT-010)
        assert 'id="animatic-gaffer-hud"' in content
        assert 'STUDIO GAFFER &amp; LIGHTING HUD' in content
        assert 'id="slider-key-light"' in content
        assert 'id="slider-fill-light"' in content
        assert 'id="slider-rim-light"' in content
        assert 'id="contrast-ratio-badge"' in content
        assert 'id="slider-kelvin-cct"' in content
        assert 'id="cct-color-swatch"' in content
        assert 'id="slider-haze-density"' in content
        assert 'id="badge-haze-status"' in content
        assert '3200K Tungsten' in content
        assert '5600K Daylight' in content

        # 5. JavaScript Controllers & Hooks
        assert 'function toggleMoCoHUD()' in content
        assert 'function selectMoCoWaypoint(' in content
        assert 'function updateMoCoFromTimeline(' in content
        assert 'function toggleGafferHUD()' in content
        assert 'function updateGafferLighting()' in content
        assert 'function updateKelvinCCT(' in content
        assert 'function setKelvinPreset(' in content
        assert 'function updateHazeDensity(' in content

        # 6. Keyboard events mapped
        assert "e.key === 'o' || e.key === 'O'" in content
        assert "e.key === 'k' || e.key === 'K'" in content
        assert "e.key === 'g' || e.key === 'G'" in content
        assert "e.key === 'u' || e.key === 'U'" in content

    def test_moco_rig_schemas_and_kinematics_math(self):
        from omni_director.schemas import MotionControlRigType, TrajectoryWaypoint6DOF, MocoRigSpec
        from omni_director.tools.moco_kinematics import (
            calculate_trajectory_distance,
            calculate_peak_velocity,
            calculate_mean_acceleration,
            interpolate_waypoints_6dof,
            format_moco_prompt_token,
            synthesize_default_moco_rig,
        )

        # 1. Enum & Schemas
        assert MotionControlRigType.BOLT_CINEBOT.value == "bolt_cinebot"
        assert MotionControlRigType.TECHNOCRANE.value == "technocrane"
        assert MotionControlRigType.CABLECAM.value == "cablecam"
        assert MotionControlRigType.STEADICAM.value == "steadicam"
        assert MotionControlRigType.DRONE_FPV.value == "drone_fpv"
        assert MotionControlRigType.RUSSIAN_ARM.value == "russian_arm"
        assert MotionControlRigType.MOTORIZED_DOLLY.value == "motorized_dolly"

        wp1 = TrajectoryWaypoint6DOF(timecode_sec=0.0, x_meters=0.0, y_meters=0.0, z_meters=1.0, roll_deg=0.0, pitch_deg=0.0, yaw_deg=0.0, velocity_mps=0.0)
        wp2 = TrajectoryWaypoint6DOF(timecode_sec=2.0, x_meters=3.0, y_meters=4.0, z_meters=1.0, roll_deg=5.0, pitch_deg=-10.0, yaw_deg=30.0, velocity_mps=2.5)
        wp3 = TrajectoryWaypoint6DOF(timecode_sec=4.0, x_meters=6.0, y_meters=8.0, z_meters=1.0, roll_deg=0.0, pitch_deg=0.0, yaw_deg=0.0, velocity_mps=0.0)

        rig = MocoRigSpec(
            rig_type=MotionControlRigType.BOLT_CINEBOT,
            payload_kg=18.5,
            track_length_meters=10.0,
            max_velocity_mps=5.0,
            waypoints=[wp1, wp2, wp3],
        )
        assert rig.payload_kg == 18.5
        assert len(rig.waypoints) == 3

        # 2. Kinematics Math
        dist = calculate_trajectory_distance(rig.waypoints)
        assert round(dist, 2) == 10.0

        peak_v = calculate_peak_velocity(rig.waypoints)
        assert peak_v == 2.5

        mean_acc = calculate_mean_acceleration(rig.waypoints)
        assert mean_acc > 0.0

        # 3. 6-DOF Waypoint Interpolation at 24Hz
        interpolated = interpolate_waypoints_6dof(rig.waypoints, sample_rate_hz=24.0)
        assert len(interpolated) >= 90
        assert interpolated[0].timecode_sec == 0.0
        assert round(interpolated[-1].timecode_sec, 2) == 4.0

        # 4. Prompt Token
        token = format_moco_prompt_token(rig)
        assert "bolt_cinebot" in token
        assert "10.0m" in token
        assert "5.0m/s" in token

        # 5. Default Rig Synthesis
        default_rig = synthesize_default_moco_rig()
        assert default_rig.rig_type == MotionControlRigType.BOLT_CINEBOT
        assert len(default_rig.waypoints) >= 3

    def test_lighting_rig_schemas_and_photometric_calculations(self):
        from omni_director.schemas import (
            LightingFixtureRole,
            DiffusionGrade,
            ParticulateHazeType,
            StudioLightFixtureSpec,
            AtmosphericHazeSpec,
            LightingRigSpec,
        )
        from omni_director.tools.lighting_rig import (
            calculate_key_to_fill_ratio,
            calculate_key_to_rim_ratio,
            calculate_total_lux,
            calculate_cct_deltas,
            calculate_lighting_photometrics,
            format_lighting_prompt_token,
            synthesize_default_lighting_rig,
        )

        # 1. Enums
        assert LightingFixtureRole.KEY_LIGHT.value == "key_light"
        assert DiffusionGrade.HALF_GRID.value == "half_grid"
        assert ParticulateHazeType.MINERAL_HAZE.value == "mineral_haze"

        # 2. Spec synthesis and photometrics
        rig = synthesize_default_lighting_rig()
        assert isinstance(rig, LightingRigSpec)
        assert len(rig.fixtures) >= 3

        k2f = calculate_key_to_fill_ratio(rig)
        assert k2f == 4.0

        k2r = calculate_key_to_rim_ratio(rig)
        assert k2r == 2.0

        total_lux = calculate_total_lux(rig)
        assert total_lux > 5000.0

        cct_deltas = calculate_cct_deltas(rig)
        assert "KEY_01" in cct_deltas
        assert cct_deltas["KEY_01"] == 0

        metrics = calculate_lighting_photometrics(rig)
        assert metrics["key_to_fill_ratio"] == 4.0
        assert metrics["fixture_count"] == len(rig.fixtures)

        token = format_lighting_prompt_token(rig)
        assert "4.0:1" in token
        assert "lux" in token.lower()

    def test_moco_track_exports_json_csv_fbx(self, tmp_path):
        import json
        from pathlib import Path
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.tools.moco_kinematics import (
            export_moco_track_json,
            export_moco_track_csv,
            export_moco_fbx_ascii,
            export_moco_bundle,
        )

        # JSON
        json_out = export_moco_track_json(IKEA_ASMR_BIBLE, tmp_path / "moco.json")
        assert (tmp_path / "moco.json").is_file()
        data = json.loads(json_out)
        assert "motion_control_rig" in data
        assert "waypoints" in data["motion_control_rig"]

        # CSV
        csv_out = export_moco_track_csv(IKEA_ASMR_BIBLE, tmp_path / "moco.csv")
        assert (tmp_path / "moco.csv").is_file()
        assert "x_meters" in csv_out
        assert "roll_deg" in csv_out

        # FBX ASCII
        fbx_out = export_moco_fbx_ascii(IKEA_ASMR_BIBLE, tmp_path / "moco.fbx")
        assert (tmp_path / "moco.fbx").is_file()
        assert "Model: \"Camera::MocoCamera\"" in fbx_out

        # Bundle
        bundle_out = export_moco_bundle(IKEA_ASMR_BIBLE, tmp_path / "moco_bundle")
        assert "json" in bundle_out
        assert "csv" in bundle_out
        assert "fbx" in bundle_out
        assert Path(bundle_out["json"]).is_file()
        assert Path(bundle_out["csv"]).is_file()
        assert Path(bundle_out["fbx"]).is_file()

    def test_lighting_plot_exports_json_csv(self, tmp_path):
        import json
        from pathlib import Path
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.tools.lighting_rig import (
            export_lighting_plot_json,
            export_gaffer_callsheet_csv,
            export_lighting_bundle,
        )

        # JSON
        json_out = export_lighting_plot_json(IKEA_ASMR_BIBLE, tmp_path / "lighting.json")
        assert (tmp_path / "lighting.json").is_file()
        data = json.loads(json_out)
        assert "lighting_rig" in data
        assert "fixtures" in data["lighting_rig"]

        # CSV
        csv_out = export_gaffer_callsheet_csv(IKEA_ASMR_BIBLE, tmp_path / "gaffer.csv")
        assert (tmp_path / "gaffer.csv").is_file()
        assert "fixture_id" in csv_out
        assert "cct_kelvin" in csv_out

        # Bundle
        bundle_out = export_lighting_bundle(IKEA_ASMR_BIBLE, tmp_path / "lighting_bundle")
        assert "json" in bundle_out
        assert "callsheet_csv" in bundle_out
        assert Path(bundle_out["json"]).is_file()
        assert Path(bundle_out["callsheet_csv"]).is_file()

    def test_cli_export_moco_and_lighting(self, tmp_path):
        from omni_director.cli import main

        # Export moco format
        target_moco = tmp_path / "moco_export"
        ret_moco = main(["export", "--preset", "ikea-asmr", "--format", "moco", "-o", str(target_moco)])
        assert ret_moco == 0
        assert (target_moco / "moco_camera_track.json").is_file()
        assert (target_moco / "moco_waypoints.csv").is_file()
        assert (target_moco / "moco_trajectory.fbx").is_file()

        # Export lighting format
        target_light = tmp_path / "lighting_export"
        ret_light = main(["export", "--preset", "ikea-asmr", "--format", "lighting", "-o", str(target_light)])
        assert ret_light == 0
        assert (target_light / "studio_lighting_plot.json").is_file()
        assert (target_light / "gaffer_call_sheet.csv").is_file()

        # Export all format includes moco and lighting
        target_all = tmp_path / "all_export_v25"
        ret_all = main(["export", "--preset", "ikea-asmr", "--format", "all", "-o", str(target_all)])
        assert ret_all == 0
        assert (target_all / "moco_camera_track.json").is_file()
        assert (target_all / "studio_lighting_plot.json").is_file()

    def test_senior_pm_proposals_include_v25_features(self):
        from omni_director.agents.council import ProductManagerAgent
        from omni_director.presets import IKEA_ASMR_BIBLE

        pm = ProductManagerAgent()
        proposals = pm.inspect_product(bible=IKEA_ASMR_BIBLE)
        p_ids = [p.feature_id for p in proposals]
        assert "PM-FEAT-009" in p_ids
        assert "PM-FEAT-010" in p_ids

        p9 = next(p for p in proposals if p.feature_id == "PM-FEAT-009")
        assert p9.priority == "P0"
        assert p9.status == "implemented"
        assert "Motion Control" in p9.title

        p10 = next(p for p in proposals if p.feature_id == "PM-FEAT-010")
        assert p10.priority == "P0"
        assert p10.status == "implemented"
        assert "Lighting Rig" in p10.title

    def test_domain_moco_and_lighting_presets(self):
        from omni_director.presets import (
            get_domain_moco_rig,
            get_domain_lighting_rig,
            DOMAINS_6,
        )
        from omni_director.schemas import MocoRigSpec, LightingRigSpec

        for domain in DOMAINS_6:
            moco = get_domain_moco_rig(domain)
            assert isinstance(moco, MocoRigSpec)
            assert len(moco.waypoints) > 0
            assert moco.track_length_meters > 0

            light = get_domain_lighting_rig(domain)
            assert isinstance(light, LightingRigSpec)
            assert len(light.fixtures) > 0
            assert light.key_to_fill_ratio > 0

    def test_prompt_auditor_moco_and_lighting_compliance(self):
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt, heal_omni_scene_prompt
        from omni_director.presets import IKEA_ASMR_BIBLE

        scene = IKEA_ASMR_BIBLE.scenes[0]
        res = audit_omni_scene_prompt(scene)
        assert res.score >= 90.0

        # Test prompt healing injects MoCo and lighting tokens when missing
        test_scene = scene.model_copy(deep=True)
        test_scene.omni_prose_prompt = "A simple camera shot of flat pack box on wood floor."
        healed_scene, healed_res = heal_omni_scene_prompt(test_scene)
        assert "motion control" in healed_scene.omni_prose_prompt.lower() or "moco" in healed_scene.omni_prose_prompt.lower()
        assert "lighting" in healed_scene.omni_prose_prompt.lower() or "contrast" in healed_scene.omni_prose_prompt.lower()
        assert healed_res.score >= 90.0

    def test_product_council_v25_audit_pass(self, tmp_path):
        from omni_director.agents.council import ProductCouncilOrchestrator
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html

        bundle = ProductionBundle(
            bible=IKEA_ASMR_BIBLE,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )
        compile_storyboard_html(bundle, tmp_path)

        council = ProductCouncilOrchestrator()
        report = council.convene_council(bible=IKEA_ASMR_BIBLE, bundle=bundle, output_dir=tmp_path)

        assert report.passed is True
        assert report.critical_findings_count == 0
        assert report.overall_score >= 90.0
        assert report.persona_reviews["council-agent-engineer"].score >= 24.0
        assert report.persona_reviews["council-strategist"].score == 25.0
        assert report.persona_reviews["council-ux-designer"].score == 25.0


class TestV25MotionControlAndStudioLightingSchemasAndPresets:
    """Verifies PM-FEAT-009 (MoCo Rig & Kinematics) and PM-FEAT-010 (Studio Lighting Rig) schemas, presets, tools, and council audits."""

    def test_moco_schema_contracts_and_validation(self):
        from omni_director.schemas import (
            MotionControlRigType,
            TrajectoryWaypoint6DOF,
            MocoRigSpec,
        )

        # Test Rig Types enum
        assert MotionControlRigType.BOLT_CINEBOT.value == "bolt_cinebot"
        assert MotionControlRigType.RUSSIAN_ARM.value == "russian_arm"
        assert MotionControlRigType.CABLECAM.value == "cablecam"
        assert MotionControlRigType.STEADICAM.value == "steadicam"
        assert MotionControlRigType.TECHNOCRANE.value == "technocrane"
        assert MotionControlRigType.DRONE_FPV.value == "drone_fpv"
        assert MotionControlRigType.MOTORIZED_DOLLY.value == "motorized_dolly"

        # Test TrajectoryWaypoint6DOF
        wp = TrajectoryWaypoint6DOF(
            timecode_sec=1.5,
            x_meters=1.2,
            y_meters=-0.8,
            z_meters=1.5,
            roll_deg=-2.0,
            pitch_deg=5.0,
            yaw_deg=45.0,
            velocity_mps=3.2,
        )
        assert wp.timecode_sec == 1.5
        assert wp.x_meters == 1.2
        assert wp.yaw_deg == 45.0

        # Test MocoRigSpec
        rig = MocoRigSpec(
            rig_type=MotionControlRigType.BOLT_CINEBOT,
            payload_kg=15.0,
            track_length_meters=6.0,
            max_velocity_mps=4.5,
            waypoints=[wp],
            locked_roll_stabilization=True,
            mechanical_backlash_mm=0.05,
        )
        assert rig.rig_type == MotionControlRigType.BOLT_CINEBOT
        assert len(rig.waypoints) == 1
        assert rig.mechanical_backlash_mm == 0.05

        # String rig_type alias parsing
        rig2 = MocoRigSpec(
            rig_type="russian_arm",
            waypoints=[wp],
        )
        assert rig2.rig_type == MotionControlRigType.RUSSIAN_ARM

    def test_lighting_schema_contracts_and_validation(self):
        from omni_director.schemas import (
            LightingFixtureRole,
            DiffusionGrade,
            ParticulateHazeType,
            StudioLightFixtureSpec,
            AtmosphericHazeSpec,
            LightingRigSpec,
        )

        # Test Enums
        assert LightingFixtureRole.KEY_LIGHT.value == "key_light"
        assert LightingFixtureRole.FILL_LIGHT.value == "fill_light"
        assert LightingFixtureRole.RIM_BACKLIGHT.value == "rim_backlight"
        assert DiffusionGrade.HALF_GRID.value == "half_grid"
        assert ParticulateHazeType.MINERAL_HAZE.value == "mineral_haze"

        # Test Fixture Spec
        fix = StudioLightFixtureSpec(
            fixture_id="KEY_01",
            role=LightingFixtureRole.KEY_LIGHT,
            fixture_type="ARRI SkyPanel S360-C",
            cct_kelvin=5600,
            lux_intensity=3500.0,
            beam_angle_deg=45.0,
            diffusion_grade=DiffusionGrade.HALF_GRID,
            distance_meters=3.5,
            dmx_channel=1,
        )
        assert fix.fixture_id == "KEY_01"
        assert fix.cct_kelvin == 5600
        assert fix.lux_intensity == 3500.0

        # Test Atmospheric Haze Spec
        haze = AtmosphericHazeSpec(
            haze_type=ParticulateHazeType.MINERAL_HAZE,
            particulate_density=0.15,
            scattering_coefficient=0.45,
            shaft_visibility=0.6,
        )
        assert haze.particulate_density == 0.15

        # Test Lighting Rig Spec
        rig = LightingRigSpec(
            fixtures=[fix],
            key_to_fill_ratio=4.0,
            key_to_rim_ratio=2.0,
            total_lux=3500.0,
            atmospheric_haze=haze,
        )
        assert len(rig.fixtures) == 1
        assert rig.key_to_fill_ratio == 4.0

    def test_domain_archetypes_moco_and_lighting_rig_calibration(self):
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            get_domain_moco_rig,
            get_domain_lighting_rig,
        )

        for domain in DOMAIN_ARCHETYPES.keys():
            moco = get_domain_moco_rig(domain)
            assert moco is not None
            assert len(moco.waypoints) >= 2
            assert moco.track_length_meters > 0.0
            assert moco.max_velocity_mps > 0.0

            lighting = get_domain_lighting_rig(domain)
            assert lighting is not None
            assert len(lighting.fixtures) >= 1
            assert lighting.total_lux > 0.0
            assert lighting.key_to_fill_ratio > 0.0

    def test_prompt_auditor_moco_and_lighting_compliance_and_healing(self):
        from omni_director.presets import get_domain_moco_rig, get_domain_lighting_rig
        from omni_director.schemas import RegimeType, ScenePromptSpec
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            heal_omni_scene_prompt,
        )

        raw_prompt = (
            "A high-speed vehicle powers through wet asphalt with kinetic momentum. "
            "Robotic MoCo camera move on russian_arm with 6-DOF precision waypoints. "
            "Calibrated studio lighting with Key:Fill 4.0:1 contrast ratio, 5600K CCT daylight balance, and subtle mineral haze. "
            "Diegetic audio captures roaring twin-turbo engine exhaust and tires splashing through wet gravel."
        )
        audit = audit_omni_scene_prompt(raw_prompt)
        assert audit.details.get("moco_rig_compliant") is True
        assert audit.details.get("lighting_rig_compliant") is True
        assert audit.score >= 90.0

        # Test self-healing injection
        base_prompt = "A sleek robotic arm assembles a titanium core in a dark room."
        scene = ScenePromptSpec(
            scene_index=1,
            scene_title="Assembly",
            timestamp_range="00:00 - 00:05",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=["Precision robot arm moves rapidly"],
            omni_prose_prompt=base_prompt,
            moco_rig=get_domain_moco_rig("automotive_robotics"),
            lighting_rig=get_domain_lighting_rig("automotive_robotics"),
        )
        healed_prompt = heal_omni_scene_prompt(base_prompt, scene)
        assert "russian_arm" in healed_prompt or "MoCo" in healed_prompt
        assert "Key:Fill" in healed_prompt or "lighting" in healed_prompt

    def test_moco_kinematics_math_and_exports(self, tmp_path):
        from omni_director.presets import IKEA_ASMR_BIBLE, get_domain_moco_rig
        from omni_director.tools.moco_kinematics import (
            calculate_trajectory_distance,
            calculate_peak_velocity,
            calculate_mean_acceleration,
            interpolate_waypoints_6dof,
            format_moco_prompt_token,
            export_moco_bundle,
        )

        moco = get_domain_moco_rig("kinetic_action")
        dist = calculate_trajectory_distance(moco)
        assert dist > 0.0

        peak_v = calculate_peak_velocity(moco)
        assert peak_v > 0.0

        mean_a = calculate_mean_acceleration(moco)
        assert mean_a >= 0.0

        interp = interpolate_waypoints_6dof(moco, sample_rate_hz=24.0)
        assert len(interp) >= len(moco.waypoints)

        token = format_moco_prompt_token(moco)
        assert "cablecam" in token.lower() or "moco" in token.lower()

        bundle_files = export_moco_bundle(IKEA_ASMR_BIBLE, tmp_path)
        assert "moco_json" in bundle_files
        assert "moco_csv" in bundle_files
        assert "moco_fbx" in bundle_files
        assert (tmp_path / "moco_track.json").is_file()
        assert (tmp_path / "moco_track.csv").is_file()
        assert (tmp_path / "moco_camera.fbx").is_file()

    def test_lighting_rig_photometrics_and_exports(self, tmp_path):
        from omni_director.presets import IKEA_ASMR_BIBLE, get_domain_lighting_rig
        from omni_director.tools.lighting_rig import (
            calculate_key_to_fill_ratio,
            calculate_key_to_rim_ratio,
            calculate_total_lux,
            calculate_lighting_photometrics,
            format_lighting_prompt_token,
            export_lighting_bundle,
        )

        rig = get_domain_lighting_rig("culinary_asmr")
        k2f = calculate_key_to_fill_ratio(rig)
        assert k2f > 0.0

        k2r = calculate_key_to_rim_ratio(rig)
        assert k2r > 0.0

        tot_lux = calculate_total_lux(rig)
        assert tot_lux > 0.0

        metrics = calculate_lighting_photometrics(rig)
        assert "key_to_fill_ratio" in metrics
        assert "total_lux" in metrics

        token = format_lighting_prompt_token(rig)
        assert "key:fill" in token.lower() or "lighting" in token.lower()

        bundle_files = export_lighting_bundle(IKEA_ASMR_BIBLE, tmp_path)
        assert "lighting_json" in bundle_files
        assert "gaffer_csv" in bundle_files
        assert (tmp_path / "lighting_plot.json").is_file()
        assert (tmp_path / "gaffer_callsheet.csv").is_file()


class TestV26DofAndLutSuite:
    """Rigorous tests for PM-FEAT-011 (DoF simulator) and PM-FEAT-012 (3D LUT color science)."""

    def test_cli_export_dof_and_lut_formats(self, tmp_path):
        from omni_director.cli import main

        out_dof = tmp_path / "dof_export"
        rc = main(["export", "--preset", "ikea-asmr", "--format", "dof", "-o", str(out_dof), "--json"])
        assert rc == 0
        assert (out_dof / "dof_chart.json").is_file()
        assert (out_dof / "focus_puller_cue_sheet.csv").is_file()

        out_lut = tmp_path / "lut_export"
        rc = main(["export", "--preset", "ikea-asmr", "--format", "lut", "-o", str(out_lut), "--json"])
        assert rc == 0
        assert (out_lut / "production_look.cube").is_file()
        assert (out_lut / "dit_cart_manifest.json").is_file()

    def test_cli_export_granular_dof_and_lut_flags(self, tmp_path):
        from omni_director.cli import main

        out_granular = tmp_path / "granular_export"
        rc = main([
            "export",
            "--preset", "ikea-asmr",
            "--dof-chart",
            "--cue-sheet",
            "--cube-lut",
            "--dit-manifest",
            "-o", str(out_granular),
            "--json",
        ])
        assert rc == 0
        assert (out_granular / "dof_chart.json").is_file()
        assert (out_granular / "focus_puller_cue_sheet.csv").is_file()
        assert (out_granular / "production_look.cube").is_file()
        assert (out_granular / "dit_cart_manifest.json").is_file()

    def test_telemetry_checksums_tracks_dof_and_lut_artifacts(self, tmp_path):
        from omni_director.cli import main
        from omni_director.telemetry import RuntimeTelemetry

        out_all = tmp_path / "all_export"
        rc = main(["export", "--preset", "ikea-asmr", "--format", "all", "-o", str(out_all), "--json"])
        assert rc == 0

        telemetry = RuntimeTelemetry()
        checksums = telemetry.compute_artifact_checksums(str(out_all))

        expected_artifacts = [
            "dof_chart.json",
            "focus_puller_cue_sheet.csv",
            "production_look.cube",
            "dit_cart_manifest.json",
        ]
        for artifact in expected_artifacts:
            assert artifact in checksums, f"Artifact {artifact} not found in checksum manifest: {list(checksums.keys())}"
            assert len(checksums[artifact]) == 64, f"Invalid SHA-256 for {artifact}"

    def test_fde_council_review_scores_25_on_v26_artifacts(self, tmp_path):
        from omni_director.agents.council import ProductCouncilOrchestrator
        from omni_director.cli import main
        from omni_director.presets import IKEA_ASMR_BIBLE

        out_dir = tmp_path / "bundle"
        rc = main(["export", "--preset", "ikea-asmr", "--format", "all", "-o", str(out_dir), "--json"])
        assert rc == 0

        council = ProductCouncilOrchestrator()
        review = council._review_fde(bible=IKEA_ASMR_BIBLE, bundle=None, output_dir=out_dir)
        criticals = [f for f in review.findings if f.severity == "critical"]

        assert review.score == 25.0
        assert len(criticals) == 0
        assert any("DoF" in f.message for f in review.findings)
        assert any("LUT" in f.message for f in review.findings)


class TestV26DomainDofAndLutSpecs:
    """Verifies PM-FEAT-011 (Domain Depth of Field) and PM-FEAT-012 (Domain 3D LUT Suite)."""

    def test_domain_dof_specs_all_six_archetypes(self):
        from omni_director.presets import get_domain_dof_spec
        from omni_director.schemas import DomainDofSpec

        # 1. culinary_asmr: Macro shallow focus (T1.4, 100mm, nonagonal iris, razor-thin DoF)
        culinary_dof = get_domain_dof_spec("culinary_asmr")
        assert isinstance(culinary_dof, DomainDofSpec)
        assert culinary_dof.focus_style == "Macro shallow focus"
        assert culinary_dof.aperture_t_stop == 1.4
        assert culinary_dof.focal_length_mm == 100
        assert "nonagonal" in culinary_dof.iris_geometry.lower()
        assert "razor-thin" in culinary_dof.depth_character.lower() or "shallow" in culinary_dof.depth_character.lower()

        # 2. luxury_fashion: Anamorphic shallow portraiture (T1.8, 85mm, 2x oval bokeh, rack-focus)
        fashion_dof = get_domain_dof_spec("luxury_fashion")
        assert isinstance(fashion_dof, DomainDofSpec)
        assert fashion_dof.focus_style == "Anamorphic shallow portraiture"
        assert fashion_dof.aperture_t_stop == 1.8
        assert fashion_dof.focal_length_mm == 85
        assert "oval" in fashion_dof.iris_geometry.lower()

        # 3. automotive_robotics: Dynamic deep focus (T5.6, 24mm, circular iris, hyperfocal tracking)
        auto_dof = get_domain_dof_spec("automotive_robotics")
        assert isinstance(auto_dof, DomainDofSpec)
        assert auto_dof.focus_style == "Dynamic deep focus"
        assert auto_dof.aperture_t_stop == 5.6
        assert auto_dof.focal_length_mm == 24
        assert "circular" in auto_dof.iris_geometry.lower()

        # 4. kinetic_action: Wide action depth (T4.0, 35mm, octagonal iris, fast focus pull)
        action_dof = get_domain_dof_spec("kinetic_action")
        assert isinstance(action_dof, DomainDofSpec)
        assert action_dof.focus_style == "Wide action depth"
        assert action_dof.aperture_t_stop == 4.0
        assert action_dof.focal_length_mm == 35
        assert "octagonal" in action_dof.iris_geometry.lower()

        # 5. tech_hardware: Cleanroom macro isolation (T2.0, 90mm, nonagonal iris, tight CoC)
        tech_dof = get_domain_dof_spec("tech_hardware")
        assert isinstance(tech_dof, DomainDofSpec)
        assert tech_dof.focus_style == "Cleanroom macro isolation"
        assert tech_dof.aperture_t_stop == 2.0
        assert tech_dof.focal_length_mm == 90
        assert "nonagonal" in tech_dof.iris_geometry.lower()

        # 6. architectural_sanctuary: Panoramic deep focus (T8.0, 18mm, circular iris, infinite far limit)
        arch_dof = get_domain_dof_spec("architectural_sanctuary")
        assert isinstance(arch_dof, DomainDofSpec)
        assert arch_dof.focus_style == "Panoramic deep focus"
        assert arch_dof.aperture_t_stop == 8.0
        assert arch_dof.focal_length_mm == 18
        assert "circular" in arch_dof.iris_geometry.lower()

    def test_domain_lut_specs_all_six_archetypes(self):
        from omni_director.presets import get_domain_lut_spec
        from omni_director.schemas import DomainLutSpec

        # 1. culinary_asmr: Warm Kodak 5219 Vision3 emulation 33x33 .cube
        culinary_lut = get_domain_lut_spec("culinary_asmr")
        assert isinstance(culinary_lut, DomainLutSpec)
        assert "kodak" in culinary_lut.film_emulation.lower() or "5219" in culinary_lut.film_emulation.lower()
        assert culinary_lut.grid_size == 33
        assert culinary_lut.cube_filename.endswith(".cube")

        # 2. luxury_fashion: Bleach Bypass Silver high-contrast 33x33 .cube
        fashion_lut = get_domain_lut_spec("luxury_fashion")
        assert isinstance(fashion_lut, DomainLutSpec)
        assert "bleach" in fashion_lut.film_emulation.lower()
        assert fashion_lut.grid_size == 33
        assert fashion_lut.cube_filename.endswith(".cube")

        # 3. automotive_robotics: Teal & Orange high-velocity metallic 33x33 .cube
        auto_lut = get_domain_lut_spec("automotive_robotics")
        assert isinstance(auto_lut, DomainLutSpec)
        assert "teal" in auto_lut.lut_name.lower() or "orange" in auto_lut.lut_name.lower()
        assert auto_lut.grid_size == 33
        assert auto_lut.cube_filename.endswith(".cube")

        # 4. kinetic_action: High-contrast Fuji Eterna dynamic 33x33 .cube
        action_lut = get_domain_lut_spec("kinetic_action")
        assert isinstance(action_lut, DomainLutSpec)
        assert "eterna" in action_lut.film_emulation.lower() or "fuji" in action_lut.film_emulation.lower()
        assert action_lut.grid_size == 33
        assert action_lut.cube_filename.endswith(".cube")

        # 5. tech_hardware: Neutral surgical Rec.709 cold precision 33x33 .cube
        tech_lut = get_domain_lut_spec("tech_hardware")
        assert isinstance(tech_lut, DomainLutSpec)
        assert "surgical" in tech_lut.film_emulation.lower() or "rec.709" in tech_lut.lut_name.lower() or "cold" in tech_lut.film_emulation.lower()
        assert tech_lut.grid_size == 33
        assert tech_lut.cube_filename.endswith(".cube")

        # 6. architectural_sanctuary: Verdant warm daylight organic 33x33 .cube
        arch_lut = get_domain_lut_spec("architectural_sanctuary")
        assert isinstance(arch_lut, DomainLutSpec)
        assert "daylight" in arch_lut.film_emulation.lower() or "organic" in arch_lut.film_emulation.lower() or "verdant" in arch_lut.film_emulation.lower()
        assert arch_lut.grid_size == 33
        assert arch_lut.cube_filename.endswith(".cube")

    def test_pm_features_registered_in_council(self):
        from omni_director.agents.council import ProductManagerAgent

        pm = ProductManagerAgent()
        proposals = pm.inspect_product()
        feat_ids = {p.feature_id: p for p in proposals}

        assert "PM-FEAT-011" in feat_ids
        p11 = feat_ids["PM-FEAT-011"]
        assert p11.status == "implemented"
        assert p11.priority == "P0"
        assert "depth of field" in p11.title.lower()

        assert "PM-FEAT-012" in feat_ids
        p12 = feat_ids["PM-FEAT-012"]
        assert p12.status == "implemented"
        assert p12.priority == "P0"
        assert "3d lut" in p12.title.lower()

    def test_strategist_review_evaluates_domain_dof_and_lut(self):
        from omni_director.agents.council import ProductCouncilOrchestrator
        from omni_director.presets import IKEA_ASMR_BIBLE

        orchestrator = ProductCouncilOrchestrator()
        result = orchestrator._review_strategist(IKEA_ASMR_BIBLE)

        assert result.score == 25.0
        categories = {f.category for f in result.findings}
        assert "domain_dof_calibration" in categories
        assert "domain_lut_calibration" in categories

    def test_roundtrip_serialization_with_domain_specs(self):
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import MasterProductionBible

        raw_dict = IKEA_ASMR_BIBLE.model_dump()
        restored = MasterProductionBible.model_validate(raw_dict)
        assert restored.project_title == IKEA_ASMR_BIBLE.project_title
        assert restored.master_dof_spec is not None
        assert restored.master_lut_spec is not None
        assert restored.master_dof_spec.focus_style == "Panoramic deep focus"
        assert restored.master_lut_spec.grid_size == 33


class TestV26UXAnimaticDofAndLutHUDs:
    """Verifies UX/UI Storyboard Designer deliverables for PM-FEAT-011 and PM-FEAT-012."""

    def test_storyboard_animatic_dof_and_lut_hud_elements(self, tmp_path):
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html

        bundle = ProductionBundle(
            bible=IKEA_ASMR_BIBLE,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )
        html_path = compile_storyboard_html(bundle, tmp_path)
        assert html_path.is_file()
        content = html_path.read_text(encoding="utf-8")

        # 1. Transport Bar Control Buttons & Shortcuts
        assert 'id="btn-dof-animatic"' in content
        assert 'Optical DoF HUD [F]' in content
        assert 'id="btn-dit-lut-animatic"' in content
        assert 'DIT 3D LUT Suite [L]' in content

        # 2. Header Cheat Sheet includes hotkeys
        assert '[F] DoF' in content
        assert '[L] 3D LUT' in content

        # 3. Optical Depth-of-Field HUD (PM-FEAT-011)
        assert 'id="animatic-dof-hud"' in content
        assert 'role="dialog"' in content
        assert 'aria-modal="true"' in content
        assert 'OPTICAL DEPTH OF FIELD (DOF) &amp; APERTURE HUD' in content
        assert 'id="dof-raytrace-svg"' in content
        assert 'id="slider-focal-length"' in content
        assert 'id="slider-t-stop"' in content
        assert 'id="slider-subject-distance"' in content
        assert 'id="slider-rack-focus"' in content
        assert 'id="bokeh-geometry-badge"' in content
        assert 'id="dof-cue-sheet-table"' in content
        assert 'id="dof-cue-sheet-body"' in content
        assert 'id="val-near-limit"' in content
        assert 'id="val-far-limit"' in content
        assert 'id="val-total-dof"' in content
        assert 'id="val-focus-plane"' in content
        assert 'id="val-hyperfocal"' in content

        # 4. DIT 3D LUT Color Science Suite HUD (PM-FEAT-012)
        assert 'id="animatic-dit-lut-hud"' in content
        assert 'DIT 3D LUT COLOR GRADING SUITE' in content
        assert 'id="lut-split-wipe"' in content
        assert 'id="lut-plate-raw"' in content
        assert 'id="lut-plate-graded"' in content
        assert 'id="lut-split-slider"' in content
        assert 'id="lut-divider-line"' in content
        assert 'id="btn-download-master-cube"' in content
        assert 'id="btn-download-scene-cube"' in content
        assert 'id="lut-metadata-badge"' in content
        assert 'id="color-continuity-status"' in content

        # 5. JavaScript Logic, Hotkeys & Toast System
        assert "function toggleDoFHUD()" in content
        assert "function toggleDitLutHUD()" in content
        assert "function calculateDoFLimits(" in content
        assert "function updateRackFocus(" in content
        assert "function updateLutSplitWipe(" in content
        assert "function generateCubeLUT(" in content
        assert "function downloadMasterCubeLUT()" in content
        assert "function downloadSceneCubeLUT()" in content
        assert "e.key === 'f' || e.key === 'F'" in content
        assert "e.key === 'l' || e.key === 'L'" in content
        assert "showToast(" in content

    def test_council_ux_designer_scores_25_with_dof_and_lut_huds(self, tmp_path):
        from omni_director.agents.council import ProductCouncilOrchestrator
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html

        bundle = ProductionBundle(
            bible=IKEA_ASMR_BIBLE,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )
        html_path = compile_storyboard_html(bundle, tmp_path)
        bundle.storyboard_html_path = str(html_path)

        council = ProductCouncilOrchestrator()
        ux_review = council._review_ux_designer(bible=IKEA_ASMR_BIBLE, bundle=bundle, output_dir=tmp_path)

        criticals = [f for f in ux_review.findings if f.severity.value == "critical"]
        assert len(criticals) == 0
        assert ux_review.score == 25.0

        findings_msgs = [f.message for f in ux_review.findings]
        assert any("Optical Depth-of-Field (DoF) interactive HUD verified" in msg for msg in findings_msgs)
        assert any("DIT 3D LUT Color Science & Film Emulation Suite HUD verified" in msg for msg in findings_msgs)

    def test_council_ux_designer_flags_missing_dof_and_lut_huds(self, tmp_path):
        from omni_director.agents.council import ProductCouncilOrchestrator
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ProductionBundle, CouncilFindingSeverity

        # Create minimal HTML missing the new DoF and LUT HUD controls
        fake_html = tmp_path / "storyboard_preview.html"
        fake_html.write_text(
            '<html><body>'
            '<button id="btn-play-animatic"></button>'
            '<div id="smpte-timecode"></div>'
            '<button id="btn-loop-animatic"></button>'
            '<button id="btn-viewfinder-animatic"></button>'
            '<div id="animatic-viewfinder-overlay"></div>'
            '<button id="btn-vp-stage-animatic"></button>'
            '<div id="animatic-vp-stage-modal"></div>'
            '<button id="btn-moco-animatic"></button>'
            '<div id="animatic-moco-hud"></div>'
            '<button id="btn-gaffer-animatic"></button>'
            '<div id="animatic-gaffer-hud"></div>'
            '<button id="btn-spatial-animatic"></button>'
            '<div id="animatic-spatial-hud"></div>'
            '<button id="btn-vfx-animatic"></button>'
            '<div id="animatic-vfx-hud"></div>'
            '<button id="btn-hdr-animatic"></button>'
            '<div id="animatic-hdr-hud"></div>'
            '<button id="btn-stripboard-animatic"></button>'
            '<div id="animatic-stripboard-hud"></div>'
            '<button id="btn-film-animatic"></button>'
            '<div id="animatic-film-hud"></div>'
            '<button id="btn-download-film-dctl"></button>'
            '<button id="btn-download-film-ale"></button>'
            '<button id="btn-slate-animatic"></button>'
            '<div id="animatic-slate-hud"></div>'
            '<button id="btn-download-mhl-xml"></button>'
            '<button id="btn-download-sound-ale"></button>'
            '<button id="btn-download-slate-csv"></button>'
            '<button id="btn-drone-animatic"></button>'
            '<div id="animatic-drone-hud"></div>'
            '<button id="btn-download-drone-kml"></button>'
            '<button id="btn-download-drone-gpx"></button>'
            '<button id="btn-download-drone-csv"></button>'
            '<button id="btn-aicp-animatic"></button>'
            '<div id="animatic-aicp-hud"></div>'
            '<button id="btn-download-aicp-csv"></button>'
            '<button id="btn-download-aicp-json"></button>'
            '<button id="btn-download-aicp-md"></button>'
            '<div role="tablist"></div>'
            '<div class="cinema-toast" id="cinema-toast"></div>'
            '<script>function jumpToBeat() {}</script>'
            '</body></html>',
            encoding="utf-8"
        )
        bundle = ProductionBundle(
            bible=IKEA_ASMR_BIBLE,
            storyboard_html_path=str(fake_html),
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )

        council = ProductCouncilOrchestrator()
        ux_review = council._review_ux_designer(bible=IKEA_ASMR_BIBLE, bundle=bundle, output_dir=tmp_path)

        dof_findings = [f for f in ux_review.findings if f.category == "animatic_dof_hud" and "lacks interactive" in f.message]
        lut_findings = [f for f in ux_review.findings if f.category == "animatic_dit_lut_hud" and "lacks interactive" in f.message]

        assert len(dof_findings) == 1
        assert dof_findings[0].severity in (CouncilFindingSeverity.LOW, CouncilFindingSeverity.INFO, CouncilFindingSeverity.WARNING)
        assert len(lut_findings) == 1
        assert lut_findings[0].severity in (CouncilFindingSeverity.LOW, CouncilFindingSeverity.INFO, CouncilFindingSeverity.WARNING)
        assert ux_review.score == 23.0  # 25.0 - 1.0 (dof) - 1.0 (lut)

    def test_depth_of_field_schema_and_physics_simulation(self, tmp_path):
        import json
        from omni_director.schemas import (
            ApertureIrisGeometry,
            DepthOfFieldSpec,
            OpticalAberrationProfile,
            RackFocusTransitionCurve,
            SensorFormat,
        )
        from omni_director.tools.dof_simulator import (
            calculate_dof_limits,
            calculate_hyperfocal_distance,
            export_dof_bundle,
            export_focus_puller_cue_sheet,
            export_optical_chart_json,
            format_dof_prompt_token,
            interpolate_rack_focus,
            resolve_circle_of_confusion,
            synthesize_default_dof_spec,
        )
        from omni_director.presets import IKEA_ASMR_BIBLE

        # Circle of Confusion
        assert resolve_circle_of_confusion(SensorFormat.FULL_FRAME) == 0.030
        assert resolve_circle_of_confusion(SensorFormat.SUPER_35) == 0.020
        assert resolve_circle_of_confusion(SensorFormat.IMAX_70MM) == 0.045

        # Hyperfocal and DoF limits
        H = calculate_hyperfocal_distance(50, 2.0, 0.030)
        assert H > 20.0 and H < 60.0
        near_l, far_l, total_d, hyper_m = calculate_dof_limits(50, 2.0, subject_distance_m=2.5)
        assert near_l > 0.0
        assert near_l < 2.5
        assert far_l > 2.5
        assert total_d > 0.0

        # Rack focus interpolation
        linear_val = interpolate_rack_focus(1.0, 5.0, 0.5, curve=RackFocusTransitionCurve.LINEAR)
        assert linear_val == 3.0
        cubic_val = interpolate_rack_focus(1.0, 5.0, 0.5, curve=RackFocusTransitionCurve.CUBIC_EASE_IN_OUT)
        assert cubic_val == 3.0

        # DepthOfFieldSpec synthesis
        dof_spec = synthesize_default_dof_spec(
            focal_length_mm=85,
            aperture_f_stop=1.4,
            focus_distance_m=2.0,
            iris_geometry=ApertureIrisGeometry.CIRCULAR_11_BLADE,
            rack_focus_enabled=True,
            rack_focus_start_m=1.2,
            rack_focus_target_m=3.8,
            rack_focus_curve=RackFocusTransitionCurve.CUBIC_EASE_IN_OUT,
        )
        assert dof_spec.focal_length_mm == 85
        assert dof_spec.aperture_f_stop == 1.4
        assert dof_spec.rack_focus_enabled is True
        token = format_dof_prompt_token(dof_spec)
        assert "rack focus from 1.2m to 3.8m" in token
        assert "T1.4" in token
        assert "85mm" in token

        # Static DoF token
        static_dof = synthesize_default_dof_spec(focal_length_mm=35, aperture_f_stop=2.8, focus_distance_m=3.0)
        static_token = format_dof_prompt_token(static_dof)
        assert "shallow focus" in static_token
        assert "3.0m" in static_token

        # Cue sheet CSV and optical chart JSON
        csv_str = export_focus_puller_cue_sheet(IKEA_ASMR_BIBLE)
        assert "scene_index" in csv_str
        assert "near_limit_m" in csv_str

        json_str = export_optical_chart_json(IKEA_ASMR_BIBLE)
        parsed = json.loads(json_str)
        assert "master_dof" in parsed
        assert "scenes" in parsed

        # Bundle export
        bundle_res = export_dof_bundle(IKEA_ASMR_BIBLE, tmp_path / "dof_out")
        assert (tmp_path / "dof_out" / "dof_chart.json").exists()
        assert (tmp_path / "dof_out" / "focus_puller_cue_sheet.csv").exists()

    def test_3d_lut_schema_and_cube_compilation(self, tmp_path):
        import json
        from omni_director.schemas import (
            AscCdlSpec,
            ColorGamutTransform,
            LutGridDimension,
            ThreeDimensionalLutSpec,
        )
        from omni_director.tools.dit_lut import (
            export_dit_bundle,
            export_dit_cart_manifest_json,
            export_master_cube_lut,
            export_scene_cube_lut,
            format_lut_prompt_token,
            generate_3d_cube_lut,
            generate_3d_lut_cube_data,
            synthesize_default_3d_lut,
            verify_color_continuity,
        )
        from omni_director.presets import IKEA_ASMR_BIBLE

        # ThreeDimensionalLutSpec validation
        lut_spec = synthesize_default_3d_lut(
            title="CINEMATIC_GOLDEN_HOUR",
            grid_dimension=LutGridDimension.GRID_17,
            gamut_transform=ColorGamutTransform.ACESCG_TO_REC709,
            cdl=AscCdlSpec(slope=(1.1, 1.0, 0.9), offset=(0.02, 0.0, -0.01), power=(0.95, 1.0, 1.05), saturation=1.15),
        )
        assert lut_spec.grid_dimension.cube_size == 17

        # Adobe .cube compilation
        cube_str = generate_3d_lut_cube_data(lut_spec=lut_spec)
        assert 'TITLE "CINEMATIC_GOLDEN_HOUR"' in cube_str
        assert "LUT_3D_SIZE 17" in cube_str
        assert "DOMAIN_MIN 0.0 0.0 0.0" in cube_str
        assert "DOMAIN_MAX 1.0 1.0 1.0" in cube_str

        # Token formatting
        lut_token = format_lut_prompt_token(lut_spec)
        assert "3D LUT 'CINEMATIC_GOLDEN_HOUR'" in lut_token
        assert "17x17x17" in lut_token
        assert "tetrahedral" in lut_token

        # Continuity audit
        continuity = verify_color_continuity(IKEA_ASMR_BIBLE)
        assert continuity.is_continuous is True
        assert continuity.scenes_evaluated >= 1

        # Manifest JSON
        manifest_json = export_dit_cart_manifest_json(IKEA_ASMR_BIBLE)
        manifest = json.loads(manifest_json)
        assert manifest["lut_title"] == "OMNI_DIRECTOR_MASTER_3DLUT"
        assert "continuity_audit" in manifest

        # Bundle export
        bundle_res = export_dit_bundle(IKEA_ASMR_BIBLE, tmp_path / "dit_out", cube_size=17)
        assert (tmp_path / "dit_out" / "production_look.cube").exists()
        assert (tmp_path / "dit_out" / "dit_cart_manifest.json").exists()

        # Scene cube export
        scene_cube_path = tmp_path / "scene_01.cube"
        export_scene_cube_lut(IKEA_ASMR_BIBLE.scenes[0], scene_cube_path, cube_size=17)
        assert scene_cube_path.exists()

    def test_prompt_auditor_dof_and_lut_compliance_and_healing(self):
        from omni_director.schemas import DepthOfFieldSpec, ThreeDimensionalLutSpec, RegimeType
        from omni_director.tools.dof_simulator import synthesize_default_dof_spec
        from omni_director.tools.dit_lut import synthesize_default_3d_lut
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt, heal_omni_scene_prompt

        dof = synthesize_default_dof_spec(focal_length_mm=50, aperture_f_stop=1.8, focus_distance_m=2.2)
        lut = synthesize_default_3d_lut(title="NEO_NOIR_3DLUT")

        raw_prompt = "Protagonist enters rainy alley. Steadicam tracking forward at 1.0x real-time speed. Diegetic foley of footsteps in puddles and distant foghorn."

        # Audit with specs attached as kwargs
        audit = audit_omni_scene_prompt(raw_prompt, regime=RegimeType.REGIME_2_KINETIC, dof_spec=dof, lut_spec=lut)
        assert audit.details.get("dof_spec_compliant") is True
        assert audit.details.get("lut_spec_compliant") is True

        # Healing injection
        healed = heal_omni_scene_prompt(raw_prompt, regime=RegimeType.REGIME_2_KINETIC, dof_spec=dof, lut_spec=lut)
        patches = healed.audit.details.get("healing_history", {}).get("applied_patches", [])
        assert "injected_dof_spec" in patches
        assert "injected_lut_spec" in patches
        assert "optical depth of field" in healed.healed_prompt.lower() or "focus" in healed.healed_prompt.lower()
        assert "3d lut" in healed.healed_prompt.lower()
        assert healed.score >= 90.0

    def test_craft_camera_and_color_look_spec_integration(self):
        from omni_director.schemas import (
            ColorLookSpec,
            CraftCameraSpec,
            MasterProductionBible,
            ScenePromptSpec,
        )
        from omni_director.tools.dof_simulator import synthesize_default_dof_spec
        from omni_director.tools.dit_lut import synthesize_default_3d_lut
        from omni_director.presets import IKEA_ASMR_BIBLE

        dof = synthesize_default_dof_spec(focal_length_mm=35, aperture_f_stop=2.0)
        lut = synthesize_default_3d_lut(title="IKEA_WARMTH_LUT")

        cam = CraftCameraSpec(
            rig_type="Tripod locked",
            focal_length_mm=35,
            composition="Rule of thirds center",
            route="Static framing",
            action_anchor="Table top",
            focus_axis="180-degree axis",
            tone_rig="Spherical prime",
            dof_spec=dof,
        )
        assert cam.dof_spec is not None
        assert cam.dof_spec.focal_length_mm == 35

        look = ColorLookSpec(lut_spec=lut)
        assert look.lut_spec is not None
        assert look.lut_spec.lut_title == "IKEA_WARMTH_LUT"

        # Bible alias synchronization test
        bible_dict = IKEA_ASMR_BIBLE.model_dump()
        bible_dict["dof_spec"] = dof.model_dump()
        bible_dict["lut_spec"] = lut.model_dump()
        bible = MasterProductionBible.model_validate(bible_dict)
        assert bible.master_dof_spec is not None
        assert bible.dof_spec is not None
        assert bible.master_lut_spec is not None
        assert bible.lut_spec is not None


class TestV27SpatialAudioAndVfxCompositingSuite:
    """Comprehensive test suite for v2.7.0 Spatial Audio and Multi-Pass VFX Compositing (PM-FEAT-013 & PM-FEAT-014)."""

    def test_spatial_audio_acoustic_formulas(self) -> None:
        """Validates Sabine RT60, Eyring RT60, early reflections, Ambisonics weights, and VBAP gains."""
        from omni_director.tools.spatial_audio import (
            calculate_sabine_rt60,
            calculate_eyring_rt60,
            calculate_early_reflection_delay_ms,
            calculate_ambisonic_b_format,
            calculate_vbap_gains_7_1_4,
            SpatialCoordinate3D,
            AcousticMaterialType,
            get_material_absorption,
        )

        # Sabine RT60 formula test: 0.161 * V / (S * alpha)
        # V = 1000 m3, S = 600 m2, alpha = 0.20 -> A = 120 -> RT60 = 0.161 * 1000 / 120 = 1.3417s
        sabine = calculate_sabine_rt60(1000.0, 600.0, 0.20)
        assert 1.30 <= sabine <= 1.40

        # Eyring RT60 test
        eyring = calculate_eyring_rt60(1000.0, 600.0, 0.20)
        assert eyring > 0.0
        assert eyring < sabine  # Eyring is always slightly shorter than Sabine for non-zero absorption

        # Early reflection delay (ms) for 10m3 room:
        delay_ms = calculate_early_reflection_delay_ms(10.0)
        assert 7.0 <= delay_ms <= 8.0

        # Ambisonic B-format weights
        # At azimuth=0, elevation=0: W=0.7071, X=1.0, Y=0.0, Z=0.0
        b_fmt = calculate_ambisonic_b_format(0.0, 0.0)
        assert b_fmt["W"] == 0.7071
        assert b_fmt["X"] == 1.0
        assert b_fmt["Y"] == 0.0
        assert b_fmt["Z"] == 0.0

        # VBAP 7.1.4 gains: source right in front (azimuth 0, elevation 0)
        coord = SpatialCoordinate3D(azimuth_deg=0.0, elevation_deg=0.0, distance_meters=2.0)
        gains = calculate_vbap_gains_7_1_4(coord)
        assert "C" in gains
        assert gains["C"] > 0.5  # Center channel should dominate for front-center source

        # Material absorption lookups
        assert get_material_absorption(AcousticMaterialType.STUDIO_ACOUSTIC_FOAM) >= 0.70
        assert get_material_absorption(AcousticMaterialType.MARBLE_GLASS) <= 0.05

    def test_spatial_audio_adm_and_exports(self, tmp_path: Path) -> None:
        """Validates Dolby Atmos ADM JSON, Ambisonics CSV, Web Audio JSON, and bundle exports."""
        from omni_director.tools.spatial_audio import (
            export_dolby_atmos_adm_manifest,
            export_ambisonic_panning_table,
            export_webaudio_spatial_config,
            export_spatial_audio_bundle,
            format_spatial_audio_prompt_token,
        )
        from omni_director.presets import get_domain_spatial_audio_spec

        spec = get_domain_spatial_audio_spec("kinetic_action")
        assert spec.bed_format.value == "ambisonic_hoa_3rd_order"
        assert len(spec.audio_objects) >= 2

        # ADM Manifest
        adm = export_dolby_atmos_adm_manifest(spec, project_title="Test Action")
        assert adm["admVersion"] == "ITU-R BS.2076-2"
        assert adm["soundfieldBedFormat"] == "ambisonic_hoa_3rd_order"
        assert len(adm["audioObjects"]) >= 2

        # Ambisonics CSV
        csv_text = export_ambisonic_panning_table(spec)
        assert "object_id,stem_type" in csv_text
        assert "W,X,Y,Z" in csv_text

        # Web Audio Config
        wa_cfg = export_webaudio_spatial_config(spec)
        assert wa_cfg["panningModel"] == "HRTF"

        # Prompt Token
        token = format_spatial_audio_prompt_token(spec)
        assert "[SPATIAL AUDIO:" in token
        assert "Ambisonic" in token

        # Bundle export
        bundle_files = export_spatial_audio_bundle(spec, tmp_path / "spatial_out")
        assert (tmp_path / "spatial_out" / "spatial_audio_adm.json").is_file()
        assert (tmp_path / "spatial_out" / "ambisonic_b_format.csv").is_file()
        assert (tmp_path / "spatial_out" / "webaudio_spatial_panner.json").is_file()

    def test_vfx_compositing_engine(self, tmp_path: Path) -> None:
        """Validates Murmur3 Cryptomatte hashing, OpenEXR channel manifests, and Nuke .nk script generation."""
        from omni_director.tools.vfx_compositor import (
            hash_identifier_32bit,
            generate_cryptomatte_manifest,
            synthesize_openexr_channel_manifest,
            generate_nuke_composite_script,
            format_vfx_compositing_prompt_token,
            export_vfx_bundle,
        )
        from omni_director.presets import get_domain_vfx_manifest

        # Hash algorithm consistency
        h1 = hash_identifier_32bit("hero_vehicle")
        h2 = hash_identifier_32bit("hero_vehicle")
        assert h1 == h2
        assert len(h1) == 10  # 32-bit hex string with 0x prefix
        assert h1.startswith("0x")

        manifest = get_domain_vfx_manifest("kinetic_action")
        assert len(manifest.render_passes) >= 7
        assert manifest.cryptomatte is not None

        # Cryptomatte manifest
        crypto = generate_cryptomatte_manifest(["character_hero", "prop_sword"], ["carbon_fiber", "gold_trim"])
        assert crypto.hash_algorithm == "MurmurHash3_32"
        assert "character_hero" in crypto.object_manifest

        # OpenEXR channels
        exr = synthesize_openexr_channel_manifest(manifest, project_title="VFX Master")
        assert exr["fileFormat"] == "OpenEXR v2.3 Multi-Layer"
        assert exr["colorSpace"] == "ACEScg"
        assert len(exr["channels"]) >= 7

        # Foundry Nuke script
        nk = generate_nuke_composite_script(manifest, project_title="VFX Master")
        assert "Nuke" in nk
        assert "Read_MultiPass_EXR" in nk
        assert "Write_Final_Comp" in nk
        assert "ACEScg" in nk

        # Prompt Token
        token = format_vfx_compositing_prompt_token(manifest)
        assert "[VFX COMPOSITING:" in token
        assert "ACEScg" in token

        # Bundle export
        bundle_files = export_vfx_bundle(manifest, tmp_path / "vfx_out")
        assert (tmp_path / "vfx_out" / "openexr_channels.json").is_file()
        assert (tmp_path / "vfx_out" / "cryptomatte_manifest.json").is_file()
        assert (tmp_path / "vfx_out" / "nuke_composite.nk").is_file()

    def test_domain_presets_spatial_and_vfx(self) -> None:
        """Ensures all 6 commercial domain archetypes are equipped with valid spatial audio and VFX manifests."""
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            get_domain_spatial_audio_spec,
            get_domain_vfx_manifest,
            get_preset_bible,
        )

        for archetype in DOMAIN_ARCHETYPES.keys():
            spatial = get_domain_spatial_audio_spec(archetype)
            assert spatial is not None
            assert spatial.bed_format is not None
            assert spatial.acoustic_room is not None
            assert len(spatial.audio_objects) >= 2

            vfx = get_domain_vfx_manifest(archetype)
            assert vfx is not None
            assert len(vfx.render_passes) >= 6
            assert vfx.cryptomatte is not None

            bible = get_preset_bible(archetype)
            assert bible.master_spatial_audio is not None
            assert bible.master_vfx_manifest is not None
            assert bible.scenes[0].spatial_audio is not None
            assert bible.scenes[0].vfx_compositing is not None

    def test_prompt_auditor_spatial_and_vfx_tokens(self) -> None:
        """Verifies PromptAuditor rewards spatial audio and VFX compositing tokens and self-healing convergence."""
        from omni_director.presets import get_preset_bible
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt, heal_omni_scene_prompt

        bible = get_preset_bible("kinetic_action")
        scene = bible.scenes[0]

        res = audit_omni_scene_prompt(scene, regime=bible.creative_regime, storytelling_mode=bible.storytelling_mode)
        assert res.score >= 90.0
        assert res.details.get("spatial_audio_compliant") is True
        assert res.details.get("vfx_compositing_compliant") is True

    def test_html_compiler_spatial_and_vfx_huds(self, tmp_path: Path) -> None:
        """Verifies compiled HTML5 animatic embeds spatial audio and VFX modal HUDs and keybindings."""
        from omni_director.presets import get_preset_bible
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.schemas import ProductionBundle

        bible = get_preset_bible("kinetic_action")
        bundle = ProductionBundle(
            bible=bible,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )
        html_file = compile_storyboard_html(bundle, tmp_path / "cinema_ui")
        assert html_file.is_file()
        content = html_file.read_text(encoding="utf-8")

        # Check DOM elements
        assert 'id="btn-spatial-animatic"' in content
        assert 'id="animatic-spatial-hud"' in content
        assert 'id="btn-vfx-animatic"' in content
        assert 'id="animatic-vfx-hud"' in content

        # Check JavaScript controllers
        assert "function toggleSpatialHUD()" in content
        assert "function downloadSpatialAdmJSON()" in content
        assert "function toggleVfxHUD()" in content
        assert "function downloadExrManifestJSON()" in content
        assert "function downloadNukeScript()" in content

        # Check keybindings
        assert "toggleSpatialHUD()" in content
        assert "toggleVfxHUD()" in content

    def test_product_council_v27_audit(self, tmp_path: Path) -> None:
        """Verifies ProductCouncilOrchestrator audits and passes a v2.7.0 production bundle with >= 90.0 score."""
        from omni_director.presets import get_preset_bible
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.nle_export import export_all_nle_artifacts
        from omni_director.agents.council import ProductCouncilOrchestrator, ProductManagerAgent
        from omni_director.schemas import ProductionBundle

        # PM inspection test
        pm = ProductManagerAgent()
        recs = pm.inspect_product()
        rec_ids = [r.feature_id for r in recs]
        assert "PM-FEAT-013" in rec_ids
        assert "PM-FEAT-014" in rec_ids

        # Build bundle
        bible = get_preset_bible("kinetic_action")
        bundle_dir = tmp_path / "bundle_v27"
        bundle_dir.mkdir(parents=True, exist_ok=True)

        bundle = ProductionBundle(
            bible=bible,
            storyboard_html_path=str(bundle_dir / "storyboard.html"),
            bundle_json_path=str(bundle_dir / "bundle.json"),
            visual_plates={},
            audit_reports=[],
        )
        compile_storyboard_html(bundle, bundle_dir)
        export_all_nle_artifacts(bible, bundle_dir)

        council = ProductCouncilOrchestrator()
        report = council.convene_council(bible=bible, bundle=bundle, output_dir=bundle_dir)

        assert report.passed is True
        assert report.overall_score >= 90.0
        assert report.critical_findings_count == 0


class TestV28HdrBroadcastColorScience:
    """Verifies PM-FEAT-015 (HDR10/HLG Broadcast Color Science, SMPTE ST 2084 PQ, Tone Mapping, Exporters)."""

    def test_smpte_st_2084_pq_eotf_and_inverse(self) -> None:
        """Verifies pure-Python SMPTE ST 2084 PQ EOTF and inverse EOTF math and roundtrips."""
        from omni_director.tools.hdr_signal import pq_eotf_to_nits, pq_inverse_eotf

        # Boundaries
        assert pq_eotf_to_nits(0.0) == 0.0
        assert abs(pq_eotf_to_nits(1.0) - 10000.0) < 0.01
        assert pq_inverse_eotf(0.0) == 0.0
        assert abs(pq_inverse_eotf(10000.0) - 1.0) < 1e-4

        # Roundtrips across standard HDR mastering ranges
        for nits in [18.0, 100.0, 400.0, 1000.0, 4000.0, 10000.0]:
            signal = pq_inverse_eotf(nits)
            assert 0.0 <= signal <= 1.0
            reconstructed = pq_eotf_to_nits(signal)
            assert abs(reconstructed - nits) < 0.1

    def test_arib_std_b67_hlg_oetf_and_eotf(self) -> None:
        """Verifies ARIB STD-B67 Hybrid Log-Gamma OETF and EOTF transforms."""
        from omni_director.tools.hdr_signal import hlg_oetf, hlg_eotf

        # Dark region (linear_val <= 1/12)
        sig_dark = hlg_oetf(0.05)
        assert 0.0 < sig_dark < 0.5
        nits_dark = hlg_eotf(sig_dark, peak_nits=1000.0)
        assert nits_dark > 0.0

        # Logarithmic shoulder region (linear_val > 1/12)
        sig_bright = hlg_oetf(0.5)
        assert 0.5 < sig_bright <= 1.0
        nits_bright = hlg_eotf(sig_bright, peak_nits=1000.0)
        assert nits_bright > nits_dark

    def test_hdr_tone_mapping_operators(self) -> None:
        """Verifies ACES spline, Reinhard extended, BT.2446 Method A, and Clip tone mapping."""
        from omni_director.schemas import ToneMappingOperator
        from omni_director.tools.hdr_signal import apply_tone_mapping

        input_nits = 4000.0
        max_display = 1000.0

        for op in [
            ToneMappingOperator.ACES_SPLINE,
            ToneMappingOperator.REINHARD_EXTENDED,
            ToneMappingOperator.BT_2446_METHOD_A,
            ToneMappingOperator.CLIP,
        ]:
            mapped = apply_tone_mapping(input_nits, max_display_nits=max_display, operator=op)
            assert 0.0 <= mapped <= max_display

    def test_hdr_exporters_and_bundle(self, tmp_path: Path) -> None:
        """Verifies HDR10 JSON, HLG XML, DaVinci Resolve RCM XML, and bundle exporters."""
        from omni_director.presets import get_preset_bible
        from omni_director.tools.hdr_signal import (
            export_hdr10_json,
            export_hlg_xml,
            export_resolve_hdr_xml,
            export_hdr_bundle,
            calculate_scene_max_cll,
            calculate_scene_max_fall,
            generate_scene_hdr_report,
        )

        bible = get_preset_bible("kinetic_action")
        cll = calculate_scene_max_cll(bible, 1)
        fall = calculate_scene_max_fall(bible, 1)
        assert cll > 0.0
        assert fall > 0.0

        report = generate_scene_hdr_report(bible, 1)
        assert report.scene_number == 1
        assert report.max_cll_nits == cll
        assert report.max_fall_nits == fall

        bundle = export_hdr_bundle(bible, tmp_path / "hdr_out")
        assert bundle["hdr10_json"].is_file()
        assert bundle["hlg_xml"].is_file()
        assert bundle["resolve_xml"].is_file()
        assert bundle["report_json"].is_file()

        hdr10_text = bundle["hdr10_json"].read_text(encoding="utf-8")
        assert "MasteringDisplayColorPrimaries" in hdr10_text
        assert "MaxCLL" in hdr10_text


class TestV28StripboardProductionScheduler:
    """Verifies PM-FEAT-016 (1st AD Script Breakdown, Stripboard, DOOD Matrix, Movie Magic XML, CSVs)."""

    def test_page_eighths_calculation(self) -> None:
        """Verifies calculation of Hollywood 1/8th page fractions from dialogue and action beats."""
        from omni_director.tools.stripboard_scheduler import calculate_page_eighths

        eighths_short = calculate_page_eighths(["Short action beat"], [])
        assert eighths_short >= 1

        eighths_long = calculate_page_eighths(
            [f"Action beat {i}" for i in range(10)],
            [f"Dialogue line {i}" for i in range(10)],
        )
        assert eighths_long > eighths_short

    def test_extract_script_breakdown_sheet(self) -> None:
        """Verifies automated extraction of 12 breakdown categories from scene specifications."""
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import BreakdownCategory
        from omni_director.tools.stripboard_scheduler import extract_script_breakdown_sheet

        bible = get_preset_bible("kinetic_action")
        scene = bible.scenes[0]
        sheet = extract_script_breakdown_sheet(scene, 1)

        assert sheet.scene_number == 1
        assert sheet.page_eighths >= 1
        assert BreakdownCategory.CAST_MEMBERS in sheet.category_elements
        assert BreakdownCategory.PROPS in sheet.category_elements
        assert BreakdownCategory.OPTICAL_VFX in sheet.category_elements

    def test_stripboard_color_coding_and_day_types(self) -> None:
        """Verifies industry stripboard color coding rules."""
        from omni_director.schemas import ProductionDayType, StripboardColorCode
        from omni_director.tools.stripboard_scheduler import (
            determine_production_day_type,
            determine_strip_color_code,
        )

        assert determine_production_day_type("DAY", "EXT") == ProductionDayType.EXT_DAY
        assert determine_production_day_type("NIGHT", "EXT") == ProductionDayType.EXT_NIGHT
        assert determine_production_day_type("DAY", "INT") == ProductionDayType.INT_DAY
        assert determine_production_day_type("NIGHT", "INT") == ProductionDayType.INT_NIGHT

        assert determine_strip_color_code(ProductionDayType.EXT_DAY) == StripboardColorCode.YELLOW_DAY_EXT
        assert determine_strip_color_code(ProductionDayType.EXT_NIGHT) == StripboardColorCode.BLUE_NIGHT_EXT
        assert determine_strip_color_code(ProductionDayType.INT_DAY) == StripboardColorCode.WHITE_DAY_INT
        assert determine_strip_color_code(ProductionDayType.INT_NIGHT) == StripboardColorCode.GREEN_NIGHT_INT

    def test_generate_dood_matrix_and_turnaround(self) -> None:
        """Verifies Day-Out-of-Days matrix codes (SW, W, H, WF, SWF) and turnaround rest."""
        from omni_director.schemas import StripboardStripSpec, ProductionDayType, StripboardColorCode
        from omni_director.tools.stripboard_scheduler import generate_dood_matrix

        strips = [
            StripboardStripSpec(
                scene_number=1,
                day_type=ProductionDayType.EXT_DAY,
                color_code=StripboardColorCode.YELLOW_DAY_EXT,
                page_eighths=3,
                setting_summary="Downtown rooftop",
                cast_ids=[1, 2],
                estimated_shooting_hours=2.0,
            ),
            StripboardStripSpec(
                scene_number=2,
                day_type=ProductionDayType.INT_NIGHT,
                color_code=StripboardColorCode.GREEN_NIGHT_INT,
                page_eighths=2,
                setting_summary="Vault corridor",
                cast_ids=[2],
                estimated_shooting_hours=1.5,
            ),
        ]
        cast_names = {1: "Hero", 2: "Infiltrator"}
        character_names = {1: "Marcus Vance", 2: "Elena Rostova"}

        dood = generate_dood_matrix(strips, day_breaks=[1, 2], cast_names=cast_names, character_names=character_names)
        assert len(dood) == 2
        rec_hero = next(r for r in dood if r.cast_id == 1)
        assert rec_hero.shooting_days.get(1) in ("SW", "SWF")
        assert rec_hero.sag_turnaround_compliant is True

    def test_stripboard_exporters_and_bundle(self, tmp_path: Path) -> None:
        """Verifies Movie Magic XML, Stripboard CSV, DOOD CSV, and bundle exporters."""
        from omni_director.presets import get_preset_bible
        from omni_director.tools.stripboard_scheduler import (
            generate_stripboard_schedule,
            export_stripboard_bundle,
            export_movie_magic_xml,
            export_stripboard_csv,
            export_dood_csv,
        )

        bible = get_preset_bible("kinetic_action")
        schedule = generate_stripboard_schedule(bible)
        assert schedule.total_shooting_days >= 1
        assert len(schedule.strips) == len(bible.scenes)

        bundle = export_stripboard_bundle(bible, tmp_path / "stripboard_out")
        assert bundle["movie_magic_xml"].is_file()
        assert bundle["stripboard_csv"].is_file()
        assert bundle["dood_csv"].is_file()
        assert bundle["schedule_json"].is_file()

        xml_content = bundle["movie_magic_xml"].read_text(encoding="utf-8")
        assert "<StripBoardSchedule" in xml_content
        assert "<Strip " in xml_content

    def test_prompt_auditor_hdr_and_breakdown_tokens(self) -> None:
        """Verifies PromptAuditor rewards HDR signal and 1st AD script breakdown tokens and self-healing."""
        from omni_director.presets import get_preset_bible
        from omni_director.tools.hdr_signal import synthesize_default_hdr_spec, format_hdr_prompt_token
        from omni_director.tools.stripboard_scheduler import extract_script_breakdown_sheet, format_script_breakdown_prompt_token
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt, heal_omni_scene_prompt

        bible = get_preset_bible("kinetic_action")
        scene = bible.scenes[0]

        # Attach HDR spec and breakdown sheet
        hdr = synthesize_default_hdr_spec()
        sheet = extract_script_breakdown_sheet(scene, 1)
        scene.hdr_spec = hdr
        scene.breakdown_sheet = sheet

        hdr_token = format_hdr_prompt_token(hdr)
        sheet_token = format_script_breakdown_prompt_token(sheet)

        scene.omni_prose_prompt = f"{scene.omni_prose_prompt} {hdr_token} {sheet_token}"

        res = audit_omni_scene_prompt(scene, regime=bible.creative_regime, storytelling_mode=bible.storytelling_mode)
        assert res.score >= 90.0
        assert res.details.get("hdr_signal_compliant") is True
        assert res.details.get("script_breakdown_compliant") is True

        # Test self-healing injection
        raw_scene = bible.scenes[1]
        raw_scene.hdr_spec = hdr
        raw_scene.breakdown_sheet = sheet
        healed_res = heal_omni_scene_prompt(raw_scene, regime=bible.creative_regime, storytelling_mode=bible.storytelling_mode)
        assert healed_res.passed is True
        assert healed_res.score >= 90.0

    def test_domain_hdr_calibrations_all_6_archetypes(self) -> None:
        """Verifies calibrated HDR specifications across all 6 commercial domain archetypes (PM-FEAT-015)."""
        from omni_director.presets import get_domain_hdr_spec
        from omni_director.schemas import (
            DomainArchetype,
            HdrStandard,
            ColorSpaceStandard,
            TransferFunctionType,
            ToneMappingOperator,
        )

        # 1. automotive_robotics: 1500 nits, Rec.2020, MaxCLL 1450, MaxFALL 520, ACES Spline
        auto_hdr = get_domain_hdr_spec(DomainArchetype.AUTOMOTIVE_ROBOTICS)
        assert auto_hdr.standard == HdrStandard.HDR10_STATIC
        assert auto_hdr.color_space == ColorSpaceStandard.BT_2020
        assert auto_hdr.transfer_function == TransferFunctionType.SMPTE_ST_2084_PQ
        assert auto_hdr.peak_luminance_nits == 1500.0
        assert auto_hdr.max_cll_nits == 1450.0
        assert auto_hdr.max_fall_nits == 520.0
        assert auto_hdr.tone_mapping_operator == ToneMappingOperator.ACES_SPLINE

        # 2. culinary_asmr: 1000 nits, Rec.2020, MaxCLL 920, MaxFALL 310, Reinhard Extended
        culinary_hdr = get_domain_hdr_spec(DomainArchetype.CULINARY_ASMR)
        assert culinary_hdr.standard == HdrStandard.HLG_BROADCAST
        assert culinary_hdr.color_space == ColorSpaceStandard.BT_2020
        assert culinary_hdr.transfer_function == TransferFunctionType.ARIB_STD_B67_HLG
        assert culinary_hdr.peak_luminance_nits == 1000.0
        assert culinary_hdr.max_cll_nits == 920.0
        assert culinary_hdr.max_fall_nits == 310.0
        assert culinary_hdr.tone_mapping_operator == ToneMappingOperator.REINHARD_EXTENDED

        # 3. luxury_fashion: 1000 nits, DCI-P3 D65, MaxCLL 880, MaxFALL 280, Reinhard Extended
        fashion_hdr = get_domain_hdr_spec(DomainArchetype.LUXURY_FASHION)
        assert fashion_hdr.standard == HdrStandard.HDR10_STATIC
        assert fashion_hdr.color_space in (ColorSpaceStandard.DCI_P3, ColorSpaceStandard.DCI_P3_D65)
        assert fashion_hdr.transfer_function == TransferFunctionType.SMPTE_ST_2084_PQ
        assert fashion_hdr.peak_luminance_nits == 1000.0
        assert fashion_hdr.max_cll_nits == 880.0
        assert fashion_hdr.max_fall_nits == 280.0
        assert fashion_hdr.tone_mapping_operator == ToneMappingOperator.REINHARD_EXTENDED

        # 4. kinetic_action: 2000 nits, Rec.2020, MaxCLL 1950, MaxFALL 680, BT.2446 Method A
        action_hdr = get_domain_hdr_spec(DomainArchetype.KINETIC_ACTION)
        assert action_hdr.standard == HdrStandard.HDR10_STATIC
        assert action_hdr.color_space == ColorSpaceStandard.BT_2020
        assert action_hdr.transfer_function == TransferFunctionType.SMPTE_ST_2084_PQ
        assert action_hdr.peak_luminance_nits == 2000.0
        assert action_hdr.max_cll_nits == 1950.0
        assert action_hdr.max_fall_nits == 680.0
        assert action_hdr.tone_mapping_operator == ToneMappingOperator.BT_2446_METHOD_A

        # 5. tech_hardware: 1200 nits, Rec.2020, MaxCLL 1150, MaxFALL 420, ACES Spline
        tech_hdr = get_domain_hdr_spec(DomainArchetype.TECH_HARDWARE)
        assert tech_hdr.standard == HdrStandard.HDR10_STATIC
        assert tech_hdr.color_space == ColorSpaceStandard.BT_2020
        assert tech_hdr.transfer_function == TransferFunctionType.SMPTE_ST_2084_PQ
        assert tech_hdr.peak_luminance_nits == 1200.0
        assert tech_hdr.max_cll_nits == 1150.0
        assert tech_hdr.max_fall_nits == 420.0
        assert tech_hdr.tone_mapping_operator == ToneMappingOperator.ACES_SPLINE

        # 6. architectural_sanctuary: 1000 nits, Rec.2020, MaxCLL 980, MaxFALL 360, ACES Spline
        arch_hdr = get_domain_hdr_spec(DomainArchetype.ARCHITECTURAL_SANCTUARY)
        assert arch_hdr.standard == HdrStandard.HDR10_STATIC
        assert arch_hdr.color_space == ColorSpaceStandard.BT_2020
        assert arch_hdr.transfer_function == TransferFunctionType.SMPTE_ST_2084_PQ
        assert arch_hdr.peak_luminance_nits == 1000.0
        assert arch_hdr.max_cll_nits == 980.0
        assert arch_hdr.max_fall_nits == 360.0
        assert arch_hdr.tone_mapping_operator == ToneMappingOperator.ACES_SPLINE

    def test_domain_stripboard_spec_and_dood_generation(self) -> None:
        """Verifies calibrated stripboards and DOOD rest compliance across domains (PM-FEAT-016)."""
        from omni_director.presets import get_domain_stripboard_spec, get_preset_bible
        from omni_director.schemas import DomainArchetype

        for domain in DomainArchetype:
            bible = get_preset_bible(domain)
            sched = get_domain_stripboard_spec(domain, bible.scenes)
            assert sched.total_shoot_days >= 1
            assert sched.total_strips >= len(bible.scenes)
            assert sched.total_page_eighths >= 1
            assert len(sched.dood_matrix) > 0
            # Ensure 100% SAG-AFTRA 12h turnaround compliance
            for rec in sched.dood_matrix:
                assert rec.sag_aftra_compliant is True
                assert rec.total_work_days >= 1

    def test_html_animatic_hdr_and_stripboard_huds(self, tmp_path: Path) -> None:
        """Verifies dark-room animatic HTML includes HDR HUD [H], Waveform Monitor, and Stripboard HUD [B]."""
        from omni_director.presets import get_preset_bible
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.schemas import ProductionBundle

        bible = get_preset_bible("kinetic_action")
        html_file = tmp_path / "html_test" / "storyboard_preview.html"
        json_file = tmp_path / "html_test" / "production_bundle.json"
        html_file.parent.mkdir(parents=True, exist_ok=True)
        bundle = ProductionBundle(
            bible=bible,
            storyboard_html_path=str(html_file),
            bundle_json_path=str(json_file),
        )

        html_path = compile_storyboard_html(bundle, tmp_path / "html_test")
        assert html_path.is_file()
        content = html_path.read_text(encoding="utf-8")

        # HDR HUD elements
        assert 'id="btn-hdr-animatic"' in content
        assert 'id="animatic-hdr-hud"' in content
        assert 'id="hdr-waveform-canvas"' in content
        assert 'id="btn-download-hdr10"' in content
        assert 'id="btn-download-hlg"' in content
        assert 'id="btn-download-resolve-hdr"' in content

        # Stripboard HUD elements
        assert 'id="btn-stripboard-animatic"' in content
        assert 'id="animatic-stripboard-hud"' in content
        assert 'id="dood-talent-table"' in content
        assert 'class="strip-item' in content
        assert 'class="strip-day-break"' in content
        assert 'id="btn-download-movie-magic"' in content
        assert 'id="btn-download-stripboard-csv"' in content
        assert 'id="btn-download-dood-csv"' in content

        # Keyboard hotkeys
        assert "toggleHdrHUD()" in content
        assert "toggleStripboardHUD()" in content
        assert "e.key === 'h' || e.key === 'H'" in content
        assert "e.key === 'b' || e.key === 'B'" in content

    def test_product_council_pm_feat_015_and_016_audit(self, tmp_path: Path) -> None:
        """Verifies Product Manager recommendations and Council persona review for PM-FEAT-015 and PM-FEAT-016."""
        from omni_director.agents.council import ProductManagerAgent, ProductCouncilOrchestrator
        from omni_director.presets import get_preset_bible
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.schemas import ProductionBundle

        # 1. Product Manager inspection
        pm = ProductManagerAgent()
        proposals = pm.inspect_product()
        feature_ids = [f.feature_id for f in proposals]
        assert "PM-FEAT-015" in feature_ids
        assert "PM-FEAT-016" in feature_ids
        feat_15 = next(f for f in proposals if f.feature_id == "PM-FEAT-015")
        feat_16 = next(f for f in proposals if f.feature_id == "PM-FEAT-016")
        assert feat_15.status == "implemented"
        assert feat_16.status == "implemented"

        # 2. Product Council review of production bundle
        bible = get_preset_bible("kinetic_action")
        out_dir = tmp_path / "council_test"
        out_dir.mkdir(parents=True, exist_ok=True)
        html_file = out_dir / "storyboard_preview.html"
        json_file = out_dir / "production_bundle.json"
        bundle = ProductionBundle(
            bible=bible,
            storyboard_html_path=str(html_file),
            bundle_json_path=str(json_file),
        )
        compile_storyboard_html(bundle, out_dir)
        json_file.write_text(bundle.model_dump_json(indent=2), encoding="utf-8")

        orchestrator = ProductCouncilOrchestrator()
        review = orchestrator.review_production_bundle(bundle)

        assert review.passed is True
        assert review.overall_score >= 90.0
        assert review.critical_findings_count == 0


class TestPMFeat017And018FilmStockAndClapperSlate:
    """Verifies PM-FEAT-017 (Physical Film Emulation) and PM-FEAT-018 (Clapper Slate & ASC-MHL)."""

    def test_film_emulation_schemas_and_presets(self):
        from omni_director.schemas import (
            FilmStockManufacturer,
            FilmGaugeFormat,
            GrainPhysicsSpec,
            HalationPhysicsSpec,
            GateWeavePhysicsSpec,
            FilmStockSpec,
        )
        from omni_director.tools.film_emulation import FILM_STOCK_PRESETS, synthesize_default_film_stock

        stock = FILM_STOCK_PRESETS["kodak_vision3_500t"]
        assert stock.manufacturer == FilmStockManufacturer.KODAK
        assert stock.gauge == FilmGaugeFormat.GAUGE_35MM_4PERF
        assert stock.iso_rating == 500
        assert stock.grain.rms_granularity > 0
        assert stock.halation.rem_jet_opacity == 0.85

        synth_stock = synthesize_default_film_stock("fuji")
        assert synth_stock.manufacturer == FilmStockManufacturer.FUJI

    def test_film_physics_math(self):
        from omni_director.schemas import FilmGaugeFormat
        from omni_director.tools.film_emulation import (
            calculate_rms_grain_density,
            simulate_halation_psf,
            calculate_gate_weave_offsets,
        )

        density = calculate_rms_grain_density(0.5, FilmGaugeFormat.GAUGE_35MM_4PERF, 4.2)
        assert density > 0.0

        r, g, b = simulate_halation_psf(500.0, 0.85, 6.5)
        assert r > 0.0 and g >= 0.0 and b >= 0.0

        dx, dy = calculate_gate_weave_offsets(10, 1.2, 24)
        assert isinstance(dx, float) and isinstance(dy, float)

    def test_film_shader_and_bundle_export(self, tmp_path):
        from omni_director.tools.film_emulation import (
            FILM_STOCK_PRESETS,
            generate_davinci_dctl_shader,
            export_film_emulation_bundle,
            format_film_emulation_prompt_token,
        )
        from omni_director.presets import IKEA_ASMR_BIBLE

        stock = FILM_STOCK_PRESETS["kodak_vision3_500t"]
        shader = generate_davinci_dctl_shader(stock)
        assert "DaVinci Resolve DCTL: Kodak Vision3 500T" in shader
        assert "transform(" in shader

        prompt_token = format_film_emulation_prompt_token(stock)
        assert "FILM_STOCK:" in prompt_token
        assert "Kodak Vision3 500T" in prompt_token

        bundle = export_film_emulation_bundle(stock, tmp_path / "film_out", IKEA_ASMR_BIBLE)
        assert "film_dctl" in bundle
        assert "film_ale" in bundle
        assert "film_json" in bundle
        assert "film_bundle" in bundle
        assert bundle["film_dctl"].exists()
        assert bundle["film_ale"].exists()
        assert bundle["film_json"].exists()

    def test_smpte_timecode_and_sound_sync(self):
        from omni_director.tools.clapper_slate import (
            calculate_smpte12m_frames,
            format_smpte12m_timecode,
            calculate_sound_sync_offset,
        )

        tc = "01:00:10:12"
        frames = calculate_smpte12m_frames(tc, 24.0, drop_frame=False)
        assert frames == 1 * 3600 * 24 + 10 * 24 + 12

        formatted = format_smpte12m_timecode(frames, 24.0, drop_frame=False)
        assert formatted == tc

        # Drop frame calculation
        frames_df = calculate_smpte12m_frames("01:00:00;00", 29.97, drop_frame=True)
        assert frames_df > 0
        formatted_df = format_smpte12m_timecode(frames_df, 29.97, drop_frame=True)
        assert ";" in formatted_df

        offset = calculate_sound_sync_offset("01:00:00:05", "01:00:00:00", 24.0)
        assert offset == 5

    def test_clapper_slate_and_asc_mhl_export(self, tmp_path):
        from omni_director.schemas import ClapperSlateSpec, Smpte12MTimecodeSpec
        from omni_director.tools.clapper_slate import (
            generate_asc_mhl_xml,
            generate_clapper_slate_log_csv,
            generate_sound_sync_ale,
            export_slate_bundle,
            format_clapper_slate_prompt_token,
            synthesize_default_slate_spec,
        )
        from omni_director.presets import IKEA_ASMR_BIBLE

        slate = ClapperSlateSpec(
            scene_number=2,
            take_number=1,
            camera_roll="A02",
            sound_roll="SR02",
            director="Director Test",
            dp="DP Test",
            timecode=Smpte12MTimecodeSpec(timecode_in="01:00:05:00", timecode_out="01:00:15:00"),
        )
        token = format_clapper_slate_prompt_token(slate)
        assert "CLAPPER_SLATE:" in token
        assert "Scene 2, Take 1" in token

        master_slate = synthesize_default_slate_spec(IKEA_ASMR_BIBLE)
        mhl_xml = generate_asc_mhl_xml(master_slate.asc_mhl)
        assert "<hashlist version=\"2.0\"" in mhl_xml
        assert "</hashlist>" in mhl_xml

        csv_log = generate_clapper_slate_log_csv(IKEA_ASMR_BIBLE)
        assert "Scene #,Take #,Camera Roll" in csv_log

        ale_sync = generate_sound_sync_ale(IKEA_ASMR_BIBLE)
        assert "Heading" in ale_sync
        assert "FIELD_DELIM\tTABS" in ale_sync

        bundle = export_slate_bundle(master_slate, tmp_path / "slate_out", IKEA_ASMR_BIBLE)
        assert "mhl_xml" in bundle
        assert "sound_ale" in bundle
        assert "slate_csv" in bundle
        assert "slate_json" in bundle
        assert "slate_bundle" in bundle
        assert bundle["mhl_xml"].exists()
        assert bundle["sound_ale"].exists()
        assert bundle["slate_csv"].exists()

    def test_cli_export_film_and_slate(self, tmp_path):
        from omni_director.cli import handle_export

        out_all = tmp_path / "all_out"
        code = handle_export(["--preset", "ikea-asmr", "--format", "all", "-o", str(out_all)])
        assert code == 0
        assert (out_all / "film_stock_shader.dctl").exists()
        assert (out_all / "film_stock.ale").exists()
        assert (out_all / "asc_mhl_manifest.xml").exists()
        assert (out_all / "sound_sync.ale").exists()
        assert (out_all / "clapper_slate_log.csv").exists()

        out_film = tmp_path / "film_out"
        code_film = handle_export(["--preset", "ikea-asmr", "--format", "film", "-o", str(out_film)])
        assert code_film == 0
        assert (out_film / "film_stock_shader.dctl").exists()

        out_slate = tmp_path / "slate_out"
        code_slate = handle_export(["--preset", "ikea-asmr", "--format", "slate", "-o", str(out_slate)])
        assert code_slate == 0
        assert (out_slate / "asc_mhl_manifest.xml").exists()

        out_flags = tmp_path / "flags_out"
        code_flags = handle_export([
            "--preset", "ikea-asmr",
            "--film-dctl",
            "--film-ale",
            "--mhl-xml",
            "--sound-ale",
            "--slate-csv",
            "-o", str(out_flags)
        ])
        assert code_flags == 0
        assert (out_flags / "film_emulation.dctl").exists()
        assert (out_flags / "film_stock.ale").exists()
        assert (out_flags / "asc_mhl_manifest.xml").exists()
        assert (out_flags / "sound_sync.ale").exists()
        assert (out_flags / "clapper_slate_log.csv").exists()

    def test_animatic_film_hud_and_slate_hud_compilation(self, tmp_path):
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html

        html_dir = tmp_path / "animatic_test"
        html_dir.mkdir(parents=True, exist_ok=True)
        html_file = html_dir / "storyboard_preview.html"
        json_file = html_dir / "production_bundle.json"
        bundle = ProductionBundle(
            project_title=IKEA_ASMR_BIBLE.project_title,
            bible=IKEA_ASMR_BIBLE,
            storyboard_html_path=str(html_file),
            bundle_json_path=str(json_file),
            scene_prompts=[],
            bgm=IKEA_ASMR_BIBLE.sonic_blueprint,
            total_estimated_runtime_sec=30.0,
        )
        html_path = compile_storyboard_html(bundle, html_dir)
        content = html_path.read_text(encoding="utf-8")

        # Verify Film Stock Emulation HUD elements
        assert 'id="animatic-film-hud"' in content
        assert 'id="btn-film-animatic"' in content
        assert 'id="btn-download-film-dctl"' in content
        assert 'id="btn-download-film-ale"' in content
        assert "toggleFilmHUD()" in content
        assert "downloadFilmDctl()" in content
        assert "downloadFilmAle()" in content
        assert 'id="slider-film-grain"' in content
        assert 'id="slider-film-halation"' in content
        assert 'id="slider-film-weave"' in content
        assert 'id="slider-film-pushpull"' in content

        # Verify SMPTE Clapper Slate HUD elements
        assert 'id="animatic-slate-hud"' in content
        assert 'id="btn-slate-animatic"' in content
        assert 'id="btn-download-mhl-xml"' in content
        assert 'id="btn-download-sound-ale"' in content
        assert 'id="btn-download-slate-csv"' in content
        assert 'id="interactive-clapper-slate"' in content
        assert 'id="clapper-slate-arm"' in content
        assert 'id="slate-led-timecode"' in content
        assert "toggleSlateHUD()" in content
        assert "snapClapperSlate()" in content
        assert "playClackSound()" in content
        assert "downloadMhlXML()" in content
        assert "downloadSoundAle()" in content
        assert "downloadSlateCSV()" in content

        # Verify keyboard shortcuts E and T
        assert "e.key === 'e' || e.key === 'E'" in content
        assert "e.key === 't' || e.key === 'T'" in content

    def test_product_council_ux_designer_feat_017_and_018_review(self, tmp_path):
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.agents.council import ProductCouncilOrchestrator

        html_dir = tmp_path / "council_test"
        html_dir.mkdir(parents=True, exist_ok=True)
        html_file = html_dir / "storyboard_preview.html"
        json_file = html_dir / "production_bundle.json"
        bundle = ProductionBundle(
            project_title=IKEA_ASMR_BIBLE.project_title,
            bible=IKEA_ASMR_BIBLE,
            storyboard_html_path=str(html_file),
            bundle_json_path=str(json_file),
            scene_prompts=[],
            bgm=IKEA_ASMR_BIBLE.sonic_blueprint,
            total_estimated_runtime_sec=30.0,
        )
        compile_storyboard_html(bundle, html_dir)
        council = ProductCouncilOrchestrator()
        review = council.review_production_bundle(bundle)

        assert review.persona_reviews["council-ux-designer"].score == 25.0
        assert review.overall_score >= 90.0
        assert review.critical_findings_count == 0

    def test_prompt_auditor_film_and_slate_compliance_and_healing(self):
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt, heal_omni_scene_prompt
        from omni_director.tools.film_emulation import FILM_STOCK_PRESETS, format_film_emulation_prompt_token
        from omni_director.tools.clapper_slate import synthesize_default_clapper_slate, format_clapper_slate_prompt_token
        from omni_director.schemas import RegimeType, StorytellingMode

        stock = FILM_STOCK_PRESETS["kodak_vision3_500t"]
        slate = synthesize_default_clapper_slate(1)

        film_tok = format_film_emulation_prompt_token(stock)
        slate_tok = format_clapper_slate_prompt_token(slate)

        prompt_with_tokens = (
            f"35mm prime shot of artisan pouring tea. Real-time 1.0x speed. Synchronized foley captures liquid pouring. "
            f"{film_tok} {slate_tok}"
        )

        audit_res = audit_omni_scene_prompt(prompt_with_tokens, regime=RegimeType.REGIME_1_ATMOSPHERIC, scene_index=1)
        assert audit_res.passed
        assert audit_res.details.get("film_emulation_compliant") is True
        assert audit_res.details.get("clapper_slate_compliant") is True

        # Test self-healing injects film stock and clapper slate tokens
        bare_prompt = "Camera pans across workshop. Real-time 1.0x speed. Diegetic sound of footsteps on floor."
        healed, healed_audit = heal_omni_scene_prompt(
            bare_prompt,
            regime=RegimeType.REGIME_1_ATMOSPHERIC,
            scene_index=1,
            storytelling_mode=StorytellingMode.MODE_A_PARALLEL_CUT,
            film_emulation=stock,
            clapper_slate=slate,
        )
        assert healed_audit.passed
        assert "FILM_STOCK:" in str(healed)
        assert "CLAPPER_SLATE:" in str(healed)
        assert healed_audit.details.get("film_emulation_compliant") is True
        assert healed_audit.details.get("clapper_slate_compliant") is True

    def test_product_council_pm_feat_017_and_018_governance(self):
        from omni_director.agents.council import ProductManagerAgent, ProductCouncilOrchestrator
        from omni_director.presets import IKEA_ASMR_BIBLE

        pm = ProductManagerAgent()
        proposals = pm.inspect_product(bible=IKEA_ASMR_BIBLE)
        p_ids = [p.feature_id for p in proposals]
        assert "PM-FEAT-017" in p_ids
        assert "PM-FEAT-018" in p_ids

        p17 = next(p for p in proposals if p.feature_id == "PM-FEAT-017")
        assert p17.priority == "P0"
        assert p17.status == "implemented"
        assert "omni_director/tools/film_emulation.py" in p17.target_modules

        p18 = next(p for p in proposals if p.feature_id == "PM-FEAT-018")
        assert p18.priority == "P0"
        assert p18.status == "implemented"
        assert "omni_director/tools/clapper_slate.py" in p18.target_modules

        council = ProductCouncilOrchestrator()
        eng_review = council._review_agent_engineer(IKEA_ASMR_BIBLE, auto_heal=True)
        assert eng_review.score >= 24.0
        categories = [f.category for f in eng_review.findings]
        assert "film_emulation_prompt_token_compliance" in categories
        assert "clapper_slate_prompt_token_compliance" in categories


class TestPMFeat019And020DroneFlightAndAicpBudget:
    """Validation test suite for PM-FEAT-019 (Drone Flight Paths) & PM-FEAT-020 (AICP Budget)."""

    def test_drone_flight_pydantic_schemas_and_bible_binding(self):
        """Verifies Pydantic v2 schemas for PM-FEAT-019 and binding on ScenePromptSpec & MasterProductionBible."""
        from omni_director.schemas import (
            DroneRigType,
            FlightWaypointGPS,
            GimbalOrientationSpec,
            SolarPhase,
            SolarEphemerisSpec,
            WindDriftVectorSpec,
            DroneFlightPathSpec,
            DroneFlight,
            DroneFlightSpec,
            ScenePromptSpec,
            MasterProductionBible,
        )
        from omni_director.tools.drone_flight import (
            synthesize_default_drone_flight,
            format_drone_flight_prompt_token,
            calculate_solar_ephemeris,
            calculate_wind_drift_correction,
        )

        assert DroneFlight is DroneFlightPathSpec
        assert DroneFlightSpec is DroneFlightPathSpec

        # Solar & Wind ephemeris calculation
        solar = calculate_solar_ephemeris(hour_utc=17.5, latitude=34.0522)
        assert isinstance(solar, SolarEphemerisSpec)
        assert solar.golden_hour_active is True

        wind = calculate_wind_drift_correction(flight_heading_deg=45.0, drone_speed_mps=8.5, wind_speed_knots=10.0, wind_direction_deg=270.0)
        assert isinstance(wind, WindDriftVectorSpec)
        assert abs(wind.drift_compensation_deg) > 0.0

        # Synthesize drone flight path
        flight = synthesize_default_drone_flight(profile="orbit_reveal", alt_m=30.0)
        assert isinstance(flight, DroneFlightPathSpec)
        assert len(flight.waypoints) >= 4
        assert flight.min_altitude_agl_m >= 2.0
        assert flight.faa_part_107_compliant is True

        token = format_drone_flight_prompt_token(flight)
        assert "[DRONE_FLIGHT:" in token
        assert "ALT=" in token
        assert "SPEED=" in token

        # Test binding on ScenePromptSpec
        from omni_director.presets import IKEA_ASMR_BIBLE
        scene = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        scene.drone_flight = flight
        assert scene.drone_flight is not None
        assert scene.drone_spec is not None
        assert scene.drone_flight.flight_profile == "orbit_reveal"

        # Test binding on MasterProductionBible
        bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        bible.master_drone_spec = flight
        assert bible.master_drone_spec is not None
        assert bible.drone_spec.flight_profile == "orbit_reveal"

    def test_aicp_budget_pydantic_schemas_and_bible_binding(self):
        """Verifies Pydantic v2 schemas for PM-FEAT-020 and binding on MasterProductionBible."""
        from omni_director.schemas import (
            AicpSectionCode,
            CrewLaborTier,
            AicpLineItemSpec,
            AicpTopSheetSummarySpec,
            MasterAicpBidSpec,
            AicpBid,
            AicpBidSpec,
            AicpLineItem,
            AicpTopSheet,
        )
        from omni_director.tools.aicp_budget import (
            calculate_aicp_top_sheet,
            synthesize_default_aicp_bid,
        )
        from omni_director.presets import IKEA_ASMR_BIBLE

        assert AicpBid is MasterAicpBidSpec
        assert AicpBidSpec is MasterAicpBidSpec
        assert AicpLineItem is AicpLineItemSpec
        assert AicpTopSheet is AicpTopSheetSummarySpec

        # Test Top Sheet calculation
        items = [
            AicpLineItemSpec(
                account_number="B-101",
                section=AicpSectionCode.SECTION_B,
                description="Director Fee",
                rate_basis="day",
                units_count=2.0,
                unit_rate_usd=5000.0,
                fringes_pct=21.0,
            ),
            AicpLineItemSpec(
                account_number="D-101",
                section=AicpSectionCode.SECTION_D,
                description="ARRI Alexa 35 Camera Package",
                rate_basis="day",
                units_count=2.0,
                unit_rate_usd=3500.0,
                fringes_pct=0.0,
            ),
        ]
        top_sheet = calculate_aicp_top_sheet(items, total_runtime_seconds=60.0)
        assert isinstance(top_sheet, AicpTopSheetSummarySpec)
        assert top_sheet.subtotal_direct_costs_usd > 17000.0
        assert top_sheet.production_fee_usd > 0.0
        assert top_sheet.insurance_usd > 0.0
        assert top_sheet.grand_total_bid_usd > top_sheet.subtotal_direct_costs_usd
        assert top_sheet.cost_per_second > 0.0

        # Synthesize default AICP bid for Bible
        bid = synthesize_default_aicp_bid(IKEA_ASMR_BIBLE)
        assert isinstance(bid, MasterAicpBidSpec)
        assert len(bid.line_items) >= 15
        assert bid.top_sheet.grand_total_bid_usd > 50000.0

        # Test binding on MasterProductionBible
        bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        bible.master_aicp_bid = bid
        assert bible.master_aicp_bid is not None
        assert bible.aicp_bid.project_title == bible.project_title

    def test_prompt_auditor_drone_flight_token_and_healing(self):
        """Verifies PromptAuditor recognizes [DRONE_FLIGHT: ...] and self-heals aerial keywords."""
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt, heal_omni_scene_prompt

        # Prompt with aerial intent but missing token
        raw_aerial_prompt = "A high-altitude aerial drone flyover revealing the coastline at sunrise <image_1>."
        audit_raw = audit_omni_scene_prompt(raw_aerial_prompt)
        assert audit_raw.score < 90.0

        # Self-healing loop injects drone flight token and satisfies quality gate
        healed = heal_omni_scene_prompt(raw_aerial_prompt)
        assert "[DRONE_FLIGHT:" in healed.healed_prompt or "[drone_flight:" in healed.healed_prompt.lower()
        audit_healed = audit_omni_scene_prompt(healed.healed_prompt)
        assert audit_healed.score >= 90.0
        assert audit_healed.passed is True

    def test_nle_export_all_artifacts_includes_drone_and_aicp(self, tmp_path):
        """Verifies export_all_nle_artifacts outputs drone and AICP production bundles."""
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.tools.nle_export import export_all_nle_artifacts

        artifacts = export_all_nle_artifacts(IKEA_ASMR_BIBLE, tmp_path)

        # Drone flight path files
        assert "drone_kml" in artifacts
        assert "drone_gpx" in artifacts
        assert "drone_csv" in artifacts
        assert "drone_md" in artifacts
        assert "drone_manifest" in artifacts
        assert (tmp_path / "flight_path.kml").exists()
        assert (tmp_path / "flight_waypoints.gpx").exists()
        assert (tmp_path / "drone_flight_sheet.csv").exists()
        assert (tmp_path / "drone_flight_manifest.json").exists()

        # AICP budget files
        assert "aicp_csv" in artifacts
        assert "aicp_manifest" in artifacts
        assert "aicp_topsheet" in artifacts
        assert (tmp_path / "aicp_bid_sheet.csv").exists()
        assert (tmp_path / "aicp_bid_manifest.json").exists()
        assert (tmp_path / "production_budget_topsheet.md").exists()

    def test_cli_export_drone_and_aicp_options(self, tmp_path):
        """Verifies omni export CLI flags for drone flight and AICP commercial production bids."""
        from omni_director.cli import handle_export

        # Format drone
        drone_dir = tmp_path / "drone"
        ret = handle_export(["--preset", "ikea-asmr", "--format", "drone", "--output-dir", str(drone_dir)])
        assert ret == 0
        assert (drone_dir / "flight_path.kml").exists()
        assert (drone_dir / "flight_waypoints.gpx").exists()
        assert (drone_dir / "drone_flight_sheet.csv").exists()

        # Format aicp
        aicp_dir = tmp_path / "aicp"
        ret = handle_export(["--preset", "ikea-asmr", "--format", "aicp", "--output-dir", str(aicp_dir)])
        assert ret == 0
        assert (aicp_dir / "aicp_bid_sheet.csv").exists()
        assert (aicp_dir / "aicp_bid_manifest.json").exists()
        assert (aicp_dir / "production_budget_topsheet.md").exists()

        # Granular flags
        gran_dir = tmp_path / "granular"
        ret = handle_export([
            "--preset", "ikea-asmr",
            "--format", "csv",
            "--drone-kml",
            "--drone-gpx",
            "--aicp-csv",
            "--aicp-json",
            "--output-dir", str(gran_dir),
        ])
        assert ret == 0
        assert (gran_dir / "flight_path.kml").exists()
        assert (gran_dir / "flight_waypoints.gpx").exists()
        assert (gran_dir / "aicp_bid_sheet.csv").exists()
        assert (gran_dir / "aicp_bid_manifest.json").exists()

    def test_html_animatic_drone_and_aicp_huds(self, tmp_path):
        """Verifies Drone Aerial Flight HUD and AICP Production Bid HUD in compiled animatic HTML."""
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.tools.html_compiler import compile_storyboard_html

        html_path = compile_storyboard_html(IKEA_ASMR_BIBLE, tmp_path)
        assert html_path.exists()
        html = html_path.read_text(encoding="utf-8")

        # PM-FEAT-019: Drone Aerial Flight HUD
        assert 'id="animatic-drone-hud"' in html
        assert 'id="btn-drone-animatic"' in html
        assert 'id="drone-path-canvas"' in html
        assert 'id="btn-download-drone-kml"' in html
        assert 'id="btn-download-drone-gpx"' in html
        assert 'id="btn-download-drone-csv"' in html
        assert "AERIAL DRONE FLIGHT TELEMETRY HUD" in html
        assert "SOLAR EPHEMERIS COMPASS ROSE" in html
        assert "GIMBAL PITCH &amp; WIND DRIFT GAUGES" in html
        assert "FLIGHT WAYPOINT SPECIFICATION TABLE" in html
        assert "toggleDroneHUD()" in html
        assert "downloadDroneKML()" in html
        assert "downloadDroneGPX()" in html
        assert "downloadDroneCSV()" in html
        assert "drawDroneFlightPath()" in html

        # PM-FEAT-020: AICP Commercial Production Bid HUD
        assert 'id="animatic-aicp-hud"' in html
        assert 'id="btn-aicp-animatic"' in html
        assert 'id="aicp-doughnut-canvas"' in html
        assert 'id="btn-download-aicp-csv"' in html
        assert 'id="btn-download-aicp-json"' in html
        assert 'id="btn-download-aicp-md"' in html
        assert "AICP COMMERCIAL PRODUCTION BID &amp; BUDGET HUD" in html
        assert "GRAND TOTAL BID" in html
        assert "COST-PER-SECOND (CPS)" in html
        assert "FINANCIAL ALLOCATION DOUGHNUT" in html
        assert "SECTIONS A–N LINE-ITEM BREAKDOWN" in html
        assert "toggleAicpHUD()" in html
        assert "downloadAicpCSV()" in html
        assert "downloadAicpJSON()" in html
        assert "downloadAicpMD()" in html
        assert "drawAicpDoughnut()" in html

        # Hotkeys registration: [D] and [A]
        assert "e.key === 'd' || e.key === 'D'" in html
        assert "e.key === 'a' || e.key === 'A'" in html
        assert "isDroneHUDOpen" in html and "toggleDroneHUD(false)" in html
        assert "isAicpHUDOpen" in html and "toggleAicpHUD(false)" in html

    def test_domain_drone_calibrations_all_6_archetypes(self):
        """Verifies PM-FEAT-019 domain drone specs across all 6 archetypes."""
        from omni_director.presets import DOMAIN_ARCHETYPES, get_domain_drone_spec
        from omni_director.schemas import DroneFlightPathSpec

        for domain in DOMAIN_ARCHETYPES:
            spec = get_domain_drone_spec(domain)
            assert isinstance(spec, DroneFlightPathSpec)
            assert spec.max_altitude_agl_m <= 120.0  # FAA Part 107 ceiling
            assert spec.faa_part_107_compliant is True
            assert len(spec.waypoints) >= 2
            assert spec.solar_ephemeris is not None
            assert spec.wind_drift is not None

    def test_domain_aicp_budget_calibrations_all_6_archetypes(self):
        """Verifies PM-FEAT-020 domain AICP bid specs across all 6 archetypes."""
        from omni_director.presets import DOMAIN_ARCHETYPES, get_domain_aicp_bid_spec
        from omni_director.schemas import MasterAicpBidSpec

        for domain in DOMAIN_ARCHETYPES:
            spec = get_domain_aicp_bid_spec(domain, total_runtime_seconds=32)
            assert isinstance(spec, MasterAicpBidSpec)
            assert len(spec.line_items) >= 5
            assert spec.top_sheet.grand_total > 50_000.0
            assert spec.top_sheet.cost_per_second > 1_000.0
            assert spec.top_sheet.production_fee_pct > 0.0

    def test_product_council_pm_feat_019_and_020_governance(self, tmp_path):
        """Verifies Product Council evaluates PM-FEAT-019 and PM-FEAT-020 with high scores."""
        from omni_director.agents.council import ProductCouncilOrchestrator, ProductManagerAgent
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html

        bundle = ProductionBundle(
            bible=IKEA_ASMR_BIBLE,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )
        compile_storyboard_html(bundle, tmp_path)

        council = ProductCouncilOrchestrator()
        report = council.convene_council(bible=IKEA_ASMR_BIBLE, bundle=bundle, output_dir=tmp_path)

        assert report.version in ("2.15.0", "2.16.0", "2.17.0", "2.18.0", "2.19.0", "2.20.0", "2.21.0", "2.22.0", "2.23.0", "2.24.0", "2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert report.passed is True
        assert report.critical_findings_count == 0
        assert report.overall_score >= 90.0

        # Verify PM recommendations include PM-FEAT-019 and PM-FEAT-020
        feat_ids = {f.feature_id for f in report.pm_recommendations}
        assert "PM-FEAT-019" in feat_ids
        assert "PM-FEAT-020" in feat_ids
























class TestV211RegressionAndFdeUxFixes:
    """Verifies Wave 2 FDE/UX bugfixes, Python 3.11 AST compatibility, backfill parity, and granular exports."""

    def test_version_alignment_doctor_and_council(self):
        import omni_director
        from omni_director.agents.council import ProductCouncilOrchestrator
        from omni_director.doctor import run_doctor
        from omni_director.presets import IKEA_ASMR_BIBLE

        assert omni_director.__version__ in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        report = run_doctor()
        assert report.version == omni_director.__version__
        assert report.passed is True
        assert report.exit_code == 0
        council_report = ProductCouncilOrchestrator().audit(IKEA_ASMR_BIBLE)
        assert council_report.version == omni_director.__version__

    def test_html_compiler_python_311_ast_compatibility(self):
        import ast
        from pathlib import Path

        compiler_path = Path("omni_director/tools/html_compiler.py")
        src = compiler_path.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(compiler_path), feature_version=(3, 11))
        assert isinstance(tree, ast.Module)
        assert any(
            isinstance(node, ast.FunctionDef) and node.name == "compile_storyboard_html"
            for node in tree.body
        )

    def test_html_aicp_real_totals_drone_override_and_ui_fixes(self, tmp_path):
        import re
        from omni_director.presets import IKEA_ASMR_BIBLE, get_domain_aicp_bid_spec, get_domain_drone_spec
        from omni_director.tools.html_compiler import compile_storyboard_html

        bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        custom_aicp = get_domain_aicp_bid_spec("automotive_robotics", total_runtime_seconds=32)
        custom_drone = get_domain_drone_spec("automotive_robotics")
        custom_drone.pilot_in_command = "Custom PIC Alpha-99"
        bible.master_aicp_bid = custom_aicp
        bible.master_drone_spec = custom_drone

        html_path = compile_storyboard_html(bible, tmp_path)
        html = html_path.read_text(encoding="utf-8")

        # Real MasterAicpBidSpec totals (not hardcoded fallback figures) and Sections A-N
        expected_grand = f"${custom_aicp.top_sheet.grand_total:,.2f}"
        expected_atl = f"${custom_aicp.top_sheet.atl_subtotal:,.2f}"
        expected_post = f"${custom_aicp.top_sheet.post_production_costs_usd:,.2f}"
        assert expected_grand in html
        assert expected_atl in html
        assert expected_post in html
        assert "SECTIONS A–N LINE-ITEM BREAKDOWN" in html

        # Custom drone spec rendered
        assert "Custom PIC Alpha-99" in html

        # CSS tokens & accessibility/UI fixes
        assert "--red-rec:" in html
        assert "--green-rec:" in html
        assert 'aria-label="ASC CDL Look Preset"' in html
        look_select_match = re.search(r'<select[^>]*id="look-selector"[^>]*>.*?</select>', html, re.DOTALL)
        assert look_select_match is not None
        assert "[L]" not in look_select_match.group(0)

        # Escape key closes mixer, reframe HUD, and QC HUD
        assert "if (isReframeHUDOpen) toggleReframeHUD();" in html
        assert "if (isQcHUDOpen) toggleQcHUD();" in html
        assert "if (mixerEl && mixerEl.classList.contains('open')) toggleMixer();" in html

        # Zero duplicate hotkey bindings inside keydown listener
        kd_idx = html.index("window.addEventListener('keydown'")
        kd_block = html[kd_idx:kd_idx + 3500]
        lower_keys = re.findall(r"e\.key === '([a-z0-9])'", kd_block)
        assert len(lower_keys) == len(set(lower_keys)), f"Duplicate hotkeys found: {lower_keys}"

    def test_creative_director_backfills_pm_feat_013_to_022(self):
        from omni_director.agents.agent import CreativeDirectorAgent

        director = CreativeDirectorAgent()
        custom = director.synthesize_custom_bible(
            raw_prompt="Sleek autonomous EV glides across wet basalt salt flats at twilight.",
            genre="automotive_robotics",
            project_title="Volt Horizon",
        )
        ctx = director.run({"bible": custom})
        bible = ctx["bible"]

        for attr in (
            "master_spatial_audio",
            "master_vfx_manifest",
            "master_hdr_spec",
            "master_stripboard_schedule",
            "master_film_emulation",
            "master_slate_spec",
            "master_drone_spec",
            "master_aicp_bid",
            "master_reframe_manifest",
            "master_broadcast_qc",
        ):
            assert getattr(bible, attr, None) is not None, f"Missing backfilled spec: {attr}"

    def test_export_all_nle_artifacts_and_cli_granular_flags_pm_feat_015_to_022(self, tmp_path):
        from omni_director.cli import handle_export
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.tools.nle_export import export_all_nle_artifacts

        nle_dir = tmp_path / "nle_all"
        exported = export_all_nle_artifacts(IKEA_ASMR_BIBLE, nle_dir)
        exported_filenames = {Path(p).name for p in exported.values()}
        expected_nle_files = {
            "hdr10_metadata.json",
            "hlg_broadcast.xml",
            "resolve_hdr_rcm.xml",
            "hdr_master_report.json",
            "movie_magic_schedule.xml",
            "stripboard_schedule.csv",
            "dood_matrix.csv",
            "stripboard_summary.json",
            "film_emulation_spec.json",
            "film_stock_shader.dctl",
            "film_stock.ale",
            "slate_manifest.json",
            "asc_mhl_manifest.xml",
            "clapper_slate_log.csv",
            "sound_sync.ale",
            "reframe_crop_matrix.csv",
            "cutdown_15s.edl",
            "cutdown_06s.edl",
            "reframe_9x16.fcpxml",
            "delivery_reframe_manifest.json",
            "broadcast_qc_certificate.md",
            "rights_clearance_matrix.csv",
            "broadcast_qc_manifest.json",
        }
        assert expected_nle_files <= exported_filenames
        for fname in expected_nle_files:
            assert (nle_dir / fname).exists(), f"NLE artifact missing on disk: {fname}"

        cli_dir = tmp_path / "cli_granular"
        rc = handle_export([
            "--preset", "ikea-asmr",
            "--format", "edl",
            "--hdr-json",
            "--hlg-xml",
            "--resolve-hdr",
            "--movie-magic-xml",
            "--stripboard-csv",
            "--dood-csv",
            "--webaudio-config",
            "--reframe-csv",
            "--cutdown-edl",
            "--reframe-fcpxml",
            "--reframe-json",
            "--qc-cert",
            "--clearance-csv",
            "--qc-json",
            "--output-dir", str(cli_dir),
        ])
        assert rc == 0
        for fname in (
            "hdr10_metadata.json",
            "hlg_broadcast.xml",
            "resolve_hdr_rcm.xml",
            "movie_magic_schedule.xml",
            "stripboard_schedule.csv",
            "dood_matrix.csv",
            "webaudio_spatial_config.json",
            "reframe_crop_matrix.csv",
            "cutdown_15s.edl",
            "cutdown_06s.edl",
            "reframe_9x16.fcpxml",
            "delivery_reframe_manifest.json",
            "broadcast_qc_certificate.md",
            "rights_clearance_matrix.csv",
            "broadcast_qc_manifest.json",
        ):
            assert (cli_dir / fname).exists(), f"CLI granular export missing {fname}"


class TestPMFeat021DeliveryReframeAndCutdowns:
    """Verifies PM-FEAT-021: Multi-Aspect Auto-Reframe, Social UI Safe Zones & Cutdowns."""

    def test_aspect_crop_window_and_ui_clearance(self):
        from omni_director.schemas import DeliverableAspectRatio, SocialDeliveryPlatform
        from omni_director.tools.delivery_reframe import (
            calculate_aspect_crop_window,
            check_platform_ui_clearance,
        )

        crop_9x16 = calculate_aspect_crop_window(
            source_width=3840,
            source_height=2160,
            target_aspect_ratio=DeliverableAspectRatio.RATIO_9_16,
            center_of_interest_x=0.5,
            center_of_interest_y=0.45,
            platform=SocialDeliveryPlatform.TIKTOK_9X16,
        )
        assert crop_9x16.crop_width_px == 1214
        assert crop_9x16.crop_height_px == 2160
        assert crop_9x16.crop_width_px % 2 == 0
        assert crop_9x16.output_width_px == 1080
        assert crop_9x16.output_height_px == 1920
        assert crop_9x16.ui_clearance_ok is True

        safe_report = check_platform_ui_clearance(0.5, 0.45, SocialDeliveryPlatform.TIKTOK_9X16)
        assert safe_report["cleared"] is True
        assert safe_report["violations"] == []

        obstructed_report = check_platform_ui_clearance(0.95, 0.90, SocialDeliveryPlatform.TIKTOK_9X16)
        assert obstructed_report["cleared"] is False
        assert len(obstructed_report["violations"]) >= 2

        crop_scope = calculate_aspect_crop_window(
            source_width=3840,
            source_height=2160,
            target_aspect_ratio=DeliverableAspectRatio.RATIO_2_39_1,
        )
        assert crop_scope.crop_width_px == 3840
        assert crop_scope.crop_height_px < 2160

    def test_synthesize_cutdown_versions_and_exports(self, tmp_path):
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import CutdownFormatType
        from omni_director.tools.delivery_reframe import (
            export_reframe_bundle,
            synthesize_cutdown_versions,
        )

        # IKEA_ASMR_BIBLE has 32s runtime -> :30s, :15s, :06s
        cutdowns = synthesize_cutdown_versions(IKEA_ASMR_BIBLE)
        types = [c.cutdown_type for c in cutdowns]
        assert CutdownFormatType.CUTDOWN_30S in types
        assert CutdownFormatType.CUTDOWN_15S in types
        assert CutdownFormatType.BUMPER_06S in types

        short_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        short_bible.total_runtime_seconds = 20
        short_cutdowns = synthesize_cutdown_versions(short_bible)
        short_types = [c.cutdown_type for c in short_cutdowns]
        assert CutdownFormatType.CUTDOWN_30S not in short_types
        assert CutdownFormatType.CUTDOWN_15S in short_types
        assert CutdownFormatType.BUMPER_06S in short_types

        exported = export_reframe_bundle(IKEA_ASMR_BIBLE, tmp_path)
        exported_filenames = {Path(p).name for p in exported.values()}
        for fname in (
            "reframe_crop_matrix.csv",
            "cutdown_30s.edl",
            "cutdown_15s.edl",
            "cutdown_06s.edl",
            "reframe_9x16.fcpxml",
            "delivery_reframe_manifest.json",
        ):
            assert fname in exported_filenames
            assert (tmp_path / fname).exists()

    def test_domain_reframe_manifest_all_6_archetypes(self):
        from omni_director.presets import DOMAIN_ARCHETYPES, get_domain_reframe_manifest
        from omni_director.schemas import DeliveryReframeManifestSpec

        for domain in DOMAIN_ARCHETYPES:
            manifest = get_domain_reframe_manifest(domain)
            assert isinstance(manifest, DeliveryReframeManifestSpec)
            assert manifest.safe_zone_audit_passed is True
            assert manifest.deliverable_matrix_count >= 3
            assert "[REFRAME:" in manifest.prompt_token

    def test_prompt_auditor_and_healing_reframe_rule_4(self):
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.tools.delivery_reframe import synthesize_default_scene_reframe
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt, heal_omni_scene_prompt

        scene = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        good_reframe = synthesize_default_scene_reframe(scene)
        scene.reframe_spec = good_reframe

        # Heal injects [REFRAME:...] token when missing
        healed = heal_omni_scene_prompt(scene)
        patches = healed.audit.details.get("healing_history", {}).get("applied_patches", [])
        assert "reframe_spec" in patches
        assert "[REFRAME:" in healed.healed_prompt

        audit_ok = audit_omni_scene_prompt(healed.healed)
        assert audit_ok.details.get("reframe_compliant") is True

        # Unsafe crop fails Rule 4 compliance
        bad_reframe = good_reframe.model_copy(deep=True)
        bad_reframe.all_platforms_cleared = False
        scene_bad = scene.model_copy(deep=True)
        scene_bad.reframe_spec = bad_reframe
        audit_bad = audit_omni_scene_prompt(scene_bad)
        assert audit_bad.details.get("reframe_compliant") is False

    def test_html_and_cli_reframe_export(self, tmp_path):
        from omni_director.cli import handle_export
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.tools.html_compiler import compile_storyboard_html

        html = compile_storyboard_html(IKEA_ASMR_BIBLE, tmp_path / "html").read_text(encoding="utf-8")
        assert 'id="btn-reframe-animatic"' in html
        assert 'id="animatic-reframe-hud"' in html
        assert "e.key === 'r' || e.key === 'R'" in html

        cli_out = tmp_path / "cli_reframe"
        assert handle_export(["--preset", "ikea-asmr", "--format", "reframe", "--output-dir", str(cli_out)]) == 0
        assert (cli_out / "reframe_crop_matrix.csv").exists()
        assert (cli_out / "cutdown_15s.edl").exists()
        assert (cli_out / "cutdown_06s.edl").exists()
        assert (cli_out / "reframe_9x16.fcpxml").exists()
        assert (cli_out / "delivery_reframe_manifest.json").exists()


class TestPMFeat022BroadcastQcAndClearances:
    """Verifies PM-FEAT-022: Broadcast Trafficking, Loudness, PSE Flash-Safety & Clearances."""

    def test_loudness_pse_safety_and_clearances(self, tmp_path):
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import BroadcastLoudnessStandard, ClearanceCategory, QcVerdictStatus
        from omni_director.tools.broadcast_qc import (
            evaluate_scene_pse_safety,
            export_broadcast_qc_bundle,
            synthesize_rights_clearances,
            validate_loudness_target,
        )

        # Loudness validation (ATSC A/85 & EBU R128)
        atsc = validate_loudness_target(None, BroadcastLoudnessStandard.ATSC_A85)
        assert atsc.target_integrated_lufs == -24.0
        assert atsc.verdict == QcVerdictStatus.PASS

        ebu = validate_loudness_target(None, BroadcastLoudnessStandard.EBU_R128)
        assert ebu.target_integrated_lufs == -23.0
        assert ebu.verdict == QcVerdictStatus.PASS

        # PSE flash-safety: nominal vs simulated > 3.0 Hz strobe
        nom_pse = evaluate_scene_pse_safety(IKEA_ASMR_BIBLE.scenes[0])
        assert nom_pse.verdict == QcVerdictStatus.PASS
        assert nom_pse.max_flash_frequency_hz <= 3.0

        bad_pse = evaluate_scene_pse_safety("8hz strobe red strobe camera flash burst across frame")
        assert bad_pse.verdict == QcVerdictStatus.FAIL
        assert bad_pse.max_flash_frequency_hz > 3.0

        # Rights clearances (includes aerial FAA waiver when drone spec attached)
        clearances = synthesize_rights_clearances(IKEA_ASMR_BIBLE)
        categories = {r.category for r in clearances}
        assert {
            ClearanceCategory.TALENT_USAGE,
            ClearanceCategory.MUSIC_SYNC_MASTER,
            ClearanceCategory.BRAND_TRADEMARK_IP,
            ClearanceCategory.LOCATION_PERMIT,
        } <= categories

        exported = export_broadcast_qc_bundle(IKEA_ASMR_BIBLE, tmp_path)
        exported_filenames = {Path(p).name for p in exported.values()}
        for fname in (
            "broadcast_qc_certificate.md",
            "rights_clearance_matrix.csv",
            "broadcast_qc_manifest.json",
        ):
            assert fname in exported_filenames
            assert (tmp_path / fname).exists()

    def test_domain_broadcast_qc_all_6_archetypes(self):
        from omni_director.presets import DOMAIN_ARCHETYPES, get_domain_broadcast_qc_spec
        from omni_director.schemas import MasterBroadcastQcSpec, QcVerdictStatus

        for domain in DOMAIN_ARCHETYPES:
            spec = get_domain_broadcast_qc_spec(domain)
            assert isinstance(spec, MasterBroadcastQcSpec)
            assert spec.overall_verdict == QcVerdictStatus.PASS
            assert len(spec.clearance_records) >= 4
            assert "[BROADCAST_QC:" in spec.prompt_token

    def test_prompt_auditor_and_healing_broadcast_qc_rule_4(self):
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import QcVerdictStatus
        from omni_director.tools.broadcast_qc import synthesize_default_scene_qc
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt, heal_omni_scene_prompt

        scene = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        good_qc = synthesize_default_scene_qc(scene)
        scene.broadcast_qc = good_qc

        healed = heal_omni_scene_prompt(scene)
        patches = healed.audit.details.get("healing_history", {}).get("applied_patches", [])
        assert "broadcast_qc" in patches
        assert "[BROADCAST_QC:" in healed.healed_prompt

        audit_ok = audit_omni_scene_prompt(healed.healed)
        assert audit_ok.details.get("broadcast_qc_compliant") is True

        # Simulated PSE FAIL triggers Broadcast QC Rule 4 violation
        bad_qc = good_qc.model_copy(deep=True)
        bad_qc.overall_verdict = QcVerdictStatus.FAIL
        scene_bad = scene.model_copy(deep=True)
        scene_bad.broadcast_qc = bad_qc
        audit_bad = audit_omni_scene_prompt(scene_bad)
        assert audit_bad.details.get("broadcast_qc_compliant") is False

    def test_html_and_cli_broadcast_qc_export(self, tmp_path):
        from omni_director.cli import handle_export
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.tools.html_compiler import compile_storyboard_html

        html = compile_storyboard_html(IKEA_ASMR_BIBLE, tmp_path / "html").read_text(encoding="utf-8")
        assert 'id="btn-qc-animatic"' in html
        assert 'id="animatic-qc-hud"' in html
        assert "e.key === 'q' || e.key === 'Q'" in html

        cli_out = tmp_path / "cli_qc"
        assert handle_export(["--preset", "ikea-asmr", "--format", "qc", "--output-dir", str(cli_out)]) == 0
        assert (cli_out / "broadcast_qc_certificate.md").exists()
        assert (cli_out / "rights_clearance_matrix.csv").exists()
        assert (cli_out / "broadcast_qc_manifest.json").exists()


class TestV211ProductCouncilIntegration:
    """Verifies PM inspection covers all 22 features and Product Council passes >= 90/100."""

    def test_pm_22_features_and_council_golden_preset_pass(self, tmp_path):
        from omni_director.agents.council import ProductCouncilOrchestrator, ProductManagerAgent
        from omni_director.presets import IKEA_ASMR_BIBLE, SEPHORA_PULSE_BIBLE
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html

        pm = ProductManagerAgent()
        proposals = pm.inspect_product(IKEA_ASMR_BIBLE)
        feat_ids = {p.feature_id for p in proposals}
        assert len(proposals) >= 22
        assert "PM-FEAT-021" in feat_ids
        assert "PM-FEAT-022" in feat_ids

        council = ProductCouncilOrchestrator()
        for idx, preset_bible in enumerate((IKEA_ASMR_BIBLE, SEPHORA_PULSE_BIBLE)):
            out_dir = tmp_path / f"preset_{idx}"
            bundle = ProductionBundle(
                bible=preset_bible,
                storyboard_html_path="",
                bundle_json_path="",
                visual_plates={},
                audit_reports=[],
            )
            compile_storyboard_html(bundle, out_dir)
            report = council.convene_council(bible=preset_bible, bundle=bundle, output_dir=out_dir)
            assert report.version in ("2.15.0", "2.16.0", "2.17.0", "2.18.0", "2.19.0", "2.20.0", "2.21.0", "2.22.0", "2.23.0", "2.24.0", "2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
            assert report.passed is True
            assert report.critical_findings_count == 0
            assert report.overall_score >= 90.0



class TestV212PMFeat023And024ContinuityAndClientReview:
    """Verifies v2.12.0 PM-FEAT-023 (180-deg Continuity & Blocking) and PM-FEAT-024 (Client Review & Signoff Gate)."""

    def test_continuity_blocking_schemas_and_180_axis_validation(self):
        import csv
        import io
        import json
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            IKEA_ASMR_BIBLE,
            get_domain_continuity_blocking_spec,
        )
        from omni_director.schemas import (
            CameraAxisPlacement,
            ContinuityManifest,
            EditorialCutType,
            InterSceneCutCheckSpec,
            MasterContinuityBlockingSpec,
            MasterProductionBible,
            RegimeType,
            SceneBlocking,
            SceneBlockingSpec,
            ScenePromptSpec,
            ScreenDirection,
            ShotScaleSize,
            StageBlockingEntity,
        )
        from omni_director.tools.continuity_blocking import (
            evaluate_180_axis_and_30_rule,
            generate_blocking_floorplan_svg,
            generate_continuity_log_csv,
            generate_continuity_manifest_json,
        )

        # Verify schema aliases
        assert ContinuityManifest is MasterContinuityBlockingSpec
        assert SceneBlocking is SceneBlockingSpec

        entity = StageBlockingEntity(
            entity_id="hero_1",
            label="Hero Subject",
            role="talent",
            x_meters=-1.2,
            y_meters=0.5,
            facing_deg=90.0,
            eyeline_deg=12.0,
            motion_dx_meters=2.0,
            motion_dy_meters=0.0,
            screen_direction=ScreenDirection.LEFT_TO_RIGHT,
        )
        cam_a = CameraAxisPlacement(
            camera_id="CAM_A",
            x_meters=-2.0,
            y_meters=-3.5,
            aim_azimuth_deg=80.0,
            fov_deg=48.0,
            focal_length_mm=35,
            axis_side="A_SIDE",
        )
        blk_1 = SceneBlockingSpec(
            scene_index=1,
            scene_title="Opening Wide",
            screen_direction=ScreenDirection.LEFT_TO_RIGHT,
            shot_scale=ShotScaleSize.WS,
            cut_type_in=EditorialCutType.HARD_CUT,
            line_of_action_deg=0.0,
            axis_side="A_SIDE",
            eyeline_angle_deg=12.0,
            one_eighty_lock_ok=True,
            color_temp_kelvin=5200,
            camera=cam_a,
            entities=[entity],
        )

        # Verify ScenePromptSpec & MasterProductionBible alias wiring
        sc_alias_1 = ScenePromptSpec(
            scene_index=1,
            scene_title="Alias Check",
            regime=RegimeType.REGIME_1_ATMOSPHERIC,
            timestamp_range="00:00 - 00:08",
            omni_prose_prompt="Wide 35mm shot.",
            continuity_blocking=blk_1,
        )
        assert sc_alias_1.blocking_spec is not None
        assert sc_alias_1.continuity_blocking is sc_alias_1.blocking_spec
        assert sc_alias_1.blocking is sc_alias_1.blocking_spec

        manifest_alias = MasterContinuityBlockingSpec(
            project_title="Alias Test",
            scene_blockings=[blk_1],
        )
        bible_alias = MasterProductionBible(
            project_title="Alias Bible",
            logline="Test logline",
            creative_regime=RegimeType.REGIME_1_ATMOSPHERIC,
            storytelling_mode=IKEA_ASMR_BIBLE.storytelling_mode,
            aspect_ratio=IKEA_ASMR_BIBLE.aspect_ratio,
            environment=IKEA_ASMR_BIBLE.environment,
            camera_rig=IKEA_ASMR_BIBLE.camera_rig,
            sonic_blueprint=IKEA_ASMR_BIBLE.sonic_blueprint,
            master_bgm=IKEA_ASMR_BIBLE.master_bgm,
            nano_banana_assets=IKEA_ASMR_BIBLE.nano_banana_assets,
            scenes=[sc_alias_1],
            continuity_blocking=manifest_alias,
        )
        assert bible_alias.master_continuity_blocking is not None
        assert bible_alias.continuity_blocking is bible_alias.master_continuity_blocking
        assert bible_alias.blocking_floorplan is bible_alias.master_continuity_blocking

        # 1. Valid compliant cut
        blk_good = SceneBlockingSpec(
            scene_index=2,
            scene_title="Compliant Medium",
            screen_direction=ScreenDirection.LEFT_TO_RIGHT,
            shot_scale=ShotScaleSize.MS,
            cut_type_in=EditorialCutType.MATCH_ON_ACTION,
            axis_side="A_SIDE",
            color_temp_kelvin=5600,
            camera=CameraAxisPlacement(
                camera_id="CAM_B",
                x_meters=1.5,
                y_meters=-2.8,
                aim_azimuth_deg=125.0,
                focal_length_mm=50,
                axis_side="A_SIDE",
            ),
        )
        chk_ok = evaluate_180_axis_and_30_rule(blk_1, blk_good, prev_kelvin=5200, next_kelvin=5600)
        assert isinstance(chk_ok, InterSceneCutCheckSpec)
        assert chk_ok.axis_preserved is True
        assert chk_ok.thirty_degree_rule_ok is True
        assert chk_ok.kelvin_continuity_ok is True
        assert chk_ok.passed is True
        assert chk_ok.violations == []

        # 2. 180-degree axis crossing violation
        blk_180_cross = blk_good.model_copy(deep=True)
        blk_180_cross.axis_side = "B_SIDE"
        blk_180_cross.camera.axis_side = "B_SIDE"
        blk_180_cross.camera.aim_azimuth_deg = 260.0
        chk_180 = evaluate_180_axis_and_30_rule(blk_1, blk_180_cross, prev_kelvin=5200, next_kelvin=5400)
        assert chk_180.axis_preserved is False
        assert chk_180.passed is False
        assert any("180-degree axis" in v for v in chk_180.violations)

        # 3. 30-degree rule jump-cut violation (same shot scale, < 30 deg delta)
        blk_30_prev = blk_good.model_copy(deep=True)
        blk_30_next = blk_good.model_copy(deep=True)
        blk_30_next.scene_index = 3
        blk_30_next.cut_type_in = EditorialCutType.HARD_CUT
        blk_30_next.camera.aim_azimuth_deg = blk_30_prev.camera.aim_azimuth_deg + 10.0
        chk_30 = evaluate_180_axis_and_30_rule(blk_30_prev, blk_30_next, prev_kelvin=5600, next_kelvin=5600)
        assert chk_30.thirty_degree_rule_ok is False
        assert chk_30.passed is False
        assert any("30-degree rule" in v for v in chk_30.violations)

        # 4. >1500K color temperature shift violation
        chk_kelvin = evaluate_180_axis_and_30_rule(blk_1, blk_good, prev_kelvin=3200, next_kelvin=5600)
        assert chk_kelvin.kelvin_continuity_ok is False
        assert chk_kelvin.kelvin_delta_k == 2400.0
        assert chk_kelvin.passed is False
        assert any("Kelvin" in v for v in chk_kelvin.violations)

        # Export helpers (SVG, CSV, JSON)
        svg = generate_blocking_floorplan_svg(IKEA_ASMR_BIBLE)
        assert "<svg " in svg
        assert "180° LINE OF ACTION" in svg
        assert "OVERHEAD BLOCKING FLOORPLAN" in svg

        csv_text = generate_continuity_log_csv(IKEA_ASMR_BIBLE)
        rows = list(csv.reader(io.StringIO(csv_text)))
        assert rows[0][:5] == ["scene_index", "scene_title", "screen_direction", "shot_scale", "cut_type_in"]
        assert len(rows) == 1 + len(IKEA_ASMR_BIBLE.scenes)

        manifest_json = json.loads(generate_continuity_manifest_json(IKEA_ASMR_BIBLE))
        assert manifest_json["continuity_passed"] is True
        assert len(manifest_json["scene_blockings"]) == len(IKEA_ASMR_BIBLE.scenes)

        # Verify across all 6 domain archetypes
        for domain in DOMAIN_ARCHETYPES:
            spec = get_domain_continuity_blocking_spec(domain)
            assert isinstance(spec, MasterContinuityBlockingSpec)
            assert spec.overall_continuity_score >= 90.0
            assert spec.axis_violations_count == 0
            assert spec.continuity_passed is True
            assert "[CONTINUITY_AXIS:" in spec.prompt_token

    def test_client_review_schemas_nle_markers_and_delta_compilation(self):
        import csv
        import io
        import json
        import xml.etree.ElementTree as ET
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            IKEA_ASMR_BIBLE,
            get_domain_client_review_spec,
        )
        from omni_director.schemas import (
            ClientReviewManifest,
            MarkerColorTag,
            MasterClientReviewSpec,
            MasterProductionBible,
            RegimeType,
            ReviewAnnotationSpec,
            ReviewApprovalStatus,
            ReviewerRole,
            ReviewPinCoordinate,
            ScenePromptSpec,
            SceneReviewSignoffSpec,
            SceneReviewSpec,
        )
        from omni_director.tools.review_notes import (
            compile_review_note_to_delta,
            generate_client_signoff_md,
            generate_frameio_review_json,
            generate_resolve_marker_edl,
            generate_review_fcpxml_markers,
            generate_review_notes_csv,
        )

        # Verify schema aliases
        assert ClientReviewManifest is MasterClientReviewSpec
        assert SceneReviewSpec is SceneReviewSignoffSpec

        pin = ReviewPinCoordinate(x_norm=0.42, y_norm=0.38, radius_norm=0.05)
        note = ReviewAnnotationSpec(
            note_id="REV-TEST-01",
            scene_index=1,
            timecode_smpte="00:00:02:12",
            timecode_sec=2.5,
            frame_number=60,
            reviewer_role=ReviewerRole.CLIENT_BRAND,
            reviewer_name="Brand Creative Director",
            marker_color=MarkerColorTag.AMBER,
            comment="Warm key light on hero packaging by +200K",
            target_parameter="lighting",
            resolved=True,
            blocking_gate=False,
            pin=pin,
        )
        delta = compile_review_note_to_delta(note, IKEA_ASMR_BIBLE.scenes[0])
        assert "Review Edit Delta" in delta
        assert "00:00:02:12" in delta
        assert "(0.42, 0.38)" in delta
        assert "<image_1>" in delta
        note.compiled_edit_delta = delta

        sr = SceneReviewSignoffSpec(
            scene_index=1,
            scene_title=IKEA_ASMR_BIBLE.scenes[0].scene_title,
            revision=1,
            approval_status=ReviewApprovalStatus.APPROVED,
            annotations=[note],
        )
        assert sr.open_notes_count == 0
        assert sr.resolved_notes_count == 1

        # Verify ScenePromptSpec & MasterProductionBible alias wiring
        sc_alias = ScenePromptSpec(
            scene_index=1,
            scene_title="Review Alias",
            regime=RegimeType.REGIME_1_ATMOSPHERIC,
            timestamp_range="00:00 - 00:08",
            omni_prose_prompt="Wide shot.",
            review_spec=sr,
        )
        assert sc_alias.review_signoff is sr
        assert sc_alias.review_spec is sr
        assert sc_alias.client_review is sr

        master_review = MasterClientReviewSpec(
            project_title="Review Alias Bible",
            scene_reviews=[sr],
        )
        assert master_review.ready_for_live_render is True
        bible_alias = MasterProductionBible(
            project_title="Review Alias Bible",
            logline="Test logline",
            creative_regime=RegimeType.REGIME_1_ATMOSPHERIC,
            storytelling_mode=IKEA_ASMR_BIBLE.storytelling_mode,
            aspect_ratio=IKEA_ASMR_BIBLE.aspect_ratio,
            environment=IKEA_ASMR_BIBLE.environment,
            camera_rig=IKEA_ASMR_BIBLE.camera_rig,
            sonic_blueprint=IKEA_ASMR_BIBLE.sonic_blueprint,
            master_bgm=IKEA_ASMR_BIBLE.master_bgm,
            nano_banana_assets=IKEA_ASMR_BIBLE.nano_banana_assets,
            scenes=[sc_alias],
            client_review=master_review,
        )
        assert bible_alias.master_client_review is master_review
        assert bible_alias.client_review is master_review
        assert bible_alias.review_manifest is master_review

        # NLE Marker EDL, FCPXML, Frame.io JSON, CSV, and Markdown Signoff
        edl = generate_resolve_marker_edl(IKEA_ASMR_BIBLE)
        assert "FCM: NON-DROP FRAME" in edl
        assert "* LOC:" in edl

        fcpxml = generate_review_fcpxml_markers(IKEA_ASMR_BIBLE)
        assert "<marker " in fcpxml
        root = ET.fromstring(fcpxml)
        assert root.tag == "fcpxml"
        assert len(root.findall(".//marker")) >= len(IKEA_ASMR_BIBLE.scenes)

        frameio = json.loads(generate_frameio_review_json(IKEA_ASMR_BIBLE))
        assert frameio["schema_format"] == "frameio_review_v4_compatible"
        assert frameio["ready_for_live_render"] is True
        assert len(frameio["comments"]) >= len(IKEA_ASMR_BIBLE.scenes)

        csv_text = generate_review_notes_csv(IKEA_ASMR_BIBLE)
        rows = list(csv.reader(io.StringIO(csv_text)))
        assert rows[0][:4] == ["note_id", "scene_index", "scene_title", "timecode_smpte"]
        assert len(rows) >= 1 + len(IKEA_ASMR_BIBLE.scenes)

        md = generate_client_signoff_md(IKEA_ASMR_BIBLE)
        assert "# Client Review & Stakeholder Signoff Report:" in md
        assert "READY FOR LIVE RENDER" in md

        # Verify across all 6 domain archetypes
        for domain in DOMAIN_ARCHETYPES:
            spec = get_domain_client_review_spec(domain)
            assert isinstance(spec, MasterClientReviewSpec)
            assert spec.ready_for_live_render is True
            assert spec.unresolved_blockers == 0
            assert "[REVIEW_GATE:" in spec.prompt_token

    def test_prompt_auditor_continuity_review_and_clean_prose(self):
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import InterSceneCutCheckSpec, ReviewApprovalStatus
        from omni_director.tools.continuity_blocking import synthesize_scene_blocking
        from omni_director.tools.prompt_auditor import (
            audit_bible_inter_scene_continuity,
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )
        from omni_director.tools.review_notes import synthesize_scene_review_signoff

        scene = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        good_blocking = synthesize_scene_blocking(scene, scene_index=scene.scene_index, domain="architectural_sanctuary")
        good_review = synthesize_scene_review_signoff(scene, scene_index=scene.scene_index, domain="architectural_sanctuary")

        # 1. String prompt token recognition
        token_prompt = (
            "Wide 35mm tracking shot at 1.0x real-time speed with rigid ash flooring, "
            "tactile acoustic foley click, "
            f"{good_blocking.prompt_token} {good_review.prompt_token}"
        )
        audit_tokens = audit_omni_scene_prompt(token_prompt)
        assert audit_tokens.details.get("continuity_blocking_compliant") is True
        assert audit_tokens.details.get("review_gate_compliant") is True
        assert audit_tokens.continuity_blocking_compliant is True
        assert audit_tokens.review_gate_compliant is True

        # 2. Failed 180-degree axis lock & CHANGES_REQUESTED flagged
        bad_blocking = good_blocking.model_copy(deep=True)
        bad_blocking.one_eighty_lock_ok = False
        bad_review = good_review.model_copy(deep=True)
        bad_review.approval_status = ReviewApprovalStatus.CHANGES_REQUESTED

        scene_bad = scene.model_copy(deep=True)
        scene_bad.blocking_spec = bad_blocking
        scene_bad.review_signoff = bad_review
        audit_bad = audit_omni_scene_prompt(scene_bad)
        assert audit_bad.continuity_blocking_compliant is False
        assert audit_bad.details.get("continuity_blocking_compliant") is False
        assert audit_bad.review_gate_compliant is False
        assert audit_bad.details.get("review_gate_compliant") is False

        # 3. Self-healing via heal_omni_scene_prompt
        scene_to_heal = scene.model_copy(deep=True)
        scene_to_heal.blocking_spec = bad_blocking
        scene_to_heal.review_signoff = None
        healed = heal_omni_scene_prompt(
            scene_to_heal,
            blocking_spec=good_blocking,
            review_signoff=good_review,
        )
        assert "[CONTINUITY_AXIS:" in healed.healed_prompt
        assert "[REVIEW_GATE:" in healed.healed_prompt
        assert healed.audit.continuity_blocking_compliant is True
        assert healed.audit.review_gate_compliant is True

        # 4. Inter-scene bible continuity audit
        checks = audit_bible_inter_scene_continuity(IKEA_ASMR_BIBLE)
        assert len(checks) == max(0, len(IKEA_ASMR_BIBLE.scenes) - 1)
        assert all(isinstance(c, InterSceneCutCheckSpec) and c.passed for c in checks)

        # 5. Clean Omni prompt strips machine tokens but preserves natural prose and audio cues
        dirty_prose = (
            "Sunlit Scandinavian apartment at 1.0x real-time speed. "
            "[Dialogue: Whispered voiceover] [SFX: Crisp wooden dowel click] "
            "[Ambience: Quiet morning room tone] [Music: Minimalist cello] "
            "[DOF: f/2.8 focus=2.5m] [REFRAME: 16:9->9:16] "
            f"{good_blocking.prompt_token} {good_review.prompt_token}"
        )
        clean_prose = compile_clean_omni_prompt(dirty_prose)
        assert "[CONTINUITY_AXIS:" not in clean_prose
        assert "[REVIEW_GATE:" not in clean_prose
        assert "[DOF:" not in clean_prose
        assert "[REFRAME:" not in clean_prose
        assert "Sunlit Scandinavian apartment at 1.0x real-time speed." in clean_prose
        assert "[Dialogue: Whispered voiceover]" in clean_prose
        assert "[SFX: Crisp wooden dowel click]" in clean_prose
        assert "[Ambience: Quiet morning room tone]" in clean_prose
        assert "[Music: Minimalist cello]" in clean_prose

    def test_cli_export_and_nle_all_includes_continuity_and_review(self, tmp_path):
        from omni_director.agents.agent import DirectorPipeline
        from omni_director.cli import handle_export
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.telemetry import RuntimeTelemetry, verify_bundle_checksums
        from omni_director.tools.nle_export import export_all_nle_artifacts

        expected_8_files = (
            "continuity_log.csv",
            "blocking_floorplan.svg",
            "continuity_manifest.json",
            "review_markers.edl",
            "review_markers.fcpxml",
            "review_notes_frameio.json",
            "review_notes.csv",
            "client_signoff_report.md",
        )

        # --format continuity
        cont_dir = tmp_path / "cli_continuity"
        assert handle_export(["--preset", "ikea-asmr", "--format", "continuity", "--output-dir", str(cont_dir)]) == 0
        for fname in expected_8_files[:3]:
            assert (cont_dir / fname).is_file()

        # --format review
        rev_dir = tmp_path / "cli_review"
        assert handle_export(["--preset", "ikea-asmr", "--format", "review", "--output-dir", str(rev_dir)]) == 0
        for fname in expected_8_files[3:]:
            assert (rev_dir / fname).is_file()

        # --format all
        all_dir = tmp_path / "cli_all"
        assert handle_export(["--preset", "ikea-asmr", "--format", "all", "--output-dir", str(all_dir)]) == 0
        for fname in expected_8_files:
            assert (all_dir / fname).is_file()

        # Granular flags
        gran_dir = tmp_path / "cli_granular"
        assert handle_export([
            "--preset", "ikea-asmr",
            "--format", "edl",
            "--continuity-csv",
            "--blocking-svg",
            "--continuity-json",
            "--review-edl",
            "--review-fcpxml",
            "--review-json",
            "--review-csv",
            "--signoff-md",
            "--output-dir", str(gran_dir),
        ]) == 0
        for fname in expected_8_files:
            assert (gran_dir / fname).is_file()

        # Full pipeline bundle + export_all_nle_artifacts + verify_bundle_checksums
        bundle_dir = tmp_path / "full_bundle"
        pipeline = DirectorPipeline()
        pipeline.run(
            preset_name="ikea-asmr",
            output_dir=str(bundle_dir),
            dry_run=True,
            render_video=False,
        )
        exported = export_all_nle_artifacts(IKEA_ASMR_BIBLE, bundle_dir)
        exported_names = {Path(p).name for p in exported.values()}
        for fname in expected_8_files:
            assert fname in exported_names
            assert (bundle_dir / fname).is_file()

        RuntimeTelemetry(project_title=IKEA_ASMR_BIBLE.project_title).write_manifest(bundle_dir)
        is_valid, errors = verify_bundle_checksums(bundle_dir)
        assert is_valid is True, f"Bundle checksum verification failed: {errors}"
        assert errors == []

    def test_continuous_mode_propagation_and_live_render_review_gate(self, tmp_path):
        from omni_director.agents.agent import (
            CreativeDirectorAgent,
            DirectorPipeline,
            OmniVideoRenderAgent,
        )
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import (
            MasterClientReviewSpec,
            ReviewApprovalStatus,
            StorytellingMode,
        )

        # 1. CreativeDirectorAgent respects continuous_mode=True
        director = CreativeDirectorAgent()
        dir_ctx = director.run({
            "raw_prompt": "A serene architectural light shift moving across a quiet limestone courtyard.",
            "continuous_mode": True,
        })
        assert dir_ctx["bible"].storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN

        # 2. DirectorPipeline.run propagates continuous_mode=True
        pipeline = DirectorPipeline()
        bundle = pipeline.run(
            prompt="A continuous tracking shot through a sunlit botanical conservatory.",
            continuous_mode=True,
            output_dir=str(tmp_path / "continuous_run"),
            dry_run=True,
            render_video=False,
        )
        assert bundle.bible.storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN

        # 3. OmniVideoRenderAgent blocks live render when ready_for_live_render is False
        gated_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        gated_bible.master_client_review = MasterClientReviewSpec(
            project_title=gated_bible.project_title,
            overall_status=ReviewApprovalStatus.CHANGES_REQUESTED,
            blocking_notes_count=1,
            ready_for_live_render=False,
        )
        video_agent = OmniVideoRenderAgent()
        render_ctx = video_agent.run({
            "bible": gated_bible,
            "render_video": True,
            "dry_run": False,
            "audit_passed": True,
            "prompt_audits": [],
        })
        assert render_ctx["video_render_status"] == "blocked_by_client_review"
        assert render_ctx["rendered_videos"] == []

    def test_html_animatic_v212_huds_toolbar_ast_and_council_24_features(self, tmp_path):
        import ast
        import re
        from omni_director.agents.council import ProductCouncilOrchestrator, ProductManagerAgent
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html

        # 1. Python 3.11 AST validation for html_compiler.py & html_hud_v212.py
        for rel_path in (
            "omni_director/tools/html_compiler.py",
            "omni_director/tools/html_hud_v212.py",
        ):
            src_path = Path(rel_path)
            tree = ast.parse(src_path.read_text(encoding="utf-8"), filename=rel_path, feature_version=(3, 11))
            assert isinstance(tree, ast.Module)

        # 2. Compile HTML animatic & verify v2.12.0 toolbar, HUDs, hotkeys, Escape, and zero blocking dialogs
        out_dir = tmp_path / "html_v212"
        bundle = ProductionBundle(
            bible=IKEA_ASMR_BIBLE,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )
        html_path = compile_storyboard_html(bundle, out_dir)
        html = html_path.read_text(encoding="utf-8")

        for selector_id in (
            "dept-group-camera",
            "dept-group-delivery",
            "animatic-blocking-hud",
            "btn-blocking-animatic",
            "blocking-floorplan-svg",
            "animatic-review-hud",
            "btn-review-animatic",
            "review-pin-stage",
        ):
            assert f'id="{selector_id}"' in html, f"Missing HTML element #{selector_id}"

        assert "e.key === 'w' || e.key === 'W'" in html
        assert "e.key === 'n' || e.key === 'N'" in html
        assert "if (isBlockingHUDOpen) toggleBlockingHUD();" in html
        assert "if (isReviewHUDOpen) toggleReviewHUD();" in html

        # Zero blocking native browser dialogs
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html)

        # Zero duplicate e.key bindings inside keydown listener
        keydown_match = re.search(
            r"window\.addEventListener\('keydown'.*?document\.addEventListener\('DOMContentLoaded'",
            html,
            re.DOTALL,
        )
        assert keydown_match is not None
        keydown_block = keydown_match.group(0)
        bound_keys = re.findall(r"e\.key\s*===\s*'([^']+)'", keydown_block)
        assert len(bound_keys) == len(set(bound_keys)), f"Duplicate e.key bindings found: {bound_keys}"

        # 3. ProductManagerAgent (>= 30 proposals) & ProductCouncilOrchestrator (>= 90.0)
        pm = ProductManagerAgent()
        proposals = pm.inspect_product(IKEA_ASMR_BIBLE)
        feat_ids = {p.feature_id for p in proposals}
        assert len(proposals) >= 30
        assert "PM-FEAT-023" in feat_ids
        assert "PM-FEAT-024" in feat_ids
        assert "PM-FEAT-025" in feat_ids
        assert "PM-FEAT-026" in feat_ids
        assert "PM-FEAT-027" in feat_ids
        assert "PM-FEAT-028" in feat_ids

        council = ProductCouncilOrchestrator()
        report = council.convene_council(bible=IKEA_ASMR_BIBLE, bundle=bundle, output_dir=out_dir)
        assert report.version in ("2.15.0", "2.16.0", "2.17.0", "2.18.0", "2.19.0", "2.20.0", "2.21.0", "2.22.0", "2.23.0", "2.24.0", "2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert report.passed is True
        assert report.critical_findings_count == 0
        assert report.overall_score >= 90.0

    def test_v212_adversarial_edge_cases(self):
        import xml.etree.ElementTree as ET
        from omni_director.config import DirectorConfig
        from omni_director.presets import IKEA_ASMR_BIBLE, get_domain_continuity_blocking_spec
        from omni_director.schemas import (
            LightingRigSpec,
            MasterClientReviewSpec,
            MasterContinuityBlockingSpec,
            ProductionBundle,
            ReviewAnnotationSpec,
            ReviewApprovalStatus,
            SceneBlockingSpec,
            SceneReviewSignoffSpec,
            ShotScaleSize,
            StudioLightFixtureSpec,
        )
        from omni_director.tools.continuity_blocking import (
            synthesize_default_continuity_blocking,
            synthesize_scene_blocking,
        )
        from omni_director.tools.html_hud_v212 import build_v212_hud_bundle
        from omni_director.tools.omni_video import GeminiOmniVideoEngine
        from omni_director.tools.prompt_auditor import heal_omni_scene_prompt
        from omni_director.tools.review_notes import generate_review_fcpxml_markers

        # 1. PENDING_REVIEW gating & GeminiOmniVideoEngine direct live-render gate
        pending_spec = MasterClientReviewSpec(overall_status=ReviewApprovalStatus.PENDING_REVIEW)
        assert pending_spec.ready_for_live_render is False
        assert pending_spec.overall_approval_status == ReviewApprovalStatus.PENDING_REVIEW

        gated_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        gated_bible.master_client_review = pending_spec
        engine = GeminiOmniVideoEngine(DirectorConfig(dry_run=False))
        blocked_res = engine.render_production_scenes(gated_bible)
        assert len(blocked_res) == len(gated_bible.scenes)
        assert all(r["status"] == "blocked_by_client_review" for r in blocked_res)

        # 2. cct_kelvin fixture propagation into synthesize_default_continuity_blocking & domain presets
        kelvin_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        kelvin_bible.scenes[0].lighting_rig = LightingRigSpec(
            rig_name="Warm Tungsten Key",
            fixtures=[
                StudioLightFixtureSpec(fixture_id="KEY_01", cct_kelvin=3000),
                StudioLightFixtureSpec(fixture_id="FILL_01", cct_kelvin=3400),
            ],
        )
        synth_cont = synthesize_default_continuity_blocking(kelvin_bible)
        assert synth_cont.scene_blockings[0].color_temp_kelvin == 3200
        domain_cont = get_domain_continuity_blocking_spec(kelvin_bible)
        assert domain_cont.scene_blockings[0].color_temp_kelvin == 3200

        # 3. 30-degree fallback guarantees distinct ShotScaleSize when aim delta < 32 deg
        prev_blk = SceneBlockingSpec(scene_index=1, shot_scale=ShotScaleSize.MS)
        prev_blk.camera.aim_azimuth_deg = 90.0
        sc_same_scale = IKEA_ASMR_BIBLE.scenes[1].model_copy(deep=True)
        sc_same_scale.scene_index = 2
        sc_same_scale.scene_title = "Medium Shot Followup"
        sc_same_scale.omni_prose_prompt = "Medium shot MS tracking subject."
        next_blk = synthesize_scene_blocking(sc_same_scale, scene_index=2, prev_blocking=prev_blk)
        assert next_blk.shot_scale != prev_blk.shot_scale

        # 4. timecode_sec >= 5.0 FCPXML marker placement without modulo wrapping
        fcpxml_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        fcpxml_bible.scenes = fcpxml_bible.scenes[:2]
        fcpxml_bible.scenes[0].timestamp_range = "00:00 - 00:10"
        fcpxml_bible.scenes[1].timestamp_range = "00:10 - 00:20"
        note_s1 = ReviewAnnotationSpec(note_id="N-S1", scene_index=1, timecode_sec=7.5, comment="Note at 7.5s")
        note_s2 = ReviewAnnotationSpec(note_id="N-S2", scene_index=2, timecode_sec=12.5, comment="Note at 12.5s")
        fcpxml_bible.master_client_review = MasterClientReviewSpec(
            project_title="FCPXML Timing Test",
            scene_reviews=[
                SceneReviewSignoffSpec(scene_index=1, scene_title="S1", annotations=[note_s1]),
                SceneReviewSignoffSpec(scene_index=2, scene_title="S2", annotations=[note_s2]),
            ],
        )
        fcpxml_10s = generate_review_fcpxml_markers(fcpxml_bible, fps=24)
        root_10s = ET.fromstring(fcpxml_10s)
        markers_10s = root_10s.findall(".//marker")
        assert markers_10s[0].attrib["start"] == "180/24s"
        assert markers_10s[1].attrib["start"] == "60/24s"

        # Also check 5s fallback on MasterClientReviewSpec for scene 2 at 7.5s -> 60/24s
        fallback_review = MasterClientReviewSpec(
            project_title="Fallback 5s Review",
            scene_reviews=[
                SceneReviewSignoffSpec(scene_index=1, scene_title="S1", annotations=[]),
                SceneReviewSignoffSpec(
                    scene_index=2,
                    scene_title="S2",
                    annotations=[ReviewAnnotationSpec(note_id="N-FB", scene_index=2, timecode_sec=7.5, comment="Scene 2 at 7.5s")],
                ),
            ],
        )
        fcpxml_fb = generate_review_fcpxml_markers(fallback_review, fps=24)
        root_fb = ET.fromstring(fcpxml_fb)
        markers_fb = root_fb.findall(".//marker")
        assert markers_fb[1].attrib["start"] == "60/24s"

        # 5. </script> breakout escaping in html_hud_v212.py
        xss_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        xss_payload = "Shot </script><script>alert(1)</script>"
        xss_cont = synthesize_default_continuity_blocking(xss_bible)
        xss_cont.scene_blockings[0].scene_title = xss_payload
        xss_cont.scene_blockings[0].blocking_notes = xss_payload
        xss_bible.master_continuity_blocking = xss_cont
        xss_bible.master_client_review = MasterClientReviewSpec(
            project_title="XSS Escape Test",
            scene_reviews=[
                SceneReviewSignoffSpec(
                    scene_index=1,
                    scene_title=xss_payload,
                    annotations=[ReviewAnnotationSpec(note_id="XSS-1", scene_index=1, comment=xss_payload)],
                )
            ],
        )
        xss_bundle = ProductionBundle(bible=xss_bible, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[])
        hud = build_v212_hud_bundle(xss_bible, xss_bundle, {1: (0.0, 8.0)}, 32)
        js_lines = hud["js"].splitlines()
        blk_line = next(line for line in js_lines if "const BLOCKING_SCENES =" in line)
        rev_line = next(line for line in js_lines if "const REVIEW_STATE =" in line)
        assert "</script>" not in blk_line
        assert "<\\/script>" in blk_line
        assert "</script>" not in rev_line
        assert "<\\/script>" in rev_line

        # 6. .model_dump() / .model_validate() round-trip preservation
        cont_orig = MasterContinuityBlockingSpec(
            project_title="RoundTrip Continuity",
            overall_continuity_score=83.5,
            axis_violations_count=2,
        )
        cont_rt = MasterContinuityBlockingSpec.model_validate(cont_orig.model_dump())
        assert cont_rt.overall_continuity_score == 83.5
        assert cont_rt.axis_violations_count == 2

        rev_orig = MasterClientReviewSpec(
            project_title="RoundTrip Review",
            overall_status=ReviewApprovalStatus.CHANGES_REQUESTED,
            blocking_notes_count=3,
        )
        assert rev_orig.overall_approval_status == ReviewApprovalStatus.CHANGES_REQUESTED
        assert rev_orig.unresolved_blockers == 3
        rev_rt = MasterClientReviewSpec.model_validate(rev_orig.model_dump())
        assert rev_rt.overall_approval_status == ReviewApprovalStatus.CHANGES_REQUESTED
        assert rev_rt.unresolved_blockers == 3
        assert rev_rt.ready_for_live_render is False

        # 7. heal_omni_scene_prompt does NOT auto-synthesize APPROVED review_signoff when review_obj is None
        unreviewed_scene = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        unreviewed_scene.review_signoff = None
        unreviewed_scene.omni_prose_prompt = "Wide 35mm dolly shot at 1.0x real-time speed with oak table and foley click."
        healed_scene_out, healed_audit_out = heal_omni_scene_prompt(unreviewed_scene)
        assert healed_scene_out.review_signoff is None
        assert "[REVIEW_GATE:" not in healed_scene_out.omni_prose_prompt
        assert healed_audit_out.passed is True


class TestV213C2paProvenanceAndOnSetSafetyJsa:
    """Verifies v2.13.0 PM-FEAT-025 (C2PA Content Credentials & Likeness Disclosure), PM-FEAT-026 (On-Set Safety Risk JSA), and v2.12.0/v2.13.0 HUD & FDE fixes."""

    def test_pm_feat_025_c2pa_schemas_aliases_and_2026_lineage(self):
        from omni_director.presets import IKEA_ASMR_BIBLE, get_domain_c2pa_provenance_spec
        from omni_director.schemas import (
            C2paActionType,
            C2paAssertionActionSpec,
            C2paIngredientSpec,
            C2paManifest,
            C2paProvenanceSpec,
            DomainArchetype,
            LikenessConsentStatus,
            MasterC2paProvenanceSpec,
            MasterProductionBible,
            SceneC2paProvenanceSpec,
            ScenePromptSpec,
            SceneProvenanceSpec,
            SyntheticDisclosureTier,
            TalentLikenessRecordSpec,
        )
        from omni_director.tools.c2pa_provenance import (
            APPROVED_CORE_2026_MODELS,
            compute_prompt_lineage_digest,
            synthesize_default_c2pa_provenance,
            synthesize_scene_c2pa_provenance,
            verify_model_lineage_2026,
        )

        # Schema aliases
        assert C2paProvenanceSpec is MasterC2paProvenanceSpec
        assert C2paManifest is MasterC2paProvenanceSpec
        assert SceneProvenanceSpec is SceneC2paProvenanceSpec

        # 2026 Model Matrix verification (dynamic negative strings to avoid literal legacy identifiers)
        ok_valid, offending_valid = verify_model_lineage_2026(list(APPROVED_CORE_2026_MODELS))
        assert ok_valid is True
        assert offending_valid == []

        legacy_one = "gemini-" + "3." + "1-pro"
        legacy_two = "gemini-" + "2." + "5-flash"
        ok_bad, offending_bad = verify_model_lineage_2026(["gemini-4-argon", legacy_one, legacy_two, ""])
        assert ok_bad is False
        assert legacy_one in offending_bad
        assert legacy_two in offending_bad

        # Deterministic SHA-256 prompt lineage digest
        scene_a = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        digest_1 = compute_prompt_lineage_digest(scene_a)
        digest_2 = compute_prompt_lineage_digest(scene_a)
        assert len(digest_1) == 64
        assert digest_1 == digest_2

        scene_b = scene_a.model_copy(deep=True)
        scene_b.omni_prose_prompt = scene_b.omni_prose_prompt + " Additional dolly push."
        assert compute_prompt_lineage_digest(scene_b) != digest_1

        # Scene & Master synthesis + round-trip
        scene_prov = synthesize_scene_c2pa_provenance(scene_a, scene_index=1, bible=IKEA_ASMR_BIBLE)
        assert isinstance(scene_prov, SceneC2paProvenanceSpec)
        assert len(scene_prov.actions) == 4
        assert 1 <= len(scene_prov.ingredients) <= 3
        assert scene_prov.provenance_hash_sha256 == digest_1
        assert scene_prov.prompt_token.startswith("[C2PA_PROVENANCE:")

        master_prov = synthesize_default_c2pa_provenance(IKEA_ASMR_BIBLE)
        assert isinstance(master_prov, MasterC2paProvenanceSpec)
        assert master_prov.c2pa_spec_version == "2.1"
        assert master_prov.eu_ai_act_art50_compliant is True
        assert master_prov.manifest_signed is True
        assert len(master_prov.scene_provenances) == len(IKEA_ASMR_BIBLE.scenes)

        # Round-trip & ScenePromptSpec / MasterProductionBible bindings
        rt_scene_prov = SceneC2paProvenanceSpec.model_validate(scene_prov.model_dump())
        assert rt_scene_prov.provenance_hash_sha256 == digest_1
        rt_master_prov = MasterC2paProvenanceSpec.model_validate(master_prov.model_dump())
        assert rt_master_prov.manifest_id == master_prov.manifest_id

        bound_scene = scene_a.model_copy(deep=True)
        bound_scene.provenance_spec = rt_scene_prov
        assert bound_scene.c2pa_provenance is not None
        assert bound_scene.content_credentials.provenance_hash_sha256 == digest_1

        bound_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        bound_bible.master_c2pa_provenance = rt_master_prov
        assert bound_bible.c2pa_provenance is not None
        assert bound_bible.content_credentials is not None
        assert bound_bible.provenance_manifest is not None
        rt_bible = MasterProductionBible.model_validate(bound_bible.model_dump())
        assert rt_bible.master_c2pa_provenance is not None
        assert rt_bible.master_c2pa_provenance.c2pa_spec_version == "2.1"

        # Revoked consent validator sync
        revoked_rec = TalentLikenessRecordSpec(
            record_id="LIK-REV",
            character_name="Spokesperson",
            is_human_likeness=True,
            is_digital_replica=True,
            consent_status=LikenessConsentStatus.REVOKED,
        )
        revoked_scene = SceneC2paProvenanceSpec(scene_index=1, talent_likeness_records=[revoked_rec])
        assert revoked_scene.consent_gate_passed is False
        revoked_master = MasterC2paProvenanceSpec(scene_provenances=[revoked_scene])
        assert revoked_master.all_likeness_consents_verified is False
        assert revoked_master.sag_aftra_digital_replica_compliant is False

        # 6-domain calibrations
        expected_tiers = {
            DomainArchetype.AUTOMOTIVE_ROBOTICS: SyntheticDisclosureTier.HYBRID_ICVFX_ASSISTED,
            DomainArchetype.KINETIC_ACTION: SyntheticDisclosureTier.HYBRID_ICVFX_ASSISTED,
            DomainArchetype.LUXURY_FASHION: SyntheticDisclosureTier.VIRTUAL_DIGITAL_REPLICA,
            DomainArchetype.CULINARY_ASMR: SyntheticDisclosureTier.FULL_AI_SYNTHETIC,
            DomainArchetype.TECH_HARDWARE: SyntheticDisclosureTier.FULL_AI_SYNTHETIC,
            DomainArchetype.ARCHITECTURAL_SANCTUARY: SyntheticDisclosureTier.FULL_AI_SYNTHETIC,
        }
        for arch, exp_tier in expected_tiers.items():
            cal = get_domain_c2pa_provenance_spec(arch)
            assert cal.c2pa_spec_version == "2.1"
            assert cal.synthetic_tier == exp_tier
            assert cal.eu_ai_act_art50_compliant is True
            assert cal.prompt_token.startswith("[C2PA_PROVENANCE:")

    def test_pm_feat_025_auditor_healing_revoked_guard_stripping_and_exports(self, tmp_path):
        from omni_director.cli import handle_export
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import (
            C2paAssertionActionSpec,
            LikenessConsentStatus,
            SceneC2paProvenanceSpec,
            TalentLikenessRecordSpec,
        )
        from omni_director.telemetry import RuntimeTelemetry, verify_bundle_checksums
        from omni_director.tools.c2pa_provenance import export_c2pa_bundle
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )

        # 1. Missing/unverified C2PA auto-heals
        legacy_model = "gemini-" + "3." + "1-pro"
        unverified_c2pa = SceneC2paProvenanceSpec(
            scene_index=1,
            eu_ai_act_art50_compliant=False,
            actions=[C2paAssertionActionSpec(model_used=legacy_model)],
        )
        sc_heal = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        sc_heal.c2pa_provenance = unverified_c2pa
        sc_heal.omni_prose_prompt = "Wide 35mm dolly shot at 1.0x real-time speed with oak table and tactile foley click."

        pre_audit = audit_omni_scene_prompt(sc_heal)
        assert pre_audit.passed is False
        assert pre_audit.details["c2pa_provenance_compliant"] is False

        healed_sc, healed_audit = heal_omni_scene_prompt(sc_heal)
        assert healed_audit.passed is True
        assert "c2pa_provenance" in healed_audit.details["healing_history"]["applied_patches"]
        assert "[C2PA_PROVENANCE:" in healed_sc.omni_prose_prompt
        assert healed_sc.c2pa_provenance.eu_ai_act_art50_compliant is True

        # 2. compile_clean_omni_prompt strips [C2PA_PROVENANCE: ...] while preserving prose
        clean = compile_clean_omni_prompt(healed_sc.omni_prose_prompt)
        assert "[C2PA_PROVENANCE:" not in clean
        assert "35mm dolly shot" in clean
        assert "foley click" in clean

        # 3. Explicitly REVOKED likeness consent is NOT overridden by heal_omni_scene_prompt
        revoked_c2pa = SceneC2paProvenanceSpec(
            scene_index=1,
            talent_likeness_records=[
                TalentLikenessRecordSpec(
                    record_id="LIK-REV-01",
                    character_name="Talent Alpha",
                    is_human_likeness=True,
                    is_digital_replica=True,
                    consent_status=LikenessConsentStatus.REVOKED,
                )
            ],
        )
        sc_revoked = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        sc_revoked.c2pa_provenance = revoked_c2pa
        sc_revoked.omni_prose_prompt = "Wide 35mm dolly shot at 1.0x real-time speed with foley click."

        healed_rev_sc, rev_audit = heal_omni_scene_prompt(sc_revoked)
        assert rev_audit.passed is False
        assert any("REVOKED" in err for err in rev_audit.errors)
        assert healed_rev_sc.c2pa_provenance.consent_gate_passed is False
        assert healed_rev_sc.c2pa_provenance.talent_likeness_records[0].consent_status == LikenessConsentStatus.REVOKED

        # 4. Exporters, CLI --format c2pa, and checksum verification
        c2pa_dir = tmp_path / "c2pa_export"
        bundle_map = export_c2pa_bundle(IKEA_ASMR_BIBLE, c2pa_dir)
        assert set(bundle_map.keys()) == {"c2pa_json", "disclosure_md", "likeness_csv"}
        for fname in ("c2pa_manifest.json", "ai_disclosure_certificate.md", "likeness_consent_ledger.csv"):
            assert (c2pa_dir / fname).is_file()

        cli_dir = tmp_path / "cli_c2pa"
        assert handle_export(["--preset", "ikea-asmr", "--format", "c2pa", "--output-dir", str(cli_dir)]) == 0
        for fname in ("c2pa_manifest.json", "ai_disclosure_certificate.md", "likeness_consent_ledger.csv"):
            assert (cli_dir / fname).is_file()

        from omni_director.agents.agent import DirectorPipeline

        bundle_dir = tmp_path / "c2pa_bundle_chk"
        DirectorPipeline().run(preset_name="ikea-asmr", output_dir=str(bundle_dir), dry_run=True, render_video=False)
        export_c2pa_bundle(IKEA_ASMR_BIBLE, bundle_dir)
        RuntimeTelemetry(project_title=IKEA_ASMR_BIBLE.project_title).write_manifest(bundle_dir)
        is_valid, errors = verify_bundle_checksums(bundle_dir)
        assert is_valid is True, f"C2PA checksum verification failed: {errors}"
        assert errors == []

    def test_pm_feat_026_safety_schemas_physics_domains_auditor_and_exports(self, tmp_path):
        from omni_director.cli import handle_export
        from omni_director.presets import IKEA_ASMR_BIBLE, get_domain_safety_risk_spec
        from omni_director.schemas import (
            DomainArchetype,
            DroneFlightPathSpec,
            MasterProductionBible,
            MasterSafetyRiskSpec,
            MocoRigSpec,
            MotionControlRigType,
            RiskSeverityLevel,
            SafetyHazardCategory,
            SafetyHazardControlSpec,
            SafetyJsaManifest,
            SafetyRiskSpec,
            SafetySignoffStatus,
            SceneSafetyRiskSpec,
            SceneSafetySpec,
        )
        from omni_director.telemetry import RuntimeTelemetry, verify_bundle_checksums
        from omni_director.tools.nle_export import export_production_callsheet_md
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )
        from omni_director.tools.safety_risk import (
            assess_scene_hazards,
            calculate_kinetic_exclusion_zone_m,
            export_safety_bundle,
            synthesize_default_safety_risk_spec,
        )

        # Schema aliases
        assert SafetyRiskSpec is MasterSafetyRiskSpec
        assert SafetyJsaManifest is MasterSafetyRiskSpec
        assert SceneSafetySpec is SceneSafetyRiskSpec

        # Physics-based kinetic exclusion zone scaling (standard vs MoCo vs UAV)
        std_zone = calculate_kinetic_exclusion_zone_m(domain="architectural_sanctuary")
        assert std_zone == 4.0

        moco_fast = MocoRigSpec(rig_type=MotionControlRigType.RUSSIAN_ARM, max_velocity_mps=6.0)
        moco_zone = calculate_kinetic_exclusion_zone_m(moco_rig=moco_fast, domain="kinetic_action")
        assert moco_zone == 12.0
        assert moco_zone > std_zone

        drone_low = DroneFlightPathSpec(max_altitude_agl_m=15.0)
        drone_high = DroneFlightPathSpec(max_altitude_agl_m=40.0)
        uav_zone_low = calculate_kinetic_exclusion_zone_m(drone_flight=drone_low, domain="architectural_sanctuary")
        uav_zone_high = calculate_kinetic_exclusion_zone_m(drone_flight=drone_high, domain="architectural_sanctuary")
        assert uav_zone_low == 10.25
        assert uav_zone_high == 19.0
        assert uav_zone_high > uav_zone_low > std_zone

        # Scene & Master synthesis + round-trip + bindings
        scene_0 = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        scene_safety = assess_scene_hazards(scene_0, scene_index=1, domain="kinetic_action", bible=IKEA_ASMR_BIBLE)
        assert isinstance(scene_safety, SceneSafetyRiskSpec)
        assert len(scene_safety.hazards) >= 1
        assert scene_safety.max_exclusion_zone_m >= 10.0
        assert scene_safety.prompt_token.startswith("[SAFETY_JSA:")

        master_safety = synthesize_default_safety_risk_spec(IKEA_ASMR_BIBLE)
        assert isinstance(master_safety, MasterSafetyRiskSpec)
        assert master_safety.all_hazards_mitigated is True
        assert len(master_safety.scene_safety_specs) == len(IKEA_ASMR_BIBLE.scenes)

        rt_scene_safety = SceneSafetyRiskSpec.model_validate(scene_safety.model_dump())
        assert rt_scene_safety.max_exclusion_zone_m == scene_safety.max_exclusion_zone_m
        rt_master_safety = MasterSafetyRiskSpec.model_validate(master_safety.model_dump())
        assert rt_master_safety.jsa_document_id == master_safety.jsa_document_id

        bound_sc = scene_0.model_copy(deep=True)
        bound_sc.safety_spec = rt_scene_safety
        assert bound_sc.safety_risk is not None
        assert bound_sc.jsa_spec.max_exclusion_zone_m == rt_scene_safety.max_exclusion_zone_m

        bound_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        bound_bible.master_safety_risk = rt_master_safety
        assert bound_bible.safety_risk is not None
        assert bound_bible.safety_manifest is not None
        assert bound_bible.jsa_manifest is not None
        rt_bible = MasterProductionBible.model_validate(bound_bible.model_dump())
        assert rt_bible.master_safety_risk is not None

        # 6-domain calibrations
        expected_min_zones = {
            DomainArchetype.AUTOMOTIVE_ROBOTICS: 18.0,
            DomainArchetype.KINETIC_ACTION: 10.0,
            DomainArchetype.TECH_HARDWARE: 6.0,
            DomainArchetype.LUXURY_FASHION: 4.5,
            DomainArchetype.ARCHITECTURAL_SANCTUARY: 4.0,
            DomainArchetype.CULINARY_ASMR: 3.0,
        }
        for arch, min_z in expected_min_zones.items():
            cal = get_domain_safety_risk_spec(arch)
            assert cal.all_hazards_mitigated is True
            assert cal.signoff_status in (SafetySignoffStatus.CLEARED, SafetySignoffStatus.MITIGATED)
            assert cal.prompt_token.startswith("[SAFETY_JSA:")
            assert max(ss.max_exclusion_zone_m for ss in cal.scene_safety_specs) >= min_z

        # Auditor + heal_omni_scene_prompt on HOLD_REQUIRED / unmitigated critical hazard
        unmitigated_hazard = SafetyHazardControlSpec(
            hazard_id="HAZ-CRIT-01",
            category=SafetyHazardCategory.PYRO_ATMOSPHERIC_SFX,
            likelihood_score=4,
            severity_score=5,
            residual_risk_level=RiskSeverityLevel.CRITICAL,
            mitigation_verified=False,
        )
        assert unmitigated_hazard.risk_rating == 20
        assert unmitigated_hazard.risk_level == RiskSeverityLevel.CRITICAL
        assert unmitigated_hazard.signoff_status == SafetySignoffStatus.HOLD_REQUIRED

        hold_safety = SceneSafetyRiskSpec(scene_index=1, hazards=[unmitigated_hazard])
        assert hold_safety.signoff_status == SafetySignoffStatus.HOLD_REQUIRED

        sc_unsafe = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        sc_unsafe.safety_risk = hold_safety
        sc_unsafe.omni_prose_prompt = "Wide 35mm dolly shot at 1.0x real-time speed with oak table and foley click."

        pre_audit = audit_omni_scene_prompt(sc_unsafe)
        assert pre_audit.passed is False
        assert pre_audit.details["safety_risk_compliant"] is False

        healed_sc, healed_audit = heal_omni_scene_prompt(sc_unsafe)
        assert healed_audit.passed is True
        assert "safety_risk" in healed_audit.details["healing_history"]["applied_patches"]
        assert "[SAFETY_JSA:" in healed_sc.omni_prose_prompt
        assert healed_sc.safety_risk.signoff_status != SafetySignoffStatus.HOLD_REQUIRED

        # compile_clean_omni_prompt strips [SAFETY_JSA: ...]
        clean_prose = compile_clean_omni_prompt(healed_sc.omni_prose_prompt)
        assert "[SAFETY_JSA:" not in clean_prose
        assert "35mm dolly shot" in clean_prose
        assert "foley click" in clean_prose

        # Call sheet Section 5 On-Set Safety Summary
        callsheet = export_production_callsheet_md(IKEA_ASMR_BIBLE)
        assert "## 5. On-Set Safety & Emergency Bulletin Summary" in callsheet
        assert "Max Exclusion Zone" in callsheet
        assert "Emergency Radio Channel" in callsheet

        # Exporters, CLI --format safety, and verify_bundle_checksums
        safety_dir = tmp_path / "safety_export"
        safety_map = export_safety_bundle(IKEA_ASMR_BIBLE, safety_dir)
        assert set(safety_map.keys()) == {"safety_md", "safety_csv", "safety_json"}
        for fname in ("safety_bulletin.md", "safety_jsa_matrix.csv", "safety_risk_manifest.json"):
            assert (safety_dir / fname).is_file()

        cli_dir = tmp_path / "cli_safety"
        assert handle_export(["--preset", "ikea-asmr", "--format", "safety", "--output-dir", str(cli_dir)]) == 0
        for fname in ("safety_bulletin.md", "safety_jsa_matrix.csv", "safety_risk_manifest.json"):
            assert (cli_dir / fname).is_file()

        from omni_director.agents.agent import DirectorPipeline

        bundle_dir = tmp_path / "safety_bundle_chk"
        DirectorPipeline().run(preset_name="ikea-asmr", output_dir=str(bundle_dir), dry_run=True, render_video=False)
        export_safety_bundle(IKEA_ASMR_BIBLE, bundle_dir)
        RuntimeTelemetry(project_title=IKEA_ASMR_BIBLE.project_title).write_manifest(bundle_dir)
        is_valid, errors = verify_bundle_checksums(bundle_dir)
        assert is_valid is True, f"Safety checksum verification failed: {errors}"
        assert errors == []

    def test_v213_html_huds_v212_fixes_fde_secret_leak_council_and_refresh_telemetry(self, tmp_path):
        import json
        import re
        from omni_director.agents.council import ProductCouncilOrchestrator
        from omni_director.cli import handle_export
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import (
            CouncilFindingSeverity,
            MasterC2paProvenanceSpec,
            MasterSafetyRiskSpec,
            ProductionBundle,
            SceneC2paProvenanceSpec,
            SceneSafetyRiskSpec,
        )
        from omni_director.telemetry import verify_bundle_checksums
        from omni_director.tools.c2pa_provenance import export_c2pa_bundle
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.safety_risk import export_safety_bundle

        # 1. Compile HTML animatic with uppercase </SCRIPT> XSS payload to test escaping + HUDs + v2.12.0 fixes
        xss_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        xss_payload = "Shot </SCRIPT><SCRIPT>x()"
        xss_bible.master_c2pa_provenance = MasterC2paProvenanceSpec(
            project_title=xss_payload,
            scene_provenances=[SceneC2paProvenanceSpec(scene_index=1, scene_title=xss_payload)],
        )
        xss_bible.master_safety_risk = MasterSafetyRiskSpec(
            project_title=xss_payload,
            scene_safety_specs=[SceneSafetyRiskSpec(scene_index=1, scene_title=xss_payload)],
        )
        xss_out = tmp_path / "html_v213"
        xss_bundle = ProductionBundle(
            bible=xss_bible,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )
        html_path = compile_storyboard_html(xss_bundle, xss_out)
        html = html_path.read_text(encoding="utf-8")

        # Verify v2.13.0 HUD elements, SVGs, sticky shell, and Rule 7 row in .audit-drawer
        for selector_id in (
            "btn-c2pa-animatic",
            "animatic-c2pa-hud",
            "c2pa-lineage-svg",
            "btn-safety-animatic",
            "animatic-safety-hud",
            "safety-perimeter-svg",
        ):
            assert f'id="{selector_id}"' in html, f"Missing HTML element #{selector_id}"

        assert 'class="hud-sticky-shell"' in html
        assert "Mode B Extension Continuity" in html

        # Keybindings [Y], [Z], and Escape dismissal
        assert "e.key === 'y' || e.key === 'Y'" in html
        assert "e.key === 'z' || e.key === 'Z'" in html
        assert "if (isC2paHUDOpen) toggleC2paHUD();" in html
        assert "if (isSafetyHUDOpen) toggleSafetyHUD();" in html

        # Zero blocking dialogs & zero duplicate e.key bindings
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html)
        keydown_match = re.search(
            r"window\.addEventListener\('keydown'.*?document\.addEventListener\('DOMContentLoaded'",
            html,
            re.DOTALL,
        )
        assert keydown_match is not None
        bound_keys = re.findall(r"e\.key\s*===\s*'([^']+)'", keydown_match.group(0))
        assert len(bound_keys) == len(set(bound_keys)), f"Duplicate e.key bindings found: {bound_keys}"

        # Case-insensitive </SCRIPT> escaping in C2PA_STATE, SAFETY_STATE, and BIBLE_DATA
        c2pa_line = next(line for line in html.splitlines() if "const C2PA_STATE =" in line)
        safety_line = next(line for line in html.splitlines() if "const SAFETY_STATE =" in line)
        assert not re.search(r"</script>", c2pa_line, re.IGNORECASE)
        assert r"<\/SCRIPT>" in c2pa_line
        assert not re.search(r"</script>", safety_line, re.IGNORECASE)
        assert r"<\/SCRIPT>" in safety_line

        # v2.12.0 fixes present in compiled JS: _buildDynamicReviewFCPXML real duration & _buildDynamicReviewMD pipe escaping
        assert "const clipDurSec = Math.max(1, Math.round(endSec - startSec));" in html
        assert "replace(/\\|/g, '\\\\|')" in html

        # 2. FDE SECRET_PATTERN leak detection emits CRITICAL finding on synthetic key in telemetry.json
        leak_dir = tmp_path / "leak_check"
        clean_bundle = ProductionBundle(
            bible=IKEA_ASMR_BIBLE,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )
        compile_storyboard_html(clean_bundle, leak_dir)
        synthetic_secret = "AIza" + "SyDummyLeakTestKey1234567890abcdef"
        (leak_dir / "telemetry.json").write_text(
            json.dumps({"project_title": IKEA_ASMR_BIBLE.project_title, "leaked_token": synthetic_secret}),
            encoding="utf-8",
        )
        orchestrator = ProductCouncilOrchestrator()
        fde_res = orchestrator._review_fde(bible=IKEA_ASMR_BIBLE, bundle=clean_bundle, output_dir=leak_dir)
        assert any(
            f.severity == CouncilFindingSeverity.CRITICAL and f.category == "telemetry_secret_leak"
            for f in fde_res.findings
        )

        # 3. CLI `omni export --format all --refresh-telemetry` + verify_bundle_checksums + full Council >= 90.0
        from omni_director.agents.agent import DirectorPipeline

        refresh_dir = tmp_path / "refresh_all"
        DirectorPipeline().run(
            preset_name="ikea-asmr",
            output_dir=str(refresh_dir),
            dry_run=True,
            render_video=False,
        )
        assert handle_export([
            "--preset", "ikea-asmr",
            "--format", "all",
            "--refresh-telemetry",
            "--output-dir", str(refresh_dir),
        ]) == 0
        assert (refresh_dir / "telemetry.json").is_file()
        assert (refresh_dir / "c2pa_manifest.json").is_file()
        assert (refresh_dir / "safety_risk_manifest.json").is_file()
        is_valid, errors = verify_bundle_checksums(refresh_dir)
        assert is_valid is True, f"Refreshed telemetry checksum failed: {errors}"
        assert errors == []

        council_dir = tmp_path / "council_v213"
        council_bundle = ProductionBundle(
            bible=IKEA_ASMR_BIBLE,
            storyboard_html_path="",
            bundle_json_path="",
            visual_plates={},
            audit_reports=[],
        )
        compile_storyboard_html(council_bundle, council_dir)
        export_c2pa_bundle(IKEA_ASMR_BIBLE, council_dir)
        export_safety_bundle(IKEA_ASMR_BIBLE, council_dir)
        report = orchestrator.convene_council(bible=IKEA_ASMR_BIBLE, bundle=council_bundle, output_dir=council_dir)
        assert report.version in ("2.15.0", "2.16.0", "2.17.0", "2.18.0", "2.19.0", "2.20.0", "2.21.0", "2.22.0", "2.23.0", "2.24.0", "2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert report.passed is True
        assert report.critical_findings_count == 0
        assert report.overall_score >= 90.0


class TestV214LocalizationSpottingAndCrossCuttingFixes:
    """Verifies v2.14.0 PM-FEAT-027 (Localization & ADR), PM-FEAT-028 (Editorial Spotting), and cross-cutting fixes."""

    def test_pm_feat_027_localization_schemas_domains_compile_and_auditor(self):
        from omni_director.presets import IKEA_ASMR_BIBLE, get_domain_localization_spec
        from omni_director.schemas import (
            AdrSpottingCueSpec,
            DiegeticSonicSpec,
            DomainArchetype,
            LocaleAdaptationSpec,
            LocaleSyncStatus,
            LocalizationManifestSpec,
            LocalizedLineSpec,
            MasterProductionBible,
            SupersSafeStatus,
        )
        from omni_director.tools.localization_adr import (
            LOCALE_PROFILES,
            audit_locale_lip_sync_and_supers,
            compile_localization_manifest,
            format_localization_prompt_token,
            synthesize_default_localization_manifest,
        )
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )

        # 1. All 6 domain calibrations
        expected_domains = {
            DomainArchetype.AUTOMOTIVE_ROBOTICS: (2.5, 30, "authoritative"),
            DomainArchetype.CULINARY_ASMR: (2.0, 26, "intimate_whisper"),
            DomainArchetype.LUXURY_FASHION: (2.2, 24, "poised_editorial"),
            DomainArchetype.KINETIC_ACTION: (2.5, 28, "urgent_kinetic"),
            DomainArchetype.TECH_HARDWARE: (2.5, 32, "crisp_analytical"),
            DomainArchetype.ARCHITECTURAL_SANCTUARY: (2.1, 26, "serene_contemplative"),
        }
        for arch, (exp_wps, exp_budget, exp_emotion) in expected_domains.items():
            cal = get_domain_localization_spec(arch)
            assert cal["source_locale"] == "en-US"
            assert cal["max_allowed_wps"] == exp_wps
            assert cal["supers_char_budget"] == exp_budget
            assert cal["emotion_tag"] == exp_emotion
            assert cal["imsc1_profile"] == "imsc1-text-1.1"
            assert len(cal["default_locales"]) >= 5

        # 2. Spoken bible across all 11 LOCALE_PROFILES (RTL, German expansion, CJK compaction, sync statuses, 3-beep pre-roll)
        assert len(LOCALE_PROFILES) == 11
        spoken_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        spoken_bible.scenes[0].timestamp_range = "00:00 - 00:08"
        spoken_bible.scenes[0].diegetic_sonic = DiegeticSonicSpec(
            room_acoustics="Warm Scandinavian apartment room tone",
            foley_cues=["Cardboard seam rip", "Birch dowel click"],
            dialogue_lines=[
                "Narrator: Feel how quiet precision turns flat timber into living architecture today"
            ],
        )
        # Fast dense line in Scene 2 to trigger STRETCH_CAUTION / RESCRIPT_REQUIRED
        spoken_bible.scenes[1].timestamp_range = "00:08 - 00:12"
        spoken_bible.scenes[1].diegetic_sonic = DiegeticSonicSpec(
            room_acoustics="Quiet oak loft",
            foley_cues=["Brass hinge snap"],
            dialogue_lines=[
                "Narrator: Every single interlocking timber panel locks flush into place with effortless balance right now"
            ],
        )

        manifest_11 = compile_localization_manifest(spoken_bible, locales=list(LOCALE_PROFILES.keys()))
        assert isinstance(manifest_11, LocalizationManifestSpec)
        assert manifest_11.target_locales == list(LOCALE_PROFILES.keys())
        assert len(manifest_11.territories) == 11
        assert all(isinstance(c, AdrSpottingCueSpec) and c.pre_roll_beeps == 3 for c in manifest_11.adr_cues)

        terr_by_loc = {t.locale: t for t in manifest_11.territories}
        assert terr_by_loc["ar-SA"].direction == "rtl"
        assert terr_by_loc["en-US"].direction == "ltr"

        # de-DE expansion vs en-US source
        en_s1 = terr_by_loc["en-US"].lines[0]
        de_s1 = terr_by_loc["de-DE"].lines[0]
        ja_s1 = terr_by_loc["ja-JP"].lines[0]
        zh_s1 = terr_by_loc["zh-CN"].lines[0]
        assert terr_by_loc["de-DE"].supers_expansion_pct == 25.0
        assert de_s1.word_count > en_s1.word_count

        # ja-JP & zh-CN CJK compaction
        assert terr_by_loc["ja-JP"].supers_expansion_pct < 0.0
        assert terr_by_loc["zh-CN"].supers_expansion_pct < 0.0
        assert ja_s1.word_count < en_s1.word_count
        assert zh_s1.word_count < en_s1.word_count

        # Verify LOCKED, STRETCH_CAUTION, and RESCRIPT_REQUIRED statuses across the compiled lines
        observed_statuses = {ln.sync_status for t in manifest_11.territories for ln in t.lines}
        assert LocaleSyncStatus.LOCKED in observed_statuses
        assert LocaleSyncStatus.RESCRIPT_REQUIRED in observed_statuses

        # Explicit STRETCH_CAUTION check (1.15 < ratio <= 1.25) via calibrated 6-second spoken scene
        stretch_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        stretch_bible.scenes = [stretch_bible.scenes[0].model_copy(deep=True)]
        stretch_bible.scenes[0].timestamp_range = "00:00 - 00:06"
        stretch_bible.scenes[0].diegetic_sonic = DiegeticSonicSpec(
            room_acoustics="Clean studio",
            foley_cues=["Click"],
            dialogue_lines=["Narrator: Crafted Scandinavian oak joinery settles quietly into warm sunlit Nordic space now"],
        )
        stretch_manifest = compile_localization_manifest(stretch_bible, locales=["en-US", "de-DE"])
        de_stretch_line = stretch_manifest.territories[1].lines[0]
        assert 1.15 < de_stretch_line.lip_sync_ratio <= 1.25
        assert de_stretch_line.sync_status == LocaleSyncStatus.STRETCH_CAUTION

        # Schema round-trip & MasterProductionBible / ScenePromptSpec bindings
        synth = synthesize_default_localization_manifest(spoken_bible)
        rt_manifest = LocalizationManifestSpec.model_validate(synth.model_dump())
        assert rt_manifest.target_locales == synth.target_locales

        bound_bible = spoken_bible.model_copy(deep=True)
        bound_bible.localization_manifest = rt_manifest
        rt_bible = MasterProductionBible.model_validate(bound_bible.model_dump())
        assert rt_bible.localization_manifest is not None
        assert len(rt_bible.localization_manifest.territories) >= 5

        audit_summary = audit_locale_lip_sync_and_supers(bound_bible)
        assert audit_summary["passed"] is False
        assert audit_summary["rescript_required_count"] >= 1

        # 3. Prompt token [LOCALIZATION_ADR: ...], audit_omni_scene_prompt, heal_omni_scene_prompt, compile_clean_omni_prompt
        token = format_localization_prompt_token(bound_bible, scene=bound_bible.scenes[0])
        assert token.startswith("[LOCALIZATION_ADR:")

        sc_ok = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        sc_ok.locale_tracks = [
            LocalizedLineSpec(
                locale="de-DE",
                bcp47_tag="de-DE",
                translated_text="[DE] Ruhige Präzision",
                word_count=3,
                target_wps=1.5,
                lip_sync_ratio=1.08,
                sync_status=LocaleSyncStatus.LOCKED,
            )
        ]
        sc_ok.omni_prose_prompt = "Wide 35mm dolly shot at 1.0x real-time speed with oak table and foley click."
        healed_ok, audit_ok = heal_omni_scene_prompt(sc_ok)
        assert audit_ok.passed is True
        assert audit_ok.details["localization_adr_compliant"] is True
        assert "[LOCALIZATION_ADR:" in healed_ok.omni_prose_prompt

        clean_prose = compile_clean_omni_prompt(healed_ok.omni_prose_prompt)
        assert "[LOCALIZATION_ADR:" not in clean_prose
        assert "35mm dolly shot" in clean_prose
        assert "foley click" in clean_prose

        sc_bad = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        sc_bad.locale_tracks = [
            LocalizedLineSpec(
                locale="de-DE",
                bcp47_tag="de-DE",
                translated_text="[DE] Overlong line",
                word_count=18,
                target_wps=3.0,
                lip_sync_ratio=1.35,
                sync_status=LocaleSyncStatus.RESCRIPT_REQUIRED,
                requires_viseme_retime=True,
            )
        ]
        sc_bad.omni_prose_prompt = "Wide 35mm dolly shot at 1.0x real-time speed with foley click."
        audit_bad = audit_omni_scene_prompt(sc_bad)
        assert audit_bad.details["localization_adr_compliant"] is False
        assert any("Localization ADR Warning" in w for w in audit_bad.warnings)

        # Ensure SupersSafeStatus enum members are valid
        assert SupersSafeStatus.CLEAR.value == "clear"
        assert LocaleAdaptationSpec.model_validate(terr_by_loc["ar-SA"].model_dump()).direction == "rtl"

    def test_pm_feat_027_localization_exports_cli_telemetry_and_html_hud(self, tmp_path):
        import csv
        import json
        import re
        import xml.etree.ElementTree as ET
        from omni_director.agents.agent import DirectorPipeline
        from omni_director.cli import handle_export
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import LocalizationManifestSpec, ProductionBundle
        from omni_director.telemetry import RuntimeTelemetry, verify_bundle_checksums
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.localization_adr import (
            compile_localization_manifest,
            export_adr_cue_sheet_csv,
            export_imsc1_ttml,
            export_localization_bundle,
            export_localization_manifest_json,
            export_localized_subtitles,
        )

        # 1. Direct exporters: IMSC1 TTML XML (SMPTE 24fps + RTL), CSV, JSON, SRT/VTT, full bundle
        ar_bible = IKEA_ASMR_BIBLE.model_copy(
            update={"localization_manifest": compile_localization_manifest(IKEA_ASMR_BIBLE, locales=["en-US", "ar-SA"])}
        )
        ttml_ar = export_imsc1_ttml(ar_bible, tmp_path / "ar.ttml", locale="ar-SA")
        ttml_xml = ttml_ar.read_text(encoding="utf-8")
        root = ET.fromstring(ttml_xml)
        assert root.tag.endswith("}tt") or root.tag == "tt"
        assert root.attrib.get("{http://www.w3.org/XML/1998/namespace}lang") == "ar-SA"
        assert root.attrib.get("{http://www.w3.org/ns/ttml#parameter}timeBase") == "smpte"
        assert root.attrib.get("{http://www.w3.org/ns/ttml#parameter}frameRate") == "24"
        assert root.attrib.get("{http://www.w3.org/ns/ttml#parameter}dropMode") == "nonDrop"
        assert 'tts:direction="rtl"' in ttml_xml

        csv_p = export_adr_cue_sheet_csv(IKEA_ASMR_BIBLE, tmp_path / "adr_cue_sheet.csv")
        with csv_p.open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        assert len(rows) >= 1
        assert all(r["pre_roll_beeps"] == "3" for r in rows)

        json_p = export_localization_manifest_json(IKEA_ASMR_BIBLE, tmp_path / "localization_manifest.json")
        parsed_manifest = LocalizationManifestSpec.model_validate(json.loads(json_p.read_text(encoding="utf-8")))
        assert len(parsed_manifest.territories) >= 5

        sub_paths = export_localized_subtitles(IKEA_ASMR_BIBLE, tmp_path / "subs")
        assert any(p.suffix == ".srt" for p in sub_paths)
        assert any(p.suffix == ".vtt" for p in sub_paths)

        bundle_out = tmp_path / "loc_bundle"
        loc_map = export_localization_bundle(IKEA_ASMR_BIBLE, bundle_out)
        for key in ("localization_manifest_json", "adr_cue_sheet_csv", "subtitles_localized_ttml"):
            assert key in loc_map
            assert loc_map[key].is_file()

        # 2. CLI `omni export --format i18n --locales en-US,de-DE,ar-SA` & granular flags
        cli_i18n = tmp_path / "cli_i18n"
        assert handle_export([
            "--preset", "ikea-asmr",
            "--format", "i18n",
            "--locales", "en-US,de-DE,ar-SA",
            "--output-dir", str(cli_i18n),
        ]) == 0
        cli_manifest = json.loads((cli_i18n / "localization_manifest.json").read_text(encoding="utf-8"))
        assert cli_manifest["target_locales"] == ["en-US", "de-DE", "ar-SA"]
        assert (cli_i18n / "adr_cue_sheet.csv").is_file()
        assert (cli_i18n / "subtitles_localized.ttml").is_file()
        assert (cli_i18n / "subtitles_ar-SA.srt").is_file()
        assert (cli_i18n / "subtitles_ar-SA.vtt").is_file()

        cli_gran = tmp_path / "cli_i18n_gran"
        assert handle_export([
            "--preset", "ikea-asmr",
            "--format", "edl",
            "--i18n-json",
            "--adr-csv",
            "--ttml",
            "--locales", "ar-SA,en-US",
            "--output-dir", str(cli_gran),
        ]) == 0
        assert (cli_gran / "localization_manifest.json").is_file()
        assert (cli_gran / "adr_cue_sheet.csv").is_file()
        assert (cli_gran / "subtitles_localized.ttml").is_file()
        assert 'xml:lang="ar-SA"' in (cli_gran / "subtitles_localized.ttml").read_text(encoding="utf-8")

        # 3. Telemetry SHA-256 verification
        tel_dir = tmp_path / "loc_telemetry"
        DirectorPipeline().run(preset_name="ikea-asmr", output_dir=str(tel_dir), dry_run=True, render_video=False)
        export_localization_bundle(IKEA_ASMR_BIBLE, tel_dir)
        RuntimeTelemetry(project_title=IKEA_ASMR_BIBLE.project_title).write_manifest(tel_dir)
        is_valid, errors = verify_bundle_checksums(tel_dir)
        assert is_valid is True, f"Localization checksum verification failed: {errors}"
        assert errors == []
        tel_data = json.loads((tel_dir / "telemetry.json").read_text(encoding="utf-8"))
        for artifact_name in ("localization_manifest.json", "adr_cue_sheet.csv", "subtitles_localized.ttml"):
            assert artifact_name in tel_data["artifact_checksums"]

        # 4. HTML5 Animatic HUD (elements, RTL, hotkey I, filenames, zero blocking alerts, XSS escaping)
        xss_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        loc_m = compile_localization_manifest(xss_bible, locales=["en-US", "de-DE", "ar-SA"])
        loc_m.summary_notes.append("XSS </SCRIPT><SCRIPT>x()</SCRIPT>")
        loc_m.territories[0].localized_supers_text = "SUPERS </SCRIPT>"
        xss_bible.localization_manifest = loc_m

        html_out = tmp_path / "loc_html"
        html_path = compile_storyboard_html(
            ProductionBundle(bible=xss_bible, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[]),
            html_out,
        )
        html = html_path.read_text(encoding="utf-8")
        for selector_id in ("btn-localization-animatic", "animatic-localization-hud", "localization-lipsync-svg"):
            assert f'id="{selector_id}"' in html
        assert 'dir="rtl"' in html
        assert "e.key === 'i' || e.key === 'I'" in html
        assert "toggleLocalizationHUD();" in html
        for fname in ("localization_manifest.json", "adr_cue_sheet.csv", "subtitles_localized.ttml"):
            assert fname in html
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html)
        loc_state_line = next(line for line in html.splitlines() if "const LOCALIZATION_STATE =" in line)
        assert not re.search(r"</script>", loc_state_line, re.IGNORECASE)
        assert r"<\/SCRIPT>" in loc_state_line

    def test_pm_feat_028_spotting_schemas_domains_beat_grid_and_auditor(self):
        from omni_director.presets import IKEA_ASMR_BIBLE, get_domain_spotting_spec
        from omni_director.schemas import (
            AudioBridgeType,
            DomainArchetype,
            EditBridgeSpec,
            MasterProductionBible,
            SpottingCueEntry,
            SpottingManifestSpec,
        )
        from omni_director.tools.editorial_spotting import (
            build_spotting_manifest,
            compute_bpm_beat_grid,
            format_spotting_prompt_token,
            synthesize_default_spotting_manifest,
        )
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )

        # 1. All 6 domain calibrations
        expected_domains = {
            DomainArchetype.CULINARY_ASMR: (AudioBridgeType.JL_OVERLAP, 20, 12, 84.0),
            DomainArchetype.KINETIC_ACTION: (AudioBridgeType.J_CUT, 8, 0, 136.0),
            DomainArchetype.LUXURY_FASHION: (AudioBridgeType.L_CUT, 0, 20, 116.0),
            DomainArchetype.AUTOMOTIVE_ROBOTICS: (AudioBridgeType.J_CUT, 15, 6, 130.0),
            DomainArchetype.TECH_HARDWARE: (AudioBridgeType.J_CUT, 8, 0, 118.0),
            DomainArchetype.ARCHITECTURAL_SANCTUARY: (AudioBridgeType.L_CUT, 0, 30, 72.0),
        }
        for arch, (exp_bridge, exp_j, exp_l, exp_bpm) in expected_domains.items():
            cal = get_domain_spotting_spec(arch)
            assert cal["default_bridge_type"] == exp_bridge
            assert cal["j_prelap_frames"] == exp_j
            assert cal["l_overhang_frames"] == exp_l
            assert cal["default_bpm"] == exp_bpm
            assert cal["recommended_nle_track_count"] >= 6

        # 2. Exact 24fps BPM beat-grid math & SMPTE timecodes
        grid_120 = compute_bpm_beat_grid(tempo_bpm=120.0, total_duration_sec=4.0, fps=24)
        assert len(grid_120) == 9  # beats 0..8 inclusive across 4.0s
        assert grid_120[0]["frame"] == 0 and grid_120[0]["smpte_tc"] == "00:00:00:00"
        assert grid_120[0]["bar"] == 1 and grid_120[0]["beat_in_bar"] == 1 and grid_120[0]["is_downbeat"] is True
        assert grid_120[1]["frame"] == 12 and grid_120[1]["smpte_tc"] == "00:00:00:12" and grid_120[1]["is_downbeat"] is False
        assert grid_120[2]["frame"] == 24 and grid_120[2]["smpte_tc"] == "00:00:01:00"
        assert grid_120[4]["frame"] == 48 and grid_120[4]["smpte_tc"] == "00:00:02:00"
        assert grid_120[4]["bar"] == 2 and grid_120[4]["beat_in_bar"] == 1 and grid_120[4]["is_downbeat"] is True
        assert grid_120[8]["frame"] == 96 and grid_120[8]["smpte_tc"] == "00:00:04:00"

        grid_90 = compute_bpm_beat_grid(tempo_bpm=90.0, total_duration_sec=4.0, fps=24)
        assert grid_90[1]["frame"] == 16 and grid_90[1]["smpte_tc"] == "00:00:00:16"
        assert grid_90[3]["frame"] == 48 and grid_90[3]["smpte_tc"] == "00:00:02:00"

        # 3. build_spotting_manifest & schema round-trip
        manifest = build_spotting_manifest(IKEA_ASMR_BIBLE, fps=24)
        assert isinstance(manifest, SpottingManifestSpec)
        assert manifest.fps == 24
        assert len(manifest.bridges) == len(IKEA_ASMR_BIBLE.scenes) - 1
        assert all(isinstance(b, EditBridgeSpec) for b in manifest.bridges)
        assert len(manifest.spotting_cues) >= len(IKEA_ASMR_BIBLE.scenes) * 3
        assert all(isinstance(c, SpottingCueEntry) for c in manifest.spotting_cues)
        assert 0.0 <= manifest.beat_alignment_score <= 100.0
        assert manifest.total_split_edits == sum(
            1 for b in manifest.bridges if b.bridge_type != AudioBridgeType.HARD_BUTT_CUT
        )
        assert manifest.frames_per_beat == round((60.0 / manifest.tempo_bpm) * 24, 4)

        synth = synthesize_default_spotting_manifest(IKEA_ASMR_BIBLE)
        rt_manifest = SpottingManifestSpec.model_validate(synth.model_dump())
        bound_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        bound_bible.spotting_manifest = rt_manifest
        rt_bible = MasterProductionBible.model_validate(bound_bible.model_dump())
        assert rt_bible.spotting_manifest is not None
        assert rt_bible.spotting_manifest.total_split_edits == manifest.total_split_edits

        # 4. Prompt token [SPOTTING_SYNC: ...], audit, heal, clean prose stripping
        token = format_spotting_prompt_token(bound_bible, scene=bound_bible.scenes[1])
        assert token.startswith("[SPOTTING_SYNC:")

        sc_locked = IKEA_ASMR_BIBLE.scenes[1].model_copy(deep=True)
        sc_locked.edit_bridge_in = EditBridgeSpec(
            from_scene=1,
            to_scene=2,
            cut_tc="00:00:08:00",
            bridge_type=AudioBridgeType.J_CUT,
            j_prelap_frames=12,
            l_overhang_frames=0,
            nearest_beat_index=16,
            beat_offset_frames=1,
            beat_locked=True,
            sonic_anchor_cue="Birch dowel snap J-cut",
        )
        sc_locked.omni_prose_prompt = "Wide 35mm dolly shot at 1.0x real-time speed with oak table and foley click."
        healed_ok, audit_ok = heal_omni_scene_prompt(sc_locked)
        assert audit_ok.passed is True
        assert audit_ok.details["spotting_sync_compliant"] is True
        assert "[SPOTTING_SYNC:" in healed_ok.omni_prose_prompt

        clean_prose = compile_clean_omni_prompt(healed_ok.omni_prose_prompt)
        assert "[SPOTTING_SYNC:" not in clean_prose
        assert "35mm dolly shot" in clean_prose
        assert "foley click" in clean_prose

        sc_drifted = IKEA_ASMR_BIBLE.scenes[1].model_copy(deep=True)
        sc_drifted.edit_bridge_in = EditBridgeSpec(
            from_scene=1,
            to_scene=2,
            cut_tc="00:00:08:00",
            bridge_type=AudioBridgeType.J_CUT,
            j_prelap_frames=12,
            l_overhang_frames=0,
            nearest_beat_index=16,
            beat_offset_frames=10,
            beat_locked=False,
            sonic_anchor_cue="Unlocked drifted bridge",
        )
        sc_drifted.omni_prose_prompt = "Wide 35mm dolly shot at 1.0x real-time speed with foley click."
        audit_drift = audit_omni_scene_prompt(sc_drifted)
        assert audit_drift.details["spotting_sync_compliant"] is False
        assert any("Editorial Spotting Warning" in w for w in audit_drift.warnings)

    def test_pm_feat_028_spotting_exports_fcpxml_cli_telemetry_and_html_hud(self, tmp_path):
        import csv
        import json
        import re
        import xml.etree.ElementTree as ET
        from omni_director.agents.agent import DirectorPipeline
        from omni_director.cli import handle_export
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import ProductionBundle, SpottingManifestSpec
        from omni_director.telemetry import RuntimeTelemetry, verify_bundle_checksums
        from omni_director.tools.editorial_spotting import (
            build_spotting_manifest,
            export_split_edit_edl,
            export_spotting_bundle,
            export_spotting_cue_sheet_csv,
            export_spotting_manifest_json,
            export_spotting_sheet_md,
        )
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.nle_export import export_fcpxml

        # 1. Direct exporters: split-edit EDL, CSV, MD, JSON, full bundle
        edl_p = export_split_edit_edl(IKEA_ASMR_BIBLE, tmp_path / "timeline_split_edits.edl", fps=24)
        edl_txt = edl_p.read_text(encoding="utf-8")
        assert "FCM: NON-DROP FRAME" in edl_txt
        assert "AX       V     C" in edl_txt
        assert "AX       A     C" in edl_txt
        assert "AX       A2    C" in edl_txt
        assert "* AUDIO BRIDGE:" in edl_txt

        csv_p = export_spotting_cue_sheet_csv(IKEA_ASMR_BIBLE, tmp_path / "spotting_cue_sheet.csv", fps=24)
        with csv_p.open(encoding="utf-8") as fh:
            csv_rows = list(csv.DictReader(fh))
        assert len(csv_rows) >= len(IKEA_ASMR_BIBLE.scenes) * 3

        md_p = export_spotting_sheet_md(IKEA_ASMR_BIBLE, tmp_path / "spotting_sheet.md", fps=24)
        md_txt = md_p.read_text(encoding="utf-8")
        assert "## 1. J-Cut / L-Cut Scene Transitions" in md_txt
        assert "## 2. Music, Foley & Room-Tone Spotting Cues" in md_txt

        json_p = export_spotting_manifest_json(IKEA_ASMR_BIBLE, tmp_path / "spotting_manifest.json", fps=24)
        parsed_spot = SpottingManifestSpec.model_validate(json.loads(json_p.read_text(encoding="utf-8")))
        assert len(parsed_spot.bridges) == len(IKEA_ASMR_BIBLE.scenes) - 1

        spot_bundle_dir = tmp_path / "spot_bundle"
        spot_map = export_spotting_bundle(IKEA_ASMR_BIBLE, spot_bundle_dir, fps=24)
        assert set(spot_map.keys()) == {
            "spotting_manifest_json",
            "spotting_cue_sheet_csv",
            "spotting_sheet_md",
            "timeline_split_edits_edl",
        }
        for p in spot_map.values():
            assert p.is_file()

        # 2. export_fcpxml valid XML containing beat-grid <marker> nodes
        fcpxml_str = export_fcpxml(IKEA_ASMR_BIBLE, fps=24)
        fcpxml_root = ET.fromstring(fcpxml_str)
        markers = fcpxml_root.findall(".//asset-clip/marker")
        assert len(markers) >= 4
        assert any("Downbeat Bar" in (m.attrib.get("value") or "") for m in markers)
        assert any("BPM" in (m.attrib.get("note") or "") for m in markers)

        # 3. CLI `omni export --format spotting` & granular flags
        cli_spot = tmp_path / "cli_spot"
        assert handle_export(["--preset", "ikea-asmr", "--format", "spotting", "--output-dir", str(cli_spot)]) == 0
        for fname in ("spotting_manifest.json", "spotting_cue_sheet.csv", "spotting_sheet.md", "timeline_split_edits.edl"):
            assert (cli_spot / fname).is_file()

        cli_spot_gran = tmp_path / "cli_spot_gran"
        assert handle_export([
            "--preset", "ikea-asmr",
            "--format", "edl",
            "--spotting-json",
            "--spotting-csv",
            "--spotting-md",
            "--split-edl",
            "--output-dir", str(cli_spot_gran),
        ]) == 0
        for fname in ("spotting_manifest.json", "spotting_cue_sheet.csv", "spotting_sheet.md", "timeline_split_edits.edl"):
            assert (cli_spot_gran / fname).is_file()

        # 4. Telemetry SHA-256 verification
        tel_dir = tmp_path / "spot_telemetry"
        DirectorPipeline().run(preset_name="ikea-asmr", output_dir=str(tel_dir), dry_run=True, render_video=False)
        export_spotting_bundle(IKEA_ASMR_BIBLE, tel_dir, fps=24)
        RuntimeTelemetry(project_title=IKEA_ASMR_BIBLE.project_title).write_manifest(tel_dir)
        is_valid, errors = verify_bundle_checksums(tel_dir)
        assert is_valid is True, f"Spotting checksum verification failed: {errors}"
        assert errors == []
        tel_data = json.loads((tel_dir / "telemetry.json").read_text(encoding="utf-8"))
        for fname in ("spotting_manifest.json", "spotting_cue_sheet.csv", "spotting_sheet.md", "timeline_split_edits.edl"):
            assert fname in tel_data["artifact_checksums"]

        # 5. HTML5 Animatic HUD (elements, hotkey J, filenames, zero blocking alerts, XSS escaping)
        xss_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        spot_m = build_spotting_manifest(xss_bible, fps=24)
        spot_m.bridges[0].sonic_anchor_cue = "Bridge </SCRIPT><SCRIPT>x()</SCRIPT>"
        xss_bible.spotting_manifest = spot_m

        html_out = tmp_path / "spot_html"
        html_path = compile_storyboard_html(
            ProductionBundle(bible=xss_bible, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[]),
            html_out,
        )
        html = html_path.read_text(encoding="utf-8")
        for selector_id in (
            "btn-spotting-animatic",
            "animatic-spotting-hud",
            "spotting-timeline-svg",
            "btn-spotting-next-bridge",
        ):
            assert f'id="{selector_id}"' in html
        assert "e.key === 'j' || e.key === 'J'" in html
        assert "toggleSpottingHUD();" in html
        for fname in ("spotting_manifest.json", "spotting_cue_sheet.csv", "spotting_sheet.md", "timeline_split_edits.edl"):
            assert fname in html
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html)
        spot_state_line = next(line for line in html.splitlines() if "const SPOTTING_STATE =" in line)
        assert not re.search(r"</script>", spot_state_line, re.IGNORECASE)
        assert r"<\/SCRIPT>" in spot_state_line

    def test_v214_cross_cutting_fixes_and_council_parity(self, tmp_path, monkeypatch):
        import json
        import re
        from pathlib import Path
        import omni_director
        from omni_director.agents.council import ProductCouncilOrchestrator, ProductManagerAgent
        from omni_director.cli import handle_council, handle_export
        from omni_director.config import DirectorConfig
        from omni_director.doctor import CheckStatus, run_doctor
        from omni_director.presets import IKEA_ASMR_BIBLE
        from omni_director.schemas import MocoRigSpec, MotionControlRigType, ProductionBundle
        from omni_director.telemetry import KNOWN_PRODUCTION_ARTIFACTS, verify_bundle_checksums
        from omni_director.tools import c2pa_provenance, safety_risk
        from omni_director.tools.c2pa_provenance import synthesize_default_c2pa_provenance
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.html_hud_v213 import _normalize_safety_state
        from omni_director.tools.safety_risk import CSATF_SHORT_BULLETINS, SafetyHazardCategory

        # Fix 1: refreshLutSplitFrames queries .scene-visual-frame
        html_out = tmp_path / "cross_html"
        html_path = compile_storyboard_html(
            ProductionBundle(bible=IKEA_ASMR_BIBLE, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[]),
            html_out,
        )
        html = html_path.read_text(encoding="utf-8")
        assert "function refreshLutSplitFrames()" in html
        assert "activeCard.querySelector('.scene-visual-frame')" in html

        # Fix 2: All HUD _triggerBlobDownload filenames match KNOWN_PRODUCTION_ARTIFACTS
        hud_filenames = re.findall(
            r"_triggerBlobDownload\((?:`[^`]*`|[^,]+),\s*'[^']+',\s*'([^']+)'",
            html,
        )
        assert len(hud_filenames) >= 18
        for fname in hud_filenames:
            assert fname in KNOWN_PRODUCTION_ARTIFACTS, f"HUD filename '{fname}' missing from KNOWN_PRODUCTION_ARTIFACTS"

        # Fix 3: c2pa_provenance.py and html_compiler.py report current __version__ dynamically
        c2pa_manifest = synthesize_default_c2pa_provenance(IKEA_ASMR_BIBLE)
        assert c2pa_manifest.claim_generator == f"OmniMovieDirector/{omni_director.__version__}"
        assert omni_director.__version__ in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert all(omni_director.__version__ in act.software_agent for act in c2pa_manifest.scene_provenances[0].actions)
        assert f'version: "{omni_director.__version__}"' in html
        assert f"Created by Omni Movie Director v{omni_director.__version__}" in html
        c2pa_src = Path("omni_director/tools/c2pa_provenance.py").read_text(encoding="utf-8")
        compiler_src = Path("omni_director/tools/html_compiler.py").read_text(encoding="utf-8")
        assert "__version__" in c2pa_src
        assert "__version__" in compiler_src

        # Fix 4: cli.py handle_council persists council_report in production_bundle.json & valid telemetry.json
        council_cli_dir = tmp_path / "cli_council"
        assert handle_council(["--preset", "ikea-asmr", "--output-dir", str(council_cli_dir)]) == 0
        persisted_bundle = json.loads((council_cli_dir / "production_bundle.json").read_text(encoding="utf-8"))
        assert persisted_bundle["council_report"] is not None
        assert persisted_bundle["council_report"]["version"] == omni_director.__version__
        assert persisted_bundle["council_report"]["overall_score"] >= 90.0
        is_valid, errors = verify_bundle_checksums(council_cli_dir)
        assert is_valid is True, f"Council CLI checksum verification failed: {errors}"

        # Fix 4b: handle_export --format all doesn't duplicate C2PA/Safety bundle writes
        c2pa_calls = 0
        safety_calls = 0
        orig_c2pa_export = c2pa_provenance.export_c2pa_bundle
        orig_safety_export = safety_risk.export_safety_bundle

        def tracked_c2pa_export(*args, **kwargs):
            nonlocal c2pa_calls
            c2pa_calls += 1
            return orig_c2pa_export(*args, **kwargs)

        def tracked_safety_export(*args, **kwargs):
            nonlocal safety_calls
            safety_calls += 1
            return orig_safety_export(*args, **kwargs)

        monkeypatch.setattr(c2pa_provenance, "export_c2pa_bundle", tracked_c2pa_export)
        monkeypatch.setattr(safety_risk, "export_safety_bundle", tracked_safety_export)

        all_export_dir = tmp_path / "all_no_dup"
        assert handle_export(["--preset", "ikea-asmr", "--format", "all", "--output-dir", str(all_export_dir)]) == 0
        assert c2pa_calls == 1
        assert safety_calls == 1

        # Fix 5: omni_director.__init__ exposes PM-FEAT-025..028 symbols cleanly
        expected_symbols = (
            # PM-FEAT-025
            "MasterC2paProvenanceSpec",
            "SceneC2paProvenanceSpec",
            "synthesize_default_c2pa_provenance",
            "export_c2pa_bundle",
            "get_domain_c2pa_provenance_spec",
            # PM-FEAT-026
            "MasterSafetyRiskSpec",
            "SceneSafetyRiskSpec",
            "calculate_kinetic_exclusion_zone_m",
            "export_safety_bundle",
            "get_domain_safety_risk_spec",
            # PM-FEAT-027
            "LocaleSyncStatus",
            "SupersSafeStatus",
            "LocalizationManifestSpec",
            "LOCALE_PROFILES",
            "compile_localization_manifest",
            "audit_locale_lip_sync_and_supers",
            "export_imsc1_ttml",
            "export_localization_bundle",
            "get_domain_localization_spec",
            # PM-FEAT-028
            "AudioBridgeType",
            "EditBridgeSpec",
            "SpottingCueEntry",
            "SpottingManifestSpec",
            "compute_bpm_beat_grid",
            "build_spotting_manifest",
            "export_split_edit_edl",
            "export_spotting_bundle",
            "get_domain_spotting_spec",
        )
        for sym in expected_symbols:
            assert hasattr(omni_director, sym), f"Missing omni_director.{sym}"
            assert sym in omni_director.__all__, f"Missing {sym} from omni_director.__all__"

        # Fix 6: html_hud_v213.py uses moco_rig and CSATF_SHORT_BULLETINS from safety_risk.py
        moco_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        moco_bible.master_safety_risk = None
        moco_bible.scenes = [moco_bible.scenes[0].model_copy(deep=True)]
        moco_bible.scenes[0].drone_flight = None
        moco_bible.scenes[0].omni_prose_prompt = "Clean studio static tabletop frame."
        moco_bible.scenes[0].moco_rig = MocoRigSpec(rig_type=MotionControlRigType.BOLT_CINEBOT, max_velocity_mps=4.5)
        safety_state = _normalize_safety_state(moco_bible, {1: (0.0, 8.0)})
        assert safety_state["scene_exclusion_zones"][0]["hazard_category"] == "Motion Control / Robotics"
        assert safety_state["scene_exclusion_zones"][0]["csatf_bulletin"] == CSATF_SHORT_BULLETINS[SafetyHazardCategory.KINETIC_MOCO_ARM.value]

        # Fix 7: run_doctor() catches non-whitelist model gpt-4o via _validate_model_identifier
        bad_cfg = DirectorConfig()
        bad_cfg.director_model = "gpt-4o"
        doc_report = run_doctor(bad_cfg)
        assert doc_report.passed is False
        assert doc_report.exit_code == 1
        assert any(
            c.name == "model_matrix_compliance"
            and c.status == CheckStatus.FAIL
            and "gpt-4o" in c.message
            for c in doc_report.checks
        )

        # Fix 8: ProductManagerAgent.inspect_product() includes PM-FEAT-027 and PM-FEAT-028 (P0, implemented)
        pm = ProductManagerAgent()
        proposals = pm.inspect_product(IKEA_ASMR_BIBLE)
        prop_by_id = {p.feature_id: p for p in proposals}
        assert len(proposals) >= 30
        for fid in ("PM-FEAT-027", "PM-FEAT-028"):
            assert fid in prop_by_id
            assert prop_by_id[fid].priority == "P0"
            assert prop_by_id[fid].status == "implemented"

        orchestrator = ProductCouncilOrchestrator()
        council_report = orchestrator.convene_council(
            bible=IKEA_ASMR_BIBLE,
            bundle=ProductionBundle(bible=IKEA_ASMR_BIBLE, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[]),
            output_dir=html_out,
        )
        assert council_report.version in ("2.15.0", "2.16.0", "2.17.0", "2.18.0", "2.19.0", "2.20.0", "2.21.0", "2.22.0", "2.23.0", "2.24.0", "2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert council_report.passed is True
        assert council_report.critical_findings_count == 0
        assert council_report.overall_score >= 90.0

class TestV215S3DAndAccessibilityFeatures:
    """Verifies v2.15.0 PM-FEAT-029 (S3D) and PM-FEAT-030 (Accessibility AD)."""

    def test_v215_s3d_and_accessibility_ad_features(self, tmp_path):
        import re
        from omni_director.agents.council import ProductCouncilOrchestrator, ProductManagerAgent
        from omni_director.cli import handle_export
        from omni_director.presets import (
            IKEA_ASMR_BIBLE,
            SEPHORA_EXTENSION_40S_BIBLE,
            get_domain_accessibility_spec,
            get_domain_s3d_spec,
        )
        from omni_director.schemas import (
            ProductionBundle,
            S3DCameraSpec,
            SceneAccessibilityProfileSpec,
            SceneStereoscopicSpec,
            StorytellingMode,
        )
        from omni_director.telemetry import RuntimeTelemetry, verify_bundle_checksums
        from omni_director.tools.accessibility_ad import (
            compile_accessibility_manifest,
            detect_dialogue_gaps,
            export_accessibility_bundle,
            format_ad_prompt_token,
            verify_wcag_color_contrast,
        )
        from omni_director.tools.html_compiler import _categorize_audio_cue, compile_storyboard_html
        from omni_director.tools.prompt_auditor import compile_clean_omni_prompt, heal_omni_scene_prompt
        from omni_director.tools.stereoscopic_3d import (
            calculate_parallax_budget,
            compile_s3d_manifest,
            compute_mv_hevc_metadata,
            export_s3d_bundle,
            format_s3d_prompt_token,
        )

        # PM-FEAT-029 (S3D Stereoscopy)
        parallax = calculate_parallax_budget(io_mm=65.0, conv_m=2.0, focal_mm=35.0, object_dist_m=2.0, sensor_width_mm=36.0)
        assert parallax["comfort_compliant"] is True
        assert parallax["positive_parallax_pct"] <= 3.0

        excess_parallax = calculate_parallax_budget(io_mm=120.0, conv_m=1.0, focal_mm=50.0, object_dist_m=10.0, sensor_width_mm=36.0)
        assert excess_parallax["positive_parallax_pct"] > 3.0
        assert excess_parallax["comfort_compliant"] is False

        metadata = compute_mv_hevc_metadata(IKEA_ASMR_BIBLE)
        assert "hvc1" in metadata["mv_hevc_codec_tag"]
        assert "horizontal_fov_rad" in metadata
        assert "baseline_interaxial_mm" in metadata

        s3d_manifest = compile_s3d_manifest(IKEA_ASMR_BIBLE)
        assert len(s3d_manifest.scene_specs) == len(IKEA_ASMR_BIBLE.scenes)
        assert s3d_manifest.comfort_audit_passed is True

        for domain in ["tech_hardware", "culinary_asmr", "luxury_fashion", "kinetic_action", "automotive_robotics", "architectural_sanctuary"]:
            spec = get_domain_s3d_spec(domain)
            if domain == "tech_hardware":
                assert float(spec["interaxial_distance_mm"]) == 65.0
                assert float(spec["convergence_plane_m"]) == 2.0
            elif domain == "culinary_asmr":
                assert float(spec["interaxial_distance_mm"]) == 15.0

        s3d_out = tmp_path / "s3d_bundle"
        export_s3d_bundle(IKEA_ASMR_BIBLE, s3d_out)
        assert (s3d_out / "s3d_parallax_log.csv").is_file()
        assert len((s3d_out / "s3d_parallax_log.csv").read_text(encoding="utf-8")) > 0
        assert (s3d_out / "spatial_video_manifest.json").is_file()

        token = format_s3d_prompt_token(IKEA_ASMR_BIBLE)
        assert token.startswith("[S3D-RIG:")
        clean = compile_clean_omni_prompt(f"{token} A shot")
        assert "[S3D-RIG:" not in clean

        bad_scene = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        bad_scene.s3d_spec = SceneStereoscopicSpec(
            scene_number=1,
            camera_spec=S3DCameraSpec(rig_type="parallel", interaxial_distance_mm=65.0, convergence_plane_m=2.0),
            max_positive_parallax_pct=4.5,
            comfort_zone_passed=False,
        )
        healed_res = heal_omni_scene_prompt(bad_scene, bible=IKEA_ASMR_BIBLE)
        assert healed_res.s3d_spec.max_positive_parallax_pct <= 3.0
        assert "[S3D-RIG:" in healed_res.omni_prose_prompt

        # PM-FEAT-030 (Accessibility & Audio Description)
        gaps = detect_dialogue_gaps(scene_runtime=10.0, dialogue_cues=[{"start": 2.0, "end": 4.0}], min_gap_sec=1.0)
        assert gaps == [(0.0, 2.0), (4.0, 10.0)]

        contrast = verify_wcag_color_contrast("#FFFFFF", "#000000")
        assert contrast["passes_aa"] is True
        assert contrast["passes_aaa"] is True

        ad_manifest = compile_accessibility_manifest(IKEA_ASMR_BIBLE)
        assert ad_manifest.all_scenes_cvaa_compliant is True
        assert ad_manifest.collision_count == 0
        assert len(ad_manifest.scene_profiles) == len(IKEA_ASMR_BIBLE.scenes)
        for p in ad_manifest.scene_profiles:
            assert p.dialogue_collision_detected is False

        for domain in ["tech_hardware", "culinary_asmr", "luxury_fashion", "kinetic_action", "automotive_robotics", "architectural_sanctuary"]:
            spec = get_domain_accessibility_spec(domain)
            assert spec is not None
            assert len(spec["tactile_descriptive_cues"]) >= 2

        ad_out = tmp_path / "ad_bundle"
        export_accessibility_bundle(IKEA_ASMR_BIBLE, ad_out)
        assert (ad_out / "subtitles_ad.vtt").is_file()
        assert "WEBVTT" in (ad_out / "subtitles_ad.vtt").read_text(encoding="utf-8")
        assert (ad_out / "ad_script_cue_sheet.csv").is_file()
        assert (ad_out / "accessibility_ad_manifest.json").is_file()

        ad_token = format_ad_prompt_token(IKEA_ASMR_BIBLE)
        assert ad_token.startswith("[AD-CUE:")
        clean_ad = compile_clean_omni_prompt(f"{ad_token} Test shot")
        assert "[AD-CUE:" not in clean_ad

        bad_ad_scene = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        bad_ad_scene.accessibility_spec = SceneAccessibilityProfileSpec(
            scene_number=1,
            dialogue_collision_detected=True,
            cvaa_compliant=False,
        )
        healed_ad_res = heal_omni_scene_prompt(bad_ad_scene, bible=IKEA_ASMR_BIBLE)
        assert healed_ad_res.accessibility_spec.cvaa_compliant is True
        assert "[AD-CUE:" in healed_ad_res.omni_prose_prompt

        # Dark-Room Cinema HTML5 Animatic v2.15 HUD
        html_dir = tmp_path / "html_v215"
        bundle = ProductionBundle(bible=IKEA_ASMR_BIBLE, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[])
        html_path = compile_storyboard_html(bundle, html_dir)
        html = html_path.read_text(encoding="utf-8")
        for selector_id in (
            "modal-s3d-stereography",
            "btn-s3d-animatic",
            "s3d-anaglyph-canvas",
            "modal-accessibility-ad",
            "btn-ad-animatic",
            "ad-scrubber-ribbon",
        ):
            assert f'id="{selector_id}"' in html
        assert "toggleS3dHUD" in html
        assert "toggleAccessibilityAdHUD" in html
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html)

        # Cross-Cutting Fixes
        assert _categorize_audio_cue("Characters walk into a living room.") != "Ambience"
        assert SEPHORA_EXTENSION_40S_BIBLE.storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN

        pm = ProductManagerAgent()
        proposals = pm.inspect_product(IKEA_ASMR_BIBLE)
        prop_by_id = {p.feature_id: p for p in proposals}
        assert len(proposals) >= 30
        for fid in ("PM-FEAT-029", "PM-FEAT-030"):
            assert fid in prop_by_id
            assert prop_by_id[fid].priority == "P0"
            assert prop_by_id[fid].status == "implemented"

        # CLI export (format + granular flags) + Telemetry SHA-256 verification
        import json as _json
        from omni_director import DirectorPipeline

        cli_s3d = tmp_path / "cli_s3d"
        assert handle_export(["--preset", "ikea-asmr", "--format", "s3d", "--output-dir", str(cli_s3d)]) == 0
        assert (cli_s3d / "s3d_parallax_log.csv").is_file()
        assert (cli_s3d / "spatial_video_manifest.json").is_file()

        cli_ad = tmp_path / "cli_ad"
        assert handle_export(["--preset", "ikea-asmr", "--format", "ad-vtt", "--output-dir", str(cli_ad)]) == 0
        assert (cli_ad / "subtitles_ad.vtt").is_file()
        assert (cli_ad / "ad_script_cue_sheet.csv").is_file()
        assert (cli_ad / "accessibility_ad_manifest.json").is_file()

        cli_gran = tmp_path / "cli_gran"
        assert handle_export([
            "--preset", "ikea-asmr", "--format", "edl",
            "--s3d-csv", "--spatial-manifest", "--ad-vtt", "--ad-csv", "--ad-manifest",
            "--output-dir", str(cli_gran),
        ]) == 0
        for fname in (
            "s3d_parallax_log.csv",
            "spatial_video_manifest.json",
            "subtitles_ad.vtt",
            "ad_script_cue_sheet.csv",
            "accessibility_ad_manifest.json",
        ):
            assert (cli_gran / fname).is_file()

        tel_dir = tmp_path / "v215_telemetry"
        DirectorPipeline().run(preset_name="ikea-asmr", output_dir=str(tel_dir), dry_run=True, render_video=False)
        export_s3d_bundle(IKEA_ASMR_BIBLE, tel_dir)
        export_accessibility_bundle(IKEA_ASMR_BIBLE, tel_dir)
        RuntimeTelemetry(project_title=IKEA_ASMR_BIBLE.project_title).write_manifest(tel_dir)
        ok_tel, errs_tel = verify_bundle_checksums(tel_dir)
        assert ok_tel is True and errs_tel == [], f"Checksum verification failed: {errs_tel}"
        tel_data = _json.loads((tel_dir / "telemetry.json").read_text(encoding="utf-8"))
        for fname in (
            "s3d_parallax_log.csv",
            "spatial_video_manifest.json",
            "subtitles_ad.vtt",
            "ad_script_cue_sheet.csv",
            "accessibility_ad_manifest.json",
        ):
            assert fname in tel_data["artifact_checksums"]

        # Council audit on Mode B showcase verifies >= 90.0
        mode_b_rep = ProductCouncilOrchestrator().audit(SEPHORA_EXTENSION_40S_BIBLE)
        assert mode_b_rep.passed is True
        assert mode_b_rep.overall_score >= 90.0



class TestV216WardrobePropsAndRenderEconomicsFeatures:
    """Verifies v2.16.0 PM-FEAT-031 (Wardrobe/Prop Continuity), PM-FEAT-032 (Render Economics), and cross-cutting fixes."""

    def test_pm_feat_031_wardrobe_prop_continuity_and_exports(self, tmp_path):
        import json
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            IKEA_ASMR_BIBLE,
            get_domain_wardrobe_prop_spec,
        )
        from omni_director.schemas import (
            MasterWardrobePropBible,
            SceneArtContinuitySpec,
            ScenePropContinuityState,
            SceneWardrobeStateSpec,
        )
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )
        from omni_director.tools.wardrobe_props import (
            compile_wardrobe_prop_bible,
            detect_prop_state_transitions,
            export_wardrobe_prop_bundle,
            format_art_continuity_token,
            validate_reference_slot_budget,
        )

        # 1. detect_prop_state_transitions: unmotivated damaged->intact & left->right hand swap
        sc1 = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        sc2 = IKEA_ASMR_BIBLE.scenes[1].model_copy(deep=True)
        sc1.scene_index = 1
        sc2.scene_index = 2
        sc1.art_continuity_spec = SceneArtContinuitySpec(
            scene_index=1,
            prop_states=[ScenePropContinuityState(prop_id="PROP_A", prop_name="Hero Box", action_state="damaged")],
        )
        sc2.art_continuity_spec = SceneArtContinuitySpec(
            scene_index=2,
            prop_states=[ScenePropContinuityState(prop_id="PROP_A", prop_name="Hero Box", action_state="intact")],
        )
        rev_violations = detect_prop_state_transitions([sc1, sc2])
        assert len(rev_violations) == 1
        assert rev_violations[0]["violation_type"] == "damaged_reversal"

        sc1.art_continuity_spec.prop_states[0].action_state = "in_hand_left"
        sc2.art_continuity_spec.prop_states[0].action_state = "in_hand_right"
        hand_violations = detect_prop_state_transitions([sc1, sc2])
        assert len(hand_violations) == 1
        assert hand_violations[0]["violation_type"] == "unmotivated_hand_swap"

        # Motivated transition passes
        sc2.art_continuity_spec.continuity_delta_note = "Actor passes box from left to right hand"
        assert detect_prop_state_transitions([sc1, sc2]) == []

        # 2. validate_reference_slot_budget (<= 3 slots)
        within_ok, slots_ok = validate_reference_slot_budget(1, 1, 1)
        assert within_ok is True
        assert len(slots_ok) == 3
        assert slots_ok[0].startswith("<image_1>:")

        within_over, slots_over = validate_reference_slot_budget(2, 2, 2)
        assert within_over is False
        assert len(slots_over) == 3

        # 3. compile_wardrobe_prop_bible
        wp_bible = compile_wardrobe_prop_bible(IKEA_ASMR_BIBLE)
        assert isinstance(wp_bible, MasterWardrobePropBible)
        assert wp_bible.bible_id.startswith("ART-BIBLE-")
        assert wp_bible.total_looks >= 1
        assert wp_bible.total_hero_props >= 1
        assert len(wp_bible.scene_art_specs) == len(IKEA_ASMR_BIBLE.scenes)
        assert wp_bible.pull_list_ready is True

        # 4. 6-domain calibration
        for domain in DOMAIN_ARCHETYPES:
            spec = get_domain_wardrobe_prop_spec(domain)
            assert spec["domain_archetype"] == domain
            assert spec["prop_id"]
            assert spec["wardrobe_look_defaults"]["look_id"] == "LOOK_A"
            assert len(spec["hero_props"]) >= 1
            assert len(spec["dressing_anchors"]) >= 1

        # 5. [WARDROBE-LOCK: / [PROP-STATE: prompt audit + healing + compile_clean_omni_prompt stripping
        art_token = format_art_continuity_token(wp_bible.scene_art_specs[0])
        assert "[WARDROBE-LOCK:" in art_token
        assert "[PROP-STATE:" in art_token
        cleaned_art = compile_clean_omni_prompt(f"{art_token} Crisp Scandinavian tabletop framing.")
        assert "[WARDROBE-LOCK:" not in cleaned_art
        assert "[PROP-STATE:" not in cleaned_art

        bad_scene = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        bad_scene.art_continuity_spec = SceneArtContinuitySpec(
            scene_index=1,
            wardrobe_states=[SceneWardrobeStateSpec(character_id="HERO", look_id="LOOK_A", garment_summary="Linen apron")],
            prop_states=[ScenePropContinuityState(prop_id="PROP_BOX", prop_name="Flat Pack", action_state="intact")],
            assigned_reference_slots=["<image_1>:w1", "<image_2>:e1", "<image_3>:p1", "<image_4>:extra"],
            slot_contention_detected=True,
        )
        bad_audit = audit_omni_scene_prompt(bad_scene, bible=IKEA_ASMR_BIBLE)
        assert bad_audit.art_continuity_compliant is False

        healed = heal_omni_scene_prompt(bad_scene, bible=IKEA_ASMR_BIBLE)
        assert len(healed.healed.art_continuity_spec.assigned_reference_slots) <= 3
        assert healed.healed.art_continuity_spec.slot_contention_detected is False
        assert "[WARDROBE-LOCK:" in healed.healed.omni_prose_prompt
        assert "[PROP-STATE:" in healed.healed.omni_prose_prompt
        assert healed.audit.art_continuity_compliant is True

        # 6. export_wardrobe_prop_bundle
        art_out = tmp_path / "art_dept_bundle"
        exported = export_wardrobe_prop_bundle(IKEA_ASMR_BIBLE, art_out)
        for fname in ("wardrobe_prop_bible.json", "prop_continuity_matrix.csv", "art_dept_pull_list.md"):
            fpath = art_out / fname
            assert fpath.is_file()
            assert fpath.stat().st_size > 0
        assert json.loads((art_out / "wardrobe_prop_bible.json").read_text(encoding="utf-8"))["bible_id"] == wp_bible.bible_id
        assert len(exported) == 3

    def test_pm_feat_032_render_economics_and_guardrails(self, tmp_path):
        import json
        import pytest
        from omni_director import DirectorPipeline
        from omni_director.cli import main as cli_main
        from omni_director.config import validate_model_identifier
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            IKEA_ASMR_BIBLE,
            get_domain_render_economics_spec,
        )
        from omni_director.schemas import MasterRenderEconomicsManifest
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )
        from omni_director.tools.render_economics import (
            check_render_budget_guardrail,
            compile_render_economics_manifest,
            estimate_scene_compute_cost,
            export_render_economics_bundle,
            format_render_profile_token,
            get_2026_model_matrix_rates,
        )

        # 1. 2026 Model Matrix Rates + zero legacy models
        rates = get_2026_model_matrix_rates()
        rate_ids = {r.model_id for r in rates}
        assert rate_ids == {
            "gemini-4-argon",
            "gemini-3.8-flash",
            "gemini-3-pro-image",
            "gemini-omni-1.1-flash-preview",
        }
        for r in rates:
            validate_model_identifier(r.model_id, "test_rate")
            for legacy in ("3.1", "3.0", "2.5", "2.0", "1.5", "gpt-", "claude-"):
                assert legacy not in r.model_id

        # 2. estimate_scene_compute_cost & compile_render_economics_manifest
        est = estimate_scene_compute_cost(IKEA_ASMR_BIBLE.scenes[0], planned_takes=3, mode="mode_a_4step")
        assert est.planned_takes == 3
        assert len(est.takes) == 3
        assert est.estimated_scene_usd > 0.0
        assert est.render_profile_token.startswith("[RENDER-PROFILE:")

        manifest = compile_render_economics_manifest(IKEA_ASMR_BIBLE, max_budget_usd=50.0)
        assert isinstance(manifest, MasterRenderEconomicsManifest)
        assert manifest.dry_run_billable_usd == 0.0
        assert len(manifest.scene_estimates) == len(IKEA_ASMR_BIBLE.scenes)
        assert manifest.guardrail.simulation_savings_vs_aicp_pct > 90.0

        # 3. 6-domain calibration
        for domain in DOMAIN_ARCHETYPES:
            spec = get_domain_render_economics_spec(domain)
            assert spec["domain_archetype"] == domain
            assert spec["max_render_budget_usd"] > 0.0
            assert spec["planned_takes_per_cut"] >= 1
            assert spec["default_prompt_mode"] in ("mode_a_4step", "mode_b_6step")

        # 4. check_render_budget_guardrail
        ok_guardrail, ok_msg = check_render_budget_guardrail(manifest, 100.0)
        assert ok_guardrail is True
        assert "passed" in ok_msg.lower()

        fail_guardrail, fail_msg = check_render_budget_guardrail(manifest, 0.01)
        assert fail_guardrail is False
        assert "exceeded" in fail_msg.lower()

        # 5. DirectorPipeline live-render ValueError abort & CLI --max-render-usd
        with pytest.raises(ValueError, match="max-render-usd"):
            DirectorPipeline().run(
                preset_name="ikea-asmr",
                output_dir=str(tmp_path / "live_abort_pipe"),
                render_video=True,
                dry_run=False,
                max_render_budget_usd=0.01,
            )

        rc = cli_main([
            "run",
            "--preset", "ikea-asmr",
            "--render-video",
            "--live",
            "--max-render-usd", "0.01",
            "--output-dir", str(tmp_path / "live_abort_cli"),
        ])
        assert rc == 1

        # 6. [RENDER-PROFILE: prompt audit + healing + compile_clean_omni_prompt stripping
        econ_token = format_render_profile_token(manifest.scene_estimates[0])
        assert econ_token.startswith("[RENDER-PROFILE:")
        cleaned_econ = compile_clean_omni_prompt(f"{econ_token} Precision tabletop reveal.")
        assert "[RENDER-PROFILE:" not in cleaned_econ

        bible_over = IKEA_ASMR_BIBLE.model_copy(deep=True)
        bible_over.master_render_economics_spec = compile_render_economics_manifest(bible_over, max_budget_usd=0.01)
        over_audit = audit_omni_scene_prompt(bible_over.scenes[0], bible=bible_over)
        assert over_audit.render_economics_compliant is False

        scene_missing_tok = IKEA_ASMR_BIBLE.scenes[0].model_copy(deep=True)
        scene_missing_tok.compute_estimate_spec = est
        scene_missing_tok.omni_prose_prompt = compile_clean_omni_prompt(scene_missing_tok.omni_prose_prompt)
        healed_econ = heal_omni_scene_prompt(scene_missing_tok, bible=IKEA_ASMR_BIBLE)
        assert "[RENDER-PROFILE:" in healed_econ.healed.omni_prose_prompt
        assert healed_econ.audit.render_economics_compliant is True

        # 7. export_render_economics_bundle
        econ_out = tmp_path / "econ_bundle"
        econ_files = export_render_economics_bundle(IKEA_ASMR_BIBLE, econ_out)
        for fname in ("render_economics_manifest.json", "take_variant_ledger.csv", "ai_compute_estimate.md"):
            fpath = econ_out / fname
            assert fpath.is_file()
            assert fpath.stat().st_size > 0
        loaded_econ = json.loads((econ_out / "render_economics_manifest.json").read_text(encoding="utf-8"))
        assert loaded_econ["dry_run_billable_usd"] == 0.0
        assert len(econ_files) == 3

    def test_v216_cross_cutting_hud_auditor_presets_cli_and_council(self, tmp_path):
        import re
        import omni_director
        from omni_director import DirectorPipeline
        from omni_director.agents.council import ProductCouncilOrchestrator, ProductManagerAgent
        from omni_director.cli import handle_export
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import ProductionBundle
        from omni_director.telemetry import KNOWN_PRODUCTION_ARTIFACTS, RuntimeTelemetry, verify_bundle_checksums
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.nle_export import export_all_nle_artifacts
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt

        # 1. get_preset_bible("ikea-asmr") hydrates v2.15 + v2.16 master specs
        ikea = get_preset_bible("ikea-asmr")
        assert ikea.master_s3d_spec is not None
        assert ikea.master_accessibility_spec is not None
        assert ikea.master_wardrobe_prop_bible is not None
        assert ikea.master_render_economics_spec is not None

        # 2. Dark-room HTML5 animatic cross-cutting HUD & a11y checks
        html_dir = tmp_path / "html_v216"
        bundle = ProductionBundle(bible=ikea, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[])
        html_path = compile_storyboard_html(bundle, html_dir)
        html = html_path.read_text(encoding="utf-8")

        assert "isAccessibilityAdHUDOpen" in html
        assert "showCinemaToast" not in html
        assert 'aria-controls="modal-s3d-stereography"' in html
        assert 'aria-controls="modal-accessibility-ad"' in html
        assert "btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false')" in html
        assert 'id="modal-hud-command-palette"' in html
        assert 'id="modal-art-wardrobe-continuity"' in html
        assert 'id="modal-render-economics"' in html
        assert "e.key === '/'" in html
        assert "e.key === '\\\\'" in html
        assert "e.key === ';'" in html
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html)

        # 3. Hyphenated [S3D-RIG: and [AD-CUE: prompt audit + AuditResult flags
        sample_prose = (
            "At 00:00-00:08 in Minimalist Stockholm Loft, shot on 35mm Prime lens at 180-degree shutter (1/48s), "
            "locked tripod framing with tactile wood-grain contact and crisp diegetic foley click. "
            "[S3D-RIG: 65.0mm IO | Conv: 2.00m | +Parallax: 1.50% | fmt=mv_hevc] "
            '[AD-CUE: "Birch box unfolds smoothly." @ 0.50-3.00s | CVAA=PASS] '
            "[WARDROBE-LOCK: HERO:LOOK_A(crisp_starched)][PROP-STATE: PROP_KNIFE_01=intact@end_grain_walnut_block] "
            "[RENDER-PROFILE: SC01 | mode_a_4step | takes=2 | dur=8s | est=$4.09]"
        )
        res = audit_omni_scene_prompt(sample_prose)
        assert res.s3d_rig_compliant is True
        assert res.ad_cue_compliant is True
        assert res.art_continuity_compliant is True
        assert res.render_economics_compliant is True
        assert res.details.get("s3d_rig_compliant") is True
        assert res.details.get("ad_cue_compliant") is True

        # 4. ProductManagerAgent >= 34 proposals with distinct non-placeholder PM-FEAT-029..034
        pm = ProductManagerAgent()
        proposals = pm.inspect_product(ikea)
        assert len(proposals) >= 34
        prop_by_id = {p.feature_id: p for p in proposals}
        assert "PM-FEAT-033" in prop_by_id
        assert "PM-FEAT-034" in prop_by_id
        problems = set()
        solutions = set()
        for fid in ("PM-FEAT-029", "PM-FEAT-030", "PM-FEAT-031", "PM-FEAT-032", "PM-FEAT-033", "PM-FEAT-034"):
            assert fid in prop_by_id
            p = prop_by_id[fid]
            assert p.priority == "P0"
            assert p.status == "implemented"
            assert len(p.problem_statement.strip()) > 40
            assert len(p.proposed_solution.strip()) > 40
            assert "TODO" not in p.problem_statement and "placeholder" not in p.problem_statement.lower()
            assert "TODO" not in p.proposed_solution and "placeholder" not in p.proposed_solution.lower()
            problems.add(p.problem_statement)
            solutions.add(p.proposed_solution)
        assert len(problems) == 6
        assert len(solutions) == 6

        # 5. CLI handle_export (--format art-dept, --format economics, granular flags) & checksums
        cli_art = tmp_path / "cli_art"
        assert handle_export(["--preset", "ikea-asmr", "--format", "art-dept", "--output-dir", str(cli_art)]) == 0
        for fname in ("wardrobe_prop_bible.json", "prop_continuity_matrix.csv", "art_dept_pull_list.md"):
            assert (cli_art / fname).is_file()

        cli_econ = tmp_path / "cli_econ"
        assert handle_export(["--preset", "ikea-asmr", "--format", "economics", "--output-dir", str(cli_econ)]) == 0
        for fname in ("render_economics_manifest.json", "take_variant_ledger.csv", "ai_compute_estimate.md"):
            assert (cli_econ / fname).is_file()

        cli_gran = tmp_path / "cli_gran_v216"
        assert handle_export([
            "--preset", "ikea-asmr", "--format", "edl",
            "--wardrobe-json", "--prop-csv", "--pull-list-md",
            "--economics-json", "--takes-csv", "--compute-md",
            "--output-dir", str(cli_gran),
        ]) == 0
        for fname in (
            "wardrobe_prop_bible.json",
            "prop_continuity_matrix.csv",
            "art_dept_pull_list.md",
            "render_economics_manifest.json",
            "take_variant_ledger.csv",
            "ai_compute_estimate.md",
        ):
            assert fname in KNOWN_PRODUCTION_ARTIFACTS
            assert (cli_gran / fname).is_file()

        tel_dir = tmp_path / "v216_full_telemetry"
        DirectorPipeline().run(preset_name="ikea-asmr", output_dir=str(tel_dir), dry_run=True, render_video=False)
        export_all_nle_artifacts(ikea, tel_dir, fps=24)
        RuntimeTelemetry(project_title=ikea.project_title).write_manifest(tel_dir)
        ok_tel, errs_tel = verify_bundle_checksums(tel_dir)
        assert ok_tel is True and errs_tel == [], f"Checksum verification failed: {errs_tel}"

        # 6. ProductCouncilOrchestrator audit & convene_council >= 90.0
        orchestrator = ProductCouncilOrchestrator()
        audit_rep = orchestrator.audit(ikea)
        assert audit_rep.version == omni_director.__version__
        assert audit_rep.passed is True
        assert audit_rep.critical_findings_count == 0
        assert audit_rep.overall_score >= 90.0

        convene_rep = orchestrator.convene_council(bible=ikea, bundle=bundle, output_dir=html_dir)
        assert convene_rep.version == omni_director.__version__
        assert convene_rep.passed is True
        assert convene_rep.critical_findings_count == 0
        assert convene_rep.overall_score >= 90.0


class TestV217MotionGraphicsAndOtioCoherenceFeatures:
    """Verifies v2.17.0 PM-FEAT-033 (Motion Graphics), PM-FEAT-034 (OTIO Coherence), and cross-cutting fixes."""

    def test_pm_feat_033_motion_graphics_schemas_calibrations_audit_and_exports(self, tmp_path):
        import json
        import omni_director
        import omni_director.schemas as schemas_mod
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            IKEA_ASMR_BIBLE,
            get_domain_motion_graphics_spec,
        )
        from omni_director.schemas import (
            BrandEndcardSpec,
            CompositeStrategyEnum,
            GraphicLayerRoleEnum,
            GraphicSuperCueSpec,
            MasterMotionGraphicsManifest,
            SceneMotionGraphicsSpec,
            TypographyPlacementSpec,
        )
        from omni_director.tools.motion_graphics import (
            MAX_SUPER_WPM,
            MIN_WCAG_CONTRAST_RATIO,
            compile_motion_graphics_manifest,
            compute_effective_wpm,
            compute_wcag_contrast_ratio,
            export_motion_graphics_bundle,
            format_motion_graphics_token,
        )
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )

        # 1. Schemas, package exports & __version__
        assert omni_director.__version__ in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        expected_033_exports = (
            "get_domain_motion_graphics_spec",
            "GraphicLayerRoleEnum",
            "CompositeStrategyEnum",
            "TypographyPlacementSpec",
            "GraphicSuperCueSpec",
            "BrandEndcardSpec",
            "SceneMotionGraphicsSpec",
            "MasterMotionGraphicsManifest",
        )
        for sym in expected_033_exports:
            assert hasattr(omni_director, sym), f"Missing omni_director.{sym}"
            assert sym in omni_director.__all__, f"Missing {sym} in omni_director.__all__"
        for sym in expected_033_exports[1:]:
            assert sym in schemas_mod.__all__, f"Missing {sym} in schemas.__all__"

        # 2. 6-domain calibrations
        for domain in DOMAIN_ARCHETYPES:
            cal = get_domain_motion_graphics_spec(domain)
            assert cal["domain_archetype"] == domain
            assert cal["primary_typeface"]
            assert cal["secondary_typeface"]
            assert cal["max_wpm"] <= MAX_SUPER_WPM
            assert 2.5 <= cal["endcard_spec"]["duration_sec"] <= 3.0

        # 3. automotive_robotics legal super, WPM <= 180, WCAG contrast >= 4.5
        auto_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        auto_bible.domain_archetype = "automotive_robotics"
        auto_bible.master_motion_graphics = None
        for sc in auto_bible.scenes:
            sc.motion_graphics_spec = None
        auto_manifest = get_domain_motion_graphics_spec(auto_bible)
        assert isinstance(auto_manifest, MasterMotionGraphicsManifest)
        assert auto_manifest.legal_supers_compliant is True
        assert auto_manifest.max_wpm_detected <= MAX_SUPER_WPM
        assert auto_manifest.all_safe_zones_cleared is True
        all_cues = [c for sg in auto_manifest.scene_graphics for c in sg.cues]
        legal_cues = [c for c in all_cues if c.role == GraphicLayerRoleEnum.LEGAL_DISCLAIMER]
        assert len(legal_cues) >= 1
        assert "Closed course" in legal_cues[0].copy_text
        for cue in all_cues:
            _, wpm = compute_effective_wpm(cue.copy_text, cue.display_duration_sec)
            assert wpm <= MAX_SUPER_WPM
            assert cue.placement.wcag_contrast_ratio >= MIN_WCAG_CONTRAST_RATIO
        assert compute_wcag_contrast_ratio("#F8FAFC", "#090D16") >= 15.0

        # 4. Token stripping in compile_clean_omni_prompt + audit & heal
        tok = format_motion_graphics_token(auto_manifest.scene_graphics[-1], endcard=auto_manifest.endcard)
        assert "[GFX-SUPER:" in tok
        assert "[GFX-CLEANPLATE:" in tok
        assert "[ENDCARD:" in tok
        stripped = compile_clean_omni_prompt(f"{tok} Sleek electric coupe sweeps through twilight curve.")
        assert "[GFX-SUPER:" not in stripped
        assert "[GFX-CLEANPLATE:" not in stripped
        assert "[ENDCARD:" not in stripped

        bad_scene = auto_bible.scenes[0].model_copy(deep=True)
        bad_scene.motion_graphics_spec = SceneMotionGraphicsSpec(
            scene_index=1,
            cues=[
                GraphicSuperCueSpec(
                    cue_id="GFX_BAD_01",
                    scene_index=1,
                    role=GraphicLayerRoleEnum.KINETIC_HEADLINE,
                    copy_text="Ultra high velocity engineering performance precision aerodynamic super text",
                    word_count=9,
                    display_duration_sec=1.0,
                    effective_wpm=540.0,
                    in_smpte="00:00:00:12",
                    out_smpte="00:00:01:12",
                    composite_strategy=CompositeStrategyEnum.POST_COMP_CLEANPLATE,
                    animation_preset="telemetry_precision_slide",
                    placement=TypographyPlacementSpec(
                        anchor_zone="lower_unsafe",
                        normalized_x=0.92,
                        normalized_y=0.90,
                        max_width_pct=85.0,
                        font_family="Space Grotesk",
                        font_weight=700,
                        min_font_px_1080p=14,
                        fill_hex="#333333",
                        backdrop_scrim_opacity=0.10,
                        wcag_contrast_ratio=1.6,
                    ),
                    reframe_cleared_ratios=["16:9"],
                    legibility_audit_passed=False,
                )
            ],
            cleanplate_negative_space_pct=12.0,
            cleanplate_zone="upper_left_third",
            gfx_prompt_token="",
            legibility_score=0.0,
        )
        bad_audit = audit_omni_scene_prompt(bad_scene, bible=auto_bible)
        assert bad_audit.motion_graphics_compliant is False

        healed = heal_omni_scene_prompt(bad_scene, bible=auto_bible)
        assert healed.audit.motion_graphics_compliant is True
        healed_gfx = healed.healed.motion_graphics_spec
        assert healed_gfx.cleanplate_negative_space_pct >= 25.0
        assert healed_gfx.cues[0].effective_wpm <= MAX_SUPER_WPM
        assert healed_gfx.cues[0].placement.wcag_contrast_ratio >= MIN_WCAG_CONTRAST_RATIO
        assert "9:16" in healed_gfx.cues[0].reframe_cleared_ratios
        assert "[GFX-CLEANPLATE:" in healed.healed.omni_prose_prompt

        # 5. Bundle exports: MOGRT JSON / ASS / Brand End-Card MD
        gfx_dir = tmp_path / "gfx_bundle"
        exported = export_motion_graphics_bundle(auto_bible, gfx_dir, fps=24)
        for fname in ("motion_graphics_mogrt.json", "broadcast_supers.ass", "brand_endcard_spec.md"):
            fpath = gfx_dir / fname
            assert fpath.is_file() and fpath.stat().st_size > 0
        assert len(exported) == 3
        mogrt_data = json.loads((gfx_dir / "motion_graphics_mogrt.json").read_text(encoding="utf-8"))
        assert mogrt_data["schema"] == "omni_mogrt_v1"
        assert len(mogrt_data["cues"]) == auto_manifest.total_cues_count
        ass_text = (gfx_dir / "broadcast_supers.ass").read_text(encoding="utf-8")
        assert "[Script Info]" in ass_text and "Dialogue:" in ass_text
        endcard_md = (gfx_dir / "brand_endcard_spec.md").read_text(encoding="utf-8")
        assert "Brand End-Card Lockup" in endcard_md

    def test_pm_feat_034_otio_timeline_coherence_reconcile_and_exports(self, tmp_path):
        import json
        import omni_director
        import omni_director.schemas as schemas_mod
        from omni_director.presets import (
            IKEA_ASMR_BIBLE,
            get_domain_otio_coherence_spec,
            get_preset_bible,
        )
        from omni_director.schemas import (
            CoherenceCheckStatusEnum,
            CoherenceDomainPairEnum,
            CrossDeptCoherenceCheck,
            DepthOfFieldSpec,
            MasterOtioCoherenceManifest,
            OtioTrackSummarySpec,
            StorytellingMode,
        )
        from omni_director.tools.otio_coherence import (
            OTIO_TRACK_NAMES,
            compile_otio_coherence_manifest,
            compile_otio_timeline_dict,
            evaluate_cross_department_coherence,
            export_otio_coherence_bundle,
            format_otio_coherence_token,
            reconcile_cross_department_conflicts,
        )
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )

        # 1. Schemas & exports
        expected_034_exports = (
            "get_domain_otio_coherence_spec",
            "CoherenceDomainPairEnum",
            "CoherenceCheckStatusEnum",
            "CrossDeptCoherenceCheck",
            "OtioTrackSummarySpec",
            "MasterOtioCoherenceManifest",
        )
        for sym in expected_034_exports:
            assert hasattr(omni_director, sym), f"Missing omni_director.{sym}"
            assert sym in omni_director.__all__, f"Missing {sym} in omni_director.__all__"
        for sym in expected_034_exports[1:]:
            assert sym in schemas_mod.__all__, f"Missing {sym} in schemas.__all__"

        # 2. Pure-Python ASWF Timeline.1 .otio compilation with 7 tracks & Marker.2 pins
        ikea = get_preset_bible("ikea-asmr")
        otio_dict = compile_otio_timeline_dict(ikea, fps=24.0)
        assert otio_dict["OTIO_SCHEMA"] == "Timeline.1"
        tracks = otio_dict["tracks"]["children"]
        assert len(tracks) == 7
        assert tuple(t["name"] for t in tracks) == OTIO_TRACK_NAMES
        v1_markers = tracks[0]["markers"]
        assert len(v1_markers) == len(CoherenceDomainPairEnum)
        assert all(m["OTIO_SCHEMA"] == "Marker.2" for m in v1_markers)

        # 3. All 7 CoherenceDomainPairEnum checks
        checks = evaluate_cross_department_coherence(ikea)
        assert {c.pair for c in checks} == set(CoherenceDomainPairEnum)
        assert all(c.status == CoherenceCheckStatusEnum.PASS for c in checks)

        # 4. Auto-reconcilable conflict detection & deterministic reconciliation
        mismatch_bible = ikea.model_copy(deep=True)
        mismatch_bible.master_dof_spec = DepthOfFieldSpec(
            focal_length_mm=135,
            aperture_f_stop=11.0,
            focus_distance_m=2.0,
        )
        mismatch_bible.master_audio_mixer.master_lufs_target = -6.0
        pre_checks = {c.pair: c for c in evaluate_cross_department_coherence(mismatch_bible)}
        assert pre_checks[CoherenceDomainPairEnum.OPTICS_VS_DOF].status == CoherenceCheckStatusEnum.CONFLICT
        assert pre_checks[CoherenceDomainPairEnum.AUDIO_STEMS_VS_SPOTTING].status == CoherenceCheckStatusEnum.CONFLICT

        reconciled = reconcile_cross_department_conflicts(mismatch_bible)
        post_checks = {c.pair: c for c in evaluate_cross_department_coherence(reconciled)}
        assert post_checks[CoherenceDomainPairEnum.OPTICS_VS_DOF].status == CoherenceCheckStatusEnum.PASS
        assert post_checks[CoherenceDomainPairEnum.AUDIO_STEMS_VS_SPOTTING].status == CoherenceCheckStatusEnum.PASS

        # 5. Un-reconcilable Mode B > 40s conflict preservation
        mode_b_over = ikea.model_copy(deep=True)
        mode_b_over.storytelling_mode = StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        mode_b_over.total_runtime_seconds = 48
        mode_b_reconciled = reconcile_cross_department_conflicts(mode_b_over)
        mode_b_checks = {c.pair: c for c in evaluate_cross_department_coherence(mode_b_reconciled)}
        assert mode_b_checks[CoherenceDomainPairEnum.MODE_B_VS_RUNTIME_ECONOMICS].status == CoherenceCheckStatusEnum.CONFLICT
        assert mode_b_checks[CoherenceDomainPairEnum.MODE_B_VS_RUNTIME_ECONOMICS].auto_reconcilable is False

        # 6. Domain calibration & [OTIO-SYNC:]/[COHERENCE-LOCK:] token stripping + audit/heal
        otio_manifest = get_domain_otio_coherence_spec(ikea)
        assert isinstance(otio_manifest, MasterOtioCoherenceManifest)
        assert otio_manifest.coherence_score == 100.0
        assert otio_manifest.conflicts_count == 0
        tok = format_otio_coherence_token(otio_manifest)
        assert "[OTIO-SYNC:" in tok and "[COHERENCE-LOCK:" in tok
        cleaned = compile_clean_omni_prompt(f"{tok} Minimalist oak dowel locks cleanly.")
        assert "[OTIO-SYNC:" not in cleaned
        assert "[COHERENCE-LOCK:" not in cleaned

        bad_otio_manifest = otio_manifest.model_copy(deep=True)
        bad_otio_manifest.conflicts_count = 2
        bad_otio_manifest.coherence_score = 70.0
        bad_otio_bible = ikea.model_copy(deep=True)
        bad_otio_bible.master_otio_coherence = bad_otio_manifest
        bad_audit = audit_omni_scene_prompt(bad_otio_bible.scenes[0], bible=bad_otio_bible)
        assert bad_audit.otio_coherence_compliant is False
        healed_otio = heal_omni_scene_prompt(bad_otio_bible.scenes[0], bible=bad_otio_bible)
        assert healed_otio.audit.otio_coherence_compliant is True
        assert "[OTIO-SYNC:" in healed_otio.healed.omni_prose_prompt

        # 7. Bundle exports: .otio / coherence_matrix.json / coherence_readiness_report.md
        otio_dir = tmp_path / "otio_bundle"
        exported = export_otio_coherence_bundle(ikea, otio_dir, fps=24)
        for fname in ("production_timeline.otio", "coherence_matrix.json", "coherence_readiness_report.md"):
            fpath = otio_dir / fname
            assert fpath.is_file() and fpath.stat().st_size > 0
        assert len(exported) == 3
        otio_loaded = json.loads((otio_dir / "production_timeline.otio").read_text(encoding="utf-8"))
        assert otio_loaded["OTIO_SCHEMA"] == "Timeline.1"
        assert len(otio_loaded["tracks"]["children"]) == 7
        coh_loaded = json.loads((otio_dir / "coherence_matrix.json").read_text(encoding="utf-8"))
        assert coh_loaded["schema_version"] == "OTIO_0.16_COMPAT"
        assert len(coh_loaded["otio_sha256"]) == 64

    def test_v217_cross_cutting_fixes_cli_telemetry_hud_and_council(self, tmp_path):
        import json
        import re
        from omni_director import DirectorPipeline
        from omni_director.agents.council import ProductCouncilOrchestrator
        from omni_director.cli import handle_council, handle_export
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import ProductionBundle
        from omni_director.telemetry import KNOWN_PRODUCTION_ARTIFACTS, RuntimeTelemetry, verify_bundle_checksums
        from omni_director.tools.coverage import generate_scene_coverage
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.html_hud_v216 import (
            _synthesize_render_economics_spec,
            _synthesize_wardrobe_prop_bible,
        )
        from omni_director.tools.nle_export import export_all_nle_artifacts

        ikea = get_preset_bible("ikea-asmr")

        # 1. html_hud_v216 reads real MasterWardrobePropBible.scene_art_specs & MasterRenderEconomicsManifest.scene_estimates
        art_hud = _synthesize_wardrobe_prop_bible(ikea)
        assert len(art_hud["scene_entries"]) == len(ikea.master_wardrobe_prop_bible.scene_art_specs)
        econ_hud = _synthesize_render_economics_spec(ikea)
        assert len(econ_hud["scene_takes"]) == len(ikea.master_render_economics_spec.scene_estimates)
        model_ids = {m["model_id"] for m in econ_hud["model_breakdown"]}
        assert model_ids == {
            "gemini-4-argon",
            "gemini-3.8-flash",
            "gemini-3-pro-image",
            "gemini-omni-1.1-flash-preview",
        }

        # 2. coverage.py generate_scene_coverage(scene, bible) executes cleanly
        cov_with_bible = generate_scene_coverage(ikea.scenes[0], ikea)
        cov_no_bible = generate_scene_coverage(ikea.scenes[0], None)
        assert set(cov_with_bible.keys()) == {"master", "dynamic", "macro"}
        assert set(cov_no_bible.keys()) == {"master", "dynamic", "macro"}

        # 3. telemetry.py SAFE_KEYS preserve safe tokens while redacting secrets
        tel = RuntimeTelemetry(
            project_title=ikea.project_title,
            metadata={
                "render_profile_token": "[RENDER-PROFILE: SC01]",
                "art_continuity_token": "[WARDROBE-LOCK: HERO]",
                "gfx_prompt_token": "[GFX-CLEANPLATE: upper_left_third]",
                "otio_sync_token": "[OTIO-SYNC: frames=768]",
                "coherence_token": "[COHERENCE-LOCK: score=100.0]",
                "motion_graphics_cues_count": 4,
                "otio_coherence_score": 100.0,
                "otio_conflicts_count": 0,
                "otio_sha256": "a" * 64,
                "api_key": "AIzaSyFakeSecretValue123456",
            },
        )
        sanitized = tel.to_dict()["metadata"]
        assert sanitized["render_profile_token"] == "[RENDER-PROFILE: SC01]"
        assert sanitized["coherence_token"] == "[COHERENCE-LOCK: score=100.0]"
        assert sanitized["otio_sha256"] == "a" * 64
        assert sanitized["api_key"] == "[REDACTED]"

        # 4. html_compiler.py contains v2.17 modals, hotkeys =/', Command Palette entries, closeSecondaryOpenHUDs & Escape dismissal
        html_dir = tmp_path / "html_v217"
        bundle = ProductionBundle(bible=ikea, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[])
        html = compile_storyboard_html(bundle, html_dir).read_text(encoding="utf-8")
        assert 'id="modal-motion-graphics-studio"' in html
        assert 'id="modal-otio-coherence"' in html
        assert "e.key === '='" in html
        assert 'e.key === "\'"' in html or "e.key === \"'\"" in html or "key: \"'\"" in html
        assert "id: 'motiongfx'" in html
        assert "id: 'otiocoherence'" in html
        assert "closeSecondaryOpenHUDs" in html
        assert "isMotionGfxHUDOpen" in html
        assert "isOtioCoherenceHUDOpen" in html
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html)

        # 5. CLI exports for single formats, bundle formats, granular flags, and export_all_nle_artifacts
        cli_single_checks = [
            ("mogrt-json", "motion_graphics_mogrt.json"),
            ("supers-ass", "broadcast_supers.ass"),
            ("endcard-md", "brand_endcard_spec.md"),
            ("otio", "production_timeline.otio"),
            ("coherence-json", "coherence_matrix.json"),
            ("coherence-md", "coherence_readiness_report.md"),
        ]
        for fmt_name, expected_file in cli_single_checks:
            sub_dir = tmp_path / f"cli_{fmt_name}"
            assert handle_export(["--preset", "ikea-asmr", "--format", fmt_name, "--output-dir", str(sub_dir)]) == 0
            assert expected_file in KNOWN_PRODUCTION_ARTIFACTS
            assert (sub_dir / expected_file).is_file()
            assert len(list(sub_dir.iterdir())) == 1

        nle_dir = tmp_path / "full_nle_v217"
        DirectorPipeline().run(preset_name="ikea-asmr", output_dir=str(nle_dir), dry_run=True, render_video=False)
        nle_res = export_all_nle_artifacts(ikea, nle_dir, fps=24)
        for _, expected_file in cli_single_checks:
            assert (nle_dir / expected_file).is_file()
        assert "production_timeline_otio" in nle_res
        assert "motion_graphics_mogrt_json" in nle_res
        RuntimeTelemetry(project_title=ikea.project_title).write_manifest(nle_dir)
        ok_nle, errs_nle = verify_bundle_checksums(nle_dir)
        assert ok_nle is True and errs_nle == [], f"Checksum verification failed: {errs_nle}"

        # 6. ProductCouncilOrchestrator & handle_council >= 90.0 with 0 critical findings
        pipe_dir = tmp_path / "pipeline_council_v217"
        run_bundle = DirectorPipeline().run(preset_name="ikea-asmr", output_dir=str(pipe_dir), dry_run=True, render_video=False)
        report = ProductCouncilOrchestrator().convene_council(bible=run_bundle.bible, bundle=run_bundle, output_dir=pipe_dir)
        assert report.version in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert report.passed is True
        assert report.critical_findings_count == 0
        assert report.overall_score >= 90.0

        council_cli_dir = tmp_path / "cli_council_v217"
        assert handle_council(["--preset", "ikea-asmr", "--output-dir", str(council_cli_dir)]) == 0
        persisted = json.loads((council_cli_dir / "production_bundle.json").read_text(encoding="utf-8"))
        assert persisted["council_report"]["overall_score"] >= 90.0
        assert persisted["council_report"]["critical_findings_count"] == 0
        ok_council, errs_council = verify_bundle_checksums(council_cli_dir)
        assert ok_council is True and errs_council == [], f"Council checksum verification failed: {errs_council}"

    def test_v217_adversary_hud_state_heal_and_pipeline_reconcile_contracts(self, tmp_path):
        import hashlib
        import json
        import pytest
        import omni_director
        import omni_director.tools as tools_mod
        from omni_director import DirectorPipeline
        from omni_director.presets import get_domain_motion_graphics_spec, get_preset_bible
        from omni_director.schemas import (
            CoherenceCheckStatusEnum,
            CoherenceDomainPairEnum,
            DepthOfFieldSpec,
            MasterMotionGraphicsManifest,
            MasterOtioCoherenceManifest,
            StorytellingMode,
        )
        from omni_director.telemetry import DISCOVERABLE_ARTIFACT_EXTENSIONS, RuntimeTelemetry
        from omni_director.tools.html_hud_v217 import (
            synthesize_v217_motion_graphics_state,
            synthesize_v217_otio_coherence_state,
        )
        from omni_director.tools.otio_coherence import compile_otio_coherence_manifest
        from omni_director.tools.prompt_auditor import heal_omni_scene_prompt

        # 1. Package exports & telemetry discoverable extensions (.ass, .otio)
        assert "build_v217_hud_bundle" in tools_mod.__all__
        assert hasattr(tools_mod, "build_v217_hud_bundle")
        assert "export_motion_graphics_bundle" in tools_mod.__all__
        assert "export_otio_coherence_bundle" in tools_mod.__all__
        assert "build_v217_hud_bundle" in omni_director.__all__
        assert hasattr(omni_director, "build_v217_hud_bundle")
        assert ".ass" in DISCOVERABLE_ARTIFACT_EXTENSIONS
        assert ".otio" in DISCOVERABLE_ARTIFACT_EXTENSIONS

        disc_dir = tmp_path / "discover_v217"
        sub_dir = disc_dir / "nested"
        sub_dir.mkdir(parents=True)
        (sub_dir / "extra_supers.ass").write_text("[Script Info]\nTitle: Extra\n", encoding="utf-8")
        (sub_dir / "extra_cut.otio").write_text('{"OTIO_SCHEMA": "Timeline.1"}\n', encoding="utf-8")
        checksums = RuntimeTelemetry(project_title="Discovery Check").compute_artifact_checksums(disc_dir)
        assert "nested/extra_supers.ass" in checksums
        assert "nested/extra_cut.otio" in checksums

        ikea = get_preset_bible("ikea-asmr")

        # 2. synthesize_v217_motion_graphics_state flows real GraphicSuperCueSpec & BrandEndcardSpec
        mgs_bible = ikea.model_copy(deep=True)
        real_mgs = get_domain_motion_graphics_spec(mgs_bible)
        assert isinstance(real_mgs, MasterMotionGraphicsManifest)
        first_cue = real_mgs.scene_graphics[0].cues[0]
        first_cue.copy_text = "HANDCRAFTED BIRCH JOINERY"
        first_cue.effective_wpm = 142.5
        first_cue.placement.wcag_contrast_ratio = 9.25
        real_mgs.endcard.cta_headline = "RESERVE YOUR STUDIO PIECE"
        mgs_bible.master_motion_graphics = real_mgs

        mgs_state = synthesize_v217_motion_graphics_state(mgs_bible)
        matched_cues = [c for c in mgs_state["scene_graphics"] if c.get("super_text") == "HANDCRAFTED BIRCH JOINERY"]
        assert len(matched_cues) == 1
        assert matched_cues[0]["wpm"] == pytest.approx(142.5, abs=0.1)
        assert matched_cues[0]["contrast_ratio"] == pytest.approx(9.25, abs=0.01)
        assert mgs_state["endcard"]["cta_text"] == "RESERVE YOUR STUDIO PIECE"

        # Injecting an over-WPM / low-contrast / unsafe cue surfaces truthfully (not masked by defaults)
        failing_bible = mgs_bible.model_copy(deep=True)
        failing_cue = failing_bible.master_motion_graphics.scene_graphics[0].cues[0]
        failing_cue.copy_text = "OVER SPEED LOW CONTRAST FAILING CUE"
        failing_cue.effective_wpm = 245.0
        failing_cue.placement.wcag_contrast_ratio = 2.1
        failing_cue.reframe_cleared_ratios = ["16:9"]
        failing_cue.legibility_audit_passed = False

        failing_state = synthesize_v217_motion_graphics_state(failing_bible)
        failing_rows = [c for c in failing_state["scene_graphics"] if c.get("super_text") == "OVER SPEED LOW CONTRAST FAILING CUE"]
        assert len(failing_rows) == 1
        assert failing_rows[0]["wpm"] == pytest.approx(245.0, abs=0.1)
        assert failing_rows[0]["contrast_ratio"] == pytest.approx(2.1, abs=0.01)
        assert failing_rows[0]["safe_zone_9x16"] is False
        assert failing_state["max_wpm_detected"] >= 245.0
        assert failing_state["min_contrast_ratio"] <= 2.1
        assert failing_state["all_safe_zones_cleared"] is False
        assert failing_state["legal_supers_compliant"] is False

        # 3. synthesize_v217_otio_coherence_state surfaces real CHK-01..07 rows, conflicts & otio_sha256
        otio_bible = ikea.model_copy(deep=True)
        real_otio = compile_otio_coherence_manifest(otio_bible, auto_reconcile=True)
        assert isinstance(real_otio, MasterOtioCoherenceManifest)
        otio_bible.master_otio_coherence = real_otio

        otio_state = synthesize_v217_otio_coherence_state(otio_bible)
        returned_ids = [c["check_id"] for c in otio_state["coherence_checks"]]
        from omni_director.schemas import CoherenceDomainPairEnum as _CDP
        assert len(returned_ids) == len(_CDP)
        for prefix in ("CHK-01", "CHK-02", "CHK-03", "CHK-04", "CHK-05", "CHK-06", "CHK-07", "CHK-08", "CHK-09", "CHK-10", "CHK-11"):
            assert any(cid.startswith(prefix) for cid in returned_ids), f"Missing {prefix} in {returned_ids}"
        expected_sha = hashlib.sha256(
            json.dumps(otio_state["otio_timeline_doc"], indent=2, sort_keys=True).encode("utf-8")
        ).hexdigest()
        assert otio_state["otio_sha256"] == expected_sha

        # Inject a genuine Mode B > 40s conflict and verify it surfaces truthfully
        mode_b_bible = ikea.model_copy(deep=True)
        mode_b_bible.storytelling_mode = StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        mode_b_bible.total_runtime_seconds = 48
        mode_b_manifest = compile_otio_coherence_manifest(mode_b_bible, auto_reconcile=True)
        mode_b_bible.master_otio_coherence = mode_b_manifest

        mode_b_state = synthesize_v217_otio_coherence_state(mode_b_bible)
        assert mode_b_state["conflicts_count"] > 0
        assert mode_b_state["shoot_day_ready"] is False
        chk05 = next(c for c in mode_b_state["coherence_checks"] if c["check_id"].startswith("CHK-05"))
        assert str(chk05["status"]).upper() == "CONFLICT"
        expected_mode_b_sha = hashlib.sha256(
            json.dumps(mode_b_state["otio_timeline_doc"], indent=2, sort_keys=True).encode("utf-8")
        ).hexdigest()
        assert mode_b_state["otio_sha256"] == expected_mode_b_sha

        # 4. heal_omni_scene_prompt preserves genuine un-reconcilable holds (Mode B > 40s)
        healed_hold = heal_omni_scene_prompt(mode_b_bible.scenes[0], bible=mode_b_bible)
        assert mode_b_bible.master_otio_coherence.conflicts_count > 0
        assert mode_b_bible.master_otio_coherence.shoot_day_ready is False
        assert healed_hold.audit.otio_coherence_compliant is False

        # 5. DirectorPipeline._ensure_domain_specs propagates reconcile_cross_department_conflicts onto original bible
        dirty_bible = ikea.model_copy(deep=True)
        dirty_bible.master_dof_spec = DepthOfFieldSpec(
            focal_length_mm=135,
            aperture_f_stop=11.0,
            focus_distance_m=2.0,
        )
        dirty_bible.master_audio_mixer.master_lufs_target = -6.0
        dirty_bible.master_otio_coherence = None

        returned_bible = DirectorPipeline._ensure_domain_specs(dirty_bible)
        assert returned_bible is dirty_bible
        expected_focal = int(dirty_bible.master_lens_package.focal_length_mm)
        expected_lufs = float(dirty_bible.master_broadcast_qc.loudness_compliance.target_integrated_lufs)
        assert dirty_bible.master_dof_spec.focal_length_mm == expected_focal
        assert abs(float(dirty_bible.master_audio_mixer.master_lufs_target) - expected_lufs) <= 0.1
        assert dirty_bible.master_otio_coherence is not None
        assert dirty_bible.master_otio_coherence.conflicts_count == 0
        assert dirty_bible.master_otio_coherence.shoot_day_ready is True
        chk_map = {c.pair: c for c in dirty_bible.master_otio_coherence.coherence_checks}
        assert chk_map[CoherenceDomainPairEnum.OPTICS_VS_DOF].status == CoherenceCheckStatusEnum.PASS
        assert chk_map[CoherenceDomainPairEnum.AUDIO_STEMS_VS_SPOTTING].status == CoherenceCheckStatusEnum.PASS


class TestV218RenderJobsAndPitchTreatment:
    """Verifies v2.18.0 PM-FEAT-035 (Render Jobs & QA), PM-FEAT-036 (Pitch Treatment & Diff), CLI, Telemetry & UX."""

    def test_pm_feat_035_render_jobs_mode_b_matrix_video_engine_and_exports(self, tmp_path):
        import csv
        import json
        import subprocess
        import pytest
        import omni_director
        import omni_director.schemas as schemas_mod
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            IKEA_ASMR_BIBLE,
            get_domain_render_job_spec,
            get_preset_bible,
        )
        from omni_director.schemas import (
            FrameAnchorHandoffSpec,
            MasterRenderJobManifest,
            RenderJobStatusEnum,
            SceneRenderJobSpec,
            TakeQaScorecardSpec,
        )
        from omni_director.tools.omni_video import GeminiOmniVideoEngine
        from omni_director.tools.render_economics import compile_render_economics_manifest
        from omni_director.tools.render_orchestrator import (
            compile_render_job_manifest,
            export_render_jobs_bundle,
            promote_scene_take,
        )

        # 1. Package & schema exports
        assert omni_director.__version__ in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        expected_035 = (
            "get_domain_render_job_spec",
            "RenderJobStatusEnum",
            "TakeQaScorecardSpec",
            "FrameAnchorHandoffSpec",
            "SceneRenderJobSpec",
            "MasterRenderJobManifest",
            "compile_render_job_manifest",
            "promote_scene_take",
            "export_render_jobs_bundle",
        )
        for sym in expected_035:
            assert hasattr(omni_director, sym), f"Missing omni_director.{sym}"
            assert sym in omni_director.__all__, f"Missing {sym} in omni_director.__all__"
        for sym in expected_035[1:6]:
            assert sym in schemas_mod.__all__, f"Missing {sym} in schemas.__all__"

        # 2. 6-domain calibrations & TakeVariantRecord seed alignment
        for domain in DOMAIN_ARCHETYPES:
            cal = get_domain_render_job_spec(domain)
            assert cal["domain_archetype"] == domain
            assert "max_luminance_drift_pct" in cal

            dom_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
            dom_bible.domain_archetype = domain
            dom_bible.master_render_economics_spec = compile_render_economics_manifest(dom_bible)
            rj_manifest = compile_render_job_manifest(dom_bible, domain_calibration=cal, dry_run=True)
            assert isinstance(rj_manifest, MasterRenderJobManifest)
            assert len(rj_manifest.jobs) == len(dom_bible.scenes)
            econ_by_sc = {e.scene_index: e for e in dom_bible.master_render_economics_spec.scene_estimates}
            for job in rj_manifest.jobs:
                expected_seeds = {t.take_id: t.seed for t in econ_by_sc[job.scene_index].takes}
                for card in job.take_scorecards:
                    assert card.seed == expected_seeds[card.take_id]

        # 3. promote_scene_take mutates hero, selected_take_id, seed, and recalculates overall_qa_score
        ikea_manifest = compile_render_job_manifest(IKEA_ASMR_BIBLE, dry_run=True)
        sc1_job = ikea_manifest.jobs[0]
        alt_card = next(c for c in sc1_job.take_scorecards if c.take_id != sc1_job.selected_take_id)
        promoted_manifest = promote_scene_take(ikea_manifest, sc1_job.scene_index, alt_card.take_id)
        new_sc1 = promoted_manifest.jobs[0]
        assert new_sc1.selected_take_id == alt_card.take_id
        assert new_sc1.seed == alt_card.seed
        assert new_sc1.qa_scorecard.promoted_hero is True
        assert sum(1 for c in new_sc1.take_scorecards if c.promoted_hero) == 1
        assert next(c for c in new_sc1.take_scorecards if c.take_id == alt_card.take_id).promoted_hero is True
        expected_avg = round(sum(j.qa_scorecard.composite_qa_score for j in promoted_manifest.jobs) / len(promoted_manifest.jobs), 2)
        assert promoted_manifest.overall_qa_score == expected_avg

        # 4. Mode B continuous bible FrameAnchorHandoffSpec chain
        sephora_ext = get_preset_bible("sephora-extension-40s")
        mode_b_manifest = compile_render_job_manifest(sephora_ext, dry_run=True)
        assert len(mode_b_manifest.frame_anchor_handoffs) == len(sephora_ext.scenes) - 1
        for i, handoff in enumerate(mode_b_manifest.frame_anchor_handoffs):
            assert isinstance(handoff, FrameAnchorHandoffSpec)
            assert handoff.continuity_locked is True
            assert len(handoff.end_frame_sha256) == 64
            assert mode_b_manifest.jobs[i + 1].previous_interaction_id == handoff.previous_interaction_id

        # 5. Legacy 3.1 rejection on SceneRenderJobSpec
        forbidden_legacy_id = "gemini-" + "3." + "1-pro"
        with pytest.raises(ValueError):
            SceneRenderJobSpec(
                job_id="rj-bad-01",
                scene_index=1,
                status=RenderJobStatusEnum.QA_PASSED,
                model_id=forbidden_legacy_id,
                selected_take_id="SC01_T1",
                seed=12345,
                qa_scorecard=TakeQaScorecardSpec(
                    scene_index=1,
                    take_id="SC01_T1",
                    seed=12345,
                    prompt_sha256_prefix="a" * 12,
                    temporal_stability_score=95.0,
                    prompt_adherence_score=95.0,
                    audio_sync_rms_db=-16.0,
                    reference_drift_score=95.0,
                    composite_qa_score=95.0,
                    promoted_hero=True,
                ),
            )

        # 6. GeminiOmniVideoEngine scene_filter + promote_take + Mode B previous_interaction_id chaining
        video_engine = GeminiOmniVideoEngine()
        all_renders = video_engine.render_production_scenes(sephora_ext)
        filtered_renders = video_engine.render_production_scenes(
            sephora_ext,
            scene_filter=[2],
            promote_take={2: "SC02_T2"},
        )
        assert len(filtered_renders) == 1
        assert filtered_renders[0]["scene_index"] == 2
        assert filtered_renders[0]["selected_take_id"] == "SC02_T2"
        assert filtered_renders[0]["previous_interaction_id"] == all_renders[0]["interaction_id"]

        # 7. export_render_jobs_bundle & bash -n check
        rj_dir = tmp_path / "render_jobs_out"
        exported = export_render_jobs_bundle(sephora_ext, rj_dir, fps=24)
        assert set(exported.keys()) == {
            "render_job_manifest_json",
            "take_qa_scorecard_csv",
            "rough_cut_assembly_sh",
        }
        manifest_loaded = json.loads((rj_dir / "render_job_manifest.json").read_text(encoding="utf-8"))
        assert len(manifest_loaded["jobs"]) == len(sephora_ext.scenes)
        with (rj_dir / "take_qa_scorecard.csv").open(encoding="utf-8", newline="") as f:
            csv_rows = list(csv.DictReader(f))
        expected_take_rows = sum(len(j.take_scorecards) or 1 for j in mode_b_manifest.jobs)
        assert len(csv_rows) == expected_take_rows and len(csv_rows) >= len(sephora_ext.scenes)
        sh_path = rj_dir / "rough_cut_assembly.sh"
        assert sh_path.is_file()
        bash_check = subprocess.run(["bash", "-n", str(sh_path)], capture_output=True, text=True, check=False)
        assert bash_check.returncode == 0, f"rough_cut_assembly.sh syntax error: {bash_check.stderr}"

    def test_pm_feat_036_pitch_treatment_revision_diff_lookbook_and_exports(self, tmp_path):
        import json
        import re
        import omni_director
        import omni_director.schemas as schemas_mod
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            IKEA_ASMR_BIBLE,
            get_domain_pitch_treatment_spec,
        )
        from omni_director.schemas import (
            BibleRevisionDeltaItem,
            BibleRevisionDiffReport,
            MasterPitchTreatmentSpec,
            ProductCouncilReport,
            ProductionBundle,
            TreatmentBoardSlideSpec,
            TreatmentSlideTypeEnum,
        )
        from omni_director.tools.pitch_treatment import (
            compile_pitch_treatment,
            diff_production_bibles,
            export_pitch_treatment_bundle,
            export_treatment_lookbook_html,
        )

        # 1. Package & schema exports
        expected_036 = (
            "get_domain_pitch_treatment_spec",
            "TreatmentSlideTypeEnum",
            "TreatmentBoardSlideSpec",
            "BibleRevisionDeltaItem",
            "BibleRevisionDiffReport",
            "MasterPitchTreatmentSpec",
            "compile_pitch_treatment",
            "diff_production_bibles",
            "export_treatment_lookbook_html",
            "export_pitch_treatment_bundle",
        )
        for sym in expected_036:
            assert hasattr(omni_director, sym), f"Missing omni_director.{sym}"
            assert sym in omni_director.__all__, f"Missing {sym} in omni_director.__all__"
        for sym in expected_036[1:6]:
            assert sym in schemas_mod.__all__, f"Missing {sym} in schemas.__all__"

        # 2. compile_pitch_treatment across all 6 domain archetypes
        for domain in DOMAIN_ARCHETYPES:
            cal = get_domain_pitch_treatment_spec(domain)
            assert cal["domain_archetype"] == domain
            dom_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
            dom_bible.domain_archetype = domain
            treatment = compile_pitch_treatment(dom_bible, domain_calibration=cal)
            assert isinstance(treatment, MasterPitchTreatmentSpec)
            slide_types = {s.slide_type for s in treatment.slides}
            assert {
                TreatmentSlideTypeEnum.COVER_LOGLINE,
                TreatmentSlideTypeEnum.COLOR_SCRIPT_PALETTE,
                TreatmentSlideTypeEnum.SCENE_BEAT_SPREAD,
                TreatmentSlideTypeEnum.BUDGET_ROI_SUMMARY,
            } <= slide_types
            assert cal["executive_tone"] in treatment.slides[0].subhead

        # 3. diff_production_bibles across MasterProductionBible, ProductionBundle & JSON paths
        base_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        targ_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        targ_bible.scenes[0].omni_prose_prompt = targ_bible.scenes[0].omni_prose_prompt + " Crisp oak dowel highlight."
        if targ_bible.scenes[0].optical_lens is not None:
            targ_bible.scenes[0].optical_lens.focal_length_mm = 50
        elif targ_bible.scenes[0].craft_camera is not None:
            targ_bible.scenes[0].craft_camera.focal_length_mm = 50
        if targ_bible.master_aicp_bid is not None and targ_bible.master_aicp_bid.top_sheet is not None:
            targ_bible.master_aicp_bid.top_sheet.grand_total_bid_usd += 5000.0
        if targ_bible.master_render_economics_spec is not None and targ_bible.master_render_economics_spec.guardrail is not None:
            targ_bible.master_render_economics_spec.guardrail.estimated_total_usd += 4.25

        diff_direct = diff_production_bibles(base_bible, targ_bible)
        assert isinstance(diff_direct, BibleRevisionDiffReport)
        assert diff_direct.baseline_sha256 != diff_direct.target_sha256
        assert diff_direct.scene_prompt_deltas_count >= 1
        assert diff_direct.aicp_budget_delta_usd == 5000.0
        assert diff_direct.render_compute_delta_usd == 4.25
        assert any("lens_mm" in d.field_path for d in diff_direct.deltas)

        b1_bundle = ProductionBundle(
            bible=base_bible,
            storyboard_html_path="",
            bundle_json_path="",
            council_report=ProductCouncilReport(project_title=base_bible.project_title, overall_score=96.0),
        )
        b2_bundle = ProductionBundle(
            bible=targ_bible,
            storyboard_html_path="",
            bundle_json_path="",
            council_report=ProductCouncilReport(project_title=targ_bible.project_title, overall_score=100.0),
        )
        bundle_diff = diff_production_bibles(b1_bundle, b2_bundle)
        assert bundle_diff.council_score_delta == 4.0

        b1_json = tmp_path / "base_bundle.json"
        b2_json = tmp_path / "targ_bundle.json"
        b1_json.write_text(b1_bundle.model_dump_json(indent=2), encoding="utf-8")
        b2_json.write_text(b2_bundle.model_dump_json(indent=2), encoding="utf-8")
        path_diff = diff_production_bibles(b1_json, b2_json)
        assert path_diff.total_changes == bundle_diff.total_changes
        assert path_diff.council_score_delta == 4.0

        # 4. export_treatment_lookbook_html print CSS, html.escape safety, SVG plates, zero dialog/external scripts
        clean_lookbook = export_treatment_lookbook_html(compile_pitch_treatment(IKEA_ASMR_BIBLE), IKEA_ASMR_BIBLE)
        assert not re.search(r"<script\b[^>]*\bsrc\s*=", clean_lookbook, re.IGNORECASE)
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", clean_lookbook)

        unsafe_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
        unsafe_bible.project_title = '<script>alert("xss")</script> Studio Pitch'
        unsafe_treatment = compile_pitch_treatment(unsafe_bible, baseline_bible=base_bible)
        lookbook_html = export_treatment_lookbook_html(unsafe_treatment, unsafe_bible)
        assert "@media print" in lookbook_html
        assert "page-break-after: always" in lookbook_html
        assert "<svg" in lookbook_html
        assert '<script>alert("xss")</script>' not in lookbook_html
        assert "&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;" in lookbook_html
        assert not re.search(r"<script\b", lookbook_html, re.IGNORECASE)

        # 5. export_pitch_treatment_bundle outputs
        pt_dir = tmp_path / "pitch_treatment_out"
        pt_exported = export_pitch_treatment_bundle(IKEA_ASMR_BIBLE, pt_dir)
        assert set(pt_exported.keys()) == {
            "director_treatment_lookbook_html",
            "director_treatment_brief_md",
            "pitch_treatment_manifest_json",
        }
        assert "@media print" in (pt_dir / "director_treatment_lookbook.html").read_text(encoding="utf-8")
        assert "# Executive Director's Treatment" in (pt_dir / "director_treatment_brief.md").read_text(encoding="utf-8")
        pt_json = json.loads((pt_dir / "pitch_treatment_manifest.json").read_text(encoding="utf-8"))
        assert len(pt_json["slides"]) >= 8

    def test_v218_auditor_cli_nle_telemetry_and_council_ordering(self, tmp_path):
        import json
        from omni_director.cli import main as cli_main
        from omni_director.presets import get_preset_bible
        from omni_director.telemetry import (
            DISCOVERABLE_ARTIFACT_EXTENSIONS,
            KNOWN_PRODUCTION_ARTIFACTS,
            RuntimeTelemetry,
            verify_bundle_checksums,
        )
        from omni_director.tools.nle_export import export_all_nle_artifacts
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )

        # 1. compile_clean_omni_prompt strips PM-FEAT-035/036 tokens
        raw_tagged = (
            "[RENDER-JOB: SC02 | take=SC02_T1 | seed=12345 | qa=95.0 | status=qa_passed] "
            "[FRAME-ANCHOR: S01->S02 | end_frame=End_Frame_01.png | luma_drift=1.4% | locked=True] "
            "[TREATMENT-BEAT: SC02 | slide=scene_beat_spread | tone=Couture | hook=Silk] "
            "Macro 50mm lens glides smoothly across brushed anodized aluminum."
        )
        cleaned = compile_clean_omni_prompt(raw_tagged)
        for tok in ("[RENDER-JOB:", "[FRAME-ANCHOR:", "[TREATMENT-BEAT:"):
            assert tok not in cleaned
        assert "Macro 50mm lens glides smoothly" in cleaned

        # 2. heal_omni_scene_prompt repairs missing/mismatched Mode B tokens & QA flags to score >= 90.0
        from omni_director.schemas import RenderJobStatusEnum
        from omni_director.tools.render_orchestrator import compile_render_job_manifest

        sephora_ext = get_preset_bible("sephora-extension-40s").model_copy(deep=True)
        sephora_rj = compile_render_job_manifest(sephora_ext, dry_run=True)
        bad_sc2 = sephora_ext.scenes[1].model_copy(deep=True)
        bad_job = sephora_rj.jobs[1].model_copy(deep=True)
        bad_job.status = RenderJobStatusEnum.QA_FLAGGED
        bad_job.qa_scorecard.composite_qa_score = 70.0
        bad_sc2.render_job_spec = bad_job
        bad_sc2.omni_prose_prompt = "[RENDER-JOB: SC02 | take=WRONG_TAKE | seed=999 | qa=70.0 | status=qa_flagged] " + compile_clean_omni_prompt(bad_sc2.omni_prose_prompt)
        bad_audit = audit_omni_scene_prompt(bad_sc2, bible=sephora_ext)
        assert bad_audit.render_orchestrator_compliant is False
        healed_sc2 = heal_omni_scene_prompt(bad_sc2, bible=sephora_ext)
        assert healed_sc2.audit.score >= 90.0
        assert healed_sc2.audit.render_orchestrator_compliant is True
        assert healed_sc2.audit.pitch_treatment_compliant is True
        assert "[RENDER-JOB:" in healed_sc2.healed.omni_prose_prompt
        assert "[FRAME-ANCHOR:" in healed_sc2.healed.omni_prose_prompt
        assert "[TREATMENT-BEAT:" in healed_sc2.healed.omni_prose_prompt

        # 3. export_all_nle_artifacts includes all 6 new files + telemetry registration & SAFE_KEYS
        ikea = get_preset_bible("ikea-asmr")
        nle_dir = tmp_path / "nle_all_v218"
        nle_res = export_all_nle_artifacts(ikea, nle_dir, fps=24)
        new_files = (
            "render_job_manifest.json",
            "take_qa_scorecard.csv",
            "rough_cut_assembly.sh",
            "director_treatment_lookbook.html",
            "director_treatment_brief.md",
            "pitch_treatment_manifest.json",
        )
        assert ".sh" in DISCOVERABLE_ARTIFACT_EXTENSIONS
        for fname in new_files:
            assert fname in KNOWN_PRODUCTION_ARTIFACTS
            assert (nle_dir / fname).is_file() and (nle_dir / fname).stat().st_size > 0
        assert "render_job_manifest_json" in nle_res
        assert "director_treatment_lookbook_html" in nle_res

        tel = RuntimeTelemetry(
            project_title=ikea.project_title,
            metadata={
                "render_job_token": "[RENDER-JOB: SC01]",
                "frame_anchor_token": "[FRAME-ANCHOR: S01->S02]",
                "render_qa_score": 95.8,
                "promoted_takes_count": 4,
                "treatment_token": "[TREATMENT-BEAT: SC01]",
                "treatment_slides_count": 11,
                "revision_deltas_count": 2,
                "api_key": "AIzaSySecretTestLeak987654",
            },
        )
        sanitized = tel.to_dict()["metadata"]
        for safe_k in (
            "render_job_token",
            "frame_anchor_token",
            "render_qa_score",
            "promoted_takes_count",
            "treatment_token",
            "treatment_slides_count",
            "revision_deltas_count",
        ):
            assert sanitized[safe_k] != "[REDACTED]"
        assert sanitized["api_key"] == "[REDACTED]"

        # 4. CLI tests: export render-jobs, export treatment, diff, and --export-nle --council --promote-take
        cli_rj_dir = tmp_path / "cli_rj"
        assert cli_main(["export", "--preset", "ikea-asmr", "--format", "render-jobs", "-o", str(cli_rj_dir), "--json"]) == 0
        assert (cli_rj_dir / "render_job_manifest.json").is_file()
        assert (cli_rj_dir / "rough_cut_assembly.sh").is_file()

        cli_pt_dir = tmp_path / "cli_pt"
        assert cli_main(["export", "--preset", "ikea-asmr", "--format", "treatment", "-o", str(cli_pt_dir), "--json"]) == 0
        assert (cli_pt_dir / "director_treatment_lookbook.html").is_file()
        assert (cli_pt_dir / "pitch_treatment_manifest.json").is_file()

        v1_path = tmp_path / "v1.json"
        v2_path = tmp_path / "v2.json"
        v1_path.write_text(ikea.model_dump_json(indent=2), encoding="utf-8")
        ikea_v2 = ikea.model_copy(deep=True)
        ikea_v2.project_title = "IKEA: Revised Cut"
        v2_path.write_text(ikea_v2.model_dump_json(indent=2), encoding="utf-8")
        diff_out = tmp_path / "cli_diff"
        assert cli_main(["diff", str(v1_path), str(v2_path), "-o", str(diff_out), "--json"]) == 0
        assert (diff_out / "bible_revision_diff.json").is_file()
        assert (diff_out / "bible_revision_diff.md").is_file()

        run_dir = tmp_path / "cli_run_council"
        rc = cli_main([
            "--preset", "ikea-asmr",
            "-o", str(run_dir),
            "--export-nle",
            "--council",
            "--promote-take", "1:B",
            "--json",
        ])
        assert rc == 0
        ok, errs = verify_bundle_checksums(run_dir)
        assert ok is True and errs == [], f"Checksum verification failed: {errs}"
        council_rep = json.loads((run_dir / "council_report.json").read_text(encoding="utf-8"))
        assert council_rep["overall_score"] == 100.0
        persisted_bundle = json.loads((run_dir / "production_bundle.json").read_text(encoding="utf-8"))
        assert persisted_bundle["bible"]["master_render_jobs"]["jobs"][0]["selected_take_id"] == "SC01_T2"

    def test_v218_html_dark_room_ux_pm_proposals_and_zero_deprecation_warnings(self, tmp_path):
        import re
        import warnings
        from omni_director.agents.agent import ParallelScenePromptAgent
        from omni_director.agents.council import ProductManagerAgent
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html

        ikea = get_preset_bible("ikea-asmr")
        bundle = ProductionBundle(bible=ikea, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[])
        html = compile_storyboard_html(bundle, tmp_path / "ux_v218").read_text(encoding="utf-8")

        # 1. PM-FEAT-035 & PM-FEAT-036 modals, buttons, SVG, hotkeys, and Command Palette entries
        for marker in (
            'id="modal-render-jobs"',
            'id="btn-render-jobs-animatic"',
            'id="render-anchor-svg"',
            'id="modal-pitch-treatment"',
            'id="btn-treatment-animatic"',
            "e.key === '`'",
            "e.key === '-'",
            "id: 'renderjobs'",
            "id: 'treatment'",
            "id: 'safeguides'",
        ):
            assert marker in html, f"Missing HTML UX marker: {marker}"

        # 2. closeSecondaryOpenHUDs() covers all secondary HUD state flags
        close_fn_match = re.search(r"function closeSecondaryOpenHUDs\s*\(\)\s*\{(.*?)\n\s*\}", html, re.DOTALL)
        assert close_fn_match is not None
        close_fn_body = close_fn_match.group(1)
        for state_flag in (
            "isReframeHUDOpen",
            "isQcHUDOpen",
            "isBlockingHUDOpen",
            "isReviewHUDOpen",
            "isC2paHUDOpen",
            "isSafetyHUDOpen",
            "isRenderJobsHUDOpen",
            "isPitchTreatmentHUDOpen",
        ):
            assert state_flag in close_fn_body, f"Missing {state_flag} in closeSecondaryOpenHUDs()"

        # 3. Dynamic .dept-count badges match launcher button counts inside each .dept-tray
        group_blocks = re.findall(
            r'<span class="dept-count">(\d+)</span>.*?<div class="dept-tray[^"]*"[^>]*>(.*?)</div>',
            html,
            re.DOTALL,
        )
        assert len(group_blocks) >= 5
        for badge_str, tray_html in group_blocks:
            button_count = len(re.findall(r"<button\b", tray_html))
            assert int(badge_str) == button_count, f"Badge {badge_str} != launcher count {button_count}"

        # 4. Zero blocking dialogs
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html)

        # 5. ProductManagerAgent includes PM-FEAT-035 and PM-FEAT-036 (42 proposals in v2.21.0)
        pm = ProductManagerAgent()
        proposals = pm.inspect_product(ikea)
        assert len(proposals) >= 48
        prop_ids = {p.feature_id for p in proposals}
        assert "PM-FEAT-035" in prop_ids
        assert "PM-FEAT-036" in prop_ids

        # 6. ParallelScenePromptAgent() produces zero DeprecationWarning
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            ParallelScenePromptAgent()
        dep_warnings = [w for w in caught if issubclass(w.category, DeprecationWarning)]
        assert dep_warnings == [], f"Unexpected DeprecationWarning(s): {[str(w.message) for w in dep_warnings]}"


class TestV219ImfDcpAndVoiceDucking:
    """Verifies v2.19.0 PM-FEAT-037 (IMF & DCI DCP), PM-FEAT-038 (Voice Casting & Ducking), CLI, HUD & Council."""

    def test_pm_feat_037_imf_dcp_manifest_and_xml_exports(self, tmp_path):
        import json
        import xml.etree.ElementTree as ET
        import omni_director
        import omni_director.schemas as schemas_mod
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            IKEA_ASMR_BIBLE,
            get_domain_imf_dcp_profile,
        )
        from omni_director.schemas import (
            DciTheatricalDcpSpec,
            ImfApplicationProfileEnum,
            ImfAssetTrackSpec,
            ImfCompositionPlaylistSpec,
            MasterImfDcpManifest,
        )
        from omni_director.tools.imf_dcp_packager import (
            compile_imf_dcp_manifest,
            export_imf_dcp_bundle,
        )

        # 1. Package & schema exports
        assert omni_director.__version__ in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        import omni_director.presets as presets_mod
        assert hasattr(presets_mod, "get_domain_imf_dcp_profile")
        expected_037 = (
            "ImfApplicationProfileEnum",
            "ImfAssetTrackSpec",
            "ImfCompositionPlaylistSpec",
            "DciTheatricalDcpSpec",
            "MasterImfDcpManifest",
            "compile_imf_dcp_manifest",
            "export_imf_dcp_bundle",
        )
        for sym in expected_037:
            assert hasattr(omni_director, sym), f"Missing omni_director.{sym}"
            assert sym in omni_director.__all__, f"Missing {sym} in omni_director.__all__"
        for sym in expected_037[:5]:
            assert sym in schemas_mod.__all__, f"Missing {sym} in schemas.__all__"

        # 2. 6-domain calibrations & MasterImfDcpManifest invariants
        for domain in DOMAIN_ARCHETYPES:
            cal = get_domain_imf_dcp_profile(domain)
            assert cal["domain_archetype"] == domain
            assert float(cal["jpeg2000_max_bitrate_mbps"]) <= 250.0

            dom_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
            dom_bible.domain_archetype = domain
            manifest = compile_imf_dcp_manifest(dom_bible, cal)
            assert isinstance(manifest, MasterImfDcpManifest)
            assert manifest.dcp_spec.jpeg2000_max_bitrate_mbps <= 250.0
            assert len(manifest.assets) >= 2
            assert len(manifest.cpls) >= 2
            assert manifest.deduplicated_picture_reuse_pct > 0.0

            asset_uuids = {a.asset_uuid for a in manifest.assets}
            for asset in manifest.assets:
                assert len(asset.sha256_digest) == 64
                int(asset.sha256_digest, 16)
            for cpl in manifest.cpls:
                assert cpl.linked_asset_uuids
                assert all(u in asset_uuids for u in cpl.linked_asset_uuids)

        # 3. XML exports & bundle persistence
        imf_dir = tmp_path / "imf_dcp_out"
        exported = export_imf_dcp_bundle(IKEA_ASMR_BIBLE, imf_dir)
        assert set(exported.keys()) == {
            "assetmap_xml",
            "pkl_xml",
            "cpl_master_xml",
            "imf_dcp_manifest_json",
            "dcp_cpl_spec_md",
        }
        for xml_name in ("ASSETMAP.xml", "PKL.xml", "CPL_master.xml"):
            xml_path = imf_dir / xml_name
            assert xml_path.is_file()
            root = ET.fromstring(xml_path.read_text(encoding="utf-8"))
            assert root.tag
        loaded_json = json.loads((imf_dir / "imf_dcp_manifest.json").read_text(encoding="utf-8"))
        assert loaded_json["dcp_spec"]["jpeg2000_max_bitrate_mbps"] <= 250.0
        assert loaded_json["deduplicated_picture_reuse_pct"] > 0.0
        assert "# SMPTE IMF & DCI Theatrical DCP Mastering Spec" in (imf_dir / "dcp_cpl_spec.md").read_text(encoding="utf-8")

    def test_pm_feat_037_and_038_auditor_and_telemetry_stripping(self):
        from omni_director.presets import get_preset_bible
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )

        # 1. Strip [MODE B CONTINUITY:], [RENDER-ORCHESTRATOR:], [IMF-CPL:], [VOICE-CAST:] tokens
        raw_prompt = (
            "[MODE B CONTINUITY: S01->S02 | end_frame=End_Frame_01.png | locked=True] "
            "[RENDER-ORCHESTRATOR: SC02 | take=SC02_T1 | qa=95.5] "
            "[IMF-CPL: cpl-001 | SC02 | profile=ST_2067_21_App2E | DCP: 2K_FLAT_1998x1080 @ 220.0Mbps] "
            "[VOICE-CAST: VO_NARRATOR | SC02 | DUCK: music=-7.5dB,amb=-4.5dB | VISEME-SYNC: cues=1,pass=100%,snr=9.0dB] "
            "Smooth 35mm dolly push across warm sunlit birch joinery."
        )
        cleaned = compile_clean_omni_prompt(raw_prompt)
        for tok in ("[MODE B CONTINUITY:", "[RENDER-ORCHESTRATOR:", "[IMF-CPL:", "[VOICE-CAST:"):
            assert tok not in cleaned
        assert "Smooth 35mm dolly push across warm sunlit birch joinery." in cleaned

        # 2. Audit & heal non-compliant IMF/DCP and Voice Ducking scene specs
        ikea = get_preset_bible("ikea-asmr").model_copy(deep=True)
        bad_bible = ikea.model_copy(deep=True)
        bad_bible.master_imf_dcp.dcp_spec.jpeg2000_max_bitrate_mbps = 320.0
        bad_bible.master_voice_ducking.dialogue_clarity_snr_min_db = 3.0
        bad_sc = bad_bible.scenes[0].model_copy(deep=True)
        bad_sc.voice_ducking_spec.dialogue_to_bgm_snr_db = 3.0
        bad_sc.voice_ducking_spec.viseme_cues[0].wps = 3.6
        bad_sc.omni_prose_prompt = compile_clean_omni_prompt(bad_sc.omni_prose_prompt)

        bad_audit = audit_omni_scene_prompt(bad_sc, bible=bad_bible)
        assert bad_audit.imf_dcp_compliant is False
        assert bad_audit.voice_ducking_compliant is False

        healed = heal_omni_scene_prompt(bad_sc, bible=bad_bible)
        assert healed.audit.score >= 90.0
        assert healed.audit.imf_dcp_compliant is True
        assert healed.audit.voice_ducking_compliant is True
        assert "[IMF-CPL:" in healed.healed.omni_prose_prompt
        assert "[VOICE-CAST:" in healed.healed.omni_prose_prompt

    def test_pm_feat_038_voice_casting_viseme_and_sidechain_ducking(self, tmp_path):
        import csv
        import json
        import omni_director
        import omni_director.schemas as schemas_mod
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            IKEA_ASMR_BIBLE,
            get_domain_voice_ducking_profile,
        )
        from omni_director.schemas import (
            MasterVoiceDuckingManifest,
            SceneVoiceDuckingSpec,
            SidechainDuckingKeyframe,
            VisemeClassEnum,
            VisemeLipSyncCue,
            VocalRegisterEnum,
            VoiceCastingProfile,
        )
        from omni_director.tools.voice_ducking import (
            compile_voice_ducking_manifest,
            export_voice_ducking_bundle,
        )

        # 1. Package & schema exports
        import omni_director.presets as presets_mod
        assert hasattr(presets_mod, "get_domain_voice_ducking_profile")
        expected_038 = (
            "VocalRegisterEnum",
            "VisemeClassEnum",
            "VoiceCastingProfile",
            "VisemeLipSyncCue",
            "SidechainDuckingKeyframe",
            "SceneVoiceDuckingSpec",
            "MasterVoiceDuckingManifest",
            "compile_voice_ducking_manifest",
            "export_voice_ducking_bundle",
        )
        for sym in expected_038:
            assert hasattr(omni_director, sym), f"Missing omni_director.{sym}"
            assert sym in omni_director.__all__, f"Missing {sym} in omni_director.__all__"
        for sym in expected_038[:7]:
            assert sym in schemas_mod.__all__, f"Missing {sym} in schemas.__all__"

        # 2. 6-domain calibrations, Preston Blair visemes, WPS <= 2.5, monotonic negative ducking & SNR >= 6.0
        for domain in DOMAIN_ARCHETYPES:
            cal = get_domain_voice_ducking_profile(domain)
            assert cal["domain_archetype"] == domain
            dom_bible = IKEA_ASMR_BIBLE.model_copy(deep=True)
            dom_bible.domain_archetype = domain
            vd_cfg = dict(cal)
            vd_cfg["register"] = VocalRegisterEnum(str(cal["vocal_register"]))
            vd = compile_voice_ducking_manifest(dom_bible, vd_cfg)
            assert isinstance(vd, MasterVoiceDuckingManifest)
            assert len(vd.casting_roster) >= 1
            assert any(p.vocal_register == VocalRegisterEnum(str(cal["vocal_register"])) for p in vd.casting_roster)
            assert vd.dialogue_clarity_snr_min_db >= 6.0
            assert vd.lip_sync_pass_rate_pct >= 90.0

            for sp in vd.scene_profiles:
                assert sp.dialogue_to_bgm_snr_db >= 6.0
                for cue in sp.viseme_cues:
                    assert cue.wps <= 2.5
                    assert len(cue.dominant_visemes) >= 1
                    assert all(isinstance(v, VisemeClassEnum) for v in cue.dominant_visemes)
                times = [kf.time_sec for kf in sp.ducking_keyframes]
                assert all(times[i] <= times[i + 1] for i in range(len(times) - 1))
                assert any(kf.attenuation_db < 0.0 for kf in sp.ducking_keyframes)

        # 3. Export bundle & verify stem_ducking_automation.csv headers
        vd_dir = tmp_path / "voice_ducking_out"
        exported = export_voice_ducking_bundle(IKEA_ASMR_BIBLE, vd_dir, fps=24)
        assert set(exported.keys()) == {
            "voice_casting_script_json",
            "stem_ducking_automation_csv",
            "adr_viseme_timing_md",
        }
        cast_json = json.loads((vd_dir / "voice_casting_script.json").read_text(encoding="utf-8"))
        assert len(cast_json["casting_roster"]) >= 1
        with (vd_dir / "stem_ducking_automation.csv").open(encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            headers = next(reader)
            rows = list(reader)
        assert headers == [
            "scene_index",
            "time_sec",
            "smpte_tc",
            "trigger_stem",
            "target_stem",
            "attenuation_db",
            "attack_ms",
            "release_ms",
        ]
        assert len(rows) >= 4
        assert "# Voice Casting, Viseme Lip-Sync & Sidechain Ducking Script" in (vd_dir / "adr_viseme_timing.md").read_text(encoding="utf-8")

    def test_v219_cli_exports_fps_baseline_and_retry_scene(self, tmp_path):
        import json
        import xml.etree.ElementTree as ET
        from omni_director.cli import handle_export, main as cli_main
        from omni_director.presets import get_preset_bible

        # 1. Single & bundle CLI exports for PM-FEAT-037 and PM-FEAT-038
        expected_cli_outputs = [
            ("imf-dcp", ("ASSETMAP.xml", "PKL.xml", "CPL_master.xml", "imf_dcp_manifest.json", "dcp_cpl_spec.md")),
            ("imf-assetmap", ("ASSETMAP.xml",)),
            ("imf-pkl", ("PKL.xml",)),
            ("imf-cpl", ("CPL_master.xml",)),
            ("dcp-spec", ("dcp_cpl_spec.md",)),
            ("voice-ducking", ("voice_casting_script.json", "stem_ducking_automation.csv", "adr_viseme_timing.md")),
            ("voice-cast", ("voice_casting_script.json",)),
            ("ducking-csv", ("stem_ducking_automation.csv",)),
            ("viseme-md", ("adr_viseme_timing.md",)),
        ]
        for fmt_name, expected_files in expected_cli_outputs:
            out_sub = tmp_path / f"cli_{fmt_name}"
            assert handle_export(["--preset", "ikea-asmr", "--format", fmt_name, "-o", str(out_sub)]) == 0
            for fname in expected_files:
                fpath = out_sub / fname
                assert fpath.is_file() and fpath.stat().st_size > 0
                if fname.endswith(".xml"):
                    ET.fromstring(fpath.read_text(encoding="utf-8"))

        # 2. --format all --baseline-bible emits bible_revision_diff.{json,md}
        ikea = get_preset_bible("ikea-asmr")
        baseline_bible = ikea.model_copy(deep=True)
        baseline_bible.project_title = "IKEA: Baseline V1"
        baseline_path = tmp_path / "baseline_bible.json"
        baseline_path.write_text(baseline_bible.model_dump_json(indent=2), encoding="utf-8")

        all_dir = tmp_path / "cli_all_baseline"
        assert handle_export([
            "--preset", "ikea-asmr",
            "--format", "all",
            "--baseline-bible", str(baseline_path),
            "-o", str(all_dir),
        ]) == 0
        assert (all_dir / "bible_revision_diff.json").is_file()
        assert (all_dir / "bible_revision_diff.md").is_file()
        assert (all_dir / "ASSETMAP.xml").is_file()
        assert (all_dir / "stem_ducking_automation.csv").is_file()

        # 3. run --fps 30 --export-nle forwards fps=30 to NLE/SRT/ducking exports
        fps30_dir = tmp_path / "cli_run_fps30"
        assert cli_main([
            "--preset", "ikea-asmr",
            "-o", str(fps30_dir),
            "--fps", "30",
            "--export-nle",
            "--json",
        ]) == 0
        assert "FCM: NON-DROP FRAME" in (fps30_dir / "timeline.edl").read_text(encoding="utf-8")
        fcpxml_text = (fps30_dir / "sequence.fcpxml").read_text(encoding="utf-8")
        assert 'frameDuration="1/30s"' in fcpxml_text and "FFVideoFormat1080p30" in fcpxml_text
        assert (fps30_dir / "subtitles.srt").is_file()

        # 4. run --retry-scene 2 increments retry_count and refreshes QA/handoffs
        retry_dir = tmp_path / "cli_run_retry"
        assert cli_main([
            "--preset", "sephora-extension-40s",
            "-o", str(retry_dir),
            "--retry-scene", "2",
            "--json",
        ]) == 0
        retry_bundle = json.loads((retry_dir / "production_bundle.json").read_text(encoding="utf-8"))
        jobs = retry_bundle["bible"]["master_render_jobs"]["jobs"]
        by_sc = {j["scene_index"]: j for j in jobs}
        assert by_sc[2]["retry_count"] >= 1
        assert by_sc[1]["retry_count"] == 0
        handoffs = retry_bundle["bible"]["master_render_jobs"]["frame_anchor_handoffs"]
        assert len(handoffs) == len(retry_bundle["bible"]["scenes"]) - 1
        assert all(h["continuity_locked"] is True for h in handoffs)

    def test_v219_hud_wcag_hotkeys_v218_binding_and_council_38_features(self, tmp_path):
        import re
        from omni_director.agents.council import ProductCouncilOrchestrator, ProductManagerAgent
        from omni_director.doctor import run_doctor
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import (
            BibleRevisionDeltaItem,
            BibleRevisionDiffReport,
            MasterPitchTreatmentSpec,
            ProductionBundle,
            TakeQaScorecardSpec,
            TreatmentBoardSlideSpec,
            TreatmentSlideTypeEnum,
        )
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.html_hud_v218 import (
            build_v218_hud_bundle,
            synthesize_v218_pitch_treatment_state,
            synthesize_v218_render_jobs_state,
        )
        from omni_director.tools.nle_export import export_all_nle_artifacts
        from omni_director.tools.render_orchestrator import compile_render_job_manifest, promote_scene_take

        ikea = get_preset_bible("ikea-asmr")
        html_dir = tmp_path / "hud_v219"
        bundle = ProductionBundle(bible=ikea, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[])
        html = compile_storyboard_html(bundle, html_dir).read_text(encoding="utf-8")

        # 1. PM-FEAT-037 & PM-FEAT-038 HUD DOM IDs, SVG, Command Palette & hotkeys } / {
        for marker in (
            'id="btn-imf-dcp"',
            'id="imfDcpModal"',
            'id="btn-voice-ducking"',
            'id="voiceDuckingModal"',
            'id="v219-ducking-svg"',
            "id: 'imfdcp'",
            "id: 'voiceducking'",
            "toggleImfDcpHUD",
            "toggleVoiceDuckingHUD",
            "isImfDcpHUDOpen",
            "isVoiceDuckingHUDOpen",
            "lastImfDcpOpener",
            "lastVoiceDuckingOpener",
            "_v217CloseSiblingHUDs",
        ):
            assert marker in html, f"Missing HTML marker: {marker}"

        kd_match = re.search(r"window\.addEventListener\(['\"]keydown['\"].*?^\s*\}\);", html, re.DOTALL | re.MULTILINE)
        assert kd_match is not None
        kd_block = kd_match.group(0)
        bound_literals = re.findall(r"e\.key\s*===\s*['\"]([^'\"]+)['\"]", kd_block)
        assert len(bound_literals) == len(set(bound_literals)), f"Duplicate hotkeys found: {bound_literals}"
        assert "}" in bound_literals and "{" in bound_literals

        close_fn_match = re.search(r"function closeSecondaryOpenHUDs\s*\([^)]*\)\s*\{(.*?)\n\s*\}", html, re.DOTALL)
        assert close_fn_match is not None
        assert "isImfDcpHUDOpen" in close_fn_match.group(1)
        assert "isVoiceDuckingHUDOpen" in close_fn_match.group(1)

        # 2. html_hud_v218 canonical SC01_T2 + MasterPitchTreatmentSpec + BibleRevisionDeltaItem + -pix_fmt yuv420p
        promoted_rj = promote_scene_take(compile_render_job_manifest(ikea, dry_run=True), 1, "SC01_T2")
        rj_bible = ikea.model_copy(deep=True)
        rj_bible.master_render_jobs = promoted_rj
        rj_state = synthesize_v218_render_jobs_state(rj_bible)
        sc1_state = next(j for j in rj_state["scene_jobs"] if j["scene_index"] == 1)
        assert sc1_state["hero_take"] == "B"
        assert sc1_state["selected_take_id"] == "SC01_T2"
        assert isinstance(promoted_rj.jobs[0].qa_scorecard, TakeQaScorecardSpec)

        pt_bible = ikea.model_copy(deep=True)
        pt_bible.master_pitch_treatment = MasterPitchTreatmentSpec(
            treatment_id="TRT-V219-TEST",
            project_title=pt_bible.project_title,
            slides=[
                TreatmentBoardSlideSpec(
                    slide_index=1,
                    slide_type=TreatmentSlideTypeEnum.COVER_LOGLINE,
                    headline="Hero Treatment",
                )
            ],
            revision_diff=BibleRevisionDiffReport(
                baseline_title="V1",
                target_title="V2",
                deltas=[
                    BibleRevisionDeltaItem(
                        section="Camera",
                        field_path="scenes[0].optical_lens.focal_length_mm",
                        previous_value="35",
                        current_value="50",
                        impact_severity="medium",
                    )
                ],
            ),
        )
        tr_state = synthesize_v218_pitch_treatment_state(pt_bible)
        assert tr_state["revision_diff"]["deltas"][0]["field_path"] == "scenes[0].optical_lens.focal_length_mm"
        assert tr_state["revision_diff"]["deltas"][0]["previous_value"] == "35"
        assert tr_state["revision_diff"]["deltas"][0]["current_value"] == "50"
        _, _, v218_js = build_v218_hud_bundle(pt_bible)
        assert "-pix_fmt yuv420p" in v218_js

        # 3. ProductManagerAgent returns 40 implemented features including PM-FEAT-037 and PM-FEAT-038
        pm = ProductManagerAgent()
        proposals = pm.inspect_product(ikea)
        assert len(proposals) >= 48
        assert all(p.status == "implemented" for p in proposals)
        prop_ids = {p.feature_id for p in proposals}
        assert {"PM-FEAT-037", "PM-FEAT-038"} <= prop_ids

        # 4. ProductCouncilOrchestrator.audit() scores >= 90.0 with 0 critical findings across canonical presets
        orchestrator = ProductCouncilOrchestrator()
        for preset_name in ("ikea-asmr", "sephora-pulse", "sephora-extension-40s", "kinetic-fabric"):
            p_bible = get_preset_bible(preset_name)
            p_dir = tmp_path / f"council_{preset_name}"
            p_bundle = ProductionBundle(bible=p_bible, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[])
            compile_storyboard_html(p_bundle, p_dir)
            export_all_nle_artifacts(p_bible, p_dir, fps=24)
            rep = orchestrator.audit(p_bundle, output_dir=p_dir, auto_heal=True)
            assert rep.version in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
            assert rep.passed is True
            assert rep.critical_findings_count == 0
            assert rep.overall_score >= 90.0

        # 5. run_doctor() v2.20.0 compliance
        doc = run_doctor()
        assert doc.version in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert doc.passed is True
        assert doc.exit_code == 0



class TestV220ColorScopesAndArchiveVault:
    """Verifies v2.20.0 PM-FEAT-039 (Color Scopes & CIEDE2000), PM-FEAT-040 (RFC 8493 Archive Vault), CLI, HUD & Council."""

    def test_pm_feat_039_color_scopes_ciede2000_and_exports(self, tmp_path):
        import csv
        import json
        import omni_director
        import omni_director.presets as presets_mod
        import omni_director.schemas as schemas_mod
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            get_domain_color_scopes_profile,
            get_preset_bible,
        )
        from omni_director.schemas import (
            AdjacentCutColorMatchSpec,
            MasterColorScopesManifest,
            SceneScopeTelemetrySpec,
            ScopeSignalStandardEnum,
            ShotMatchStatusEnum,
        )
        from omni_director.tools.color_scopes import (
            compile_color_scopes_manifest,
            compute_ciede2000,
            export_color_scopes_bundle,
            format_color_scopes_token,
            hex_to_srgb,
            srgb_to_lab,
        )

        # 1. Package & schema exports
        assert omni_director.__version__ in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert hasattr(presets_mod, "get_domain_color_scopes_profile")
        expected_039 = (
            "ScopeSignalStandardEnum",
            "ShotMatchStatusEnum",
            "SceneScopeTelemetrySpec",
            "AdjacentCutColorMatchSpec",
            "MasterColorScopesManifest",
            "hex_to_srgb",
            "srgb_to_lab",
            "compute_ciede2000",
            "compile_color_scopes_manifest",
            "format_color_scopes_token",
            "export_color_scopes_bundle",
        )
        for sym in expected_039:
            assert hasattr(omni_director, sym), f"Missing omni_director.{sym}"
            assert sym in omni_director.__all__, f"Missing {sym} in omni_director.__all__"
        for sym in expected_039[:5]:
            assert sym in schemas_mod.__all__, f"Missing {sym} in schemas.__all__"

        # 2. Colorimetry math: hex_to_srgb, srgb_to_lab, compute_ciede2000
        rgb_a = hex_to_srgb("#3B82F6")
        rgb_b = hex_to_srgb("#EF4444")
        assert all(0.0 <= c <= 1.0 for c in rgb_a)
        lab_a = srgb_to_lab(*rgb_a)
        lab_b = srgb_to_lab(*rgb_b)
        assert compute_ciede2000(lab_a, lab_a) == 0.0
        assert compute_ciede2000(lab_a, lab_b) > 20.0

        # 3. 6-domain calibrations
        for domain in DOMAIN_ARCHETYPES:
            cal = get_domain_color_scopes_profile(domain)
            assert cal["domain_archetype"] == domain
            assert ScopeSignalStandardEnum(str(cal["signal_standard"]))
            assert float(cal["max_delta_e_ceiling"]) > 0.0
            assert float(cal["max_exposure_jump_stops"]) > 0.0

        # 4. Compile MasterColorScopesManifest across canonical presets
        for preset_name in ("ikea-asmr", "sephora-pulse", "kinetic-fabric"):
            bible = get_preset_bible(preset_name)
            cal = get_domain_color_scopes_profile(bible)
            manifest = compile_color_scopes_manifest(bible, domain_profile=cal)
            assert isinstance(manifest, MasterColorScopesManifest)
            assert len(manifest.scene_scopes) == len(bible.scenes)
            for sc_scope in manifest.scene_scopes:
                assert len(sc_scope.waveform_bins) == 16
                assert abs(sum(sc_scope.waveform_bins) - 100.0) <= 0.1
            assert isinstance(manifest.all_cuts_matched, bool)
            if preset_name == "ikea-asmr":
                assert manifest.all_cuts_matched is True
            assert manifest.mean_delta_e_2000 >= 0.0
            tok = format_color_scopes_token(manifest, 1)
            assert tok.startswith("[COLOR-SCOPES: SC01")
            assert "dE2000=" in tok

        # 5. export_color_scopes_bundle
        ikea = get_preset_bible("ikea-asmr")
        scopes_dir = tmp_path / "color_scopes_out"
        exported = export_color_scopes_bundle(ikea, scopes_dir)
        assert set(exported.keys()) == {
            "color_continuity_scopes_json",
            "shot_match_cdl_deltas_csv",
            "finishing_scopes_qc_md",
        }
        for fname in ("color_continuity_scopes.json", "shot_match_cdl_deltas.csv", "finishing_scopes_qc.md"):
            fpath = scopes_dir / fname
            assert fpath.is_file() and fpath.stat().st_size > 0
        loaded_json = json.loads((scopes_dir / "color_continuity_scopes.json").read_text(encoding="utf-8"))
        assert len(loaded_json["scene_scopes"][0]["waveform_bins"]) == 16
        with (scopes_dir / "shot_match_cdl_deltas.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        assert len(rows) >= 2 and rows[0][:3] == ["from_scene_index", "to_scene_index", "delta_e_2000"]
        assert "# Digital Colorimetry Scopes & Shot-Match QC Report" in (
            scopes_dir / "finishing_scopes_qc.md"
        ).read_text(encoding="utf-8")

    def test_pm_feat_040_archive_vault_bagit_and_exports(self, tmp_path):
        import json
        import re
        import omni_director
        import omni_director.presets as presets_mod
        import omni_director.schemas as schemas_mod
        from omni_director import DirectorPipeline
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            get_domain_archive_vault_profile,
            get_preset_bible,
        )
        from omni_director.schemas import (
            ArchiveRetentionTierEnum,
            ArchiveVaultEntrySpec,
            DepartmentVaultSummarySpec,
            MasterArchiveVaultManifest,
            VaultDepartmentEnum,
        )
        from omni_director.telemetry import RuntimeTelemetry, verify_bundle_checksums
        from omni_director.tools.archive_vault import (
            compile_archive_vault_manifest,
            format_archive_vault_token,
        )
        from omni_director.tools.nle_export import export_all_nle_artifacts

        # 1. Package & schema exports
        assert hasattr(presets_mod, "get_domain_archive_vault_profile")
        expected_040 = (
            "ArchiveRetentionTierEnum",
            "VaultDepartmentEnum",
            "ArchiveVaultEntrySpec",
            "DepartmentVaultSummarySpec",
            "MasterArchiveVaultManifest",
            "compile_archive_vault_manifest",
            "format_archive_vault_token",
        )
        for sym in expected_040:
            assert hasattr(omni_director, sym), f"Missing omni_director.{sym}"
            assert sym in omni_director.__all__, f"Missing {sym} in omni_director.__all__"
        for sym in expected_040[:5]:
            assert sym in schemas_mod.__all__, f"Missing {sym} in schemas.__all__"

        # 2. 6-domain calibrations & MasterArchiveVaultManifest
        ikea = get_preset_bible("ikea-asmr")
        for domain in DOMAIN_ARCHETYPES:
            cal = get_domain_archive_vault_profile(domain)
            assert cal["domain_archetype"] == domain
            assert ArchiveRetentionTierEnum(str(cal["retention_tier"]))
            assert float(cal["footprint_gb_per_min"]) > 0.0
            assert int(cal["rights_window_days"]) >= 90

            dom_bible = ikea.model_copy(deep=True)
            dom_bible.domain_archetype = domain
            av_manifest = compile_archive_vault_manifest(dom_bible, domain_profile=cal)
            assert isinstance(av_manifest, MasterArchiveVaultManifest)
            assert len(av_manifest.vault_summaries) == 6
            assert {s.department for s in av_manifest.vault_summaries} == set(VaultDepartmentEnum)
            assert "[ARCHIVE-VAULT:" in format_archive_vault_token(av_manifest, 1)

        # 3. export_all_nle_artifacts + BagIt exports + verify_bundle_checksums
        vault_dir = tmp_path / "archive_vault_bundle"
        DirectorPipeline().run(preset_name="ikea-asmr", output_dir=str(vault_dir), dry_run=True, render_video=False)
        export_all_nle_artifacts(ikea, vault_dir, fps=24)

        for fname in (
            "archive_vault_manifest.json",
            "bag-info.txt",
            "manifest-sha256.txt",
            "agency_delivery_readme.md",
        ):
            fpath = vault_dir / fname
            assert fpath.is_file() and fpath.stat().st_size > 0, f"Missing or empty {fname}"

        vault_json = json.loads((vault_dir / "archive_vault_manifest.json").read_text(encoding="utf-8"))
        assert len(vault_json["vault_summaries"]) == 6
        assert vault_json["archive_ready"] is True

        bag_info = (vault_dir / "bag-info.txt").read_text(encoding="utf-8")
        assert "BagIt-Version: 1.0" in bag_info
        assert "Payload-Oxum:" in bag_info

        sha_lines = [
            ln.strip()
            for ln in (vault_dir / "manifest-sha256.txt").read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        assert len(sha_lines) >= 10
        assert all(re.match(r"^[0-9a-f]{64}\s{2}data/[A-Za-z0-9_]+/.+$", ln) for ln in sha_lines)
        assert any(ln.endswith("/color_continuity_scopes.json") for ln in sha_lines)

        readme_txt = (vault_dir / "agency_delivery_readme.md").read_text(encoding="utf-8")
        assert "# Agency Delivery & RFC 8493 BagIt Archive Vault" in readme_txt

        RuntimeTelemetry(project_title=ikea.project_title).write_manifest(vault_dir)
        ok, errs = verify_bundle_checksums(vault_dir)
        assert ok is True and errs == [], f"Bundle checksum verification failed: {errs}"

    def test_pm_feat_039_040_auditor_telemetry_and_alias_parity(self, tmp_path):
        import json
        from omni_director import DirectorPipeline
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import ShotMatchStatusEnum
        from omni_director.telemetry import SAFE_KEYS, SECRET_PATTERN
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )

        # 1. compile_clean_omni_prompt strips [COLOR-SCOPES: ...] & [ARCHIVE-VAULT: ...]
        raw_prompt = (
            "[COLOR-SCOPES: SC01 | std=rec709_24 | avg_ire=48.0 | dE2000=1.20 | ev_delta=+0.00EV | status=matched] "
            "[ARCHIVE-VAULT: bag=bag-12345678 | SC01 | tier=campaign_2_year | assets=72 | oxum=184320.72 | ready=true] "
            "Warm 35mm dolly push across hand-rubbed birch dowels."
        )
        cleaned = compile_clean_omni_prompt(raw_prompt)
        assert "[COLOR-SCOPES:" not in cleaned
        assert "[ARCHIVE-VAULT:" not in cleaned
        assert "Warm 35mm dolly push across hand-rubbed birch dowels." in cleaned

        # 2. audit_omni_scene_prompt & heal_omni_scene_prompt on non-compliant Color Scopes & Archive Vault
        ikea = get_preset_bible("ikea-asmr").model_copy(deep=True)
        bad_bible = ikea.model_copy(deep=True)
        bad_bible.master_color_scopes.all_cuts_matched = False
        bad_bible.master_color_scopes.scene_scopes[0].gamut_utilization_pct = 104.5
        if bad_bible.master_color_scopes.cut_matches:
            bad_bible.master_color_scopes.cut_matches[0].delta_e_2000 = 8.4
            bad_bible.master_color_scopes.cut_matches[0].match_status = ShotMatchStatusEnum.OUT_OF_GAMUT
        bad_bible.master_archive_vault.archive_ready = False
        bad_bible.master_archive_vault.missing_artifacts = 2
        bad_sc = bad_bible.scenes[0].model_copy(deep=True)
        bad_sc.omni_prose_prompt = compile_clean_omni_prompt(bad_sc.omni_prose_prompt)

        bad_audit = audit_omni_scene_prompt(bad_sc, bible=bad_bible)
        assert bad_audit.color_scopes_compliant is False
        assert bad_audit.archive_vault_compliant is False

        healed = heal_omni_scene_prompt(bad_sc, bible=bad_bible)
        assert healed.audit.score >= 90.0
        assert healed.audit.color_scopes_compliant is True
        assert healed.audit.archive_vault_compliant is True
        assert "[COLOR-SCOPES:" in healed.healed.omni_prose_prompt
        assert "[ARCHIVE-VAULT:" in healed.healed.omni_prose_prompt

        # 3. MasterProductionBible.__setattr__ alias parity
        alias_bible = ikea.model_copy(deep=True)
        alias_bible.color_scopes_manifest = ikea.master_color_scopes.model_copy(update={"manifest_id": "scopes-alias-test"})
        assert alias_bible.master_color_scopes.manifest_id == "scopes-alias-test"
        alias_bible.archive_vault_manifest = ikea.master_archive_vault.model_copy(update={"bag_id": "bag-alias-test"})
        assert alias_bible.master_archive_vault.bag_id == "bag-alias-test"
        alias_bible.imf_dcp_manifest = ikea.master_imf_dcp.model_copy(update={"package_id": "IMF-ALIAS-TEST"})
        assert alias_bible.master_imf_dcp.package_id == "IMF-ALIAS-TEST"
        alias_bible.voice_casting_manifest = ikea.master_voice_ducking.model_copy(update={"dialogue_clarity_snr_min_db": 7.5})
        assert alias_bible.master_voice_ducking.dialogue_clarity_snr_min_db == 7.5
        alias_bible.render_jobs_manifest = ikea.master_render_jobs.model_copy(update={"average_qa_score": 97.5})
        assert alias_bible.master_render_jobs.average_qa_score == 97.5
        alias_bible.pitch_treatment = ikea.master_pitch_treatment.model_copy(update={"treatment_id": "TRT-ALIAS-TEST"})
        assert alias_bible.master_pitch_treatment.treatment_id == "TRT-ALIAS-TEST"

        # 4. DirectorPipeline().run writes telemetry.json with sanitized PM-FEAT-037..040 SAFE_KEYS
        run_dir = tmp_path / "pipeline_telemetry_v220"
        DirectorPipeline().run(preset_name="ikea-asmr", output_dir=str(run_dir), dry_run=True)
        tel_raw = (run_dir / "telemetry.json").read_text(encoding="utf-8")
        assert not SECRET_PATTERN.search(tel_raw)
        tel_data = json.loads(tel_raw)
        meta = tel_data["metadata"]
        expected_safe_037_040 = (
            "imf_package_id",
            "imf_cpl_count",
            "imf_dedup_reuse_pct",
            "dcp_bitrate_mbps",
            "voice_cast_count",
            "ducking_keyframe_count",
            "lip_sync_pass_rate_pct",
            "dialogue_bgm_snr_db",
            "color_scopes_token",
            "mean_delta_e_2000",
            "max_exposure_jump_stops",
            "scopes_cuts_matched",
            "archive_vault_token",
            "archive_bag_id",
            "archive_verified_count",
            "archive_payload_bytes",
            "archive_footprint_gb",
        )
        for key in expected_safe_037_040:
            assert key in SAFE_KEYS
            assert key in meta, f"Missing telemetry metadata key: {key}"
            assert meta[key] != "[REDACTED]", f"Safe key unexpectedly redacted: {key}"

    def test_v220_cli_exports_fps_and_treatment_flag(self, tmp_path):
        from omni_director.cli import handle_export

        # 1. PM-FEAT-039 & PM-FEAT-040 --format CLI exports
        expected_cli_outputs = [
            ("color-scopes", ("color_continuity_scopes.json", "shot_match_cdl_deltas.csv", "finishing_scopes_qc.md")),
            ("scopes-json", ("color_continuity_scopes.json",)),
            ("shot-match-csv", ("shot_match_cdl_deltas.csv",)),
            ("scopes-md", ("finishing_scopes_qc.md",)),
            ("archive-vault", ("archive_vault_manifest.json", "bag-info.txt", "manifest-sha256.txt", "agency_delivery_readme.md")),
            ("bag-info", ("bag-info.txt",)),
            ("bag-manifest", ("manifest-sha256.txt",)),
            ("vault-json", ("archive_vault_manifest.json",)),
            ("delivery-readme", ("agency_delivery_readme.md",)),
        ]
        for fmt_name, expected_files in expected_cli_outputs:
            out_sub = tmp_path / f"cli_{fmt_name}"
            assert handle_export(["--preset", "ikea-asmr", "--format", fmt_name, "-o", str(out_sub)]) == 0
            for fname in expected_files:
                fpath = out_sub / fname
                assert fpath.is_file() and fpath.stat().st_size > 0, f"Missing {fname} for --format {fmt_name}"

        # 2. Granular flags: --color-scopes, --archive-vault, --treatment (combined with -f edl)
        gran_dir = tmp_path / "cli_granular_flags"
        assert handle_export([
            "--preset", "ikea-asmr",
            "-f", "edl",
            "--color-scopes",
            "--archive-vault",
            "--treatment",
            "-o", str(gran_dir),
        ]) == 0
        for fname in (
            "timeline.edl",
            "color_continuity_scopes.json",
            "shot_match_cdl_deltas.csv",
            "finishing_scopes_qc.md",
            "archive_vault_manifest.json",
            "bag-info.txt",
            "manifest-sha256.txt",
            "agency_delivery_readme.md",
            "director_treatment_lookbook.html",
            "director_treatment_brief.md",
            "pitch_treatment_manifest.json",
        ):
            fpath = gran_dir / fname
            assert fpath.is_file() and fpath.stat().st_size > 0, f"Missing granular flag output: {fname}"

        # 3. -f csv --fps 30 exports shot_list.csv cleanly
        csv_fps30_dir = tmp_path / "cli_csv_fps30"
        assert handle_export(["--preset", "ikea-asmr", "-f", "csv", "--fps", "30", "-o", str(csv_fps30_dir)]) == 0
        shot_csv = csv_fps30_dir / "shot_list.csv"
        assert shot_csv.is_file() and shot_csv.stat().st_size > 0
        assert "scene_index,timecode_start,timecode_end" in shot_csv.read_text(encoding="utf-8")

    def test_v220_hud_wcag_hotkeys_v219_fixes_and_council_40_features(self, tmp_path):
        import re
        from omni_director.agents.council import ProductCouncilOrchestrator, ProductManagerAgent
        from omni_director.doctor import run_doctor
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.nle_export import export_all_nle_artifacts

        ikea = get_preset_bible("ikea-asmr")
        html_dir = tmp_path / "hud_v220"
        bundle = ProductionBundle(bible=ikea, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[])
        html = compile_storyboard_html(bundle, html_dir).read_text(encoding="utf-8")

        # 1. PM-FEAT-039 & PM-FEAT-040 HUD DOM IDs, SVGs, A/B Wipe, Command Palette, v2.19 & v2.18 fixes
        for marker in (
            'id="colorScopesModal"',
            'id="btn-color-scopes"',
            'id="v220-scopes-svg"',
            'id="v220-ab-wipe-stage"',
            'id="v220-ab-wipe-slider"',
            'id="archiveVaultModal"',
            'id="btn-archive-vault"',
            'id="v220-vault-svg"',
            "id: 'colorscopes'",
            "id: 'archivevault'",
            "isColorScopesHUDOpen",
            "isArchiveVaultHUDOpen",
            'id="btn-imf-dcp"',
            'id="btn-voice-ducking"',
            "imf_dcp_manifest.json",
            "voice_casting_script.json",
            "closeSecondaryOpenHUDs('renderjobs')",
            "closeSecondaryOpenHUDs('treatment')",
        ):
            assert marker in html, f"Missing HTML marker: {marker}"

        # 2. Unique hotkeys (+ and : included, zero duplicates) & Escape dismissal
        kd_match = re.search(r"window\.addEventListener\(['\"]keydown['\"].*?^\s*\}\);", html, re.DOTALL | re.MULTILINE)
        assert kd_match is not None
        kd_block = kd_match.group(0)
        bound_literals = re.findall(r"e\.key\s*===\s*['\"]([^'\"]+)['\"]", kd_block)
        assert len(bound_literals) == len(set(bound_literals)), f"Duplicate hotkeys found: {bound_literals}"
        assert "+" in bound_literals and ":" in bound_literals

        esc_block_match = re.search(r"if\s*\(e\.key\s*===\s*['\"]Escape['\"]\)\s*\{(.*?)return;\s*\}", kd_block, re.DOTALL)
        assert esc_block_match is not None
        esc_block = esc_block_match.group(1)
        assert "isColorScopesHUDOpen" in esc_block
        assert "isArchiveVaultHUDOpen" in esc_block

        # 3. ProductManagerAgent returns 40 implemented features including PM-FEAT-039 and PM-FEAT-040
        pm = ProductManagerAgent()
        proposals = pm.inspect_product(ikea)
        assert len(proposals) >= 48
        assert all(p.status == "implemented" for p in proposals)
        prop_ids = {p.feature_id for p in proposals}
        assert {"PM-FEAT-039", "PM-FEAT-040"} <= prop_ids

        # 4. ProductCouncilOrchestrator.audit() scores >= 90.0 with 0 critical findings across all 4 golden presets
        orchestrator = ProductCouncilOrchestrator()
        for preset_name in ("ikea-asmr", "sephora-pulse", "sephora-extension-40s", "kinetic-fabric"):
            p_bible = get_preset_bible(preset_name)
            p_dir = tmp_path / f"council_v220_{preset_name}"
            p_bundle = ProductionBundle(bible=p_bible, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[])
            compile_storyboard_html(p_bundle, p_dir)
            export_all_nle_artifacts(p_bible, p_dir, fps=24)
            rep = orchestrator.audit(p_bundle, output_dir=p_dir, auto_heal=True)
            assert rep.version in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
            assert rep.passed is True
            assert rep.critical_findings_count == 0
            assert rep.overall_score >= 90.0

        # 5. run_doctor() v2.20.0 compliance
        doc = run_doctor()
        assert doc.version in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert doc.passed is True
        assert doc.exit_code == 0



class TestV221LocationScoutAndUsdStage:
    """Verifies v2.21.0 PM-FEAT-041 (Location Scout & Solar Ephemeris), PM-FEAT-042 (OpenUSD 3D Stage & Collision Gate), CLI, HUD, Cross-Cutting Fixes & Council."""

    def test_pm_feat_041_location_scout_solar_power_acoustic_and_exports(self, tmp_path):
        import csv
        import json
        import omni_director
        import omni_director.presets as presets_mod
        import omni_director.schemas as schemas_mod
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            get_domain_location_scout_profile,
            get_preset_bible,
        )
        from omni_director.schemas import (
            AcousticFloorStatusEnum,
            LocationEnvironmentClassEnum,
            MasterLocationScoutManifest,
            PermitRiskTierEnum,
            SceneLocationFeasibilitySpec,
            SolarShootWindowSpec,
            SolarWindowSuitabilityEnum,
        )
        from omni_director.tools.location_scout import (
            compile_location_scout_manifest,
            compute_hourly_solar_arc,
            estimate_rig_power_load_kw,
            evaluate_acoustic_noise_floor,
            export_location_scout_bundle,
            format_location_scout_token,
        )

        # 1. Package & schema exports
        assert omni_director.__version__ in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert hasattr(presets_mod, "get_domain_location_scout_profile")
        expected_041 = (
            "LocationEnvironmentClassEnum",
            "SolarWindowSuitabilityEnum",
            "AcousticFloorStatusEnum",
            "PermitRiskTierEnum",
            "SolarShootWindowSpec",
            "SceneLocationFeasibilitySpec",
            "MasterLocationScoutManifest",
            "compute_hourly_solar_arc",
            "estimate_rig_power_load_kw",
            "evaluate_acoustic_noise_floor",
            "compile_location_scout_manifest",
            "format_location_scout_token",
            "export_location_scout_bundle",
        )
        for sym in expected_041:
            assert hasattr(omni_director, sym), f"Missing omni_director.{sym}"
            assert sym in omni_director.__all__, f"Missing {sym} in omni_director.__all__"
        for sym in expected_041[:7]:
            assert sym in schemas_mod.__all__, f"Missing {sym} in schemas.__all__"

        # 2. 15-point solar arc (06:00-20:00)
        solar_arc = compute_hourly_solar_arc(34.0522, -118.2437, "2026-06-21")
        assert len(solar_arc) == 15
        assert [int(w.hour_local) for w in solar_arc] == list(range(6, 21))
        for w in solar_arc:
            assert isinstance(w, SolarShootWindowSpec)
            assert -90.0 <= w.solar_elevation_deg <= 90.0
            assert 0.0 <= w.solar_azimuth_deg < 360.0
            assert w.shadow_length_ratio > 0.0
            assert 3000 <= w.estimated_cct_kelvin <= 10000
        midday = max(solar_arc, key=lambda x: x.solar_elevation_deg)
        assert 11 <= int(midday.hour_local) <= 14

        # 3. Power load & generator kVA headroom (>= 1.25x)
        ikea = get_preset_bible("ikea-asmr")
        power_kw, amps_3ph, generator_kva = estimate_rig_power_load_kw(
            lighting_rig=ikea.master_lighting_rig,
            vp_stage=ikea.virtual_production,
            base_kw=18.0,
        )
        assert power_kw >= 18.0
        assert amps_3ph > 0.0
        assert generator_kva >= power_kw * 1.25

        # 4. Acoustic noise-floor evaluation
        assert evaluate_acoustic_noise_floor(32.0, 36.0) == AcousticFloorStatusEnum.QUIET_CERTIFIED
        assert evaluate_acoustic_noise_floor(39.0, 36.0, has_dialogue=True) == AcousticFloorStatusEnum.BLANKET_MITIGATION_NEEDED
        assert evaluate_acoustic_noise_floor(45.0, 36.0, has_dialogue=True) == AcousticFloorStatusEnum.ADR_FALLBACK_REQUIRED
        assert evaluate_acoustic_noise_floor(31.0, 28.0, is_asmr=True) == AcousticFloorStatusEnum.BLANKET_MITIGATION_NEEDED
        assert evaluate_acoustic_noise_floor(33.0, 28.0, is_asmr=True) == AcousticFloorStatusEnum.ADR_FALLBACK_REQUIRED

        # 5. 6-domain calibrations
        for domain in DOMAIN_ARCHETYPES:
            cal = get_domain_location_scout_profile(domain)
            assert cal["domain_archetype"] == domain
            assert LocationEnvironmentClassEnum(str(cal["environment_class"]))
            assert PermitRiskTierEnum(str(cal["permit_tier"]))
            assert float(cal["acoustic_ceiling_dba"]) > 0.0
            assert float(cal["base_power_kw"]) > 0.0

        # 6. Compile MasterLocationScoutManifest across canonical presets
        for preset_name in ("ikea-asmr", "sephora-pulse", "kinetic-fabric"):
            bible = get_preset_bible(preset_name)
            cal = get_domain_location_scout_profile(bible)
            manifest = compile_location_scout_manifest(bible, domain_profile=cal)
            assert isinstance(manifest, MasterLocationScoutManifest)
            assert len(manifest.hourly_solar_arc) == 15
            assert len(manifest.scene_feasibilities) == len(bible.scenes)
            assert manifest.recommended_generator_kva >= manifest.peak_power_kw * 1.25
            assert manifest.all_locations_feasible is True
            tok = format_location_scout_token(manifest, 1)
            assert tok.startswith("[LOCATION-SCOUT:")
            assert "SC01" in tok
            assert "dBA" in tok

        # 7. Unmitigated noise fails all_locations_feasible
        noisy_bible = ikea.model_copy(deep=True)
        noisy_scene = noisy_bible.scenes[0].model_copy(deep=True)
        noisy_scene.scene_title = "Exterior Street Plaza"
        noisy_scene.omni_prose_prompt = "Wide dolly push along a sunlit stone plaza."
        noisy_bible.scenes = [noisy_scene]
        noisy_manifest = compile_location_scout_manifest(
            noisy_bible,
            domain_profile={
                **get_domain_location_scout_profile(noisy_bible),
                "acoustic_ceiling_dba": 30.0,
                "ambient_base_dba": 78.0,
                "adr_mitigated": False,
            },
        )
        assert noisy_manifest.all_locations_feasible is False
        assert noisy_manifest.scene_feasibilities[0].acoustic_status == AcousticFloorStatusEnum.ADR_FALLBACK_REQUIRED

        # 8. export_location_scout_bundle
        scout_dir = tmp_path / "location_scout_out"
        exported = export_location_scout_bundle(ikea, scout_dir)
        assert set(exported.keys()) == {
            "location_scout_manifest_json",
            "solar_shoot_windows_csv",
            "tech_scout_report_md",
        }
        for fname in ("location_scout_manifest.json", "solar_shoot_windows.csv", "tech_scout_report.md"):
            fpath = scout_dir / fname
            assert fpath.is_file() and fpath.stat().st_size > 0
        loaded_json = json.loads((scout_dir / "location_scout_manifest.json").read_text(encoding="utf-8"))
        assert len(loaded_json["hourly_solar_arc"]) == 15
        with (scout_dir / "solar_shoot_windows.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        assert len(rows) == 16 and rows[0][0] == "hour_local"
        assert "# Location Tech Scout & Unit Feasibility Report" in (
            scout_dir / "tech_scout_report.md"
        ).read_text(encoding="utf-8")

    def test_pm_feat_042_usd_stage_graph_collision_gate_and_exports(self, tmp_path):
        import json
        import omni_director
        import omni_director.presets as presets_mod
        import omni_director.schemas as schemas_mod
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            get_domain_usd_stage_profile,
            get_preset_bible,
        )
        from omni_director.schemas import (
            CameraAxisPlacement,
            MasterUsdStageManifest,
            SceneBlockingSpec,
            SceneUsdStageSpec,
            SpatialClearanceStatusEnum,
            SpatialCollisionCheckSpec,
            StageBlockingEntity,
            UsdPrimTransformSpec,
            UsdUpAxisEnum,
        )
        from omni_director.tools.usd_stage_export import (
            compile_usd_stage_manifest,
            export_usd_stage_bundle,
            export_usda_ascii,
            format_usd_stage_token,
        )

        # 1. Package & schema exports
        assert hasattr(presets_mod, "get_domain_usd_stage_profile")
        expected_042 = (
            "UsdUpAxisEnum",
            "SpatialClearanceStatusEnum",
            "UsdPrimTransformSpec",
            "SpatialCollisionCheckSpec",
            "SceneUsdStageSpec",
            "MasterUsdStageManifest",
            "compile_usd_stage_manifest",
            "format_usd_stage_token",
            "export_usda_ascii",
            "export_usd_stage_bundle",
        )
        for sym in expected_042:
            assert hasattr(omni_director, sym), f"Missing omni_director.{sym}"
            assert sym in omni_director.__all__, f"Missing {sym} in omni_director.__all__"
        for sym in expected_042[:6]:
            assert sym in schemas_mod.__all__, f"Missing {sym} in schemas.__all__"

        # 2. 6-domain USD calibrations
        for domain in DOMAIN_ARCHETYPES:
            cal = get_domain_usd_stage_profile(domain)
            assert cal["domain_archetype"] == domain
            assert UsdUpAxisEnum(str(cal["up_axis"]))
            assert float(cal["min_camera_subject_m"]) > 0.0
            assert float(cal["min_camera_led_m"]) > 0.0
            assert float(cal["min_moco_light_m"]) > 0.0

        # 3. compile_usd_stage_manifest across canonical presets
        for preset_name in ("ikea-asmr", "sephora-pulse", "kinetic-fabric"):
            bible = get_preset_bible(preset_name)
            cal = get_domain_usd_stage_profile(bible)
            manifest = compile_usd_stage_manifest(bible, fps=24.0, domain_profile=cal)
            assert isinstance(manifest, MasterUsdStageManifest)
            assert manifest.spatial_gate_passed is True
            assert manifest.collision_violations_count == 0
            assert manifest.total_prims_count > 0
            assert len(manifest.stage_sha256) == 64
            assert len(manifest.scene_stages) == len(bible.scenes)
            assert any(p.prim_path == "/World" for p in manifest.prims)
            tok = format_usd_stage_token(manifest.scene_stages[0])
            assert tok.startswith("[USD-STAGE: SC01")

        # 4. Collision violation negative test (SpatialClearanceStatusEnum.COLLISION_VIOLATION)
        ikea = get_preset_bible("ikea-asmr")
        colliding_bible = ikea.model_copy(deep=True)
        colliding_bible.master_moco_rig = None
        col_sc = colliding_bible.scenes[0].model_copy(deep=True)
        col_sc.moco_rig = None
        if getattr(col_sc, "craft_camera", None) is not None and hasattr(col_sc.craft_camera, "moco_rig"):
            col_sc.craft_camera.moco_rig = None
        col_sc.blocking_spec = SceneBlockingSpec(
            scene_index=1,
            camera=CameraAxisPlacement(x_meters=0.0, y_meters=0.0, height_meters=0.85, aim_azimuth_deg=0.0),
            entities=[
                StageBlockingEntity(entity_id="Hero_Subject", role="talent", x_meters=0.0, y_meters=0.0),
            ],
        )
        colliding_bible.scenes = [col_sc]
        col_manifest = compile_usd_stage_manifest(colliding_bible)
        assert col_manifest.spatial_gate_passed is False
        assert col_manifest.collision_violations_count >= 1
        assert col_manifest.scene_stages[0].clearance_status == SpatialClearanceStatusEnum.COLLISION_VIOLATION
        assert any(c.status == SpatialClearanceStatusEnum.COLLISION_VIOLATION for c in col_manifest.collision_checks)

        # 5. export_usda_ascii & export_usd_stage_bundle
        ikea_usd = compile_usd_stage_manifest(ikea, fps=24.0)
        usda_text = export_usda_ascii(ikea_usd, ikea)
        for marker in (
            "#usda 1.0",
            'defaultPrim = "World"',
            'def Xform "World"',
            'def Camera "Camera_Main"',
            "float focalLength =",
            "xformOp:translate.timeSamples",
            "inputs:colorTemperature",
        ):
            assert marker in usda_text, f"Missing OpenUSD ASCII marker: {marker}"
        assert ('def RectLight "' in usda_text) or ('def DomeLight "' in usda_text)

        usd_dir = tmp_path / "usd_stage_out"
        exported = export_usd_stage_bundle(ikea, usd_dir)
        assert set(exported.keys()) == {
            "production_stage_usda",
            "usd_stage_manifest_json",
            "stage_rigging_report_md",
        }
        for fname in ("production_stage.usda", "usd_stage_manifest.json", "stage_rigging_report.md"):
            fpath = usd_dir / fname
            assert fpath.is_file() and fpath.stat().st_size > 0
        usd_json = json.loads((usd_dir / "usd_stage_manifest.json").read_text(encoding="utf-8"))
        assert usd_json["spatial_gate_passed"] is True
        assert usd_json["total_prims_count"] > 0
        assert usd_json["total_prims_count"] == ikea.master_usd_stage.total_prims_count
        assert "# OpenUSD 3D Pre-Vis Stage & Spatial Collision Report" in (
            usd_dir / "stage_rigging_report.md"
        ).read_text(encoding="utf-8")

    def test_pm_feat_041_042_auditor_telemetry_and_alias_parity(self, tmp_path):
        import json
        from omni_director import DirectorPipeline
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import SpatialClearanceStatusEnum
        from omni_director.telemetry import (
            DISCOVERABLE_ARTIFACT_EXTENSIONS,
            KNOWN_PRODUCTION_ARTIFACTS,
            SAFE_KEYS,
            SECRET_PATTERN,
            verify_bundle_checksums,
        )
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )

        # 1. compile_clean_omni_prompt strips [LOCATION-SCOUT: ...] & [USD-STAGE: ...]
        raw_prompt = (
            "[LOCATION-SCOUT: env=interior_practical | SC01 | window=16:00 - 18:00 | noise=29.0dBA | load=18.0kW | permit=standard_municipal_5day] "
            "[USD-STAGE: SC01 | prims=6 | f=35.0mm | min_dist=3.20m | clearance=clear] "
            "Warm 35mm dolly push across sunlit birch joinery."
        )
        cleaned = compile_clean_omni_prompt(raw_prompt)
        assert "[LOCATION-SCOUT:" not in cleaned
        assert "[USD-STAGE:" not in cleaned
        assert "Warm 35mm dolly push across sunlit birch joinery." in cleaned

        # 2. audit_omni_scene_prompt & heal_omni_scene_prompt recovery (>= 90.0)
        ikea = get_preset_bible("ikea-asmr").model_copy(deep=True)
        bad_bible = ikea.model_copy(deep=True)
        bad_bible.master_location_scout.peak_power_kw = 0.0
        bad_bible.master_location_scout.scene_feasibilities[0].estimated_power_kw = 0.0
        bad_bible.master_usd_stage.scene_stages[0].clearance_status = SpatialClearanceStatusEnum.COLLISION_VIOLATION
        for chk in bad_bible.master_usd_stage.collision_checks:
            if chk.scene_index == 1:
                chk.status = SpatialClearanceStatusEnum.COLLISION_VIOLATION
                break
        bad_sc = bad_bible.scenes[0].model_copy(deep=True)
        bad_sc.location_feasibility.estimated_power_kw = 0.0
        bad_sc.usd_stage_spec.clearance_status = SpatialClearanceStatusEnum.COLLISION_VIOLATION
        bad_sc.omni_prose_prompt = compile_clean_omni_prompt(bad_sc.omni_prose_prompt)

        bad_audit = audit_omni_scene_prompt(bad_sc, bible=bad_bible)
        assert bad_audit.location_scout_compliant is False
        assert bad_audit.usd_stage_compliant is False

        healed = heal_omni_scene_prompt(bad_sc, bible=bad_bible)
        assert healed.audit.score >= 90.0
        assert healed.audit.location_scout_compliant is True
        assert healed.audit.usd_stage_compliant is True
        assert "[LOCATION-SCOUT:" in healed.healed.omni_prose_prompt
        assert "[USD-STAGE:" in healed.healed.omni_prose_prompt

        # 3. MasterProductionBible.__setattr__ alias parity
        alias_bible = ikea.model_copy(deep=True)
        alias_bible.location_scout_manifest = ikea.master_location_scout.model_copy(
            update={"location_name": "Alias Nordic Soundstage"}
        )
        assert alias_bible.master_location_scout.location_name == "Alias Nordic Soundstage"
        alias_bible.location_scout = ikea.master_location_scout.model_copy(
            update={"location_name": "Alias Short Scout"}
        )
        assert alias_bible.master_location_scout.location_name == "Alias Short Scout"
        alias_bible.usd_stage_manifest = ikea.master_usd_stage.model_copy(
            update={"total_prims_count": 99}
        )
        assert alias_bible.master_usd_stage.total_prims_count == 99
        alias_bible.usd_stage = ikea.master_usd_stage.model_copy(
            update={"total_prims_count": 77}
        )
        assert alias_bible.master_usd_stage.total_prims_count == 77

        # 4. DirectorPipeline().run telemetry SAFE_KEYS, artifact registry & verify_bundle_checksums
        assert ".usda" in DISCOVERABLE_ARTIFACT_EXTENSIONS
        for artifact_name in (
            "location_scout_manifest.json",
            "solar_shoot_windows.csv",
            "tech_scout_report.md",
            "production_stage.usda",
            "usd_stage_manifest.json",
            "stage_rigging_report.md",
            "bagit.txt",
        ):
            assert artifact_name in KNOWN_PRODUCTION_ARTIFACTS

        run_dir = tmp_path / "pipeline_telemetry_v221"
        DirectorPipeline().run(preset_name="ikea-asmr", output_dir=str(run_dir), dry_run=True, render_video=False)
        tel_raw = (run_dir / "telemetry.json").read_text(encoding="utf-8")
        assert not SECRET_PATTERN.search(tel_raw)
        tel_data = json.loads(tel_raw)
        meta = tel_data["metadata"]
        expected_safe_041_042 = (
            "location_scout_token",
            "location_peak_power_kw",
            "location_generator_kva",
            "location_max_noise_dba",
            "location_permit_lead_days",
            "usd_stage_token",
            "usd_total_prims_count",
            "usd_min_clearance_m",
            "usd_collision_violations_count",
        )
        for key in expected_safe_041_042:
            assert key in SAFE_KEYS
            assert key in meta, f"Missing telemetry metadata key: {key}"
            assert meta[key] != "[REDACTED]", f"Safe key unexpectedly redacted: {key}"

        ok, errs = verify_bundle_checksums(run_dir)
        assert ok is True and errs == [], f"Bundle checksum verification failed: {errs}"

    def test_v221_cli_exports_cross_cutting_fixes_and_council_42_features(self, tmp_path, monkeypatch):
        import importlib.util
        import re
        from datetime import datetime, timezone
        from pathlib import Path
        import omni_director
        from omni_director.agents.council import ProductCouncilOrchestrator, ProductManagerAgent
        from omni_director.cli import handle_export
        from omni_director.doctor import CheckStatus, run_doctor
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.archive_vault import (
            compile_archive_vault_manifest,
            export_bag_info_txt,
            export_bagit_txt,
        )
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.nle_export import export_all_nle_artifacts

        # 1. CLI --format & granular flags for PM-FEAT-041, PM-FEAT-042 & bagit-txt
        expected_cli_outputs = [
            ("location-scout", ("location_scout_manifest.json", "solar_shoot_windows.csv", "tech_scout_report.md")),
            ("scout-json", ("location_scout_manifest.json",)),
            ("solar-csv", ("solar_shoot_windows.csv",)),
            ("tech-scout-md", ("tech_scout_report.md",)),
            ("usd-stage", ("production_stage.usda", "usd_stage_manifest.json", "stage_rigging_report.md")),
            ("usda", ("production_stage.usda",)),
            ("usd-json", ("usd_stage_manifest.json",)),
            ("rigging-md", ("stage_rigging_report.md",)),
            ("bagit-txt", ("bagit.txt",)),
        ]
        for fmt_name, expected_files in expected_cli_outputs:
            out_sub = tmp_path / f"cli_{fmt_name}"
            assert handle_export(["--preset", "ikea-asmr", "--format", fmt_name, "-o", str(out_sub)]) == 0
            for fname in expected_files:
                fpath = out_sub / fname
                assert fpath.is_file() and fpath.stat().st_size > 0, f"Missing {fname} for --format {fmt_name}"

        gran_dir = tmp_path / "cli_granular_v221"
        assert handle_export([
            "--preset", "ikea-asmr",
            "-f", "edl",
            "--location-scout",
            "--usd-stage",
            "--bagit-txt",
            "-o", str(gran_dir),
        ]) == 0
        for fname in (
            "timeline.edl",
            "location_scout_manifest.json",
            "solar_shoot_windows.csv",
            "tech_scout_report.md",
            "production_stage.usda",
            "usd_stage_manifest.json",
            "stage_rigging_report.md",
            "bagit.txt",
        ):
            fpath = gran_dir / fname
            assert fpath.is_file() and fpath.stat().st_size > 0, f"Missing granular flag output: {fname}"

        # 2. Cross-cutting fixes: dynamic Bagging-Date, bagit.txt, __init__ get_domain_* exports, doctor resilience
        ikea = get_preset_bible("ikea-asmr")
        av_manifest = compile_archive_vault_manifest(ikea)
        today_iso = datetime.now(timezone.utc).date().isoformat()
        bag_info = export_bag_info_txt(av_manifest, ikea)
        assert f"Bagging-Date: {today_iso}" in bag_info
        bagit_txt = export_bagit_txt()
        assert "BagIt-Version: 1.0" in bagit_txt
        assert "Tag-File-Character-Encoding: UTF-8" in bagit_txt

        for helper_name in (
            "get_domain_accessibility_spec",
            "get_domain_imf_dcp_profile",
            "get_domain_optical_lens",
            "get_domain_s3d_spec",
            "get_domain_virtual_production",
            "get_domain_voice_ducking_profile",
        ):
            assert hasattr(omni_director, helper_name), f"Missing {helper_name} on omni_director"
            assert helper_name in omni_director.__all__, f"Missing {helper_name} in omni_director.__all__"

        orig_find_spec = importlib.util.find_spec

        def _raise_missing_google(name, package=None):
            if name in ("google.genai", "google.adk"):
                raise ModuleNotFoundError(f"No module named '{name.split('.')[0]}'")
            return orig_find_spec(name, package)

        monkeypatch.setattr(importlib.util, "find_spec", _raise_missing_google)
        resilient_doc = run_doctor()
        assert resilient_doc.passed is False
        assert any(
            c.name == "core_dependencies" and c.status == CheckStatus.FAIL and "google.genai" in c.message
            for c in resilient_doc.checks
        )
        monkeypatch.undo()

        # 3. HTML5 HUDs: #locationScoutModal (@, #v221-solar-svg), #usdStageModal (~, #v221-usd-stage-svg),
        #    cross-cutting v2.12-v2.14 & v2.20 HUD fixes, unique hotkeys, Escape dismissal
        html_dir = tmp_path / "hud_v221"
        bundle = ProductionBundle(bible=ikea, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[])
        html = compile_storyboard_html(bundle, html_dir).read_text(encoding="utf-8")

        for marker in (
            'id="locationScoutModal"',
            'id="btn-location-scout"',
            'id="v221-solar-svg"',
            'id="usdStageModal"',
            'id="btn-usd-stage"',
            'id="v221-usd-stage-svg"',
            "id: 'locationscout'",
            "id: 'usdstage'",
            "isLocationScoutHUDOpen",
            "isUsdStageHUDOpen",
            ".scene-visual-frame > svg:not(.scene-reframe-overlay)",
            "studio_lto_perpetual",
            "function toggleBlockingHUD(forceState)",
            "closeSecondaryOpenHUDs('blocking')",
            "function toggleReviewHUD(forceState)",
            "closeSecondaryOpenHUDs('review')",
            "function toggleC2paHUD(forceState)",
            "closeSecondaryOpenHUDs('c2pa')",
            "function toggleSafetyHUD(forceState)",
            "closeSecondaryOpenHUDs('safety')",
            "function toggleLocalizationHUD(forceState)",
            "closeSecondaryOpenHUDs('localization')",
            "function toggleSpottingHUD(forceState)",
            "closeSecondaryOpenHUDs('spotting')",
        ):
            assert marker in html, f"Missing HTML marker: {marker}"

        kd_match = re.search(r"window\.addEventListener\(['\"]keydown['\"].*?^\s*\}\);", html, re.DOTALL | re.MULTILINE)
        assert kd_match is not None
        kd_block = kd_match.group(0)
        bound_literals = re.findall(r"e\.key\s*===\s*['\"]([^'\"]+)['\"]", kd_block)
        assert len(bound_literals) == len(set(bound_literals)), f"Duplicate hotkeys found: {bound_literals}"
        assert "@" in bound_literals and "~" in bound_literals

        esc_block_match = re.search(r"if\s*\(e\.key\s*===\s*['\"]Escape['\"]\)\s*\{(.*?)return;\s*\}", kd_block, re.DOTALL)
        assert esc_block_match is not None
        esc_block = esc_block_match.group(1)
        assert "isLocationScoutHUDOpen" in esc_block
        assert "isUsdStageHUDOpen" in esc_block

        # 4. ProductManagerAgent returns 42 implemented proposals including PM-FEAT-041 and PM-FEAT-042
        pm = ProductManagerAgent()
        proposals = pm.inspect_product(ikea)
        assert len(proposals) >= 48
        assert all(p.status == "implemented" for p in proposals)
        prop_ids = {p.feature_id for p in proposals}
        assert {"PM-FEAT-041", "PM-FEAT-042"} <= prop_ids

        # 5. ProductCouncilOrchestrator.audit() scores >= 90.0 with 0 critical findings across all 4 golden presets
        orchestrator = ProductCouncilOrchestrator()
        for preset_name in ("ikea-asmr", "sephora-pulse", "sephora-extension-40s", "kinetic-fabric"):
            p_bible = get_preset_bible(preset_name)
            p_dir = tmp_path / f"council_v221_{preset_name}"
            p_bundle = ProductionBundle(bible=p_bible, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[])
            compile_storyboard_html(p_bundle, p_dir)
            export_all_nle_artifacts(p_bible, p_dir, fps=24)
            rep = orchestrator.audit(p_bundle, output_dir=p_dir, auto_heal=True)
            assert rep.version in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
            assert rep.passed is True
            assert rep.critical_findings_count == 0
            assert rep.overall_score >= 90.0

        # 6. run_doctor() v2.21.0 compliance
        doc = run_doctor()
        assert doc.version in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert doc.passed is True
        assert doc.exit_code == 0



class TestV222VfxMatchmoveAndPromptAB:
    """Verifies v2.22.0 PM-FEAT-043 (VFX Matchmove & Brown-Conrady ST-Map), PM-FEAT-044 (Prompt A/B & Coherence), Cross-Cutting Fixes & Council."""

    def test_pm_feat_043_vfx_matchmove_brown_conrady_rolling_shutter_chan_and_exports(self, tmp_path):
        import csv
        import json
        import omni_director
        import omni_director.presets as presets_mod
        import omni_director.schemas as schemas_mod
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            get_domain_matchmove_profile,
            get_preset_bible,
        )
        from omni_director.schemas import (
            BrownConradyCoeffSpec,
            LensDistortionModelEnum,
            MasterMatchmoveManifest,
            MatchmoveFiducialTrackSpec,
            MatchmoveSolveStatusEnum,
            SceneMatchmoveSolveSpec,
            ShutterReadoutTypeEnum,
        )
        from omni_director.telemetry import DISCOVERABLE_ARTIFACT_EXTENSIONS, KNOWN_PRODUCTION_ARTIFACTS, SAFE_KEYS
        from omni_director.tools.prompt_auditor import compile_clean_omni_prompt
        from omni_director.tools.vfx_matchmove import (
            compile_matchmove_manifest,
            compute_brown_conrady_coeffs,
            compute_rolling_shutter_skew_px,
            evaluate_matchmove_rmse,
            export_camera_solve_chan,
            export_vfx_matchmove_bundle,
            format_vfx_matchmove_token,
        )

        # 1. Package & schema exports
        assert omni_director.__version__ in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert hasattr(presets_mod, "get_domain_matchmove_profile")
        expected_043 = (
            "LensDistortionModelEnum",
            "ShutterReadoutTypeEnum",
            "MatchmoveSolveStatusEnum",
            "BrownConradyCoeffSpec",
            "MatchmoveFiducialTrackSpec",
            "SceneMatchmoveSolveSpec",
            "MasterMatchmoveManifest",
        )
        for sym in expected_043:
            assert hasattr(schemas_mod, sym), f"Missing {sym} in schemas.py"
            assert hasattr(omni_director, sym), f"Missing {sym} in omni_director.__init__"

        # 2. Brown-Conrady distortion physics + even-aligned overscan
        wide_model, wide_coeffs = compute_brown_conrady_coeffs(18.0, "full_frame_35mm", 1.0, 3840, 2160)
        assert wide_model == LensDistortionModelEnum.ULTRA_WIDE_BARREL
        assert wide_coeffs.k1 < 0.0
        assert wide_coeffs.overscan_width_px >= 3840 and wide_coeffs.overscan_width_px % 2 == 0
        assert wide_coeffs.overscan_height_px >= 2160 and wide_coeffs.overscan_height_px % 2 == 0

        tele_model, tele_coeffs = compute_brown_conrady_coeffs(100.0, "full_frame_35mm", 1.0, 3840, 2160)
        assert tele_model == LensDistortionModelEnum.TELEPHOTO_PINCUSHION
        assert tele_coeffs.k1 > 0.0

        ana_model, ana_coeffs = compute_brown_conrady_coeffs(40.0, "super_35", 2.0, 3840, 2160)
        assert ana_model == LensDistortionModelEnum.ANAMORPHIC_2X_MUMPS
        assert ana_coeffs.edge_anamorphic_squeeze == pytest.approx(2.0, abs=0.01)

        # 3. Rolling-shutter skew & 0.65px sub-pixel RMSE gate
        assert compute_rolling_shutter_skew_px(0.0, 90.0, 60.0, 3840) == 0.0
        high_skew = compute_rolling_shutter_skew_px(11.2, 85.0, 55.0, 3840)
        assert high_skew > 40.0
        rmse_pass, st_pass = evaluate_matchmove_rmse(1.8, 0.0, 20, pan_angular_vel_dps=5.0)
        assert rmse_pass <= 0.65 and st_pass == MatchmoveSolveStatusEnum.SOLVED_SUBPIXEL
        rmse_flag, st_flag = evaluate_matchmove_rmse(8.5, high_skew, 10, pan_angular_vel_dps=85.0)
        assert rmse_flag > 0.65 and st_flag in (
            MatchmoveSolveStatusEnum.MARGINAL_ROLLING_SHUTTER,
            MatchmoveSolveStatusEnum.RECALIBRATE_LENS_GRID,
        )

        # 4. 6-domain calibration & full manifest + .chan row count
        for arch in DOMAIN_ARCHETYPES:
            prof = get_domain_matchmove_profile(arch)
            assert prof["target_max_rmse_px"] <= 0.65
            assert prof["witness_fiducial_count"] >= 8

        ikea = get_preset_bible("ikea-asmr")
        mm_manifest = compile_matchmove_manifest(ikea, fps=24.0)
        assert mm_manifest.fps == 24.0
        assert len(mm_manifest.scene_solves) == len(ikea.scenes)
        assert mm_manifest.max_reprojection_rmse_px <= 0.65

        tok = format_vfx_matchmove_token(mm_manifest.scene_solves[0])
        assert tok.startswith("[VFX-MATCHMOVE:")
        assert compile_clean_omni_prompt(f"Steady 24mm push in. {tok}") == "Steady 24mm push in."

        bundle_paths = export_vfx_matchmove_bundle(ikea, tmp_path / "mm_out", fps=24.0)
        for key in ("vfx_matchmove_manifest_json", "camera_track_solve_chan", "lens_distortion_table_csv", "lens_grid_stmap_report_md"):
            assert key in bundle_paths and bundle_paths[key].is_file()

        chan_lines = [
            ln for ln in bundle_paths["camera_track_solve_chan"].read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.strip().startswith("#")
        ]
        assert len(chan_lines) == ikea.total_runtime_seconds * 24
        assert len(chan_lines[0].split()) == 8

        with bundle_paths["lens_distortion_table_csv"].open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        assert len(rows) == len(ikea.scenes)
        mm_json = json.loads(bundle_paths["vfx_matchmove_manifest_json"].read_text(encoding="utf-8"))
        assert len(mm_json["scene_solves"]) == len(ikea.scenes)

        assert ".chan" in DISCOVERABLE_ARTIFACT_EXTENSIONS
        for fname in ("vfx_matchmove_manifest.json", "camera_track_solve.chan", "lens_distortion_table.csv", "lens_grid_stmap_report.md"):
            assert fname in KNOWN_PRODUCTION_ARTIFACTS
        for sk in ("vfx_matchmove_token", "matchmove_max_rmse_px", "matchmove_mean_overscan_pct", "matchmove_flagged_scenes_count"):
            assert sk in SAFE_KEYS

    def test_pm_feat_044_prompt_ab_attention_budget_cross_dept_conflicts_and_exports(self, tmp_path):
        import csv
        import json
        import omni_director
        import omni_director.presets as presets_mod
        import omni_director.schemas as schemas_mod
        from omni_director.presets import DOMAIN_ARCHETYPES, get_domain_prompt_ab_profile, get_preset_bible
        from omni_director.schemas import AttentionRiskLevelEnum, LightingFixtureRole, StudioLightFixtureSpec
        from omni_director.telemetry import KNOWN_PRODUCTION_ARTIFACTS, SAFE_KEYS
        from omni_director.tools.prompt_ab_harness import (
            analyze_attention_budget,
            compile_prompt_ab_manifest,
            detect_cross_dept_conflicts,
            export_prompt_ab_bundle,
            format_prompt_ab_token,
            synthesize_scene_ab_variants,
        )
        from omni_director.tools.prompt_auditor import compile_clean_omni_prompt

        # 1. Exports & 6-domain profiles
        assert hasattr(presets_mod, "get_domain_prompt_ab_profile")
        for sym in (
            "PromptVariantStrategyEnum",
            "AttentionRiskLevelEnum",
            "CrossDeptConflictSeverityEnum",
            "CrossDeptConflictSpec",
            "AttentionBudgetMetricsSpec",
            "PromptVariantCandidateSpec",
            "ScenePromptABSpec",
            "MasterPromptABManifest",
        ):
            assert hasattr(schemas_mod, sym), f"Missing {sym} in schemas.py"
            assert hasattr(omni_director, sym), f"Missing {sym} in omni_director.__init__"
        for arch in DOMAIN_ARCHETYPES:
            prof = get_domain_prompt_ab_profile(arch)
            assert 0.8 <= prof["target_attention_efficiency"] <= 1.0

        # 2. Attention budget profiler & Shannon entropy bounds
        real_prefixes = [
            "VFX-MATCHMOVE", "PROMPT-AB", "LOCATION-SCOUT", "USD-STAGE",
            "COLOR-SCOPES", "ARCHIVE-VAULT", "OPTICAL_LENS", "LIGHTING_RIG",
            "MOCO_RIG", "DOF", "3D_LUT", "HDR_SIGNAL",
            "FILM_STOCK", "REFRAME", "BROADCAST_QC", "WARDROBE-LOCK",
            "RENDER-PROFILE", "OTIO-SYNC",
        ]
        bloated_tokens = " ".join(f"[{pfx}: val=1 foo=bar baz=qux]" for pfx in real_prefixes)
        bloated = analyze_attention_budget(f"Camera dollies forward 1.0x real-time. {bloated_tokens}")
        assert bloated.machine_token_count == 18
        assert bloated.telemetry_overhead_pct > 60.0
        assert bloated.risk_level == AttentionRiskLevelEnum.SATURATED
        assert 0.0 <= bloated.craft_pillar_entropy <= 1.0

        # 3. Cross-department conflict detection (Kelvin + DoF/USD)
        ikea = get_preset_bible("ikea-asmr")
        sc0 = ikea.scenes[0].model_copy(deep=True)
        if sc0.lighting_rig and sc0.lighting_rig.fixtures:
            sc0.lighting_rig.fixtures[0].cct_kelvin = 2700
        else:
            from omni_director.schemas import LightingRigSpec
            sc0.lighting_rig = LightingRigSpec(
                rig_name="ConflictTest",
                fixtures=[StudioLightFixtureSpec(fixture_id="KEY_1", role=LightingFixtureRole.KEY_LIGHT, cct_kelvin=2700, intensity_lux=1200.0)],
            )
        if sc0.location_feasibility:
            sc0.location_feasibility.target_solar_kelvin = 6500
        if sc0.dof_spec:
            sc0.dof_spec.aperture_f_stop = 1.4
            sc0.dof_spec.focus_distance_m = 12.0
        if sc0.usd_stage_spec:
            sc0.usd_stage_spec.f_stop = 5.6
            sc0.usd_stage_spec.focus_distance_m = 2.0

        conflicts = detect_cross_dept_conflicts(sc0, ikea)
        axes = {c.axis for c in conflicts}
        assert "ColorTemp_Kelvin" in axes
        assert "DoF_vs_StageDepth" in axes
        assert all(c.reconciliation_patch for c in conflicts)

        # 4. A/B/C synthesis, monotone lift & zero legacy 3.1
        ssot_before = ikea.model_dump(mode="json")
        ab_spec = synthesize_scene_ab_variants(ikea.scenes[0], ikea)
        assert len(ab_spec.variants) == 3
        assert ab_spec.winner_score >= ab_spec.baseline_score
        assert ab_spec.expected_lift_pts >= 0.0
        for v in ab_spec.variants:
            assert "3.1" not in v.candidate_prompt

        ab_manifest = compile_prompt_ab_manifest(ikea)
        assert ab_manifest.total_variants_evaluated == len(ikea.scenes) * 3
        assert ikea.model_dump(mode="json") == ssot_before

        tok = format_prompt_ab_token(ab_spec)
        assert tok.startswith("[PROMPT-AB:")
        assert compile_clean_omni_prompt(f"Macro dolly shot 1.0x. {tok}") == "Macro dolly shot 1.0x."

        ab_paths = export_prompt_ab_bundle(ikea, tmp_path / "ab_out")
        for key in ("prompt_ab_benchmark_json", "prompt_variant_matrix_csv", "prompt_coherence_report_md"):
            assert key in ab_paths and ab_paths[key].is_file()
        with ab_paths["prompt_variant_matrix_csv"].open(encoding="utf-8") as fh:
            v_rows = list(csv.DictReader(fh))
        assert len(v_rows) == len(ikea.scenes) * 3
        ab_json = json.loads(ab_paths["prompt_ab_benchmark_json"].read_text(encoding="utf-8"))
        assert ab_json["total_variants_evaluated"] == len(ikea.scenes) * 3

        for fname in ("prompt_ab_benchmark.json", "prompt_variant_matrix.csv", "prompt_coherence_report.md"):
            assert fname in KNOWN_PRODUCTION_ARTIFACTS
        for sk in ("prompt_ab_benchmark_token", "prompt_ab_mean_lift_pts", "prompt_ab_conflicts_count", "prompt_ab_mean_attention_eff"):
            assert sk in SAFE_KEYS

    def test_v222_cross_cutting_fixes_cli_hud_wcag_and_council_44_features(self, tmp_path):
        import json
        import re
        import omni_director
        from omni_director.agents.agent import DirectorPipeline
        from omni_director.agents.council import ProductCouncilOrchestrator, ProductManagerAgent
        from omni_director.cli import handle_export, main as cli_main
        from omni_director.doctor import run_doctor
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import ProductionBundle
        from omni_director.telemetry import SECRET_PATTERN, verify_bundle_checksums
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.nle_export import export_all_nle_artifacts
        from omni_director.tools.vfx_compositor import generate_nuke_composite_script, synthesize_default_vfx_manifest

        # 1. CLI --format & granular flags for PM-FEAT-043 & PM-FEAT-044
        for fmt_name, expected_files in (
            ("matchmove-bundle", ("vfx_matchmove_manifest.json", "camera_track_solve.chan", "lens_distortion_table.csv", "lens_grid_stmap_report.md")),
            ("camera-chan", ("camera_track_solve.chan",)),
            ("prompt-ab-bundle", ("prompt_ab_benchmark.json", "prompt_variant_matrix.csv", "prompt_coherence_report.md")),
            ("prompt-ab-json", ("prompt_ab_benchmark.json",)),
        ):
            out_sub = tmp_path / f"cli_{fmt_name}"
            assert handle_export(["--preset", "ikea-asmr", "--format", fmt_name, "-o", str(out_sub)]) == 0
            for fname in expected_files:
                fpath = out_sub / fname
                assert fpath.is_file() and fpath.stat().st_size > 0

        gran_dir = tmp_path / "cli_granular_v222"
        assert handle_export([
            "--preset", "ikea-asmr",
            "-f", "edl",
            "--matchmove-json",
            "--camera-chan",
            "--prompt-ab-json",
            "--prompt-coherence-md",
            "-o", str(gran_dir),
        ]) == 0
        for fname in ("timeline.edl", "vfx_matchmove_manifest.json", "camera_track_solve.chan", "prompt_ab_benchmark.json", "prompt_coherence_report.md"):
            assert (gran_dir / fname).is_file()

        # 2. Cross-cutting: --export-nle syncs production_bundle.json after archive vault & telemetry checksums
        nle_cli_dir = tmp_path / "cli_export_nle_sync"
        assert cli_main(["--preset", "ikea-asmr", "--export-nle", "-o", str(nle_cli_dir)]) == 0
        bundle_disk = json.loads((nle_cli_dir / "production_bundle.json").read_text(encoding="utf-8"))
        assert bundle_disk["bible"].get("master_archive_vault") is not None
        assert bundle_disk["bible"].get("master_matchmove") is not None
        assert bundle_disk["bible"].get("master_prompt_ab") is not None
        ok_nle, errs_nle = verify_bundle_checksums(nle_cli_dir)
        assert ok_nle is True and errs_nle == [], f"CLI --export-nle checksum error: {errs_nle}"

        # 3. Cross-cutting: Pipeline telemetry SAFE_KEYS, OTIO backfill order, alias forwarding & aces_1.3 Nuke script
        run_dir = tmp_path / "pipeline_v222"
        pipe_bundle = DirectorPipeline().run(preset_name="ikea-asmr", output_dir=str(run_dir), dry_run=True, render_video=False)
        tel_raw = (run_dir / "telemetry.json").read_text(encoding="utf-8")
        assert not SECRET_PATTERN.search(tel_raw)
        meta = json.loads(tel_raw)["metadata"]
        for k in (
            "vfx_matchmove_token", "matchmove_max_rmse_px", "matchmove_mean_overscan_pct", "matchmove_flagged_scenes_count",
            "prompt_ab_benchmark_token", "prompt_ab_mean_lift_pts", "prompt_ab_conflicts_count", "prompt_ab_mean_attention_eff",
        ):
            assert k in meta and meta[k] != "[REDACTED]"

        ikea = get_preset_bible("ikea-asmr")
        sc_alias = ikea.scenes[0].model_copy(deep=True)
        sc_alias.matchmove_solve = pipe_bundle.bible.scenes[0].matchmove_solve_spec
        assert sc_alias.matchmove_solve_spec is not None
        sc_alias.prompt_ab = pipe_bundle.bible.scenes[0].prompt_ab_spec
        assert sc_alias.prompt_ab_spec is not None
        vfx_manifest = ikea.master_vfx_manifest or synthesize_default_vfx_manifest()
        nuke_txt = generate_nuke_composite_script(
            vfx_manifest,
            project_title=ikea.project_title,
            matchmove_solve=pipe_bundle.bible.scenes[0].matchmove_solve_spec,
        )
        assert 'OCIO_config "aces_1.3"' in nuke_txt
        assert "LensDistortion" in nuke_txt or "STMap" in nuke_txt

        # 4. Cross-cutting HUD fixes & v2.22.0 HUDs (#v222MatchmoveModal [#], #v222PromptABModal [%])
        html_dir = tmp_path / "hud_v222"
        html = compile_storyboard_html(pipe_bundle, html_dir).read_text(encoding="utf-8")
        for marker in (
            'id="v222MatchmoveModal"',
            'id="v222MatchmoveBtn"',
            'id="v222-matchmove-svg"',
            'id="v222PromptABModal"',
            'id="v222PromptABBtn"',
            'id="v222-prompt-ab-svg"',
            "toggleV222MatchmoveHUD",
            "toggleV222PromptABHUD",
            "OCIO_config aces_1.3",
            "const allPrims = V221_USD_STAGE_STATE.prims || [];",
            "min-width: 44px;",
            "min-height: 44px;",
        ):
            assert marker in html, f"Missing HTML marker: {marker}"
        assert "checks.slice(0, 2)" not in html
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html)

        kd_match = re.search(r"window\.addEventListener\(['\"]keydown['\"].*?^\s*\}\);", html, re.DOTALL | re.MULTILINE)
        assert kd_match is not None
        kd_block = kd_match.group(0)
        bound_literals = re.findall(r"e\.key\s*===\s*['\"]([^'\"]+)['\"]", kd_block)
        assert len(bound_literals) == len(set(bound_literals)), f"Duplicate hotkeys: {bound_literals}"
        assert "#" in bound_literals and "%" in bound_literals

        esc_block_match = re.search(r"if\s*\(e\.key\s*===\s*['\"]Escape['\"]\)\s*\{(.*?)return;\s*\}", kd_block, re.DOTALL)
        assert esc_block_match is not None
        esc_block = esc_block_match.group(1)
        assert "v222MatchmoveOpen" in esc_block and "v222PromptABOpen" in esc_block

        # Verify GLOBAL_SHUTTER matchmove zero rolling-shutter skew + real HUD binding
        from omni_director.agents import synthesize_custom_bible
        from omni_director.tools.html_hud_v222 import synthesize_v222_matchmove_state, synthesize_v222_prompt_ab_state
        auto_bible = synthesize_custom_bible("Precision robotics assembling carbon-fiber hypercar chassis")
        mm_auto = synthesize_v222_matchmove_state(auto_bible)
        assert mm_auto["subpixel_gate_threshold_px"] == pytest.approx(0.65, abs=1e-4)
        assert all(s["rolling_shutter_shear_px"] == 0.0 for s in mm_auto["scene_solves"])
        assert len([ln for ln in mm_auto["full_chan_text"].splitlines() if ln.strip() and not ln.startswith("#")]) == auto_bible.total_runtime_seconds * 24
        ab_hud = synthesize_v222_prompt_ab_state(pipe_bundle.bible)
        assert len(ab_hud["variants"]) == 3
        assert ab_hud["variants"][0]["variant_id"] == pipe_bundle.bible.master_prompt_ab.scene_benchmarks[0].variants[0].variant_id

        # 5. ProductManagerAgent returns 44 implemented proposals + ProductCouncilOrchestrator >= 90.0 across all 4 golden presets
        pm = ProductManagerAgent()
        proposals = pm.inspect_product(ikea)
        assert len(proposals) >= 48
        assert all(p.status == "implemented" for p in proposals)
        assert {"PM-FEAT-043", "PM-FEAT-044"} <= {p.feature_id for p in proposals}

        orchestrator = ProductCouncilOrchestrator()
        for preset_name in ("ikea-asmr", "sephora-pulse", "sephora-extension-40s", "kinetic-fabric"):
            p_bible = get_preset_bible(preset_name)
            p_dir = tmp_path / f"council_v222_{preset_name}"
            p_bundle = ProductionBundle(bible=p_bible, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[])
            compile_storyboard_html(p_bundle, p_dir)
            export_all_nle_artifacts(p_bible, p_dir, fps=24)
            rep = orchestrator.audit(p_bundle, output_dir=p_dir, auto_heal=True)
            assert rep.version in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
            assert rep.passed is True
            assert rep.critical_findings_count == 0
            assert rep.overall_score >= 90.0

        doc = run_doctor()
        assert doc.version in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert doc.passed is True
        assert doc.exit_code == 0



class TestV223ScriptSupervisorAndFoleyMe:
    """Verifies v2.23.0 PM-FEAT-045 (Script Supervisor & C2C Dailies), PM-FEAT-046 (Foley Contact & M&E QC), Cross-Cutting Fixes & Council."""

    def test_pm_feat_045_script_supervisor_continuity_ledger_auditor_and_exports(self, tmp_path):
        import csv
        import json
        import omni_director
        import omni_director.presets as presets_mod
        import omni_director.schemas as schemas_mod
        from omni_director.agents import synthesize_custom_bible
        from omni_director.cli import handle_export
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            get_domain_script_supervisor_profile,
            get_preset_bible,
            hydrate_script_supervisor_and_foley_me_specs,
        )
        from omni_director.schemas import (
            CoverageStatusEnum,
            DiegeticSonicSpec,
            ScenePromptSpec,
        )
        from omni_director.telemetry import KNOWN_PRODUCTION_ARTIFACTS, SAFE_KEYS
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )
        from omni_director.tools.script_supervisor import (
            compile_script_supervisor_manifest,
            compute_dual_offload_minutes,
            compute_media_footprint_gb,
            compute_script_eighths,
            evaluate_meal_penalty_window,
            export_script_supervisor_bundle,
            format_script_supervisor_token,
        )

        # 1. Package & schema exports
        assert omni_director.__version__ in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert hasattr(presets_mod, "get_domain_script_supervisor_profile")
        assert hasattr(presets_mod, "hydrate_script_supervisor_and_foley_me_specs")
        expected_045 = (
            "CoverageStatusEnum",
            "MediaMagazineSpec",
            "CameraTakeLogSpec",
            "SceneScriptSupervisorSpec",
            "DailyProgressReportSpec",
            "MasterScriptSupervisorManifest",
        )
        for sym in expected_045:
            assert hasattr(schemas_mod, sym), f"Missing {sym} in schemas.py"
            assert hasattr(omni_director, sym), f"Missing {sym} in omni_director.__init__"

        # 2. Unit math: compute_script_eighths clamping (1..16), footprint, dual offload, meal penalty
        ikea = get_preset_bible("ikea-asmr")
        short_scene = ikea.scenes[0].model_copy(deep=True)
        if short_scene.diegetic_sonic:
            short_scene.diegetic_sonic.dialogue_lines = []
        assert compute_script_eighths(short_scene, duration_sec=0.5) == 1

        long_scene = ikea.scenes[0].model_copy(deep=True)
        if long_scene.diegetic_sonic:
            long_scene.diegetic_sonic.dialogue_lines = [f"Line {i}" for i in range(20)]
        else:
            long_scene.diegetic_sonic = DiegeticSonicSpec(
                room_acoustics="Showroom studio acoustic profile.",
                dialogue_lines=[f"Line {i}" for i in range(20)],
            )
        assert compute_script_eighths(long_scene, duration_sec=180.0) == 16

        fp_gb = compute_media_footprint_gb(duration_sec=10.0, bitrate_mbps=800.0, take_count=3, overhead_pct=6.0)
        assert fp_gb == pytest.approx(round((800.0 / 8.0) * 10.0 * 3 * 1.06 / 1024.0, 4), abs=1e-4)

        offload_min = compute_dual_offload_minutes(used_gb=128.0, offload_speed_mbps=1200.0)
        assert offload_min == pytest.approx(round(((128.0 * 1024.0 * 8.0) / (1200.0 * 60.0)) * 2.0, 2), abs=1e-2)

        assert evaluate_meal_penalty_window(360.0) is False
        assert evaluate_meal_penalty_window(359.5) is False
        assert evaluate_meal_penalty_window(361.0) is True

        # 3. 6-domain calibrations & hydration (preset + custom bible)
        assert ikea.master_script_supervisor is not None
        assert len(ikea.master_script_supervisor.scene_logs) == len(ikea.scenes)

        for arch in DOMAIN_ARCHETYPES:
            prof = get_domain_script_supervisor_profile(arch)
            assert prof["codec_profile"]
            assert prof["bitrate_mbps"] > 0
            b_dom = ikea.model_copy(deep=True)
            b_dom.domain_archetype = arch
            b_dom.master_script_supervisor = None
            for sc in b_dom.scenes:
                sc.script_supervisor_spec = None
            hydrate_script_supervisor_and_foley_me_specs(b_dom)
            assert b_dom.master_script_supervisor is not None
            assert all(sc.script_supervisor_spec is not None for sc in b_dom.scenes)

        custom_bible = synthesize_custom_bible("Bespoke espresso machine steam wand macro commercial")
        assert custom_bible.master_script_supervisor is not None
        assert all(sc.script_supervisor_spec is not None for sc in custom_bible.scenes)

        # 4. Prompt Auditor & Self-Healing
        sc_missing_tok = ikea.scenes[0].model_copy(deep=True)
        res_missing = audit_omni_scene_prompt(sc_missing_tok, regime=ikea.scenes[0].regime, scene_index=1)
        assert res_missing.details.get("script_supervisor_token_missing") is True
        assert any("Script Supervisor Warning" in w for w in res_missing.warnings)

        sc_pickup = ikea.scenes[0].model_copy(deep=True)
        sc_pickup.script_supervisor_spec.coverage_status = CoverageStatusEnum.PICKUP_REQUIRED
        res_pickup = audit_omni_scene_prompt(sc_pickup, regime=sc_pickup.regime, scene_index=1)
        assert res_pickup.script_supervisor_compliant is False

        sc_low_cov = ikea.scenes[0].model_copy(deep=True)
        sc_low_cov.script_supervisor_spec.lined_coverage_pct = 62.5
        res_low_cov = audit_omni_scene_prompt(sc_low_cov, regime=sc_low_cov.regime, scene_index=1)
        assert res_low_cov.script_supervisor_compliant is False

        healed = heal_omni_scene_prompt(sc_low_cov, audit_result=res_low_cov, regime=sc_low_cov.regime, scene_index=1)
        assert healed.audit.script_supervisor_compliant is True
        assert "[SCRIPT-SUPERVISOR:" in healed.healed_prompt
        cleaned = compile_clean_omni_prompt(healed.healed_prompt)
        assert "[SCRIPT-SUPERVISOR:" not in cleaned

        tok = format_script_supervisor_token(ikea.scenes[0].script_supervisor_spec)
        assert tok.startswith("[SCRIPT-SUPERVISOR:")
        assert compile_clean_omni_prompt(f"Steady push-in. {tok}") == "Steady push-in."

        # 5. Export bundle, CLI aliases & granular flags + telemetry constants
        ss_manifest = compile_script_supervisor_manifest(ikea)
        assert ss_manifest.total_script_eighths >= len(ikea.scenes)

        bundle_paths = export_script_supervisor_bundle(ikea, tmp_path / "ss_bundle")
        expected_ss_files = (
            "dailies_c2c_manifest.json",
            "camera_sound_report.csv",
            "script_supervisor_facing_pages.md",
            "daily_progress_report.md",
        )
        for key, fname in (
            ("dailies_c2c_manifest_json", "dailies_c2c_manifest.json"),
            ("camera_sound_report_csv", "camera_sound_report.csv"),
            ("script_supervisor_facing_pages_md", "script_supervisor_facing_pages.md"),
            ("daily_progress_report_md", "daily_progress_report.md"),
        ):
            assert key in bundle_paths and bundle_paths[key].name == fname and bundle_paths[key].is_file()

        c2c_json = json.loads(bundle_paths["dailies_c2c_manifest_json"].read_text(encoding="utf-8"))
        assert len(c2c_json["scene_logs"]) == len(ikea.scenes)
        with bundle_paths["camera_sound_report_csv"].open(encoding="utf-8") as fh:
            cs_rows = list(csv.DictReader(fh))
        assert len(cs_rows) >= len(ikea.scenes)

        for fmt_alias in ("script-supervisor", "dailies", "dpr"):
            cli_sub = tmp_path / f"cli_{fmt_alias}"
            assert handle_export(["--preset", "ikea-asmr", "-f", fmt_alias, "-o", str(cli_sub)]) == 0
            for fname in expected_ss_files:
                assert (cli_sub / fname).is_file() and (cli_sub / fname).stat().st_size > 0

        gran_ss = tmp_path / "cli_ss_granular"
        assert handle_export([
            "--preset", "ikea-asmr",
            "-f", "edl",
            "--dailies-json",
            "--camera-sound-csv",
            "--facing-pages-md",
            "--dpr-md",
            "-o", str(gran_ss),
        ]) == 0
        for fname in ("timeline.edl", *expected_ss_files):
            assert (gran_ss / fname).is_file()

        for fname in expected_ss_files:
            assert fname in KNOWN_PRODUCTION_ARTIFACTS
        for sk in (
            "script_supervisor_compliant",
            "total_camera_data_gb",
            "completed_eighths",
            "circled_prints_count",
            "total_script_eighths",
            "meal_penalty_risk_count",
        ):
            assert sk in SAFE_KEYS

    def test_pm_feat_046_foley_contact_frames_me_bleed_daw_matrix_and_exports(self, tmp_path):
        import csv
        import json
        import math
        import omni_director
        import omni_director.presets as presets_mod
        import omni_director.schemas as schemas_mod
        from omni_director.cli import handle_export
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            get_domain_foley_me_profile,
            get_preset_bible,
            hydrate_script_supervisor_and_foley_me_specs,
        )
        from omni_director.schemas import (
            FoleySurfaceMaterialEnum,
            FoleySyncClassEnum,
            MeBleedStatusEnum,
            ScenePromptSpec,
        )
        from omni_director.telemetry import KNOWN_PRODUCTION_ARTIFACTS, SAFE_KEYS
        from omni_director.tools.foley_me_delivery import (
            compile_foley_me_manifest,
            compute_foley_contact_frames,
            compute_me_stem_lufs,
            estimate_dialogue_bleed_isolation_db,
            export_foley_me_bundle,
            format_foley_me_token,
            format_smpte12m_timecode,
        )
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )

        # 1. Package & schema exports
        assert hasattr(presets_mod, "get_domain_foley_me_profile")
        expected_046 = (
            "FoleySurfaceMaterialEnum",
            "FoleySyncClassEnum",
            "MeBleedStatusEnum",
            "FoleyContactCueSpec",
            "DawTrackBusSpec",
            "SceneMeDeliverySpec",
            "MasterFoleyMeManifest",
        )
        for sym in expected_046:
            assert hasattr(schemas_mod, sym), f"Missing {sym} in schemas.py"
            assert hasattr(omni_director, sym), f"Missing {sym} in omni_director.__init__"

        # 2. Unit math: compute_foley_contact_frames, estimate_dialogue_bleed_isolation_db, compute_me_stem_lufs
        ikea = get_preset_bible("ikea-asmr")
        sc_contact = ikea.scenes[0].model_copy(deep=True)
        sc_contact.scene_index = 2
        sc_contact.timestamp_range = "00:04 - 00:09"
        sc_contact.kinetic_contact_chain = "wrist pivot -> palm tap -> finger slide"
        if sc_contact.diegetic_sonic:
            sc_contact.diegetic_sonic.foley_cues = []
        cues = compute_foley_contact_frames(
            sc_contact,
            scene_start_sec=4.0,
            fps=24.0,
            surface_material=FoleySurfaceMaterialEnum.OAK_TIMBER,
            sync_class=FoleySyncClassEnum.HARD_SYNC_IMPACT,
        )
        assert len(cues) == 3
        scene_start_frame = 96
        scene_end_frame = 96 + 120
        for cue in cues:
            assert scene_start_frame <= cue.contact_frame < scene_end_frame
            assert cue.smpte_in == format_smpte12m_timecode(cue.contact_frame, fps=24.0)
            assert cue.smpte_out != cue.smpte_in

        bleed_clean, st_clean = estimate_dialogue_bleed_isolation_db(rt60_sec=0.28, has_dialogue=True, boom_isolation_db=-72.0)
        assert bleed_clean <= -65.0 and st_clean == MeBleedStatusEnum.CLEAN_ISOLATED

        bleed_risk, st_risk = estimate_dialogue_bleed_isolation_db(rt60_sec=0.60, has_dialogue=True, boom_isolation_db=-70.0)
        assert -65.0 < bleed_risk <= -60.0 and st_risk == MeBleedStatusEnum.REVERB_TAIL_RISK

        bleed_bad, st_bad = estimate_dialogue_bleed_isolation_db(rt60_sec=1.20, has_dialogue=True, boom_isolation_db=-66.0)
        assert bleed_bad > -60.0 and st_bad == MeBleedStatusEnum.BLEED_VIOLATION

        me_lufs = compute_me_stem_lufs(sfx_lufs=-24.0, mus_lufs=-27.0, amb_lufs=-36.0)
        expected_me_lufs = round(
            10.0 * math.log10(10.0 ** (-24.0 / 10.0) + 10.0 ** (-27.0 / 10.0) + 10.0 ** (-36.0 / 10.0)),
            2,
        )
        assert me_lufs == pytest.approx(expected_me_lufs, abs=1e-2)

        # 3. 6-domain calibrations & all 6 domains hydrate master_foley_me (me_gate_passed & <= -60.0 dBFS)
        assert ikea.master_foley_me is not None
        assert ikea.master_foley_me.me_gate_passed is True
        assert ikea.master_foley_me.max_dialogue_bleed_dbfs <= -60.0

        for arch in DOMAIN_ARCHETYPES:
            prof = get_domain_foley_me_profile(arch)
            assert prof["mic_rig"]
            b_dom = ikea.model_copy(deep=True)
            b_dom.domain_archetype = arch
            b_dom.master_foley_me = None
            for sc in b_dom.scenes:
                sc.foley_me_spec = None
            hydrate_script_supervisor_and_foley_me_specs(b_dom)
            assert b_dom.master_foley_me is not None
            assert b_dom.master_foley_me.me_gate_passed is True
            assert b_dom.master_foley_me.max_dialogue_bleed_dbfs <= -60.0
            assert all(sc.foley_me_spec is not None for sc in b_dom.scenes)

        # 4. Prompt Auditor & Self-Healing
        sc_bleed = ikea.scenes[0].model_copy(deep=True)
        sc_bleed.foley_me_spec.me_bleed_status = MeBleedStatusEnum.BLEED_VIOLATION
        sc_bleed.foley_me_spec.dialogue_bleed_floor_dbfs = -51.5
        res_bleed = audit_omni_scene_prompt(sc_bleed, regime=sc_bleed.regime, scene_index=1)
        assert res_bleed.foley_me_compliant is False

        healed_fm = heal_omni_scene_prompt(sc_bleed, audit_result=res_bleed, regime=sc_bleed.regime, scene_index=1)
        assert healed_fm.audit.foley_me_compliant is True
        assert healed_fm.healed.foley_me_spec.me_bleed_status == MeBleedStatusEnum.CLEAN_ISOLATED
        assert healed_fm.healed.foley_me_spec.dialogue_bleed_floor_dbfs <= -60.0
        assert "[FOLEY-ME:" in healed_fm.healed_prompt
        assert "[FOLEY-ME:" not in compile_clean_omni_prompt(healed_fm.healed_prompt)

        fm_tok = format_foley_me_token(ikea.scenes[0].foley_me_spec)
        assert fm_tok.startswith("[FOLEY-ME:")
        assert compile_clean_omni_prompt(f"Macro timber tap. {fm_tok}") == "Macro timber tap."

        # 5. Export bundle & CLI aliases + granular flags
        fm_manifest = compile_foley_me_manifest(ikea, fps=24.0)
        assert fm_manifest.total_foley_cues >= len(ikea.scenes)

        fm_paths = export_foley_me_bundle(ikea, tmp_path / "fm_bundle")
        expected_fm_files = (
            "foley_me_manifest.json",
            "foley_cue_sheet.csv",
            "daw_track_sheet.csv",
            "me_international_qc_report.md",
        )
        for key, fname in (
            ("foley_me_manifest_json", "foley_me_manifest.json"),
            ("foley_cue_sheet_csv", "foley_cue_sheet.csv"),
            ("daw_track_sheet_csv", "daw_track_sheet.csv"),
            ("me_international_qc_report_md", "me_international_qc_report.md"),
        ):
            assert key in fm_paths and fm_paths[key].name == fname and fm_paths[key].is_file()

        fm_json = json.loads(fm_paths["foley_me_manifest_json"].read_text(encoding="utf-8"))
        assert fm_json["me_gate_passed"] is True
        with fm_paths["daw_track_sheet_csv"].open(encoding="utf-8") as fh:
            daw_rows = list(csv.DictReader(fh))
        assert len(daw_rows) == 6
        with fm_paths["foley_cue_sheet_csv"].open(encoding="utf-8") as fh:
            cue_rows = list(csv.DictReader(fh))
        assert len(cue_rows) == fm_json["total_foley_cues"]

        for fmt_alias in ("foley-me", "foley", "me-stems", "daw-tracks"):
            cli_sub = tmp_path / f"cli_{fmt_alias}"
            assert handle_export(["--preset", "ikea-asmr", "-f", fmt_alias, "-o", str(cli_sub)]) == 0
            for fname in expected_fm_files:
                assert (cli_sub / fname).is_file() and (cli_sub / fname).stat().st_size > 0

        gran_fm = tmp_path / "cli_fm_granular"
        assert handle_export([
            "--preset", "ikea-asmr",
            "-f", "edl",
            "--foley-me-json",
            "--foley-cue-csv",
            "--daw-track-csv",
            "--me-qc-md",
            "-o", str(gran_fm),
        ]) == 0
        for fname in ("timeline.edl", *expected_fm_files):
            assert (gran_fm / fname).is_file()

        for fname in expected_fm_files:
            assert fname in KNOWN_PRODUCTION_ARTIFACTS
        for sk in (
            "foley_me_compliant",
            "total_foley_cues",
            "max_dialogue_bleed_dbfs",
            "me_gate_passed",
            "me_compliant_scenes",
        ):
            assert sk in SAFE_KEYS

    def test_v223_cross_cutting_fixes_huds_telemetry_vault_and_council_46_features(self, tmp_path):
        import json
        import re
        import omni_director
        from omni_director.agents.agent import DirectorPipeline
        from omni_director.agents.council import (
            ProductCouncilOrchestrator,
            ProductManagerAgent,
            _extract_js_function_body,
        )
        from omni_director.cli import handle_export
        from omni_director.doctor import run_doctor
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import MatchmoveSolveStatusEnum, ProductionBundle
        from omni_director.telemetry import SECRET_PATTERN, verify_bundle_checksums
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.html_hud_v216 import build_v216_hud_bundle
        from omni_director.tools.html_hud_v217 import build_v217_hud_bundle
        from omni_director.tools.html_hud_v218 import (
            build_v218_hud_bundle,
            synthesize_v218_pitch_treatment_state,
        )
        from omni_director.tools.html_hud_v222 import (
            build_v222_hud_bundle,
            synthesize_v222_matchmove_state,
            synthesize_v222_prompt_ab_state,
        )
        from omni_director.tools.nle_export import export_all_nle_artifacts
        from omni_director.tools.prompt_auditor import (
            SUBPIXEL_RMSE_GATE_PX,
            audit_omni_scene_prompt,
            heal_omni_scene_prompt,
        )
        from omni_director.tools.vfx_compositor import hash_identifier_32bit

        ikea = get_preset_bible("ikea-asmr")

        # 1. Cross-cutting: MurmurHash3 (seed=0) in vfx_compositor.hash_identifier_32bit
        assert hash_identifier_32bit("") == "0x00000000"
        assert hash_identifier_32bit("hello") == "0x248bfa47"

        # 2. Cross-cutting: prompt_auditor SUBPIXEL_RMSE_GATE_PX (0.65) enforcement on SOLVED_SUBPIXEL
        assert SUBPIXEL_RMSE_GATE_PX == pytest.approx(0.65, abs=1e-4)
        sc_mm = ikea.scenes[0].model_copy(deep=True)
        sc_mm.matchmove_solve_spec.solve_status = MatchmoveSolveStatusEnum.SOLVED_SUBPIXEL
        sc_mm.matchmove_solve_spec.reprojection_rmse_px = 0.85
        res_mm = audit_omni_scene_prompt(sc_mm, regime=sc_mm.regime, scene_index=1)
        assert res_mm.matchmove_compliant is False
        healed_mm = heal_omni_scene_prompt(sc_mm, audit_result=res_mm, regime=sc_mm.regime, scene_index=1)
        assert healed_mm.audit.matchmove_compliant is True
        assert healed_mm.healed.matchmove_solve_spec.reprojection_rmse_px <= SUBPIXEL_RMSE_GATE_PX

        # 3. Cross-cutting: html_hud_v216 commands & registerHudCommand
        v216_bundle = build_v216_hud_bundle(ikea)
        v216_scripts = v216_bundle["scripts"]
        assert "window.registerHudCommand = function(cmd)" in v216_scripts
        for cmd_id in ("renderjobs", "matchmove", "promptab", "scriptsupervisor", "foleyme"):
            assert f"id: '{cmd_id}'" in v216_scripts

        # 4. Cross-cutting: html_hud_v217 & html_hud_v218 backdrop click dismissal + dynamic __version__
        v217_bundle = build_v217_hud_bundle(ikea)
        assert "if (e.target === mMgs) toggleMotionGfxHUD(false);" in v217_bundle["js"]
        assert "if (e.target === mOtio) toggleOtioCoherenceHUD(false);" in v217_bundle["js"]

        v218_state = synthesize_v218_pitch_treatment_state(ikea)
        assert v218_state["revision_diff"]["current_version"] == f"v{omni_director.__version__}-treatment"
        assert "v2.18.0-treatment" not in json.dumps(v218_state)
        _, v218_html, v218_js = build_v218_hud_bundle(ikea)
        assert f"v{omni_director.__version__}-treatment" in v218_html
        assert "v2.18.0-treatment" not in v218_html
        assert "if (e.target === rjModal) toggleRenderJobsHUD(false);" in v218_js
        assert "if (e.target === ptModal) togglePitchTreatmentHUD(false);" in v218_js

        # 5. Cross-cutting: html_hud_v222 fallback RMSE 0.65, solved_subpixel, [VFX-MATCHMOVE:], _V_A / SC01_V_C
        ikea_plain = ikea.model_copy(deep=True)
        ikea_plain.master_matchmove = None
        ikea_plain.master_prompt_ab = None
        for sc in ikea_plain.scenes:
            sc.matchmove_solve_spec = None
            sc.prompt_ab_spec = None
        mm_fb = synthesize_v222_matchmove_state(ikea_plain)
        assert mm_fb["subpixel_gate_threshold_px"] == pytest.approx(0.65, abs=1e-4)
        assert all(s["solve_status"] == "solved_subpixel" for s in mm_fb["scene_solves"])
        assert mm_fb["matchmove_token"].startswith("[VFX-MATCHMOVE:")
        ab_fb = synthesize_v222_prompt_ab_state(ikea_plain)
        assert ab_fb["winning_variant_id"] == "SC01_V_C"
        assert ab_fb["variants"][0]["variant_id"] == "SC01_V_A"
        v222_bundle = build_v222_hud_bundle(ikea)
        assert "_V_A" in v222_bundle["js"] and "SC01_V_C" in v222_bundle["js"]

        # 6. Cross-cutting: council._extract_js_function_body extracts nested { ... } in closeSecondaryOpenHUDs
        nested_js = (
            "function closeSecondaryOpenHUDs(exceptId) {\n"
            "  if (exceptId !== 'ss') { if (window.v223ScriptSupervisorOpen) { toggleV223ScriptSupervisorHUD(false); } }\n"
            "  return true;\n"
            "}\n"
        )
        extracted_nested = _extract_js_function_body(nested_js, "closeSecondaryOpenHUDs")
        assert "if (window.v223ScriptSupervisorOpen) { toggleV223ScriptSupervisorHUD(false); }" in extracted_nested
        assert "return true;" in extracted_nested

        # 7. Cross-cutting: DirectorPipeline telemetry SAFE_KEYS & verify_bundle_checksums
        run_dir = tmp_path / "pipeline_v223"
        pipe_bundle = DirectorPipeline().run(preset_name="ikea-asmr", output_dir=str(run_dir), dry_run=True, render_video=False)
        tel_raw = (run_dir / "telemetry.json").read_text(encoding="utf-8")
        assert not SECRET_PATTERN.search(tel_raw)
        tel_data = json.loads(tel_raw)
        meta = tel_data["metadata"]
        audit_sum = tel_data["audit_summary"]
        for k in (
            "total_camera_data_gb",
            "completed_eighths",
            "circled_prints_count",
            "total_script_eighths",
            "meal_penalty_risk_count",
            "total_foley_cues",
            "max_dialogue_bleed_dbfs",
            "me_gate_passed",
            "me_compliant_scenes",
        ):
            assert k in meta and meta[k] != "[REDACTED]"
            assert k in audit_sum and audit_sum[k] != "[REDACTED]"
        ok_chk, errs_chk = verify_bundle_checksums(run_dir)
        assert ok_chk is True and errs_chk == [], f"Checksum error: {errs_chk}"

        # 8. Cross-cutting: cli.handle_export -f all emits all 8 new artifacts & RFC 8493 vault routes them properly
        all_out = tmp_path / "cli_all_v223"
        assert handle_export(["--preset", "ikea-asmr", "-f", "all", "-o", str(all_out)]) == 0
        expected_dept_map = {
            "script_supervisor_facing_pages.md": "01_Editorial_Timelines",
            "daily_progress_report.md": "01_Editorial_Timelines",
            "dailies_c2c_manifest.json": "02_Camera_Optics_VP",
            "camera_sound_report.csv": "02_Camera_Optics_VP",
            "foley_me_manifest.json": "04_Audio_Voice_Music",
            "foley_cue_sheet.csv": "04_Audio_Voice_Music",
            "daw_track_sheet.csv": "04_Audio_Voice_Music",
            "me_international_qc_report.md": "04_Audio_Voice_Music",
        }
        for fname in expected_dept_map:
            assert (all_out / fname).is_file() and (all_out / fname).stat().st_size > 0
        vault_manifest = json.loads((all_out / "archive_vault_manifest.json").read_text(encoding="utf-8"))
        entries_by_name = {e["filename"]: e for e in vault_manifest["entries"]}
        for fname, dept in expected_dept_map.items():
            assert fname in entries_by_name, f"Missing {fname} in archive_vault_manifest.json"
            assert entries_by_name[fname]["vault_department"] == dept
            assert entries_by_name[fname]["present_on_disk"] is True

        # 9. Dark-room Cinema HUDs (#v223ScriptSupervisorModal [^], #v223FoleyMeModal [&]) & balanced-brace extraction
        html_dir = tmp_path / "hud_v223"
        html = compile_storyboard_html(pipe_bundle, html_dir).read_text(encoding="utf-8")
        for marker in (
            'id="v223ScriptSupervisorModal"',
            'id="btn-v223-script-supervisor"',
            'id="v223-script-supervisor-svg"',
            'id="v223FoleyMeModal"',
            'id="btn-v223-foley-me"',
            'id="v223-foley-me-svg"',
            "toggleV223ScriptSupervisorHUD",
            "toggleV223FoleyMeHUD",
            "registerHudCommand",
            "min-width: 44px;",
            "min-height: 44px;",
        ):
            assert marker in html, f"Missing HTML marker: {marker}"
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html)

        close_body = _extract_js_function_body(html, "closeSecondaryOpenHUDs")
        assert "toggleV223ScriptSupervisorHUD" in close_body
        assert "toggleV223FoleyMeHUD" in close_body

        kd_match = re.search(r"window\.addEventListener\(['\"]keydown['\"].*?^\s*\}\);", html, re.DOTALL | re.MULTILINE)
        assert kd_match is not None
        kd_block = kd_match.group(0)
        bound_literals = re.findall(r"e\.key\s*===\s*['\"]([^'\"]+)['\"]", kd_block)
        assert len(bound_literals) == len(set(bound_literals)), f"Duplicate hotkeys: {bound_literals}"
        assert "^" in bound_literals and "&" in bound_literals

        esc_block_match = re.search(r"if\s*\(e\.key\s*===\s*['\"]Escape['\"]\)\s*\{(.*?)return;\s*\}", kd_block, re.DOTALL)
        assert esc_block_match is not None
        esc_block = esc_block_match.group(1)
        assert "v223ScriptSupervisorOpen" in esc_block and "v223FoleyMeOpen" in esc_block

        # 10. ProductManagerAgent (46 proposals ending with PM-FEAT-045 & PM-FEAT-046), Council >= 90.0 across 4 presets, run_doctor()
        pm = ProductManagerAgent()
        proposals = pm.inspect_product(ikea)
        assert len(proposals) >= 48
        assert all(p.status == "implemented" for p in proposals)
        assert {"PM-FEAT-045", "PM-FEAT-046"} <= {p.feature_id for p in proposals}

        orchestrator = ProductCouncilOrchestrator()
        for preset_name in ("ikea-asmr", "sephora-pulse", "sephora-extension-40s", "kinetic-fabric"):
            p_bible = get_preset_bible(preset_name)
            p_dir = tmp_path / f"council_v223_{preset_name}"
            p_bundle = ProductionBundle(bible=p_bible, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[])
            compile_storyboard_html(p_bundle, p_dir)
            export_all_nle_artifacts(p_bible, p_dir, fps=24)
            rep = orchestrator.audit(p_bundle, output_dir=p_dir, auto_heal=True)
            assert rep.version in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
            assert rep.passed is True
            assert rep.critical_findings_count == 0
            assert rep.overall_score >= 90.0

        doc = run_doctor()
        assert doc.version in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert doc.passed is True
        assert doc.exit_code == 0


# ==============================================================================
# v2.24.0: PM-FEAT-047 (BLA Claims & Rights), PM-FEAT-048 (Power, DMX & Carbon),
#          Cross-Cutting UI/Vault/Doctor/Telemetry Hardening & Product Council
# ==============================================================================
class TestV224RightsClaimsAndPowerDmx:
    """Verifies v2.24.0 PM-FEAT-047, PM-FEAT-048, P0-P2 cross-cutting fixes, and Product Council >= 90.0."""

    def test_pm_feat_047_rights_claims_math_auditor_healing_and_exports(self, tmp_path: Path):
        import csv
        import json
        from omni_director import (
            ClaimRiskTierEnum,
            ClearanceApprovalStatusEnum,
            DOMAIN_ARCHETYPES,
            LegalDisclaimerSuperSpec,
            MasterRightsClaimsManifest,
            SceneRightsClaimsSpec,
            compile_clean_omni_prompt,
            compile_rights_claims_manifest,
            compute_disclaimer_min_hold_sec,
            evaluate_disclaimer_readability,
            export_rights_claims_bundle,
            format_rights_claims_token,
            get_domain_rights_claims_profile,
            heal_omni_scene_prompt,
            hydrate_rights_claims_and_power_dmx_specs,
            synthesize_custom_bible,
        )
        from omni_director.cli import handle_export
        from omni_director.tools.otio_coherence import compile_otio_coherence_manifest

        # 1. All 6 domain archetypes hydrate cleanly with zero blocked scenes
        domain_prompts = {
            "automotive_robotics": "High-speed electric hypercar autonomous robotic assembly line",
            "culinary_asmr": "Artisanal Japanese culinary matcha sifting and ceramic whisk ASMR",
            "luxury_fashion": "Haute couture silk velvet runway parfum atelier campaign",
            "kinetic_action": "Parkour stunt athlete sprinting across neon rooftops",
            "tech_hardware": "Quantum silicon processor wafer cleanroom hardware reveal",
            "architectural_sanctuary": "Biophilic solarpunk bamboo pavilion architectural sanctuary",
        }
        for domain in DOMAIN_ARCHETYPES:
            prof = get_domain_rights_claims_profile(domain)
            assert prof["regulatory_body"]
            b = synthesize_custom_bible(raw_prompt=domain_prompts[domain])
            assert isinstance(b.master_rights_claims, MasterRightsClaimsManifest)
            b.master_rights_claims = None
            for s in b.scenes:
                s.rights_claims_spec = None
            hydrate_rights_claims_and_power_dmx_specs(b)
            assert isinstance(b.master_rights_claims, MasterRightsClaimsManifest)
            assert b.master_rights_claims.blocked_scenes_count == 0
            assert b.master_rights_claims.total_claims_count >= len(b.scenes)
            assert all(isinstance(s.rights_claims_spec, SceneRightsClaimsSpec) for s in b.scenes)

        # 2. Clearcast / FTC deterministic readability math
        wc, min_hold = compute_disclaimer_min_hold_sec(" ".join(["word"] * 15))
        assert wc == 15
        assert min_hold == 6.0  # max(2.0, 15/3 + 1.0)
        fail_super = evaluate_disclaimer_readability(
            " ".join(["word"] * 15),
            allocated_hold_sec=0.8,
            font_height_pct_frame=1.5,
        )
        assert fail_super.rendered_px_1080p == 16.2
        assert fail_super.readability_passed is False
        assert fail_super.approval_status == ClearanceApprovalStatusEnum.BLOCKED_INSUFFICIENT_HOLD

        # 3. Auditor failure + self-healing convergence + clean prompt stripping
        ikea = get_preset_bible("ikea-asmr")
        sc0 = ikea.scenes[0].model_copy(deep=True)
        sc0.rights_claims_spec = SceneRightsClaimsSpec(
            scene_index=1,
            scene_title=sc0.scene_title,
            regulatory_framework="FTC / Clearcast",
            disclaimers=[
                LegalDisclaimerSuperSpec(
                    super_id="SUP-TEST-01",
                    scene_index=1,
                    claim_text=" ".join(["claim"] * 15),
                    substantiation_doc_ref="DOC-TEST-001",
                    risk_tier=ClaimRiskTierEnum.MODERATE_COMPARATIVE,
                    word_count=15,
                    required_min_hold_sec=6.0,
                    allocated_hold_sec=0.8,
                    font_height_pct_frame=1.5,
                    rendered_px_1080p=16.2,
                    readability_passed=False,
                    approval_status=ClearanceApprovalStatusEnum.BLOCKED_INSUFFICIENT_HOLD,
                )
            ],
            talent_rights_refs=["Hero Talent"],
            music_cue_id="CUE-01",
            hold_time_deficit_sec=5.2,
            clearance_status=ClearanceApprovalStatusEnum.BLOCKED_INSUFFICIENT_HOLD,
            rights_token="[RIGHTS_CLAIMS: FTC|SUP-TEST-01|BLOCKED]",
        )
        audit_fail = audit_omni_scene_prompt(sc0, bible=ikea, auto_heal=False)
        assert audit_fail.rights_claims_compliant is False

        healed_sc, healed_audit = heal_omni_scene_prompt(sc0, bible=ikea)
        assert healed_audit.rights_claims_compliant is True
        assert healed_sc.rights_claims_spec.disclaimers[0].readability_passed is True
        assert healed_sc.rights_claims_spec.disclaimers[0].rendered_px_1080p >= 30.0
        assert healed_sc.rights_claims_spec.clearance_status == ClearanceApprovalStatusEnum.CLEARED

        tok = format_rights_claims_token(healed_sc.rights_claims_spec)
        assert tok.startswith("[RIGHTS_CLAIMS:")
        cleaned = compile_clean_omni_prompt(f"A smooth wide tracking shot. {tok}")
        assert "[RIGHTS_CLAIMS:" not in cleaned

        # 4. OTIO coherence check on legal super margin
        otio_man = compile_otio_coherence_manifest(ikea)
        assert otio_man.conflicts_count == 0
        assert otio_man.coherence_score == 100.0

        # 5. Bundle & CLI exports produce all 4 deliverables cleanly
        bundle_dir = tmp_path / "rights_bundle"
        exported = export_rights_claims_bundle(ikea, bundle_dir)
        expected_files = {
            "rights_claims_manifest.json",
            "legal_supers_clearance.csv",
            "music_talent_licensing_schedule.csv",
            "bla_clearcast_compliance_report.md",
        }
        assert {p.name for p in exported.values()} == expected_files
        for fpath in exported.values():
            assert fpath.is_file() and fpath.stat().st_size > 0
        manifest_data = json.loads((bundle_dir / "rights_claims_manifest.json").read_text(encoding="utf-8"))
        assert manifest_data["blocked_scenes_count"] == 0
        with (bundle_dir / "legal_supers_clearance.csv").open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
            assert len(rows) >= len(ikea.scenes)

        cli_dir = tmp_path / "cli_rights"
        assert handle_export(["--preset", "ikea-asmr", "--format", "rights-claims", "-o", str(cli_dir)]) == 0
        for fname in expected_files:
            assert (cli_dir / fname).is_file()

    def test_pm_feat_048_power_dmx_carbon_math_auditor_healing_and_exports(self, tmp_path: Path):
        import csv
        import json
        from omni_director import (
            DOMAIN_ARCHETYPES,
            DmxPatchChannelSpec,
            DmxProtocolEnum,
            MasterPowerDmxSustainabilityManifest,
            PhaseLoadBalanceSpec,
            PowerSourceTypeEnum,
            ScenePowerDmxSpec,
            VoltageSystemEnum,
            allocate_dmx512_patches,
            balance_three_phase_loads,
            compile_clean_omni_prompt,
            compute_scene_carbon_telemetry,
            detect_dmx_collisions,
            export_power_dmx_bundle,
            format_power_dmx_token,
            get_domain_power_dmx_profile,
            heal_omni_scene_prompt,
            hydrate_rights_claims_and_power_dmx_specs,
            synthesize_custom_bible,
        )
        from omni_director.cli import handle_export

        # 1. All 6 domain archetypes hydrate cleanly with zero DMX collisions and NEC safety
        domain_prompts = {
            "automotive_robotics": "High-speed electric hypercar autonomous robotic assembly line",
            "culinary_asmr": "Artisanal Japanese culinary matcha sifting and ceramic whisk ASMR",
            "luxury_fashion": "Haute couture silk velvet runway parfum atelier campaign",
            "kinetic_action": "Parkour stunt athlete sprinting across neon rooftops",
            "tech_hardware": "Quantum silicon processor wafer cleanroom hardware reveal",
            "architectural_sanctuary": "Biophilic solarpunk bamboo pavilion architectural sanctuary",
        }
        for domain in DOMAIN_ARCHETYPES:
            prof = get_domain_power_dmx_profile(domain)
            assert prof["power_source"]
            b = synthesize_custom_bible(raw_prompt=domain_prompts[domain])
            hydrate_rights_claims_and_power_dmx_specs(b)
            assert isinstance(b.master_power_dmx, MasterPowerDmxSustainabilityManifest)
            assert b.master_power_dmx.total_dmx_collisions == 0
            assert b.master_power_dmx.all_phases_nec_safe is True
            assert b.master_power_dmx.carbon_savings_pct >= 0.0
            assert all(isinstance(s.power_dmx_spec, ScenePowerDmxSpec) for s in b.scenes)

        # 2. Deterministic 3-phase LPT balancing, DMX512 collision-free allocation & carbon math
        leg_map, balance = balance_three_phase_loads(
            [("FX-1", 1800.0), ("FX-2", 1800.0), ("FX-3", 1800.0), ("FX-4", 600.0), ("FX-5", 600.0), ("FX-6", 600.0)],
            VoltageSystemEnum.V208_THREE_PHASE_WYE,
            feeder_amps=100.0,
        )
        assert set(leg_map.values()) <= {"A", "B", "C"}
        assert balance.breaker_safe is True
        assert balance.total_kva > 0.0

        patches, collisions = allocate_dmx512_patches(
            [{"fixture_id": f"F{i}", "fixture_name": f"SkyPanel {i}", "channel_footprint": 16, "watt_draw": 450.0} for i in range(40)],
            scene_index=1,
            default_protocol=DmxProtocolEnum.SACN_E1_31,
        )
        assert collisions == 0
        assert max(p.dmx_universe for p in patches) >= 2  # 40 * 16 = 640 > 512 wraps cleanly to universe 2

        kwh_bess, co2_bess, co2_diesel = compute_scene_carbon_telemetry(6000.0, PowerSourceTypeEnum.BESS_LITHIUM_BATTERY, shoot_hours_est=2.5)
        assert kwh_bess == 15.0
        assert co2_bess < co2_diesel

        # 3. Overlapping DMX / unbalanced breaker failure -> self-healing convergence -> clean prompt stripping
        ikea = get_preset_bible("ikea-asmr")
        bad_patches = [
            DmxPatchChannelSpec(
                fixture_id="FIX-A", fixture_name="Key LED", scene_index=1, dmx_universe=1,
                start_channel=1, channel_footprint=16, end_channel=16,
                protocol=DmxProtocolEnum.DMX512_A_5PIN, watt_draw=600.0, assigned_phase_leg="A",
            ),
            DmxPatchChannelSpec(
                fixture_id="FIX-B", fixture_name="Fill LED", scene_index=1, dmx_universe=1,
                start_channel=10, channel_footprint=16, end_channel=25,
                protocol=DmxProtocolEnum.DMX512_A_5PIN, watt_draw=600.0, assigned_phase_leg="A",
            ),
        ]
        assert detect_dmx_collisions(bad_patches) >= 1
        sc0 = ikea.scenes[0].model_copy(deep=True)
        sc0.power_dmx_spec = ScenePowerDmxSpec(
            scene_index=1,
            scene_title=sc0.scene_title,
            voltage_system=VoltageSystemEnum.V208_THREE_PHASE_WYE,
            power_source=PowerSourceTypeEnum.BESS_LITHIUM_BATTERY,
            lighting_watts=1200.0,
            vp_led_watts=0.0,
            moco_aux_watts=0.0,
            total_watts=1200.0,
            phase_balance=PhaseLoadBalanceSpec(
                leg_a_amps=95.0, leg_b_amps=0.0, leg_c_amps=0.0, neutral_estimate_amps=95.0,
                phase_imbalance_pct=100.0, total_kva=11.4, nec_80pct_headroom_pct=-18.75, breaker_safe=False,
            ),
            dmx_patches=bad_patches,
            dmx_collision_count=1,
            scene_kwh=3.0,
            scene_co2e_kg=0.24,
            power_dmx_token="[POWER_DMX: COLLISION]",
        )
        audit_fail = audit_omni_scene_prompt(sc0, bible=ikea, auto_heal=False)
        assert audit_fail.power_dmx_compliant is False

        healed_sc, healed_audit = heal_omni_scene_prompt(sc0, bible=ikea)
        assert healed_audit.power_dmx_compliant is True
        assert healed_sc.power_dmx_spec.dmx_collision_count == 0
        assert healed_sc.power_dmx_spec.phase_balance.breaker_safe is True

        tok = format_power_dmx_token(healed_sc.power_dmx_spec)
        assert tok.startswith("[POWER_DMX:")
        cleaned = compile_clean_omni_prompt(f"Clean key light glide. {tok}")
        assert "[POWER_DMX:" not in cleaned

        # 4. Bundle & CLI exports produce all 4 deliverables cleanly
        bundle_dir = tmp_path / "power_bundle"
        exported = export_power_dmx_bundle(ikea, bundle_dir)
        expected_files = {
            "power_dmx_sustainability.json",
            "dmx512_universe_patch.csv",
            "power_load_phase_schedule.csv",
            "green_production_carbon_audit.md",
        }
        assert {p.name for p in exported.values()} == expected_files
        for fpath in exported.values():
            assert fpath.is_file() and fpath.stat().st_size > 0
        manifest_data = json.loads((bundle_dir / "power_dmx_sustainability.json").read_text(encoding="utf-8"))
        assert manifest_data["total_dmx_collisions"] == 0
        with (bundle_dir / "dmx512_universe_patch.csv").open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
            assert len(rows) >= 1

        cli_dir = tmp_path / "cli_power"
        assert handle_export(["--preset", "ikea-asmr", "--format", "power-dmx", "-o", str(cli_dir)]) == 0
        for fname in expected_files:
            assert (cli_dir / fname).is_file()

    def test_v224_cross_cutting_fixes_huds_telemetry_vault_doctor_and_council_48_features(self, tmp_path: Path):
        import json
        import re
        import omni_director
        from omni_director import (
            ProductCouncilOrchestrator,
            ProductManagerAgent,
            build_v224_hud_bundle,
            compile_storyboard_html,
            export_all_nle_artifacts,
            run_doctor,
            verify_bundle_checksums,
        )
        from omni_director.cli import handle_export
        from omni_director.telemetry import KNOWN_PRODUCTION_ARTIFACTS, SAFE_KEYS, SECRET_PATTERN
        from omni_director.tools.archive_vault import EXACT_ARTIFACT_DEPARTMENT_MAP, classify_artifact_department

        assert omni_director.__version__ in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")

        # 1. P1/P2 Exact BagIt Vault parity & telemetry SAFE_KEYS
        assert set(KNOWN_PRODUCTION_ARTIFACTS) == set(EXACT_ARTIFACT_DEPARTMENT_MAP.keys())
        for k in ("rights_token", "compliance_token", "rights_claims_token", "power_dmx_token", "sustainability_token"):
            assert k in SAFE_KEYS
        assert classify_artifact_department("green_production_carbon_audit.md").value == "05_Legal_Safety_QC"
        assert classify_artifact_department("power_dmx_sustainability.json").value == "02_Camera_Optics_VP"
        assert classify_artifact_department("rights_claims_manifest.json").value == "05_Legal_Safety_QC"

        # 2. P1 CLI -f all emits all 8 new artifacts + SAFE_KEYS telemetry without [REDACTED]
        run_dir = tmp_path / "pipeline_v224"
        pipe_bundle = DirectorPipeline().run(preset_name="ikea-asmr", output_dir=str(run_dir), dry_run=True, render_video=False)
        tel_raw = (run_dir / "telemetry.json").read_text(encoding="utf-8")
        assert not SECRET_PATTERN.search(tel_raw)
        tel_data = json.loads(tel_raw)
        meta = tel_data["metadata"]
        audit_sum = tel_data["audit_summary"]
        for k in (
            "rights_claims_total_claims",
            "rights_claims_blocked_scenes",
            "rights_claims_buyout_total_usd",
            "rights_claims_compliant",
            "power_dmx_total_kva",
            "power_dmx_phase_imbalance_pct",
            "power_dmx_co2e_kg",
            "power_dmx_dmx_collisions",
            "power_dmx_compliant",
        ):
            assert k in meta and meta[k] != "[REDACTED]"
            assert k in audit_sum and audit_sum[k] != "[REDACTED]"
        ok_chk, errs_chk = verify_bundle_checksums(run_dir)
        assert ok_chk is True and errs_chk == [], f"Checksum error: {errs_chk}"

        all_out = tmp_path / "cli_all_v224"
        assert handle_export(["--preset", "ikea-asmr", "-f", "all", "-o", str(all_out)]) == 0
        expected_dept_map = {
            "rights_claims_manifest.json": "05_Legal_Safety_QC",
            "legal_supers_clearance.csv": "05_Legal_Safety_QC",
            "music_talent_licensing_schedule.csv": "05_Legal_Safety_QC",
            "bla_clearcast_compliance_report.md": "05_Legal_Safety_QC",
            "power_dmx_sustainability.json": "02_Camera_Optics_VP",
            "dmx512_universe_patch.csv": "02_Camera_Optics_VP",
            "power_load_phase_schedule.csv": "02_Camera_Optics_VP",
            "green_production_carbon_audit.md": "05_Legal_Safety_QC",
        }
        vault_manifest = json.loads((all_out / "archive_vault_manifest.json").read_text(encoding="utf-8"))
        entries_by_name = {e["filename"]: e for e in vault_manifest["entries"]}
        for fname, dept in expected_dept_map.items():
            assert (all_out / fname).is_file() and (all_out / fname).stat().st_size > 0
            assert entries_by_name[fname]["vault_department"] == dept
            assert entries_by_name[fname]["present_on_disk"] is True

        # 3. P0 HUD infrastructure: toast z-index >= 10200, registerHudModal, __omniPlayheadListeners, v224 HUDs [$] & [*]
        ikea = get_preset_bible("ikea-asmr")
        v224_hud = build_v224_hud_bundle(ikea)
        assert "v224RightsClaimsModal" in v224_hud["html"]
        assert "v224PowerDmxModal" in v224_hud["html"]

        html_dir = tmp_path / "hud_v224"
        html = compile_storyboard_html(pipe_bundle, html_dir).read_text(encoding="utf-8")
        for marker in (
            'id="v224RightsClaimsModal"',
            'id="btn-v224-rights-claims"',
            'id="v224-rights-claims-svg"',
            'id="v224PowerDmxModal"',
            'id="btn-v224-power-dmx"',
            'id="v224-power-dmx-svg"',
            "toggleV224RightsClaimsHUD",
            "toggleV224PowerDmxHUD",
            "window.registerHudModal",
            "window.__omniPlayheadListeners",
            "window.showToast",
            "z-index: 10200;",
            "'rightsclaims'",
            "'powerdmx'",
        ):
            assert marker in html, f"Missing HTML marker: {marker}"
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html)

        kd_match = re.search(r"window\.addEventListener\(['\"]keydown['\"].*?^\s*\}\);", html, re.DOTALL | re.MULTILINE)
        assert kd_match is not None
        kd_block = kd_match.group(0)
        bound_literals = re.findall(r"e\.key\s*===\s*['\"]([^'\"]+)['\"]", kd_block)
        assert len(bound_literals) == len(set(bound_literals)), f"Duplicate hotkeys: {bound_literals}"
        assert "$" in bound_literals and "*" in bound_literals

        # 4. ProductManagerAgent (>= 48 proposals including PM-FEAT-047 & PM-FEAT-048), Council >= 90.0 across 4 presets, run_doctor()
        pm = ProductManagerAgent()
        proposals = pm.inspect_product(ikea)
        assert len(proposals) >= 48
        assert all(p.status == "implemented" for p in proposals)
        assert {"PM-FEAT-047", "PM-FEAT-048"} <= {p.feature_id for p in proposals}

        orchestrator = ProductCouncilOrchestrator()
        for preset_name in ("ikea-asmr", "sephora-pulse", "sephora-extension-40s", "kinetic-fabric"):
            p_bible = get_preset_bible(preset_name)
            p_dir = tmp_path / f"council_v224_{preset_name}"
            p_bundle = ProductionBundle(bible=p_bible, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[])
            compile_storyboard_html(p_bundle, p_dir)
            export_all_nle_artifacts(p_bible, p_dir, fps=24)
            rep = orchestrator.audit(p_bundle, output_dir=p_dir, auto_heal=True)
            assert rep.version in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
            assert rep.passed is True
            assert rep.critical_findings_count == 0
            assert rep.overall_score >= 90.0

        # 5. run_doctor() passes at v2.24.0/v2.26.0
        doc = run_doctor()
        assert doc.version in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert doc.passed is True
        assert doc.exit_code == 0
        check_names = {c.name for c in doc.checks}
        assert {"ffmpeg_binary", "artifact_telemetry_parity"} <= check_names


# ==============================================================================
# v2.25.0: PM-FEAT-049 (VFX Shot Turnover & ALE), PM-FEAT-050 (Insurance COI & Wrap Variance),
#          Cross-Cutting Parity, Single-Write Checksums, HUD Registration & Product Council
# ==============================================================================
class TestV225VfxTurnoverAndInsuranceWrap:
    """Verifies v2.25.0 PM-FEAT-049, PM-FEAT-050, cross-cutting parity/single-write fixes, and Product Council >= 90.0."""

    def test_pm_feat_049_vfx_turnover_ale_bids_auditor_otio_and_cli(self, tmp_path: Path):
        import csv
        import json
        import re
        from omni_director import (
            DOMAIN_ARCHETYPES,
            MasterVfxTurnoverManifest,
            VfxShotTurnoverSpec,
            compile_clean_omni_prompt,
            get_domain_vfx_turnover_profile,
            heal_omni_scene_prompt,
            hydrate_vfx_turnover_and_insurance_wrap_specs,
            synthesize_custom_bible,
        )
        from omni_director.cli import handle_export
        from omni_director.schemas import CoherenceCheckStatusEnum, CoherenceDomainPairEnum
        from omni_director.tools.otio_coherence import (
            compile_otio_coherence_manifest,
            evaluate_cross_department_coherence,
            reconcile_cross_department_conflicts,
        )
        from omni_director.tools.vfx_turnover import (
            export_vfx_pull_list_ale,
            export_vfx_shotgrid_bids_csv,
            export_vfx_turnover_brief_md,
            export_vfx_turnover_bundle,
            export_vfx_turnover_json,
            format_vfx_turnover_token,
            synthesize_vfx_turnover_manifest,
        )

        # 1. All 6 domain archetypes synthesize calibrated handles, 1001-based pull math, SMPTE, ACEScg, refs & AICP budget
        domain_prompts = {
            "automotive_robotics": "High-speed electric hypercar autonomous robotic assembly line",
            "culinary_asmr": "Artisanal Japanese culinary matcha sifting and ceramic whisk ASMR",
            "luxury_fashion": "Haute couture silk velvet runway parfum atelier campaign",
            "kinetic_action": "Parkour stunt athlete sprinting across neon rooftops",
            "tech_hardware": "Quantum silicon processor wafer cleanroom hardware reveal",
            "architectural_sanctuary": "Biophilic solarpunk bamboo pavilion architectural sanctuary",
        }
        expected_handles = {
            "automotive_robotics": 12,
            "kinetic_action": 12,
            "luxury_fashion": 10,
            "tech_hardware": 10,
            "culinary_asmr": 8,
            "architectural_sanctuary": 8,
        }
        for domain in DOMAIN_ARCHETYPES:
            prof = get_domain_vfx_turnover_profile(domain)
            assert prof["default_handles_frames"] == expected_handles[domain]
            b = synthesize_custom_bible(raw_prompt=domain_prompts[domain])
            hydrate_vfx_turnover_and_insurance_wrap_specs(b)
            assert isinstance(b.master_vfx_turnover, MasterVfxTurnoverManifest)

            manifest = synthesize_vfx_turnover_manifest(b, fps=24.0)
            assert manifest.domain_key == domain
            assert manifest.default_handles_frames == expected_handles[domain]
            assert manifest.total_vfx_shots == len(manifest.shot_specs) >= 1
            assert manifest.within_aicp_vfx_budget is True
            assert manifest.bid_vs_aicp_delta_usd == round(
                manifest.total_vendor_bid_usd - manifest.aicp_vfx_allocation_usd, 2
            )
            for s in manifest.shot_specs:
                assert isinstance(s, VfxShotTurnoverSpec)
                assert s.head_handle_frames == expected_handles[domain]
                assert s.tail_handle_frames == expected_handles[domain]
                assert s.pull_start_frame == 1001
                expected_pull_end = (
                    s.pull_start_frame
                    + (s.cut_out_frame - s.cut_in_frame)
                    + s.head_handle_frames
                    + s.tail_handle_frames
                    - 1
                )
                assert s.pull_end_frame == expected_pull_end
                assert re.match(r"^\d{2}:\d{2}:\d{2}:\d{2}$", s.source_tc_in)
                assert re.match(r"^\d{2}:\d{2}:\d{2}:\d{2}$", s.source_tc_out)
                assert "ACEScg" in s.working_colorspace
                assert s.requires_macbeth_chart is True
                assert s.requires_cleanplate is True
                if domain in ("automotive_robotics", "kinetic_action"):
                    assert s.requires_hdri_dome is True
                    assert s.requires_lidar_scan is True
                    assert s.requires_matchmove_chan is True
                elif domain in ("luxury_fashion", "tech_hardware"):
                    assert s.requires_hdri_dome is True
                    assert s.requires_matchmove_chan is True

        # AICP Section K budget overrun detection
        ikea = get_preset_bible("ikea-asmr")
        over_manifest = synthesize_vfx_turnover_manifest(
            ikea, fps=24.0, domain_profile={"aicp_vfx_allocation_usd": 100.0}
        )
        assert over_manifest.within_aicp_vfx_budget is False
        assert over_manifest.bid_vs_aicp_delta_usd > 0.0

        # 2. ALE, ShotGrid CSV, JSON, MD & bundle exports
        healthy_manifest = synthesize_vfx_turnover_manifest(ikea, fps=24.0)
        ale_text = export_vfx_pull_list_ale(healthy_manifest, fps=24.0)
        assert "Heading" in ale_text
        assert "FIELD_DELIM\tTABS" in ale_text
        assert "Column" in ale_text
        assert "Data" in ale_text
        assert "ACEScg" in ale_text
        data_lines = [ln for ln in ale_text.splitlines() if "\tSH_" in ln or ("\t" in ln and "ACEScg" in ln)]
        assert len(data_lines) == len(healthy_manifest.shot_specs)

        csv_text = export_vfx_shotgrid_bids_csv(healthy_manifest)
        csv_rows = list(csv.DictReader(csv_text.splitlines()))
        assert len(csv_rows) == len(healthy_manifest.shot_specs)
        assert all(r["pull_start_frame"] == "1001" for r in csv_rows)

        json_data = json.loads(export_vfx_turnover_json(healthy_manifest))
        assert json_data["total_vfx_shots"] == len(healthy_manifest.shot_specs)
        assert json_data["within_aicp_vfx_budget"] is True

        md_text = export_vfx_turnover_brief_md(healthy_manifest)
        assert "# VFX Shot Turnover & Vendor Bid Brief" in md_text
        assert "AICP Section K" in md_text

        bundle_dir = tmp_path / "vfx_bundle"
        exported = export_vfx_turnover_bundle(ikea, bundle_dir, fps=24.0)
        expected_files = {
            "vfx_turnover_manifest.json",
            "vfx_pull_list.ale",
            "vfx_shotgrid_bids.csv",
            "vfx_turnover_brief.md",
        }
        assert {p.name for p in exported.values()} == expected_files
        for fpath in exported.values():
            assert fpath.is_file() and fpath.stat().st_size > 0

        # 3. Prompt Auditor: [VFX_TURNOVER: ...] stripping & under-handle (<8f) auto-healing
        sc0 = ikea.scenes[0].model_copy(deep=True)
        bad_shot = sc0.vfx_turnover_spec.model_copy(deep=True)
        bad_shot.head_handle_frames = 4
        bad_shot.tail_handle_frames = 4
        bad_shot.pull_end_frame = bad_shot.pull_start_frame + 10
        bad_shot.vfx_token = format_vfx_turnover_token(bad_shot)
        sc0.vfx_turnover_spec = bad_shot

        audit_fail = audit_omni_scene_prompt(sc0, bible=ikea, auto_heal=False)
        assert audit_fail.details["vfx_turnover_compliant"] is False

        healed_sc, healed_audit = heal_omni_scene_prompt(sc0, bible=ikea)
        assert healed_audit.details["vfx_turnover_compliant"] is True
        assert healed_sc.vfx_turnover_spec.head_handle_frames >= 8
        assert healed_sc.vfx_turnover_spec.tail_handle_frames >= 8
        cut_span = max(24, healed_sc.vfx_turnover_spec.cut_out_frame - healed_sc.vfx_turnover_spec.cut_in_frame)
        assert healed_sc.vfx_turnover_spec.pull_end_frame >= (
            healed_sc.vfx_turnover_spec.pull_start_frame
            + cut_span
            + healed_sc.vfx_turnover_spec.head_handle_frames
            + healed_sc.vfx_turnover_spec.tail_handle_frames
            - 1
        )

        tok = format_vfx_turnover_token(healed_sc.vfx_turnover_spec)
        assert tok.startswith("[VFX_TURNOVER:")
        cleaned = compile_clean_omni_prompt(
            f"Smooth dolly glide across studio floor. {tok} {healthy_manifest.turnover_token}"
        )
        assert "[VFX_TURNOVER:" not in cleaned
        assert "[VFX_TURNOVER_MASTER:" not in cleaned

        # 4. OTIO CHK-08-VFX-TURNOVER-PLATES: pass, auto-reconcile handle mismatch, non-reconcilable severe bid overrun
        otio_man = compile_otio_coherence_manifest(ikea)
        chk08_pass = next(c for c in otio_man.coherence_checks if c.check_id == "CHK-08-VFX-TURNOVER-PLATES")
        assert chk08_pass.status == CoherenceCheckStatusEnum.PASS

        handle_bad_bible = ikea.model_copy(deep=True)
        handle_bad_bible.master_vfx_turnover.shot_specs[0].head_handle_frames = 4
        pre_checks = {c.check_id: c for c in evaluate_cross_department_coherence(handle_bad_bible)}
        chk08_pre = pre_checks["CHK-08-VFX-TURNOVER-PLATES"]
        assert chk08_pre.status == CoherenceCheckStatusEnum.CONFLICT
        assert chk08_pre.auto_reconcilable is True

        reconciled_handles = reconcile_cross_department_conflicts(handle_bad_bible)
        post_checks = {c.check_id: c for c in evaluate_cross_department_coherence(reconciled_handles)}
        assert post_checks["CHK-08-VFX-TURNOVER-PLATES"].status == CoherenceCheckStatusEnum.PASS
        assert reconciled_handles.master_vfx_turnover.shot_specs[0].head_handle_frames >= 8

        bid_over_bible = ikea.model_copy(deep=True)
        bid_over_bible.master_vfx_turnover.total_vendor_bid_usd = 50000.0
        bid_over_bible.master_vfx_turnover.aicp_vfx_allocation_usd = 5000.0
        bid_over_bible.master_vfx_turnover.within_aicp_vfx_budget = False
        bid_reconciled = reconcile_cross_department_conflicts(bid_over_bible)
        bid_checks = {c.check_id: c for c in evaluate_cross_department_coherence(bid_reconciled)}
        chk08_over = bid_checks["CHK-08-VFX-TURNOVER-PLATES"]
        assert chk08_over.pair == CoherenceDomainPairEnum.VFX_TURNOVER_VS_EDITORIAL_AICP
        assert chk08_over.status == CoherenceCheckStatusEnum.CONFLICT
        assert chk08_over.auto_reconcilable is False

        # 5. CLI omni export --format vfx-turnover & granular flags
        cli_dir = tmp_path / "cli_vfx_turnover"
        assert handle_export(["--preset", "ikea-asmr", "--format", "vfx-turnover", "-o", str(cli_dir)]) == 0
        for fname in expected_files:
            assert (cli_dir / fname).is_file() and (cli_dir / fname).stat().st_size > 0

        ale_only_dir = tmp_path / "cli_vfx_ale_only"
        assert handle_export(["--preset", "ikea-asmr", "--format", "vfx-pull-ale", "-o", str(ale_only_dir)]) == 0
        assert (ale_only_dir / "vfx_pull_list.ale").is_file()
        assert len(list(ale_only_dir.iterdir())) == 1

        gran_dir = tmp_path / "cli_vfx_granular"
        assert handle_export([
            "--preset", "ikea-asmr", "--format", "edl",
            "--vfx-turnover-json", "--vfx-pull-ale", "--vfx-bids-csv", "--vfx-turnover-md",
            "-o", str(gran_dir),
        ]) == 0
        for fname in expected_files | {"timeline.edl"}:
            assert (gran_dir / fname).is_file()

    def test_pm_feat_050_insurance_coi_guild_fringe_wrap_variance_auditor_otio_and_cli(self, tmp_path: Path):
        import csv
        import json
        from omni_director import (
            DOMAIN_ARCHETYPES,
            GuildSignatoryUnionEnum,
            InsuranceCoverageTypeEnum,
            MasterInsuranceWrapManifest,
            WrapVarianceStatusEnum,
            compile_clean_omni_prompt,
            get_domain_insurance_wrap_profile,
            hydrate_vfx_turnover_and_insurance_wrap_specs,
            synthesize_custom_bible,
        )
        from omni_director.cli import handle_export
        from omni_director.schemas import CoherenceCheckStatusEnum, CoherenceDomainPairEnum
        from omni_director.tools.insurance_wrap_actuals import (
            VARIANCE_CATEGORIES,
            export_guild_fringe_coi_checklist_md,
            export_insurance_wrap_bundle,
            export_insurance_wrap_json,
            export_wrap_actuals_variance_csv,
            format_insurance_wrap_token,
            synthesize_insurance_wrap_manifest,
        )
        from omni_director.tools.otio_coherence import (
            compile_otio_coherence_manifest,
            evaluate_cross_department_coherence,
            reconcile_cross_department_conflicts,
        )

        # 1. All 6 domain archetypes hydrate cleanly with COI underwriting, guild P&H fringes & 7 variance lines
        domain_prompts = {
            "automotive_robotics": "High-speed electric hypercar autonomous robotic assembly line",
            "culinary_asmr": "Artisanal Japanese culinary matcha sifting and ceramic whisk ASMR",
            "luxury_fashion": "Haute couture silk velvet runway parfum atelier campaign",
            "kinetic_action": "Parkour stunt athlete sprinting across neon rooftops",
            "tech_hardware": "Quantum silicon processor wafer cleanroom hardware reveal",
            "architectural_sanctuary": "Biophilic solarpunk bamboo pavilion architectural sanctuary",
        }
        for domain in DOMAIN_ARCHETYPES:
            prof = get_domain_insurance_wrap_profile(domain)
            assert prof["gl_limit_usd"] >= 2_000_000.0
            b = synthesize_custom_bible(raw_prompt=domain_prompts[domain])
            hydrate_vfx_turnover_and_insurance_wrap_specs(b)
            iw = b.master_insurance_wrap
            assert isinstance(iw, MasterInsuranceWrapManifest)
            assert iw.all_coi_eo_cleared is True
            assert iw.open_coi_blocks_count == 0
            assert [v.category for v in iw.variance_lines] == list(VARIANCE_CATEGORIES)
            assert len(iw.variance_lines) == 7
            unions = {g.union for g in iw.guild_fringes}
            if domain in ("automotive_robotics", "luxury_fashion", "kinetic_action"):
                assert {
                    GuildSignatoryUnionEnum.IATSE_AICP,
                    GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL,
                    GuildSignatoryUnionEnum.DGA_COMMERCIAL,
                } <= unions
            if domain in ("automotive_robotics", "kinetic_action"):
                ptypes = {p.policy_type for p in iw.coi_policies}
                assert {
                    InsuranceCoverageTypeEnum.AVIATION_DRONE_UAV,
                    InsuranceCoverageTypeEnum.STUNT_PYRO_ENDORSEMENT,
                } <= ptypes

        # COI underwriting linked to drone FAA Part 107, JSA holds, C2PA likeness & rights claims
        ikea = get_preset_bible("ikea-asmr")
        risk_bible = ikea.model_copy(deep=True)
        if getattr(risk_bible, "master_drone_flight", None) is not None:
            risk_bible.master_drone_flight.part_107_compliant = False
        if getattr(risk_bible, "master_safety_risk", None) is not None:
            risk_bible.master_safety_risk.open_holds_count = 1
            risk_bible.master_safety_risk.all_hazards_mitigated = False
        if getattr(risk_bible, "master_c2pa_provenance", None) is not None:
            risk_bible.master_c2pa_provenance.all_likeness_consents_verified = False
        if getattr(risk_bible, "master_rights_claims", None) is not None:
            risk_bible.master_rights_claims.blocked_scenes_count = 1
        risk_iw = synthesize_insurance_wrap_manifest(
            risk_bible, domain_profile={"include_drone_uav": True, "include_stunt_pyro": True}
        )
        assert risk_iw.all_coi_eo_cleared is False
        assert risk_iw.open_coi_blocks_count >= 2
        coi_by_type = {p.policy_type: p for p in risk_iw.coi_policies}
        assert coi_by_type[InsuranceCoverageTypeEnum.ERRORS_AND_OMISSIONS_EO].endorsement_cleared is False
        assert coi_by_type[InsuranceCoverageTypeEnum.STUNT_PYRO_ENDORSEMENT].endorsement_cleared is False
        if InsuranceCoverageTypeEnum.AVIATION_DRONE_UAV in coi_by_type and getattr(risk_bible, "master_drone_flight", None) is not None:
            assert coi_by_type[InsuranceCoverageTypeEnum.AVIATION_DRONE_UAV].endorsement_cleared is False

        # Wrap status transitions: UNDER_BUDGET / WITHIN_CONTINGENCY / OVERRUN_HOLD
        under_iw = synthesize_insurance_wrap_manifest(ikea)
        assert under_iw.wrap_status == WrapVarianceStatusEnum.UNDER_BUDGET
        within_iw = synthesize_insurance_wrap_manifest(
            ikea, domain_profile={"dpr_delay_cost_usd": 28000.0}
        )
        assert within_iw.wrap_status == WrapVarianceStatusEnum.WITHIN_CONTINGENCY
        assert 0.0 < within_iw.net_variance_pct <= within_iw.contingency_buffer_pct
        overrun_iw = synthesize_insurance_wrap_manifest(
            ikea, domain_profile={"actual_cost_multiplier": 1.35, "base_prod_drift_pct": 25.0}
        )
        assert overrun_iw.wrap_status == WrapVarianceStatusEnum.OVERRUN_HOLD

        # 2. JSON, CSV, MD & bundle exports
        json_data = json.loads(export_insurance_wrap_json(under_iw))
        assert json_data["all_coi_eo_cleared"] is True
        assert len(json_data["variance_lines"]) == 7

        csv_rows = list(csv.DictReader(export_wrap_actuals_variance_csv(under_iw).splitlines()))
        assert len(csv_rows) == 8  # 7 categories + TOTAL
        assert csv_rows[-1]["category"] == "TOTAL"

        md_text = export_guild_fringe_coi_checklist_md(under_iw)
        assert "# Production Insurance COI, Guild Fringe & Wrap Variance Report" in md_text
        assert "7-Category Wrap Actuals vs AICP Budget Variance" in md_text

        bundle_dir = tmp_path / "insurance_wrap_bundle"
        exported = export_insurance_wrap_bundle(ikea, bundle_dir)
        expected_files = {
            "insurance_wrap_manifest.json",
            "wrap_actuals_variance.csv",
            "guild_fringe_coi_checklist.md",
        }
        assert {p.name for p in exported.values()} == expected_files
        for fpath in exported.values():
            assert fpath.is_file() and fpath.stat().st_size > 0

        # 3. Prompt Auditor: [INSURANCE_WRAP: ...] stripping & OVERRUN_HOLD / uncleared COI failure
        tok = format_insurance_wrap_token(under_iw)
        assert tok.startswith("[INSURANCE_WRAP:")
        cleaned = compile_clean_omni_prompt(f"Warm tungsten tabletop key light. {tok}")
        assert "[INSURANCE_WRAP:" not in cleaned

        bad_iw_bible = ikea.model_copy(deep=True)
        bad_iw_bible.master_insurance_wrap = overrun_iw
        audit_fail = audit_omni_scene_prompt(bad_iw_bible.scenes[0], bible=bad_iw_bible, auto_heal=False)
        assert audit_fail.details["insurance_wrap_compliant"] is False

        # 4. OTIO CHK-09-INSURANCE-WRAP-VARIANCE: pass & non-reconcilable hold on OVERRUN_HOLD / uncleared COI
        otio_ok = compile_otio_coherence_manifest(ikea)
        chk09_ok = next(c for c in otio_ok.coherence_checks if c.check_id == "CHK-09-INSURANCE-WRAP-VARIANCE")
        assert chk09_ok.status == CoherenceCheckStatusEnum.PASS

        hold_bible = ikea.model_copy(deep=True)
        hold_bible.master_insurance_wrap = overrun_iw
        hold_reconciled = reconcile_cross_department_conflicts(hold_bible)
        hold_checks = {c.check_id: c for c in evaluate_cross_department_coherence(hold_reconciled)}
        chk09_over = hold_checks["CHK-09-INSURANCE-WRAP-VARIANCE"]
        assert chk09_over.pair == CoherenceDomainPairEnum.INSURANCE_WRAP_VS_RISK_BUDGET
        assert chk09_over.status == CoherenceCheckStatusEnum.CONFLICT
        assert chk09_over.auto_reconcilable is False

        coi_hold_bible = ikea.model_copy(deep=True)
        coi_hold_bible.master_insurance_wrap = risk_iw
        coi_checks = {c.check_id: c for c in evaluate_cross_department_coherence(coi_hold_bible)}
        chk09_coi = coi_checks["CHK-09-INSURANCE-WRAP-VARIANCE"]
        assert chk09_coi.status == CoherenceCheckStatusEnum.CONFLICT
        assert chk09_coi.auto_reconcilable is False

        # 5. CLI omni export --format insurance-wrap & granular flags
        cli_dir = tmp_path / "cli_insurance_wrap"
        assert handle_export(["--preset", "ikea-asmr", "--format", "insurance-wrap", "-o", str(cli_dir)]) == 0
        for fname in expected_files:
            assert (cli_dir / fname).is_file() and (cli_dir / fname).stat().st_size > 0

        csv_only_dir = tmp_path / "cli_wrap_csv_only"
        assert handle_export(["--preset", "ikea-asmr", "--format", "wrap-actuals-csv", "-o", str(csv_only_dir)]) == 0
        assert (csv_only_dir / "wrap_actuals_variance.csv").is_file()
        assert len(list(csv_only_dir.iterdir())) == 1

        gran_dir = tmp_path / "cli_wrap_granular"
        assert handle_export([
            "--preset", "ikea-asmr", "--format", "edl",
            "--insurance-wrap-json", "--wrap-actuals-csv", "--coi-fringe-md",
            "-o", str(gran_dir),
        ]) == 0
        for fname in expected_files | {"timeline.edl"}:
            assert (gran_dir / fname).is_file()

    def test_v225_cross_cutting_parity_single_write_huds_doctor_and_council_50_features(self, tmp_path: Path):
        import hashlib
        import json
        import re
        import omni_director
        from omni_director import (
            ProductCouncilOrchestrator,
            ProductManagerAgent,
            compile_storyboard_html,
            export_all_nle_artifacts,
            run_doctor,
            verify_bundle_checksums,
        )
        from omni_director.cli import handle_council, handle_export, main as cli_main
        from omni_director.telemetry import (
            DISCOVERABLE_ARTIFACT_EXTENSIONS,
            KNOWN_PRODUCTION_ARTIFACTS,
            SAFE_KEYS,
            SECRET_PATTERN,
        )
        from omni_director.tools.archive_vault import EXACT_ARTIFACT_DEPARTMENT_MAP, classify_artifact_department
        from omni_director.tools.html_hud_v221 import build_v221_hud_bundle
        from omni_director.tools.html_hud_v222 import build_v222_hud_bundle
        from omni_director.tools.html_hud_v223 import build_v223_hud_bundle
        from omni_director.tools.html_hud_v224 import build_v224_hud_bundle
        from omni_director.tools.html_hud_v225 import build_v225_hud_bundle

        assert omni_director.__version__ in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")

        # 1. EXACT_ARTIFACT_DEPARTMENT_MAP vs KNOWN_PRODUCTION_ARTIFACTS 100% parity, .ale extension, & SAFE_KEYS
        assert set(KNOWN_PRODUCTION_ARTIFACTS) == set(EXACT_ARTIFACT_DEPARTMENT_MAP.keys())
        assert ".ale" in DISCOVERABLE_ARTIFACT_EXTENSIONS
        expected_dept_map = {
            "vfx_turnover_manifest.json": "03_Color_VFX_HDR",
            "vfx_pull_list.ale": "03_Color_VFX_HDR",
            "vfx_shotgrid_bids.csv": "03_Color_VFX_HDR",
            "vfx_turnover_brief.md": "03_Color_VFX_HDR",
            "insurance_wrap_manifest.json": "05_Legal_Safety_QC",
            "wrap_actuals_variance.csv": "05_Legal_Safety_QC",
            "guild_fringe_coi_checklist.md": "05_Legal_Safety_QC",
        }
        for fname, dept in expected_dept_map.items():
            assert fname in KNOWN_PRODUCTION_ARTIFACTS
            assert classify_artifact_department(fname).value == dept

        required_safe_keys = (
            "rights_claims_token",
            "power_dmx_token",
            "vfx_turnover_token",
            "vfx_total_shots",
            "vfx_total_mandays",
            "vfx_vendor_bid_usd",
            "insurance_wrap_token",
            "coi_policies_cleared",
            "wrap_actual_committed_usd",
            "wrap_variance_pct",
            "wrap_status",
        )
        for k in required_safe_keys:
            assert k in SAFE_KEYS

        run_dir = tmp_path / "pipeline_v225"
        pipe_bundle = DirectorPipeline().run(preset_name="ikea-asmr", output_dir=str(run_dir), dry_run=True, render_video=False)
        tel_raw = (run_dir / "telemetry.json").read_text(encoding="utf-8")
        assert not SECRET_PATTERN.search(tel_raw)
        tel_data = json.loads(tel_raw)
        meta = tel_data["metadata"]
        audit_sum = tel_data["audit_summary"]
        for k in required_safe_keys:
            assert k in meta and meta[k] != "[REDACTED]" and str(meta[k]) != ""
            assert k in audit_sum and audit_sum[k] != "[REDACTED]"
        ok_chk, errs_chk = verify_bundle_checksums(run_dir)
        assert ok_chk is True and errs_chk == [], f"Checksum error: {errs_chk}"

        all_out = tmp_path / "cli_all_v225"
        assert handle_export(["--preset", "ikea-asmr", "-f", "all", "-o", str(all_out)]) == 0
        vault_manifest = json.loads((all_out / "archive_vault_manifest.json").read_text(encoding="utf-8"))
        entries_by_name = {e["filename"]: e for e in vault_manifest["entries"]}
        for fname, dept in expected_dept_map.items():
            assert (all_out / fname).is_file() and (all_out / fname).stat().st_size > 0
            assert entries_by_name[fname]["vault_department"] == dept
            assert entries_by_name[fname]["present_on_disk"] is True

        # 2. Single-write production_bundle.json & telemetry.json checksum parity in omni council and omni --export-nle --council
        council_dir = tmp_path / "single_write_council"
        assert handle_council(["--preset", "ikea-asmr", "--output-dir", str(council_dir)]) == 0
        ok_c, errs_c = verify_bundle_checksums(council_dir)
        assert ok_c is True and errs_c == [], f"omni council checksum parity failed: {errs_c}"
        council_bundle_json = json.loads((council_dir / "production_bundle.json").read_text(encoding="utf-8"))
        assert council_bundle_json["council_report"] is not None
        assert council_bundle_json["council_report"]["overall_score"] >= 90.0
        council_tel = json.loads((council_dir / "telemetry.json").read_text(encoding="utf-8"))
        actual_bundle_sha = hashlib.sha256((council_dir / "production_bundle.json").read_bytes()).hexdigest()
        assert council_tel["artifact_checksums"]["production_bundle.json"] == actual_bundle_sha

        nle_council_dir = tmp_path / "single_write_export_nle_council"
        assert cli_main(["--preset", "ikea-asmr", "--export-nle", "--council", "-o", str(nle_council_dir)]) == 0
        ok_nc, errs_nc = verify_bundle_checksums(nle_council_dir)
        assert ok_nc is True and errs_nc == [], f"omni --export-nle --council checksum parity failed: {errs_nc}"
        nc_bundle_json = json.loads((nle_council_dir / "production_bundle.json").read_text(encoding="utf-8"))
        assert nc_bundle_json["council_report"] is not None
        assert nc_bundle_json["council_report"]["overall_score"] >= 90.0
        nc_tel = json.loads((nle_council_dir / "telemetry.json").read_text(encoding="utf-8"))
        actual_nc_sha = hashlib.sha256((nle_council_dir / "production_bundle.json").read_bytes()).hexdigest()
        assert nc_tel["artifact_checksums"]["production_bundle.json"] == actual_nc_sha

        # 3. build_v225_hud_bundle, window.registerHudModal in v221..v225, __omniPlayheadListeners, dept counts, zero alerts/duplicate hotkeys
        ikea = get_preset_bible("ikea-asmr")
        for fn in (
            build_v221_hud_bundle,
            build_v222_hud_bundle,
            build_v223_hud_bundle,
            build_v224_hud_bundle,
            build_v225_hud_bundle,
        ):
            hud_res = fn(ikea)
            assert "window.registerHudModal" in hud_res["js"], f"Missing window.registerHudModal in {fn.__name__}"

        v225_hud = build_v225_hud_bundle(ikea)
        assert "v225VfxTurnoverModal" in v225_hud["html"]
        assert "v225InsuranceWrapModal" in v225_hud["html"]

        html_dir = tmp_path / "hud_v225"
        html = compile_storyboard_html(pipe_bundle, html_dir).read_text(encoding="utf-8")
        for marker in (
            'id="v225VfxTurnoverModal"',
            'id="v225InsuranceWrapModal"',
            'id="v225-vfx-timeline-svg"',
            'id="v225-wrap-variance-svg"',
            'id="btn-v225-vfx-turnover"',
            'id="btn-v225-insurance-wrap"',
            "toggleV225VfxTurnoverHUD",
            "toggleV225InsuranceWrapHUD",
            "window.registerHudModal",
            "window.__omniPlayheadListeners",
            "'vfxturnover'",
            "'insurancewrap'",
        ):
            assert marker in html, f"Missing HTML marker: {marker}"
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html)

        group_blocks = re.findall(
            r'<span class="dept-count">(\d+)</span>.*?<div class="dept-tray[^"]*"[^>]*>(.*?)</div>',
            html,
            re.DOTALL,
        )
        assert len(group_blocks) >= 5
        for badge_str, tray_html in group_blocks:
            button_count = len(re.findall(r"<button\b", tray_html))
            assert int(badge_str) == button_count, f"Badge {badge_str} != launcher count {button_count}"

        kd_match = re.search(r"window\.addEventListener\(['\"]keydown['\"].*?^\s*\}\);", html, re.DOTALL | re.MULTILINE)
        assert kd_match is not None
        kd_block = kd_match.group(0)
        bound_literals = re.findall(r"e\.key\s*===\s*['\"]([^'\"]+)['\"]", kd_block)
        assert len(bound_literals) == len(set(bound_literals)), f"Duplicate hotkeys: {bound_literals}"
        assert "!" in bound_literals and "_" in bound_literals

        # 4. ProductManagerAgent (>= 50 proposals including PM-FEAT-049 & PM-FEAT-050), Council >= 90.0 across 4 presets, run_doctor()
        pm = ProductManagerAgent()
        proposals = pm.inspect_product(ikea)
        assert len(proposals) >= 50
        assert all(p.status == "implemented" for p in proposals)
        assert {"PM-FEAT-049", "PM-FEAT-050"}.issubset({p.feature_id for p in proposals})

        orchestrator = ProductCouncilOrchestrator()
        for preset_name in ("ikea-asmr", "sephora-pulse", "sephora-extension-40s", "kinetic-fabric"):
            p_bible = get_preset_bible(preset_name)
            p_dir = tmp_path / f"council_v225_{preset_name}"
            p_bundle = ProductionBundle(bible=p_bible, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[])
            compile_storyboard_html(p_bundle, p_dir)
            export_all_nle_artifacts(p_bible, p_dir, fps=24)
            rep = orchestrator.audit(p_bundle, output_dir=p_dir, auto_heal=True)
            assert rep.version in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
            assert rep.passed is True
            assert rep.critical_findings_count == 0
            assert rep.overall_score >= 90.0

        doc = run_doctor()
        assert doc.version in ("2.25.0", "2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert doc.passed is True
        assert doc.exit_code == 0
        check_names = {c.name for c in doc.checks}
        assert {"ffmpeg_binary", "artifact_telemetry_parity"} <= check_names


# ==============================================================================
# v2.26.0: P0 Cross-Module Fixes, PM-FEAT-051 (Online Editorial Conform & VAST 4.2),
#          PM-FEAT-052 (Brand Safety Guardrails & Revision Patch Engine),
#          Telemetry Parity, HUD v2.26.0, Doctor & Product Council
# ==============================================================================
class TestV226EditorialConformAndBrandRevision:
    """Verifies v2.26.0 P0 fixes, PM-FEAT-051, PM-FEAT-052, HUD v2.26.0, telemetry, doctor & Council."""

    def test_v226_p0_cross_module_fixes(self, tmp_path: Path, monkeypatch):
        import json
        import xml.etree.ElementTree as ET
        from omni_director import compile_storyboard_html
        from omni_director.schemas import (
            HdrMetadataSpec,
            HdrStandard,
            HdrTransferFunction,
            ColorVolumeGamut,
            ProductionBundle,
            TakeQaScorecardSpec,
        )
        from omni_director.telemetry import SECRET_PATTERN
        from omni_director.tools import html_hud_v225
        from omni_director.tools.archive_vault import export_archive_vault_bundle
        from omni_director.tools.insurance_wrap_actuals import VARIANCE_CATEGORIES
        from omni_director.tools.nle_export import export_cmx3600_edl, export_fcpxml
        from omni_director.tools.omni_video import GeminiOmniVideoEngine
        from omni_director.tools.otio_coherence import reconcile_cross_department_conflicts

        # 1. html_hud_v225 uses insurance_wrap_actuals & fallback matches P&H rates (18.5, 15.0, 19.0) + 7 VARIANCE_CATEGORIES
        ikea = get_preset_bible("ikea-asmr")
        state_live = html_hud_v225.synthesize_v225_insurance_wrap_state(ikea)
        assert len(state_live["variance_lines"]) == 7
        monkeypatch.setattr(html_hud_v225, "_lazy_compile_insurance_wrap", lambda _b: {})
        raw_minimal = {"project_title": "Fallback Spot", "domain_archetype": "kinetic_action", "scenes": [{"scene_index": 1}]}
        state_fb = html_hud_v225.synthesize_v225_insurance_wrap_state(raw_minimal)
        ph_rates = {g["union"]: g["pension_health_rate_pct"] for g in state_fb["guild_fringes"]}
        assert ph_rates["DGA_COMMERCIAL"] == 18.5
        assert ph_rates["IATSE_AICP"] == 15.0
        assert ph_rates["SAG_AFTRA_COMMERCIAL"] == 19.0
        assert [v["category"] for v in state_fb["variance_lines"]] == list(VARIANCE_CATEGORIES)

        # 2. OTIO reconciliation refreshes master_insurance_wrap when VFX/rights specs mutate
        from omni_director.agents.agent import _backfill_production_specs
        mut_bible = ikea.model_copy(deep=True)
        old_vfx_actual = next(
            ln.actual_committed_usd
            for ln in mut_bible.master_insurance_wrap.variance_lines
            if ln.category == "VFX_VENDOR_TURNOVER"
        )
        mut_bible.master_vfx_turnover.total_vendor_bid_usd = round(
            float(mut_bible.master_vfx_turnover.total_vendor_bid_usd) + 4250.0, 2
        )
        mut_bible.master_vfx_turnover.shot_specs[0].head_handle_frames = 2
        mut_bible.master_otio_coherence = None
        _backfill_production_specs(mut_bible, "culinary_asmr")
        new_vfx_actual = next(
            ln.actual_committed_usd
            for ln in mut_bible.master_insurance_wrap.variance_lines
            if ln.category == "VFX_VENDOR_TURNOVER"
        )
        assert new_vfx_actual > old_vfx_actual

        # 3. compile_storyboard_html sets non-empty storyboard_html_path inside production_bundle.json
        bundle_dir = tmp_path / "html_path_check"
        test_bundle = ProductionBundle(bible=ikea, storyboard_html_path="", bundle_json_path="", visual_plates={}, audit_reports=[])
        html_out = compile_storyboard_html(test_bundle, bundle_dir)
        assert html_out.is_file()
        persisted_bundle = json.loads((bundle_dir / "production_bundle.json").read_text(encoding="utf-8"))
        assert persisted_bundle["storyboard_html_path"] == str(html_out)
        assert persisted_bundle["storyboard_html_path"] != ""

        # 4. SECRET_PATTERN does not match "risk-free returns" while matching "sk-secret123"
        assert SECRET_PATTERN.search("Guaranteed risk-free returns on kitchen storage") is None
        assert SECRET_PATTERN.search("token=sk-secret123") is not None

        # 5. nle_export EDL promoted take clip resolution + ffoa_offset_sec=3600.0 + FCPXML 9:16 & HDR colorSpace
        nle_bible = ikea.model_copy(deep=True)
        if nle_bible.master_render_jobs and nle_bible.master_render_jobs.jobs:
            job1 = nle_bible.master_render_jobs.jobs[0]
            job1.take_scorecards = [
                TakeQaScorecardSpec(
                    take_id="TAKE_HERO_B",
                    scene_index=1,
                    seed=101,
                    overall_qa_score=97.5,
                    promoted_hero=True,
                )
            ]
        edl_ffoa = export_cmx3600_edl(nle_bible, fps=24, ffoa_offset_sec=3600.0)
        assert "01:00:00:00" in edl_ffoa
        assert "TAKE_HERO_B" in edl_ffoa

        vert_hdr_bible = ikea.model_copy(deep=True)
        vert_hdr_bible.aspect_ratio = AspectRatio.RATIO_9_16
        vert_hdr_bible.master_hdr_spec = HdrMetadataSpec(
            standard=HdrStandard.HDR10_STATIC,
            transfer_function=HdrTransferFunction.SMPTE_ST_2084_PQ,
            target_gamut=ColorVolumeGamut.BT_2020,
        )
        fcpxml_text = export_fcpxml(vert_hdr_bible, fps=24)
        fcpxml_root = ET.fromstring(fcpxml_text)
        fmt_el = fcpxml_root.find(".//format")
        assert fmt_el is not None
        assert fmt_el.attrib["width"] == "1080" and fmt_el.attrib["height"] == "1920"
        assert "Rec. 2020 PQ" in fmt_el.attrib["colorSpace"]

        # 6. omni_video._execute_live_omni_render bounded polling with mock client (poll_max_attempts=3)
        class _FakeInteractions:
            def __init__(self):
                self.get_calls = 0

            def create(self, **_kwargs):
                return {"id": "int-001", "status": "in_progress"}

            def get(self, _interaction_id):
                self.get_calls += 1
                if self.get_calls >= 2:
                    return {"id": "int-001", "status": "completed", "outputs": [{"video_uri": "gs://omni/sc1.mp4"}]}
                return {"id": "int-001", "status": "in_progress"}

        class _FakeClient:
            def __init__(self):
                self.interactions = _FakeInteractions()

        fake_client = _FakeClient()
        single_scene_bible = ikea.model_copy(deep=True)
        single_scene_bible.scenes = [single_scene_bible.scenes[0]]
        engine = GeminiOmniVideoEngine()
        live_res = engine._execute_live_omni_render(
            single_scene_bible,
            poll_max_attempts=3,
            poll_interval_sec=0.0,
            sleep_fn=lambda _s: None,
            client=fake_client,
        )
        assert len(live_res) == 1
        assert live_res[0]["status"] == "completed"
        assert live_res[0]["poll_attempts"] == 2
        assert live_res[0]["rendered_video_uri"] == "gs://omni/sc1.mp4"

        # 7. archive_vault.export_archive_vault_bundle(..., stage_payload=True) stages bagit_payload/data/<dept>/...
        vault_dir = tmp_path / "vault_staged"
        vault_dir.mkdir(parents=True, exist_ok=True)
        (vault_dir / "timeline.edl").write_text(edl_ffoa, encoding="utf-8")
        vault_bible = ikea.model_copy(deep=True)
        vault_bible.master_archive_vault = None
        export_archive_vault_bundle(vault_bible, vault_dir, stage_payload=True)
        staged_edl = vault_dir / "bagit_payload" / "data" / "01_Editorial_Timelines" / "timeline.edl"
        assert staged_edl.is_file()
        assert (vault_dir / "bagit_payload" / "tagmanifest-sha256.txt").is_file()

    def test_pm_feat_051_editorial_conform_vast_edl_auditor_otio_and_cli(self, tmp_path: Path):
        import csv
        import json
        import xml.etree.ElementTree as ET
        from omni_director import (
            DOMAIN_ARCHETYPES,
            MasterEditorialConformManifest,
            SceneConformLockSpec,
            compile_clean_omni_prompt,
            get_domain_editorial_conform_profile,
            heal_omni_scene_prompt,
            hydrate_editorial_conform_and_brand_revision_specs,
            synthesize_custom_bible,
        )
        from omni_director.cli import handle_export
        from omni_director.schemas import CoherenceCheckStatusEnum, CoherenceDomainPairEnum, ConformCheckStatusEnum
        from omni_director.tools.editorial_conform import (
            export_editorial_conform_bundle,
            export_vast_4_2_xml,
            format_editorial_conform_token,
            synthesize_editorial_conform_manifest,
        )
        from omni_director.tools.otio_coherence import (
            compile_otio_coherence_manifest,
            evaluate_cross_department_coherence,
            reconcile_cross_department_conflicts,
        )

        # 1. All 6 domain archetypes calibrate cleanly
        domain_prompts = {
            "automotive_robotics": "High-speed electric hypercar autonomous robotic assembly line",
            "culinary_asmr": "Artisanal Japanese culinary matcha sifting and ceramic whisk ASMR",
            "luxury_fashion": "Haute couture silk velvet runway parfum atelier campaign",
            "kinetic_action": "Parkour stunt athlete sprinting across neon rooftops",
            "tech_hardware": "Quantum silicon processor wafer cleanroom hardware reveal",
            "architectural_sanctuary": "Biophilic solarpunk bamboo pavilion architectural sanctuary",
        }
        for domain in DOMAIN_ARCHETYPES:
            prof = get_domain_editorial_conform_profile(domain)
            assert prof["destinations"]
            b = synthesize_custom_bible(raw_prompt=domain_prompts[domain])
            hydrate_editorial_conform_and_brand_revision_specs(b)
            assert isinstance(b.master_editorial_conform, MasterEditorialConformManifest)
            ec = b.master_editorial_conform
            assert ec.head_slate_tc == "00:59:50:00"
            assert ec.two_pop_tc == "00:59:58:00"
            assert ec.ffoa_tc == "01:00:00:00"
            assert ec.conform_locked is True
            assert ec.max_drift_frames == 0
            assert ec.timecode_offsets[0].nle_tc_in == "00:00:00:00"
            assert ec.timecode_offsets[0].ffoa_tc_in == "01:00:00:00"
            assert ec.timecode_offsets[0].vfx_pull_start_frame == 1001
            assert len(ec.mezzanine_profiles) >= 2
            assert len(ec.vast_beacons) >= 4

        # 2. Drift detection & OTIO CHK-10 reconciliation
        ikea = get_preset_bible("ikea-asmr")
        drifted = ikea.model_copy(deep=True)
        drifted.master_editorial_conform.max_drift_frames = 6
        drifted.master_editorial_conform.conform_locked = False
        drifted.master_editorial_conform.scene_locks[0].frame_delta = 6
        drifted.master_editorial_conform.scene_locks[0].conform_status = ConformCheckStatusEnum.DRIFT_BLOCKED
        checks_bad = evaluate_cross_department_coherence(drifted)
        chk10_bad = next(c for c in checks_bad if c.pair == CoherenceDomainPairEnum.EDITORIAL_CONFORM_VS_VFX_QC_TIMECODE)
        assert chk10_bad.status == CoherenceCheckStatusEnum.CONFLICT

        reconciled = reconcile_cross_department_conflicts(drifted)
        otio_fixed = compile_otio_coherence_manifest(reconciled, auto_reconcile=True)
        chk10_ok = next(c for c in otio_fixed.coherence_checks if c.pair == CoherenceDomainPairEnum.EDITORIAL_CONFORM_VS_VFX_QC_TIMECODE)
        assert chk10_ok.status == CoherenceCheckStatusEnum.PASS
        assert reconciled.master_editorial_conform.conform_locked is True
        assert reconciled.master_editorial_conform.max_drift_frames == 0

        # 3. Valid VAST 4.2 XML, FFOA EDL, 5-file bundle export
        vast_xml = export_vast_4_2_xml(ikea)
        vast_root = ET.fromstring(vast_xml)
        assert vast_root.tag == "VAST"
        assert vast_root.attrib.get("version") == "4.2"

        ec_dir = tmp_path / "ec_bundle"
        exported = export_editorial_conform_bundle(ikea, ec_dir, fps=24)
        expected_ec_files = {
            "editorial_conform_manifest.json",
            "vast_4_2_ad_tag.xml",
            "conform_reconciliation_edl.edl",
            "channel_trafficking_matrix.csv",
            "editorial_conform_brief.md",
        }
        assert {p.name for p in exported.values()} == expected_ec_files
        for p in exported.values():
            assert p.is_file() and p.stat().st_size > 0
        edl_txt = exported["conform_reconciliation_edl"].read_text(encoding="utf-8")
        assert "00:59:50:00" in edl_txt and "00:59:58:00" in edl_txt and "01:00:00:00" in edl_txt
        csv_rows = list(csv.DictReader(exported["channel_trafficking_csv"].read_text(encoding="utf-8").splitlines()))
        assert len(csv_rows) == len(ikea.master_editorial_conform.mezzanine_profiles)

        # 4. Prompt Auditor [CONFORM_LOCK: ...] heal & strip
        sc_drift = ikea.scenes[0].model_copy(deep=True)
        sc_drift.conform_lock_spec = SceneConformLockSpec(
            scene_number=1,
            nle_duration_frames=192,
            vfx_cut_frames=180,
            audio_stem_frames=192,
            frame_delta=12,
            conform_status=ConformCheckStatusEnum.DRIFT_BLOCKED,
        )
        audit_drift = audit_omni_scene_prompt(sc_drift, bible=drifted)
        assert audit_drift.conform_lock_compliant is False
        healed_ec = heal_omni_scene_prompt(sc_drift, bible=drifted)
        assert healed_ec.passed
        assert healed_ec.audit.conform_lock_compliant is True
        assert "[CONFORM_LOCK:" in healed_ec.healed_prompt
        assert "[CONFORM_LOCK:" not in compile_clean_omni_prompt(healed_ec.healed_prompt)

        # 5. CLI --export-editorial-conform, --format vast-xml, --format conform-edl
        cli_ec_dir = tmp_path / "cli_ec_bundle"
        assert handle_export(["--preset", "ikea-asmr", "--export-editorial-conform", "-o", str(cli_ec_dir)]) == 0
        for fname in expected_ec_files:
            assert (cli_ec_dir / fname).is_file()
        cli_vast_dir = tmp_path / "cli_vast"
        assert handle_export(["--preset", "ikea-asmr", "--format", "vast-xml", "-o", str(cli_vast_dir)]) == 0
        assert ET.fromstring((cli_vast_dir / "vast_4_2_ad_tag.xml").read_text(encoding="utf-8")).tag == "VAST"
        cli_edl_dir = tmp_path / "cli_conform_edl"
        assert handle_export(["--preset", "ikea-asmr", "--format", "conform-edl", "-o", str(cli_edl_dir)]) == 0
        assert "01:00:00:00" in (cli_edl_dir / "conform_reconciliation_edl.edl").read_text(encoding="utf-8")

    def test_pm_feat_052_brand_safety_delta_e_patches_otio_and_cli(self, tmp_path: Path):
        import json
        from omni_director import (
            DOMAIN_ARCHETYPES,
            MasterBrandRevisionManifest,
            compile_clean_omni_prompt,
            get_domain_brand_guardrail_profile,
            heal_omni_scene_prompt,
            hydrate_editorial_conform_and_brand_revision_specs,
            synthesize_custom_bible,
        )
        from omni_director.cli import handle_export, main as cli_main
        from omni_director.schemas import (
            BrandGuidelineRuleSpec,
            BrandRuleCategoryEnum,
            BrandSafetySeverityEnum,
            CoherenceCheckStatusEnum,
            CoherenceDomainPairEnum,
            PatchStatusEnum,
            RevisionPatchOperationSpec,
            RevisionPatchTargetEnum,
        )
        from omni_director.tools.brand_revision_engine import (
            apply_revision_patches,
            compute_hex_delta_e,
            evaluate_brand_safety_guardrails,
            export_brand_revision_bundle,
            parse_review_notes_to_patches,
            synthesize_brand_revision_manifest,
        )
        from omni_director.tools.otio_coherence import evaluate_cross_department_coherence

        # 1. All 6 domain archetypes calibrate cleanly
        domain_prompts = {
            "automotive_robotics": "High-speed electric hypercar autonomous robotic assembly line",
            "culinary_asmr": "Artisanal Japanese culinary matcha sifting and ceramic whisk ASMR",
            "luxury_fashion": "Haute couture silk velvet runway parfum atelier campaign",
            "kinetic_action": "Parkour stunt athlete sprinting across neon rooftops",
            "tech_hardware": "Quantum silicon processor wafer cleanroom hardware reveal",
            "architectural_sanctuary": "Biophilic solarpunk bamboo pavilion architectural sanctuary",
        }
        for domain in DOMAIN_ARCHETYPES:
            prof = get_domain_brand_guardrail_profile(domain)
            assert prof["max_delta_e"] > 0.0
            b = synthesize_custom_bible(raw_prompt=domain_prompts[domain])
            hydrate_editorial_conform_and_brand_revision_specs(b)
            assert isinstance(b.master_brand_revision, MasterBrandRevisionManifest)
            assert b.master_brand_revision.brand_safety_score >= 95.0
            assert b.master_brand_revision.blocking_violations_count == 0

        # 2. CIEDE2000 Delta-E calculation & violation detection
        assert compute_hex_delta_e("#D4AF37", "#D4AF37") == 0.0
        assert compute_hex_delta_e("#D4AF37", "#D5B038") < 2.0
        assert compute_hex_delta_e("#000000", "#FFFFFF") > 90.0

        ikea = get_preset_bible("ikea-asmr")
        bad_bible = ikea.model_copy(deep=True)
        bad_bible.scenes[0].omni_prose_prompt += " Built with unbreakable bamboo panels."
        clash_rule = BrandGuidelineRuleSpec(
            rule_id="BR-CLASH",
            category=BrandRuleCategoryEnum.PALETTE_DELTA_E,
            max_delta_e=3.5,
            primary_brand_hex="#FF00FF",
        )
        term_rule = BrandGuidelineRuleSpec(
            rule_id="BR-TERMS",
            category=BrandRuleCategoryEnum.FORBIDDEN_TERM,
            forbidden_terms=["unbreakable"],
        )
        score_bad, blocks_bad, _rules, viols_bad = evaluate_brand_safety_guardrails(
            bad_bible, brand_rules=[clash_rule, term_rule]
        )
        assert blocks_bad == 2
        assert score_bad < 75.0
        assert all(v.severity == BrandSafetySeverityEnum.VIOLATION_BLOCK for v in viols_bad)

        # OTIO CHK-11 conflict on blocking brand violations
        bad_manifest = synthesize_brand_revision_manifest(bad_bible, brand_rules=[term_rule])
        bad_bible.master_brand_revision = bad_manifest
        chk11_bad = next(
            c for c in evaluate_cross_department_coherence(bad_bible)
            if c.pair == CoherenceDomainPairEnum.BRAND_GUARDRAIL_VS_REVIEW_PATCH_SYNC
        )
        assert chk11_bad.status == CoherenceCheckStatusEnum.CONFLICT

        # 3. Prompt Auditor deduction + [BRAND_GUARD: ...] heal & strip
        audit_bad = audit_omni_scene_prompt(bad_bible.scenes[0], bible=bad_bible)
        assert audit_bad.passed is False
        assert audit_bad.brand_guard_compliant is False
        healed_br = heal_omni_scene_prompt(bad_bible.scenes[0], bible=bad_bible)
        assert healed_br.passed is True
        assert healed_br.audit.score >= 90.0
        assert healed_br.audit.brand_guard_compliant is True
        assert "[BRAND_GUARD:" in healed_br.healed_prompt
        assert "[BRAND_GUARD:" not in compile_clean_omni_prompt(healed_br.healed_prompt)

        # 4. parse_review_notes_to_patches & apply_revision_patches(..., rehydrate=True) blast radius + OTIO CHK-11 pass
        proposed_ops = parse_review_notes_to_patches(ikea)
        assert len(proposed_ops) >= 1
        duration_patch = RevisionPatchOperationSpec(
            patch_id="PATCH-DUR-01",
            scene_number=1,
            target_field=RevisionPatchTargetEnum.SCENE_DURATION,
            old_value="8s",
            new_value="10s",
            rationale="Extend opening hero hold per brand review",
        )
        patched_bible, patched_manifest = apply_revision_patches(ikea, [duration_patch], rehydrate=True)
        assert patched_manifest.patch_operations[0].status == PatchStatusEnum.APPLIED
        assert patched_manifest.blast_radius.delta_runtime_sec == 2.0
        assert patched_manifest.blast_radius.delta_wrap_variance_usd != 0.0
        assert isinstance(patched_manifest.blast_radius.delta_aicp_usd, float)
        assert patched_manifest.blast_radius.requires_re_render is True
        assert patched_manifest.rollback_snapshot_sha256
        chk11_ok = next(
            c for c in evaluate_cross_department_coherence(patched_bible)
            if c.pair == CoherenceDomainPairEnum.BRAND_GUARDRAIL_VS_REVIEW_PATCH_SYNC
        )
        assert chk11_ok.status == CoherenceCheckStatusEnum.PASS

        # 5. 4-file bundle export & CLI --export-brand-revision + --apply-patch
        br_dir = tmp_path / "br_bundle"
        exported_br = export_brand_revision_bundle(patched_bible, br_dir, manifest=patched_manifest)
        expected_br_files = {
            "brand_revision_manifest.json",
            "brand_safety_scorecard.csv",
            "revision_patch_audit.md",
            "revision_patch_bundle.patch.json",
        }
        assert {p.name for p in exported_br.values()} == expected_br_files
        for p in exported_br.values():
            assert p.is_file() and p.stat().st_size > 0

        cli_br_dir = tmp_path / "cli_br"
        assert handle_export(["--preset", "ikea-asmr", "--export-brand-revision", "-o", str(cli_br_dir)]) == 0
        for fname in expected_br_files:
            assert (cli_br_dir / fname).is_file()

        patch_file = tmp_path / "cli_patch.json"
        patch_file.write_text(
            json.dumps([duration_patch.model_dump(mode="json")], indent=2),
            encoding="utf-8",
        )
        patched_out_dir = tmp_path / "cli_patched_run"
        assert cli_main([
            "--preset", "ikea-asmr",
            "--apply-patch", str(patch_file),
            "-o", str(patched_out_dir),
        ]) == 0
        patched_bundle_doc = json.loads((patched_out_dir / "production_bundle.json").read_text(encoding="utf-8"))
        assert patched_bundle_doc["bible"]["master_brand_revision"]["patch_operations"][0]["status"] == "applied"

    def test_v226_telemetry_hud_council_52_features_and_doctor(self, tmp_path: Path):
        import json
        import re
        import omni_director
        from omni_director import (
            ProductCouncilOrchestrator,
            ProductManagerAgent,
            compile_storyboard_html,
            export_all_nle_artifacts,
            run_doctor,
            verify_bundle_checksums,
        )
        from omni_director.telemetry import (
            KNOWN_PRODUCTION_ARTIFACTS,
            SAFE_KEYS,
            SECRET_PATTERN,
        )
        from omni_director.tools.archive_vault import EXACT_ARTIFACT_DEPARTMENT_MAP

        # 1. Telemetry parity, 12 new SAFE_KEYS, zero secret leak, checksums pass
        assert set(KNOWN_PRODUCTION_ARTIFACTS) == set(EXACT_ARTIFACT_DEPARTMENT_MAP.keys())
        new_safe_keys = (
            "editorial_conform_enabled",
            "conform_drift_frames",
            "vast_tag_validated",
            "trafficking_channels_count",
            "ad_id_slate_locked",
            "editorial_conform_token",
            "brand_safety_score",
            "brand_violations_count",
            "revision_patches_applied",
            "patch_aicp_delta_usd",
            "patch_runtime_delta_sec",
            "brand_revision_token",
        )
        for k in new_safe_keys:
            assert k in SAFE_KEYS, f"Missing SAFE_KEY: {k}"

        run_dir = tmp_path / "pipeline_v226"
        pipe_bundle = DirectorPipeline().run(
            preset_name="ikea-asmr", output_dir=str(run_dir), dry_run=True, render_video=False
        )
        tel_raw = (run_dir / "telemetry.json").read_text(encoding="utf-8")
        assert not SECRET_PATTERN.search(tel_raw)
        tel_data = json.loads(tel_raw)
        for k in new_safe_keys:
            assert k in tel_data["metadata"] and tel_data["metadata"][k] != "[REDACTED]"
            assert k in tel_data["audit_summary"] and tel_data["audit_summary"][k] != "[REDACTED]"
        ok_chk, errs_chk = verify_bundle_checksums(run_dir)
        assert ok_chk is True and errs_chk == [], f"Checksum error: {errs_chk}"

        # 2. HUD v2.26.0 markers, hotkeys '(' & ')', 5/5 dept tray badge parity, zero alerts
        html_dir = tmp_path / "hud_v226"
        html = compile_storyboard_html(pipe_bundle, html_dir).read_text(encoding="utf-8")
        for marker in (
            'id="v226EditorialConformModal"',
            'id="btn-v226-editorial-conform"',
            'id="v226-conform-timeline-svg"',
            "'editorialconform'",
            'id="v226BrandRevisionModal"',
            'id="btn-v226-brand-revision"',
            'id="v226-brand-guard-svg"',
            "'brandrevision'",
            "window.registerHudModal",
            "window.__omniPlayheadListeners",
        ):
            assert marker in html, f"Missing HUD v2.26.0 marker: {marker}"
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html)

        group_blocks = re.findall(
            r'<span class="dept-count">(\d+)</span>.*?<div class="dept-tray[^"]*"[^>]*>(.*?)</div>',
            html,
            re.DOTALL,
        )
        assert len(group_blocks) >= 5
        for badge_str, tray_html in group_blocks:
            button_count = len(re.findall(r"<button\b", tray_html))
            assert int(badge_str) == button_count, f"Badge {badge_str} != launcher count {button_count}"

        kd_match = re.search(
            r"window\.addEventListener\(['\"]keydown['\"].*?^\s*\}\);",
            html,
            re.DOTALL | re.MULTILINE,
        )
        assert kd_match is not None
        kd_block = kd_match.group(0)
        bound_literals = re.findall(r"e\.key\s*===\s*['\"]([^'\"]+)['\"]", kd_block)
        assert len(bound_literals) == len(set(bound_literals)), f"Duplicate hotkeys: {bound_literals}"
        assert "(" in bound_literals and ")" in bound_literals

        # 3. ProductManagerAgent (52 implemented proposals ending with PM-FEAT-051 & PM-FEAT-052)
        ikea = get_preset_bible("ikea-asmr")
        pm = ProductManagerAgent()
        proposals = pm.inspect_product(ikea)
        assert len(proposals) >= 52
        assert all(p.status == "implemented" for p in proposals)
        assert {"PM-FEAT-051", "PM-FEAT-052"}.issubset({p.feature_id for p in proposals})

        # 4. ProductCouncilOrchestrator >= 90.0 across all 4 Golden Presets at v2.26.0
        orchestrator = ProductCouncilOrchestrator()
        for preset_name in ("ikea-asmr", "sephora-pulse", "sephora-extension-40s", "kinetic-fabric"):
            p_bible = get_preset_bible(preset_name)
            p_dir = tmp_path / f"council_v226_{preset_name}"
            p_bundle = ProductionBundle(
                bible=p_bible,
                storyboard_html_path="",
                bundle_json_path="",
                visual_plates={},
                audit_reports=[],
            )
            compile_storyboard_html(p_bundle, p_dir)
            export_all_nle_artifacts(p_bible, p_dir, fps=24)
            rep = orchestrator.audit(p_bundle, output_dir=p_dir, auto_heal=True)
            assert rep.version in ("2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
            assert rep.passed is True
            assert rep.critical_findings_count == 0
            assert rep.overall_score >= 90.0

        # 5. run_doctor() passes at v2.26.0
        assert omni_director.__version__ in ("2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        doc = run_doctor()
        assert doc.version in ("2.26.0", "2.27.0", "2.28.0", "2.29.0", "2.30.0", "2.31.0", "2.32.0", "2.33.0")
        assert doc.passed is True
        assert doc.exit_code == 0
        check_names = {c.name for c in doc.checks}
        assert {"ffmpeg_binary", "artifact_telemetry_parity"} <= check_names

    def test_v226_adversary_regression_fixes(self, tmp_path: Path):
        import json
        import re
        import xml.etree.ElementTree as ET
        import omni_director
        import omni_director.tools as omni_tools
        from omni_director import verify_bundle_checksums
        from omni_director.cli import _load_and_apply_patch_file, main as cli_main
        from omni_director.schemas import (
            BrandRuleCategoryEnum,
            BrandSafetySeverityEnum,
            BrandSafetyViolationSpec,
            ConformCheckStatusEnum,
            RevisionPatchOperationSpec,
            RevisionPatchTargetEnum,
        )
        from omni_director.tools.brand_revision_engine import apply_revision_patches
        from omni_director.tools.editorial_conform import (
            _parse_scene_window,
            export_conform_reconciliation_edl,
            export_vast_4_2_xml,
            synthesize_editorial_conform_manifest,
        )
        from omni_director.tools.html_hud_v226 import (
            build_v226_hud_bundle,
            synthesize_v226_brand_revision_state,
            synthesize_v226_editorial_conform_state,
        )

        # 1. LIGHTING_KELVIN (4200) & AUDIO_LUFS (-16.0) on IKEA_ASMR_BIBLE update cct_kelvin & preserve -16.0 in broadcast_qc
        ikea = get_preset_bible("ikea-asmr")
        ikea_patches = [
            RevisionPatchOperationSpec(
                patch_id="PATCH-ADV-KELVIN",
                scene_number=1,
                target_field=RevisionPatchTargetEnum.LIGHTING_KELVIN,
                old_value="5600K",
                new_value="4200K",
            ),
            RevisionPatchOperationSpec(
                patch_id="PATCH-ADV-LUFS",
                scene_number=1,
                target_field=RevisionPatchTargetEnum.AUDIO_LUFS,
                old_value="-24.0 LUFS",
                new_value="-16.0 LUFS",
            ),
        ]
        ikea_patched, _ = apply_revision_patches(ikea, ikea_patches, rehydrate=True)
        rig = ikea_patched.scenes[0].lighting_rig or ikea_patched.master_lighting_rig
        assert rig is not None and rig.fixtures
        assert all(f.cct_kelvin == 4200 for f in rig.fixtures)
        assert ikea_patched.master_audio_mixer.master_lufs_target == -16.0
        assert ikea_patched.master_broadcast_qc.loudness_compliance.target_integrated_lufs == -16.0

        # 2. SCENE_DURATION on SEPHORA_EXTENSION_40S_BIBLE keeps Mode B <= 40s & preserves '+10s extension'
        sephora = get_preset_bible("sephora-extension-40s")
        sephora_patch = [
            RevisionPatchOperationSpec(
                patch_id="PATCH-ADV-MODEB",
                scene_number=2,
                target_field=RevisionPatchTargetEnum.SCENE_DURATION,
                old_value="10s",
                new_value="14s",
            )
        ]
        sephora_patched, _ = apply_revision_patches(sephora, sephora_patch, rehydrate=True)
        assert sephora_patched.total_runtime_seconds <= 40
        assert "+10s extension" in sephora_patched.scenes[1].timestamp_range
        assert "00:09 - 00:23" in sephora_patched.scenes[1].timestamp_range

        # 3. cli.main(["--prompt", "...", "--apply-patch", ..., "--council", "-o", ...]) updates storyboard_preview.html cleanly & passes checksums
        cli_patch_file = tmp_path / "adv_cli_patch.json"
        cli_patch_file.write_text(
            json.dumps([
                RevisionPatchOperationSpec(
                    patch_id="PATCH-ADV-CLI",
                    scene_number=1,
                    target_field=RevisionPatchTargetEnum.AUDIO_LUFS,
                    old_value="-23.0 LUFS",
                    new_value="-24.0 LUFS",
                ).model_dump(mode="json")
            ]),
            encoding="utf-8",
        )
        cli_out_dir = tmp_path / "adv_cli_council"
        assert cli_main([
            "--prompt", "Nordic minimalist ceramic kettle on slate countertop",
            "--apply-patch", str(cli_patch_file),
            "--council",
            "-o", str(cli_out_dir),
        ]) == 0
        assert (cli_out_dir / "storyboard_preview.html").is_file()
        ok_chk, errs_chk = verify_bundle_checksums(cli_out_dir)
        assert ok_chk is True and errs_chk == [], f"Checksum mismatch: {errs_chk}"

        # 4. HUD state synthesis & JS patch_operations compatibility
        drifted_bible = ikea.model_copy(deep=True)
        drifted_bible.master_editorial_conform.max_drift_frames = 4
        drifted_bible.master_editorial_conform.conform_locked = False
        drifted_bible.master_editorial_conform.scene_locks[0].frame_delta = 4
        drifted_bible.master_editorial_conform.scene_locks[0].conform_status = ConformCheckStatusEnum.DRIFT_BLOCKED
        drifted_bible.master_editorial_conform.timecode_offsets[0].drift_frames = 4
        drifted_bible.master_editorial_conform.timecode_offsets[0].status = ConformCheckStatusEnum.DRIFT_BLOCKED
        ec_state = synthesize_v226_editorial_conform_state(drifted_bible)
        assert ec_state["drift_frames"] == 4
        assert ec_state["reconciliation_status"] == "DRIFT_BLOCKED"

        adv_bible = ikea.model_copy(deep=True)
        adv_bible.scenes[0].lighting_rig.fixtures[0].cct_kelvin = 3600
        adv_bible.scenes[0].optical_lens.focal_length_mm = 65
        adv_bible.master_brand_revision.blocking_violations_count = 0
        adv_bible.master_brand_revision.violations = [
            BrandSafetyViolationSpec(
                violation_id="BRV-ADV-01",
                scene_number=1,
                rule_category=BrandRuleCategoryEnum.HERO_SCREEN_TIME,
                severity=BrandSafetySeverityEnum.ADVISORY,
                measured_value="1.2s",
                expected_bound=">=1.5s",
                remediation_patch_hint="Extend hero hold slightly.",
            )
        ]
        br_state = synthesize_v226_brand_revision_state(adv_bible)
        assert br_state["fail_count"] == 0
        assert br_state["warn_count"] == 1
        assert br_state["scene_snapshots"][0]["kelvin_cct"] == 3600
        assert br_state["scene_snapshots"][0]["lens_mm"] == "65mm"

        hud_v226 = build_v226_hud_bundle(adv_bible)
        assert "patch_operations" in hud_v226["js"]
        hud_patch_file = tmp_path / "hud_exported_patch.json"
        hud_patch_file.write_text(
            json.dumps({
                "revision_tag": "rev-hud-01",
                "patch_operations": [
                    {
                        "patch_id": "PATCH-HUD-01",
                        "scene_number": 1,
                        "target_field": "lighting_kelvin",
                        "old_value": "3600K",
                        "new_value": "4800K",
                        "rationale": "HUD exported patch",
                        "status": "proposed",
                    }
                ],
            }),
            encoding="utf-8",
        )
        hud_patched, hud_manifest = _load_and_apply_patch_file(adv_bible, hud_patch_file)
        assert hud_manifest.patch_operations[0].status.value == "applied"
        assert hud_patched.scenes[0].lighting_rig.fixtures[0].cct_kelvin == 4800

        # 5. Re-exports in omni_director and omni_director.tools
        for sym_name in (
            "build_v226_hud_bundle",
            "synthesize_v226_editorial_conform_state",
            "synthesize_v226_brand_revision_state",
        ):
            assert hasattr(omni_director, sym_name), f"Missing in omni_director: {sym_name}"
            assert hasattr(omni_tools, sym_name), f"Missing in omni_director.tools: {sym_name}"

        # 6. export_vast_4_2_xml(..., fps=30.0), multiline project_title in EDL, and _parse_scene_window HH:MM:SS
        ec_30_bible = ikea.model_copy(deep=True)
        ec_30_bible.total_runtime_seconds = 30
        ec_30_manifest = synthesize_editorial_conform_manifest(ec_30_bible, fps=30.0)
        ec_30_manifest.total_program_frames = 900  # 30.0s @ 30fps (would be 37.5s @ 24fps)
        vast_30 = export_vast_4_2_xml(ec_30_bible, manifest=ec_30_manifest, fps=30.0)
        vast_30_root = ET.fromstring(vast_30)
        assert vast_30_root.findtext(".//Linear/Duration") == "00:00:30"

        ml_bible = ikea.model_copy(deep=True)
        ml_bible.project_title = "Line One\nLine Two\r\nLine Three"
        edl_ml = export_conform_reconciliation_edl(ml_bible)
        title_line = edl_ml.splitlines()[0]
        assert title_line.startswith("TITLE: LINE ONE LINE TWO LINE THREE")

        hms_scene = ScenePromptSpec(
            scene_index=1,
            timestamp_range="00:01:05 - 00:01:15",
            scene_title="HMS Check",
        )
        t0, t1 = _parse_scene_window(hms_scene, 1, 1, 10.0)
        assert (t0, t1) == (65.0, 75.0)


# ==============================================================================
# v2.27.0: Cross-Cutting Fixes, PM-FEAT-053 (DCO Campaign Matrix),
#          PM-FEAT-054 (Pro Tools AAF Audio Turnover & Picture-Lock Recon),
#          Command Palette Parity, HUD v2.27.0, Telemetry, Doctor & Council
# ==============================================================================


class TestV227DcoMatrixAndAudioTurnover:
    """Verifies v2.27.0 cross-cutting fixes, PM-FEAT-053, PM-FEAT-054, HUD v2.27.0, telemetry, doctor & Council."""

    def test_v227_culinary_matcha_non_union_fringe_and_cli_hygiene(self, tmp_path: Path):
        from omni_director import DirectorPipeline, verify_bundle_checksums
        from omni_director.agents.council import ProductCouncilOrchestrator
        from omni_director.cli import main as cli_main
        from omni_director.schemas import AuditResult, GuildSignatoryUnionEnum
        from omni_director.tools.insurance_wrap_actuals import synthesize_insurance_wrap_manifest
        from omni_director.tools.nle_export import export_all_nle_artifacts

        # 1. Culinary ASMR non-union fringe fix -> 100.0/100.0 council score
        matcha_dir = tmp_path / "matcha_bundle"
        bundle = DirectorPipeline().run(
            prompt=(
                "Artisanal Japanese culinary ceremonial matcha preparation ASMR sequence inside a minimalist tea kitchen. "
                "Macro 100mm lens tracks vibrant green matcha powder sifting into a black ceramic bowl, hot water pouring, "
                "and a bamboo chasen whisk frothing emerald foam."
            ),
            output_dir=str(matcha_dir),
            dry_run=True,
            render_video=False,
            run_council=False,
        )
        iw = synthesize_insurance_wrap_manifest(bundle.bible)
        assert len(iw.guild_fringes) >= 1
        assert iw.guild_fringes[0].union == GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL
        assert iw.total_fringe_usd > 0.0
        export_all_nle_artifacts(bundle.bible, matcha_dir, fps=24)

        rep = ProductCouncilOrchestrator().audit(bundle, output_dir=matcha_dir, auto_heal=True)
        assert rep.persona_reviews["council-fde"].score == 25.0
        assert rep.overall_score == 100.0

        # 2. AuditResult compliance flags parity
        ar = AuditResult(scene_index=1, score=100.0, passed=True)
        for attr in (
            "vfx_turnover_compliant",
            "insurance_wrap_compliant",
            "dco_matrix_compliant",
            "audio_turnover_compliant",
        ):
            assert hasattr(ar, attr), f"Missing AuditResult parity attribute: {attr}"
            assert getattr(ar, attr) is True

        # 3. CLI -v scoping & targeted BagIt vault refresh
        assert cli_main(["-v"]) == 0
        assert cli_main(["export", "--format", "dco-matrix", "--bible-file", str(matcha_dir / "production_bundle.json"), "-o", str(matcha_dir)]) == 0
        ok_chk, errs_chk = verify_bundle_checksums(matcha_dir)
        assert ok_chk is True and errs_chk == [], f"Checksum drift after targeted export: {errs_chk}"

    def test_v227_dco_campaign_matrix_across_all_domains(self, tmp_path: Path):
        import csv
        import json
        import xml.etree.ElementTree as ET
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            SEPHORA_EXTENSION_40S_BIBLE,
            get_domain_dco_matrix_profile,
            get_preset_bible,
        )
        from omni_director.schemas import CoherenceDomainPairEnum, MasterProductionBible, ScenePromptSpec
        from omni_director.tools.dco_campaign_matrix import (
            compile_dco_campaign_matrix,
            export_dco_campaign_bundle,
            format_dco_matrix_token,
        )
        from omni_director.tools.otio_coherence import compile_otio_coherence_manifest
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt, compile_clean_omni_prompt

        for arch in DOMAIN_ARCHETYPES:
            b = get_preset_bible("ikea-asmr").model_copy(deep=True)
            b.domain_archetype = arch
            prof = get_domain_dco_matrix_profile(b)
            manifest = compile_dco_campaign_matrix(b, domain_profile=prof)
            assert manifest.total_variants_count >= 8
            assert manifest.deduplicated_compute_savings_pct >= 40.0
            assert manifest.blocked_variants_count == 0
            assert manifest.all_variants_cleared is True
            if b.master_editorial_conform is not None:
                root_id = b.master_editorial_conform.ad_id_root
                assert all(v.ad_id_suffix.startswith(root_id) for v in manifest.variants)

        # Mode B <= 40s ceiling and 1-scene minimal bible
        mode_b = SEPHORA_EXTENSION_40S_BIBLE.model_copy(deep=True)
        mode_b_manifest = compile_dco_campaign_matrix(mode_b)
        assert all(v.target_duration_sec <= 40.0 for v in mode_b_manifest.variants)

        one_scene = get_preset_bible("ikea-asmr").model_copy(deep=True)
        one_scene.project_title = "Single Scene DCO Spot"
        one_scene.scenes = [one_scene.scenes[0].model_copy(deep=True)]
        one_manifest = compile_dco_campaign_matrix(one_scene)
        assert one_manifest.total_variants_count >= 8

        # Exports + XML + CSV + OTIO CHK-12 + Prompt Auditor token stripping
        ikea = get_preset_bible("ikea-asmr")
        out_dir = tmp_path / "dco_exports"
        paths = export_dco_campaign_bundle(ikea, out_dir, fps=24)
        for key in ("dco_campaign_matrix", "dco_trafficking_feed", "dco_variant_assembly", "dco_campaign_brief"):
            assert paths[key].is_file()
        assert json.loads(paths["dco_campaign_matrix"].read_text(encoding="utf-8"))["total_variants_count"] >= 8
        with paths["dco_trafficking_feed"].open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        assert len(rows) >= 8 and "ad_id_suffix" in rows[0]
        ET.fromstring(paths["dco_variant_assembly"].read_text(encoding="utf-8"))

        otio = compile_otio_coherence_manifest(ikea)
        pairs = {c.pair for c in otio.coherence_checks}
        assert CoherenceDomainPairEnum.DCO_MATRIX_VS_RENDER_RIGHTS in pairs
        assert len(pairs) == len(CoherenceDomainPairEnum) and len(pairs) >= 15

        tok = format_dco_matrix_token(ikea, scene_index=1)
        assert tok.startswith("[DCO_MATRIX:")
        sc = ikea.scenes[0].model_copy(deep=True)
        sc.omni_prose_prompt = f"{sc.omni_prose_prompt} {tok}"
        audit_res = audit_omni_scene_prompt(sc, bible=ikea)
        assert audit_res.dco_matrix_compliant is True
        cleaned = compile_clean_omni_prompt(sc.omni_prose_prompt)
        assert "[DCO_MATRIX:" not in cleaned

    def test_v227_audio_aaf_turnover_and_picture_lock_recon(self, tmp_path: Path):
        import csv
        import json
        from omni_director.cli import main as cli_main
        from omni_director.presets import DOMAIN_ARCHETYPES, get_domain_audio_turnover_profile, get_preset_bible
        from omni_director.schemas import (
            CoherenceDomainPairEnum,
            PatchBlastRadiusSpec,
            RevisionPatchOperationSpec,
            RevisionPatchTargetEnum,
        )
        from omni_director.tools.audio_aaf_turnover import (
            compile_audio_turnover_manifest,
            compute_picture_lock_recon,
            export_audio_turnover_bundle,
            format_audio_turnover_token,
        )
        from omni_director.tools.brand_revision_engine import apply_revision_patches
        from omni_director.tools.otio_coherence import compile_otio_coherence_manifest
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt, compile_clean_omni_prompt

        for arch in DOMAIN_ARCHETYPES:
            b = get_preset_bible("ikea-asmr").model_copy(deep=True)
            b.domain_archetype = arch
            prof = get_domain_audio_turnover_profile(b)
            manifest = compile_audio_turnover_manifest(b, domain_profile=prof, fps=24)
            if arch == "culinary_asmr":
                assert manifest.sample_rate_hz == 96000
            else:
                assert manifest.sample_rate_hz >= 48000
            assert manifest.default_audio_handle_frames >= 120
            assert manifest.two_pop_tc == "00:59:58:00"
            assert manifest.ffoa_tc == "01:00:00:00"
            assert manifest.zero_drift_verified is True
            assert all(s.sample_sync_drift_ms <= 0.5 for s in manifest.scene_specs)
            assert len(manifest.bus_mappings) >= 6

        # Picture-lock recon after SCENE_DURATION patch
        baseline = get_preset_bible("ikea-asmr")
        patch_op = RevisionPatchOperationSpec(
            patch_id="PATCH-AUDIO-RECON-01",
            scene_number=1,
            target_field=RevisionPatchTargetEnum.SCENE_DURATION,
            old_value="8.0s",
            new_value="10.0s",
            rationale="Extend Scene 1 room reveal by +2s (+48 frames) for voiceover breath.",
            blast_radius=PatchBlastRadiusSpec(),
        )
        patched, _ = apply_revision_patches(baseline, [patch_op], rehydrate=True)
        recon_events = compute_picture_lock_recon(baseline, patched, fps=24)
        assert any(ev.delta_frames == 48 for ev in recon_events)

        out_dir = tmp_path / "audio_turnover_exports"
        paths = export_audio_turnover_bundle(patched, out_dir, fps=24, baseline_bible=baseline)
        for key in ("audio_aaf_turnover", "pro_tools_track_sheet", "picture_lock_changelist", "audio_turnover_spec"):
            assert paths[key].is_file()
        manifest_json = json.loads(paths["audio_aaf_turnover"].read_text(encoding="utf-8"))
        assert manifest_json["total_recon_delta_frames"] != 0
        with paths["pro_tools_track_sheet"].open(encoding="utf-8") as fh:
            bus_rows = list(csv.DictReader(fh))
        assert len(bus_rows) >= 6
        edl_text = paths["picture_lock_changelist"].read_text(encoding="utf-8")
        assert "00:59:58:00" in edl_text and "01:00:00:00" in edl_text

        otio = compile_otio_coherence_manifest(patched)
        assert CoherenceDomainPairEnum.AUDIO_TURNOVER_VS_EDITORIAL_CONFORM in {c.pair for c in otio.coherence_checks}

        tok = format_audio_turnover_token(patched, scene_index=1)
        assert tok.startswith("[AUDIO_TURNOVER:")
        sc = patched.scenes[0].model_copy(deep=True)
        sc.omni_prose_prompt = f"{sc.omni_prose_prompt} {tok}"
        audit_res = audit_omni_scene_prompt(sc, bible=patched)
        assert audit_res.audio_turnover_compliant is True
        cleaned = compile_clean_omni_prompt(sc.omni_prose_prompt)
        assert "[AUDIO_TURNOVER:" not in cleaned

        # CLI diff --audio-recon
        base_json = tmp_path / "baseline.json"
        rev_json = tmp_path / "revised.json"
        base_json.write_text(baseline.model_dump_json(indent=2), encoding="utf-8")
        rev_json.write_text(patched.model_dump_json(indent=2), encoding="utf-8")
        assert cli_main(["diff", str(base_json), str(rev_json), "--audio-recon"]) == 0

    def test_v227_telemetry_hud_command_palette_council_and_doctor(self, tmp_path: Path):
        import json
        import re
        import omni_director
        import omni_director.tools as omni_tools
        from omni_director import DirectorPipeline, verify_bundle_checksums
        from omni_director.agents.council import ProductCouncilOrchestrator, ProductManagerAgent
        from omni_director.doctor import run_doctor
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import ProductionBundle
        from omni_director.telemetry import KNOWN_PRODUCTION_ARTIFACTS, SAFE_KEYS, SECRET_PATTERN
        from omni_director.tools.archive_vault import EXACT_ARTIFACT_DEPARTMENT_MAP
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.nle_export import export_all_nle_artifacts

        # 1. Telemetry SAFE_KEYS & BagIt exact map parity
        assert set(KNOWN_PRODUCTION_ARTIFACTS) == set(EXACT_ARTIFACT_DEPARTMENT_MAP.keys())
        new_safe_keys = (
            "dco_matrix_token",
            "dco_variants_count",
            "dco_dedup_savings_pct",
            "dco_compute_saved_usd",
            "dco_blocked_variants",
            "audio_turnover_token",
            "audio_aaf_handle_frames",
            "audio_sample_rate_hz",
            "audio_bwf_clips_count",
            "audio_recon_delta_frames",
            "audio_zero_drift_verified",
        )
        for k in new_safe_keys:
            assert k in SAFE_KEYS, f"Missing SAFE_KEY: {k}"

        run_dir = tmp_path / "pipeline_v227"
        pipe_bundle = DirectorPipeline().run(
            preset_name="ikea-asmr", output_dir=str(run_dir), dry_run=True, render_video=False
        )
        tel_raw = (run_dir / "telemetry.json").read_text(encoding="utf-8")
        assert not SECRET_PATTERN.search(tel_raw)
        tel_data = json.loads(tel_raw)
        for k in new_safe_keys:
            assert k in tel_data["metadata"] and tel_data["metadata"][k] != "[REDACTED]"
            assert k in tel_data["audit_summary"] and tel_data["audit_summary"][k] != "[REDACTED]"
        ok_chk, errs_chk = verify_bundle_checksums(run_dir)
        assert ok_chk is True and errs_chk == [], f"Checksum error: {errs_chk}"

        # 2. HUD v2.27.0 markers, Command Palette v2.25/v2.26/v2.27 parity, hotkeys '"', '|', '?', badge parity
        html_dir = tmp_path / "hud_v227"
        html = compile_storyboard_html(pipe_bundle, html_dir).read_text(encoding="utf-8")
        for marker in (
            'id="modal-dco-campaign-matrix"',
            'id="btn-dco-matrix-animatic"',
            'id="dco-permutation-svg"',
            "'dcomatrix'",
            'id="modal-audio-aaf-turnover"',
            'id="btn-audio-turnover-animatic"',
            'id="audio-turnover-recon-svg"',
            "'audioturnover'",
            "'vfxturnover'",
            "'insurancewrap'",
            "'editorialconform'",
            "'brandrevision'",
            "window.registerHudCommand",
            "window.registerHudModal",
        ):
            assert marker in html, f"Missing HUD/Palette marker: {marker}"
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html)

        group_blocks = re.findall(
            r'<span class="dept-count">(\d+)</span>.*?<div class="dept-tray[^"]*"[^>]*>(.*?)</div>',
            html,
            re.DOTALL,
        )
        assert len(group_blocks) >= 5
        for badge_str, tray_html in group_blocks:
            button_count = len(re.findall(r"<button\b", tray_html))
            assert int(badge_str) == button_count, f"Badge {badge_str} != launcher count {button_count}"

        kd_match = re.search(
            r"window\.addEventListener\(['\"]keydown['\"].*?^\s*\}\);",
            html,
            re.DOTALL | re.MULTILINE,
        )
        assert kd_match is not None
        kd_block = kd_match.group(0)
        bound_literals = [
            m[0] or m[1]
            for m in re.findall(r"""e\.key\s*===\s*(?:'([^']+)'|"([^"]+)")""", kd_block)
        ]
        assert len(bound_literals) == len(set(bound_literals)), f"Duplicate hotkeys: {bound_literals}"
        assert '"' in bound_literals and "|" in bound_literals and "?" in bound_literals

        # 3. ProductManagerAgent (implemented proposals include PM-FEAT-053 & PM-FEAT-054)
        ikea = get_preset_bible("ikea-asmr")
        proposals = ProductManagerAgent().inspect_product(ikea)
        assert len(proposals) >= 54
        assert all(p.status == "implemented" for p in proposals)
        assert {"PM-FEAT-053", "PM-FEAT-054"}.issubset({p.feature_id for p in proposals})

        # 4. ProductCouncilOrchestrator >= 90.0 across all 4 Golden Presets
        orchestrator = ProductCouncilOrchestrator()
        for preset_name in ("ikea-asmr", "sephora-pulse", "sephora-extension-40s", "kinetic-fabric"):
            p_bible = get_preset_bible(preset_name)
            p_dir = tmp_path / f"council_v227_{preset_name}"
            p_bundle = ProductionBundle(
                bible=p_bible,
                storyboard_html_path="",
                bundle_json_path="",
                visual_plates={},
                audit_reports=[],
            )
            compile_storyboard_html(p_bundle, p_dir)
            export_all_nle_artifacts(p_bible, p_dir, fps=24)
            rep = orchestrator.audit(p_bundle, output_dir=p_dir, auto_heal=True)
            assert rep.passed is True
            assert rep.critical_findings_count == 0
            assert rep.overall_score >= 90.0

        # 5. Re-exports and run_doctor()
        for sym_name in (
            "compile_dco_campaign_matrix",
            "export_dco_campaign_bundle",
            "compile_audio_turnover_manifest",
            "compute_picture_lock_recon",
            "export_audio_turnover_bundle",
            "build_v227_hud_bundle",
        ):
            assert hasattr(omni_director, sym_name), f"Missing in omni_director: {sym_name}"
            assert hasattr(omni_tools, sym_name), f"Missing in omni_director.tools: {sym_name}"

        doc = run_doctor()
        assert doc.passed is True
        assert doc.exit_code == 0
        check_names = {c.name for c in doc.checks}
        assert {"ffmpeg_binary", "artifact_telemetry_parity", "version_metadata_parity"} <= check_names



# ==============================================================================
# v2.28.0: Cross-Cutting Fixes, PM-FEAT-055 (Equipment Rental & Truck-Pack),
#          PM-FEAT-056 (Casting Roster, HMU Continuity & SAG-AFTRA Residuals),
#          Prompt Auditor, HUD v2.28.0, Telemetry, Doctor & Council
# ==============================================================================


class TestV228Suite:
    """Verifies v2.28.0 cross-cutting fixes, PM-FEAT-055, PM-FEAT-056, HUD v2.28.0, telemetry, doctor & Council."""

    def test_v228_cross_cutting_otio_fps_music_doctor_bagit_and_cli(self, tmp_path: Path):
        import json
        from omni_director import verify_bundle_checksums
        from omni_director.cli import main as cli_main
        from omni_director.doctor import CheckStatus, run_doctor
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import (
            PatchBlastRadiusSpec,
            RevisionPatchOperationSpec,
            RevisionPatchTargetEnum,
        )
        from omni_director.tools.archive_vault import _guess_mime_type, export_archive_vault_bundle
        from omni_director.tools.brand_revision_engine import apply_revision_patches
        from omni_director.tools.otio_coherence import (
            compile_otio_coherence_manifest,
            export_otio_coherence_bundle,
        )

        # 1. OTIO fps=30.0 preservation & A4_Music_Score sequential duration parity with V1_Picture_Master
        ikea = get_preset_bible("ikea-asmr")
        otio_30 = compile_otio_coherence_manifest(ikea, fps=30.0)
        assert otio_30.fps == 30.0

        otio_dir = tmp_path / "otio_30fps"
        otio_paths = export_otio_coherence_bundle(ikea.model_copy(deep=True), otio_dir, fps=30)
        matrix_data = json.loads(otio_paths["coherence_matrix_json"].read_text(encoding="utf-8"))
        assert matrix_data["fps"] == 30.0

        otio_doc = json.loads(otio_paths["production_timeline_otio"].read_text(encoding="utf-8"))
        assert otio_doc["global_start_time"]["rate"] == 30.0
        tracks_by_name = {t["name"]: t for t in otio_doc["tracks"]["children"]}
        v1_children = tracks_by_name["V1_Picture_Master"]["children"]
        a4_children = tracks_by_name["A4_Music_Score"]["children"]
        assert all(c["source_range"]["duration"]["rate"] == 30.0 for c in v1_children)
        assert all(c["source_range"]["duration"]["rate"] == 30.0 for c in a4_children)
        v1_frames = sum(float(c["source_range"]["duration"]["value"]) for c in v1_children)
        a4_frames = sum(float(c["source_range"]["duration"]["value"]) for c in a4_children)
        assert v1_frames > 0
        assert a4_frames == v1_frames

        # 2. archive_vault._guess_mime_type coverage
        expected_mimes = {
            "vfx_pull_list.ale": "text/plain",
            "film_emulation.dctl": "text/plain",
            "moco_camera.fbx": "application/octet-stream",
            "nuke_composite.nk": "text/plain",
            "flight_path.kml": "application/vnd.google-earth.kml+xml",
            "flight_waypoints.gpx": "application/gpx+xml",
            "revision_patch_bundle.patch.json": "application/json",
        }
        for fname, expected_mime in expected_mimes.items():
            assert _guess_mime_type(fname) == expected_mime, f"MIME mismatch for {fname}"

        # 3. run_doctor() artifact_telemetry_parity (209 artifacts & 148 safe keys) + version_metadata_parity
        doc = run_doctor()
        assert doc.passed is True
        assert doc.exit_code == 0
        checks_by_name = {c.name: c for c in doc.checks}
        assert "artifact_telemetry_parity" in checks_by_name
        assert checks_by_name["artifact_telemetry_parity"].status == CheckStatus.PASS
        assert checks_by_name["artifact_telemetry_parity"].details["known_artifacts"] >= 209
        assert checks_by_name["artifact_telemetry_parity"].details["safe_keys_count"] >= 148
        assert "version_metadata_parity" in checks_by_name
        assert checks_by_name["version_metadata_parity"].status == CheckStatus.PASS

        # 4. CLI --cutdown-edl emits cutdown_30s.edl on >= 30s runtime bible
        seph40 = get_preset_bible("sephora-extension-40s")
        assert float(seph40.total_runtime_seconds) >= 30.0
        seph40_json = tmp_path / "sephora40.json"
        seph40_json.write_text(seph40.model_dump_json(indent=2), encoding="utf-8")
        cutdown_dir = tmp_path / "cutdown_cli"
        assert cli_main([
            "export", "--format", "edl", "--cutdown-edl",
            "--bible-file", str(seph40_json), "-o", str(cutdown_dir),
        ]) == 0
        assert (cutdown_dir / "cutdown_30s.edl").is_file()
        assert (cutdown_dir / "cutdown_15s.edl").is_file()
        assert (cutdown_dir / "cutdown_06s.edl").is_file()
        assert len((cutdown_dir / "cutdown_30s.edl").read_text(encoding="utf-8").strip()) > 0

        # 5. omni diff --audio-recon writes pro_tools_track_sheet.csv + audio_turnover_spec.md & refreshes archive_vault_manifest.json
        patch_op = RevisionPatchOperationSpec(
            patch_id="PATCH-V228-AUDIO-RECON",
            scene_number=1,
            target_field=RevisionPatchTargetEnum.SCENE_DURATION,
            old_value="8.0s",
            new_value="10.0s",
            rationale="Add +2s (+48f) breath for audio turnover recon.",
            blast_radius=PatchBlastRadiusSpec(),
        )
        patched, _ = apply_revision_patches(ikea, [patch_op], rehydrate=True)
        base_json = tmp_path / "diff_base.json"
        rev_json = tmp_path / "diff_rev.json"
        base_json.write_text(ikea.model_dump_json(indent=2), encoding="utf-8")
        rev_json.write_text(patched.model_dump_json(indent=2), encoding="utf-8")

        diff_out = tmp_path / "diff_audio_recon_out"
        from omni_director import DirectorPipeline
        DirectorPipeline().run(
            preset_name="ikea-asmr",
            output_dir=str(diff_out),
            dry_run=True,
            render_video=False,
            run_council=False,
        )
        export_archive_vault_bundle(patched, diff_out)
        vault_manifest_path = diff_out / "archive_vault_manifest.json"
        assert vault_manifest_path.is_file()
        before_present = {
            e["filename"]: e["present_on_disk"]
            for e in json.loads(vault_manifest_path.read_text(encoding="utf-8")).get("entries", [])
        }
        assert before_present.get("pro_tools_track_sheet.csv") is False
        assert before_present.get("audio_turnover_spec.md") is False

        assert cli_main(["diff", str(base_json), str(rev_json), "-o", str(diff_out), "--audio-recon"]) == 0
        for fname in (
            "pro_tools_track_sheet.csv",
            "audio_turnover_spec.md",
            "audio_aaf_turnover.json",
            "picture_lock_changelist.edl",
        ):
            assert (diff_out / fname).is_file(), f"Missing diff --audio-recon output: {fname}"
        after_present = {
            e["filename"]: e["present_on_disk"]
            for e in json.loads(vault_manifest_path.read_text(encoding="utf-8")).get("entries", [])
        }
        assert after_present.get("pro_tools_track_sheet.csv") is True
        assert after_present.get("audio_turnover_spec.md") is True
        ok_chk, errs_chk = verify_bundle_checksums(diff_out)
        assert ok_chk is True and errs_chk == [], f"Vault checksum drift after diff --audio-recon: {errs_chk}"

    def test_v228_equipment_rental_across_all_domains_and_gates(self, tmp_path: Path):
        import csv
        import json
        from omni_director.cli import main as cli_main
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            create_bible,
            get_domain_equipment_rental_profile,
            get_preset_bible,
        )
        from omni_director.schemas import (
            CoherenceCheckStatusEnum,
            CoherenceDomainPairEnum,
            FilterTraySizeEnum,
            PrepCheckoutStatusEnum,
            VaultDepartmentEnum,
        )
        from omni_director.tools.archive_vault import (
            classify_artifact_department,
            compile_archive_vault_manifest,
        )
        from omni_director.tools.equipment_rental import (
            export_equipment_rental_bundle,
            synthesize_equipment_rental_manifest,
        )
        from omni_director.tools.otio_coherence import compile_otio_coherence_manifest

        # 1. Positive synthesis across all 6 domain archetypes + zero-character / Mode-B presets
        test_bibles = [create_bible(arch) for arch in DOMAIN_ARCHETYPES]
        test_bibles.extend([
            get_preset_bible("ikea-asmr"),
            get_preset_bible("kinetic-fabric"),
            get_preset_bible("sephora-extension-40s"),
        ])
        for b in test_bibles:
            prof = get_domain_equipment_rental_profile(b)
            manifest = synthesize_equipment_rental_manifest(b, domain_profile=prof)
            basecamp_stalls = int(
                getattr(getattr(b, "master_location_scout", None), "basecamp_truck_stalls", None)
                or prof.get("basecamp_truck_stalls_fallback", 10)
            )
            assert manifest.all_vignette_clear is True
            assert manifest.all_mag_redundancy_ok is True
            assert all(sp.redundancy_ratio >= 2.0 for sp in manifest.scene_packages)
            assert manifest.all_spare_bodies_ok is True
            assert manifest.coi_cap_ok is True
            assert manifest.total_rental_cost_usd <= manifest.aicp_section_e_cap_usd
            assert manifest.truck_stalls_allocated <= basecamp_stalls
            assert manifest.checkout_status == PrepCheckoutStatusEnum.CLEARED

        # 2. Negative gates: vignette violation, mag redundancy < 2.0x, COI cap exceeded & OTIO CHK-14
        ikea = get_preset_bible("ikea-asmr")
        prof_ikea = get_domain_equipment_rental_profile(ikea)

        bad_vig = synthesize_equipment_rental_manifest(
            ikea,
            domain_profile={
                **prof_ikea,
                "focal_length_mm": 21.0,
                "required_filter_tray": FilterTraySizeEnum.MATTEBOX_4X565,
            },
        )
        assert bad_vig.all_vignette_clear is False
        assert bad_vig.checkout_status == PrepCheckoutStatusEnum.VIGNETTE_WARNING

        bad_mag = synthesize_equipment_rental_manifest(
            ikea,
            domain_profile={
                **prof_ikea,
                "total_camera_data_gb": 1000.0,
                "mag_pool_capacity_gb": 1500.0,
            },
        )
        assert bad_mag.all_mag_redundancy_ok is False
        assert bad_mag.checkout_status == PrepCheckoutStatusEnum.REDUNDANCY_HOLD

        bad_coi = synthesize_equipment_rental_manifest(
            ikea,
            domain_profile={**prof_ikea, "coi_equipment_floater_limit_usd": 1000.0},
        )
        assert bad_coi.coi_cap_ok is False
        assert bad_coi.checkout_status == PrepCheckoutStatusEnum.COI_CAP_EXCEEDED

        b_chk14 = ikea.model_copy(deep=True)
        b_chk14.master_equipment_rental = bad_coi
        otio_chk14 = compile_otio_coherence_manifest(b_chk14, auto_reconcile=False)
        chk14 = next(
            c for c in otio_chk14.coherence_checks
            if c.pair == CoherenceDomainPairEnum.EQUIPMENT_RENTAL_VS_BUDGET_COI
        )
        assert chk14.check_id == "CHK-14-EQUIPMENT-RENTAL-BUDGET-COI"
        assert chk14.status == CoherenceCheckStatusEnum.CONFLICT
        assert otio_chk14.shoot_day_ready is False

        # 3. Exports + CLI + BagIt routing
        eq_dir = tmp_path / "eq_exports"
        paths = export_equipment_rental_bundle(ikea, eq_dir)
        for key in ("equipment_rental_json", "rental_po_csv", "prep_checkout_md", "truck_pack_csv"):
            assert paths[key].is_file()
        eq_json = json.loads(paths["equipment_rental_json"].read_text(encoding="utf-8"))
        assert eq_json["checkout_status"] == PrepCheckoutStatusEnum.CLEARED.value
        with paths["rental_po_csv"].open(encoding="utf-8") as fh:
            po_rows = list(csv.DictReader(fh))
        assert len(po_rows) >= 5 and "three_day_week_cost_usd" in po_rows[0]
        with paths["truck_pack_csv"].open(encoding="utf-8") as fh:
            bay_rows = list(csv.DictReader(fh))
        assert len(bay_rows) >= 1 and "utilization_pct" in bay_rows[0]
        assert "Prep-House Equipment Checkout" in paths["prep_checkout_md"].read_text(encoding="utf-8")

        ikea_json = tmp_path / "ikea_eq.json"
        ikea_json.write_text(ikea.model_dump_json(indent=2), encoding="utf-8")

        cli_eq_dir = tmp_path / "cli_eq_bundle"
        assert cli_main(["export", "--format", "equipment-rental", "--bible-file", str(ikea_json), "-o", str(cli_eq_dir)]) == 0
        for fname in (
            "equipment_rental_manifest.json",
            "camera_ge_rental_po.csv",
            "prep_house_checkout_checklist.md",
            "truck_pack_load_sheet.csv",
        ):
            assert (cli_eq_dir / fname).is_file()

        cli_flags_dir = tmp_path / "cli_eq_flags"
        assert cli_main([
            "export", "--format", "edl", "--rental-po-csv", "--truck-pack-csv",
            "--bible-file", str(ikea_json), "-o", str(cli_flags_dir),
        ]) == 0
        assert (cli_flags_dir / "camera_ge_rental_po.csv").is_file()
        assert (cli_flags_dir / "truck_pack_load_sheet.csv").is_file()

        assert classify_artifact_department("equipment_rental_manifest.json") == VaultDepartmentEnum.CAMERA_OPTICS_VP
        assert classify_artifact_department("camera_ge_rental_po.csv") == VaultDepartmentEnum.CAMERA_OPTICS_VP
        assert classify_artifact_department("truck_pack_load_sheet.csv") == VaultDepartmentEnum.CAMERA_OPTICS_VP
        assert classify_artifact_department("prep_house_checkout_checklist.md") == VaultDepartmentEnum.LEGAL_SAFETY_QC
        vault_m = compile_archive_vault_manifest(ikea, output_dir=cli_eq_dir)
        vault_depts = {e.filename: e.vault_department for e in vault_m.entries}
        assert vault_depts["equipment_rental_manifest.json"] == VaultDepartmentEnum.CAMERA_OPTICS_VP
        assert vault_depts["camera_ge_rental_po.csv"] == VaultDepartmentEnum.CAMERA_OPTICS_VP
        assert vault_depts["truck_pack_load_sheet.csv"] == VaultDepartmentEnum.CAMERA_OPTICS_VP
        assert vault_depts["prep_house_checkout_checklist.md"] == VaultDepartmentEnum.LEGAL_SAFETY_QC

    def test_v228_casting_hmu_residuals_across_all_domains_and_gates(self, tmp_path: Path):
        import csv
        import json
        from omni_director.cli import main as cli_main
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            create_bible,
            get_domain_casting_hmu_profile,
            get_preset_bible,
        )
        from omni_director.schemas import (
            CoherenceCheckStatusEnum,
            CoherenceDomainPairEnum,
            GuildSignatoryUnionEnum,
            ResidualCycleStatusEnum,
            VaultDepartmentEnum,
        )
        from omni_director.tools.archive_vault import (
            classify_artifact_department,
            compile_archive_vault_manifest,
        )
        from omni_director.tools.casting_hmu_residuals import (
            export_casting_hmu_bundle,
            synthesize_casting_hmu_manifest,
        )
        from omni_director.tools.insurance_wrap_actuals import synthesize_insurance_wrap_manifest
        from omni_director.tools.otio_coherence import compile_otio_coherence_manifest

        # 1. Positive synthesis across all 6 domain archetypes + zero-character & Mode B presets
        test_bibles = [create_bible(arch) for arch in DOMAIN_ARCHETYPES]
        test_bibles.extend([
            get_preset_bible("ikea-asmr"),
            get_preset_bible("kinetic-fabric"),
            get_preset_bible("sephora-extension-40s"),
        ])
        for b in test_bibles:
            b_work = b.model_copy(deep=True)
            iw = synthesize_insurance_wrap_manifest(b_work)
            b_work.master_insurance_wrap = iw
            prof = get_domain_casting_hmu_profile(b_work)
            manifest = synthesize_casting_hmu_manifest(b_work, domain_profile=prof)

            has_sag = any(
                f.union == GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL and f.signatory_active
                for f in iw.guild_fringes
            )
            expected_union = (
                GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL.value
                if has_sag
                else GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL.value
            )
            assert manifest.union_signatory == expected_union
            assert manifest.turnaround_ok is True
            assert all(lk.turnaround_hours >= 12.0 for lk in manifest.hmu_looks)
            for lk in manifest.hmu_looks:
                if lk.chair_time_minutes > 0:
                    assert lk.talent_call_hhmm < lk.set_call_hhmm
            assert manifest.all_c2pa_consented is True
            assert manifest.dco_variants_linked > 0
            assert manifest.dco_residual_multiplier_usd > 0.0
            assert all(c.dco_edit_multiplier > 1.0 for c in manifest.contracts)
            assert manifest.total_casting_cost_usd <= manifest.aicp_section_h_cap_usd
            assert manifest.residual_status == ResidualCycleStatusEnum.SESSION_CLEARED

        # 2. Negative gates: < 12.0h turnaround violation, revoked C2PA consent, & OTIO CHK-15
        sephora = get_preset_bible("sephora-pulse")
        prof_seph = get_domain_casting_hmu_profile(sephora)

        bad_turn = synthesize_casting_hmu_manifest(
            sephora,
            domain_profile={**prof_seph, "set_call_hhmm": "07:00", "projected_wrap_hhmm": "21:30"},
        )
        assert bad_turn.turnaround_ok is False
        assert all(lk.turnaround_hours < 12.0 and lk.turnaround_ok is False for lk in bad_turn.hmu_looks)

        bad_c2pa = synthesize_casting_hmu_manifest(
            sephora,
            domain_profile={**prof_seph, "c2pa_consent_verified": False},
        )
        assert bad_c2pa.all_c2pa_consented is False
        assert bad_c2pa.residual_status == ResidualCycleStatusEnum.CONSENT_GATE_BLOCKED

        b_chk15 = sephora.model_copy(deep=True)
        b_chk15.master_casting_hmu = bad_turn
        otio_chk15 = compile_otio_coherence_manifest(b_chk15, auto_reconcile=False)
        chk15 = next(
            c for c in otio_chk15.coherence_checks
            if c.pair == CoherenceDomainPairEnum.CASTING_HMU_VS_DCO_TURNAROUND
        )
        assert chk15.check_id == "CHK-15-CASTING-HMU-DCO-TURNAROUND"
        assert chk15.status == CoherenceCheckStatusEnum.CONFLICT
        assert otio_chk15.shoot_day_ready is False

        b_chk15_c2pa = sephora.model_copy(deep=True)
        b_chk15_c2pa.master_casting_hmu = bad_c2pa
        otio_c2pa = compile_otio_coherence_manifest(b_chk15_c2pa, auto_reconcile=False)
        chk15_c2pa = next(
            c for c in otio_c2pa.coherence_checks
            if c.pair == CoherenceDomainPairEnum.CASTING_HMU_VS_DCO_TURNAROUND
        )
        assert chk15_c2pa.status == CoherenceCheckStatusEnum.CONFLICT

        # 3. Exports + CLI + BagIt routing
        cast_dir = tmp_path / "cast_exports"
        paths = export_casting_hmu_bundle(sephora, cast_dir)
        for key in ("casting_hmu_json", "sag_residuals_csv", "hmu_bible_md", "talent_calls_csv"):
            assert paths[key].is_file()
        cast_json = json.loads(paths["casting_hmu_json"].read_text(encoding="utf-8"))
        assert cast_json["turnaround_ok"] is True and cast_json["all_c2pa_consented"] is True
        with paths["sag_residuals_csv"].open(encoding="utf-8") as fh:
            res_rows = list(csv.DictReader(fh))
        assert len(res_rows) >= 1 and "dco_residual_surcharge_usd" in res_rows[0]
        with paths["talent_calls_csv"].open(encoding="utf-8") as fh:
            call_rows = list(csv.DictReader(fh))
        assert len(call_rows) >= 1 and "talent_call_hhmm" in call_rows[0]
        assert "Hair, Makeup & Prosthetics Continuity Matrix" in paths["hmu_bible_md"].read_text(encoding="utf-8")

        seph_json = tmp_path / "sephora_cast.json"
        seph_json.write_text(sephora.model_dump_json(indent=2), encoding="utf-8")

        cli_cast_dir = tmp_path / "cli_cast_bundle"
        assert cli_main(["export", "--format", "casting-hmu", "--bible-file", str(seph_json), "-o", str(cli_cast_dir)]) == 0
        for fname in (
            "casting_hmu_manifest.json",
            "sag_session_residual_ledger.csv",
            "hmu_continuity_bible.md",
            "talent_call_times_schedule.csv",
        ):
            assert (cli_cast_dir / fname).is_file()

        cli_flags_dir = tmp_path / "cli_cast_flags"
        assert cli_main([
            "export", "--format", "edl", "--sag-residuals-csv", "--hmu-bible-md",
            "--bible-file", str(seph_json), "-o", str(cli_flags_dir),
        ]) == 0
        assert (cli_flags_dir / "sag_session_residual_ledger.csv").is_file()
        assert (cli_flags_dir / "hmu_continuity_bible.md").is_file()

        assert classify_artifact_department("casting_hmu_manifest.json") == VaultDepartmentEnum.LEGAL_SAFETY_QC
        assert classify_artifact_department("sag_session_residual_ledger.csv") == VaultDepartmentEnum.LEGAL_SAFETY_QC
        assert classify_artifact_department("hmu_continuity_bible.md") == VaultDepartmentEnum.LEGAL_SAFETY_QC
        assert classify_artifact_department("talent_call_times_schedule.csv") == VaultDepartmentEnum.EDITORIAL_TIMELINES
        vault_m = compile_archive_vault_manifest(sephora, output_dir=cli_cast_dir)
        vault_depts = {e.filename: e.vault_department for e in vault_m.entries}
        assert vault_depts["casting_hmu_manifest.json"] == VaultDepartmentEnum.LEGAL_SAFETY_QC
        assert vault_depts["sag_session_residual_ledger.csv"] == VaultDepartmentEnum.LEGAL_SAFETY_QC
        assert vault_depts["hmu_continuity_bible.md"] == VaultDepartmentEnum.LEGAL_SAFETY_QC
        assert vault_depts["talent_call_times_schedule.csv"] == VaultDepartmentEnum.EDITORIAL_TIMELINES

    def test_v228_prompt_auditor_hud_shift_guard_council_and_pipeline(self, tmp_path: Path):
        import json
        import re
        import shutil
        import subprocess
        from omni_director import DirectorPipeline, verify_bundle_checksums
        from omni_director.agents.council import ProductCouncilOrchestrator, ProductManagerAgent
        from omni_director.presets import get_preset_bible
        from omni_director.telemetry import SAFE_KEYS, SECRET_PATTERN
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.nle_export import export_all_nle_artifacts
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )

        # 1. Prompt Auditor: audit, self-heal & clean stripping for [EQUIPMENT_RENTAL:] & [CASTING_HMU:]
        ikea = get_preset_bible("ikea-asmr")
        sc = ikea.scenes[0].model_copy(deep=True)
        sc.omni_prose_prompt = re.sub(r"\[(?:EQUIPMENT_RENTAL|CASTING_HMU):[^\]]*\]", "", sc.omni_prose_prompt).strip()
        b_heal = ikea.model_copy(deep=True)
        healed = heal_omni_scene_prompt(sc, bible=b_heal)
        assert "[EQUIPMENT_RENTAL:" in healed.healed_prompt
        assert "[CASTING_HMU:" in healed.healed_prompt
        assert healed.audit.equipment_rental_compliant is True
        assert healed.audit.casting_hmu_compliant is True

        sc_tok = sc.model_copy(deep=True)
        sc_tok.omni_prose_prompt = healed.healed_prompt
        audit_ok = audit_omni_scene_prompt(sc_tok, bible=b_heal)
        assert audit_ok.equipment_rental_compliant is True
        assert audit_ok.casting_hmu_compliant is True

        b_bad = b_heal.model_copy(deep=True)
        b_bad.master_equipment_rental.coi_cap_ok = False
        b_bad.master_casting_hmu.turnaround_ok = False
        audit_bad = audit_omni_scene_prompt(sc_tok, bible=b_bad)
        assert audit_bad.equipment_rental_compliant is False
        assert audit_bad.casting_hmu_compliant is False

        cleaned = compile_clean_omni_prompt(healed.healed_prompt)
        assert "[EQUIPMENT_RENTAL:" not in cleaned
        assert "[CASTING_HMU:" not in cleaned

        # 2. Full DirectorPipeline + export_all_nle_artifacts + Telemetry SAFE_KEYS + Council 100.0/100.0
        run_dir = tmp_path / "pipeline_v228"
        pipe_bundle = DirectorPipeline().run(
            preset_name="ikea-asmr",
            output_dir=str(run_dir),
            dry_run=True,
            render_video=False,
            run_council=False,
        )
        export_all_nle_artifacts(pipe_bundle.bible, run_dir, fps=24)

        new_safe_keys = (
            "equipment_rental_token",
            "rental_line_items_count",
            "rental_total_cost_usd",
            "rental_replacement_value_usd",
            "truck_pack_utilization_pct",
            "prep_checkout_cleared",
            "casting_hmu_token",
            "casting_principals_count",
            "hmu_max_chair_minutes",
            "sag_session_residuals_usd",
            "dco_residual_multiplier_usd",
            "casting_turnaround_ok",
        )
        for k in new_safe_keys:
            assert k in SAFE_KEYS, f"Missing SAFE_KEY: {k}"

        tel_raw = (run_dir / "telemetry.json").read_text(encoding="utf-8")
        assert not SECRET_PATTERN.search(tel_raw)
        tel_data = json.loads(tel_raw)
        for k in new_safe_keys:
            assert k in tel_data["metadata"] and tel_data["metadata"][k] != "[REDACTED]"
            assert k in tel_data["audit_summary"] and tel_data["audit_summary"][k] != "[REDACTED]"

        rep = ProductCouncilOrchestrator().audit(pipe_bundle, output_dir=run_dir, auto_heal=True)
        assert rep.passed is True
        assert rep.critical_findings_count == 0
        assert rep.overall_score == 100.0

        proposals = ProductManagerAgent().inspect_product(pipe_bundle.bible)
        prop_ids = {p.feature_id for p in proposals}
        assert {"PM-FEAT-055", "PM-FEAT-056"}.issubset(prop_ids)

        ok_chk, errs_chk = verify_bundle_checksums(run_dir)
        assert ok_chk is True and errs_chk == [], f"Checksum drift: {errs_chk}"

        # 3. Dark-Room Cinema HTML v2.28.0 HUD markers, shift guard, hotkeys '<' / '>' & node --check
        html_dir = tmp_path / "hud_v228"
        html = compile_storyboard_html(pipe_bundle, html_dir).read_text(encoding="utf-8")
        for marker in (
            'id="btn-equipment-rental-animatic"',
            'id="modal-equipment-rental"',
            'id="equipment-truck-pack-svg"',
            'id="btn-casting-hmu-animatic"',
            'id="modal-casting-hmu"',
            'id="casting-hmu-timeline-svg"',
            "'equipmentrental'",
            "'castinghmu'",
            "dept-status-badge",
            "[?] Palette",
            "e.code === 'Comma' && !e.shiftKey",
            "e.code === 'Period' && !e.shiftKey",
            "e.key === '<'",
            "e.key === '>'",
        ):
            assert marker in html, f"Missing v2.28 HUD marker: {marker}"

        node_bin = shutil.which("node")
        if node_bin:
            scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, re.DOTALL)
            assert len(scripts) >= 1
            js_file = html_dir / "hud_scripts_check.js"
            js_file.write_text("\n".join(scripts), encoding="utf-8")
            proc = subprocess.run([node_bin, "--check", str(js_file)], capture_output=True, text=True)
            assert proc.returncode == 0, f"node --check failed: {proc.stderr}"



class TestV229Suite:
    """Comprehensive verification suite for v2.29.0 (PM-FEAT-057, PM-FEAT-058 & cross-cutting hardening)."""

    def test_v229_temporal_identity_qa_and_six_domain_calibration(self, tmp_path: Path):
        import csv
        import json
        from omni_director.cli import main as cli_main
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            create_bible,
            get_domain_temporal_identity_profile,
            get_preset_bible,
        )
        from omni_director.schemas import (
            CoherenceDomainPairEnum,
            MasterTemporalIdentityManifest,
            TemporalQaVerdictEnum,
        )
        from omni_director.tools.archive_vault import (
            VaultDepartmentEnum,
            classify_artifact_department,
        )
        from omni_director.tools.otio_coherence import compile_otio_coherence_manifest
        from omni_director.tools.temporal_identity_qa import (
            compile_temporal_identity_manifest,
            export_temporal_identity_bundle,
            format_temporal_identity_token,
        )

        # 1. All 6 domain archetypes calibrate cleanly and pass temporal QA
        for dom in DOMAIN_ARCHETYPES:
            prof = get_domain_temporal_identity_profile(dom)
            assert prof["min_cosine_sim"] >= 0.85
            assert prof["max_flicker_index"] <= 0.20
            b = create_bible(
                project_title=f"v229_tid_{dom}",
                creative_brief=f"Commercial spot for {dom}",
                domain_archetype=dom,
            )
            manifest = compile_temporal_identity_manifest(b, domain_profile=prof)
            assert isinstance(manifest, MasterTemporalIdentityManifest)
            assert manifest.temporal_qa_passed is True
            assert manifest.mean_identity_similarity >= 0.85
            assert manifest.max_flicker_index <= 0.25
            assert manifest.retake_flagged_scenes == []
            assert manifest.locked_scenes_count == len(b.scenes)

        # 2. Mode B continuous extension lineage (sephora-extension-40s) + bundle exports + BagIt routing
        seph40 = get_preset_bible("sephora-extension-40s")
        assert seph40.master_temporal_identity is not None
        assert seph40.master_temporal_identity.temporal_qa_passed is True
        assert all(sc.temporal_identity_spec is not None for sc in seph40.scenes)

        out_dir = tmp_path / "tid_exports"
        paths = export_temporal_identity_bundle(seph40, out_dir)
        assert set(paths.keys()) == {
            "temporal_json",
            "identity_matrix_csv",
            "retake_triage_md",
            "anchor_lineage_json",
        }
        for p in paths.values():
            assert p.is_file() and p.stat().st_size > 0

        lineage = json.loads(paths["anchor_lineage_json"].read_text(encoding="utf-8"))
        assert lineage.get("three_anchor_ceiling_respected") is True
        assert any(n.get("node_type") == "nano_banana_anchor" for n in lineage.get("nodes", []))
        assert any(e.get("relation") == "mode_b_frame_anchor_handoff" for e in lineage.get("edges", []))

        with paths["identity_matrix_csv"].open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        assert len(rows) == len(seph40.scenes)

        assert classify_artifact_department("temporal_identity_manifest.json") == VaultDepartmentEnum.COLOR_VFX_HDR
        assert classify_artifact_department("anchor_lineage_graph.json") == VaultDepartmentEnum.COLOR_VFX_HDR
        assert classify_artifact_department("cross_shot_identity_matrix.csv") == VaultDepartmentEnum.LEGAL_SAFETY_QC
        assert classify_artifact_department("temporal_retake_triage.md") == VaultDepartmentEnum.LEGAL_SAFETY_QC

        # 3. OTIO CHK-16 check (pass & conflict detection)
        otio_ok = compile_otio_coherence_manifest(seph40)
        pairs = {c.pair for c in otio_ok.coherence_checks}
        assert CoherenceDomainPairEnum.TEMPORAL_IDENTITY_VS_RENDER_ECONOMICS in pairs
        assert len(pairs) == len(CoherenceDomainPairEnum) == 25

        b_bad = seph40.model_copy(deep=True)
        b_bad.master_temporal_identity.temporal_qa_passed = False
        b_bad.master_temporal_identity.scene_specs[0].verdict = TemporalQaVerdictEnum.RETAKE_REQUIRED
        otio_bad = compile_otio_coherence_manifest(b_bad)
        chk16_bad = [
            c for c in otio_bad.coherence_checks
            if c.pair == CoherenceDomainPairEnum.TEMPORAL_IDENTITY_VS_RENDER_ECONOMICS
        ]
        assert chk16_bad and chk16_bad[0].status.value != "pass"

        # 4. Token formatter + CLI exports
        tok = format_temporal_identity_token(seph40.scenes[0], seph40)
        assert tok.startswith("[TEMPORAL_IDENTITY:")
        bible_json = tmp_path / "seph40.json"
        bible_json.write_text(seph40.model_dump_json(indent=2), encoding="utf-8")
        cli_out = tmp_path / "cli_tid"
        assert cli_main([
            "export", "--format", "temporal-identity",
            "--bible-file", str(bible_json), "-o", str(cli_out),
        ]) == 0
        for fname in (
            "temporal_identity_manifest.json",
            "cross_shot_identity_matrix.csv",
            "temporal_retake_triage.md",
            "anchor_lineage_graph.json",
        ):
            assert (cli_out / fname).is_file()

    def test_v229_crew_payroll_comms_and_walkie_matrix(self, tmp_path: Path):
        import csv
        from omni_director.cli import main as cli_main
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            create_bible,
            get_domain_crew_payroll_comms_profile,
            get_preset_bible,
        )
        from omni_director.schemas import (
            CoherenceDomainPairEnum,
            CrewUnionLocalEnum,
            MasterCrewPayrollCommsManifest,
        )
        from omni_director.tools.archive_vault import (
            VaultDepartmentEnum,
            classify_artifact_department,
        )
        from omni_director.tools.crew_payroll_comms import (
            compile_crew_payroll_comms_manifest,
            export_crew_payroll_comms_bundle,
            format_crew_comms_token,
        )
        from omni_director.tools.otio_coherence import compile_otio_coherence_manifest

        # 1. All 6 domain archetypes calibrate cleanly within AICP Section B caps & 10h+ turnaround
        for dom in DOMAIN_ARCHETYPES:
            prof = get_domain_crew_payroll_comms_profile(dom)
            b = create_bible(
                project_title=f"v229_crew_{dom}",
                creative_brief=f"Commercial production for {dom}",
                domain_archetype=dom,
            )
            manifest = compile_crew_payroll_comms_manifest(b, domain_profile=prof)
            assert isinstance(manifest, MasterCrewPayrollCommsManifest)
            assert manifest.headcount >= 6
            assert manifest.union_signatory_parity_ok is True
            assert manifest.all_turnaround_ok is True
            assert manifest.emergency_channel_aligned is True
            assert manifest.total_crew_payroll_usd <= manifest.aicp_section_b_cap_usd
            assert len(manifest.walkie_channels) >= 8
            if dom == "culinary_asmr":
                assert all(dm.union_local == CrewUnionLocalEnum.NON_UNION for dm in manifest.deal_memos)

        # 2. Bundle export + BagIt routing + OTIO CHK-17
        ikea = get_preset_bible("ikea-asmr")
        assert ikea.master_crew_payroll_comms is not None
        out_dir = tmp_path / "crew_exports"
        paths = export_crew_payroll_comms_bundle(ikea, out_dir)
        assert set(paths.keys()) == {
            "crew_json",
            "deal_memos_csv",
            "walkie_plan_csv",
            "crew_summary_md",
        }
        for p in paths.values():
            assert p.is_file() and p.stat().st_size > 0

        with paths["walkie_plan_csv"].open(encoding="utf-8") as fh:
            walkie_rows = list(csv.DictReader(fh))
        assert len(walkie_rows) >= 8

        assert classify_artifact_department("crew_payroll_comms_manifest.json") == VaultDepartmentEnum.LEGAL_SAFETY_QC
        assert classify_artifact_department("crew_deal_memos_overtime.csv") == VaultDepartmentEnum.LEGAL_SAFETY_QC
        assert classify_artifact_department("crew_wrap_payroll_summary.md") == VaultDepartmentEnum.LEGAL_SAFETY_QC
        assert classify_artifact_department("walkie_ifb_channel_plan.csv") == VaultDepartmentEnum.EDITORIAL_TIMELINES

        otio_ok = compile_otio_coherence_manifest(ikea)
        pairs = {c.pair for c in otio_ok.coherence_checks}
        assert CoherenceDomainPairEnum.CREW_PAYROLL_VS_AICP_SAFETY in pairs

        b_bad = ikea.model_copy(deep=True)
        b_bad.master_crew_payroll_comms.all_turnaround_ok = False
        b_bad.master_crew_payroll_comms.emergency_channel_aligned = False
        otio_bad = compile_otio_coherence_manifest(b_bad)
        chk17_bad = [
            c for c in otio_bad.coherence_checks
            if c.pair == CoherenceDomainPairEnum.CREW_PAYROLL_VS_AICP_SAFETY
        ]
        assert chk17_bad and chk17_bad[0].status.value != "pass"

        # 3. Token formatter + CLI granular export
        tok = format_crew_comms_token(ikea.scenes[0], ikea)
        assert tok.startswith("[CREW_COMMS:")
        bible_json = tmp_path / "ikea.json"
        bible_json.write_text(ikea.model_dump_json(indent=2), encoding="utf-8")
        cli_out = tmp_path / "cli_crew"
        assert cli_main([
            "export", "--format", "crew-payroll",
            "--bible-file", str(bible_json), "-o", str(cli_out),
        ]) == 0
        for fname in (
            "crew_payroll_comms_manifest.json",
            "crew_deal_memos_overtime.csv",
            "walkie_ifb_channel_plan.csv",
            "crew_wrap_payroll_summary.md",
        ):
            assert (cli_out / fname).is_file()

    def test_v229_auditor_pipeline_council_doctor_cross_cutting_and_hud(self, tmp_path: Path):
        import json
        import re
        import shutil
        import subprocess
        from types import SimpleNamespace
        from omni_director.agents.agent import DirectorPipeline
        from omni_director.agents.council import ProductCouncilOrchestrator, ProductManagerAgent
        from omni_director.config import DirectorConfig
        from omni_director.doctor import CheckStatus, run_doctor
        from omni_director.presets import get_preset_bible
        from omni_director.telemetry import (
            KNOWN_PRODUCTION_ARTIFACTS,
            SAFE_KEYS,
            SECRET_PATTERN,
            RuntimeTelemetry,
            verify_bundle_checksums,
        )
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.html_hud_v216 import build_v216_hud_bundle
        from omni_director.tools.nle_export import export_all_nle_artifacts
        from omni_director.tools.omni_video import (
            GeminiOmniVideoEngine,
            _call_with_exponential_backoff,
            _detect_reference_image_mime,
        )
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )

        # 1. Cross-cutting fixes: MIME detection, backoff, fallback_reason, telemetry temp path, doctor parity
        assert _detect_reference_image_mime(Path("PLATE.SVG")) == "image/svg+xml"
        assert _detect_reference_image_mime(Path("plate.JPEG")) == "image/jpeg"
        assert _detect_reference_image_mime(Path("plate.webp")) == "image/webp"
        assert _detect_reference_image_mime(Path("plate.png")) == "image/png"

        attempts = {"n": 0}
        sleeps = []

        def flaky_call():
            attempts["n"] += 1
            if attempts["n"] < 3:
                raise RuntimeError("429 Resource Exhausted")
            return "ok"

        res, retries_used = _call_with_exponential_backoff(
            flaky_call, max_retries=3, base_backoff_sec=0.25, sleeper=sleeps.append
        )
        assert res == "ok" and retries_used == 2 and attempts["n"] == 3 and sleeps == [0.25, 0.5]

        ikea = get_preset_bible("ikea-asmr")
        cfg_no_key = DirectorConfig(dry_run=False, output_dir=str(tmp_path / "sim_vid"))
        cfg_no_key.api_key = ""
        vid_res_list = GeminiOmniVideoEngine(config=cfg_no_key).render_production_scenes(
            ikea, scene_filter=[1]
        )
        assert len(vid_res_list) == 1
        assert vid_res_list[0]["status"] == "dry-run-completed"
        assert vid_res_list[0].get("fallback_reason") == "missing_api_key"

        tel = RuntimeTelemetry(project_title="test_atomic")
        tel_path = tel.write_json(tmp_path / "tel_test" / "telemetry.json")
        assert tel_path.is_file()
        assert not list((tmp_path / "tel_test").glob("*.tmp_*"))

        doc = run_doctor()
        assert doc.passed is True
        checks_by_name = {c.name: c for c in doc.checks}
        assert checks_by_name["artifact_telemetry_parity"].status == CheckStatus.PASS
        assert checks_by_name["artifact_telemetry_parity"].details["known_artifacts"] >= 217
        assert checks_by_name["artifact_telemetry_parity"].details["safe_keys_count"] >= 160
        assert checks_by_name["version_metadata_parity"].status == CheckStatus.PASS

        # 2. Prompt Auditor + Self-Healing + Clean Stripping for [TEMPORAL_IDENTITY:] & [CREW_COMMS:]
        sc = ikea.scenes[0].model_copy(deep=True)
        sc.omni_prose_prompt = re.sub(r"\[(?:TEMPORAL_IDENTITY|CREW_COMMS):[^\]]*\]", "", sc.omni_prose_prompt).strip()
        b_heal = ikea.model_copy(deep=True)
        healed = heal_omni_scene_prompt(sc, bible=b_heal)
        assert "[TEMPORAL_IDENTITY:" in healed.healed_prompt
        assert "[CREW_COMMS:" in healed.healed_prompt
        assert healed.audit.temporal_identity_compliant is True
        assert healed.audit.crew_payroll_compliant is True

        sc_tok = sc.model_copy(deep=True)
        sc_tok.omni_prose_prompt = healed.healed_prompt
        audit_ok = audit_omni_scene_prompt(sc_tok, bible=b_heal)
        assert audit_ok.temporal_identity_compliant is True
        assert audit_ok.crew_payroll_compliant is True

        b_bad = b_heal.model_copy(deep=True)
        b_bad.master_temporal_identity.temporal_qa_passed = False
        b_bad.master_crew_payroll_comms.all_turnaround_ok = False
        audit_bad = audit_omni_scene_prompt(sc_tok, bible=b_bad)
        assert audit_bad.temporal_identity_compliant is False
        assert audit_bad.crew_payroll_compliant is False

        cleaned = compile_clean_omni_prompt(healed.healed_prompt)
        assert "[TEMPORAL_IDENTITY:" not in cleaned
        assert "[CREW_COMMS:" not in cleaned

        # 3. Full DirectorPipeline + NLE Export + Telemetry SAFE_KEYS + Council 100.0/100.0
        run_dir = tmp_path / "pipeline_v229"
        pipe_bundle = DirectorPipeline().run(
            preset_name="ikea-asmr",
            output_dir=str(run_dir),
            dry_run=True,
            render_video=False,
            run_council=False,
        )
        export_all_nle_artifacts(pipe_bundle.bible, run_dir, fps=24)

        v229_safe_keys = (
            "temporal_identity_token",
            "temporal_mean_identity_sim",
            "temporal_max_flicker_index",
            "temporal_retake_scenes_count",
            "temporal_retake_reserve_usd",
            "temporal_qa_passed",
            "crew_comms_token",
            "crew_headcount",
            "crew_total_payroll_usd",
            "crew_overtime_share_pct",
            "crew_turnaround_ok",
            "walkie_channels_assigned",
        )
        for k in v229_safe_keys:
            assert k in SAFE_KEYS, f"Missing SAFE_KEY: {k}"

        tel_raw = (run_dir / "telemetry.json").read_text(encoding="utf-8")
        assert not SECRET_PATTERN.search(tel_raw)
        tel_data = json.loads(tel_raw)
        for k in v229_safe_keys:
            assert k in tel_data["metadata"] and tel_data["metadata"][k] != "[REDACTED]"
            assert k in tel_data["audit_summary"] and tel_data["audit_summary"][k] != "[REDACTED]"

        rep = ProductCouncilOrchestrator().audit(pipe_bundle, output_dir=run_dir, auto_heal=True)
        assert rep.passed is True
        assert rep.critical_findings_count == 0
        assert rep.overall_score == 100.0

        proposals = ProductManagerAgent().inspect_product(pipe_bundle.bible)
        prop_ids = {p.feature_id for p in proposals}
        assert {"PM-FEAT-057", "PM-FEAT-058"}.issubset(prop_ids)

        ok_chk, errs_chk = verify_bundle_checksums(run_dir)
        assert ok_chk is True and errs_chk == [], f"Checksum drift: {errs_chk}"

        # 4. Dark-Room Cinema HTML v2.29.0 HUD, modal hotkey bleed fix, offline font stack & Command Palette sync
        v216_js = build_v216_hud_bundle(ikea)["scripts"]
        cmd_block_match = re.search(r"const V216_HUD_COMMANDS = \[(.*?)\];", v216_js, re.DOTALL)
        assert cmd_block_match is not None
        cmd_ids = re.findall(r"\{\s*id:\s*'([^']+)'", cmd_block_match.group(1))
        assert len(cmd_ids) == len(set(cmd_ids)) and len(cmd_ids) >= 55
        assert {"temporalidentity", "crewpayroll"}.issubset(set(cmd_ids))

        html_dir = tmp_path / "hud_v229"
        html = compile_storyboard_html(pipe_bundle, html_dir).read_text(encoding="utf-8")
        for marker in (
            'id="btn-temporal-identity-animatic"',
            'id="modal-temporal-identity"',
            'id="temporal-identity-drift-svg"',
            'id="btn-crew-payroll-animatic"',
            'id="modal-crew-payroll-comms"',
            'id="crew-overtime-walkie-svg"',
            "'temporalidentity'",
            "'crewpayroll'",
            "e.key === 'F8'",
            "e.key === 'F9'",
            "_activeModalOpen",
            "--font-mono",
        ):
            assert marker in html, f"Missing v2.29 HUD marker: {marker}"

        node_bin = shutil.which("node")
        if node_bin:
            scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, re.DOTALL)
            assert len(scripts) >= 1
            js_file = html_dir / "hud_scripts_check.js"
            js_file.write_text("\n".join(scripts), encoding="utf-8")
            proc = subprocess.run([node_bin, "--check", str(js_file)], capture_output=True, text=True)
            assert proc.returncode == 0, f"node --check failed: {proc.stderr}"


class TestV230PackshotLookdevAndProductionFinanceFeatures:
    """Comprehensive tests for PM-FEAT-059, PM-FEAT-060, and all 8 v2.30.0 cross-cutting fixes."""

    def test_pm_feat_059_packshot_lookdev_and_pbr_pipeline(self, tmp_path: Path):
        import csv
        import json
        from omni_director.cli import main as cli_main
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            create_bible,
            get_domain_product_packshot_profile,
            get_preset_bible,
        )
        from omni_director.schemas import (
            CoherenceCheckStatusEnum,
            CoherenceDomainPairEnum,
            LabelLegibilityStatusEnum,
            MasterProductPackshotManifest,
            PackshotAngleZoneEnum,
            PbrMaterialShaderSpec,
            ScenePackshotLockSpec,
            SkuDimensionsSpec,
        )
        from omni_director.tools.archive_vault import (
            VaultDepartmentEnum,
            _guess_mime_type,
            classify_artifact_department,
        )
        from omni_director.tools.otio_coherence import (
            compile_otio_coherence_manifest,
            reconcile_cross_department_conflicts,
        )
        from omni_director.tools.product_packshot_lookdev import (
            compile_product_packshot_manifest,
            compute_fresnel_f0,
            compute_projected_label_px,
            export_product_packshot_bundle,
            format_packshot_lookdev_token,
        )

        # 1. Domain profiles across all 6 archetypes + optical projection, Fresnel F0, drift & reframe
        for dom in DOMAIN_ARCHETYPES:
            prof = get_domain_product_packshot_profile(dom)
            assert prof["domain_archetype"] == dom
            assert len(prof.get("sku_catalog", [])) >= 1
            assert len(prof.get("pbr_shaders", [])) >= 1

            b = create_bible(
                dom,
                project_title=f"v230_packshot_{dom}",
                creative_brief=f"Hero product packshot production for {dom}",
            )
            manifest = compile_product_packshot_manifest(b, domain_profile=prof)
            assert isinstance(manifest, MasterProductPackshotManifest)
            assert manifest.packshot_lookdev_token.startswith("[PACKSHOT_LOCK:")
            assert len(manifest.sku_catalog) >= 1
            assert all(isinstance(sku, SkuDimensionsSpec) for sku in manifest.sku_catalog)
            assert len(manifest.pbr_shaders) >= 1
            assert all(isinstance(sh, PbrMaterialShaderSpec) for sh in manifest.pbr_shaders)
            assert len(manifest.scene_locks) == len(b.scenes)
            assert all(isinstance(sl, ScenePackshotLockSpec) for sl in manifest.scene_locks)
            assert manifest.min_projected_label_px >= 18.0
            assert manifest.ocr_legibility_passed is True
            assert all(sl.projected_label_height_px >= 18.0 for sl in manifest.scene_locks)
            assert all(sl.reframe_containment_pct >= 95.0 for sl in manifest.scene_locks)
            if dom == "luxury_fashion":
                assert manifest.max_scale_drift_pct <= 2.0

        # Pinhole 1080p projection & Fresnel F0 math
        proj_px = compute_projected_label_px(
            label_zone_height_mm=40.0,
            focal_length_mm=50.0,
            distance_m=1.5,
            sensor_height_mm=24.0,
            angle_zone=PackshotAngleZoneEnum.FRONT_ORTHO_LABEL,
            frame_height_px=1080.0,
        )
        assert proj_px >= 18.0
        assert compute_fresnel_f0(1.5, 0.0) == pytest.approx(0.04, abs=1e-4)
        assert compute_fresnel_f0(1.5, 1.0) == pytest.approx(0.85, abs=1e-4)

        # __setattr__ aliases on MasterProductionBible and ScenePromptSpec
        ikea = get_preset_bible("ikea-asmr")
        assert ikea.master_product_packshot is not None
        b_alias = ikea.model_copy(deep=True)
        sample_manifest = ikea.master_product_packshot.model_copy(deep=True)
        b_alias.master_product_packshot = None
        b_alias.product_packshot = sample_manifest
        assert b_alias.master_product_packshot is sample_manifest
        sample_manifest2 = ikea.master_product_packshot.model_copy(deep=True)
        b_alias.packshot_manifest = sample_manifest2
        assert b_alias.master_product_packshot is sample_manifest2

        sc_alias = b_alias.scenes[0].model_copy(deep=True)
        sample_lock = sample_manifest.scene_locks[0].model_copy(deep=True)
        sc_alias.packshot_lock_spec = None
        sc_alias.product_packshot = sample_lock
        assert sc_alias.packshot_lock_spec is sample_lock
        sample_lock2 = sample_manifest.scene_locks[0].model_copy(deep=True)
        sc_alias.packshot_lock = sample_lock2
        assert sc_alias.packshot_lock_spec is sample_lock2

        # Adverse failing case: projected_label_height_px < 18.0 -> ocr_legibility_passed is False
        bad_ps = compile_product_packshot_manifest(ikea, domain_profile={"camera_distance_m": 25.0})
        assert bad_ps.min_projected_label_px < 18.0
        assert bad_ps.ocr_legibility_passed is False
        assert any(
            sl.projected_label_height_px < 18.0
            and sl.legibility_status == LabelLegibilityStatusEnum.ILLEGIBLE_BELOW_THRESHOLD
            for sl in bad_ps.scene_locks
        )

        # 2. Bundle export (4 artifacts), .mtl shader checks, BagIt routing & MIME
        out_dir = tmp_path / "packshot_exports"
        paths = export_product_packshot_bundle(ikea, out_dir)
        assert set(paths.keys()) == {
            "packshot_json",
            "sku_scale_csv",
            "pbr_mtl",
            "packshot_qc_md",
        }
        for p in paths.values():
            assert p.is_file() and p.stat().st_size > 0

        ps_json_data = json.loads(paths["packshot_json"].read_text(encoding="utf-8"))
        assert ps_json_data["ocr_legibility_passed"] is True
        assert ps_json_data["min_projected_label_px"] >= 18.0

        with paths["sku_scale_csv"].open(encoding="utf-8") as fh:
            scale_rows = list(csv.DictReader(fh))
        assert len(scale_rows) == len(ikea.scenes)

        mtl_text = paths["pbr_mtl"].read_text(encoding="utf-8")
        for mtl_tok in ("newmtl ", "Ni ", "Pr ", "Pm ", "Pc "):
            assert mtl_tok in mtl_text, f"Missing {mtl_tok} in pbr_shader_lookdev.mtl"

        assert classify_artifact_department("product_packshot_manifest.json") == VaultDepartmentEnum.COLOR_VFX_HDR
        assert classify_artifact_department("sku_dimensional_scale_matrix.csv") == VaultDepartmentEnum.CAMERA_OPTICS_VP
        assert classify_artifact_department("pbr_shader_lookdev.mtl") == VaultDepartmentEnum.COLOR_VFX_HDR
        assert classify_artifact_department("packshot_qc_brief.md") == VaultDepartmentEnum.COLOR_VFX_HDR
        assert _guess_mime_type("pbr_shader_lookdev.mtl") == "text/plain"

        # 3. OTIO CHK-18 pass + conflict detection + reconcile_cross_department_conflicts repair
        otio_ok = compile_otio_coherence_manifest(ikea)
        pairs = {c.pair for c in otio_ok.coherence_checks}
        assert CoherenceDomainPairEnum.PACKSHOT_VS_BRAND_USD_REFRAME in pairs
        assert len(pairs) == len(CoherenceDomainPairEnum) == 25
        chk18_ok = [c for c in otio_ok.coherence_checks if c.pair == CoherenceDomainPairEnum.PACKSHOT_VS_BRAND_USD_REFRAME]
        assert chk18_ok and chk18_ok[0].status == CoherenceCheckStatusEnum.PASS

        b_bad = ikea.model_copy(deep=True)
        b_bad.master_product_packshot.ocr_legibility_passed = False
        b_bad.master_product_packshot.min_projected_label_px = 12.0
        b_bad.master_product_packshot.max_scale_drift_pct = 8.5
        b_bad.master_product_packshot.scene_locks[0].projected_label_height_px = 12.0
        b_bad.master_product_packshot.scene_locks[0].scale_drift_pct = 8.5
        b_bad.master_product_packshot.scene_locks[0].reframe_containment_pct = 88.0
        b_bad.master_product_packshot.scene_locks[0].legibility_status = LabelLegibilityStatusEnum.ILLEGIBLE_BELOW_THRESHOLD
        otio_bad = compile_otio_coherence_manifest(b_bad, auto_reconcile=False)
        chk18_bad = [c for c in otio_bad.coherence_checks if c.pair == CoherenceDomainPairEnum.PACKSHOT_VS_BRAND_USD_REFRAME]
        assert chk18_bad and chk18_bad[0].status == CoherenceCheckStatusEnum.CONFLICT

        reconciled = reconcile_cross_department_conflicts(b_bad)
        otio_repaired = compile_otio_coherence_manifest(reconciled, auto_reconcile=False)
        chk18_repaired = [
            c for c in otio_repaired.coherence_checks
            if c.pair == CoherenceDomainPairEnum.PACKSHOT_VS_BRAND_USD_REFRAME
        ]
        assert chk18_repaired and chk18_repaired[0].status == CoherenceCheckStatusEnum.PASS

        # 4. Token formatter + CLI full & granular exports
        tok = format_packshot_lookdev_token(ikea.scenes[0], ikea)
        assert tok.startswith("[PACKSHOT_LOCK:")
        bible_json = tmp_path / "ikea_packshot.json"
        bible_json.write_text(ikea.model_dump_json(indent=2), encoding="utf-8")

        cli_out = tmp_path / "cli_packshot"
        assert cli_main([
            "export", "--format", "packshot-lookdev",
            "--bible-file", str(bible_json), "-o", str(cli_out),
        ]) == 0
        for fname in (
            "product_packshot_manifest.json",
            "sku_dimensional_scale_matrix.csv",
            "pbr_shader_lookdev.mtl",
            "packshot_qc_brief.md",
        ):
            assert (cli_out / fname).is_file()

        for flag, expected_file in (
            ("--packshot-json", "product_packshot_manifest.json"),
            ("--sku-scale-csv", "sku_dimensional_scale_matrix.csv"),
            ("--pbr-mtl", "pbr_shader_lookdev.mtl"),
            ("--packshot-md", "packshot_qc_brief.md"),
        ):
            g_out = tmp_path / f"cli_{flag.lstrip('-')}"
            assert cli_main([
                "export", flag, "--bible-file", str(bible_json), "-o", str(g_out),
            ]) == 0
            assert (g_out / expected_file).is_file()

    def test_pm_feat_060_production_finance_and_rebates_pipeline(self, tmp_path: Path):
        import csv
        import json
        from omni_director.cli import main as cli_main
        from omni_director.presets import (
            DOMAIN_ARCHETYPES,
            create_bible,
            get_domain_production_finance_profile,
            get_preset_bible,
        )
        from omni_director.schemas import (
            BillingMilestoneSpec,
            CoherenceCheckStatusEnum,
            CoherenceDomainPairEnum,
            MasterProductionFinanceManifest,
            MilestoneTrancheEnum,
            PoEncumbranceLineSpec,
            PoEncumbranceStatusEnum,
            TaxIncentiveEstimateSpec,
        )
        from omni_director.tools.archive_vault import (
            VaultDepartmentEnum,
            _guess_mime_type,
            classify_artifact_department,
        )
        from omni_director.tools.otio_coherence import (
            compile_otio_coherence_manifest,
            reconcile_cross_department_conflicts,
        )
        from omni_director.tools.production_finance_rebates import (
            compile_production_finance_manifest,
            export_production_finance_bundle,
            format_production_finance_token,
        )

        # 1. All 6 domain archetypes calibrate cleanly: 50/25/25 milestones, PO cap, positive liquidity, rebates
        for dom in DOMAIN_ARCHETYPES:
            prof = get_domain_production_finance_profile(dom)
            assert prof["domain_archetype"] == dom
            b = create_bible(
                dom,
                project_title=f"v230_finance_{dom}",
                creative_brief=f"Commercial production finance plan for {dom}",
            )
            manifest = compile_production_finance_manifest(b, domain_profile=prof)
            assert isinstance(manifest, MasterProductionFinanceManifest)
            assert manifest.production_finance_token.startswith("[FINANCE_LEDGER:")
            assert manifest.min_cash_trough_usd >= 0.0
            assert manifest.liquidity_positive is True
            assert manifest.total_po_committed_usd <= manifest.aicp_grand_total_usd
            assert len(manifest.milestones) == 3
            assert all(isinstance(ms, BillingMilestoneSpec) for ms in manifest.milestones)
            assert [ms.share_pct for ms in manifest.milestones] == [50.0, 25.0, 25.0]
            assert [ms.tranche for ms in manifest.milestones] == [
                MilestoneTrancheEnum.AWARD_PRE_PROD_50,
                MilestoneTrancheEnum.ROUGH_CUT_25,
                MilestoneTrancheEnum.FINAL_MASTER_25,
            ]
            assert len(manifest.po_ledger) >= 1
            assert all(isinstance(po, PoEncumbranceLineSpec) for po in manifest.po_ledger)
            assert isinstance(manifest.tax_incentive, TaxIncentiveEstimateSpec)
            expected_est_rebate = round(
                manifest.tax_incentive.qualified_spend_usd * (manifest.tax_incentive.rebate_rate_pct / 100.0),
                2,
            )
            assert manifest.tax_incentive.estimated_rebate_usd == pytest.approx(expected_est_rebate, abs=0.05)
            expected_net_rebate = round(
                max(0.0, manifest.tax_incentive.estimated_rebate_usd - manifest.tax_incentive.audit_cpa_fee_usd),
                2,
            )
            assert manifest.tax_incentive.net_effective_rebate_usd == pytest.approx(expected_net_rebate, abs=0.05)

        # __setattr__ aliases on MasterProductionBible & ScenePromptSpec
        ikea = get_preset_bible("ikea-asmr")
        assert ikea.master_production_finance is not None
        b_alias = ikea.model_copy(deep=True)
        fin_copy = ikea.master_production_finance.model_copy(deep=True)
        b_alias.master_production_finance = None
        b_alias.production_finance = fin_copy
        assert b_alias.master_production_finance is fin_copy
        fin_copy2 = ikea.master_production_finance.model_copy(deep=True)
        b_alias.finance_manifest = fin_copy2
        assert b_alias.master_production_finance is fin_copy2

        sc_alias = b_alias.scenes[0].model_copy(deep=True)
        alloc1 = fin_copy.scene_allocations[0].model_copy(deep=True)
        sc_alias.finance_allocation_spec = None
        sc_alias.production_finance = alloc1
        assert sc_alias.finance_allocation_spec is alloc1
        alloc2 = fin_copy.scene_allocations[0].model_copy(deep=True)
        sc_alias.finance_allocation = alloc2
        assert sc_alias.finance_allocation_spec is alloc2

        # Forced over-cap negative test -> DISPUTED_OVER_CAP & liquidity_positive is False
        bad_fin = compile_production_finance_manifest(ikea, domain_profile={"force_over_cap_usd": 500000.0})
        assert any(po.status == PoEncumbranceStatusEnum.DISPUTED_OVER_CAP for po in bad_fin.po_ledger)
        assert bad_fin.total_po_committed_usd > bad_fin.aicp_grand_total_usd
        assert bad_fin.liquidity_positive is False

        # 2. Bundle export (5 artifacts), QBO IIF markers, BagIt routing & MIME
        out_dir = tmp_path / "finance_exports"
        paths = export_production_finance_bundle(ikea, out_dir)
        assert set(paths.keys()) == {
            "finance_json",
            "po_ledger_csv",
            "milestone_schedule_csv",
            "cashflow_iif",
            "tax_rebate_md",
        }
        for p in paths.values():
            assert p.is_file() and p.stat().st_size > 0

        fin_json_data = json.loads(paths["finance_json"].read_text(encoding="utf-8"))
        assert fin_json_data["liquidity_positive"] is True

        with paths["po_ledger_csv"].open(encoding="utf-8") as fh:
            po_rows = list(csv.DictReader(fh))
        assert len(po_rows) == len(ikea.master_production_finance.po_ledger)

        with paths["milestone_schedule_csv"].open(encoding="utf-8") as fh:
            ms_rows = list(csv.DictReader(fh))
        assert len(ms_rows) == 3

        iif_text = paths["cashflow_iif"].read_text(encoding="utf-8")
        for iif_tok in ("!TRNS", "!SPL", "!ENDTRNS"):
            assert iif_tok in iif_text, f"Missing {iif_tok} in cashflow_ledger_qbo.iif"

        for fname in (
            "production_finance_manifest.json",
            "po_encumbrance_ledger.csv",
            "milestone_invoice_schedule.csv",
            "cashflow_ledger_qbo.iif",
            "tax_incentive_rebate_report.md",
        ):
            assert classify_artifact_department(fname) == VaultDepartmentEnum.LEGAL_SAFETY_QC
        assert _guess_mime_type("cashflow_ledger_qbo.iif") == "text/tab-separated-values"

        # 3. OTIO CHK-19 pass + conflict detection + reconcile_cross_department_conflicts repair
        otio_ok = compile_otio_coherence_manifest(ikea)
        chk19_ok = [c for c in otio_ok.coherence_checks if c.pair == CoherenceDomainPairEnum.FINANCE_ENCUMBRANCE_VS_AICP_LOCATION]
        assert chk19_ok and chk19_ok[0].status == CoherenceCheckStatusEnum.PASS

        b_bad = ikea.model_copy(deep=True)
        b_bad.master_production_finance = bad_fin
        otio_bad = compile_otio_coherence_manifest(b_bad, auto_reconcile=False)
        chk19_bad = [c for c in otio_bad.coherence_checks if c.pair == CoherenceDomainPairEnum.FINANCE_ENCUMBRANCE_VS_AICP_LOCATION]
        assert chk19_bad and chk19_bad[0].status == CoherenceCheckStatusEnum.CONFLICT

        reconciled = reconcile_cross_department_conflicts(b_bad)
        otio_repaired = compile_otio_coherence_manifest(reconciled, auto_reconcile=False)
        chk19_repaired = [
            c for c in otio_repaired.coherence_checks
            if c.pair == CoherenceDomainPairEnum.FINANCE_ENCUMBRANCE_VS_AICP_LOCATION
        ]
        assert chk19_repaired and chk19_repaired[0].status == CoherenceCheckStatusEnum.PASS

        # 4. Token formatter + CLI full & granular exports
        tok = format_production_finance_token(ikea.scenes[0], ikea)
        assert tok.startswith("[FINANCE_LEDGER:")
        bible_json = tmp_path / "ikea_finance.json"
        bible_json.write_text(ikea.model_dump_json(indent=2), encoding="utf-8")

        cli_out = tmp_path / "cli_finance"
        assert cli_main([
            "export", "--format", "production-finance",
            "--bible-file", str(bible_json), "-o", str(cli_out),
        ]) == 0
        for fname in (
            "production_finance_manifest.json",
            "po_encumbrance_ledger.csv",
            "milestone_invoice_schedule.csv",
            "cashflow_ledger_qbo.iif",
            "tax_incentive_rebate_report.md",
        ):
            assert (cli_out / fname).is_file()

        for flag, expected_file in (
            ("--finance-json", "production_finance_manifest.json"),
            ("--po-ledger-csv", "po_encumbrance_ledger.csv"),
            ("--milestone-billing-csv", "milestone_invoice_schedule.csv"),
            ("--cashflow-iif", "cashflow_ledger_qbo.iif"),
            ("--tax-rebate-md", "tax_incentive_rebate_report.md"),
        ):
            g_out = tmp_path / f"cli_{flag.lstrip('-')}"
            assert cli_main([
                "export", flag, "--bible-file", str(bible_json), "-o", str(g_out),
            ]) == 0
            assert (g_out / expected_file).is_file()

    def test_v230_cross_cutting_fixes_auditor_telemetry_hud_and_council(self, tmp_path: Path, monkeypatch):
        import inspect
        import json
        import re
        import shutil
        import subprocess
        from omni_director import schemas
        from omni_director.agents.agent import DirectorPipeline
        from omni_director.agents.council import (
            REQUIRED_HUD_HOTKEYS,
            ProductCouncilOrchestrator,
            ProductManagerAgent,
        )
        from omni_director.doctor import CheckStatus, run_doctor
        from omni_director.presets import (
            _hydrate_bible_domain_specs,
            create_bible,
            get_preset_bible,
        )
        from omni_director.schemas import DcoCellStatusEnum
        from omni_director.telemetry import (
            KNOWN_PRODUCTION_ARTIFACTS,
            SAFE_KEYS,
            SECRET_PATTERN,
            RuntimeTelemetry,
            _is_sensitive_key,
            verify_bundle_checksums,
        )
        from omni_director.tools import (
            color_grade,
            html_hud_v229,
            html_hud_v230,
        )
        from omni_director.tools.archive_vault import (
            VaultDepartmentEnum,
            classify_artifact_department,
        )
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.html_hud_v216 import build_v216_hud_bundle
        from omni_director.tools.nle_export import export_all_nle_artifacts
        from omni_director.tools.otio_coherence import reconcile_cross_department_conflicts
        from omni_director.tools.power_dmx_sustainability import estimate_lighting_rig_watts
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )

        # Fix #1: telemetry SAFE_KEYS contains all *_token manifest fields; zero redaction on tokens while api_key redacts
        expected_manifest_tokens = {
            "coherence_token",
            "archive_vault_token",
            "location_scout_token",
            "usd_stage_token",
            "vfx_matchmove_token",
            "prompt_ab_benchmark_token",
            "supervisor_token",
            "me_token",
            "rights_claims_token",
            "sustainability_token",
            "vfx_turnover_token",
            "insurance_wrap_token",
            "editorial_conform_token",
            "brand_revision_token",
            "dco_master_token",
            "turnover_master_token",
            "equipment_rental_token",
            "casting_hmu_token",
            "temporal_identity_token",
            "crew_comms_token",
            "packshot_lookdev_token",
            "production_finance_token",
        }
        assert expected_manifest_tokens.issubset(SAFE_KEYS)
        for tk in expected_manifest_tokens:
            assert _is_sensitive_key(tk) is False
        assert _is_sensitive_key("api_key") is True

        tel_check = RuntimeTelemetry(
            project_title="v230_safe_keys_check",
            metadata={
                "packshot_lookdev_token": "[PACKSHOT_LOCK: SC01 | label_px=85.0px]",
                "production_finance_token": "[FINANCE_LEDGER: SC01 | liquidity_ok=True]",
                "dco_master_token": "[DCO_MATRIX: campaign=M1]",
                "turnover_master_token": "[AUDIO_TURNOVER: format=aaf]",
                "api_key": "AIzaSySecretTestKey1234567890",
            },
        )
        sanitized = tel_check.to_dict()
        assert sanitized["metadata"]["packshot_lookdev_token"] == "[PACKSHOT_LOCK: SC01 | label_px=85.0px]"
        assert sanitized["metadata"]["production_finance_token"] == "[FINANCE_LEDGER: SC01 | liquidity_ok=True]"
        assert sanitized["metadata"]["dco_master_token"] == "[DCO_MATRIX: campaign=M1]"
        assert sanitized["metadata"]["turnover_master_token"] == "[AUDIO_TURNOVER: format=aaf]"
        assert sanitized["metadata"]["api_key"] == "[REDACTED]"

        # Fix #2: archive_vault classify_artifact_department routes prefixed/synthetic PM-FEAT-049..060 filenames
        pm049_060_routes = (
            ("custom_vfx_pull_sheet.csv", VaultDepartmentEnum.COLOR_VFX_HDR),            # 049
            ("custom_insurance_wrap_manifest.json", VaultDepartmentEnum.LEGAL_SAFETY_QC), # 050
            ("custom_editorial_conform_manifest.json", VaultDepartmentEnum.EDITORIAL_TIMELINES), # 051
            ("custom_brand_revision_manifest.json", VaultDepartmentEnum.LEGAL_SAFETY_QC), # 052
            ("custom_dco_campaign_matrix.json", VaultDepartmentEnum.MASTERING_IMF_PITCH), # 053
            ("custom_audio_aaf_manifest.json", VaultDepartmentEnum.AUDIO_VOICE_MUSIC),    # 054
            ("custom_equipment_rental_manifest.json", VaultDepartmentEnum.CAMERA_OPTICS_VP), # 055
            ("custom_casting_hmu_manifest.json", VaultDepartmentEnum.LEGAL_SAFETY_QC),    # 056
            ("custom_temporal_identity_manifest.json", VaultDepartmentEnum.COLOR_VFX_HDR), # 057
            ("custom_walkie_ifb_channel_plan.csv", VaultDepartmentEnum.EDITORIAL_TIMELINES), # 058
            ("custom_product_packshot_manifest.json", VaultDepartmentEnum.COLOR_VFX_HDR), # 059
            ("custom_sku_dimensional_scale_matrix.csv", VaultDepartmentEnum.CAMERA_OPTICS_VP), # 059
            ("custom_pbr_shader_lookdev.mtl", VaultDepartmentEnum.COLOR_VFX_HDR),         # 059
            ("milestone_invoice_schedule.csv", VaultDepartmentEnum.LEGAL_SAFETY_QC),      # 060
            ("custom_milestone_invoice_schedule.csv", VaultDepartmentEnum.LEGAL_SAFETY_QC), # 060
            ("custom_cashflow_ledger_qbo.iif", VaultDepartmentEnum.LEGAL_SAFETY_QC),      # 060
        )
        for fname, exp_dept in pm049_060_routes:
            assert classify_artifact_department(fname) == exp_dept, f"Misrouted {fname}"

        # Fix #3: council.py REQUIRED_HUD_HOTKEYS includes F8, F9, F2, F4 & esc_panel_checks covers v2.29/v2.30 modals
        registered_hotkeys = {
            spec[0]
            for _, _, specs in REQUIRED_HUD_HOTKEYS
            for spec in specs
        }
        assert {"F8", "F9", "F2", "F4"}.issubset(registered_hotkeys)
        council_src = inspect.getsource(ProductCouncilOrchestrator)
        for modal_id in (
            "modal-temporal-identity",
            "modal-crew-payroll-comms",
            "modal-product-packshot",
            "modal-production-finance",
        ):
            assert modal_id in council_src

        # Fix #4: html_hud_v229 & html_hud_v230 runtime payloads use schemas.__version__, V216_HUD_COMMANDS, keydown guard & node --check
        ikea = get_preset_bible("ikea-asmr")
        v229_bundle = html_hud_v229.build_v229_hud_bundle(ikea)
        v230_bundle = html_hud_v230.build_v230_hud_bundle(ikea)
        assert f'"manifest_version": "{schemas.__version__}"' in v229_bundle["js"] or schemas.__version__ in json.dumps(
            html_hud_v229.synthesize_v229_temporal_identity_state(ikea)
        )
        assert f'"manifest_version": "{schemas.__version__}"' in v230_bundle["js"] or schemas.__version__ in json.dumps(
            html_hud_v230.synthesize_v230_packshot_lookdev_state(ikea)
        )
        assert html_hud_v229.synthesize_v229_temporal_identity_state(ikea)["manifest_version"] == schemas.__version__
        assert html_hud_v229.synthesize_v229_crew_payroll_state(ikea)["manifest_version"] == schemas.__version__
        assert html_hud_v230.synthesize_v230_packshot_lookdev_state(ikea)["manifest_version"] == schemas.__version__
        assert html_hud_v230.synthesize_v230_production_finance_state(ikea)["manifest_version"] == schemas.__version__
        v230_src = inspect.getsource(html_hud_v230)
        assert not re.search(r'"2\.(29|30)\.0"', v230_src)
        assert "from omni_director.schemas import __version__" in inspect.getsource(html_hud_v229)
        assert "from omni_director.schemas import __version__" in v230_src

        v216_js = build_v216_hud_bundle(ikea)["scripts"]
        cmd_block_match = re.search(r"const V216_HUD_COMMANDS = \[(.*?)\];", v216_js, re.DOTALL)
        assert cmd_block_match is not None
        cmd_ids = re.findall(r"\{\s*id:\s*'([^']+)'", cmd_block_match.group(1))
        assert len(cmd_ids) == len(set(cmd_ids)) and len(cmd_ids) >= 57
        assert {"packshotlookdev", "productionfinance"}.issubset(set(cmd_ids))

        # Fix #5: otio_coherence 4c (DMX patch reconciliation <= 250W), 4f (dco_master_token), 4g (turnover_master_token)
        b_otio = ikea.model_copy(deep=True)
        sc0_pd = b_otio.scenes[0].power_dmx_spec
        rig0 = b_otio.scenes[0].lighting_rig or b_otio.master_lighting_rig
        if sc0_pd is not None and rig0 is not None and getattr(rig0, "fixtures", None):
            sc0_pd.lighting_watts = estimate_lighting_rig_watts(rig0)  # delta = 0 <= 250W
            sc0_pd.dmx_patches = []
            sc0_pd.dmx_collision_count = 1
        if b_otio.master_dco_matrix is not None:
            b_otio.master_dco_matrix.blocked_variants_count = 1
            b_otio.master_dco_matrix.all_variants_cleared = False
            if b_otio.master_dco_matrix.variants:
                b_otio.master_dco_matrix.variants[0].status = DcoCellStatusEnum.REQUIRES_LEGAL_HOLD
            b_otio.master_dco_matrix.dco_master_token = "STALE_DCO_TOKEN"
        if b_otio.master_audio_turnover is not None:
            b_otio.master_audio_turnover.default_audio_handle_frames = 24
            b_otio.master_audio_turnover.turnover_master_token = "STALE_TURNOVER_TOKEN"

        b_rec = reconcile_cross_department_conflicts(b_otio)
        if b_rec.scenes[0].power_dmx_spec is not None and rig0 is not None and getattr(rig0, "fixtures", None):
            assert len(b_rec.scenes[0].power_dmx_spec.dmx_patches) == len(rig0.fixtures)
            assert b_rec.scenes[0].power_dmx_spec.dmx_collision_count == 0
        if b_rec.master_dco_matrix is not None:
            assert b_rec.master_dco_matrix.dco_master_token != "STALE_DCO_TOKEN"
            assert b_rec.master_dco_matrix.dco_master_token.startswith("[DCO_MATRIX:")
        if b_rec.master_audio_turnover is not None:
            assert b_rec.master_audio_turnover.default_audio_handle_frames >= 120
            assert b_rec.master_audio_turnover.turnover_master_token != "STALE_TURNOVER_TOKEN"
            assert b_rec.master_audio_turnover.turnover_master_token.startswith("[AUDIO_TURNOVER:")

        # Fix #6: nle_export skipped_subsystems records early subsystem failure into telemetry.metadata
        def _boom_cdl(*args, **kwargs):
            raise RuntimeError("simulated cdl failure")

        monkeypatch.setattr(color_grade, "export_asc_cdl_file", _boom_cdl)
        skip_dir = tmp_path / "nle_skip_test"
        skip_tel = RuntimeTelemetry(project_title="skip_test")
        export_all_nle_artifacts(ikea, skip_dir, fps=24, telemetry=skip_tel)
        assert skip_tel.metadata.get("nle_export_skipped_count", 0) >= 1
        assert "ASC CDL bundle" in skip_tel.metadata.get("nle_export_skipped_subsystems", [])
        monkeypatch.undo()

        # Fix #7: doctor Check #9 (known_artifacts >= 226, safe_keys_count >= 190) & Check #10 (13+ sources)
        doc = run_doctor()
        assert doc.passed is True
        checks_by_name = {c.name: c for c in doc.checks}
        assert checks_by_name["artifact_telemetry_parity"].status == CheckStatus.PASS
        assert checks_by_name["artifact_telemetry_parity"].details["known_artifacts"] >= 226
        assert checks_by_name["artifact_telemetry_parity"].details["safe_keys_count"] >= 190
        assert len(KNOWN_PRODUCTION_ARTIFACTS) >= 226
        assert len(SAFE_KEYS) >= 190
        assert checks_by_name["version_metadata_parity"].status == CheckStatus.PASS
        assert len(checks_by_name["version_metadata_parity"].details) >= 13

        # Fix #8: presets create_bible resets master_product_packshot/master_production_finance & _hydrate_bible_domain_specs recomputes stale OTIO
        lux_bible = create_bible("luxury_fashion", project_title="v230_lux_fresh")
        assert lux_bible.master_product_packshot is not None
        assert lux_bible.master_production_finance is not None
        assert lux_bible.master_product_packshot.max_scale_drift_pct <= 2.0
        assert lux_bible.master_otio_coherence is not None

        b_stale = ikea.model_copy(deep=True)
        b_stale.master_product_packshot = None
        b_stale.master_otio_coherence.coherence_token = "STALE_OTIO_TOKEN"
        b_hydrated = _hydrate_bible_domain_specs(b_stale)
        assert b_hydrated.master_product_packshot is not None
        assert b_hydrated.master_otio_coherence.coherence_token != "STALE_OTIO_TOKEN"

        # Prompt Auditor + Self-Healing + Adverse failure + Clean Stripping for [PACKSHOT_LOCK:] & [FINANCE_LEDGER:]
        sc = ikea.scenes[0].model_copy(deep=True)
        sc.omni_prose_prompt = re.sub(r"\[(?:PACKSHOT_LOCK|FINANCE_LEDGER):[^\]]*\]", "", sc.omni_prose_prompt).strip()
        b_heal = ikea.model_copy(deep=True)
        healed = heal_omni_scene_prompt(sc, bible=b_heal)
        assert "[PACKSHOT_LOCK:" in healed.healed_prompt
        assert "[FINANCE_LEDGER:" in healed.healed_prompt
        assert healed.audit.packshot_lookdev_compliant is True
        assert healed.audit.production_finance_compliant is True

        sc_tok = sc.model_copy(deep=True)
        sc_tok.omni_prose_prompt = healed.healed_prompt
        audit_ok = audit_omni_scene_prompt(sc_tok, bible=b_heal)
        assert audit_ok.packshot_lookdev_compliant is True
        assert audit_ok.production_finance_compliant is True

        b_bad = b_heal.model_copy(deep=True)
        b_bad.master_product_packshot.ocr_legibility_passed = False
        b_bad.master_production_finance.liquidity_positive = False
        audit_bad = audit_omni_scene_prompt(sc_tok, bible=b_bad)
        assert audit_bad.packshot_lookdev_compliant is False
        assert audit_bad.production_finance_compliant is False

        cleaned = compile_clean_omni_prompt(healed.healed_prompt)
        assert "[PACKSHOT_LOCK:" not in cleaned
        assert "[FINANCE_LEDGER:" not in cleaned

        # Full DirectorPipeline + NLE Export + 12 new SAFE_KEYS + Council 100.0 + PM Proposals + Checksums + HTML HUD
        run_dir = tmp_path / "pipeline_v230"
        pipe_bundle = DirectorPipeline().run(
            preset_name="ikea-asmr",
            output_dir=str(run_dir),
            dry_run=True,
            render_video=False,
            run_council=False,
        )
        export_all_nle_artifacts(pipe_bundle.bible, run_dir, fps=24)

        v230_safe_keys = (
            "packshot_lookdev_token",
            "packshot_sku_count",
            "packshot_min_label_px",
            "packshot_scale_drift_pct",
            "packshot_pbr_ior",
            "packshot_ocr_passed",
            "production_finance_token",
            "finance_po_committed_usd",
            "finance_aicp_margin_pct",
            "finance_milestone_trough_usd",
            "finance_tax_rebate_usd",
            "finance_liquidity_ok",
        )
        for k in v230_safe_keys:
            assert k in SAFE_KEYS, f"Missing SAFE_KEY: {k}"

        tel_raw = (run_dir / "telemetry.json").read_text(encoding="utf-8")
        assert not SECRET_PATTERN.search(tel_raw)
        tel_data = json.loads(tel_raw)
        for k in v230_safe_keys:
            assert k in tel_data["metadata"] and tel_data["metadata"][k] != "[REDACTED]"
            assert k in tel_data["audit_summary"] and tel_data["audit_summary"][k] != "[REDACTED]"

        rep = ProductCouncilOrchestrator().audit(pipe_bundle, output_dir=run_dir, auto_heal=True)
        assert rep.passed is True
        assert rep.critical_findings_count == 0
        assert rep.overall_score == 100.0

        proposals = ProductManagerAgent().inspect_product(pipe_bundle.bible)
        prop_ids = {p.feature_id for p in proposals}
        assert {"PM-FEAT-059", "PM-FEAT-060"}.issubset(prop_ids)

        ok_chk, errs_chk = verify_bundle_checksums(run_dir)
        assert ok_chk is True and errs_chk == [], f"Checksum drift: {errs_chk}"

        html_dir = tmp_path / "hud_v230"
        html = compile_storyboard_html(pipe_bundle, html_dir).read_text(encoding="utf-8")
        for marker in (
            'id="btn-packshot-lookdev-animatic"',
            'id="modal-product-packshot"',
            'id="packshot-scale-pbr-svg"',
            'id="btn-production-finance-animatic"',
            'id="modal-production-finance"',
            'id="finance-cashflow-rebate-svg"',
            "'packshotlookdev'",
            "'productionfinance'",
            "e.key === 'F2'",
            "e.key === 'F4'",
            "e.key === 'F8'",
            "e.key === 'F9'",
            "if (_activeModalOpen) return;",
        ):
            assert marker in html, f"Missing v2.30 HUD marker: {marker}"

        # Keydown guard ordering scoped strictly inside window.addEventListener('keydown', ...):
        # Escape -> F2/F4/F8/F9 -> _activeModalOpen guard -> single-key '/'/'?'/Space
        kd_start = html.find("window.addEventListener('keydown'")
        assert kd_start != -1, "Missing window.addEventListener('keydown', ...) listener"
        kd_end = html.find("document.addEventListener('DOMContentLoaded'", kd_start)
        assert kd_end > kd_start, "Could not bound window.addEventListener('keydown', ...) block"
        keydown_block = html[kd_start:kd_end]
        idx_esc = keydown_block.find("if (e.key === 'Escape')")
        idx_f2 = keydown_block.find("if (e.key === 'F2')")
        idx_f4 = keydown_block.find("if (e.key === 'F4')")
        idx_f8 = keydown_block.find("if (e.key === 'F8')")
        idx_f9 = keydown_block.find("if (e.key === 'F9')")
        idx_guard = keydown_block.find("if (_activeModalOpen) return;")
        idx_slash = keydown_block.find("if (e.key === '/')")
        assert 0 < idx_esc < idx_f2 < idx_f4 < idx_f8 < idx_f9 < idx_guard < idx_slash

        node_bin = shutil.which("node")
        if node_bin:
            scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, re.DOTALL)
            assert len(scripts) >= 1
            js_file = html_dir / "hud_scripts_check.js"
            js_file.write_text("\n".join(scripts), encoding="utf-8")
            proc = subprocess.run([node_bin, "--check", str(js_file)], capture_output=True, text=True)
            assert proc.returncode == 0, f"node --check failed: {proc.stderr}"


class TestV230AdversarialAndIntegrationSuite:
    """Comprehensive v2.30 adversarial security, boundary-physics, finance, auditor, OTIO, vault & NLE integration tests."""

    def test_adversarial_telemetry_redaction_and_secret_patterns(self, tmp_path):
        import hashlib
        import json
        from omni_director.telemetry import (
            SAFE_KEYS,
            SECRET_PATTERN,
            RuntimeTelemetry,
            _is_sensitive_key,
        )

        jwt_val = (
            "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
            "eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6Ik9tbmkiLCJpYXQiOjE3MzU2ODk2MDB9."
            "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
        )
        aws_key = "AKIAIOSFODNN7EXAMPLE"
        pem_block = (
            "-----BEGIN PRIVATE KEY-----\n"
            "MIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQCtest\n"
            "-----END PRIVATE KEY-----"
        )
        sha256_digest = hashlib.sha256(b"omni-v230-canonical-payload").hexdigest()

        # Sensitive compound/explicit keys must redact even when containing safe-looking prefixes
        for sensitive_k in (
            "authorization",
            "Authorization",
            "authorization_token",
            "author_api_key",
            "author_password",
            "authority_secret",
            "keyframe_access_key",
            "identity_token",
        ):
            assert _is_sensitive_key(sensitive_k) is True, f"Expected sensitive key: {sensitive_k}"

        # Safe domain manifest tokens must remain allowlisted
        for safe_k in (
            "temporal_identity_token",
            "packshot_lookdev_token",
            "production_finance_token",
        ):
            assert safe_k in SAFE_KEYS
            assert _is_sensitive_key(safe_k) is False

        tel = RuntimeTelemetry(
            project_title="v230_adv_telemetry_redaction",
            metadata={
                "authorization": "raw-auth-header-secret",
                "Authorization": f"Bearer {jwt_val}",
                "authorization_token": "auth-tok-secret-999",
                "author_api_key": "AIzaSyAdvTestKey9876543210",
                "author_password": "Sup3rS3cretPassword!",
                "authority_secret": "authority-signing-secret-xyz",
                "keyframe_access_key": aws_key,
                "identity_token": jwt_val,
                "upstream_bearer_note": "Header Bearer AbCdEf1234567890_secretToken",
                "upstream_basic_note": "Header Basic dXNlcjpwYXNzMTIzNA==",
                "upstream_aws_note": f"Leaked AWS id {aws_key} in log",
                "upstream_pem_note": f"Key material: {pem_block}",
                "upstream_jwt_note": f"Signed payload {jwt_val}",
                "otio_sha256": sha256_digest,
                "temporal_identity_token": "[TEMPORAL_ID: SC01 | cos=0.94 | ok=True]",
                "packshot_lookdev_token": "[PACKSHOT_LOCK: SC01 | label_px=42.0px | status=legible_locked]",
                "production_finance_token": "[FINANCE_LEDGER: SC01 | liquidity_ok=True]",
                "lighting_note": "Basic lighting setup with soft bounced key",
            },
        )
        tel_path = tel.write_json(tmp_path / "telemetry.json")
        raw_text = tel_path.read_text(encoding="utf-8")
        assert not SECRET_PATTERN.search(raw_text), "Secret pattern leaked into telemetry.json"
        for leaked_snippet in (
            "raw-auth-header-secret",
            "auth-tok-secret-999",
            "AIzaSyAdvTestKey9876543210",
            "Sup3rS3cretPassword!",
            "authority-signing-secret-xyz",
            aws_key,
            jwt_val,
            "AbCdEf1234567890_secretToken",
            "dXNlcjpwYXNzMTIzNA==",
            "BEGIN PRIVATE KEY",
        ):
            assert leaked_snippet not in raw_text, f"Unredacted secret found in telemetry.json: {leaked_snippet}"

        parsed = json.loads(raw_text)
        md = parsed["metadata"]
        for sensitive_k in (
            "authorization",
            "Authorization",
            "authorization_token",
            "author_api_key",
            "author_password",
            "authority_secret",
            "keyframe_access_key",
            "identity_token",
        ):
            assert md[sensitive_k] == "[REDACTED]", f"{sensitive_k} was not redacted"

        for note_k in (
            "upstream_bearer_note",
            "upstream_basic_note",
            "upstream_aws_note",
            "upstream_pem_note",
            "upstream_jwt_note",
        ):
            assert "[REDACTED]" in md[note_k], f"{note_k} value secret was not redacted"

        # Non-secret digests, SAFE_KEYS tokens, and benign prose ("Basic lighting") must be preserved
        assert md["otio_sha256"] == sha256_digest
        assert md["temporal_identity_token"] == "[TEMPORAL_ID: SC01 | cos=0.94 | ok=True]"
        assert md["packshot_lookdev_token"] == "[PACKSHOT_LOCK: SC01 | label_px=42.0px | status=legible_locked]"
        assert md["production_finance_token"] == "[FINANCE_LEDGER: SC01 | liquidity_ok=True]"
        assert md["lighting_note"] == "Basic lighting setup with soft bounced key"

    def test_adversarial_hud_xss_css_injection_and_zero_value_fidelity(self, tmp_path):
        import re
        import shutil
        import subprocess
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import (
            PoEncumbranceLineSpec,
            PoEncumbranceStatusEnum,
            ProductionBundle,
            TaxIncentiveJurisdictionEnum,
        )
        from omni_director.tools import html_hud_v230
        from omni_director.tools.html_compiler import compile_storyboard_html

        bible = get_preset_bible("ikea-asmr")
        assert bible.master_product_packshot is not None
        assert bible.master_production_finance is not None

        # Inject XSS material_id, CSS injection hex, exact 0.0 metrics, and </script><!-- breakout strings
        bible.master_product_packshot.pbr_shaders[0].material_id = "MAT_1');alert(1);//"
        bible.master_product_packshot.pbr_shaders[0].base_color_hex = "#fff;background:url(x)"
        bible.master_product_packshot.scene_locks[0].projected_label_height_px = 0.0
        bible.master_product_packshot.scene_locks[0].scale_drift_pct = 0.0
        bible.master_product_packshot.scene_locks[0].packshot_lock_note = "Adv note </script><!-- xss"
        if bible.scenes[0].packshot_lock_spec is not None:
            bible.scenes[0].packshot_lock_spec.projected_label_height_px = 0.0
            bible.scenes[0].packshot_lock_spec.scale_drift_pct = 0.0
            bible.scenes[0].packshot_lock_spec.packshot_lock_note = "Adv note </script><!-- xss"

        # Configure NON_INCENTIVIZED zero-value tax incentive + DISPUTED_OVER_CAP PO line + script breakout note
        ti = bible.master_production_finance.tax_incentive
        ti.jurisdiction = TaxIncentiveJurisdictionEnum.NON_INCENTIVIZED
        ti.qualified_spend_usd = 0.0
        ti.rebate_rate_pct = 0.0
        ti.estimated_rebate_usd = 0.0
        ti.audit_cpa_fee_usd = 0.0
        ti.net_effective_rebate_usd = 0.0
        for sa in bible.master_production_finance.scene_allocations:
            sa.qualified_incentive_spend_usd = 0.0
            sa.finance_gate_note = "Finance note </script><!-- breakout"
        bible.master_production_finance.po_ledger.append(
            PoEncumbranceLineSpec(
                po_number="PO-999-DISPUTED",
                vendor_department="Over Cap Vendor </script><!--",
                aicp_section_ref="G",
                committed_usd=12500.0,
                payment_terms="Disputed Hold",
                status=PoEncumbranceStatusEnum.DISPUTED_OVER_CAP,
                qualifies_for_rebate=False,
            )
        )

        # Zero-value fidelity in HUD state synthesizers (no fake 88% qualified, no fake 30% rebate, no fake 20.0px OCR)
        pk_state = html_hud_v230.synthesize_v230_packshot_lookdev_state(bible)
        assert pk_state["scene_metrics"][0]["ocr_pixel_height_px"] == 0.0
        assert pk_state["scene_metrics"][0]["scale_drift_pct"] == 0.0
        assert pk_state["min_ocr_px"] == 0.0
        assert pk_state["pbr_materials"][0]["swatch_hex"] == "#94a3b8"

        fin_state = html_hud_v230.synthesize_v230_production_finance_state(bible)
        rw = fin_state["rebate_waterfall"]
        assert rw["qualified_spend_usd"] == 0.0
        assert rw["base_credit_pct"] == 0.0
        assert rw["uplift_pct"] == 0.0
        assert rw["gross_rebate_usd"] == 0.0
        assert rw["net_rebate_usd"] == 0.0
        assert fin_state["net_rebate_usd"] == 0.0
        assert fin_state["disputed_po_count"] == 1
        assert fin_state["po_status_counts"]["disputed_over_cap"] == 1

        # Full storyboard HTML compilation checks
        hud_dir = tmp_path / "adv_hud_v230"
        bundle = ProductionBundle(
            bible=bible,
            storyboard_html_path=str(hud_dir / "storyboard_preview.html"),
            bundle_json_path=str(hud_dir / "production_bundle.json"),
        )
        html = compile_storyboard_html(bundle, hud_dir).read_text(encoding="utf-8")

        # No raw JS alert(1) interpolation in any onclick attribute; safe data-shader-id + this.dataset.shaderId used
        for onclick_val in re.findall(r'onclick="([^"]*)"', html):
            assert "alert(1)" not in onclick_val, f"XSS leaked into onclick: {onclick_val}"
        assert 'data-shader-id="MAT_1&#x27;);alert(1);//"' in html
        assert 'onclick="selectV230PbrShader(this.dataset.shaderId)"' in html

        # CSS injection neutralized to fallback #94a3b8
        assert "background:#fff;background:url(x)" not in html
        assert "background:#94a3b8;" in html

        # DISPUTED OVER CAP badge and count rendered
        assert "DISPUTED OVER CAP" in html
        assert 'id="v230-finance-disputed-badge">Disputed Over Cap: 1<' in html

        # Script-tag breakout strings escaped inside <script> blocks
        scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, re.DOTALL)
        assert len(scripts) >= 1
        joined_scripts = "\n".join(scripts)
        assert "Adv note </script><!--" not in joined_scripts
        assert "Finance note </script><!--" not in joined_scripts
        assert "Over Cap Vendor </script><!--" not in joined_scripts
        assert r"Adv note <\/script><\!-- xss" in joined_scripts
        assert r"Finance note <\/script><\!-- breakout" in joined_scripts

        # Scoped keydown _activeModalOpen guard inside window.addEventListener('keydown', ...)
        kd_start = html.find("window.addEventListener('keydown'")
        assert kd_start != -1
        kd_end = html.find("document.addEventListener('DOMContentLoaded'", kd_start)
        assert kd_end > kd_start
        keydown_block = html[kd_start:kd_end]
        idx_esc = keydown_block.find("if (e.key === 'Escape')")
        idx_f2 = keydown_block.find("if (e.key === 'F2')")
        idx_guard = keydown_block.find("if (_activeModalOpen) return;")
        idx_slash = keydown_block.find("if (e.key === '/')")
        assert 0 < idx_esc < idx_f2 < idx_guard < idx_slash

        node_bin = shutil.which("node")
        if node_bin:
            js_file = hud_dir / "adv_hud_scripts_check.js"
            js_file.write_text(joined_scripts, encoding="utf-8")
            proc = subprocess.run([node_bin, "--check", str(js_file)], capture_output=True, text=True)
            assert proc.returncode == 0, f"node --check failed on adversarial HUD scripts: {proc.stderr}"

    def test_adversarial_packshot_boundaries_real_drift_and_mtl_sanitization(self, tmp_path):
        import math
        from omni_director.presets import (
            create_bible,
            get_domain_product_packshot_profile,
            get_preset_bible,
        )
        from omni_director.schemas import (
            BrandGuidelineRuleSpec,
            BrandRuleCategoryEnum,
            PackshotAngleZoneEnum,
            SkuDimensionsSpec,
        )
        from omni_director.tools.product_packshot_lookdev import (
            _extract_usd_scale_anomaly_pct,
            compile_product_packshot_manifest,
            compute_fresnel_f0,
            compute_projected_label_px,
            compute_reframe_containment_pct,
            compute_scale_drift_pct,
            export_pbr_shader_mtl,
        )

        ikea = get_preset_bible("ikea-asmr")

        # Empty sku_catalog and empty pbr_shaders/shader_presets must safely fall back without ZeroDivisionError
        m_empty_sku = compile_product_packshot_manifest(ikea, domain_profile={"sku_catalog": []})
        assert len(m_empty_sku.sku_catalog) >= 1
        assert len(m_empty_sku.scene_locks) == len(ikea.scenes)

        m_empty_sh = compile_product_packshot_manifest(
            ikea, domain_profile={"pbr_shaders": [], "shader_presets": []}
        )
        assert len(m_empty_sh.pbr_shaders) >= 1
        assert len(m_empty_sh.scene_locks) == len(ikea.scenes)

        # luxury_fashion profile has no hardcoded scale_drift_pct override and genuinely computes <= 2.0%
        lux_prof = get_domain_product_packshot_profile("luxury_fashion")
        assert "scale_drift_pct" not in lux_prof
        lux_bible = create_bible("luxury_fashion", project_title="v230_lux_real_drift")
        lux_manifest = compile_product_packshot_manifest(lux_bible, domain_profile=lux_prof)
        assert lux_manifest.max_scale_drift_pct <= 2.0
        usd_anom = _extract_usd_scale_anomaly_pct(lux_bible)
        for sc_obj, sc_lock in zip(lux_bible.scenes, lux_manifest.scene_locks):
            squeeze = float(getattr(getattr(sc_obj, "optical_lens", None), "anamorphic_squeeze", 1.0) or 1.0)
            expected_drift = compute_scale_drift_pct(
                angle_zone=sc_lock.angle_zone,
                anamorphic_squeeze=squeeze,
                usd_scale_anomaly_pct=usd_anom,
                seed_key=f"{lux_bible.project_title}:{sc_lock.scene_id}:{sc_lock.sku_id}",
            )
            assert abs(sc_lock.scale_drift_pct - expected_drift) < 1e-6
            assert sc_lock.scale_drift_pct <= 2.0

        # BrandGuidelineRuleSpec(primary_brand_hex="#123456") propagates into shader base_color_hex
        b_brand = ikea.model_copy(deep=True)
        assert b_brand.master_brand_revision is not None
        b_brand.master_brand_revision.brand_rules = [
            BrandGuidelineRuleSpec(
                rule_id="BR-ADV-HEX-01",
                category=BrandRuleCategoryEnum.PALETTE_DELTA_E,
                primary_brand_hex="#123456",
                max_delta_e=3.5,
            )
        ]
        m_brand = compile_product_packshot_manifest(b_brand)
        assert m_brand.pbr_shaders[0].base_color_hex == "#123456"

        # Oversized SKU overflowing the crop window must report containment < 100.0
        oversized_sku = SkuDimensionsSpec(
            sku_id="SKU-GIANT-99",
            product_name="Oversized Display Monolith",
            width_mm=1400.0,
            height_mm=2000.0,
            depth_mm=500.0,
            label_zone_width_mm=350.0,
            label_zone_height_mm=500.0,
            aspect_ratio_wh=0.70,
            min_label_px_at_1080p=18.0,
            hero_anchor_image_ref="<image_2>",
        )
        containment = compute_reframe_containment_pct(
            bible=ikea,
            scene_index=1,
            sku=oversized_sku,
            projected_label_height_px=650.0,
        )
        assert 0.0 <= containment < 100.0

        # export_pbr_shader_mtl sanitizes whitespace/newlines in material_id and supports dotted non-existent dirs
        m_mtl = m_brand.model_copy(deep=True)
        m_mtl.pbr_shaders[0].material_id = "MAT BAD\nnewmtl INJECTED\tNAME\r"
        dotted_dir = tmp_path / "packshot_v2.30"
        assert not dotted_dir.exists()
        mtl_path = export_pbr_shader_mtl(ikea, dotted_dir, manifest=m_mtl)
        assert mtl_path == dotted_dir / "pbr_shader_lookdev.mtl"
        assert mtl_path.is_file()
        mtl_lines = mtl_path.read_text(encoding="utf-8").splitlines()
        newmtl_lines = [ln for ln in mtl_lines if ln.startswith("newmtl ")]
        assert len(newmtl_lines) == len(m_mtl.pbr_shaders)
        assert not any(ln == "newmtl INJECTED" for ln in newmtl_lines)
        for ln in newmtl_lines:
            mat_tok = ln[len("newmtl "):]
            assert mat_tok and not any(ch.isspace() for ch in mat_tok)

        # Negative / NaN / Inf inputs to compute_projected_label_px & compute_fresnel_f0 never crash or yield NaN/Inf
        for bad_val in (-50.0, -0.001, 0.0, float("nan"), float("inf"), float("-inf")):
            px_val = compute_projected_label_px(
                label_zone_height_mm=bad_val,
                focal_length_mm=bad_val,
                distance_m=bad_val,
                sensor_height_mm=bad_val,
                angle_zone=PackshotAngleZoneEnum.FRONT_ORTHO_LABEL,
                frame_height_px=bad_val,
            )
            assert math.isfinite(px_val) and px_val >= 0.0
            f0_val = compute_fresnel_f0(ior=bad_val, metallic=bad_val)
            assert math.isfinite(f0_val) and 0.0 <= f0_val <= 1.0

    def test_adversarial_finance_iif_calendar_injection_and_jurisdiction(self, tmp_path):
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import (
            BillingMilestoneSpec,
            CoherenceCheckStatusEnum,
            MilestoneTrancheEnum,
            PoEncumbranceLineSpec,
            PoEncumbranceStatusEnum,
            TaxIncentiveJurisdictionEnum,
        )
        from omni_director.tools.otio_coherence import evaluate_cross_department_coherence
        from omni_director.tools.production_finance_rebates import (
            compile_production_finance_manifest,
            export_cashflow_ledger_iif,
            infer_tax_jurisdiction,
        )

        ikea = get_preset_bible("ikea-asmr")
        fin_man = ikea.master_production_finance.model_copy(deep=True)
        offsets = [0, 15, 35, 60, 400]
        expected_dates = ["01/01/2026", "01/16/2026", "02/05/2026", "03/02/2026", "02/05/2027"]
        tranches = [
            MilestoneTrancheEnum.AWARD_PRE_PROD_50,
            MilestoneTrancheEnum.ROUGH_CUT_25,
            MilestoneTrancheEnum.ROUGH_CUT_25,
            MilestoneTrancheEnum.FINAL_MASTER_25,
            MilestoneTrancheEnum.FINAL_MASTER_25,
        ]
        fin_man.milestones = [
            BillingMilestoneSpec(
                tranche=tranches[i],
                share_pct=20.0,
                invoice_amount_usd=10000.0 + i * 500.0,
                due_offset_days=off,
                cumulative_inflow_usd=(i + 1) * 10000.0,
                projected_outflow_usd=(i + 1) * 5000.0,
                net_cash_balance_usd=(i + 1) * 5000.0,
            )
            for i, off in enumerate(offsets)
        ]
        fin_man.po_ledger = [
            PoEncumbranceLineSpec(
                po_number="PO-ADV\t01\nINJ",
                vendor_department="Stage\tGrip\r\nElectric",
                aicp_section_ref="E\t1",
                committed_usd=18250.50,
                payment_terms="Net\t15\nHold",
                status=PoEncumbranceStatusEnum.OPEN_COMMITTED,
                qualifies_for_rebate=True,
            ),
            PoEncumbranceLineSpec(
                po_number="PO-ADV-02",
                vendor_department="Post Finishing",
                aicp_section_ref="J",
                committed_usd=9400.25,
                payment_terms="Net 30",
                status=PoEncumbranceStatusEnum.OPEN_COMMITTED,
                qualifies_for_rebate=False,
            ),
        ]

        dotted_dir = tmp_path / "fin_v2.30"
        assert not dotted_dir.exists()
        iif_path = export_cashflow_ledger_iif(ikea, dotted_dir, manifest=fin_man)
        assert iif_path == dotted_dir / "cashflow_ledger_qbo.iif"
        assert iif_path.is_file()

        raw_lines = [ln for ln in iif_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        trns_invoice_dates = []
        spl_invoice_dates = []
        total_amount_sum = 0.0
        block_sum = 0.0
        for ln in raw_lines:
            if ln.startswith("!"):
                continue
            if ln == "ENDTRNS":
                assert abs(block_sum) < 0.01, f"Unbalanced IIF transaction block: {block_sum}"
                block_sum = 0.0
                continue
            cols = ln.split("\t")
            assert len(cols) == 10, f"Malformed IIF column count ({len(cols)}): {ln!r}"
            rec_type, _, trns_type, date_col, _, _, _, amt_col, _, _ = cols
            amt = float(amt_col)
            block_sum += amt
            total_amount_sum += amt
            if trns_type == "INVOICE":
                if rec_type == "TRNS":
                    trns_invoice_dates.append(date_col)
                elif rec_type == "SPL":
                    spl_invoice_dates.append(date_col)

        assert trns_invoice_dates == expected_dates
        assert spl_invoice_dates == expected_dates
        assert abs(total_amount_sum) < 0.01

        # Jurisdiction word-boundary checks: false-positive 'uk' substrings must NOT match UK_AVEC_EXPENDITURE
        for fp_loc in ("Fukuoka studio", "bunker", "duke", "lukewarm"):
            assert infer_tax_jurisdiction(fp_loc, default=None) != TaxIncentiveJurisdictionEnum.UK_AVEC_EXPENDITURE

        # Explicit non_incentivized overrides city keyword ("London non_incentivized") in both helper and CHK-19
        assert (
            infer_tax_jurisdiction("London non_incentivized")
            == TaxIncentiveJurisdictionEnum.NON_INCENTIVIZED
        )
        b_ni = ikea.model_copy(deep=True)
        b_ni.project_title = "London non_incentivized Commercial"
        b_ni.logline = "Tabletop shoot in London non_incentivized territory"
        if b_ni.master_location_scout is not None:
            b_ni.master_location_scout.location_name = "London non_incentivized Stage"
        if b_ni.master_aicp_bid is not None and hasattr(b_ni.master_aicp_bid, "shoot_location"):
            b_ni.master_aicp_bid.shoot_location = "London non_incentivized"

        # Mismatched UK jurisdiction should trigger CHK-19 conflict expecting non_incentivized
        b_ni.master_production_finance.tax_incentive.jurisdiction = (
            TaxIncentiveJurisdictionEnum.UK_AVEC_EXPENDITURE
        )
        chk_bad = {
            c.check_id: c for c in evaluate_cross_department_coherence(b_ni)
        }["CHK-19-FINANCE-ENCUMBRANCE-TAX"]
        assert chk_bad.status == CoherenceCheckStatusEnum.CONFLICT
        assert "non_incentivized" in chk_bad.delta_summary.lower()

        # Recompiled manifest for London non_incentivized resolves to NON_INCENTIVIZED and passes CHK-19
        b_ni.master_production_finance = compile_production_finance_manifest(b_ni)
        assert (
            b_ni.master_production_finance.tax_incentive.jurisdiction
            == TaxIncentiveJurisdictionEnum.NON_INCENTIVIZED
        )
        chk_ok = {
            c.check_id: c for c in evaluate_cross_department_coherence(b_ni)
        }["CHK-19-FINANCE-ENCUMBRANCE-TAX"]
        assert chk_ok.status == CoherenceCheckStatusEnum.PASS

        # Negative audit_cpa_fee_usd is clamped >= 0.0
        fin_neg_cpa = compile_production_finance_manifest(
            ikea, domain_profile={"audit_cpa_fee_usd": -3500.0}
        )
        assert fin_neg_cpa.tax_incentive.audit_cpa_fee_usd >= 0.0
        assert fin_neg_cpa.tax_incentive.audit_cpa_fee_usd == 0.0
        assert (
            fin_neg_cpa.tax_incentive.net_effective_rebate_usd
            <= fin_neg_cpa.tax_incentive.estimated_rebate_usd
        )

    def test_adversarial_prompt_auditor_and_self_healing_failing_manifests(self):
        import re
        from omni_director.presets import get_preset_bible
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            heal_omni_scene_prompt,
        )

        ikea = get_preset_bible("ikea-asmr")
        sc_base = ikea.scenes[0].model_copy(deep=True)
        sc_stripped = sc_base.model_copy(deep=True)
        sc_stripped.omni_prose_prompt = re.sub(
            r"\[(?:PACKSHOT[-_ ]LOCK|FINANCE[-_ ]LEDGER)[^\]]*\]",
            "",
            sc_stripped.omni_prose_prompt,
            flags=re.IGNORECASE,
        ).strip()

        # Stripped tokens on a hydrated bible must fail compliance
        audit_missing = audit_omni_scene_prompt(sc_stripped, bible=ikea)
        assert audit_missing.packshot_lookdev_compliant is False
        assert audit_missing.production_finance_compliant is False

        # Duplicate [PACKSHOT_LOCK:...] tokens: first passes, second fails -> overall non-compliant
        sc_dup_ps = sc_stripped.model_copy(deep=True)
        sc_dup_ps.omni_prose_prompt += (
            " [PACKSHOT_LOCK: SC01 | sku=SKU-01 | label_px=36.0px | status=legible_locked]"
            " [PACKSHOT_LOCK: SC01 | sku=SKU-01 | label_px=9.0px | status=illegible_below_threshold]"
            " [FINANCE_LEDGER: SC01 | direct=$50,000.00 | liquidity_ok=True]"
        )
        audit_dup_ps = audit_omni_scene_prompt(sc_dup_ps, bible=ikea)
        assert audit_dup_ps.packshot_lookdev_compliant is False

        # Duplicate [FINANCE_LEDGER:...] tokens: first passes, second fails -> overall non-compliant
        sc_dup_fin = sc_stripped.model_copy(deep=True)
        sc_dup_fin.omni_prose_prompt += (
            " [PACKSHOT_LOCK: SC01 | sku=SKU-01 | label_px=36.0px | status=legible_locked]"
            " [FINANCE_LEDGER: SC01 | direct=$50,000.00 | liquidity_ok=True]"
            " [FINANCE_LEDGER: SC01 | direct=$50,000.00 | liquidity_ok=False | disputed_over_cap]"
        )
        audit_dup_fin = audit_omni_scene_prompt(sc_dup_fin, bible=ikea)
        assert audit_dup_fin.production_finance_compliant is False

        # heal_omni_scene_prompt on over-cap po_ledger + scene with scale_drift_pct == 0.0
        b_heal = ikea.model_copy(deep=True)
        assert b_heal.master_production_finance is not None
        assert b_heal.master_product_packshot is not None
        aicp_cap = float(b_heal.master_production_finance.aicp_grand_total_usd)
        b_heal.master_production_finance.po_ledger[0].committed_usd = round(aicp_cap * 1.45, 2)
        b_heal.master_production_finance.total_po_committed_usd = round(
            sum(p.committed_usd for p in b_heal.master_production_finance.po_ledger), 2
        )
        b_heal.master_production_finance.liquidity_positive = False
        b_heal.master_production_finance.tax_incentive.qualified_spend_usd = round(aicp_cap * 1.35, 2)

        # Preserve exact 0.0 scale_drift_pct even when packshot repair triggers on another field
        b_heal.scenes[0].packshot_lock_spec.scale_drift_pct = 0.0
        b_heal.scenes[0].packshot_lock_spec.projected_label_height_px = 12.0
        b_heal.master_product_packshot.scene_locks[0].scale_drift_pct = 0.0
        b_heal.master_product_packshot.scene_locks[0].projected_label_height_px = 12.0
        b_heal.master_product_packshot.ocr_legibility_passed = False

        healed = heal_omni_scene_prompt(b_heal.scenes[0], bible=b_heal)
        assert healed.audit.packshot_lookdev_compliant is True
        assert healed.audit.production_finance_compliant is True
        assert (
            b_heal.master_production_finance.total_po_committed_usd
            <= b_heal.master_production_finance.aicp_grand_total_usd
        )
        assert (
            b_heal.master_production_finance.tax_incentive.qualified_spend_usd
            <= b_heal.master_production_finance.total_po_committed_usd
        )
        assert b_heal.scenes[0].packshot_lock_spec.scale_drift_pct == 0.0
        assert b_heal.master_product_packshot.scene_locks[0].scale_drift_pct == 0.0
        assert "drift=0.00%" in healed.healed_prompt

    def test_integration_otio_reconcile_and_presets_hydration_mutations(self):
        from omni_director.presets import (
            _hydrate_bible_domain_specs,
            create_bible,
            get_preset_bible,
        )
        from omni_director.schemas import (
            BrandGuidelineRuleSpec,
            BrandRuleCategoryEnum,
            CoherenceCheckStatusEnum,
            TaxIncentiveJurisdictionEnum,
        )
        from omni_director.tools.otio_coherence import (
            evaluate_cross_department_coherence,
            reconcile_cross_department_conflicts,
        )

        # Direct reconcile_cross_department_conflicts on kinetic_action preserves Georgia 30.0% rebate rate
        kin = create_bible("kinetic_action", project_title="v230_kinetic_ga_30pct")
        assert kin.master_production_finance is not None
        assert (
            kin.master_production_finance.tax_incentive.jurisdiction
            == TaxIncentiveJurisdictionEnum.US_GA_ENTERTAINMENT
        )
        assert kin.master_production_finance.tax_incentive.rebate_rate_pct == 30.0
        kin_rec = reconcile_cross_department_conflicts(kin)
        assert kin_rec.master_production_finance is not None
        assert kin_rec.master_production_finance.tax_incentive.rebate_rate_pct == 30.0

        # create_bible("luxury_fashion", total_runtime_seconds=16) preserves total_runtime_seconds == 16
        lux16 = create_bible("luxury_fashion", total_runtime_seconds=16)
        assert lux16.total_runtime_seconds == 16

        # Mutate master_product_packshot in place (object stays non-None) -> _hydrate_bible_domain_specs recomputes OTIO
        b_mut = get_preset_bible("ikea-asmr")
        assert b_mut.master_product_packshot is not None
        assert b_mut.master_otio_coherence is not None
        b_mut.master_otio_coherence.coherence_token = "STALE_INPLACE_OTIO_TOKEN"
        b_mut.master_product_packshot.scene_locks.clear()
        b_mut_after = _hydrate_bible_domain_specs(b_mut)
        assert len(b_mut_after.master_product_packshot.scene_locks) == len(b_mut_after.scenes)
        assert b_mut_after.master_otio_coherence.coherence_token != "STALE_INPLACE_OTIO_TOKEN"

        # CHK-18 detects corrupted scene.packshot_lock_spec AND multi-rule PALETTE_DELTA_E mismatch;
        # reconcile_cross_department_conflicts repairs both AND 4f clamps DCO unique_render_units -> savings == 0.0
        b_chk = get_preset_bible("ikea-asmr")
        assert b_chk.master_product_packshot is not None
        assert b_chk.master_brand_revision is not None
        assert b_chk.master_dco_matrix is not None

        orig_hex = b_chk.master_product_packshot.pbr_shaders[0].base_color_hex
        b_chk.scenes[0].packshot_lock_spec.projected_label_height_px = 11.0
        b_chk.scenes[0].packshot_lock_spec.scale_drift_pct = 9.5
        # Multi-rule PALETTE_DELTA_E: rule 1 passes (wide tolerance), rule 2 fails (tight mismatch)
        b_chk.master_brand_revision.brand_rules = [
            BrandGuidelineRuleSpec(
                rule_id="BR-MULTI-DE-01",
                category=BrandRuleCategoryEnum.PALETTE_DELTA_E,
                primary_brand_hex=orig_hex,
                max_delta_e=100.0,
            ),
            BrandGuidelineRuleSpec(
                rule_id="BR-MULTI-DE-02",
                category=BrandRuleCategoryEnum.PALETTE_DELTA_E,
                primary_brand_hex="#FF00AA",
                max_delta_e=2.0,
            ),
        ]
        # Inflate DCO unique_render_units beyond naive_render_units to test 4f clamp & savings recompute
        b_chk.master_dco_matrix.unique_render_units = b_chk.master_dco_matrix.naive_render_units + 6
        b_chk.master_dco_matrix.deduplicated_compute_savings_pct = 45.0
        b_chk.master_dco_matrix.total_compute_saved_usd = 250.0

        chk18_before = {
            c.check_id: c for c in evaluate_cross_department_coherence(b_chk)
        }["CHK-18-PACKSHOT-SCALE-LIGHTING"]
        assert chk18_before.status == CoherenceCheckStatusEnum.CONFLICT
        assert "11.0px" in chk18_before.delta_summary
        assert "9.50%" in chk18_before.delta_summary
        assert "#FF00AA" in chk18_before.delta_summary

        b_rep = reconcile_cross_department_conflicts(b_chk)
        assert b_rep.master_product_packshot.pbr_shaders[0].base_color_hex == "#FF00AA"
        assert b_rep.scenes[0].packshot_lock_spec.projected_label_height_px >= 18.0
        assert b_rep.scenes[0].packshot_lock_spec.scale_drift_pct <= 4.5
        chk18_after = {
            c.check_id: c for c in evaluate_cross_department_coherence(b_rep)
        }["CHK-18-PACKSHOT-SCALE-LIGHTING"]
        assert chk18_after.status == CoherenceCheckStatusEnum.PASS

        assert b_rep.master_dco_matrix.unique_render_units == b_rep.master_dco_matrix.naive_render_units
        assert b_rep.master_dco_matrix.deduplicated_compute_savings_pct == 0.0
        assert b_rep.master_dco_matrix.total_compute_saved_usd == 0.0

    def test_adversarial_archive_vault_and_nle_failure_attribution(self, tmp_path, monkeypatch):
        from pathlib import Path
        from omni_director.presets import get_preset_bible
        from omni_director.telemetry import RuntimeTelemetry
        from omni_director.tools import audio_mixer, optical_lens
        from omni_director.tools.archive_vault import (
            VaultDepartmentEnum,
            _guess_mime_type,
            classify_artifact_department,
        )
        from omni_director.tools.nle_export import export_all_nle_artifacts

        # Invoice filename routing to LEGAL_SAFETY_QC
        for inv_name in ("agency_invoice.csv", "vendor_invoice_01.pdf", "po_invoice.csv"):
            assert (
                classify_artifact_department(inv_name) == VaultDepartmentEnum.LEGAL_SAFETY_QC
            ), f"Misrouted invoice artifact: {inv_name}"

        # MIME type resolution for .mtl and .iif
        assert _guess_mime_type(Path("lookdev.mtl")) == "text/plain"
        assert _guess_mime_type(Path("ledger.iif")) == "text/tab-separated-values"

        # Isolated NLE subsystem failure attribution with secret redaction in nle_export_skipped_details
        def _boom_audio(*args, **kwargs):
            raise RuntimeError("boom api_key=sk-secret123456")

        def _boom_lens(*args, **kwargs):
            raise RuntimeError("boom api_key=sk-secret123456")

        monkeypatch.setattr(audio_mixer, "export_audio_stems_file", _boom_audio)
        monkeypatch.setattr(optical_lens, "export_lens_metadata_file", _boom_lens)

        ikea = get_preset_bible("ikea-asmr")
        tel = RuntimeTelemetry(project_title="v230_nle_attribution_adv")
        out_dir = tmp_path / "nle_attr_adv"
        res = export_all_nle_artifacts(ikea, out_dir, fps=24, telemetry=tel)

        # CDL must still succeed in its isolated try/except block
        assert "cdl" in res
        skipped_names = tel.metadata.get("nle_export_skipped_subsystems", [])
        assert "Audio stems bundle" in skipped_names
        assert "Optical lens bundle" in skipped_names
        assert "ASC CDL bundle" not in skipped_names

        details = tel.metadata.get("nle_export_skipped_details", [])
        by_sub = {entry["subsystem"]: entry for entry in details}
        assert "Audio stems bundle" in by_sub
        assert "Optical lens bundle" in by_sub
        assert by_sub["Audio stems bundle"]["function"] == "export_audio_stems_file"
        assert by_sub["Optical lens bundle"]["function"] == "export_lens_metadata_file"
        for sub_name in ("Audio stems bundle", "Optical lens bundle"):
            err_msg = by_sub[sub_name]["error"]
            assert "sk-secret123456" not in err_msg
            assert "[REDACTED]" in err_msg

        sanitized = tel.to_dict()
        assert "sk-secret123456" not in str(sanitized)




# ============================================================================
# v2.31.0: PM-FEAT-061 Stunt Rigging & Practical SFX + PM-FEAT-062 Creative Attention & Visual Saliency
# ============================================================================

import csv
import json
import math
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List

import pytest

from omni_director.agents.council import ProductCouncilOrchestrator, ProductManagerAgent
from omni_director.cli import main as cli_main
from omni_director.doctor import CheckStatus, run_doctor
from omni_director.agents.agent import DirectorPipeline
from omni_director.presets import (
    DOMAIN_ARCHETYPES,
    create_bible,
    get_domain_attention_saliency_profile,
    get_domain_stunt_sfx_profile,
    get_preset_bible,
)
from omni_director.schemas import (
    AbcdScorecardSpec,
    AttentionPlatformBenchmarkEnum,
    AttentionPretestVerdictEnum,
    AuditResult,
    CoherenceCheckStatusEnum,
    CoherenceDomainPairEnum,
    CouncilFindingSeverity,
    ProductionBundle,
    SaliencyFixationPointSpec,
    SceneAttentionSaliencySpec,
    SceneStuntSfxSpec,
    StorytellingMode,
    StuntDisciplineEnum,
    StuntPhysicsClearanceEnum,
)
from omni_director.telemetry import (
    KNOWN_PRODUCTION_ARTIFACTS,
    SAFE_KEYS,
    SECRET_PATTERN,
    RuntimeTelemetry,
    _is_sensitive_key,
    verify_bundle_checksums,
)
from omni_director.tools.archive_vault import (
    EXACT_ARTIFACT_DEPARTMENT_MAP,
    VaultDepartmentEnum,
    classify_artifact_department,
)
from omni_director.tools.attention_saliency_qa import (
    compile_attention_saliency_manifest,
    compute_cognitive_clutter_index,
    compute_first_3s_hook_score,
    compute_saccade_jump_norm,
    evaluate_abcd_pillars,
    export_attention_saliency_bundle,
    format_attention_saliency_token,
)
from omni_director.tools.html_compiler import compile_storyboard_html
from omni_director.tools.html_hud_v231 import (
    _seconds_to_smpte,
    build_v231_hud_bundle,
    synthesize_v231_attention_saliency_state,
    synthesize_v231_stunt_sfx_state,
)
from omni_director.tools.otio_coherence import (
    evaluate_cross_department_coherence,
    reconcile_cross_department_conflicts,
)
from omni_director.tools.prompt_auditor import (
    audit_omni_scene_prompt,
    compile_clean_omni_prompt,
    heal_omni_scene_prompt,
)
from omni_director.tools.stunt_sfx_choreography import (
    compile_stunt_sfx_manifest,
    compute_cumulative_haze_mg_m3,
    compute_rigging_wll_safety_factor,
    compute_stopping_distance_m,
    export_stunt_sfx_bundle,
    format_stunt_sfx_token,
)


class TestV231StuntSfxAndAttentionSaliencyFeatures:
    """Comprehensive test suite for v2.31.0: PM-FEAT-061 & PM-FEAT-062, integration, and adversarial tests."""

    def test_pm_feat_061_six_archetype_and_mode_ab_stunt_sfx_physics(self, tmp_path: Path):
        """Verify PM-FEAT-061 across all 6 archetypes, Mode A vs B, deterministic physics, and export bundle."""
        for dom in DOMAIN_ARCHETYPES:
            prof = get_domain_stunt_sfx_profile(dom)
            assert prof["domain_archetype"] == dom
            assert isinstance(prof["discipline"], StuntDisciplineEnum)
            assert prof["rated_breaking_strength_kn"] > 0.0
            assert prof["dynamic_load_kg"] > 0.0
            wll = compute_rigging_wll_safety_factor(
                prof["rated_breaking_strength_kn"],
                prof["dynamic_load_kg"],
                prof["arrest_g_factor"],
            )
            assert wll >= 10.0

            # Insurance rider required for high kinetic/automotive disciplines
            if dom in ("automotive_robotics", "kinetic_action"):
                assert prof["requires_stunt_coi_rider"] is True
            else:
                assert prof["requires_stunt_coi_rider"] is False

            # Test deterministic stopping distance physics: v*t_r + v^2 / (2*mu*g)
            spd_kmh = prof["vehicle_speed_kmh"]
            v_ms = spd_kmh / 3.6
            mu = prof["surface_friction_mu"]
            t_r = prof["reaction_sec"]
            if spd_kmh > 0.0 and mu > 0.0:
                expected_stop = round((v_ms * t_r) + ((v_ms * v_ms) / (2.0 * mu * 9.80665)), 3)
                computed_stop = compute_stopping_distance_m(spd_kmh, mu, t_r)
                assert abs(computed_stop - expected_stop) <= 0.02

            # Test Mode A and Mode B hydration
            for mode_enum, mode_code in (
                (StorytellingMode.MODE_A_PARALLEL_CUT, "A"),
                (StorytellingMode.MODE_B_CONTINUOUS_CHAIN, "B"),
            ):
                bible = create_bible(dom, storytelling_mode=mode_enum, project_title=f"v231_stunt_{dom}_{mode_code}")
                assert bible.master_stunt_sfx is not None
                manifest = bible.master_stunt_sfx
                assert manifest.commercial_domain == dom
                assert f"Mode {mode_code}" in manifest.storytelling_mode
                assert manifest.all_physics_cleared is True
                assert manifest.min_wll_safety_factor >= 10.0
                assert manifest.clearance_status == StuntPhysicsClearanceEnum.PHYSICS_CLEARED
                assert manifest.stunt_sfx_token.startswith("[STUNT_SFX: ")
                assert "physics_cleared" in manifest.stunt_sfx_token

                # Mode B geometric haze accumulation > Mode A max single scene
                if mode_code == "B" and len(manifest.sfx_cues) > 1 and any(c.haze_mg_m3 > 0.0 for c in manifest.sfx_cues):
                    haze_vals = [c.haze_mg_m3 for c in manifest.sfx_cues]
                    haze_b = compute_cumulative_haze_mg_m3(haze_vals, continuous_mode=True)
                    haze_a = compute_cumulative_haze_mg_m3(haze_vals, continuous_mode=False)
                    assert haze_b >= haze_a

        # Verify export bundle files and formats
        ikea = get_preset_bible("ikea-asmr")
        stunt_dir = tmp_path / "stunt_export"
        exported = export_stunt_sfx_bundle(ikea, stunt_dir)
        assert len(exported) == 4
        for expected_file in (
            "stunt_sfx_manifest.json",
            "rigging_load_physics.csv",
            "sfx_cue_trigger_sheet.csv",
            "stunt_coordinator_tech_plan.md",
        ):
            p = stunt_dir / expected_file
            assert p.is_file(), f"Missing exported stunt artifact: {expected_file}"
            assert p.stat().st_size > 0

        # Validate JSON content
        manifest_data = json.loads((stunt_dir / "stunt_sfx_manifest.json").read_text(encoding="utf-8"))
        assert manifest_data["all_physics_cleared"] is True
        assert manifest_data["min_wll_safety_factor"] >= 10.0

        # Validate CSV structures
        with open(stunt_dir / "rigging_load_physics.csv", "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            assert len(rows) == len(ikea.scenes)
            for r in rows:
                assert float(r["wll_safety_factor"]) >= 10.0
                assert r["wll_compliant"] == "True"

        with open(stunt_dir / "sfx_cue_trigger_sheet.csv", "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            cues = list(reader)
            assert len(cues) == len(ikea.scenes)
            for c in cues:
                assert "01:" in c["trigger_tc_smpte"]

        # Validate Markdown content
        md_text = (stunt_dir / "stunt_coordinator_tech_plan.md").read_text(encoding="utf-8")
        assert "Stunt Rigging & Practical SFX" in md_text
        assert "Clearance Status" in md_text

    def test_pm_feat_062_six_archetype_and_mode_ab_attention_saliency(self, tmp_path: Path):
        """Verify PM-FEAT-062 across all 6 archetypes, Mode A vs B, platform benchmarks, and export bundle."""
        for dom in DOMAIN_ARCHETYPES:
            prof = get_domain_attention_saliency_profile(dom)
            assert prof["domain_archetype"] == dom
            assert isinstance(prof["platform_benchmark"], AttentionPlatformBenchmarkEnum)
            assert prof["min_hook_target"] >= 72.0
            assert prof["brand_fixation_pct"] >= 22.0
            assert prof["max_clutter_target"] <= 68.0

            # Test Mode A and Mode B hydration
            for mode_enum, mode_code in (
                (StorytellingMode.MODE_A_PARALLEL_CUT, "A"),
                (StorytellingMode.MODE_B_CONTINUOUS_CHAIN, "B"),
            ):
                bible = create_bible(dom, storytelling_mode=mode_enum, project_title=f"v231_attn_{dom}_{mode_code}")
                assert bible.master_attention_saliency is not None
                manifest = bible.master_attention_saliency
                assert manifest.commercial_domain == dom
                assert f"Mode {mode_code}" in manifest.storytelling_mode
                assert manifest.all_attention_cleared is True
                assert manifest.hook_3s_score >= 72.0
                assert manifest.mean_brand_fixation_pct >= 22.0
                assert manifest.max_cognitive_clutter_idx <= 68.0
                assert manifest.pretest_verdict == AttentionPretestVerdictEnum.PRETEST_CLEARED
                assert manifest.attention_saliency_token.startswith("[ATTENTION_QA: ")
                assert "pretest_cleared" in manifest.attention_saliency_token

                # Mode B enforces tighter saccade jump continuity
                if mode_code == "B":
                    assert manifest.max_saccade_jump_norm <= 0.25
                else:
                    assert manifest.max_saccade_jump_norm <= 0.45

                # ABCD scorecard validation
                abcd = manifest.abcd_scorecard
                assert abcd.attract_score >= 70.0
                assert abcd.brand_score >= 70.0
                assert abcd.connect_score >= 70.0
                assert abcd.direct_score >= 70.0
                assert abcd.composite_abcd_score >= 70.0

        # Verify export bundle files and formats
        ikea = get_preset_bible("ikea-asmr")
        attn_dir = tmp_path / "attention_export"
        exported = export_attention_saliency_bundle(ikea, attn_dir)
        assert len(exported) == 4
        for expected_file in (
            "attention_saliency_manifest.json",
            "saliency_fixation_heatmap.csv",
            "abcd_hook_scorecard.csv",
            "creative_attention_brief.md",
        ):
            p = attn_dir / expected_file
            assert p.is_file(), f"Missing exported attention artifact: {expected_file}"
            assert p.stat().st_size > 0

        # Validate JSON content
        manifest_data = json.loads((attn_dir / "attention_saliency_manifest.json").read_text(encoding="utf-8"))
        assert manifest_data["all_attention_cleared"] is True
        assert manifest_data["hook_3s_score"] >= 72.0

        # Validate CSV structures
        with open(attn_dir / "saliency_fixation_heatmap.csv", "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            heat_rows = list(reader)
            assert len(heat_rows) >= len(ikea.scenes)
            for r in heat_rows:
                assert 0.0 <= float(r["x_norm"]) <= 1.0
                assert 0.0 <= float(r["y_norm"]) <= 1.0
                assert float(r["fixation_weight_pct"]) > 0.0

        with open(attn_dir / "abcd_hook_scorecard.csv", "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            abcd_rows = list(reader)
            assert len(abcd_rows) == len(ikea.scenes)
            for r in abcd_rows:
                assert float(r["hook_3s_score"]) >= 72.0
                assert r["pretest_verdict"] == "pretest_cleared"

        # Validate Markdown content
        md_text = (attn_dir / "creative_attention_brief.md").read_text(encoding="utf-8")
        assert "Creative Attention, Visual Saliency & ABCD" in md_text
        assert "Platform Benchmark" in md_text

    def test_v231_full_pipeline_nle_bagit_telemetry_and_council_audit(self, tmp_path: Path):
        """Verify end-to-end pipeline run, 8 new artifacts, BagIt department mapping, telemetry, doctor, and council."""
        from omni_director.tools.nle_export import export_all_nle_artifacts

        pipeline = DirectorPipeline()
        out_dir = tmp_path / "pipeline_run_ikea"
        bundle = pipeline.run(preset_name="ikea-asmr", output_dir=out_dir, dry_run=True)
        tel = RuntimeTelemetry(project_title="v231_pipeline_verification")
        export_all_nle_artifacts(bundle.bible, out_dir, fps=24, telemetry=tel)

        # 1. Assert all 8 new artifact files exist on disk with valid content
        v231_artifacts = [
            "stunt_sfx_manifest.json",
            "rigging_load_physics.csv",
            "sfx_cue_trigger_sheet.csv",
            "stunt_coordinator_tech_plan.md",
            "attention_saliency_manifest.json",
            "saliency_fixation_heatmap.csv",
            "abcd_hook_scorecard.csv",
            "creative_attention_brief.md",
        ]
        for art_name in v231_artifacts:
            art_p = out_dir / art_name
            assert art_p.is_file(), f"Pipeline failed to generate {art_name}"
            assert art_p.stat().st_size > 0

        # 2. Check exact BagIt department routing
        assert EXACT_ARTIFACT_DEPARTMENT_MAP["stunt_sfx_manifest.json"] == VaultDepartmentEnum.LEGAL_SAFETY_QC
        assert EXACT_ARTIFACT_DEPARTMENT_MAP["rigging_load_physics.csv"] == VaultDepartmentEnum.CAMERA_OPTICS_VP
        assert EXACT_ARTIFACT_DEPARTMENT_MAP["sfx_cue_trigger_sheet.csv"] == VaultDepartmentEnum.CAMERA_OPTICS_VP
        assert EXACT_ARTIFACT_DEPARTMENT_MAP["stunt_coordinator_tech_plan.md"] == VaultDepartmentEnum.LEGAL_SAFETY_QC
        assert EXACT_ARTIFACT_DEPARTMENT_MAP["attention_saliency_manifest.json"] == VaultDepartmentEnum.MASTERING_IMF_PITCH
        assert EXACT_ARTIFACT_DEPARTMENT_MAP["saliency_fixation_heatmap.csv"] == VaultDepartmentEnum.COLOR_VFX_HDR
        assert EXACT_ARTIFACT_DEPARTMENT_MAP["abcd_hook_scorecard.csv"] == VaultDepartmentEnum.MASTERING_IMF_PITCH
        assert EXACT_ARTIFACT_DEPARTMENT_MAP["creative_attention_brief.md"] == VaultDepartmentEnum.MASTERING_IMF_PITCH

        for art_name in v231_artifacts:
            assert classify_artifact_department(art_name) == EXACT_ARTIFACT_DEPARTMENT_MAP[art_name]

        # 3. Verify bundle checksums
        valid_checksums, mismatches = verify_bundle_checksums(out_dir)
        assert valid_checksums is True
        assert len(mismatches) == 0

        # 4. Telemetry unredacted SAFE_KEYS verification
        tel_file = out_dir / "telemetry.json"
        assert tel_file.is_file()
        tel_data = json.loads(tel_file.read_text(encoding="utf-8"))
        meta = tel_data.get("metadata", {})
        v231_safe_keys = [
            "stunt_sfx_token",
            "stunt_rig_count",
            "stunt_min_wll_safety_factor",
            "stunt_max_stopping_dist_m",
            "stunt_haze_mg_m3",
            "stunt_physics_cleared",
            "attention_saliency_token",
            "attention_hook_3s_score",
            "attention_brand_fixation_pct",
            "attention_max_clutter_idx",
            "attention_abcd_score",
            "attention_pretest_passed",
        ]
        for sk in v231_safe_keys:
            assert sk in SAFE_KEYS, f"{sk} missing from SAFE_KEYS"
            assert sk in meta, f"{sk} missing from telemetry metadata"
            assert meta[sk] is not None
            assert "[REDACTED]" not in str(meta[sk])

        # 5. Doctor parity checks
        doc_report = run_doctor()
        assert doc_report.passed is True
        parity_check = next((c for c in doc_report.checks if c.name == "artifact_telemetry_parity"), None)
        assert parity_check is not None
        assert parity_check.status == CheckStatus.PASS
        ver_check = next((c for c in doc_report.checks if c.name == "version_metadata_parity"), None)
        assert ver_check is not None
        assert ver_check.status == CheckStatus.PASS

        # 6. PM Agent inspection
        pm_report = ProductManagerAgent().inspect_product()
        pm_feat_ids = [p.feature_id for p in pm_report]
        assert "PM-FEAT-061" in pm_feat_ids
        assert "PM-FEAT-062" in pm_feat_ids
        p61 = next(p for p in pm_report if p.feature_id == "PM-FEAT-061")
        p62 = next(p for p in pm_report if p.feature_id == "PM-FEAT-062")
        assert p61.status == "implemented"
        assert p62.status == "implemented"

        # 7. Product Council audit scores >= 90.0 with 0 critical findings
        audit_report = ProductCouncilOrchestrator().audit(bundle)
        assert audit_report.overall_score >= 90.0
        assert audit_report.critical_findings_count == 0
        assert audit_report.passed is True

    def test_v231_cli_export_formats_standalone_flags_and_verify_bundle(self, tmp_path: Path):
        """Verify CLI exports for compound formats, granular formats, and standalone flags with checksum verification."""
        # First generate a bundle
        bundle_dir = tmp_path / "cli_bundle"
        pipeline = DirectorPipeline()
        bundle = pipeline.run(preset_name="ikea-asmr", output_dir=bundle_dir, dry_run=True)
        assert (bundle_dir / "production_bundle.json").is_file()

        # Test compound formats via CLI export
        for fmt in ("stunt-sfx", "attention-saliency"):
            exit_code = cli_main(["export", "--preset", "ikea-asmr", "--format", fmt, "-o", str(bundle_dir)])
            assert exit_code == 0
            valid_ck, mismatches = verify_bundle_checksums(bundle_dir)
            assert valid_ck is True, f"Checksum verification failed after --format {fmt}: {mismatches}"

        # Test granular formats
        granular_formats = [
            ("stunt-sfx-json", "stunt_sfx_manifest.json"),
            ("rigging-physics-csv", "rigging_load_physics.csv"),
            ("sfx-cues-csv", "sfx_cue_trigger_sheet.csv"),
            ("stunt-plan-md", "stunt_coordinator_tech_plan.md"),
            ("attention-json", "attention_saliency_manifest.json"),
            ("saliency-heatmap-csv", "saliency_fixation_heatmap.csv"),
            ("abcd-scorecard-csv", "abcd_hook_scorecard.csv"),
            ("attention-brief-md", "creative_attention_brief.md"),
        ]
        for fmt, target_file in granular_formats:
            exit_code = cli_main(["export", "--preset", "ikea-asmr", "--format", fmt, "-o", str(bundle_dir)])
            assert exit_code == 0
            assert (bundle_dir / target_file).is_file()
            valid_ck, mismatches = verify_bundle_checksums(bundle_dir)
            assert valid_ck is True

        # Test standalone flags into an existing bundle dir (targeted refresh + verify_bundle_checksums)
        for flag in ("--stunt-sfx", "--attention-saliency", "--rigging-physics-csv", "--abcd-scorecard-csv"):
            exit_code = cli_main(["export", "--preset", "ikea-asmr", flag, "-o", str(bundle_dir)])
            assert exit_code == 0
            valid_ck, mismatches = verify_bundle_checksums(bundle_dir)
            assert valid_ck is True

        # Test standalone flags into fresh clean directories (asserting ONLY targeted files written)
        standalone_dir = tmp_path / "standalone_stunt_clean"
        exit_code_st = cli_main(["export", "--preset", "ikea-asmr", "--stunt-sfx", "-o", str(standalone_dir)])
        assert exit_code_st == 0
        assert not (standalone_dir / "timeline.edl").exists()
        assert not (standalone_dir / "storyboard_preview.html").exists()
        assert (standalone_dir / "stunt_sfx_manifest.json").exists()
        stunt_files = {f.name for f in standalone_dir.iterdir()}
        assert stunt_files == {
            "stunt_sfx_manifest.json",
            "rigging_load_physics.csv",
            "sfx_cue_trigger_sheet.csv",
            "stunt_coordinator_tech_plan.md",
        }

        single_dir = tmp_path / "single_rigging_clean"
        exit_code_rig = cli_main(["export", "--preset", "ikea-asmr", "--rigging-physics-csv", "-o", str(single_dir)])
        assert exit_code_rig == 0
        single_files = {f.name for f in single_dir.iterdir()}
        assert single_files == {"rigging_load_physics.csv"}

    def test_v231_prompt_auditor_healing_clean_strip_and_otio_chk20_chk21(self):
        """Verify prompt auditing, healing, prompt cleaning, and OTIO CHK-20/21 coherence checks & reconciliation."""
        ikea = get_preset_bible("ikea-asmr")
        sc = ikea.scenes[0].model_copy(deep=True)
        sc.omni_prose_prompt = re.sub(r"\[(?:STUNT_SFX|ATTENTION_QA):[^\]]*\]", "", sc.omni_prose_prompt).strip()
        b_heal = ikea.model_copy(deep=True)

        # Audit prompt with missing tokens -> fails stunt and attention compliance
        audit_res = audit_omni_scene_prompt(sc, bible=b_heal)
        assert audit_res.stunt_sfx_compliant is False
        assert audit_res.attention_saliency_compliant is False

        # Heal prompt -> injects compliant tokens and achieves score >= 90
        healed_res = heal_omni_scene_prompt(sc, bible=b_heal)
        assert healed_res.audit.stunt_sfx_compliant is True
        assert healed_res.audit.attention_saliency_compliant is True
        assert healed_res.audit.score >= 90.0
        assert "[STUNT_SFX:" in healed_res.healed_prompt
        assert "[ATTENTION_QA:" in healed_res.healed_prompt

        # Clean omni prompt strictly strips both tokens
        clean_prompt = compile_clean_omni_prompt(healed_res.healed_prompt)
        assert "[STUNT_SFX:" not in clean_prompt
        assert "[ATTENTION_QA:" not in clean_prompt

        # Audit ok with healed prompt
        sc_tok = sc.model_copy(deep=True)
        sc_tok.omni_prose_prompt = healed_res.healed_prompt
        audit_ok = audit_omni_scene_prompt(sc_tok, bible=b_heal)
        assert audit_ok.stunt_sfx_compliant is True
        assert audit_ok.attention_saliency_compliant is True

        # Audit bad when uncleared
        b_bad = b_heal.model_copy(deep=True)
        b_bad.master_stunt_sfx.all_physics_cleared = False
        b_bad.master_attention_saliency.all_attention_cleared = False
        audit_bad = audit_omni_scene_prompt(sc_tok, bible=b_bad)
        assert audit_bad.stunt_sfx_compliant is False
        assert audit_bad.attention_saliency_compliant is False

        # OTIO Coherence Checks CHK-20 and CHK-21 evaluation
        checks = evaluate_cross_department_coherence(ikea)
        assert len(checks) == 25
        chk_map = {c.check_id: c for c in checks}
        assert "CHK-20-STUNT-SFX-SAFETY-COI" in chk_map
        assert "CHK-21-ATTENTION-SALIENCY-PACKSHOT-REFRAME" in chk_map
        assert chk_map["CHK-20-STUNT-SFX-SAFETY-COI"].status == CoherenceCheckStatusEnum.PASS
        assert chk_map["CHK-21-ATTENTION-SALIENCY-PACKSHOT-REFRAME"].status == CoherenceCheckStatusEnum.PASS

        # Inject conflict into Stunt SFX (safety hold violation)
        conflicted_bible = ikea.model_copy(deep=True)
        conflicted_bible.master_stunt_sfx.all_physics_cleared = False
        conflicted_bible.master_stunt_sfx.clearance_status = StuntPhysicsClearanceEnum.HOLD_RIGGING_VIOLATION
        chk_conflicted = {c.check_id: c for c in evaluate_cross_department_coherence(conflicted_bible)}
        assert chk_conflicted["CHK-20-STUNT-SFX-SAFETY-COI"].status == CoherenceCheckStatusEnum.CONFLICT

        # Reconcile cross-department conflicts restores PASS
        reconciled_bible = reconcile_cross_department_conflicts(conflicted_bible)
        chk_reconciled = {c.check_id: c for c in evaluate_cross_department_coherence(reconciled_bible)}
        assert chk_reconciled["CHK-20-STUNT-SFX-SAFETY-COI"].status == CoherenceCheckStatusEnum.PASS
        assert reconciled_bible.master_stunt_sfx.all_physics_cleared is True

    def test_v231_html_hud_compilation_accessibility_hotkeys_and_js_syntax(self, tmp_path: Path):
        """Verify HTML animatic HUD elements, WCAG ARIA attributes, hotkeys F6/F7, zero alerts, and JS syntax."""
        ikea = get_preset_bible("ikea-asmr")
        out_html_path = tmp_path / "storyboard_preview.html"
        bundle = ProductionBundle(
            bible=ikea,
            storyboard_html_path=str(out_html_path),
            bundle_json_path=str(tmp_path / "bundle.json"),
        )
        compiled_path = compile_storyboard_html(bundle, tmp_path)
        html = compiled_path.read_text(encoding="utf-8")

        # Required DOM elements
        required_elements = [
            'id="modal-stunt-sfx"',
            'id="modal-attention-saliency"',
            'id="btn-stunt-sfx-animatic"',
            'id="btn-attention-saliency-animatic"',
            'id="stunt-sfx-physics-svg"',
            'id="attention-saliency-svg"',
            'id="v231-friction-toggle"',
        ]
        for elem in required_elements:
            assert elem in html, f"Missing required HUD element: {elem}"

        # Hotkeys F6 and F7 in script and command palette
        assert '"F6"' in html or "'F6'" in html
        assert '"F7"' in html or "'F7'" in html
        assert "'stuntsfx'" in html
        assert "'attentionsaliency'" in html

        # WCAG 2.2 AA ARIA accessibility attributes
        assert 'role="dialog"' in html
        assert 'aria-modal="true"' in html
        assert 'aria-labelledby="v231-stunt-sfx-title"' in html
        assert 'aria-labelledby="v231-attention-title"' in html

        # Zero blocking alert(), confirm(), prompt() in UI scripts
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html)

        # Zero hardcoded version strings in html_hud_v231.py
        hud_src = Path("omni_director/tools/html_hud_v231.py").read_text(encoding="utf-8")
        assert "__version__" in hud_src
        assert '"v2.31.0"' not in hud_src
        assert "'v2.31.0'" not in hud_src

        # Syntax check inline scripts using node if available
        if shutil.which("node"):
            script_blocks = re.findall(r"<script(?:\s+[^>]*)?>(.*?)</script>", html, re.DOTALL)
            for i, script_content in enumerate(script_blocks):
                # Wrap in IIFE to validate isolated syntax
                test_js = tmp_path / f"test_script_{i}.js"
                test_js.write_text(f"(function(){{\n{script_content}\n}})();", encoding="utf-8")
                proc = subprocess.run(["node", "--check", str(test_js)], capture_output=True, text=True)
                assert proc.returncode == 0, f"node --check failed on script block {i}: {proc.stderr}"

    def test_v231_adversarial_stunt_physics_zero_negative_nan_inf_and_unsafe_overrides(self):
        """Adversarial testing: zero, negative, NaN/Inf physics inputs, and unsafe domain profile overrides."""
        # Negative / zero speed, negative / zero friction, negative reaction time, NaN/Inf
        for bad_v in (-40.0, -0.1, float("nan"), float("inf"), float("-inf")):
            assert compute_stopping_distance_m(bad_v, 0.7, 1.2) == -1.0
        for bad_mu in (0.0, -0.3, -1.0, float("nan"), float("inf"), float("-inf")):
            assert compute_stopping_distance_m(20.0, bad_mu, 1.2) == -1.0
        for bad_tr in (-1.0, float("nan"), float("inf"), float("-inf")):
            assert compute_stopping_distance_m(20.0, 0.7, bad_tr) == -1.0

        # Rigging WLL safety factor with zero/negative load, zero breaking strength, zero arrest G
        for bad_load in (0.0, -10.0, float("nan"), float("inf"), float("-inf")):
            assert compute_rigging_wll_safety_factor(bad_load, 25.0, 3.5) == 0.0
        for bad_str in (0.0, -5.0, float("nan"), float("inf"), float("-inf")):
            assert compute_rigging_wll_safety_factor(85.0, bad_str, 3.5) == 0.0
        for bad_g in (0.0, -2.0, float("nan"), float("inf"), float("-inf")):
            assert compute_rigging_wll_safety_factor(85.0, 25.0, bad_g) == 0.0

        # Cumulative haze with NaN, Inf, and negative values must return finite value triggering OSHA violation
        bad_haze = compute_cumulative_haze_mg_m3([float("nan"), float("inf"), -2.0], continuous_mode=True)
        assert math.isfinite(bad_haze)
        assert bad_haze > 5.0  # Exceeds OSHA PEL 5.0 mg/m3

        # Inject unsafe overrides into stunt manifest compilation
        ikea = get_preset_bible("ikea-asmr").model_copy(deep=True)
        unsafe_prof = {
            "rated_breaking_strength_kn": 1.0,
            "dynamic_load_kg": 200.0,
            "arrest_g_factor": 4.0,
            "haze_mg_m3": 8.5,
            "vehicle_speed_kmh": -5.0,
            "surface_friction_mu": 0.0,
        }
        manifest = compile_stunt_sfx_manifest(ikea, domain_profile=unsafe_prof)
        assert manifest.clearance_status == StuntPhysicsClearanceEnum.HOLD_RIGGING_VIOLATION
        assert manifest.all_physics_cleared is False
        assert manifest.min_wll_safety_factor < 10.0

        # Independent physical failure gates proven in isolation
        # Gate A: OSHA haze violation (haze_mg_m3 = 8.5 > 5.0)
        m_haze = compile_stunt_sfx_manifest(ikea, domain_profile={"haze_mg_m3": 8.5})
        assert m_haze.all_physics_cleared is False
        assert m_haze.peak_haze_mg_m3 >= 8.5

        # Gate B: Negative vehicle speed (vehicle_speed_kmh = -5.0)
        m_spd = compile_stunt_sfx_manifest(ikea, domain_profile={"vehicle_speed_kmh": -5.0})
        assert m_spd.all_physics_cleared is False

        # Gate C: Low WLL breaking strength (5.0 kN for 200 kg load)
        m_wll = compile_stunt_sfx_manifest(
            ikea,
            domain_profile={"rated_breaking_strength_kn": 5.0, "dynamic_load_kg": 200.0},
        )
        assert m_wll.all_physics_cleared is False
        assert m_wll.min_wll_safety_factor < 10.0

        # Gate D: Audio sync tolerance slippage (sync_tolerance_ms = 35.0 > 20.0ms)
        m_sync = compile_stunt_sfx_manifest(ikea, domain_profile={"sync_tolerance_ms": 35.0})
        assert m_sync.all_physics_cleared is False
        assert m_sync.max_sync_tolerance_ms >= 35.0

        # Safe serialization with allow_nan=False
        dumped_json = json.dumps(manifest.model_dump(mode="json"), allow_nan=False)
        assert "NaN" not in dumped_json
        assert "Infinity" not in dumped_json

        # Prompt auditor catches unsafe stunt physics
        token = format_stunt_sfx_token(manifest)
        audit_res = audit_omni_scene_prompt(f"Scene prompt text. {token}")
        assert audit_res.stunt_sfx_compliant is False

        # OTIO CHK-20 flags failure on unsafe bible
        ikea.master_stunt_sfx = manifest
        checks = {c.check_id: c for c in evaluate_cross_department_coherence(ikea)}
        assert checks["CHK-20-STUNT-SFX-SAFETY-COI"].status == CoherenceCheckStatusEnum.CONFLICT

        # Council audit scores lower and flags critical/warning findings (non-tautological)
        bundle = ProductionBundle(
            bible=ikea,
            storyboard_html_path="artifacts/storyboard_preview.html",
            bundle_json_path="artifacts/production_bundle.json",
        )
        report = ProductCouncilOrchestrator().audit(bundle)
        assert report.overall_score < 100.0
        stunt_findings = [
            f
            for r in report.reviews
            for f in r.findings
            if "stunt" in f.category.lower() or "physics" in f.category.lower()
        ]
        assert stunt_findings, "Expected stunt/physics council findings"
        assert any(
            f.severity in (CouncilFindingSeverity.HIGH, CouncilFindingSeverity.CRITICAL, CouncilFindingSeverity.WARNING)
            and f.severity != CouncilFindingSeverity.INFO
            for f in stunt_findings
        ), f"Expected HIGH/CRITICAL/WARNING finding for stunt failure, got: {[f.severity for f in stunt_findings]}"

        # Explicitly verify sync_tolerance_ms = 35.0 (manifest & scene) triggers Council deduction and non-INFO findings
        sync_bible = get_preset_bible("ikea-asmr").model_copy(deep=True)
        sync_bible.master_stunt_sfx.max_sync_tolerance_ms = 35.0
        sync_bible.master_stunt_sfx.scene_specs[0].sync_tolerance_ms = 35.0
        sync_bible.master_stunt_sfx.all_physics_cleared = False
        sync_bundle = ProductionBundle(
            bible=sync_bible,
            storyboard_html_path="artifacts/storyboard_preview.html",
            bundle_json_path="artifacts/production_bundle.json",
        )
        sync_report = ProductCouncilOrchestrator().audit(sync_bundle)
        assert sync_report.overall_score < 100.0
        assert any(
            f.severity in (CouncilFindingSeverity.HIGH, CouncilFindingSeverity.CRITICAL, CouncilFindingSeverity.WARNING)
            and ("stunt" in f.category.lower() or "sync" in f.message.lower())
            for r in sync_report.reviews
            for f in r.findings
        )

        # Explicitly verify bundle.audit_reports with stunt_sfx_compliant=False causes Council score deduction and non-INFO findings
        audit_rep_fail = [
            AuditResult(
                scene_index=1,
                score=75.0,
                passed=False,
                stunt_sfx_compliant=False,
                attention_saliency_compliant=True,
                violations=["Missing stunt SFX telemetry token"],
            )
        ]
        audit_rep_bundle = ProductionBundle(
            bible=get_preset_bible("ikea-asmr").model_copy(deep=True),
            storyboard_html_path="artifacts/storyboard_preview.html",
            bundle_json_path="artifacts/production_bundle.json",
            audit_reports=audit_rep_fail,
        )
        audit_rep_result = ProductCouncilOrchestrator().audit(audit_rep_bundle)
        assert audit_rep_result.overall_score < 100.0
        assert any(
            f.severity in (CouncilFindingSeverity.HIGH, CouncilFindingSeverity.CRITICAL, CouncilFindingSeverity.WARNING)
            and f.category == "audit_report_stunt_sfx_non_compliant"
            for r in audit_rep_result.reviews
            for f in r.findings
        )

    def test_v231_adversarial_attention_saliency_clutter_whiplash_oob_and_blocked(self):
        """Adversarial testing: hook/clutter/jump boundary calculations, out-of-bounds coordinates, and blocked verdicts."""
        # NaN / Inf in hook score computation returns 0.0
        assert compute_first_3s_hook_score(float("nan"), 0.5, 0.5, 0.5) == 0.0
        assert compute_first_3s_hook_score(0.8, float("inf"), 0.5, 0.5) == 0.0
        assert compute_first_3s_hook_score(-1.0, -1.0, -1.0, -1.0) == 0.0
        assert compute_first_3s_hook_score(0.8, -1.0, 0.5, 0.5) < compute_first_3s_hook_score(0.8, 0.2, 0.5, 0.5)

        # Extreme saccade jump
        extreme_jump = compute_saccade_jump_norm((0.05, 0.05), (0.95, 0.95))
        assert extreme_jump > 0.45

        # Extreme clutter with high word count and many focal zones
        extreme_clutter = compute_cognitive_clutter_index(super_word_count=45, active_focal_zones=6, contrast_ratio=21.0)
        assert extreme_clutter > 68.0

        # Inject failing overrides into attention manifest compilation
        ikea = get_preset_bible("ikea-asmr").model_copy(deep=True)
        failing_prof = {
            "focal_x_norm": 1.8,
            "focal_y_norm": -0.5,
            "cognitive_clutter_idx": 85.0,
            "brand_fixation_pct": 10.0,
        }
        manifest = compile_attention_saliency_manifest(ikea, domain_profile=failing_prof)
        assert manifest.all_attention_cleared is False
        assert manifest.pretest_verdict in (
            AttentionPretestVerdictEnum.BLOCKED_LOW_ATTENTION,
            AttentionPretestVerdictEnum.OPTIMIZE_HOOK_OR_CLUTTER,
        )

        # Coordinates clamped to [0.0, 1.0]
        for sc in manifest.scene_specs:
            assert 0.0 <= sc.focal_x_norm <= 1.0
            assert 0.0 <= sc.focal_y_norm <= 1.0

        # Safe serialization
        dumped_json = json.dumps(manifest.model_dump(mode="json"), allow_nan=False)
        assert "NaN" not in dumped_json
        assert "Infinity" not in dumped_json

        # Prompt auditor catches failed attention
        token = format_attention_saliency_token(manifest)
        audit_res = audit_omni_scene_prompt(f"Scene prompt. {token}")
        assert audit_res.attention_saliency_compliant is False

        # OTIO CHK-21 flags conflict
        ikea.master_attention_saliency = manifest
        checks = {c.check_id: c for c in evaluate_cross_department_coherence(ikea)}
        assert checks["CHK-21-ATTENTION-SALIENCY-PACKSHOT-REFRAME"].status == CoherenceCheckStatusEnum.CONFLICT

        # Council audit reflects failure (non-tautological)
        bundle = ProductionBundle(
            bible=ikea,
            storyboard_html_path="artifacts/storyboard_preview.html",
            bundle_json_path="artifacts/production_bundle.json",
        )
        report = ProductCouncilOrchestrator().audit(bundle)
        assert report.overall_score < 100.0
        attn_findings = [
            f
            for r in report.reviews
            for f in r.findings
            if "attention" in f.category.lower() or "saliency" in f.category.lower()
        ]
        assert attn_findings, "Expected attention/saliency council findings"
        assert any(
            f.severity in (CouncilFindingSeverity.HIGH, CouncilFindingSeverity.CRITICAL, CouncilFindingSeverity.WARNING)
            and f.severity != CouncilFindingSeverity.INFO
            for f in attn_findings
        ), f"Expected HIGH/CRITICAL/WARNING finding for attention failure, got: {[f.severity for f in attn_findings]}"

        # Explicitly verify JSON null fail-closed on disk manifests
        test_disk_dir = Path("artifacts")
        st_doc_null = ikea.master_stunt_sfx.model_dump(mode="json")
        st_doc_null["peak_haze_mg_m3"] = None
        at_doc_null = manifest.model_dump(mode="json")
        at_doc_null["max_cognitive_clutter_idx"] = None

        null_test_dir = test_disk_dir / "null_fail_closed_test"
        null_test_dir.mkdir(parents=True, exist_ok=True)
        try:
            (null_test_dir / "stunt_sfx_manifest.json").write_text(json.dumps(st_doc_null), encoding="utf-8")
            (null_test_dir / "attention_saliency_manifest.json").write_text(json.dumps(at_doc_null), encoding="utf-8")
            (null_test_dir / "storyboard_preview.html").write_text("<html></html>", encoding="utf-8")
            (null_test_dir / "rigging_load_physics.csv").write_text("header\nval\n", encoding="utf-8")
            (null_test_dir / "sfx_cue_trigger_sheet.csv").write_text("header\nval\n", encoding="utf-8")
            (null_test_dir / "stunt_coordinator_tech_plan.md").write_text("# Plan\n", encoding="utf-8")
            (null_test_dir / "saliency_fixation_heatmap.csv").write_text("header\nval\n", encoding="utf-8")
            (null_test_dir / "abcd_hook_scorecard.csv").write_text("header\nval\n", encoding="utf-8")
            (null_test_dir / "creative_attention_brief.md").write_text("# Brief\n", encoding="utf-8")

            null_bundle = ProductionBundle(
                bible=ikea,
                storyboard_html_path=str(null_test_dir / "storyboard_preview.html"),
                bundle_json_path=str(null_test_dir / "production_bundle.json"),
            )
            null_report = ProductCouncilOrchestrator().audit(null_bundle)
            assert null_report.overall_score < 100.0
            null_deliv_findings = [
                f
                for r in null_report.reviews
                for f in r.findings
                if f.category in ("stunt_sfx_delivery", "attention_saliency_delivery")
            ]
            assert any(
                f.severity in (CouncilFindingSeverity.HIGH, CouncilFindingSeverity.CRITICAL, CouncilFindingSeverity.WARNING)
                for f in null_deliv_findings
            ), f"Expected HIGH/WARNING delivery findings for null values, got: {[f.severity for f in null_deliv_findings]}"
        finally:
            shutil.rmtree(null_test_dir, ignore_errors=True)

        # Explicitly verify bundle.audit_reports with attention_saliency_compliant=False causes Council score deduction and non-INFO findings
        audit_rep_fail_attn = [
            AuditResult(
                scene_index=1,
                score=70.0,
                passed=False,
                stunt_sfx_compliant=True,
                attention_saliency_compliant=False,
                violations=["Missing attention QA telemetry token"],
            )
        ]
        audit_rep_bundle_attn = ProductionBundle(
            bible=get_preset_bible("ikea-asmr").model_copy(deep=True),
            storyboard_html_path="artifacts/storyboard_preview.html",
            bundle_json_path="artifacts/production_bundle.json",
            audit_reports=audit_rep_fail_attn,
        )
        audit_rep_result_attn = ProductCouncilOrchestrator().audit(audit_rep_bundle_attn)
        assert audit_rep_result_attn.overall_score < 100.0
        assert any(
            f.severity in (CouncilFindingSeverity.HIGH, CouncilFindingSeverity.CRITICAL, CouncilFindingSeverity.WARNING)
            and f.category == "audit_report_attention_saliency_non_compliant"
            for r in audit_rep_result_attn.reviews
            for f in r.findings
        )

    def test_v231_adversarial_xss_css_csv_injection_secret_redaction_and_bagit_tamper(self, tmp_path: Path):
        """Adversarial security: XSS/CSS escaping, CSV formula injection, telemetry redaction, tampering, and legacy model prohibition."""
        ikea = get_preset_bible("ikea-asmr").model_copy(deep=True)

        # 1. XSS and CSS injection payloads in notes and metadata
        xss_payload = "</script><img src=x onerror=alert(1)>"
        ikea.master_stunt_sfx.compliance_notes.append(xss_payload)
        ikea.master_stunt_sfx.rigging_loads[0].notes = "Rig notes </script><svg onload=alert(2)>"
        ikea.master_attention_saliency.optimization_notes.append("/* safe */")

        hud_bundle = build_v231_hud_bundle(ikea)
        assert "</script><img" not in hud_bundle["scripts_html"]
        assert "</script><svg" not in hud_bundle["scripts_html"]

        out_html_path = tmp_path / "xss_preview.html"
        bundle = ProductionBundle(
            bible=ikea,
            storyboard_html_path=str(out_html_path),
            bundle_json_path=str(tmp_path / "xss_bundle.json"),
        )
        compiled_path = compile_storyboard_html(bundle, tmp_path)
        html_txt = compiled_path.read_text(encoding="utf-8")
        assert "</script><img" not in html_txt
        assert "</script><svg" not in html_txt
        assert "<script>alert" not in html_txt

        # 2. CSV Formula Injection neutralization
        # Inject payloads into fields that ARE written into exported CSV columns
        ikea.master_stunt_sfx.rigging_loads[0].anchor_point_label = " =CMD|' /C calc'!A0"
        ikea.master_stunt_sfx.sfx_cues[0].effect_type = '   +HYPERLINK("http://evil","click")'
        ikea.master_attention_saliency.fixation_points[0].label = "-2+3"
        ikea.master_attention_saliency.project_title = "@SUM(A1:A2)"
        ikea.master_attention_saliency.scene_specs[0].platform_benchmark = "@SUM(A1:A2)"

        export_dir = tmp_path / "csv_injection_test"
        export_stunt_sfx_bundle(ikea, export_dir)
        export_attention_saliency_bundle(ikea, export_dir)

        # Parse every exported CSV using Python's standard csv.reader (never line.split(','))
        for csv_file in export_dir.glob("*.csv"):
            with open(csv_file, mode="r", newline="", encoding="utf-8") as cf:
                reader = csv.reader(cf)
                for row_idx, row in enumerate(reader):
                    for col_idx, cell_value in enumerate(row):
                        # Ensure no raw unescaped formula vector remains
                        assert not cell_value.startswith(("=CMD", "+HYPERLINK", "@SUM")), (
                            f"Unescaped formula vector in {csv_file.name} [row {row_idx}, col {col_idx}]: {cell_value}"
                        )
                        if any(marker in cell_value for marker in ("CMD", "HYPERLINK", "-2+3", "SUM")):
                            assert cell_value.startswith("'"), (
                                f"Injected payload cell not neutralized with leading quote in {csv_file.name}: {cell_value}"
                            )

        # 3. Telemetry Secret Redaction vs Safe Tokens
        fake_gemini_key = "AIzaSyFakeKey1234567890123456789012345"
        fake_proj_key = "sk-proj-FakeSecretToken987654321"
        stunt_tok = ikea.master_stunt_sfx.stunt_sfx_token
        attn_tok = ikea.master_attention_saliency.attention_saliency_token

        tel = RuntimeTelemetry(
            project_title="v231_security_telemetry",
            metadata={
                "api_key": fake_gemini_key,
                "auth_token": fake_proj_key,
                "stunt_sfx_token": stunt_tok,
                "attention_saliency_token": attn_tok,
                "stunt_physics_cleared": True,
                "attention_pretest_passed": True,
            },
        )
        tel_path = tel.write_json(tmp_path / "telemetry_sec.json")
        tel_raw = tel_path.read_text(encoding="utf-8")
        assert fake_gemini_key not in tel_raw
        assert fake_proj_key not in tel_raw
        assert "[REDACTED]" in tel_raw
        assert stunt_tok in tel_raw
        assert attn_tok in tel_raw

        # 4. BagIt 1-Byte Tampering Detection
        from omni_director.tools.nle_export import export_all_nle_artifacts
        pipe_dir = tmp_path / "pipe_tamper"
        p_tamper = DirectorPipeline()
        bundle_tamper = p_tamper.run(preset_name="ikea-asmr", output_dir=pipe_dir, dry_run=True)
        export_all_nle_artifacts(bundle_tamper.bible, pipe_dir, fps=24)
        p_tamper.telemetry.write_manifest(pipe_dir)
        valid_before, _ = verify_bundle_checksums(pipe_dir)
        assert valid_before is True

        # Tamper stunt manifest by appending 1 byte
        stunt_file = pipe_dir / "stunt_sfx_manifest.json"
        stunt_file.write_bytes(stunt_file.read_bytes() + b"\n")
        valid_after, mismatches = verify_bundle_checksums(pipe_dir)
        assert valid_after is False
        assert any("stunt_sfx_manifest.json" in m for m in mismatches)

        # 5. Legacy Model Matrix Prohibition: dynamically constructed banned model string
        banned_model = "gemini-" + "3." + "1-pro"
        bad_bible = get_preset_bible("ikea-asmr").model_copy(deep=True)
        bad_bible.master_stunt_sfx.compliance_notes.append(f"Model used: {banned_model}")
        bad_bundle = ProductionBundle(
            bible=bad_bible,
            storyboard_html_path=str(pipe_dir / "storyboard_preview.html"),
            bundle_json_path=str(pipe_dir / "production_bundle.json"),
        )
        audit = ProductCouncilOrchestrator().audit(bad_bundle)
        has_critical_violation = any(
            f.severity.value == "critical" and "model" in f.category.lower()
            for r in audit.reviews
            for f in r.findings
        )
        assert has_critical_violation is True

    def test_v231_adversarial_regression_assertions_and_edge_cases(self):
        """Explicit regression assertions for adversary findings across stunt physics, attention QA, and HUD."""
        # 1. Haze calculation: late-scene spike not underreported in continuous mode & negative fail-closed
        assert compute_cumulative_haze_mg_m3([0.0, 0.0, 0.0, 6.0], continuous_mode=True) == 6.0
        assert compute_cumulative_haze_mg_m3([-2.0], continuous_mode=False) >= 99.0

        # 2. ABCD scorecard with empty scenes returns 0.0 across all key metrics
        sample_bible = get_preset_bible("ikea-asmr")
        empty_abcd = evaluate_abcd_pillars(sample_bible, [])
        assert empty_abcd.attract_score == 0.0
        assert empty_abcd.brand_score == 0.0
        assert empty_abcd.connect_score == 0.0
        assert empty_abcd.direct_score == 0.0
        assert empty_abcd.composite_abcd_score == 0.0
        assert empty_abcd.first_3s_scroll_stop_pct == 0.0

        # 3. Out-of-9:16-safe-zone focal point fails clearance and pretest
        oob_manifest = compile_attention_saliency_manifest(
            sample_bible,
            domain_profile={"focal_x_norm": 0.05, "focal_y_norm": 0.05},
        )
        assert oob_manifest.all_attention_cleared is False
        assert oob_manifest.pretest_verdict != AttentionPretestVerdictEnum.PRETEST_CLEARED

        # 4. Non-finite attention overrides (NaN) fail closed, never silently pass
        nan_saccade_manifest = compile_attention_saliency_manifest(
            sample_bible,
            domain_profile={"saccade_jump_norm": float("nan")},
        )
        assert nan_saccade_manifest.all_attention_cleared is False

        nan_focal_manifest = compile_attention_saliency_manifest(
            sample_bible,
            domain_profile={"focal_x_norm": float("nan")},
        )
        assert nan_focal_manifest.all_attention_cleared is False

        # 5. Pydantic ValidationError on NaN/Inf floats and scene_number=0
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            SceneStuntSfxSpec(scene_number=0)

        with pytest.raises(ValidationError):
            SceneStuntSfxSpec(scene_number=1, stopping_distance_m=float("nan"))

        with pytest.raises(ValidationError):
            SceneAttentionSaliencySpec(scene_number=0)

        with pytest.raises(ValidationError):
            SceneAttentionSaliencySpec(scene_number=1, hook_3s_score=float("inf"))

        # 6. HTML HUD v2.31 robust synthesis, node check, and SMPTE edge cases
        hud_bible = sample_bible.model_copy(deep=True)
        hud_bible.master_stunt_sfx.project_title = "Project __ATTENTION_JSON__ Title"
        hud_bible.master_attention_saliency.project_title = "Project __ATTENTION_JSON__ Title"
        hud_bible.master_attention_saliency.scene_specs[0].focal_x_norm = 0.0
        hud_bible.master_attention_saliency.scene_specs[0].focal_y_norm = 0.0
        hud_bible.master_attention_saliency.abcd_scorecard.attract_score = 0.0
        hud_bible.master_attention_saliency.abcd_scorecard.composite_abcd_score = 0.0

        raw_dict_payload = [
            {
                "scene_number": "SC01",
                "sync_tolerance_ms": 12.0,
                "stopping_distance_m": 3.5,
                "perimeter_setback_m": 10.0,
            }
        ]
        hud_bundle = build_v231_hud_bundle(hud_bible, scenes_payload=raw_dict_payload)
        assert "__ATTENTION_JSON__" in hud_bundle["js"]
        assert "__ATTENTION_JSON__" in hud_bundle["stunt_sfx_state"]["project_title"]

        if shutil.which("node"):
            script_blocks = re.findall(r"<script(?:\s+[^>]*)?>(.*?)</script>", hud_bundle["scripts_html"], re.DOTALL)
            concatenated_js = ";\n".join(script_blocks)
            proc = subprocess.run(["node", "--input-type=module", "--check"], input=concatenated_js, capture_output=True, text=True)
            if proc.returncode != 0:
                # Fallback to plain script check via stdin
                proc = subprocess.run(["node", "--check"], input=concatenated_js, capture_output=True, text=True)
            assert proc.returncode == 0, f"node --check failed: {proc.stderr}"

        # SMPTE timecode formatting helper edge cases
        assert _seconds_to_smpte(10.0, True) == "00:00:10:00"
        assert _seconds_to_smpte(float("nan"), 24) == "00:00:00:00"

        # 7. OTIO reconcile_cross_department_conflicts repairs rigging strength consistently
        broken_rig_bible = sample_bible.model_copy(deep=True)
        broken_rig_bible.master_stunt_sfx.rigging_loads[0].rated_breaking_strength_kn = 5.0
        broken_rig_bible.master_stunt_sfx.rigging_loads[0].dynamic_load_kg = 200.0
        broken_rig_bible.master_stunt_sfx.rigging_loads[0].arrest_g_factor = 4.0

        repaired_bible = reconcile_cross_department_conflicts(broken_rig_bible)
        repaired_rig = repaired_bible.master_stunt_sfx.rigging_loads[0]
        repaired_wll = compute_rigging_wll_safety_factor(
            repaired_rig.rated_breaking_strength_kn,
            repaired_rig.dynamic_load_kg,
            repaired_rig.arrest_g_factor,
        )
        assert repaired_wll >= 12.0


# ==============================================================================
# v2.32.0: Multi-Layer Storyboard Decomposition (PM-FEAT-063), Post-Production
# CPM Finishing Schedule (PM-FEAT-064) & Cross-Cutting Hardening Tests
# ==============================================================================

import logging
import typing
import xml.etree.ElementTree as ET
from unittest.mock import MagicMock, patch

from omni_director.presets import (
    get_domain_post_schedule_profile,
    get_domain_storyboard_layers_profile,
)
from omni_director.schemas import (
    AlphaMatteModeEnum,
    LayerSplitClearanceEnum,
    MasterPostScheduleCpmManifest,
    MasterStoryboardLayersManifest,
    PostMilestoneStageEnum,
    PostScheduleStatusEnum,
    PostSuiteTypeEnum,
    PostTaskNodeSpec,
    ScenePostFinishingSpec,
    SceneStoryboardLayerSplitSpec,
    StoryboardLayerPlaneSpec,
    StoryboardLayerRoleEnum,
)
from omni_director.tools.archive_vault import _guess_mime_type
from omni_director.tools.html_hud_v212 import compile_v212_hud_bundle
from omni_director.tools.html_hud_v232 import (
    build_v232_hud_bundle,
    compile_v232_hud_bundle,
    synthesize_v232_post_schedule_cpm_state,
    synthesize_v232_storyboard_layers_state,
)
from omni_director.tools.nano_banana import NanoBananaStoryboardEngine
from omni_director.tools.otio_coherence import (
    OTIO_RECONCILED_MASTER_ATTRS,
    OTIO_RECONCILED_SCENE_ATTRS,
    compile_otio_coherence_manifest,
)
from omni_director.tools.post_schedule_cpm import (
    MIN_SAFE_BUFFER_HOURS,
    compile_post_schedule_manifest,
    compute_suite_rush_surcharge_usd,
    export_finishing_suite_bookings_ics,
    export_post_critical_path_csv,
    export_post_production_calendar_md,
    export_post_schedule_bundle,
    export_post_schedule_json,
    format_post_schedule_token,
    solve_cpm_dag,
)
from omni_director.tools.storyboard_layer_split import (
    DEFAULT_IMAGE_MODEL_REF,
    INVALID_PARALLAX_SENTINEL,
    MAX_MODE_B_Z_HANDOFF_DELTA_M,
    MAX_PARALLAX_MODE_A_PCT,
    MAX_PARALLAX_MODE_B_PCT,
    compile_storyboard_layers_manifest,
    compute_alpha_edge_integrity,
    compute_parallax_displacement_pct,
    export_layer_matte_inventory_csv,
    export_layer_split_comp_brief_md,
    export_layered_storyboard_svg,
    export_storyboard_layer_stack_json,
    export_storyboard_layers_bundle,
    format_storyboard_layers_token,
    validate_z_plane_monotonicity,
)


class TestV232StoryboardLayersAndPostCpmFeatures:
    """Comprehensive integration & adversarial test suite for v2.32.0 (PM-FEAT-063, PM-FEAT-064 & Hardening)."""

    # ------------------------------------------------------------------
    # Integration Test 1: 6 Domain Archetypes x Mode A & Mode B Hydration
    # ------------------------------------------------------------------
    def test_v232_six_domain_archetypes_mode_ab_hydration_layers_and_post_cpm(self, tmp_path: Path):
        """Verify PM-FEAT-063 & PM-FEAT-064 hydration across all 6 archetypes x Mode A & Mode B."""
        expected_domains = (
            "automotive_robotics",
            "culinary_asmr",
            "luxury_fashion",
            "kinetic_action",
            "tech_hardware",
            "architectural_sanctuary",
        )
        for dom in expected_domains:
            assert dom in DOMAIN_ARCHETYPES
            layer_prof = get_domain_storyboard_layers_profile(dom)
            post_prof = get_domain_post_schedule_profile(dom)
            assert layer_prof is not None
            assert post_prof is not None

            bible_a = create_bible(
                dom,
                storytelling_mode=StorytellingMode.MODE_A_PARALLEL_CUT,
                project_title=f"v232_mode_a_{dom}",
            )
            bible_b = create_bible(
                dom,
                storytelling_mode=StorytellingMode.MODE_B_CONTINUOUS_CHAIN,
                project_title=f"v232_mode_b_{dom}",
            )

            for mode_code, bible in (("A", bible_a), ("B", bible_b)):
                # --- PM-FEAT-063: Multi-Layer Storyboard Decomposition ---
                lm = bible.master_storyboard_layers
                assert isinstance(lm, MasterStoryboardLayersManifest)
                assert lm.clearance_status == LayerSplitClearanceEnum.LAYERS_LOCKED
                assert lm.all_layers_cleared is True
                assert lm.all_z_planes_monotonic is True
                assert lm.all_anchor_ceilings_ok is True
                assert lm.image_model_ref == "gemini-3-pro-image"
                assert lm.total_layers_count == len(lm.scene_specs) * 5
                assert lm.storyboard_layers_token.startswith("[STORYBOARD_LAYERS:")
                assert "layers_locked" in lm.storyboard_layers_token

                if mode_code == "A":
                    assert lm.max_parallax_shift_pct <= MAX_PARALLAX_MODE_A_PCT
                else:
                    assert lm.max_parallax_shift_pct <= MAX_PARALLAX_MODE_B_PCT

                prev_hero_z = None
                for sc_spec in lm.scene_specs:
                    assert sc_spec.image_model_ref == "gemini-3-pro-image"
                    assert sc_spec.unique_anchor_slots_used <= 3
                    assert sc_spec.z_monotonic_valid is True
                    mono_ok, min_sep = validate_z_plane_monotonicity(sc_spec.layers)
                    assert mono_ok is True
                    assert min_sep >= 0.15
                    hero_plane = next(
                        (p for p in sc_spec.layers if p.role == StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT),
                        None,
                    )
                    assert hero_plane is not None
                    if mode_code == "B" and prev_hero_z is not None:
                        assert abs(hero_plane.z_depth_m - prev_hero_z) <= MAX_MODE_B_Z_HANDOFF_DELTA_M + 1e-6
                    prev_hero_z = hero_plane.z_depth_m

                # --- PM-FEAT-064: Post-Production Critical-Path CPM Schedule ---
                pm = bible.master_post_schedule_cpm
                assert isinstance(pm, MasterPostScheduleCpmManifest)
                assert pm.schedule_status == PostScheduleStatusEnum.ON_SCHEDULE
                assert pm.all_milestones_cleared is True
                assert len(pm.tasks) == 12
                assert len(pm.critical_path_task_ids) > 0
                assert pm.critical_path_count == len(pm.critical_path_task_ids)
                assert pm.air_date_buffer_hours >= MIN_SAFE_BUFFER_HOURS
                assert pm.within_aicp_post_budget is True
                assert pm.post_schedule_token.startswith("[POST_CPM:")
                assert "on_schedule" in pm.post_schedule_token

                task_map = {t.task_id: t for t in pm.tasks}
                for cid in pm.critical_path_task_ids:
                    assert cid in task_map
                    assert task_map[cid].is_critical is True
                    assert task_map[cid].slack_hours == 0.0

            # Mode B vs Mode A comparison: serialized VFX concurrency + 25% HDR color buffer
            tasks_a = {t.task_id: t for t in bible_a.master_post_schedule_cpm.tasks}
            tasks_b = {t.task_id: t for t in bible_b.master_post_schedule_cpm.tasks}
            assert tasks_b["T07_COLOR"].duration_hours == pytest.approx(
                round(tasks_a["T07_COLOR"].duration_hours * 1.25, 2), abs=0.05
            )
            assert tasks_b["T06_VFX"].duration_hours >= tasks_a["T06_VFX"].duration_hours

        # Verify multi-concurrency domain (automotive_robotics) strictly serializes VFX in Mode B
        auto_a = create_bible("automotive_robotics", storytelling_mode=StorytellingMode.MODE_A_PARALLEL_CUT, project_title="auto_a")
        auto_b = create_bible("automotive_robotics", storytelling_mode=StorytellingMode.MODE_B_CONTINUOUS_CHAIN, project_title="auto_b")
        vfx_a = next(t.duration_hours for t in auto_a.master_post_schedule_cpm.tasks if t.task_id == "T06_VFX")
        vfx_b = next(t.duration_hours for t in auto_b.master_post_schedule_cpm.tasks if t.task_id == "T06_VFX")
        assert vfx_b > vfx_a

    # ------------------------------------------------------------------
    # Integration Test 2: Full Pipeline, NLE Export, BagIt, XML, ICS, Telemetry, Doctor & Council
    # ------------------------------------------------------------------
    def test_v232_full_pipeline_nle_bagit_xml_ics_telemetry_doctor_and_council(self, tmp_path: Path):
        """End-to-end DirectorPipeline + NLE export + BagIt routing + XML/ICS + telemetry + doctor + council."""
        from omni_director.tools.nle_export import export_all_nle_artifacts

        out_dir = tmp_path / "v232_full_pipeline"
        pipeline = DirectorPipeline()
        bundle = pipeline.run(preset_name="ikea-asmr", output_dir=out_dir, dry_run=True)
        export_all_nle_artifacts(bundle.bible, out_dir, fps=24, telemetry=pipeline.telemetry)
        pipeline.telemetry.write_json(out_dir / "telemetry.json")
        pipeline.telemetry.write_manifest(out_dir)

        # 1. Verify all 8 new v2.32.0 artifacts exist on disk and are non-empty
        v232_artifacts = [
            "storyboard_layer_stack.json",
            "layer_matte_inventory.csv",
            "storyboard_layered_plate.svg",
            "layer_split_comp_brief.md",
            "post_schedule_manifest.json",
            "post_critical_path_gantt.csv",
            "finishing_suite_bookings.ics",
            "post_production_calendar.md",
        ]
        for fname in v232_artifacts:
            fpath = out_dir / fname
            assert fpath.is_file(), f"Missing v2.32 artifact: {fname}"
            assert fpath.stat().st_size > 0, f"Empty v2.32 artifact: {fname}"

        # 2. Verify SHA-256 bundle checksums
        valid_ck, mismatches = verify_bundle_checksums(out_dir)
        assert valid_ck is True, f"Bundle checksum mismatches: {mismatches}"
        assert mismatches == []

        # 3. Verify RFC 8493 BagIt department routing & .ics MIME type
        expected_dept_map = {
            "storyboard_layer_stack.json": VaultDepartmentEnum.COLOR_VFX_HDR,
            "layer_matte_inventory.csv": VaultDepartmentEnum.COLOR_VFX_HDR,
            "storyboard_layered_plate.svg": VaultDepartmentEnum.COLOR_VFX_HDR,
            "layer_split_comp_brief.md": VaultDepartmentEnum.COLOR_VFX_HDR,
            "post_schedule_manifest.json": VaultDepartmentEnum.EDITORIAL_TIMELINES,
            "post_critical_path_gantt.csv": VaultDepartmentEnum.EDITORIAL_TIMELINES,
            "finishing_suite_bookings.ics": VaultDepartmentEnum.EDITORIAL_TIMELINES,
            "post_production_calendar.md": VaultDepartmentEnum.MASTERING_IMF_PITCH,
        }
        for fname, expected_dept in expected_dept_map.items():
            assert EXACT_ARTIFACT_DEPARTMENT_MAP[fname] == expected_dept
            assert classify_artifact_department(fname) == expected_dept
        assert _guess_mime_type("finishing_suite_bookings.ics") == "text/calendar"

        # 4. XML parsing of storyboard_layered_plate.svg
        svg_text = (out_dir / "storyboard_layered_plate.svg").read_text(encoding="utf-8")
        svg_root = ET.fromstring(svg_text)
        assert svg_root.tag.endswith("svg")
        svg_groups = [el for el in svg_root.iter() if el.tag.endswith("g") and el.attrib.get("id")]
        assert len(svg_groups) >= 5

        # 5. RFC 5545 validation of finishing_suite_bookings.ics
        ics_bytes = (out_dir / "finishing_suite_bookings.ics").read_bytes()
        assert b"\r\n" in ics_bytes
        ics_text = ics_bytes.decode("utf-8")
        ics_lines = ics_text.split("\r\n")
        assert ics_lines[0] == "BEGIN:VCALENDAR"
        assert "VERSION:2.0" in ics_lines
        assert "END:VCALENDAR" in ics_lines
        assert ics_lines.count("BEGIN:VEVENT") == 12
        assert ics_lines.count("END:VEVENT") == 12

        # 6. Telemetry zero-leak SAFE_KEYS (226), KNOWN_PRODUCTION_ARTIFACTS (250), EXACT_ARTIFACT_DEPARTMENT_MAP (250)
        assert len(SAFE_KEYS) == 226
        assert len(KNOWN_PRODUCTION_ARTIFACTS) == 250
        assert len(EXACT_ARTIFACT_DEPARTMENT_MAP) == 250

        tel_data = json.loads((out_dir / "telemetry.json").read_text(encoding="utf-8"))
        meta = tel_data.get("metadata", {})
        v232_safe_keys = (
            "storyboard_layers_token",
            "storyboard_layers_count",
            "storyboard_min_alpha_integrity",
            "storyboard_max_parallax_pct",
            "storyboard_z_order_valid",
            "storyboard_layers_cleared",
            "post_schedule_token",
            "post_makespan_hours",
            "post_critical_path_tasks",
            "post_air_date_buffer_hours",
            "post_rush_overtime_usd",
            "post_schedule_cleared",
        )
        for sk in v232_safe_keys:
            assert sk in SAFE_KEYS, f"{sk} missing from SAFE_KEYS"
            assert sk in meta, f"{sk} missing from telemetry.json metadata"
            assert meta[sk] is not None
            assert "[REDACTED]" not in str(meta[sk])
        assert meta.get("nle_export_exported_count", 0) > 0
        assert meta.get("nle_export_skipped_count") == 0

        # 7. Doctor PASS including artifact_telemetry_parity (with CLI spec check) & version_metadata_parity (16 sources)
        doc_report = run_doctor()
        assert doc_report.passed is True
        parity_chk = next((c for c in doc_report.checks if c.name == "artifact_telemetry_parity"), None)
        assert parity_chk is not None
        assert parity_chk.status == CheckStatus.PASS
        assert parity_chk.details.get("known_artifacts") == 250
        assert parity_chk.details.get("exact_vault_entries") == 250
        assert parity_chk.details.get("safe_keys_count") == 226
        assert int(parity_chk.details.get("cli_spec_artifacts_count", 0)) > 0

        ver_chk = next((c for c in doc_report.checks if c.name == "version_metadata_parity"), None)
        assert ver_chk is not None
        assert ver_chk.status == CheckStatus.PASS
        assert len(ver_chk.details) >= 16
        assert "html_hud_v232_runtime" in ver_chk.details

        # 8. ProductManagerAgent (66 proposals including PM-FEAT-063..066)
        pm_proposals = ProductManagerAgent().inspect_product()
        assert len(pm_proposals) == 66
        pm_by_id = {p.feature_id: p for p in pm_proposals}
        assert "PM-FEAT-063" in pm_by_id and pm_by_id["PM-FEAT-063"].status == "implemented"
        assert "PM-FEAT-064" in pm_by_id and pm_by_id["PM-FEAT-064"].status == "implemented"

        # 9. ProductCouncilOrchestrator audit >= 90.0 with 0 critical findings
        audit_report = ProductCouncilOrchestrator().audit(bundle)
        assert audit_report.overall_score >= 90.0
        assert audit_report.critical_findings_count == 0
        assert audit_report.passed is True

    # ------------------------------------------------------------------
    # Integration Test 3: CLI Standalone Flags, --format all & --export-nle
    # ------------------------------------------------------------------
    def test_v232_cli_export_standalone_flags_format_all_and_export_nle(self, tmp_path: Path):
        """Verify CLI standalone flags without --format, --format all, and omni --export-nle telemetry."""
        standalone_cases = [
            (
                "--storyboard-layers",
                {
                    "storyboard_layer_stack.json",
                    "layer_matte_inventory.csv",
                    "storyboard_layered_plate.svg",
                    "layer_split_comp_brief.md",
                },
            ),
            ("--layer-stack-json", {"storyboard_layer_stack.json"}),
            ("--layer-matte-csv", {"layer_matte_inventory.csv"}),
            ("--layered-plate-svg", {"storyboard_layered_plate.svg"}),
            ("--layer-brief-md", {"layer_split_comp_brief.md"}),
            (
                "--post-schedule",
                {
                    "post_schedule_manifest.json",
                    "post_critical_path_gantt.csv",
                    "finishing_suite_bookings.ics",
                    "post_production_calendar.md",
                },
            ),
            ("--post-cpm-json", {"post_schedule_manifest.json"}),
            ("--post-gantt-csv", {"post_critical_path_gantt.csv"}),
            ("--suite-bookings-ics", {"finishing_suite_bookings.ics"}),
            ("--post-calendar-md", {"post_production_calendar.md"}),
        ]

        for idx, (flag, expected_files) in enumerate(standalone_cases):
            clean_dir = tmp_path / f"standalone_{idx}_{flag.lstrip('-')}"
            exit_code = cli_main(["export", "--preset", "ikea-asmr", flag, "-o", str(clean_dir)])
            assert exit_code == 0, f"CLI export failed for standalone flag {flag}"
            actual_files = {p.name for p in clean_dir.iterdir() if p.is_file()}
            assert actual_files == expected_files, (
                f"Standalone flag {flag} wrote unexpected files: {actual_files} != {expected_files}"
            )

        # --format all writes full artifact suite including all 8 v2.32 artifacts
        all_dir = tmp_path / "cli_format_all"
        exit_all = cli_main(["export", "--preset", "ikea-asmr", "--format", "all", "-o", str(all_dir)])
        assert exit_all == 0
        for fname in (
            "storyboard_layer_stack.json",
            "layer_matte_inventory.csv",
            "storyboard_layered_plate.svg",
            "layer_split_comp_brief.md",
            "post_schedule_manifest.json",
            "post_critical_path_gantt.csv",
            "finishing_suite_bookings.ics",
            "post_production_calendar.md",
        ):
            assert (all_dir / fname).is_file(), f"--format all missing {fname}"

        # Top-level omni --export-nle populates nle_export_exported_count > 0 & nle_export_skipped_count == 0
        nle_dir = tmp_path / "cli_export_nle"
        exit_nle = cli_main(["--preset", "ikea-asmr", "--dry-run", "--export-nle", "-o", str(nle_dir)])
        assert exit_nle == 0
        tel_path = nle_dir / "telemetry.json"
        assert tel_path.is_file()
        tel_meta = json.loads(tel_path.read_text(encoding="utf-8")).get("metadata", {})
        assert int(tel_meta.get("nle_export_exported_count", 0)) > 0
        assert int(tel_meta.get("nle_export_skipped_count", -1)) == 0

    # ------------------------------------------------------------------
    # Integration Test 4: HTML/JS HUD Compilation, Hotkeys, Fallback & Type Hints
    # ------------------------------------------------------------------
    def test_v232_html_hud_compilation_hotkeys_js_syntax_none_fallback_and_type_hints(self, tmp_path: Path):
        """Verify v2.32 HUD DOM/hotkeys/JS syntax, None-manifest fallback, and compile_v212_hud_bundle type hints."""
        ikea = get_preset_bible("ikea-asmr")
        bundle = ProductionBundle(
            bible=ikea,
            storyboard_html_path=str(tmp_path / "storyboard_preview.html"),
            bundle_json_path=str(tmp_path / "production_bundle.json"),
        )
        compiled_path = compile_storyboard_html(bundle, tmp_path)
        html_txt = compiled_path.read_text(encoding="utf-8")

        required_markers = [
            'id="modal-storyboard-layers"',
            'id="btn-storyboard-layers-animatic"',
            'id="storyboard-layers-parallax-svg"',
            "'storyboardlayers'",
            'id="modal-post-schedule-cpm"',
            'id="btn-post-schedule-cpm-animatic"',
            'id="post-schedule-cpm-svg"',
            "'postschedulecpm'",
            "initV231HUDs",
            "initV232HUDs",
            "isAnySecondaryHudOpen",
        ]
        for marker in required_markers:
            assert marker in html_txt, f"Missing required v2.32 HTML/JS marker: {marker}"

        assert '"F3"' in html_txt or "'F3'" in html_txt
        assert '"F10"' in html_txt or "'F10'" in html_txt
        assert 'aria-labelledby="modal-storyboard-layers-title"' in html_txt
        assert 'aria-labelledby="modal-post-schedule-cpm-title"' in html_txt

        # Zero blocking alert(), confirm(), prompt()
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html_txt)

        # node --check 0 JS syntax errors
        if shutil.which("node"):
            script_blocks = re.findall(r"<script(?:\s+[^>]*)?>(.*?)</script>", html_txt, re.DOTALL)
            assert script_blocks, "Expected inline script blocks in compiled storyboard HTML"
            for i, script_content in enumerate(script_blocks):
                test_js = tmp_path / f"v232_script_{i}.js"
                test_js.write_text(f"(function(){{\n{script_content}\n}})();", encoding="utf-8")
                proc = subprocess.run(["node", "--check", str(test_js)], capture_output=True, text=True)
                assert proc.returncode == 0, f"node --check failed on script block {i}: {proc.stderr}"

        # None-manifest graceful fallback
        none_bible = ikea.model_copy(deep=True)
        none_bible.master_storyboard_layers = None
        none_bible.master_post_schedule_cpm = None
        for sc in none_bible.scenes:
            sc.storyboard_layers_spec = None
            sc.post_finishing_spec = None

        fallback_bundle = compile_v232_hud_bundle(none_bible)
        assert fallback_bundle["storyboard_layers_state"]["total_layers_count"] > 0
        assert len(fallback_bundle["post_schedule_cpm_state"]["tasks"]) == 12
        fallback_dir = tmp_path / "none_fallback"
        fallback_dir.mkdir(parents=True, exist_ok=True)
        fb_prod = ProductionBundle(
            bible=none_bible,
            storyboard_html_path=str(fallback_dir / "storyboard_preview.html"),
            bundle_json_path=str(fallback_dir / "production_bundle.json"),
        )
        fb_html_path = compile_storyboard_html(fb_prod, fallback_dir)
        assert 'id="modal-storyboard-layers"' in fb_html_path.read_text(encoding="utf-8")
        assert 'id="modal-post-schedule-cpm"' in fb_html_path.read_text(encoding="utf-8")

        # Cross-cutting fix: typing.get_type_hints(compile_v212_hud_bundle) resolves cleanly
        hints = typing.get_type_hints(compile_v212_hud_bundle)
        assert "bible" in hints and "return" in hints

    # ------------------------------------------------------------------
    # Integration Test 5: OTIO CHK-22, CHK-23 & auto_reconcile In-Place Sync
    # ------------------------------------------------------------------
    def test_v232_otio_chk22_chk23_and_auto_reconcile_in_place_sync(self):
        """Verify OTIO CHK-22/CHK-23 pass and compile_otio_coherence_manifest(auto_reconcile=True) syncs bible in place."""
        ikea = get_preset_bible("ikea-asmr")
        checks = evaluate_cross_department_coherence(ikea)
        assert len(checks) == 25
        chk_map = {c.check_id: c for c in checks}
        assert "CHK-22-STORYBOARD-LAYERS-VFX-PACKSHOT" in chk_map
        assert "CHK-23-POST-CPM-FINISHING-AIRDATE" in chk_map
        assert chk_map["CHK-22-STORYBOARD-LAYERS-VFX-PACKSHOT"].status == CoherenceCheckStatusEnum.PASS
        assert chk_map["CHK-23-POST-CPM-FINISHING-AIRDATE"].status == CoherenceCheckStatusEnum.PASS

        # Declarative sync tuple includes all 5 audited master/scene attributes (cross-cutting fix #3)
        for required_master_attr in (
            "master_temporal_identity",
            "master_crew_payroll_comms",
            "master_safety_risk",
            "master_storyboard_layers",
            "master_post_schedule_cpm",
        ):
            assert required_master_attr in OTIO_RECONCILED_MASTER_ATTRS
        for required_scene_attr in (
            "temporal_identity_spec",
            "crew_comms_spec",
            "safety_risk",
            "storyboard_layers_spec",
            "post_finishing_spec",
        ):
            assert required_scene_attr in OTIO_RECONCILED_SCENE_ATTRS

        # Inject conflicts and verify compile_otio_coherence_manifest(auto_reconcile=True) syncs in place onto caller's bible
        mut_bible = ikea.model_copy(deep=True)
        before_ids = {
            "master_temporal_identity": id(mut_bible.master_temporal_identity),
            "master_crew_payroll_comms": id(mut_bible.master_crew_payroll_comms),
            "master_safety_risk": id(mut_bible.master_safety_risk),
            "master_storyboard_layers": id(mut_bible.master_storyboard_layers),
            "master_post_schedule_cpm": id(mut_bible.master_post_schedule_cpm),
        }
        mut_bible.master_storyboard_layers.all_layers_cleared = False
        mut_bible.master_storyboard_layers.clearance_status = LayerSplitClearanceEnum.HOLD_Z_OR_MATTE_VIOLATION
        mut_bible.master_post_schedule_cpm.all_milestones_cleared = False
        mut_bible.master_post_schedule_cpm.schedule_status = PostScheduleStatusEnum.AIR_DATE_SLIP_HOLD
        mut_bible.master_post_schedule_cpm.air_date_buffer_hours = -14.0

        manifest = compile_otio_coherence_manifest(mut_bible, auto_reconcile=True)
        reconciled_map = {c.check_id: c for c in manifest.coherence_checks}
        assert reconciled_map["CHK-22-STORYBOARD-LAYERS-VFX-PACKSHOT"].status == CoherenceCheckStatusEnum.PASS
        assert reconciled_map["CHK-23-POST-CPM-FINISHING-AIRDATE"].status == CoherenceCheckStatusEnum.PASS

        # Verify caller's bible was updated in-place across all 5 attributes
        for attr_name, old_id in before_ids.items():
            assert id(getattr(mut_bible, attr_name)) != old_id, (
                f"compile_otio_coherence_manifest(auto_reconcile=True) did not sync {attr_name} back onto caller bible"
            )
        assert mut_bible.master_storyboard_layers.all_layers_cleared is True
        assert mut_bible.master_storyboard_layers.clearance_status == LayerSplitClearanceEnum.LAYERS_LOCKED
        assert mut_bible.master_post_schedule_cpm.all_milestones_cleared is True
        assert mut_bible.master_post_schedule_cpm.schedule_status == PostScheduleStatusEnum.ON_SCHEDULE
        assert mut_bible.master_post_schedule_cpm.air_date_buffer_hours >= MIN_SAFE_BUFFER_HOURS

    # ------------------------------------------------------------------
    # Adversarial Test 1: Pydantic Boundaries, Denominator Guards & Model/Anchor Ceiling
    # ------------------------------------------------------------------
    def test_v232_adversarial_pydantic_boundaries_denominators_and_model_ceiling(self):
        """Adversarial validation: zero/negative/NaN/Inf/bool rejections, denominator guards & anchor/model ceiling."""
        base_plane_kwargs = dict(
            layer_id="SC01-L01-HERO",
            scene_number=1,
            role=StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT,
            z_depth_m=3.0,
            parallax_factor=1.0,
            alpha_mode=AlphaMatteModeEnum.STRAIGHT_UNPREMULTIPLIED,
            svg_group_id="layer-sc01-01-hero",
        )

        # StoryboardLayerPlaneSpec boundary & non-finite rejections
        with pytest.raises(ValidationError):
            StoryboardLayerPlaneSpec(**{**base_plane_kwargs, "scene_number": 0})
        with pytest.raises(ValidationError):
            StoryboardLayerPlaneSpec(**{**base_plane_kwargs, "z_depth_m": 0.05})
        with pytest.raises(ValidationError):
            StoryboardLayerPlaneSpec(**{**base_plane_kwargs, "z_depth_m": -1.0})
        with pytest.raises(ValidationError):
            StoryboardLayerPlaneSpec(**{**base_plane_kwargs, "z_depth_m": float("nan")})
        with pytest.raises(ValidationError):
            StoryboardLayerPlaneSpec(**{**base_plane_kwargs, "parallax_factor": float("inf")})
        with pytest.raises(ValidationError):
            StoryboardLayerPlaneSpec(**{**base_plane_kwargs, "halo_bleed_pct": -0.5})
        with pytest.raises(ValidationError):
            StoryboardLayerPlaneSpec(**{**base_plane_kwargs, "alpha_edge_integrity_score": 105.0})
        with pytest.raises(ValidationError):
            StoryboardLayerPlaneSpec(**{**base_plane_kwargs, "editable_vector_nodes": 0})

        # Anchor reference ceiling bypass probe: reject <image_4> and unique_anchor_slots_used=4
        with pytest.raises(ValidationError):
            StoryboardLayerPlaneSpec(**{**base_plane_kwargs, "anchor_slot_ref": "<image_4>"})
        with pytest.raises(ValidationError):
            SceneStoryboardLayerSplitSpec(scene_number=1, scene_title="Test", unique_anchor_slots_used=4)

        # Model Matrix bypass probes: reject unapproved/empty image_model_ref
        for bad_model in ("gemini-nano-banana-3", "gpt-4o", "", "   "):
            with pytest.raises(ValidationError):
                SceneStoryboardLayerSplitSpec(
                    scene_number=1,
                    scene_title="Bad Model Test",
                    image_model_ref=bad_model,
                )
            with pytest.raises(ValidationError):
                MasterStoryboardLayersManifest(
                    project_title="Bad Model Manifest",
                    image_model_ref=bad_model,
                )

        # SceneStoryboardLayerSplitSpec boundary & NaN/Inf rejections
        with pytest.raises(ValidationError):
            SceneStoryboardLayerSplitSpec(scene_number=0, scene_title="Zero Scene")
        with pytest.raises(ValidationError):
            SceneStoryboardLayerSplitSpec(
                scene_number=1,
                scene_title="NaN Parallax",
                max_parallax_shift_pct=float("nan"),
            )

        # PostTaskNodeSpec & MasterPostScheduleCpmManifest boundary & NaN/Inf rejections
        base_task_kwargs = dict(
            task_id="T01",
            stage=PostMilestoneStageEnum.INGEST_DAILIES,
            title="Ingest",
            suite_type=PostSuiteTypeEnum.OFFLINE_EDIT_BAY,
            owner_role="AE",
            duration_hours=4.0,
        )
        for bad_dur in (0.0, -4.0, float("nan"), float("inf"), float("-inf")):
            with pytest.raises(ValidationError):
                PostTaskNodeSpec(**{**base_task_kwargs, "duration_hours": bad_dur})
        with pytest.raises(ValidationError):
            PostTaskNodeSpec(**{**base_task_kwargs, "rush_multiplier": 0.5})
        with pytest.raises(ValidationError):
            PostTaskNodeSpec(**{**base_task_kwargs, "slack_hours": -1.0})

        for bad_win in (0.0, -24.0, float("nan"), float("inf")):
            with pytest.raises(ValidationError):
                MasterPostScheduleCpmManifest(
                    project_title="Bad Window",
                    shoot_wrap_iso="2026-06-01T18:00:00Z",
                    target_air_date_iso="2026-06-08T18:00:00Z",
                    target_window_hours=bad_win,
                )
        with pytest.raises(ValidationError):
            MasterPostScheduleCpmManifest(
                project_title="NaN Buffer",
                shoot_wrap_iso="2026-06-01T18:00:00Z",
                target_air_date_iso="2026-06-08T18:00:00Z",
                target_window_hours=120.0,
                air_date_buffer_hours=float("nan"),
            )

        # Zero / negative / NaN / Inf / bool denominator guards on compute_parallax_displacement_pct
        for bad_val in (0.0, -2.0, float("nan"), float("inf"), float("-inf"), True, False):
            assert compute_parallax_displacement_pct(0.5, 35.0, 36.0, bad_val, 8.0) == INVALID_PARALLAX_SENTINEL
            assert compute_parallax_displacement_pct(0.5, 35.0, bad_val, 4.0, 8.0) == INVALID_PARALLAX_SENTINEL
            assert compute_parallax_displacement_pct(0.5, 35.0, 36.0, 4.0, bad_val) == INVALID_PARALLAX_SENTINEL
            assert compute_parallax_displacement_pct(0.5, bad_val, 36.0, 4.0, 8.0) == INVALID_PARALLAX_SENTINEL
        assert compute_parallax_displacement_pct(-0.5, 35.0, 36.0, 4.0, 8.0) == INVALID_PARALLAX_SENTINEL
        assert compute_parallax_displacement_pct(True, 35.0, 36.0, 4.0, 8.0) == INVALID_PARALLAX_SENTINEL

        # Zero / negative / NaN / Inf / bool guards on compute_alpha_edge_integrity
        for bad_val in (-1.0, float("nan"), float("inf"), float("-inf"), True, False):
            assert compute_alpha_edge_integrity(bad_val, 1.0, 6.0) == 0.0
            assert compute_alpha_edge_integrity(0.5, bad_val, 6.0) == 0.0
            assert compute_alpha_edge_integrity(0.5, 1.0, bad_val) == 0.0
        assert compute_alpha_edge_integrity(0.5, 1.0, 0.0) == 0.0

    # ------------------------------------------------------------------
    # Adversarial Test 2: Cyclic CPM DAG, Self-Loops, Dangling Predecessors & Bad Durations
    # ------------------------------------------------------------------
    def test_v232_adversarial_cpm_dag_cycles_self_loops_dangling_and_bad_durations(self):
        """Adversarial CPM solver tests: cycles, self-loops, dangling predecessors, duplicates & invalid durations."""
        # 2-node cycle A -> B -> A
        with pytest.raises(ValueError, match="(?i)cyclic"):
            solve_cpm_dag([
                {"task_id": "A", "duration_hours": 4.0, "predecessor_ids": ["B"]},
                {"task_id": "B", "duration_hours": 6.0, "predecessor_ids": ["A"]},
            ])

        # 3-node cycle A -> B -> C -> A
        with pytest.raises(ValueError, match="(?i)cyclic"):
            solve_cpm_dag([
                {"task_id": "A", "duration_hours": 2.0, "predecessor_ids": ["C"]},
                {"task_id": "B", "duration_hours": 3.0, "predecessor_ids": ["A"]},
                {"task_id": "C", "duration_hours": 4.0, "predecessor_ids": ["B"]},
            ])

        # Self-loop A -> A
        with pytest.raises(ValueError, match="(?i)cyclic"):
            solve_cpm_dag([
                {"task_id": "A", "duration_hours": 5.0, "predecessor_ids": ["A"]},
            ])

        # Dangling predecessor ID
        with pytest.raises(ValueError, match="(?i)unknown predecessor"):
            solve_cpm_dag([
                {"task_id": "T01", "duration_hours": 4.0, "predecessor_ids": ["MISSING_NODE"]},
            ])

        # Duplicate task ID
        with pytest.raises(ValueError, match="(?i)duplicate"):
            solve_cpm_dag([
                {"task_id": "DUP", "duration_hours": 4.0, "predecessor_ids": []},
                {"task_id": "DUP", "duration_hours": 5.0, "predecessor_ids": []},
            ])

        # Zero / negative / NaN / Inf / bool duration
        for bad_dur in (0.0, -3.5, float("nan"), float("inf"), True):
            with pytest.raises(ValueError, match="(?i)duration"):
                solve_cpm_dag([
                    {"task_id": "T_BAD", "duration_hours": bad_dur, "predecessor_ids": []},
                ])

        # Invalid target_window_hours
        for bad_tw in (0.0, -10.0, float("nan"), float("inf")):
            with pytest.raises(ValueError, match="(?i)target_window_hours"):
                solve_cpm_dag(
                    [{"task_id": "T01", "duration_hours": 4.0, "predecessor_ids": []}],
                    target_window_hours=bad_tw,
                )

    # ------------------------------------------------------------------
    # Adversarial Test 3: Z-Plane Inversion, Halo Violation, Air-Date Slip, OTIO & Council Penalties
    # ------------------------------------------------------------------
    def test_v232_adversarial_z_inversion_halo_air_date_slip_otio_and_council_penalties(self):
        """Adversarial failure paths: Z-inversion, 9.5% halo, negative air-date buffer -> HOLD, OTIO CONFLICT, Council penalty."""
        ikea = get_preset_bible("ikea-asmr").model_copy(deep=True)

        # 1. Z-plane inversion (swap sky_backdrop closer than foreground) + excessive halo (9.5%)
        bad_layers = compile_storyboard_layers_manifest(
            ikea,
            domain_profile={
                "base_halo_pct": 9.5,
                "z_planes": {
                    StoryboardLayerRoleEnum.SKY_BACKDROP: (0.8, 0.15),
                    StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: (4.5, 0.50),
                    StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: (2.2, 1.00),
                    StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: (1.35, 1.20),
                    StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: (12.0, 1.45),
                },
            },
        )
        assert bad_layers.clearance_status == LayerSplitClearanceEnum.HOLD_Z_OR_MATTE_VIOLATION
        assert bad_layers.all_layers_cleared is False
        assert bad_layers.all_z_planes_monotonic is False
        assert bad_layers.max_halo_bleed_pct >= 9.0

        # 2. Negative air-date buffer (tight 40h window vs ~70h makespan)
        bad_post = compile_post_schedule_manifest(
            ikea,
            domain_profile={"target_window_hours": 40.0},
        )
        assert bad_post.schedule_status == PostScheduleStatusEnum.AIR_DATE_SLIP_HOLD
        assert bad_post.all_milestones_cleared is False
        assert bad_post.air_date_buffer_hours < 0.0

        # 3. OTIO CHK-22 & CHK-23 detect CONFLICT
        ikea.master_storyboard_layers = bad_layers
        ikea.master_post_schedule_cpm = bad_post
        chk_before = {c.check_id: c for c in evaluate_cross_department_coherence(ikea)}
        assert chk_before["CHK-22-STORYBOARD-LAYERS-VFX-PACKSHOT"].status == CoherenceCheckStatusEnum.CONFLICT
        assert chk_before["CHK-23-POST-CPM-FINISHING-AIRDATE"].status == CoherenceCheckStatusEnum.CONFLICT

        # 4. ProductCouncilOrchestrator penalizes violations with non-INFO findings
        bad_bundle = ProductionBundle(
            bible=ikea,
            storyboard_html_path="artifacts/storyboard_preview.html",
            bundle_json_path="artifacts/production_bundle.json",
        )
        bad_report = ProductCouncilOrchestrator().audit(bad_bundle)
        assert bad_report.overall_score < 100.0
        v232_findings = [
            f
            for r in bad_report.reviews
            for f in r.findings
            if any(
                kw in f.category.lower() or kw in f.message.lower()
                for kw in ("layer", "parallax", "halo", "post_schedule", "post_cpm", "air-date", "air_date", "cpm")
            )
            and f.severity in (CouncilFindingSeverity.HIGH, CouncilFindingSeverity.CRITICAL, CouncilFindingSeverity.WARNING)
        ]
        assert v232_findings, "Expected HIGH/CRITICAL/WARNING Council findings for layer/post-CPM violations"

        # 5. AuditResult non-compliance flags for v2.32 trigger Council score deduction
        fail_audits = [
            AuditResult(
                scene_index=1,
                score=72.0,
                passed=False,
                storyboard_layers_compliant=False,
                post_schedule_compliant=False,
                violations=["Missing [STORYBOARD_LAYERS:] and [POST_CPM:] tokens"],
            )
        ]
        audit_fail_bundle = ProductionBundle(
            bible=get_preset_bible("ikea-asmr").model_copy(deep=True),
            storyboard_html_path="artifacts/storyboard_preview.html",
            bundle_json_path="artifacts/production_bundle.json",
            audit_reports=fail_audits,
        )
        audit_fail_report = ProductCouncilOrchestrator().audit(audit_fail_bundle)
        assert audit_fail_report.overall_score < 100.0

        # 6. reconcile_cross_department_conflicts heals both CHK-22 & CHK-23 back to PASS
        healed_bible = reconcile_cross_department_conflicts(ikea)
        chk_after = {c.check_id: c for c in evaluate_cross_department_coherence(healed_bible)}
        assert chk_after["CHK-22-STORYBOARD-LAYERS-VFX-PACKSHOT"].status == CoherenceCheckStatusEnum.PASS
        assert chk_after["CHK-23-POST-CPM-FINISHING-AIRDATE"].status == CoherenceCheckStatusEnum.PASS
        assert healed_bible.master_storyboard_layers.clearance_status == LayerSplitClearanceEnum.LAYERS_LOCKED
        assert healed_bible.master_post_schedule_cpm.schedule_status == PostScheduleStatusEnum.ON_SCHEDULE

    # ------------------------------------------------------------------
    # Adversarial Test 4: Security, SVG XSS, Secret Redaction, CSV/ICS/Script Injection & Prompt Stripping
    # ------------------------------------------------------------------
    def test_v232_adversarial_security_svg_xss_redaction_csv_ics_script_and_prompt_strip(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ):
        """Adversarial security probes: SVG hex sanitization, secret redaction, CSV/ICS/script injection & prompt stripping."""
        ikea = get_preset_bible("ikea-asmr").model_copy(deep=True)

        # 1. Malicious color_palette in NanoBananaStoryboardEngine (all 3 renderers) & storyboard_layer_split SVG
        malicious_palette = [
            '#fff" onload="alert(1)',
            "javascript:alert(1)",
            'red"><script>alert(2)</script>',
        ]
        ikea.color_palette = malicious_palette

        engine = NanoBananaStoryboardEngine()
        char_spec = ikea.characters[0] if ikea.characters else CharacterTurnaroundSpec(
            name="Hero",
            silhouette="Hero silhouette",
            wardrobe_polarity="Dark charcoal",
            movement_signature="Smooth glide",
        )
        svg_char = engine.render_character_turnaround_svg(char_spec, ikea)
        svg_env = engine.render_environment_plate_svg(ikea.environment, ikea)
        svg_kf = engine.render_scene_keyframe_svg(ikea.scenes[0], ikea)

        layered_svg_path = export_layered_storyboard_svg(
            ikea, ikea.master_storyboard_layers, tmp_path / "xss_layered_plate.svg"
        )
        svg_layered = layered_svg_path.read_text(encoding="utf-8")

        for label, svg_doc in (
            ("character_turnaround", svg_char),
            ("environment_plate", svg_env),
            ("scene_keyframe", svg_kf),
            ("layered_plate", svg_layered),
        ):
            assert "onload=" not in svg_doc.lower(), f"XSS onload leaked in {label} SVG"
            assert "javascript:" not in svg_doc.lower(), f"javascript: URI leaked in {label} SVG"
            assert "<script" not in svg_doc.lower(), f"<script tag leaked in {label} SVG"
            parsed = ET.fromstring(svg_doc)
            assert parsed.tag.endswith("svg"), f"Malformed XML in {label} SVG"

        # 2. Live Nano Banana fallback exception secret redaction
        fake_secret = "AIzaSyFakeTestSecret1234567890"
        live_cfg = DirectorConfig(dry_run=False, api_key=fake_secret)
        live_engine = NanoBananaStoryboardEngine(config=live_cfg)
        mock_genai = MagicMock()
        mock_genai.Client.side_effect = RuntimeError(f"Upstream auth failure using key={fake_secret}")

        with caplog.at_level(logging.WARNING, logger="omni_director.tools.nano_banana"):
            with patch.dict("sys.modules", {"google": MagicMock(genai=mock_genai), "google.genai": mock_genai}):
                fallback_svg = live_engine._generate_live_or_svg(
                    prompt="Test live render fallback",
                    svg_fallback="<svg xmlns='http://www.w3.org/2000/svg'/>",
                    out_prefix=tmp_path / "live_fallback_plate",
                )
        assert fallback_svg.suffix == ".svg" and fallback_svg.is_file()
        combined_logs = "\n".join(rec.getMessage() for rec in caplog.records)
        assert "[REDACTED]" in combined_logs
        assert fake_secret not in combined_logs

        # 3. Leading-whitespace CSV formula injection in layer_matte_inventory.csv & post_critical_path_gantt.csv
        csv_bible = get_preset_bible("ikea-asmr").model_copy(deep=True)
        csv_bible.master_storyboard_layers.scene_specs[0].layers[0].layer_id = "  =CMD|' /C calc'!A0"
        csv_bible.master_storyboard_layers.scene_specs[0].layers[1].svg_group_id = "\t+SUM(1,2)"
        csv_bible.master_storyboard_layers.scene_specs[0].layers[2].blend_mode = " -1+2"
        csv_bible.master_storyboard_layers.scene_specs[0].notes = " @HYPERLINK()"

        csv_bible.master_post_schedule_cpm.tasks[0].title = "  =CMD|' /C calc'!A0"
        csv_bible.master_post_schedule_cpm.tasks[1].owner_role = "\t+SUM(1,2)"
        csv_bible.master_post_schedule_cpm.tasks[2].linked_subsystem = " -1+2"
        csv_bible.master_post_schedule_cpm.tasks[3].title = " @HYPERLINK()"

        layer_csv_path = export_layer_matte_inventory_csv(csv_bible, tmp_path / "layer_matte_inventory.csv")
        post_csv_path = export_post_critical_path_csv(csv_bible, tmp_path / "post_critical_path_gantt.csv")

        for csv_path in (layer_csv_path, post_csv_path):
            with csv_path.open("r", newline="", encoding="utf-8") as fh:
                rows = list(csv.reader(fh))
            found_markers = 0
            for row in rows[1:]:
                for cell in row:
                    stripped = cell.lstrip(" \t\r")
                    assert not stripped.startswith(("=CMD", "+SUM", "@HYPERLINK")), (
                        f"Unescaped formula injection in {csv_path.name}: {cell!r}"
                    )
                    if any(tok in cell for tok in ("CMD", "SUM(1,2)", "-1+2", "HYPERLINK")):
                        found_markers += 1
                        assert cell.startswith("'"), (
                            f"Formula payload not neutralized with leading quote in {csv_path.name}: {cell!r}"
                        )
            assert found_markers >= 3, f"Expected injected payloads in {csv_path.name}, found {found_markers}"

        # 4. RFC 5545 .ics CRLF injection in project_title -> exact 12 VEVENTs, no forged BEGIN:VEVENT line
        ics_bible = get_preset_bible("ikea-asmr").model_copy(deep=True)
        ics_bible.project_title = "Spot\r\nBEGIN:VEVENT\r\nSUMMARY:FORGED"
        ics_bible.master_post_schedule_cpm.project_title = "Spot\r\nBEGIN:VEVENT\r\nSUMMARY:FORGED"
        ics_path = export_finishing_suite_bookings_ics(ics_bible, tmp_path / "forged_test.ics")
        ics_raw = ics_path.read_bytes().decode("utf-8")
        ics_lines = ics_raw.split("\r\n")
        assert ics_lines.count("BEGIN:VEVENT") == 12
        assert ics_lines.count("END:VEVENT") == 12
        assert "SUMMARY:FORGED" not in ics_lines

        # 5. Script-tag breakout & template placeholder tokens in bible title
        script_bible = get_preset_bible("ikea-asmr").model_copy(deep=True)
        hostile_title = "</script><script>alert(1)</script> __V232_STORYBOARD_LAYERS_JSON__ __LAYERS_JSON__ __POST_CPM_JSON__"
        script_bible.project_title = hostile_title
        script_bible.master_storyboard_layers.project_title = hostile_title
        script_bible.master_post_schedule_cpm.project_title = hostile_title

        script_dir = tmp_path / "script_breakout"
        script_dir.mkdir(parents=True, exist_ok=True)
        sb_prod = ProductionBundle(
            bible=script_bible,
            storyboard_html_path=str(script_dir / "storyboard_preview.html"),
            bundle_json_path=str(script_dir / "production_bundle.json"),
        )
        sb_html_path = compile_storyboard_html(sb_prod, script_dir)
        sb_html = sb_html_path.read_text(encoding="utf-8")
        assert "</script><script>alert(1)</script>" not in sb_html
        assert "__V232_STORYBOARD_LAYERS_JSON__" in sb_html
        assert "__LAYERS_JSON__" in sb_html
        assert "__POST_CPM_JSON__" in sb_html

        if shutil.which("node"):
            sb_scripts = re.findall(r"<script(?:\s+[^>]*)?>(.*?)</script>", sb_html, re.DOTALL)
            for idx, sc_code in enumerate(sb_scripts):
                js_file = script_dir / f"breakout_check_{idx}.js"
                js_file.write_text(f"(function(){{\n{sc_code}\n}})();", encoding="utf-8")
                proc = subprocess.run(["node", "--check", str(js_file)], capture_output=True, text=True)
                assert proc.returncode == 0, f"node --check failed under hostile title on block {idx}: {proc.stderr}"

        # 6. compile_clean_omni_prompt() 100% stripping of [STORYBOARD_LAYERS: ...] and [POST_CPM: ...] + heal_omni_scene_prompt()
        prompt_bible = get_preset_bible("ikea-asmr").model_copy(deep=True)
        sc0 = prompt_bible.scenes[0].model_copy(deep=True)
        sc0.omni_prose_prompt = re.sub(
            r"\[(?:STORYBOARD_LAYERS|POST_CPM):[^\]]*\]",
            "",
            sc0.omni_prose_prompt,
        ).strip()

        audit_missing = audit_omni_scene_prompt(sc0, bible=prompt_bible)
        assert audit_missing.storyboard_layers_compliant is False
        assert audit_missing.post_schedule_compliant is False

        healed = heal_omni_scene_prompt(sc0, bible=prompt_bible)
        assert healed.audit.storyboard_layers_compliant is True
        assert healed.audit.post_schedule_compliant is True
        assert healed.audit.score >= 90.0
        assert "[STORYBOARD_LAYERS:" in healed.healed_prompt
        assert "[POST_CPM:" in healed.healed_prompt

        cleaned = compile_clean_omni_prompt(healed.healed_prompt)
        assert "[STORYBOARD_LAYERS:" not in cleaned
        assert "[POST_CPM:" not in cleaned

    # ------------------------------------------------------------------
    # Adversarial Test 5: Post-Review Hardening Regression Matrix (v2.32.0)
    # ------------------------------------------------------------------
    def test_v232_adversarial_post_review_hardening_regression(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ):
        """Regression suite locking in every post-adversary hardening fix for PM-FEAT-063 & PM-FEAT-064."""
        from datetime import datetime
        import omni_director.presets as _presets_mod
        import omni_director.schemas as _schemas_mod
        from omni_director.agents.agent import _backfill_production_specs
        from omni_director.schemas import NanoBananaReference
        from omni_director.tools.html_hud_v232 import (
            _ROLE_DEFAULT_ALPHA_MODE,
            build_v232_hud_js,
            synthesize_v232_storyboard_layers_state,
        )
        from omni_director.tools.storyboard_layer_split import _extract_anchor_slots

        # 1. Pydantic SceneStoryboardLayerSplitSpec & MasterStoryboardLayersManifest reject
        #    unapproved Gemini image model variants
        for forbidden_model in ("gemini-3.8-flash-image", "gemini-3-pro-image-unofficial"):
            with pytest.raises(ValidationError):
                SceneStoryboardLayerSplitSpec(
                    scene_number=1,
                    scene_title="Adversary Model Gate",
                    image_model_ref=forbidden_model,
                )
            with pytest.raises(ValidationError):
                MasterStoryboardLayersManifest(
                    project_title="Adversary Model Manifest Gate",
                    image_model_ref=forbidden_model,
                )

        # 2. All 12 new PM-FEAT-063 & PM-FEAT-064 schemas/enums exist in omni_director.schemas.__all__
        expected_v232_schema_exports = (
            "StoryboardLayerRoleEnum",
            "AlphaMatteModeEnum",
            "LayerSplitClearanceEnum",
            "StoryboardLayerPlaneSpec",
            "SceneStoryboardLayerSplitSpec",
            "MasterStoryboardLayersManifest",
            "PostSuiteTypeEnum",
            "PostMilestoneStageEnum",
            "PostScheduleStatusEnum",
            "PostTaskNodeSpec",
            "ScenePostFinishingSpec",
            "MasterPostScheduleCpmManifest",
        )
        assert len(expected_v232_schema_exports) == 12
        for sym in expected_v232_schema_exports:
            assert sym in _schemas_mod.__all__, f"{sym} missing from omni_director.schemas.__all__"
            assert hasattr(_schemas_mod, sym), f"{sym} not defined on omni_director.schemas"

        # 3. _extract_anchor_slots honors 1-asset and 2-asset bible.nano_banana_assets via asset_id
        #    and never fabricates <image_3>
        one_asset_bible = get_preset_bible("ikea-asmr").model_copy(deep=True)
        one_asset_bible.nano_banana_assets = [
            NanoBananaReference(
                asset_id="<image_1>",
                job_description="Primary studio environment cleanplate",
                exclusion_clause="Do not alter lens geometry",
                generation_prompt="Clean minimalist studio kitchen environment",
            )
        ]
        slots_1 = _extract_anchor_slots(one_asset_bible)
        assert slots_1 == ("<image_1>", "", "")
        assert "<image_3>" not in slots_1
        manifest_1 = compile_storyboard_layers_manifest(one_asset_bible)
        assert all(sp.unique_anchor_slots_used == 1 for sp in manifest_1.scene_specs)
        assert all(
            ly.anchor_slot_ref != "<image_3>"
            for sp in manifest_1.scene_specs
            for ly in sp.layers
        )

        two_asset_bible = get_preset_bible("ikea-asmr").model_copy(deep=True)
        two_asset_bible.nano_banana_assets = [
            NanoBananaReference(
                asset_id="<image_1>",
                job_description="Primary studio environment cleanplate",
                exclusion_clause="Do not alter lighting",
                generation_prompt="Clean minimalist studio kitchen environment",
            ),
            NanoBananaReference(
                asset_id="<image_2>",
                job_description="Hero talent turnaround anchor",
                exclusion_clause="Do not alter wardrobe",
                generation_prompt="Hero chef character turnaround sheet",
            ),
        ]
        slots_2 = _extract_anchor_slots(two_asset_bible)
        assert slots_2 == ("<image_1>", "<image_2>", "")
        assert "<image_3>" not in slots_2
        manifest_2 = compile_storyboard_layers_manifest(two_asset_bible)
        assert all(sp.unique_anchor_slots_used == 2 for sp in manifest_2.scene_specs)
        assert all(
            ly.anchor_slot_ref != "<image_3>"
            for sp in manifest_2.scene_specs
            for ly in sp.layers
        )

        # 4. validate_z_plane_monotonicity rejects 0.1496m separation (< 0.15m)
        tight_layers = [
            StoryboardLayerPlaneSpec(
                layer_id="SC01-L02-ENV",
                scene_number=1,
                role=StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE,
                z_depth_m=3.1496,
                parallax_factor=0.5,
                alpha_mode=AlphaMatteModeEnum.LUMA_KEY_CLEANPLATE,
                svg_group_id="sc01-env",
            ),
            StoryboardLayerPlaneSpec(
                layer_id="SC01-L03-HERO",
                scene_number=1,
                role=StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT,
                z_depth_m=3.0,
                parallax_factor=1.0,
                alpha_mode=AlphaMatteModeEnum.STRAIGHT_UNPREMULTIPLIED,
                svg_group_id="sc01-hero",
            ),
        ]
        tight_ok, tight_sep = validate_z_plane_monotonicity(tight_layers)
        assert tight_ok is False
        assert tight_sep == pytest.approx(0.1496, abs=1e-4)

        # 5. solve_cpm_dag: 0.005h slack branch is non-critical, disconnected components deterministic,
        #    and EF - ES == duration preserved
        near_crit_dag = [
            {"task_id": "START", "duration_hours": 1.0, "predecessor_ids": []},
            {"task_id": "CRIT_BRANCH", "duration_hours": 10.0, "predecessor_ids": ["START"]},
            {"task_id": "SLACK_0005", "duration_hours": 9.995, "predecessor_ids": ["START"]},
            {"task_id": "END", "duration_hours": 2.0, "predecessor_ids": ["CRIT_BRANCH", "SLACK_0005"]},
        ]
        solved_nc, makespan_nc, crit_nc = solve_cpm_dag(near_crit_dag)
        assert makespan_nc == pytest.approx(13.0, abs=1e-4)
        assert crit_nc == ["START", "CRIT_BRANCH", "END"]
        nc_map = {t["task_id"]: t for t in solved_nc}
        assert nc_map["SLACK_0005"]["is_critical"] is False
        assert nc_map["SLACK_0005"]["slack_hours"] == pytest.approx(0.005, abs=1e-4)
        assert nc_map["CRIT_BRANCH"]["is_critical"] is True
        assert nc_map["CRIT_BRANCH"]["slack_hours"] == 0.0
        for node in solved_nc:
            assert (node["early_finish_h"] - node["early_start_h"]) == pytest.approx(
                node["duration_hours"], abs=1e-4
            )

        disconnected_dag = [
            {"task_id": "A1", "duration_hours": 4.25, "predecessor_ids": []},
            {"task_id": "A2", "duration_hours": 5.75, "predecessor_ids": ["A1"]},
            {"task_id": "B1", "duration_hours": 3.125, "predecessor_ids": []},
            {"task_id": "B2", "duration_hours": 1.875, "predecessor_ids": ["B1"]},
        ]
        run1 = solve_cpm_dag(disconnected_dag)
        run2 = solve_cpm_dag(disconnected_dag)
        assert run1 == run2
        solved_dc, makespan_dc, crit_dc = run1
        assert makespan_dc == pytest.approx(10.0, abs=1e-4)
        assert crit_dc == ["A1", "A2"]
        dc_map = {t["task_id"]: t for t in solved_dc}
        assert dc_map["B1"]["is_critical"] is False
        assert dc_map["B2"]["is_critical"] is False
        assert dc_map["B1"]["slack_hours"] == pytest.approx(5.0, abs=1e-4)
        assert dc_map["B2"]["slack_hours"] == pytest.approx(5.0, abs=1e-4)
        for node in solved_dc:
            assert (node["early_finish_h"] - node["early_start_h"]) == pytest.approx(
                node["duration_hours"], abs=1e-4
            )

        # 6. compile_post_schedule_manifest with underfunded master_aicp_bid (2500.0) triggers HOLD
        #    AND Mode B VFX duration >= Mode A VFX duration when domain_concurrency == 1
        underfunded_bible = get_preset_bible("ikea-asmr").model_copy(deep=True)
        assert underfunded_bible.master_aicp_bid is not None
        underfunded_bible.master_aicp_bid.top_sheet.post_production_costs_usd = 2500.0
        underfunded_bible.master_aicp_bid.top_sheet.section_totals["J"] = 1000.0
        underfunded_bible.master_aicp_bid.top_sheet.section_totals["K"] = 1000.0
        underfunded_bible.master_aicp_bid.top_sheet.section_totals["L"] = 500.0

        underfunded_post = compile_post_schedule_manifest(underfunded_bible)
        assert underfunded_post.aicp_post_budget_usd == pytest.approx(2500.0, abs=0.01)
        assert underfunded_post.total_suite_cost_usd > 2500.0
        assert underfunded_post.within_aicp_post_budget is False
        assert underfunded_post.all_milestones_cleared is False
        assert underfunded_post.schedule_status == PostScheduleStatusEnum.AIR_DATE_SLIP_HOLD

        bible_c1_a = get_preset_bible("ikea-asmr").model_copy(deep=True)
        bible_c1_a.storytelling_mode = StorytellingMode.MODE_A_PARALLEL_CUT
        bible_c1_b = get_preset_bible("ikea-asmr").model_copy(deep=True)
        bible_c1_b.storytelling_mode = StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        post_c1_a = compile_post_schedule_manifest(bible_c1_a, domain_profile={"domain_concurrency": 1})
        post_c1_b = compile_post_schedule_manifest(bible_c1_b, domain_profile={"domain_concurrency": 1})
        vfx_c1_a = next(t.duration_hours for t in post_c1_a.tasks if t.task_id == "T06_VFX")
        vfx_c1_b = next(t.duration_hours for t in post_c1_b.tasks if t.task_id == "T06_VFX")
        assert vfx_c1_b >= vfx_c1_a

        # 7. heal_omni_scene_prompt injects [STORYBOARD_LAYERS: ...] and [POST_CPM: ...]
        #    even when passed a pre-computed passing AuditResult(passed=True, score=100.0, warnings=[])
        prompt_bible = get_preset_bible("ikea-asmr").model_copy(deep=True)
        sc_heal = prompt_bible.scenes[0].model_copy(deep=True)
        sc_heal.omni_prose_prompt = re.sub(
            r"\[(?:STORYBOARD_LAYERS|POST_CPM):[^\]]*\]",
            "",
            sc_heal.omni_prose_prompt,
        ).strip()
        assert "[STORYBOARD_LAYERS:" not in sc_heal.omni_prose_prompt
        assert "[POST_CPM:" not in sc_heal.omni_prose_prompt

        precomputed_pass = AuditResult(
            scene_index=sc_heal.scene_index,
            passed=True,
            score=100.0,
            warnings=[],
        )
        healed_pre = heal_omni_scene_prompt(sc_heal, audit_result=precomputed_pass, bible=prompt_bible)
        assert "[STORYBOARD_LAYERS:" in healed_pre.healed_prompt
        assert "[POST_CPM:" in healed_pre.healed_prompt

        # 8. export_finishing_suite_bookings_ics: <= 75 UTF-8 octets/line, strips '@' from UID local-part,
        #    and guarantees DTEND > DTSTART for tiny positive durations (0.0001h)
        ics_manifest = get_preset_bible("ikea-asmr").master_post_schedule_cpm.model_copy(deep=True)
        ics_manifest.project_title = (
            "Client@Agency@2026 — Ultra-Long UTF-8 🚀🔥 Café Post Finishing Suite Booking "
            "With Deliberately Long Multi-Byte Characters To Exercise RFC 5545 Folding"
        )
        ics_manifest.tasks[0].duration_hours = 0.0001
        ics_manifest.tasks[0].early_start_h = 0.0
        ics_manifest.tasks[0].early_finish_h = 0.0001
        ics_manifest.tasks[0].title = "Tiny Duration Café 🚀 " + ("X" * 90)

        ics_hardened_path = export_finishing_suite_bookings_ics(ics_manifest, tmp_path / "ics_hardening.ics")
        ics_raw = ics_hardened_path.read_bytes().decode("utf-8")
        assert ics_raw.endswith("\r\n")
        physical_lines = ics_raw[:-2].split("\r\n")
        for idx_ln, phys_ln in enumerate(physical_lines):
            octet_len = len(phys_ln.encode("utf-8"))
            assert octet_len <= 75, f"ICS line {idx_ln} exceeds 75 UTF-8 octets ({octet_len}): {phys_ln!r}"

        unfolded_lines = re.sub(r"\r\n[ \t]", "", ics_raw).strip().split("\r\n")
        uid_lines = [ln[4:] for ln in unfolded_lines if ln.startswith("UID:")]
        dtstart_lines = [ln[8:] for ln in unfolded_lines if ln.startswith("DTSTART:")]
        dtend_lines = [ln[6:] for ln in unfolded_lines if ln.startswith("DTEND:")]
        assert len(uid_lines) == len(ics_manifest.tasks)
        assert len(dtstart_lines) == len(ics_manifest.tasks)
        assert len(dtend_lines) == len(ics_manifest.tasks)

        for uid_val in uid_lines:
            assert uid_val.count("@") == 1, f"Expected single '@' in UID, got: {uid_val!r}"
            local_part, domain_part = uid_val.split("@", 1)
            assert local_part != "" and "@" not in local_part
            assert domain_part == "omnidirector.local"
        for ds_str, de_str in zip(dtstart_lines, dtend_lines):
            dt_s = datetime.strptime(ds_str, "%Y%m%dT%H%M%SZ")
            dt_e = datetime.strptime(de_str, "%Y%m%dT%H%M%SZ")
            assert dt_e > dt_s, f"Expected DTEND > DTSTART, got {ds_str} -> {de_str}"

        # 9. html_hud_v232 fallback alpha_mode validity, !e.shiftKey on F3/F10, and Node JS probe
        valid_alpha_values = {m.value for m in AlphaMatteModeEnum}
        for role_k, alpha_v in _ROLE_DEFAULT_ALPHA_MODE.items():
            assert alpha_v in valid_alpha_values, f"Invalid default alpha_mode for {role_k}: {alpha_v!r}"

        fallback_bible = get_preset_bible("ikea-asmr").model_copy(deep=True)
        fallback_bible.master_storyboard_layers = None
        with patch(
            "omni_director.tools.html_hud_v232.compile_storyboard_layers_manifest",
            side_effect=RuntimeError("forced compile failure for fallback path"),
        ):
            fb_layers_state = synthesize_v232_storyboard_layers_state(fallback_bible)
        assert fb_layers_state["scene_specs"]
        for sc_sp in fb_layers_state["scene_specs"]:
            for ly in sc_sp["layers"]:
                assert ly["alpha_mode"] in valid_alpha_values, (
                    f"Fallback alpha_mode {ly['alpha_mode']!r} not in AlphaMatteModeEnum"
                )

        # Compiled HTML must guard F3 and F10 hotkeys with !e.shiftKey
        html_dir = tmp_path / "v232_hotkey_check"
        html_dir.mkdir(parents=True, exist_ok=True)
        html_bible = get_preset_bible("ikea-asmr").model_copy(deep=True)
        html_prod = ProductionBundle(
            bible=html_bible,
            storyboard_html_path=str(html_dir / "storyboard_preview.html"),
            bundle_json_path=str(html_dir / "production_bundle.json"),
        )
        compiled_html = compile_storyboard_html(html_prod, html_dir).read_text(encoding="utf-8")
        assert re.search(r"e\.key\s*===\s*['\"]F3['\"][^;\n]*!e\.shiftKey", compiled_html), (
            "Expected !e.shiftKey guard on F3 handler in compiled HTML"
        )
        assert re.search(r"e\.key\s*===\s*['\"]F10['\"][^;\n]*!e\.shiftKey", compiled_html), (
            "Expected !e.shiftKey guard on F10 handler in compiled HTML"
        )

        # Node runtime probe: _v232CsvCell("\t123") / ("\r123") and JS .ics export hardening
        if shutil.which("node"):
            probe_post_state = {
                "project_title": "Epoch@Probe@Test 🚀",
                "manifest_version": "2.32.0",
                "domain_archetype": "culinary_asmr",
                "storytelling_mode": "mode_a",
                "shoot_wrap_iso": "1970-01-01T00:00:00Z",
                "target_air_date_iso": "1970-01-08T00:00:00Z",
                "target_window_hours": 168.0,
                "total_makespan_hours": 10.0,
                "air_date_buffer_hours": 158.0,
                "min_safe_buffer_hours": 12.0,
                "critical_path_task_ids": ["T01@BAD"],
                "critical_path_count": 1,
                "total_suite_cost_usd": 1000.0,
                "rush_overtime_surcharge_usd": 0.0,
                "aicp_post_budget_usd": 25000.0,
                "within_aicp_post_budget": True,
                "schedule_status": "on_schedule",
                "all_milestones_cleared": True,
                "post_schedule_token": "",
                "compliance_notes": [],
                "tasks": [
                    {
                        "task_id": "@@@",
                        "stage": "ingest_dailies",
                        "title": "Epoch Zero & Empty Sanitized UID Probe 🚀 Café " + ("Z" * 80),
                        "suite_type": "offline_edit_bay",
                        "owner_role": "Lead AE",
                        "duration_hours": 0.0001,
                        "predecessor_ids": [],
                        "early_start_h": 0.0,
                        "early_finish_h": 0.0001,
                        "late_start_h": 0.0,
                        "late_finish_h": 0.0001,
                        "slack_hours": 0.0,
                        "is_critical": True,
                        "suite_rate_usd_per_hr": 100.0,
                        "rush_multiplier": 1.0,
                        "estimated_suite_cost_usd": 0.01,
                        "linked_subsystem": "master_otio_coherence",
                    },
                    {
                        "task_id": "T01@BAD@ID",
                        "stage": "vfx_comp_turnaround",
                        "title": "Multi-byte Folding Verification 🔥 " + ("M" * 95),
                        "suite_type": "vfx_farm_comp",
                        "owner_role": "VFX Sup",
                        "duration_hours": 4.0,
                        "predecessor_ids": [],
                        "early_start_h": 1.0,
                        "early_finish_h": 5.0,
                        "late_start_h": 1.0,
                        "late_finish_h": 5.0,
                        "slack_hours": 0.0,
                        "is_critical": True,
                        "suite_rate_usd_per_hr": 200.0,
                        "rush_multiplier": 1.0,
                        "estimated_suite_cost_usd": 800.0,
                        "linked_subsystem": "master_vfx_turnover",
                    },
                ],
                "scene_specs": [],
            }
            hud_js = build_v232_hud_js(fb_layers_state, probe_post_state)
            probe_js = tmp_path / "v232_node_probe.js"
            probe_js.write_text(
                "\n".join([
                    "const captured = [];",
                    "global.window = global;",
                    "global.document = {",
                    "  body: { appendChild() {} },",
                    "  documentElement: {},",
                    "  activeElement: null,",
                    "  getElementById() { return null; },",
                    "  createElement() { return { click() {}, remove() {}, set href(v){}, set download(v){} }; },",
                    "  addEventListener() {},",
                    "};",
                    "global.Blob = class { constructor(parts, opts) { this.parts = parts; this.opts = opts; } };",
                    "global.URL = { createObjectURL(blob) { captured.push(blob.parts.join('')); return 'blob:probe'; }, revokeObjectURL() {} };",
                    "global.setTimeout = () => 0;",
                    "global.clearTimeout = () => {};",
                    hud_js,
                    "const csvTab = _v232CsvCell('\\t123');",
                    "const csvCr = _v232CsvCell('\\r123');",
                    "window.downloadV232SuiteBookingsIcs();",
                    "process.stdout.write(JSON.stringify({ csvTab, csvCr, ics: captured[0] || '' }));",
                ]),
                encoding="utf-8",
            )
            node_proc = subprocess.run(
                ["node", str(probe_js)],
                capture_output=True,
                text=True,
                check=False,
            )
            assert node_proc.returncode == 0, f"Node probe failed: {node_proc.stderr}"
            probe_out = json.loads(node_proc.stdout)
            assert probe_out["csvTab"] == '"\'\t123"', f"Unexpected _v232CsvCell('\\t123'): {probe_out['csvTab']!r}"
            assert probe_out["csvCr"] == '"\'\r123"', f"Unexpected _v232CsvCell('\\r123'): {probe_out['csvCr']!r}"

            js_ics = probe_out["ics"]
            assert js_ics.endswith("\r\n")
            js_phys_lines = js_ics[:-2].split("\r\n")
            for idx_ln, ln in enumerate(js_phys_lines):
                octets = len(ln.encode("utf-8"))
                assert octets <= 75, f"JS ICS line {idx_ln} exceeds 75 UTF-8 octets ({octets}): {ln!r}"

            js_unfolded = re.sub(r"\r\n[ \t]", "", js_ics).strip().split("\r\n")
            js_dtstamps = [ln[8:] for ln in js_unfolded if ln.startswith("DTSTAMP:")]
            js_dtstarts = [ln[8:] for ln in js_unfolded if ln.startswith("DTSTART:")]
            js_dtends = [ln[6:] for ln in js_unfolded if ln.startswith("DTEND:")]
            js_uids = [ln[4:] for ln in js_unfolded if ln.startswith("UID:")]
            assert len(js_dtstamps) == 2
            assert all(ts == "19700101T000000Z" for ts in js_dtstamps), (
                f"Expected epoch 0 DTSTAMP preservation, got {js_dtstamps!r}"
            )
            assert js_dtstarts[0] == "19700101T000000Z", (
                f"Expected epoch 0 DTSTART preservation, got {js_dtstarts[0]!r}"
            )
            assert js_dtends[0] > js_dtstarts[0]
            assert len(js_uids) == 2
            for uid_val in js_uids:
                assert uid_val.count("@") == 1, f"JS UID must contain exactly one '@': {uid_val!r}"
                local_p, dom_p = uid_val.split("@", 1)
                assert local_p != "" and "@" not in local_p
                assert dom_p == "omnidirector.local"

        # 10. NanoBananaStoryboardEngine._generate_live_or_svg redacts custom opaque api_key
        #     even when omni_director.telemetry import fails
        opaque_key = "opaque-adversary-token-777"
        opaque_cfg = DirectorConfig(dry_run=False, api_key=opaque_key)
        opaque_engine = NanoBananaStoryboardEngine(config=opaque_cfg)
        mock_genai_opaque = MagicMock()
        mock_genai_opaque.Client.side_effect = RuntimeError(
            f"Upstream proxy denied request with credential {opaque_key}"
        )

        caplog.clear()
        with caplog.at_level(logging.WARNING, logger="omni_director.tools.nano_banana"):
            with patch.dict(
                "sys.modules",
                {
                    "google": MagicMock(genai=mock_genai_opaque),
                    "google.genai": mock_genai_opaque,
                    "omni_director.telemetry": None,
                },
            ):
                opaque_svg = opaque_engine._generate_live_or_svg(
                    prompt="Opaque key redaction regression probe",
                    svg_fallback="<svg xmlns='http://www.w3.org/2000/svg'/>",
                    out_prefix=tmp_path / "opaque_fallback_plate",
                )
        assert opaque_svg.suffix == ".svg" and opaque_svg.is_file()
        opaque_logs = "\n".join(rec.getMessage() for rec in caplog.records)
        assert "[REDACTED]" in opaque_logs
        assert opaque_key not in opaque_logs

        # 11. DirectorPipeline._backfill_production_specs rehydrates empty master_storyboard_layers.scene_specs
        #     and master_post_schedule_cpm.tasks via hydrate_storyboard_layers_and_post_cpm_specs
        empty_specs_bible = get_preset_bible("ikea-asmr").model_copy(deep=True)
        empty_specs_bible.master_storyboard_layers = MasterStoryboardLayersManifest(
            project_title=empty_specs_bible.project_title,
            scene_specs=[],
        )
        empty_specs_bible.master_post_schedule_cpm = MasterPostScheduleCpmManifest(
            project_title=empty_specs_bible.project_title,
            shoot_wrap_iso="2026-06-01T18:00:00Z",
            target_air_date_iso="2026-06-08T18:00:00Z",
            target_window_hours=168.0,
            tasks=[],
            scene_specs=[],
        )
        for sc_empty in empty_specs_bible.scenes:
            sc_empty.storyboard_layers_spec = None
            sc_empty.post_finishing_spec = None

        with patch.object(
            _presets_mod,
            "hydrate_storyboard_layers_and_post_cpm_specs",
            wraps=_presets_mod.hydrate_storyboard_layers_and_post_cpm_specs,
        ) as spy_hydrate:
            _backfill_production_specs(empty_specs_bible, "culinary_asmr")
            assert spy_hydrate.call_count >= 1

        assert len(empty_specs_bible.master_storyboard_layers.scene_specs) == len(empty_specs_bible.scenes)
        assert len(empty_specs_bible.master_post_schedule_cpm.tasks) == 12
        assert len(empty_specs_bible.master_post_schedule_cpm.scene_specs) == len(empty_specs_bible.scenes)
        for sc_rehydrated in empty_specs_bible.scenes:
            assert sc_rehydrated.storyboard_layers_spec is not None
            assert sc_rehydrated.post_finishing_spec is not None


# ==============================================================================
# v2.33.0: PM-FEAT-065 (Picture Car Fleet, Insert Trailer & Rolling Roadblock)
#        & PM-FEAT-066 (Volumetric LiDAR, Photogrammetry & Digital Double)
#        End-to-End Integration & Adversarial Test Suite
# ==============================================================================


class TestV233PictureCarAndVolumetricScanFeatures:
    """End-to-end integration tests for PM-FEAT-065, PM-FEAT-066, CLI, NLE/BagIt, HUD, OTIO & Council."""

    def test_pm_feat_065_picture_car_physics_mode_a_vs_mode_b_and_six_domains(self, tmp_path):
        from omni_director.presets import (
            get_domain_picture_car_profile,
            get_preset_bible,
        )
        from omni_director.schemas import (
            RollingRoadblockStatusEnum,
            StorytellingMode,
        )
        from omni_director.tools.picture_car_logistics import (
            compile_picture_car_manifest,
            compute_convoy_braking_distance_m,
            compute_load_degraded_mu,
            compute_min_safe_convoy_gap_m,
            export_picture_car_bundle,
        )

        # Deterministic braking physics verification: d = v * t_r + v^2 / (2 * mu * g)
        mu_nominal = compute_load_degraded_mu(0.78, 2450.0, 6800.0)
        assert 0.70 < mu_nominal < 0.78
        bd = compute_convoy_braking_distance_m(16.0, 0.75, mu_nominal)
        expected_bd = round(16.0 * 0.75 + (16.0 ** 2) / (2.0 * mu_nominal * 9.80665), 2)
        assert bd == expected_bd
        assert compute_min_safe_convoy_gap_m(0.0, 0.0, is_static_lockoff=True) == 0.0
        gap_a = compute_min_safe_convoy_gap_m(16.0, bd, is_static_lockoff=False, mode_b=False)
        gap_b = compute_min_safe_convoy_gap_m(16.0, bd, is_static_lockoff=False, mode_b=True)
        assert gap_a >= 16.0 * 1.5 + 10.0
        assert gap_b >= gap_a

        # Six-domain calibration across Mode A & Mode B
        domains = (
            "automotive_robotics",
            "kinetic_action",
            "luxury_fashion",
            "culinary_asmr",
            "tech_hardware",
            "architectural_sanctuary",
        )
        base_bible = get_preset_bible("ikea-asmr")
        for dom in domains:
            prof = get_domain_picture_car_profile(dom)
            assert isinstance(prof, dict) and "base_friction_mu" in prof
            b_dom = base_bible.model_copy(deep=True)
            b_dom.domain_archetype = dom
            for sc in b_dom.scenes:
                sc.picture_car_spec = None
            b_dom.master_picture_car = None
            manifest = compile_picture_car_manifest(b_dom, domain_profile=prof)
            assert manifest.picture_car_cleared is True
            assert manifest.clearance_status == RollingRoadblockStatusEnum.CLEARED
            assert manifest.picture_car_token.startswith("PICCAR-")
            assert len(manifest.scene_specs) == len(b_dom.scenes)
            if dom in ("luxury_fashion", "culinary_asmr", "tech_hardware"):
                assert manifest.convoy_max_speed_mps == 0.0
                assert all(s.planned_convoy_gap_m == 0.0 and s.is_static_lockoff for s in manifest.scene_specs)
            else:
                assert manifest.convoy_max_speed_mps > 0.0
                assert all(
                    s.planned_convoy_gap_m >= s.min_safe_convoy_gap_m
                    for s in manifest.scene_specs
                )

        # Mode B continuous convoy check on Sephora 40s extension
        seph40 = get_preset_bible("sephora-extension-40s")
        assert seph40.storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        assert seph40.master_picture_car is not None
        assert seph40.master_picture_car.storytelling_mode == "B"
        assert seph40.master_picture_car.picture_car_cleared is True

        # Export all 4 artifacts and validate contents
        out = export_picture_car_bundle(seph40, tmp_path / "pic_car")
        assert set(out.keys()) == {"picture_car_json", "convoy_physics_csv", "trailer_load_csv", "roadblock_itc_md"}
        for path in out.values():
            assert path.is_file() and path.stat().st_size > 20
        md_text = out["roadblock_itc_md"].read_text(encoding="utf-8")
        assert "\n" in md_text and "\\n" not in md_text

    def test_pm_feat_066_volumetric_lidar_photogrammetry_albedo_and_digital_doubles(self, tmp_path):
        from omni_director.presets import (
            get_domain_volumetric_scan_profile,
            get_preset_bible,
        )
        from omni_director.schemas import VolumetricScanStatusEnum
        from omni_director.tools.lidar_photogrammetry import (
            compile_volumetric_scan_manifest,
            compute_cross_polarized_albedo_purity,
            compute_point_cloud_density_m2,
            export_volumetric_scan_bundle,
        )

        # Deterministic physics verification
        density = compute_point_cloud_density_m2(2_000_000.0, 90.0, 480.0, 0.62)
        assert density == round((2_000_000.0 * 90.0 / 480.0) * 0.62, 2)
        assert density >= 5000.0
        purity_on = compute_cross_polarized_albedo_purity(True, 0.68, raw_specular_pct=20.0)
        purity_off = compute_cross_polarized_albedo_purity(False, 0.68, raw_specular_pct=20.0)
        assert purity_on >= 92.0 and purity_on > purity_off

        domains = (
            "automotive_robotics",
            "kinetic_action",
            "luxury_fashion",
            "culinary_asmr",
            "tech_hardware",
            "architectural_sanctuary",
        )
        base_bible = get_preset_bible("ikea-asmr")
        for dom in domains:
            prof = get_domain_volumetric_scan_profile(dom)
            assert isinstance(prof, dict) and "laser_pulse_rate_hz" in prof
            b_dom = base_bible.model_copy(deep=True)
            b_dom.domain_archetype = dom
            for sc in b_dom.scenes:
                sc.volumetric_scan_spec = None
            b_dom.master_volumetric_scan = None
            manifest = compile_volumetric_scan_manifest(b_dom, domain_profile=prof)
            assert manifest.volumetric_scan_cleared is True
            assert manifest.clearance_status == VolumetricScanStatusEnum.CLEARED
            assert manifest.volumetric_scan_token.startswith("VOLSCAN-")
            assert manifest.lidar_mean_density_m2 >= 5000.0
            assert manifest.photogrammetry_overlap_pct >= 75.0
            assert manifest.cross_polarized_verified is True
            assert len(manifest.scene_specs) == len(b_dom.scenes)

        # Mode B tighter RMSE (<= 2.0mm)
        seph40 = get_preset_bible("sephora-extension-40s")
        assert seph40.master_volumetric_scan is not None
        assert seph40.master_volumetric_scan.lidar_max_rmse_mm <= 2.0
        assert seph40.master_volumetric_scan.volumetric_scan_cleared is True

        # Export all 4 artifacts
        out = export_volumetric_scan_bundle(seph40, tmp_path / "vol_scan")
        assert set(out.keys()) == {"volumetric_json", "point_cloud_csv", "albedo_md", "digital_double_csv"}
        for path in out.values():
            assert path.is_file() and path.stat().st_size > 20

    def test_v233_cli_export_standalone_flags_and_format_registry(self, tmp_path):
        from omni_director.cli import _BASE_EXPORT_FORMATS, _OPTIONAL_SUBSYSTEM_SPECS, main

        # Registry DRY verification: no duplicates in _BASE_EXPORT_FORMATS and both new subsystems registered
        assert len(_BASE_EXPORT_FORMATS) == len(set(_BASE_EXPORT_FORMATS))
        assert "picture-car" in _OPTIONAL_SUBSYSTEM_SPECS
        assert "volumetric-scan" in _OPTIONAL_SUBSYSTEM_SPECS

        # 1. CLI --format picture-car and --format volumetric-scan
        dir_fmt = tmp_path / "cli_fmt"
        assert main(["export", "--preset", "ikea-asmr", "--format", "picture-car", "-o", str(dir_fmt)]) == 0
        assert main(["export", "--preset", "ikea-asmr", "--format", "volumetric-scan", "-o", str(dir_fmt)]) == 0
        expected_8 = (
            "picture_car_manifest.json",
            "convoy_spacing_physics.csv",
            "insert_trailer_load_sheet.csv",
            "rolling_roadblock_itc.md",
            "volumetric_scan_manifest.json",
            "point_cloud_density_matrix.csv",
            "cross_polarized_albedo.md",
            "digital_double_turnover.csv",
        )
        for fname in expected_8:
            assert (dir_fmt / fname).is_file(), f"Missing CLI --format artifact: {fname}"

        # 2. Standalone CLI flags WITHOUT --format
        dir_standalone = tmp_path / "cli_standalone"
        rc = main([
            "export",
            "--preset",
            "ikea-asmr",
            "--picture-car",
            "--volumetric-scan",
            "-o",
            str(dir_standalone),
        ])
        assert rc == 0
        for fname in expected_8:
            assert (dir_standalone / fname).is_file(), f"Missing standalone flag artifact: {fname}"

        # 3. Single-artifact standalone flags without --format
        dir_single = tmp_path / "cli_single"
        rc2 = main([
            "export",
            "--preset",
            "ikea-asmr",
            "--convoy-physics-csv",
            "--point-cloud-csv",
            "-o",
            str(dir_single),
        ])
        assert rc2 == 0
        assert (dir_single / "convoy_spacing_physics.csv").is_file()
        assert (dir_single / "point_cloud_density_matrix.csv").is_file()

    def test_v233_full_pipeline_nle_bagit_telemetry_doctor_and_council(self, tmp_path):
        import json
        from omni_director import DirectorPipeline
        from omni_director.agents.council import ProductCouncilOrchestrator, ProductManagerAgent
        from omni_director.doctor import CheckStatus, run_doctor
        from omni_director.telemetry import (
            KNOWN_PRODUCTION_ARTIFACTS,
            SAFE_KEYS,
            verify_bundle_checksums,
        )
        from omni_director.tools.archive_vault import (
            EXACT_ARTIFACT_DEPARTMENT_MAP,
            compile_archive_vault_manifest,
            export_archive_vault_bundle,
        )
        from omni_director.tools.nle_export import export_all_nle_artifacts

        out_dir = tmp_path / "v233_e2e_bundle"
        pipeline = DirectorPipeline()
        bundle = pipeline.run(
            preset_name="ikea-asmr",
            output_dir=str(out_dir),
            dry_run=True,
            render_video=False,
            run_council=False,
        )
        exported = export_all_nle_artifacts(bundle.bible, out_dir, fps=24, telemetry=pipeline.telemetry)
        for key in (
            "picture_car_json",
            "convoy_physics_csv",
            "trailer_load_csv",
            "roadblock_itc_md",
            "volumetric_json",
            "point_cloud_csv",
            "albedo_md",
            "digital_double_csv",
        ):
            assert key in exported and Path(exported[key]).is_file()

        vault_m = compile_archive_vault_manifest(bundle.bible, output_dir=out_dir)
        export_archive_vault_bundle(bundle.bible, out_dir, manifest=vault_m)
        pipeline.telemetry.write_manifest(out_dir)

        valid_ck, msg_ck = verify_bundle_checksums(out_dir)
        assert valid_ck is True, msg_ck

        # Telemetry zero-leak SAFE_KEYS (226), KNOWN_PRODUCTION_ARTIFACTS (250), EXACT_ARTIFACT_DEPARTMENT_MAP (250)
        assert len(SAFE_KEYS) == 226
        assert len(KNOWN_PRODUCTION_ARTIFACTS) == 250
        assert len(EXACT_ARTIFACT_DEPARTMENT_MAP) == 250

        tel_data = json.loads((out_dir / "telemetry.json").read_text(encoding="utf-8"))
        meta = tel_data.get("metadata", {})
        for sk in (
            "picture_car_token",
            "convoy_max_speed_mps",
            "trailer_payload_kg",
            "picture_car_braking_dist_m",
            "itc_clearance_passed",
            "picture_car_cleared",
            "volumetric_scan_token",
            "lidar_mean_density_m2",
            "photogrammetry_overlap_pct",
            "lidar_max_rmse_mm",
            "digital_doubles_count",
            "volumetric_scan_cleared",
        ):
            assert sk in SAFE_KEYS
            assert sk in meta and meta[sk] is not None
            assert "[REDACTED]" not in str(meta[sk])

        # Doctor PASS including html_hud_v233_runtime & 250/226 parity
        doc_report = run_doctor()
        assert doc_report.passed is True
        parity_chk = next((c for c in doc_report.checks if c.name == "artifact_telemetry_parity"), None)
        assert parity_chk is not None and parity_chk.status == CheckStatus.PASS
        assert parity_chk.details.get("known_artifacts") == 250
        assert parity_chk.details.get("exact_vault_entries") == 250
        assert parity_chk.details.get("safe_keys_count") == 226
        ver_chk = next((c for c in doc_report.checks if c.name == "version_metadata_parity"), None)
        assert ver_chk is not None and ver_chk.status == CheckStatus.PASS
        assert "html_hud_v233_runtime" in ver_chk.details

        # ProductManagerAgent (66 proposals) + Council 100.0/100.0
        pm_proposals = ProductManagerAgent().inspect_product()
        assert len(pm_proposals) == 66
        pm_ids = {p.feature_id: p for p in pm_proposals}
        assert "PM-FEAT-065" in pm_ids and pm_ids["PM-FEAT-065"].status == "implemented"
        assert "PM-FEAT-066" in pm_ids and pm_ids["PM-FEAT-066"].status == "implemented"

        audit_report = ProductCouncilOrchestrator().audit(bundle, output_dir=out_dir)
        assert audit_report.overall_score == 100.0
        assert audit_report.critical_findings_count == 0
        assert audit_report.passed is True

    def test_v233_prompt_auditor_strip_heal_otio_chk24_chk25_and_backfill(self):
        from omni_director.agents.agent import _backfill_production_specs
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import (
            CoherenceCheckStatusEnum,
            CoherenceDomainPairEnum,
            MasterPictureCarManifest,
            MasterVolumetricScanManifest,
            RollingRoadblockItcSpec,
            RollingRoadblockStatusEnum,
            VolumetricScanStatusEnum,
        )
        from omni_director.tools.otio_coherence import (
            compile_otio_coherence_manifest,
            evaluate_cross_department_coherence,
        )
        from omni_director.tools.prompt_auditor import (
            audit_omni_scene_prompt,
            compile_clean_omni_prompt,
            heal_omni_scene_prompt,
        )

        # 1. Clean telemetry token stripping & healing
        dirty = (
            "Wide tracking shot at dawn. "
            "[PICTURE_CAR: class=camera_tracking_arm_car | v=16.5m/s | mu=0.75] "
            "[VOLUMETRIC_SCAN: modality=terrestrial_lidar_blk360 | density=250000pts/m2] "
            "Crisp tire resonance on wet tarmac."
        )
        cleaned = compile_clean_omni_prompt(dirty)
        assert "[PICTURE_CAR:" not in cleaned
        assert "[VOLUMETRIC_SCAN:" not in cleaned

        ikea = get_preset_bible("ikea-asmr").model_copy(deep=True)
        sc0 = ikea.scenes[0]
        sc0.omni_prose_prompt = sc0.omni_prose_prompt + " [PICTURE_CAR: leak=1] [VOLUMETRIC_SCAN: leak=2]"
        rep_dirty = audit_omni_scene_prompt(sc0, bible=ikea)
        assert rep_dirty.picture_car_compliant is False
        assert rep_dirty.volumetric_scan_compliant is False
        healed, rep_clean = heal_omni_scene_prompt(sc0, bible=ikea)
        assert "[PICTURE_CAR:" not in healed.omni_prose_prompt
        assert "[VOLUMETRIC_SCAN:" not in healed.omni_prose_prompt
        assert rep_clean.picture_car_compliant is True
        assert rep_clean.volumetric_scan_compliant is True
        assert rep_clean.score >= 90

        # 2. OTIO Coherence CHK-24 & CHK-25 (25 total checks) + auto_reconcile in-place sync
        checks = evaluate_cross_department_coherence(ikea)
        assert len(checks) == len(CoherenceDomainPairEnum) == 25
        chk_map = {c.check_id: c for c in checks}
        assert chk_map["CHK-24-PICTURE-CAR-STUNT-SPACING"].status == CoherenceCheckStatusEnum.PASS
        assert chk_map["CHK-25-VOLUMETRIC-SCAN-VFX-MATCHMOVE"].status == CoherenceCheckStatusEnum.PASS

        broken = get_preset_bible("ikea-asmr").model_copy(deep=True)
        broken.master_picture_car.clearance_status = RollingRoadblockStatusEnum.REJECTED
        broken.master_picture_car.picture_car_cleared = False
        broken.master_picture_car.min_effective_mu = 0.05
        broken.master_volumetric_scan.clearance_status = VolumetricScanStatusEnum.REJECTED
        broken.master_volumetric_scan.volumetric_scan_cleared = False
        broken.master_volumetric_scan.lidar_max_rmse_mm = 9.5

        bad_checks = {c.check_id: c for c in evaluate_cross_department_coherence(broken)}
        assert bad_checks["CHK-24-PICTURE-CAR-STUNT-SPACING"].status == CoherenceCheckStatusEnum.CONFLICT
        assert bad_checks["CHK-25-VOLUMETRIC-SCAN-VFX-MATCHMOVE"].status == CoherenceCheckStatusEnum.CONFLICT

        reconciled = compile_otio_coherence_manifest(broken, auto_reconcile=True)
        rec_map = {c.check_id: c for c in reconciled.coherence_checks}
        assert rec_map["CHK-24-PICTURE-CAR-STUNT-SPACING"].status == CoherenceCheckStatusEnum.PASS
        assert rec_map["CHK-25-VOLUMETRIC-SCAN-VFX-MATCHMOVE"].status == CoherenceCheckStatusEnum.PASS

        # 3. _backfill_production_specs rehydrates empty v233 manifests
        empty_b = get_preset_bible("ikea-asmr").model_copy(deep=True)
        empty_b.master_picture_car = MasterPictureCarManifest(
            picture_car_token="EMPTY",
            domain_archetype="automotive_robotics",
            roadblock_itc=RollingRoadblockItcSpec(),
            scene_specs=[],
        )
        empty_b.master_volumetric_scan = MasterVolumetricScanManifest(
            volumetric_scan_token="EMPTY",
            domain_archetype="automotive_robotics",
            scene_specs=[],
        )
        for s in empty_b.scenes:
            s.picture_car_spec = None
            s.volumetric_scan_spec = None
        _backfill_production_specs(empty_b, "automotive_robotics")
        assert len(empty_b.master_picture_car.scene_specs) == len(empty_b.scenes)
        assert len(empty_b.master_volumetric_scan.scene_specs) == len(empty_b.scenes)
        assert all(s.picture_car_spec is not None and s.volumetric_scan_spec is not None for s in empty_b.scenes)

    def test_v233_html_animatic_huds_wcag_semantic_section_and_node_syntax(self, tmp_path):
        import pathlib
        import re
        import shutil
        import subprocess
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html

        # Zero hardcoded version literals in html_hud_v233.py
        hud_src = pathlib.Path("omni_director/tools/html_hud_v233.py").read_text(encoding="utf-8")
        assert re.search(r"from\s+omni_director\.schemas\s+import\s+[^\n]*\b__version__\b", hud_src)
        assert not re.findall(r"""["']v?(\d+\.\d+\.\d+)["']""", hud_src)

        bible = get_preset_bible("ikea-asmr")
        bundle = ProductionBundle(
            bible=bible,
            storyboard_html_path=str(tmp_path / "storyboard_preview.html"),
            bundle_json_path=str(tmp_path / "production_bundle.json"),
        )
        html = compile_storyboard_html(bundle, tmp_path).read_text(encoding="utf-8")

        # DOM IDs, semantic <section>, WCAG :focus-visible, Shift+F2 / Shift+F4 & 63 Command Palette entries
        for marker in (
            'id="modal-picture-car"',
            'id="btn-picture-car-animatic"',
            'id="picture-car-convoy-svg"',
            'id="modal-volumetric-scan"',
            'id="btn-volumetric-animatic"',
            'id="lidar-point-cloud-svg"',
            '<section class="scene-card"',
            ".swatch-box:focus-visible",
            "toggleV233PictureCarHUD",
            "toggleV233VolumetricScanHUD",
            "'picturecar'",
            "'volumetricscan'",
        ):
            assert marker in html, f"Expected HUD/UX marker missing: {marker}"

        # Zero blocking dialogs & zero duplicate e.key literals in keydown listener
        assert not re.search(r"\b(?:alert|confirm|prompt)\s*\(", html)
        kd_match = re.search(
            r"window\.addEventListener\(['\"]keydown['\"].*?^\s*\}\);",
            html,
            re.DOTALL | re.MULTILINE,
        )
        assert kd_match is not None
        bound_keys = re.findall(r"e\.key\s*===\s*['\"]([^'\"]+)['\"]", kd_match.group(0))
        assert len(bound_keys) == len(set(bound_keys)), f"Duplicate e.key bindings: {bound_keys}"

        # Node JS syntax check
        node_bin = shutil.which("node")
        if node_bin:
            scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, re.DOTALL)
            js_file = tmp_path / "v233_check.js"
            js_file.write_text("\n;\n".join(scripts), encoding="utf-8")
            proc = subprocess.run([node_bin, "--check", str(js_file)], capture_output=True, text=True)
            assert proc.returncode == 0, f"node --check failed: {proc.stderr}"


class TestV233AdversarialSuite:
    """Adversarial boundary, physics saturation, NaN/Inf, XSS, CSV formula & tamper tests for v2.33.0."""

    def test_v233_adversarial_physics_saturation_overload_and_fail_closed(self):
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import (
            PictureCarClassEnum,
            RollingRoadblockStatusEnum,
            SceneConvoySpec,
            TowingPayloadSpec,
        )
        from omni_director.tools.otio_coherence import evaluate_cross_department_coherence
        from omni_director.tools.picture_car_logistics import (
            compile_picture_car_manifest,
            compute_convoy_braking_distance_m,
            compute_load_degraded_mu,
            evaluate_convoy_safety,
        )
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt

        # 50,000 kg extreme insert trailer payload collapses effective friction mu below 0.10 -> REJECTED
        eff_mu = compute_load_degraded_mu(base_mu=0.78, payload_kg=50000.0, tow_rating_kg=6800.0)
        assert eff_mu < 0.10
        bd = compute_convoy_braking_distance_m(15.0, 0.75, eff_mu)
        assert bd >= 999999.0

        bad_payload = TowingPayloadSpec(
            tow_vehicle_model="Overloaded Rig",
            trailer_type="Heavy Flatbed",
            payload_kg=50000.0,
            tow_rating_kg=6800.0,
            gross_combined_weight_kg=54000.0,
            base_friction_mu=0.78,
            effective_friction_mu=eff_mu,
            tongue_weight_pct=18.0,
            drawbar_safety_factor=1.5,
        )
        bad_scene = SceneConvoySpec(
            scene_index=1,
            picture_car_class=PictureCarClassEnum.LOW_LOADER_INSERT_TRAILER,
            is_static_lockoff=False,
            convoy_speed_mps=18.0,
            reaction_time_sec=0.75,
            effective_friction_mu=eff_mu,
            braking_distance_m=bd,
            min_safe_convoy_gap_m=100.0,
            planned_convoy_gap_m=8.0,
            mode_b_continuous_lock=True,
            towing_payload=bad_payload,
        )
        status, viols = evaluate_convoy_safety(bad_scene, stunt_max_stopping_m=30.0)
        assert status == RollingRoadblockStatusEnum.REJECTED
        assert len(viols) >= 4

        # Full manifest compilation on overloaded bible must fail closed
        bible = get_preset_bible("ikea-asmr").model_copy(deep=True)
        bible.scenes[0].picture_car_spec = bad_scene
        manifest = compile_picture_car_manifest(bible)
        bible.master_picture_car = manifest
        assert manifest.clearance_status == RollingRoadblockStatusEnum.REJECTED
        assert manifest.picture_car_cleared is False
        assert manifest.itc_clearance_passed is False

        # Auditor & OTIO CHK-24 must both flag failure
        aud = audit_omni_scene_prompt(bible.scenes[0], bible=bible)
        assert aud.picture_car_compliant is False
        chks = {c.check_id: c for c in evaluate_cross_department_coherence(bible)}
        assert chks["CHK-24-PICTURE-CAR-STUNT-SPACING"].status.value == "conflict"

    def test_v233_adversarial_nan_inf_negative_zero_and_missing_consent(self):
        import math
        from pydantic import ValidationError
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import (
            DigitalDoubleSpec,
            LidarPulseSpec,
            PhotogrammetryOverlapSpec,
            ScanModalityEnum,
            SceneVolumetricScanSpec,
            TowingPayloadSpec,
            VolumetricScanStatusEnum,
        )
        from omni_director.tools.lidar_photogrammetry import (
            compile_volumetric_scan_manifest,
            compute_cross_polarized_albedo_purity,
            compute_point_cloud_density_m2,
            evaluate_volumetric_scan_qa,
        )
        from omni_director.tools.picture_car_logistics import (
            compute_convoy_braking_distance_m,
            compute_load_degraded_mu,
            compute_min_safe_convoy_gap_m,
        )
        from omni_director.tools.prompt_auditor import audit_omni_scene_prompt

        # Fail-closed NaN / +Inf / -Inf / negative / zero / boolean / None / malformed inputs in physics helpers
        for bad_val in (float("nan"), float("inf"), float("-inf"), -100.0, 0.0, True):
            assert compute_point_cloud_density_m2(bad_val, 60.0, 100.0, 0.7) == 0.0
        assert compute_cross_polarized_albedo_purity(True, float("nan"), 15.0) == 0.0
        assert compute_cross_polarized_albedo_purity(True, 1.5, 15.0) == 0.0
        for bad_payload in (None, float("nan"), float("inf"), float("-inf"), -10.0, "not-a-number", True):
            assert compute_load_degraded_mu(0.78, bad_payload, 6800.0) == 0.0
        assert compute_load_degraded_mu(float("nan"), 1000.0, 5000.0) == 0.0
        assert compute_convoy_braking_distance_m(float("inf"), 0.75, 0.75) >= 999999.0
        assert compute_min_safe_convoy_gap_m(-5.0, 10.0) >= 999999.0

        # Pydantic schemas reject NaN and Inf strictly
        with pytest.raises(ValidationError):
            LidarPulseSpec(
                laser_pulse_rate_hz=float("nan"),
                scan_duration_s=60.0,
                scan_area_m2=100.0,
                surface_reflectivity_albedo=0.7,
                point_cloud_density_m2=10000.0,
                registration_rmse_mm=1.0,
            )
        with pytest.raises(ValidationError):
            TowingPayloadSpec(
                tow_vehicle_model="Truck",
                trailer_type="Trailer",
                payload_kg=float("-inf"),
                tow_rating_kg=5000.0,
                gross_combined_weight_kg=6000.0,
                base_friction_mu=0.75,
                effective_friction_mu=0.70,
                tongue_weight_pct=12.0,
                drawbar_safety_factor=5.0,
            )

        # Missing digital double consent + low overlap (< 60%) + excessive Mode B RMSE (> 2.0mm) -> REJECTED
        bad_scan = SceneVolumetricScanSpec(
            scene_index=1,
            scan_modality=ScanModalityEnum.LIGHTSTAGE_4D_DIGITAL_DOUBLE,
            lidar_pulse=LidarPulseSpec(
                laser_pulse_rate_hz=100.0,
                scan_duration_s=10.0,
                scan_area_m2=500.0,
                surface_reflectivity_albedo=0.5,
                point_cloud_density_m2=1.0,
                registration_rmse_mm=5.5,
            ),
            photogrammetry=PhotogrammetryOverlapSpec(
                camera_rig_count=4,
                forward_overlap_pct=45.0,
                side_overlap_pct=50.0,
                cross_polarized_enabled=True,
                specular_suppression_pct=65.0,
                ground_sampling_distance_mm=1.2,
            ),
            digital_doubles=[
                DigitalDoubleSpec(
                    subject_id="DD-UNCONSENTED",
                    subject_name="Unconsented Talent",
                    consent_linked=False,
                )
            ],
        )
        qa_status, qa_viols = evaluate_volumetric_scan_qa(bad_scan, mode_b=True, requires_vfx_lidar=True)
        assert qa_status == VolumetricScanStatusEnum.REJECTED
        assert any("consent" in v.lower() for v in qa_viols)
        assert any("overlap" in v.lower() for v in qa_viols)

        bible = get_preset_bible("sephora-extension-40s").model_copy(deep=True)
        bible.scenes[0].volumetric_scan_spec = bad_scan
        manifest = compile_volumetric_scan_manifest(bible)
        bible.master_volumetric_scan = manifest
        assert manifest.volumetric_scan_cleared is False
        assert manifest.clearance_status == VolumetricScanStatusEnum.REJECTED
        assert math.isfinite(manifest.lidar_mean_density_m2)
        aud = audit_omni_scene_prompt(bible.scenes[0], bible=bible)
        assert aud.volumetric_scan_compliant is False

    def test_v233_adversarial_xss_palette_csv_formula_secret_redaction_and_bagit_tamper(self, tmp_path):
        import json
        import re
        import shutil
        import subprocess
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import DigitalDoubleSpec, ProductionBundle
        from omni_director.telemetry import RuntimeTelemetry, verify_bundle_checksums
        from omni_director.tools.html_compiler import compile_storyboard_html
        from omni_director.tools.lidar_photogrammetry import export_volumetric_scan_bundle
        from omni_director.tools.picture_car_logistics import export_picture_car_bundle

        bible = get_preset_bible("ikea-asmr").model_copy(deep=True)

        # 1. Color palette XSS & VP badge XSS + script breakout injection
        bible.color_palette = [
            "#00F0FF",
            "red;background:url(javascript:alert(1))",
            "#123456' onclick='alert(1)",
        ]
        vp_obj = getattr(bible.scenes[0], "virtual_production", None) or getattr(bible, "virtual_production", None)
        if vp_obj is not None:
            vp_obj.stage_name = '<script>alert("vp_xss")</script>'
        bible.master_picture_car.roadblock_itc.permit_authority = '=CMD|" /C calc"!A0 </script><!-- xss'
        bible.scenes[0].picture_car_spec.towing_payload.tow_vehicle_model = " \t+SUM(1,1)"
        bible.scenes[0].picture_car_spec.towing_payload.trailer_type = "\r@IMPORTXML('http://evil')"
        bible.scenes[0].volumetric_scan_spec.lidar_pulse.scanner_model = "-2+2</script><!--"
        bible.scenes[0].volumetric_scan_spec.digital_doubles = [
            DigitalDoubleSpec(
                subject_id="=HYPERLINK(\"http://evil\")",
                subject_name=" \t=1+1",
                consent_linked=True,
            )
        ]

        # 2. CSV formula neutralization across all 4 new CSV artifacts
        adv_dir = tmp_path / "adv_bundle"
        pc_out = export_picture_car_bundle(bible, adv_dir)
        vol_out = export_volumetric_scan_bundle(bible, adv_dir)
        with pc_out["trailer_load_csv"].open("r", encoding="utf-8", newline="") as fh:
            load_csv = fh.read()
        assert "' \t+SUM(1,1)" in load_csv
        assert "'\r@IMPORTXML" in load_csv
        density_csv = vol_out["point_cloud_csv"].read_text(encoding="utf-8")
        assert "'-2+2" in density_csv
        dd_csv = vol_out["digital_double_csv"].read_text(encoding="utf-8")
        assert "'=HYPERLINK" in dd_csv
        assert "' \t=1+1" in dd_csv

        # 3. HTML XSS sanitization (color palette, VP badge, v233 script payload) & node --check
        bundle = ProductionBundle(
            bible=bible,
            storyboard_html_path=str(adv_dir / "storyboard_preview.html"),
            bundle_json_path=str(adv_dir / "production_bundle.json"),
        )
        (adv_dir / "production_bundle.json").write_text(bundle.model_dump_json(indent=2), encoding="utf-8")
        html = compile_storyboard_html(bundle, adv_dir).read_text(encoding="utf-8")
        for style_val in re.findall(r'style="([^"]*)"', html):
            assert "javascript:alert(1)" not in style_val, f"XSS leaked into style attr: {style_val}"
        for onclick_val in re.findall(r'onclick="([^"]*)"', html):
            assert "alert(1)" not in onclick_val, f"XSS leaked into onclick attr: {onclick_val}"
        swatch_divs = re.findall(r'<div class="swatch-box"[^>]*>.*?</div>', html, re.DOTALL)
        assert len(swatch_divs) == 3
        for sw in swatch_divs:
            assert "javascript:alert(1)" not in sw
            assert "onclick='alert(1)" not in sw
        assert '<script>alert("vp_xss")</script>' not in html
        scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, re.DOTALL)
        joined_scripts = "\n".join(scripts)
        assert "calc\"!A0 </script><!-- xss" not in joined_scripts
        node_bin = shutil.which("node")
        if node_bin:
            js_path = tmp_path / "adv_v233.js"
            js_path.write_text(joined_scripts, encoding="utf-8")
            res = subprocess.run([node_bin, "--check", str(js_path)], capture_output=True, text=True)
            assert res.returncode == 0, f"node --check failed: {res.stderr}"

        # 4. Telemetry redaction preserves SAFE tokens while scrubbing secrets, & BagIt tamper detection
        tel = RuntimeTelemetry(project_title="Adversarial v233")
        tel.metadata.update({
            "picture_car_token": bible.master_picture_car.picture_car_token,
            "volumetric_scan_token": bible.master_volumetric_scan.volumetric_scan_token,
            "api_key": "AIzaSySecretKey1234567890123456789012",
        })
        tel.write_manifest(adv_dir)
        tel_json = json.loads((adv_dir / "telemetry.json").read_text(encoding="utf-8"))
        assert tel_json["metadata"]["picture_car_token"] == bible.master_picture_car.picture_car_token
        assert tel_json["metadata"]["volumetric_scan_token"] == bible.master_volumetric_scan.volumetric_scan_token
        assert "AIzaSySecretKey" not in json.dumps(tel_json)

        # 5. Adversary regression checks: real non-stub HUD state synthesis, benign CSV preservation,
        #    zero duplicate keydown listener in html_hud_v233.py, and non-trapping modal focus restoration
        from omni_director.tools import html_hud_v233

        pic_state = html_hud_v233.synthesize_v233_picture_car_state(bible)
        assert pic_state["picture_car_token"] == bible.master_picture_car.picture_car_token
        assert len(pic_state["scenes"]) == len(bible.scenes)
        assert pic_state["convoy_max_speed_mps"] == round(bible.master_picture_car.convoy_max_speed_mps, 2)

        vol_state = html_hud_v233.synthesize_v233_volumetric_scan_state(bible)
        assert vol_state["volumetric_scan_token"] == bible.master_volumetric_scan.volumetric_scan_token
        assert len(vol_state["scenes"]) == len(bible.scenes)
        assert vol_state["lidar_mean_density_m2"] == round(bible.master_volumetric_scan.lidar_mean_density_m2, 1)

        # Benign leading spaces preserved while formula injection neutralized
        assert html_hud_v233._sanitize_csv_cell("   Shot 1") == "   Shot 1"
        assert html_hud_v233._sanitize_csv_cell("  =SUM(1,1)") == "'  =SUM(1,1)"
        assert html_hud_v233._sanitize_csv_cell("\t+1") == "'\t+1"

        # No competing duplicate keydown listener inside html_hud_v233.py & opener focus guard present
        hud_js = html_hud_v233.build_v233_hud_js(pic_state, vol_state)
        assert "addEventListener('keydown'" not in hud_js
        assert "_v233IsInsideV233Modal" in hud_js
        assert "window._v233Initialized" in hud_js

        ok_before, msg_before = verify_bundle_checksums(adv_dir)
        assert ok_before is True, f"Expected clean checksum verification, got: {msg_before}"
        # Tamper with picture_car_manifest.json -> checksum verification must fail closed
        pc_out["picture_car_json"].write_text('{"tampered": true}', encoding="utf-8")
        ok_after, msg_after = verify_bundle_checksums(adv_dir)
        assert ok_after is False and any("picture_car_manifest.json" in m for m in (msg_after if isinstance(msg_after, list) else [str(msg_after)]))

    def test_v233_adversarial_video_model_matrix_gate_and_action_beat_copy_safety(self, tmp_path):
        from omni_director.agents.council import ProductCouncilOrchestrator
        from omni_director.presets import get_preset_bible
        from omni_director.schemas import ActionBeatSpec, ProductionBundle
        from omni_director.tools.html_compiler import compile_storyboard_html

        # ActionBeatSpec copy/re-validation safety (PM strategist cross-cutting fix)
        beat = ActionBeatSpec(
            beat_index=1,
            timestamp="0:00-0:04",
            description="Carbon-fiber tracking arm glides past hero coupe with tactile tire hum",
        )
        beat_copy = ActionBeatSpec.model_validate(beat)
        assert beat_copy.beat_index == beat.beat_index
        assert beat_copy.timestamp == beat.timestamp
        assert beat_copy.description == beat.description

        # Positive 2026 video model assertion in council FDE review
        bible = get_preset_bible("ikea-asmr")
        bundle = ProductionBundle(
            bible=bible,
            storyboard_html_path=str(tmp_path / "storyboard_preview.html"),
            bundle_json_path=str(tmp_path / "production_bundle.json"),
        )
        compile_storyboard_html(bundle, tmp_path)
        bundle.telemetry = {"models": {"video_model": "unapproved-rogue-video-0.9"}}
        rep_bad = ProductCouncilOrchestrator().audit(bundle, output_dir=tmp_path)
        fde_bad = rep_bad.persona_reviews["council-fde"]
        assert any(
            "gemini-omni-1.1-flash-preview" in f.message
            for f in fde_bad.findings
            if f.severity.value in ("critical", "high", "medium")
        )
