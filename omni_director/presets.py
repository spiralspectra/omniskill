
import hashlib
import json
import logging
import math
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union

logger = logging.getLogger("omni_director.presets")

from omni_director.schemas import (
    AcousticMaterialType,
    AcousticRoomImpulseResponse,
    ActionBeatSpec,
    AicpLineItemSpec,
    AicpSectionCode,
    AicpTopSheetSummarySpec,
    AnamorphicSqueeze,
    AscMhlHashEntry,
    AscMhlManifestSpec,
    AspectRatio,
    AttentionPlatformBenchmarkEnum,
    AudioBridgeType,
    AudioStemMixerSpec,
    AudioTurnoverFormatEnum,
    BrandGuidelineRuleSpec,
    BrandRuleCategoryEnum,
    BrandSafetySeverityEnum,
    BroadcastLoudnessStandard,
    BroadcastTraffickingSlateSpec,
    C2paActionType,
    C2paAssertionActionSpec,
    C2paIngredientSpec,
    CameraAxisPlacement,
    CharacterTurnaroundSpec,
    ClapperSlateSpec,
    ClearanceRecordSpec,
    ClearanceStatus,
    ColorLookPreset,
    ColorLookSpec,
    ColorVolumeGamut,
    CommercialDomain,
    CraftCameraSpec,
    CrewLaborTier,
    CryptomatteManifestSpec,
    CutdownFormatType,
    DcoPlatformTargetEnum,
    DeliverableAspectRatio,
    DeliveryReframeManifestSpec,
    DiegeticSonicSpec,
    DmxLightingFixture,
    DolbyAtmosBedFormat,
    DomainArchetype,
    DomainDofSpec,
    DomainLutSpec,
    DroneFlightPathSpec,
    DroneRigType,
    EditorialCutType,
    FilmGaugeFormat,
    FilmStockManufacturer,
    FilmStockSpec,
    FilterTraySizeEnum,
    FlightWaypointGPS,
    GateWeavePhysicsSpec,
    GimbalOrientationSpec,
    GrainPhysicsSpec,
    GuildSignatoryUnionEnum,
    HalationPhysicsSpec,
    HdrMasteringDisplaySpec,
    HdrMetadataSpec,
    HdrTransferFunction,
    HmuContinuityStateEnum,
    InterSceneCutCheckSpec,
    LedWallGeometry,
    LightingRigSpec,
    LikenessConsentStatus,
    LoudnessComplianceSpec,
    MarkerColorTag,
    MasterAicpBidSpec,
    MasterBgmSpec,
    MasterBroadcastQcSpec,
    MasterC2paProvenanceSpec,
    MasterClientReviewSpec,
    MasterContinuityBlockingSpec,
    MasterEnvironmentSpec,
    MasterProductionBible,
    MasterProductionSlateSpec,
    MasterSafetyRiskSpec,
    MasterStripboardScheduleSpec,
    MilestoneTrancheEnum,
    MocoRigSpec,
    MotionControlRigType,
    NanoBananaReference,
    OpticalLensSpec,
    PackshotAngleZoneEnum,
    PackshotSurfaceShaderEnum,
    PostSuiteTypeEnum,
    PracticalSfxTriggerModeEnum,
    PseFlashCheckSpec,
    QcVerdictStatus,
    ReframePanMode,
    RegimeType,
    ReviewAnnotationSpec,
    ReviewApprovalStatus,
    ReviewerRole,
    ReviewPinCoordinate,
    RiskSeverityLevel,
    SafetyHazardCategory,
    SafetyHazardControlSpec,
    SafetySignoffStatus,
    SaliencyFocusZoneEnum,
    SceneBlockingSpec,
    SceneC2paProvenanceSpec,
    ScenePromptSpec,
    SceneQcProfileSpec,
    SceneReframeSpec,
    SceneReviewSignoffSpec,
    SceneSafetyRiskSpec,
    ScreenDirection,
    ScriptBreakdownSheet,
    SensorFormat,
    ShotScaleSize,
    Smpte12MTimecodeSpec,
    SocialDeliveryPlatform,
    SolarEphemerisSpec,
    SpatialAudioObjectSpec,
    SpatialAudioSoundfieldSpec,
    SpatialCoordinate3D,
    SpeedRampCurveSpec,
    SpeedRampMode,
    StageBlockingEntity,
    StandbyMedicalAndEmergencySpec,
    StemChannelStrip,
    StemType,
    StoryboardLayerRoleEnum,
    StorytellingMode,
    StuntDisciplineEnum,
    SyntheticDisclosureTier,
    TalentContractCategoryEnum,
    TalentLikenessRecordSpec,
    TaxIncentiveJurisdictionEnum,
    TemporalArtifactRiskEnum,
    ToneMappingOperator,
    TrafficDestinationEnum,
    VfxComplexityTierEnum,
    VfxCompositingManifestSpec,
    VfxLayerChannelSpec,
    VfxRenderPassType,
    VirtualProductionStageSpec,
    VocalRegisterEnum,
    WindDriftVectorSpec,
)

DOMAIN_PRIORITY: List[str] = [
    "automotive_robotics",
    "culinary_asmr",
    "luxury_fashion",
    "kinetic_action",
    "tech_hardware",
    "architectural_sanctuary",
]

DOMAIN_ARCHETYPES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "keywords": [
            "vehicle", "vehicles", "drone", "drones", "robot", "robotics", "hypercar", "hypercars", "car", "cars",
            "motorsport", "motorsports", "motorcycle", "motorcycles", "pursuit", "engine", "chassis", "autonomous",
            "telemetry", "hydraulic", "suspension", "carbon fiber", "speedway", "racing", "supercar", "drivetrain"
        ],
        "default_camera": "Russian Arm 28mm Anamorphic with dynamic low-angle tracking",
        "camera_rigs": [
            "Russian Arm 28mm Anamorphic with dynamic low-angle tracking",
            "Technocrane 35mm Prime tracking lateral drift arc",
        ],
        "default_focal_length": 28,
        "default_lighting": "Cool 6500K high-contrast industrial LED with sharp metallic rim highlights",
        "default_character": {
            "name": "Lead Test Pilot / Telematics Specialist",
            "silhouette": "Aerodynamic high-speed racing posture with locked kinetic poise",
            "wardrobe_polarity": "Matte graphite fire-retardant racing suit with reflective telemetry piping",
            "movement_signature": "Instantaneous micrometric steering corrections and decisive torque control",
        },
        "default_invariants": [
            "Carbon fiber aerodynamic chassis maintains unyielding physical rigidity",
            "Wet tarmac surface reflects neon horizon with true raytraced consistency"
        ],
        "default_foley": [
            "High-torque electric motor whine",
            "Tire friction on slick asphalt",
            "Pneumatic valve hiss",
            "Mechanical robotic servo snaps"
        ],
        "default_bpm": 130,
        "default_key": "F Minor",
        "default_bgm_genre": "Industrial Electronic & Cybernetic Kinetic Score",
        "color_palette": ["#0B0E14", "#00F0FF", "#FF3B30", "#8E8E93"],
        "regime": RegimeType.REGIME_2_KINETIC,
        "color_look_preset": ColorLookPreset.BLEACH_BYPASS_SILVER,
        "speed_ramp_mode": SpeedRampMode.SNAP_FREEZE_RESUME,
        "default_shutter_angle": 90.0,
        "default_stem_levels": {
            "dialogue": {"gain_db": 0.0, "target_lufs": -18.0},
            "foley": {"gain_db": 2.0, "target_lufs": -18.0},
            "ambience": {"gain_db": -3.0, "target_lufs": -24.0},
            "music": {"gain_db": -2.0, "target_lufs": -18.0},
        },
        "optical_lens": {
            "sensor_format": SensorFormat.ARRI_LF,
            "anamorphic_squeeze": 1.8,
            "focal_length_mm": 28,
            "aperture_t_stop": 2.0,
            "lens_series": "ARRI Rental DNA Anamorphic",
            "bokeh_characteristic": "oval horizontal streak anamorphic flare",
            "chromatic_aberration": "controlled blue lateral chromatic fringing",
            "distortion_profile": "barrel 1.2% anamorphic edge compression",
        },
        "dof_spec": DomainDofSpec(
            focus_style="Dynamic deep focus",
            aperture_t_stop=5.6,
            focal_length_mm=24,
            iris_geometry="circular iris",
            depth_character="hyperfocal tracking",
            description="Dynamic deep focus (T5.6, 24mm, circular iris, hyperfocal tracking)",
        ),
        "lut_spec": DomainLutSpec(
            lut_name="Teal & Orange high-velocity metallic",
            film_emulation="teal_and_orange_metallic",
            grid_size=33,
            format=".cube",
            cube_filename="teal_orange_metallic_33x33.cube",
            description="Teal & Orange high-velocity metallic 33x33 .cube",
        ),
    },
    "culinary_asmr": {
        "keywords": [
            "food", "coffee", "matcha", "cooking", "beverage", "kitchen", "culinary", "chef", "sizzle",
            "caramelization", "knife", "ingredient", "recipe", "baking", "espresso", "dining", "texture",
            "crunch", "taste", "flavor", "dough", "tea", "asmr", "whisk", "gastronomy", "pour", "plate",
            "roast", "brew", "steam", "cocktail"
        ],
        "default_camera": "100mm Macro Probe Lens with micro-fluidic pan and tilt",
        "camera_rigs": [
            "100mm Macro Probe Lens with micro-fluidic pan and tilt",
            "50mm Overhead Top-Down Rig with locked vertical axis",
        ],
        "default_focal_length": 100,
        "default_lighting": "Warm 3200K tungsten backlight emphasizing surface steam and glistening oils",
        "default_character": {
            "name": "Master Artisanal Chef / Tea Master",
            "silhouette": "Minimalist focused posture with steady hands and rolled linen sleeves",
            "wardrobe_polarity": "Unbleached raw natural linen apron over matte charcoal tunic",
            "movement_signature": "Deliberate, rhythmic, micro-fluidic hand gestures with zero tremor",
        },
        "default_invariants": [
            "Handmade ceramic vessel lip retains exact physical geometry",
            "Natural hinoki cedar countertop surface grain remains mechanically rigid"
        ],
        "default_foley": [
            "Crisp blade cutting through textured crust",
            "Gentle butter sizzle in cast iron",
            "Tactile ceramic clink",
            "Subtle simmering bubble pops"
        ],
        "default_bpm": 68,
        "default_key": "C Major",
        "default_bgm_genre": "Intimate Acoustic & Organic Ambient ASMR",
        "color_palette": ["#1C1917", "#D97706", "#F59E0B", "#FEF3C7"],
        "regime": RegimeType.REGIME_2_KINETIC,
        "color_look_preset": ColorLookPreset.KODAK_5219_VISION3,
        "speed_ramp_mode": SpeedRampMode.DECELERATION_IMPACT,
        "default_shutter_angle": 180.0,
        "default_stem_levels": {
            "dialogue": {"gain_db": 0.0, "target_lufs": -18.0},
            "foley": {"gain_db": 2.5, "target_lufs": -20.0},
            "ambience": {"gain_db": -4.0, "target_lufs": -26.0},
            "music": {"gain_db": -4.0, "target_lufs": -22.0},
        },
        "optical_lens": {
            "sensor_format": SensorFormat.FULL_FRAME,
            "anamorphic_squeeze": 1.0,
            "focal_length_mm": 100,
            "aperture_t_stop": 2.8,
            "lens_series": "Zeiss Supreme 100mm Macro Prime",
            "bokeh_characteristic": "buttery circular 9-blade macro falloff",
            "chromatic_aberration": "apochromatic zero-dispersion fluorite",
            "distortion_profile": "zero geometric distortion rectilinear",
        },
        "dof_spec": DomainDofSpec(
            focus_style="Macro shallow focus",
            aperture_t_stop=1.4,
            focal_length_mm=100,
            iris_geometry="nonagonal iris",
            depth_character="razor-thin DoF",
            description="Macro shallow focus (T1.4, 100mm, nonagonal iris, razor-thin DoF)",
        ),
        "lut_spec": DomainLutSpec(
            lut_name="Warm Kodak 5219 Vision3 emulation",
            film_emulation="kodak_5219_vision3",
            grid_size=33,
            format=".cube",
            cube_filename="kodak_5219_vision3_33x33.cube",
            description="Warm Kodak 5219 Vision3 emulation 33x33 .cube",
        ),
    },
    "luxury_fashion": {
        "keywords": [
            "fashion", "runway", "cosmetics", "perfume", "couture", "jewelry", "model", "models", "haute",
            "makeup", "velvet", "silk", "wardrobe", "strut", "editorial", "beauty", "lipstick", "fragrance",
            "vogue", "glamour", "apparel", "luxury", "monogram", "flagship"
        ],
        "default_camera": "50mm Prime on Steadicam Ultra with gentle vertical float",
        "camera_rigs": [
            "50mm Prime on Steadicam Ultra with gentle vertical float",
            "85mm Portrait Prime tracking eye-level beauty framing",
        ],
        "default_focal_length": 50,
        "default_lighting": "5600K diffused commercial beauty illumination with reflective mirror bounce",
        "default_character": {
            "name": "Haute Couture Runway Model",
            "silhouette": "Statuesque architectural posture with dynamic high-fashion stride",
            "wardrobe_polarity": "Sculptural black velvet evening coat with structured iridescent silk lapels",
            "movement_signature": "Fluid, confident, momentum-conserving runway cadence",
        },
        "default_invariants": [
            "Haute couture garment maintains structural textile tension and crisp drape",
            "Polished runway mirror floor reflects silhouettes with optical clarity"
        ],
        "default_foley": [
            "Rhythmic stiletto heel clicks on polished marble",
            "Crisp textile rustle of silk taffeta",
            "Metallic snap of luxury compact",
            "Subtle perfume atomizer mist spray"
        ],
        "default_bpm": 118,
        "default_key": "A Minor",
        "default_bgm_genre": "Deep House Runway & Parisian Haute Couture Pulse",
        "color_palette": ["#09090B", "#F43F5E", "#E2E8F0", "#D4AF37"],
        "regime": RegimeType.REGIME_2_KINETIC,
        "color_look_preset": ColorLookPreset.FUJI_ETERNA_500T,
        "speed_ramp_mode": SpeedRampMode.PULSE_TIME_DILATION,
        "default_shutter_angle": 180.0,
        "default_stem_levels": {
            "dialogue": {"gain_db": 0.0, "target_lufs": -18.0},
            "foley": {"gain_db": 0.0, "target_lufs": -20.0},
            "ambience": {"gain_db": -3.0, "target_lufs": -24.0},
            "music": {"gain_db": 1.0, "target_lufs": -16.0},
        },
        "optical_lens": {
            "sensor_format": SensorFormat.ARRI_LF,
            "anamorphic_squeeze": 1.5,
            "focal_length_mm": 50,
            "aperture_t_stop": 1.8,
            "lens_series": "Cooke Anamorphic /i Full Frame Plus",
            "bokeh_characteristic": "creamy organic Cooke look with subtle oval flares",
            "chromatic_aberration": "delicate warm axial flare roll-off",
            "distortion_profile": "subtle pincushion 0.4% flattering portrait geometry",
        },
        "dof_spec": DomainDofSpec(
            focus_style="Anamorphic shallow portraiture",
            aperture_t_stop=1.8,
            focal_length_mm=85,
            iris_geometry="2x oval bokeh",
            depth_character="rack-focus",
            description="Anamorphic shallow portraiture (T1.8, 85mm, 2x oval bokeh, rack-focus)",
        ),
        "lut_spec": DomainLutSpec(
            lut_name="Bleach Bypass Silver high-contrast",
            film_emulation="bleach_bypass_silver",
            grid_size=33,
            format=".cube",
            cube_filename="bleach_bypass_silver_33x33.cube",
            description="Bleach Bypass Silver high-contrast 33x33 .cube",
        ),
    },
    "kinetic_action": {
        "keywords": [
            "sport", "sports", "running", "martial arts", "parkour", "athletics", "dance", "athlete",
            "jump", "boxing", "climbing", "kick", "sprint", "workout", "fitness", "dynamic movement",
            "stunt", "acrobatic", "action", "kinetic", "velocity", "aerodynamic", "speed", "agility", "impact"
        ],
        "default_camera": "High-Speed Wire Rig with 24mm Ultra-Wide lens and zero horizon roll",
        "camera_rigs": [
            "High-Speed Wire Rig with 24mm Ultra-Wide lens and zero horizon roll",
            "Cable-Cam 35mm Prime following ballistic trajectory",
        ],
        "default_focal_length": 24,
        "default_lighting": "Dynamic high-noon direct daylight with deep hard directional shadows",
        "default_character": {
            "name": "Elite Parkour / Calisthenics Athlete",
            "silhouette": "Athletic minimalist silhouette with sharp aerodynamic contours",
            "wardrobe_polarity": "Matte black performance composite with high-visibility amber accents",
            "movement_signature": "Explosive, decisive, momentum-conserving kinetic vaults and landings",
        },
        "default_invariants": [
            "Reinforced concrete ledge structure remains completely unyielding",
            "Friction contact point exhibits micro-surface dust without floating"
        ],
        "default_foley": [
            "Athletic shoe sole squeak and ground impact",
            "Heavy synchronized breath cadence",
            "Wind rush over aerodynamic limbs",
            "Resonant physical force transfer thud"
        ],
        "default_bpm": 140,
        "default_key": "E Minor",
        "default_bgm_genre": "High-Velocity Orchestral Breakbeat & Hybrid Trap",
        "color_palette": ["#18181B", "#22C55E", "#3B82F6", "#FAFAFA"],
        "regime": RegimeType.REGIME_2_KINETIC,
        "color_look_preset": ColorLookPreset.TEAL_AND_ORANGE_BLOCKBUSTER,
        "speed_ramp_mode": SpeedRampMode.ACCELERATION_BURST,
        "default_shutter_angle": 180.0,
        "default_stem_levels": {
            "dialogue": {"gain_db": 0.0, "target_lufs": -18.0},
            "foley": {"gain_db": 2.0, "target_lufs": -18.0},
            "ambience": {"gain_db": -3.0, "target_lufs": -24.0},
            "music": {"gain_db": 1.0, "target_lufs": -16.0},
        },
        "optical_lens": {
            "sensor_format": SensorFormat.IMAX_70MM,
            "anamorphic_squeeze": 1.33,
            "focal_length_mm": 35,
            "aperture_t_stop": 2.0,
            "lens_series": "Panavision Ultra Vista Large Format",
            "bokeh_characteristic": "dynamic wide-angle elliptical focus falloff",
            "chromatic_aberration": "apochromatic high-contrast edge rendering",
            "distortion_profile": "low-dispersion edge compression 0.8%",
        },
        "dof_spec": DomainDofSpec(
            focus_style="Wide action depth",
            aperture_t_stop=4.0,
            focal_length_mm=35,
            iris_geometry="octagonal iris",
            depth_character="fast focus pull",
            description="Wide action depth (T4.0, 35mm, octagonal iris, fast focus pull)",
        ),
        "lut_spec": DomainLutSpec(
            lut_name="High-contrast Fuji Eterna dynamic",
            film_emulation="fuji_eterna_dynamic",
            grid_size=33,
            format=".cube",
            cube_filename="fuji_eterna_dynamic_33x33.cube",
            description="High-contrast Fuji Eterna dynamic 33x33 .cube",
        ),
    },
    "tech_hardware": {
        "keywords": [
            "semiconductor", "semiconductors", "smartphone", "smartphones", "laptop", "laptops", "cnc aluminum",
            "aluminum", "optics", "wearables", "wearable", "hardware", "chip", "silicon", "circuit", "processor",
            "device", "gadget", "anodized", "microchip", "chassis", "motherboard", "cleanroom", "quantum",
            "nanoscale", "etching", "wafer", "pcb", "transistor", "fabrication"
        ],
        "default_camera": "CNC Motion Control Arm with 85mm Macro Prime and laser-guided rack focus",
        "camera_rigs": [
            "CNC Motion Control Arm with 85mm Macro Prime and laser-guided rack focus",
            "Telecentric 100mm Inspection Rig with zero optical distortion",
        ],
        "default_focal_length": 85,
        "default_lighting": "Cleanroom 5000K pure white illumination with razor-thin linear specular highlights",
        "default_character": {
            "name": "Cleanroom Nanotech Systems Engineer",
            "silhouette": "Methodical ergonomic posture inside sterile cleanroom envelope",
            "wardrobe_polarity": "Cleanroom white Gore-Tex antistatic suit with matte sapphire visor",
            "movement_signature": "Micrometric, steady-handed vacuum wand positioning with sub-millimeter precision",
        },
        "default_invariants": [
            "Silicon wafer mirror finish reflects sterile yellow lithography lighting",
            "CNC unibody chamfered edges retain micron-level geometric tolerance"
        ],
        "default_foley": [
            "Precision magnetic latch click",
            "Anodized aluminum bevel contact",
            "Subtle ultrasonic cleanroom hum",
            "Haptic motor vibration pulse"
        ],
        "default_bpm": 110,
        "default_key": "D Minor",
        "default_bgm_genre": "Minimalist Glitch & Micro-Acoustic Electronic Pulse",
        "color_palette": ["#030712", "#38BDF8", "#94A3B8", "#F8FAFC"],
        "regime": RegimeType.REGIME_2_KINETIC,
        "color_look_preset": ColorLookPreset.REC709_NEUTRAL,
        "speed_ramp_mode": SpeedRampMode.CONSTANT_REALTIME,
        "default_shutter_angle": 180.0,
        "default_stem_levels": {
            "dialogue": {"gain_db": 0.0, "target_lufs": -18.0},
            "foley": {"gain_db": 0.5, "target_lufs": -20.0},
            "ambience": {"gain_db": -4.0, "target_lufs": -26.0},
            "music": {"gain_db": -2.0, "target_lufs": -18.0},
        },
        "optical_lens": {
            "sensor_format": SensorFormat.FULL_FRAME,
            "anamorphic_squeeze": 1.0,
            "focal_length_mm": 85,
            "aperture_t_stop": 2.8,
            "lens_series": "Leitz Prime Apochromatic Macro Rig",
            "bokeh_characteristic": "razor-sharp clean telecentric falloff",
            "chromatic_aberration": "zero chromatic fringing under lithography lighting",
            "distortion_profile": "zero geometric distortion 0.05%",
        },
        "dof_spec": DomainDofSpec(
            focus_style="Cleanroom macro isolation",
            aperture_t_stop=2.0,
            focal_length_mm=90,
            iris_geometry="nonagonal iris",
            depth_character="tight CoC",
            description="Cleanroom macro isolation (T2.0, 90mm, nonagonal iris, tight CoC)",
        ),
        "lut_spec": DomainLutSpec(
            lut_name="Neutral surgical Rec.709 cold precision",
            film_emulation="rec709_cold_precision",
            grid_size=33,
            format=".cube",
            cube_filename="rec709_cold_precision_33x33.cube",
            description="Neutral surgical Rec.709 cold precision 33x33 .cube",
        ),
    },
    "architectural_sanctuary": {
        "keywords": [
            "architecture", "interior", "furniture", "brutalist", "home", "pavilion", "sanctuary",
            "building", "concrete", "travertine", "limestone", "space", "facade", "gallery", "atrium",
            "minimalist living", "structure", "courtyard", "zen", "residence", "sculpture"
        ],
        "default_camera": "24mm Tilt-Shift Prime on heavy hydraulic dolly with perspective control",
        "camera_rigs": [
            "24mm Tilt-Shift Prime on heavy hydraulic dolly with perspective control",
            "Slow Motion 35mm Dolly along central reflecting pool",
        ],
        "default_focal_length": 24,
        "default_lighting": "Low-angle golden hour sunlight casting geometric window shadows through dust motes",
        "default_character": {
            "name": "Resident Spatial Architect / Meditator",
            "silhouette": "Serene contemplative silhouette framed by monumental spatial geometry",
            "wardrobe_polarity": "Monochrome architectural linen tunic in warm ecru and charcoal",
            "movement_signature": "Calm, deliberate pacing along cardinal spatial axes",
        },
        "default_invariants": [
            "Monolithic board-formed concrete walls remain immovable and textured",
            "Travertine stone floor slabs maintain continuous geometric perspective"
        ],
        "default_foley": [
            "Acoustic reverberation in tall stone hall",
            "Subtle distant wind through bamboo atrium",
            "Soft leather creak on timber seat",
            "Gentle water fountain trickle"
        ],
        "default_bpm": 60,
        "default_key": "G Major",
        "default_bgm_genre": "Neo-Classical Piano & Spatial Drone Sanctuary",
        "color_palette": ["#1C1917", "#78716C", "#D6D3D1", "#E7E5E4"],
        "regime": RegimeType.REGIME_1_ATMOSPHERIC,
        "color_look_preset": ColorLookPreset.REC709_NEUTRAL,
        "speed_ramp_mode": SpeedRampMode.CONSTANT_REALTIME,
        "default_shutter_angle": 180.0,
        "default_stem_levels": {
            "dialogue": {"gain_db": 0.0, "target_lufs": -18.0},
            "foley": {"gain_db": -2.0, "target_lufs": -24.0},
            "ambience": {"gain_db": -1.0, "target_lufs": -22.0},
            "music": {"gain_db": -2.0, "target_lufs": -18.0},
        },
        "optical_lens": {
            "sensor_format": SensorFormat.ARRI_LF,
            "anamorphic_squeeze": 1.0,
            "focal_length_mm": 24,
            "aperture_t_stop": 4.0,
            "lens_series": "ARRI Signature Prime Tilt-Shift Perspective Rig",
            "bokeh_characteristic": "pristine planar depth with zero field curvature",
            "chromatic_aberration": "zero-dispersion apochromatic glass",
            "distortion_profile": "perspective-corrected rectilinear 0.1%",
        },
        "dof_spec": DomainDofSpec(
            focus_style="Panoramic deep focus",
            aperture_t_stop=8.0,
            focal_length_mm=18,
            iris_geometry="circular iris",
            depth_character="infinite far limit",
            description="Panoramic deep focus (T8.0, 18mm, circular iris, infinite far limit)",
        ),
        "lut_spec": DomainLutSpec(
            lut_name="Verdant warm daylight organic",
            film_emulation="verdant_warm_daylight",
            grid_size=33,
            format=".cube",
            cube_filename="verdant_warm_daylight_33x33.cube",
            description="Verdant warm daylight organic 33x33 .cube",
        ),
    },
}


def classify_brief_domain(brief_text: str) -> str:
    """Classifies a user creative brief into one of 6 commercial domain archetypes."""
    clean_text = brief_text.lower()
    scores: Dict[str, int] = {}

    for domain in DOMAIN_PRIORITY:
        data = DOMAIN_ARCHETYPES[domain]
        count = 0
        for kw in data["keywords"]:
            pattern = r"\b" + re.escape(kw) + r"\b"
            matches = re.findall(pattern, clean_text)
            count += len(matches)
        scores[domain] = count

    max_score = max(scores.values()) if scores else 0
    if max_score == 0:
        return "architectural_sanctuary"

    for domain in DOMAIN_PRIORITY:
        if scores.get(domain, 0) == max_score:
            return domain

    return "architectural_sanctuary"


from omni_director.tools.aicp_budget import calculate_aicp_top_sheet
from omni_director.tools.clapper_slate import (
    calculate_smpte12m_frames,
    format_smpte12m_timecode,
)
from omni_director.tools.drone_flight import (
    format_drone_flight_prompt_token,
    synthesize_default_drone_flight,
)
from omni_director.tools.color_grade import get_preset_color_look
from omni_director.tools.lighting_rig import synthesize_default_lighting_rig
from omni_director.tools.moco_kinematics import synthesize_default_moco_rig
from omni_director.tools.optical_lens import calculate_hyperfocal_distance, calculate_sensor_fov
from omni_director.tools.spatial_audio import calculate_eyring_rt60, calculate_sabine_rt60
from omni_director.tools.speed_ramp import synthesize_speed_ramp_curve
from omni_director.tools.stripboard_scheduler import (
    extract_script_breakdown_sheet,
    generate_stripboard_schedule,
)
from omni_director.tools.vfx_compositor import generate_cryptomatte_manifest
from omni_director.tools.virtual_production import synthesize_default_vp_stage
from omni_director.tools.delivery_reframe import (
    calculate_aspect_crop_window,
    format_reframe_prompt_token,
    synthesize_cutdown_versions,
    synthesize_default_reframe_manifest,
    synthesize_default_scene_reframe,
)
from omni_director.tools.broadcast_qc import (
    LOUDNESS_STANDARDS,
    evaluate_scene_pse_safety,
    format_broadcast_qc_prompt_token,
    synthesize_default_broadcast_qc_spec,
    synthesize_default_scene_qc,
    synthesize_rights_clearances,
    validate_loudness_target,
)
from omni_director.tools.continuity_blocking import (
    evaluate_180_axis_and_30_rule,
    format_continuity_prompt_token,
    synthesize_default_continuity_blocking,
    synthesize_scene_blocking,
)
from omni_director.tools.review_notes import (
    compile_review_note_to_delta,
    format_review_prompt_token,
    synthesize_default_client_review,
    synthesize_scene_review_signoff,
)
from omni_director.tools.c2pa_provenance import (
    IPTC_COMPOSITE_ALGORITHMIC_MEDIA,
    IPTC_TRAINED_ALGORITHMIC_MEDIA,
    format_c2pa_prompt_token,
    synthesize_default_c2pa_provenance,
    synthesize_scene_c2pa_provenance,
)
from omni_director.tools.safety_risk import (
    assess_scene_hazards,
    calculate_kinetic_exclusion_zone_m,
    format_safety_prompt_token,
    synthesize_default_safety_risk_spec,
)


def get_domain_color_look(domain: str) -> ColorLookSpec:
    """Retrieves the deterministically mapped ASC CDL color look spec for a commercial domain archetype."""
    archetype = DOMAIN_ARCHETYPES.get(domain, DOMAIN_ARCHETYPES["architectural_sanctuary"])
    preset = archetype.get("color_look_preset", ColorLookPreset.REC709_NEUTRAL)
    return get_preset_color_look(preset)


def get_domain_speed_ramp(domain: str) -> SpeedRampCurveSpec:
    """Retrieves the deterministically mapped speed ramp curve spec for a commercial domain archetype."""
    archetype = DOMAIN_ARCHETYPES.get(domain, DOMAIN_ARCHETYPES["architectural_sanctuary"])
    mode = archetype.get("speed_ramp_mode", SpeedRampMode.CONSTANT_REALTIME)
    shutter = archetype.get("default_shutter_angle", 180.0)
    return synthesize_speed_ramp_curve(mode=mode, shutter_angle_deg=shutter)


def get_domain_audio_mixer(domain: str) -> AudioStemMixerSpec:
    """Retrieves the calibrated 4-stem post-production audio mixer for a commercial domain archetype."""
    archetype = DOMAIN_ARCHETYPES.get(domain, DOMAIN_ARCHETYPES["architectural_sanctuary"])
    stem_levels = archetype.get("default_stem_levels", {})

    channels = {
        "dialogue": StemChannelStrip(
            stem=StemType.DIALOGUE,
            label="Dialogue",
            gain_db=stem_levels.get("dialogue", {}).get("gain_db", 0.0),
            pan=0.0,
            target_lufs=stem_levels.get("dialogue", {}).get("target_lufs", -18.0),
        ),
        "foley": StemChannelStrip(
            stem=StemType.FOLEY,
            label="Foley / SFX",
            gain_db=stem_levels.get("foley", {}).get("gain_db", 0.0),
            pan=0.0,
            target_lufs=stem_levels.get("foley", {}).get("target_lufs", -20.0),
        ),
        "ambience": StemChannelStrip(
            stem=StemType.AMBIENCE,
            label="Room Ambience",
            gain_db=stem_levels.get("ambience", {}).get("gain_db", -3.0),
            pan=0.0,
            target_lufs=stem_levels.get("ambience", {}).get("target_lufs", -24.0),
        ),
        "music": StemChannelStrip(
            stem=StemType.MUSIC,
            label="BGM Score",
            gain_db=stem_levels.get("music", {}).get("gain_db", -2.0),
            pan=0.0,
            target_lufs=stem_levels.get("music", {}).get("target_lufs", -18.0),
        ),
    }
    return AudioStemMixerSpec(
        master_gain_db=0.0,
        master_lufs_target=-23.0,
        channels=channels,
    )


def get_domain_optical_lens(domain: str) -> OpticalLensSpec:
    """Retrieves the calibrated optical lens & sensor framing spec for a commercial domain archetype."""
    archetype = DOMAIN_ARCHETYPES.get(domain, DOMAIN_ARCHETYPES["architectural_sanctuary"])
    lens_data = archetype.get("optical_lens", {})
    if isinstance(lens_data, OpticalLensSpec):
        return lens_data.model_copy(deep=True)

    sensor = lens_data.get("sensor_format", SensorFormat.FULL_FRAME)
    squeeze = lens_data.get("anamorphic_squeeze", 1.0)
    focal = lens_data.get("focal_length_mm", archetype.get("default_focal_length", 35))
    aperture = lens_data.get("aperture_t_stop", 2.8)
    series = lens_data.get("lens_series", "Cooke S4/i Prime")
    bokeh = lens_data.get("bokeh_characteristic", "circular 9-blade buttery falloff")
    ca = lens_data.get("chromatic_aberration", "zero-dispersion apochromatic")
    dist = lens_data.get("distortion_profile", "barrel 0.2% edge compression")

    h_fov, v_fov = calculate_sensor_fov(sensor, focal, squeeze)
    hyper = calculate_hyperfocal_distance(focal, aperture)

    return OpticalLensSpec(
        sensor_format=sensor,
        anamorphic_squeeze=squeeze,
        focal_length_mm=focal,
        aperture_t_stop=aperture,
        lens_series=series,
        bokeh_characteristic=bokeh,
        chromatic_aberration=ca,
        distortion_profile=dist,
        horizontal_fov_deg=h_fov,
        vertical_fov_deg=v_fov,
        hyperfocal_distance_m=hyper,
    )


def get_domain_virtual_production(domain: str) -> VirtualProductionStageSpec:
    """Retrieves the virtual production LED volume stage spec for a commercial domain archetype."""
    archetype = DOMAIN_ARCHETYPES.get(domain, DOMAIN_ARCHETYPES["architectural_sanctuary"])
    vp_data = archetype.get("virtual_production")
    if isinstance(vp_data, VirtualProductionStageSpec):
        return vp_data.model_copy(deep=True)

    stage_name_map = {
        "automotive_robotics": "StageCraft Volume Apex (Automotive Dynamic)",
        "culinary_asmr": "Micro-Acoustic Tabletop Volume Beta",
        "luxury_fashion": "High-CRI Runway Prism Volume Gamma",
        "kinetic_action": "Deep Horseshoe High-Velocity Volume Delta",
        "tech_hardware": "Cleanroom Micron LED Chamber Epsilon",
        "architectural_sanctuary": "Panoramic 180 Cyclorama Volume Zeta",
    }
    stage_name = stage_name_map.get(domain, "StageCraft LED Volume Alpha")
    return synthesize_default_vp_stage(stage_name=stage_name)


def get_domain_moco_rig(domain: str) -> MocoRigSpec:
    """Retrieves the calibrated 6-DOF robotic motion control rig for a commercial domain archetype (PM-FEAT-009)."""
    archetype = DOMAIN_ARCHETYPES.get(domain, DOMAIN_ARCHETYPES["architectural_sanctuary"])
    moco_data = archetype.get("moco_rig")
    if isinstance(moco_data, MocoRigSpec):
        return moco_data.model_copy(deep=True)

    rig_map = {
        "automotive_robotics": (MotionControlRigType.RUSSIAN_ARM, 12.0, 8.5),
        "culinary_asmr": (MotionControlRigType.BOLT_CINEBOT, 3.0, 2.5),
        "luxury_fashion": (MotionControlRigType.TECHNOCRANE, 8.0, 3.5),
        "kinetic_action": (MotionControlRigType.CABLECAM, 15.0, 10.0),
        "tech_hardware": (MotionControlRigType.BOLT_CINEBOT, 4.0, 3.0),
        "architectural_sanctuary": (MotionControlRigType.MOTORIZED_DOLLY, 6.0, 1.5),
    }
    rig_type, track_len, max_vel = rig_map.get(domain, (MotionControlRigType.BOLT_CINEBOT, 6.0, 4.5))
    return synthesize_default_moco_rig(rig_type=rig_type, track_length_meters=track_len, max_velocity_mps=max_vel)


def get_domain_lighting_rig(domain: str) -> LightingRigSpec:
    """Retrieves the calibrated studio lighting rig for a commercial domain archetype (PM-FEAT-010)."""
    archetype = DOMAIN_ARCHETYPES.get(domain, DOMAIN_ARCHETYPES["architectural_sanctuary"])
    lighting_data = archetype.get("lighting_rig")
    if isinstance(lighting_data, LightingRigSpec):
        return lighting_data.model_copy(deep=True)

    return synthesize_default_lighting_rig(style=domain)


def get_domain_dof_spec(archetype: Any) -> DomainDofSpec:
    """Retrieves the calibrated depth of field, aperture T-stop, and optical focus spec for a commercial domain archetype (PM-FEAT-011)."""
    domain_key = "architectural_sanctuary"
    if isinstance(archetype, str):
        domain_key = archetype
    elif isinstance(archetype, dict):
        if "dof_spec" in archetype:
            spec = archetype["dof_spec"]
            if isinstance(spec, DomainDofSpec):
                return spec.model_copy(deep=True)
            if isinstance(spec, dict):
                return DomainDofSpec(**spec)
        for k, v in DOMAIN_ARCHETYPES.items():
            if v is archetype:
                domain_key = k
                break
    elif hasattr(archetype, "master_dof_spec") and getattr(archetype, "master_dof_spec"):
        return getattr(archetype, "master_dof_spec")
    elif hasattr(archetype, "domain_archetype") and getattr(archetype, "domain_archetype"):
        domain_key = getattr(archetype, "domain_archetype")

    arch_data = DOMAIN_ARCHETYPES.get(domain_key, DOMAIN_ARCHETYPES["architectural_sanctuary"])
    dof_data = arch_data.get("dof_spec")
    if isinstance(dof_data, DomainDofSpec):
        return dof_data.model_copy(deep=True)
    if isinstance(dof_data, dict):
        return DomainDofSpec(**dof_data)
    return DomainDofSpec(
        focus_style="Panoramic deep focus",
        aperture_t_stop=8.0,
        focal_length_mm=18,
        iris_geometry="circular iris",
        depth_character="infinite far limit",
        description="Panoramic deep focus (T8.0, 18mm, circular iris, infinite far limit)",
    )


def get_domain_lut_spec(archetype: Any) -> DomainLutSpec:
    """Retrieves the calibrated 3D LUT color science and film stock emulation spec for a commercial domain archetype (PM-FEAT-012)."""
    domain_key = "architectural_sanctuary"
    if isinstance(archetype, str):
        domain_key = archetype
    elif isinstance(archetype, dict):
        if "lut_spec" in archetype:
            spec = archetype["lut_spec"]
            if isinstance(spec, DomainLutSpec):
                return spec.model_copy(deep=True)
            if isinstance(spec, dict):
                return DomainLutSpec(**spec)
        for k, v in DOMAIN_ARCHETYPES.items():
            if v is archetype:
                domain_key = k
                break
    elif hasattr(archetype, "master_lut_spec") and getattr(archetype, "master_lut_spec"):
        return getattr(archetype, "master_lut_spec")
    elif hasattr(archetype, "domain_archetype") and getattr(archetype, "domain_archetype"):
        domain_key = getattr(archetype, "domain_archetype")

    arch_data = DOMAIN_ARCHETYPES.get(domain_key, DOMAIN_ARCHETYPES["architectural_sanctuary"])
    lut_data = arch_data.get("lut_spec")
    if isinstance(lut_data, DomainLutSpec):
        return lut_data.model_copy(deep=True)
    if isinstance(lut_data, dict):
        return DomainLutSpec(**lut_data)
    return DomainLutSpec(
        lut_name="Verdant warm daylight organic",
        film_emulation="verdant_warm_daylight",
        grid_size=33,
        format=".cube",
        cube_filename="verdant_warm_daylight_33x33.cube",
        description="Verdant warm daylight organic 33x33 .cube",
    )


def _default_domain_passes(domain_key: str) -> List[VfxLayerChannelSpec]:
    near = 0.05 if ("culinary" in domain_key or "hardware" in domain_key) else 0.1
    far = 10.0 if ("culinary" in domain_key or "hardware" in domain_key) else (200.0 if ("kinetic" in domain_key or "automotive" in domain_key) else 50.0)
    return [
        VfxLayerChannelSpec(pass_type=VfxRenderPassType.BEAUTY_RGB, channel_name="beauty.RGB", bit_depth="16-bit half float", color_space="ACEScg", description="Final beauty combined render"),
        VfxLayerChannelSpec(pass_type=VfxRenderPassType.DIFFUSE_ALBEDO, channel_name="diffuse.RGB", bit_depth="16-bit half float", color_space="ACEScg", description="Diffuse albedo direct + indirect bounce"),
        VfxLayerChannelSpec(pass_type=VfxRenderPassType.SPECULAR_ROUGHNESS, channel_name="specular.RGB", bit_depth="16-bit half float", color_space="ACEScg", description="Specular gloss reflections and highlights"),
        VfxLayerChannelSpec(pass_type=VfxRenderPassType.SURFACE_NORMALS, channel_name="normals.RGB", bit_depth="16-bit half float", color_space="Raw", description="World space surface normal vectors"),
        VfxLayerChannelSpec(pass_type=VfxRenderPassType.DEPTH_Z_PASS, channel_name="depth.Z", bit_depth="32-bit full float", color_space="Raw", description=f"Linear depth distance ({near}m to {far}m)"),
        VfxLayerChannelSpec(pass_type=VfxRenderPassType.AMBIENT_OCCLUSION, channel_name="ao.RGB", bit_depth="16-bit half float", color_space="Linear sRGB", description="Contact shadow ambient occlusion"),
        VfxLayerChannelSpec(pass_type=VfxRenderPassType.CRYPTOMATTE_OBJECT, channel_name="crypto_object.RGBA", bit_depth="32-bit full float", color_space="Raw", description="Cryptomatte 32-bit object identifier hashes"),
    ]


def get_domain_spatial_audio_spec(archetype: Any) -> SpatialAudioSoundfieldSpec:
    """Retrieves the calibrated 3D spatial audio soundfield and acoustic RIR spec for a commercial domain archetype (PM-FEAT-013)."""
    domain_key = "architectural_sanctuary"
    if isinstance(archetype, str):
        domain_key = archetype
    elif isinstance(archetype, dict):
        if "spatial_audio" in archetype:
            spec = archetype["spatial_audio"]
            if isinstance(spec, SpatialAudioSoundfieldSpec):
                return spec.model_copy(deep=True)
            if isinstance(spec, dict):
                return SpatialAudioSoundfieldSpec(**spec)
        for k, v in DOMAIN_ARCHETYPES.items():
            if v is archetype:
                domain_key = k
                break
    elif hasattr(archetype, "master_spatial_audio") and getattr(archetype, "master_spatial_audio"):
        return getattr(archetype, "master_spatial_audio")
    elif hasattr(archetype, "domain_archetype") and getattr(archetype, "domain_archetype"):
        domain_key = getattr(archetype, "domain_archetype")

    arch_data = DOMAIN_ARCHETYPES.get(domain_key, DOMAIN_ARCHETYPES["architectural_sanctuary"])
    sa_data = arch_data.get("spatial_audio")
    if isinstance(sa_data, SpatialAudioSoundfieldSpec):
        return sa_data.model_copy(deep=True)
    if isinstance(sa_data, dict):
        return SpatialAudioSoundfieldSpec(**sa_data)

    if domain_key == "automotive_robotics":
        return SpatialAudioSoundfieldSpec(
            bed_format=DolbyAtmosBedFormat.BED_7_1_4,
            room_acoustics=AcousticRoomImpulseResponse(
                room_name="High-Speed Raceway Acoustic Envelope",
                room_volume_m3=250.0,
                surface_area_m2=280.0,
                rt60_decay_sec=0.38,
                early_reflections_ms=12.0,
                air_absorption_hf_db_per_m=0.025,
                wall_material=AcousticMaterialType.AUTOMOTIVE_CABIN,
            ),
            audio_objects=[
                SpatialAudioObjectSpec(
                    object_id="obj_chassis_torque_rumble",
                    stem_type=StemType.FOLEY,
                    label="Chassis torque and tire friction rumble",
                    initial_position=SpatialCoordinate3D(azimuth_deg=0.0, elevation_deg=-15.0, distance_meters=2.0, spread_deg=45.0),
                    lfe_send_db=0.0,
                ),
                SpatialAudioObjectSpec(
                    object_id="obj_pursuit_drone_flyby",
                    stem_type=StemType.FOLEY,
                    label="Pursuit chase drone lateral flyby",
                    initial_position=SpatialCoordinate3D(azimuth_deg=-60.0, elevation_deg=15.0, distance_meters=4.5, spread_deg=20.0),
                    trajectory_waypoints=[
                        SpatialCoordinate3D(azimuth_deg=-60.0, elevation_deg=15.0, distance_meters=4.5),
                        SpatialCoordinate3D(azimuth_deg=0.0, elevation_deg=25.0, distance_meters=2.0),
                        SpatialCoordinate3D(azimuth_deg=75.0, elevation_deg=10.0, distance_meters=6.0),
                    ],
                    lfe_send_db=-18.0,
                ),
            ],
            binaural_rendering_enabled=True,
        )
    elif domain_key == "culinary_asmr":
        return SpatialAudioSoundfieldSpec(
            bed_format=DolbyAtmosBedFormat.BINAURAL_HRTF,
            room_acoustics=AcousticRoomImpulseResponse(
                room_name="Intimate Micro-Acoustic Kitchen Stage",
                room_volume_m3=45.0,
                surface_area_m2=65.0,
                rt60_decay_sec=0.25,
                early_reflections_ms=6.5,
                air_absorption_hf_db_per_m=0.015,
                wall_material=AcousticMaterialType.MARBLE_GLASS,
            ),
            audio_objects=[
                SpatialAudioObjectSpec(
                    object_id="obj_knife_slice_contact",
                    stem_type=StemType.FOLEY,
                    label="Artisanal knife blade slice contact",
                    initial_position=SpatialCoordinate3D(azimuth_deg=-10.0, elevation_deg=-5.0, distance_meters=0.35, spread_deg=15.0),
                    lfe_send_db=-24.0,
                ),
                SpatialAudioObjectSpec(
                    object_id="obj_cast_iron_sizzle",
                    stem_type=StemType.FOLEY,
                    label="Cast iron surface butter sizzle",
                    initial_position=SpatialCoordinate3D(azimuth_deg=20.0, elevation_deg=-10.0, distance_meters=0.5, spread_deg=45.0),
                    lfe_send_db=-12.0,
                ),
            ],
            binaural_rendering_enabled=True,
        )
    elif domain_key == "luxury_fashion":
        return SpatialAudioSoundfieldSpec(
            bed_format=DolbyAtmosBedFormat.BED_7_1_4,
            room_acoustics=AcousticRoomImpulseResponse(
                room_name="Parisian Marble Flagship Runway Hall",
                room_volume_m3=1200.0,
                surface_area_m2=850.0,
                rt60_decay_sec=1.45,
                early_reflections_ms=28.0,
                air_absorption_hf_db_per_m=0.02,
                wall_material=AcousticMaterialType.FURNISHED_RESIDENTIAL,
            ),
            audio_objects=[
                SpatialAudioObjectSpec(
                    object_id="obj_couture_silk_rustle",
                    stem_type=StemType.FOLEY,
                    label="Couture silk gown dynamic rustle",
                    initial_position=SpatialCoordinate3D(azimuth_deg=15.0, elevation_deg=0.0, distance_meters=1.8, spread_deg=30.0),
                    lfe_send_db=-20.0,
                ),
                SpatialAudioObjectSpec(
                    object_id="obj_runway_sub_bass",
                    stem_type=StemType.MUSIC,
                    label="Catwalk runway deep sub bass pulse",
                    initial_position=SpatialCoordinate3D(azimuth_deg=0.0, elevation_deg=10.0, distance_meters=12.0, spread_deg=180.0),
                    lfe_send_db=-3.0,
                ),
            ],
            binaural_rendering_enabled=True,
        )
    elif domain_key == "kinetic_action":
        return SpatialAudioSoundfieldSpec(
            bed_format=DolbyAtmosBedFormat.AMBISONIC_HOA_3RD_ORDER,
            room_acoustics=AcousticRoomImpulseResponse(
                room_name="Monumental Concrete Wind & Canyon Arena",
                room_volume_m3=8000.0,
                surface_area_m2=3200.0,
                rt60_decay_sec=2.10,
                early_reflections_ms=35.0,
                air_absorption_hf_db_per_m=0.03,
                wall_material=AcousticMaterialType.HARDWOOD_CONCRETE,
            ),
            audio_objects=[
                SpatialAudioObjectSpec(
                    object_id="obj_kinetic_impact_shockwave",
                    stem_type=StemType.FOLEY,
                    label="Kinetic impact compression shockwave",
                    initial_position=SpatialCoordinate3D(azimuth_deg=-35.0, elevation_deg=-10.0, distance_meters=3.0, spread_deg=60.0),
                    lfe_send_db=0.0,
                ),
                SpatialAudioObjectSpec(
                    object_id="obj_ricochet_debris_whizz",
                    stem_type=StemType.FOLEY,
                    label="High-velocity ricochet debris whizz",
                    initial_position=SpatialCoordinate3D(azimuth_deg=110.0, elevation_deg=25.0, distance_meters=1.2, spread_deg=15.0),
                    lfe_send_db=-18.0,
                ),
            ],
            binaural_rendering_enabled=True,
        )
    elif domain_key == "tech_hardware":
        return SpatialAudioSoundfieldSpec(
            bed_format=DolbyAtmosBedFormat.BED_5_1_2,
            room_acoustics=AcousticRoomImpulseResponse(
                room_name="ISO-5 Acoustic-Damped Cleanroom Chamber",
                room_volume_m3=85.0,
                surface_area_m2=110.0,
                rt60_decay_sec=0.18,
                early_reflections_ms=8.0,
                air_absorption_hf_db_per_m=0.01,
                wall_material=AcousticMaterialType.STUDIO_ACOUSTIC_FOAM,
            ),
            audio_objects=[
                SpatialAudioObjectSpec(
                    object_id="obj_precision_haptic_click",
                    stem_type=StemType.FOLEY,
                    label="Sub-millimeter precision haptic click",
                    initial_position=SpatialCoordinate3D(azimuth_deg=0.0, elevation_deg=-5.0, distance_meters=0.45, spread_deg=10.0),
                    lfe_send_db=-24.0,
                ),
                SpatialAudioObjectSpec(
                    object_id="obj_cleanroom_laminar_fan",
                    stem_type=StemType.AMBIENCE,
                    label="Sterile cleanroom laminar flow purr",
                    initial_position=SpatialCoordinate3D(azimuth_deg=45.0, elevation_deg=30.0, distance_meters=2.5, spread_deg=90.0),
                    lfe_send_db=-12.0,
                ),
            ],
            binaural_rendering_enabled=True,
        )
    else:  # architectural_sanctuary
        return SpatialAudioSoundfieldSpec(
            bed_format=DolbyAtmosBedFormat.AMBISONIC_B_FORMAT,
            room_acoustics=AcousticRoomImpulseResponse(
                room_name="Monolithic Stone Sanctuary & Atrium",
                room_volume_m3=3500.0,
                surface_area_m2=1900.0,
                rt60_decay_sec=1.85,
                early_reflections_ms=32.0,
                air_absorption_hf_db_per_m=0.02,
                wall_material=AcousticMaterialType.HARDWOOD_CONCRETE,
            ),
            audio_objects=[
                SpatialAudioObjectSpec(
                    object_id="obj_reflecting_pool_trickle",
                    stem_type=StemType.AMBIENCE,
                    label="Reflecting pool water droplet trickle",
                    initial_position=SpatialCoordinate3D(azimuth_deg=-40.0, elevation_deg=-15.0, distance_meters=6.0, spread_deg=45.0),
                    lfe_send_db=-24.0,
                ),
                SpatialAudioObjectSpec(
                    object_id="obj_cathedral_stone_reverb",
                    stem_type=StemType.FOLEY,
                    label="Acoustic heel contact stone reverberation",
                    initial_position=SpatialCoordinate3D(azimuth_deg=60.0, elevation_deg=0.0, distance_meters=4.0, spread_deg=90.0),
                    lfe_send_db=-18.0,
                ),
            ],
            binaural_rendering_enabled=True,
        )


def get_domain_vfx_manifest(archetype: Any) -> VfxCompositingManifestSpec:
    """Retrieves the calibrated multi-pass VFX compositing and OpenEXR manifest for a commercial domain archetype (PM-FEAT-014)."""
    domain_key = "architectural_sanctuary"
    if isinstance(archetype, str):
        domain_key = archetype
    elif isinstance(archetype, dict):
        if "vfx_manifest" in archetype:
            spec = archetype["vfx_manifest"]
            if isinstance(spec, VfxCompositingManifestSpec):
                return spec.model_copy(deep=True)
            if isinstance(spec, dict):
                return VfxCompositingManifestSpec(**spec)
        for k, v in DOMAIN_ARCHETYPES.items():
            if v is archetype:
                domain_key = k
                break
    elif hasattr(archetype, "master_vfx_manifest") and getattr(archetype, "master_vfx_manifest"):
        return getattr(archetype, "master_vfx_manifest")
    elif hasattr(archetype, "domain_archetype") and getattr(archetype, "domain_archetype"):
        domain_key = getattr(archetype, "domain_archetype")

    arch_data = DOMAIN_ARCHETYPES.get(domain_key, DOMAIN_ARCHETYPES["architectural_sanctuary"])
    vfx_data = arch_data.get("vfx_manifest")
    if isinstance(vfx_data, VfxCompositingManifestSpec):
        return vfx_data.model_copy(deep=True)
    if isinstance(vfx_data, dict):
        return VfxCompositingManifestSpec(**vfx_data)

    passes = _default_domain_passes(domain_key)
    if domain_key == "automotive_robotics":
        crypto = generate_cryptomatte_manifest(
            objects=["supercar_chassis", "carbon_fiber_diffuser", "pursuit_drone", "tarmac_surface"],
            materials=["clearcoat_metallic_lacquer", "carbon_fiber_twill", "rubber_tread", "asphalt_slick"],
        )
        return VfxCompositingManifestSpec(
            manifest_version="2.0",
            openexr_compression="ZIP_SCANLINE",
            passes=passes,
            cryptomatte=crypto,
            depth_near_plane_m=0.2,
            depth_far_plane_m=150.0,
            reconstruction_formula="(Diffuse * AO) + Specular + Emissive",
        )
    elif domain_key == "culinary_asmr":
        crypto = generate_cryptomatte_manifest(
            objects=["santoku_blade", "cutting_board_endgrain", "salmon_fillet", "cast_iron_pan"],
            materials=["stainless_steel_damascus", "wood_walnut_oiled", "flesh_translucent", "seasoned_cast_iron"],
        )
        return VfxCompositingManifestSpec(
            manifest_version="2.0",
            openexr_compression="PIZ",
            passes=passes,
            cryptomatte=crypto,
            depth_near_plane_m=0.05,
            depth_far_plane_m=5.0,
            reconstruction_formula="(Diffuse * AO) + Specular",
        )
    elif domain_key == "luxury_fashion":
        crypto = generate_cryptomatte_manifest(
            objects=["couture_gown", "hero_model_silhouette", "catwalk_mirror_floor", "spotlight_housing"],
            materials=["silk_charmeuse_specular", "gold_lame_metallic", "lacquered_floor_reflective", "velvet_absorptive"],
        )
        return VfxCompositingManifestSpec(
            manifest_version="2.0",
            openexr_compression="ZIP_SCANLINE",
            passes=passes,
            cryptomatte=crypto,
            depth_near_plane_m=0.5,
            depth_far_plane_m=40.0,
            reconstruction_formula="(Diffuse * AO) + Specular + Emissive",
        )
    elif domain_key == "kinetic_action":
        crypto = generate_cryptomatte_manifest(
            objects=["kinetic_athlete", "reinforced_concrete_pillar", "shattered_debris", "dust_cloud_volumetric"],
            materials=["matte_performance_fabric", "concrete_fractured", "steel_rebar", "micro_dust_particulate"],
        )
        return VfxCompositingManifestSpec(
            manifest_version="2.0",
            openexr_compression="DWAA",
            passes=passes,
            cryptomatte=crypto,
            depth_near_plane_m=0.1,
            depth_far_plane_m=200.0,
            reconstruction_formula="(Diffuse * AO) + Specular + Emissive",
        )
    elif domain_key == "tech_hardware":
        crypto = generate_cryptomatte_manifest(
            objects=["chassis_unibody", "gorilla_glass_display", "silicon_die", "copper_heatpipe"],
            materials=["anodized_aluminum_matte", "anti_glare_glass", "silicon_lithography", "pure_copper_specular"],
        )
        return VfxCompositingManifestSpec(
            manifest_version="2.0",
            openexr_compression="ZIP_SCANLINE",
            passes=passes,
            cryptomatte=crypto,
            depth_near_plane_m=0.02,
            depth_far_plane_m=10.0,
            reconstruction_formula="(Diffuse * AO) + Specular + Emissive",
        )
    else:  # architectural_sanctuary
        crypto = generate_cryptomatte_manifest(
            objects=["cantilever_roof", "reflecting_pool_basin", "monolithic_concrete_wall", "travertine_floor"],
            materials=["board_formed_concrete", "still_water_fresnel", "travertine_limestone", "low_iron_glass"],
        )
        return VfxCompositingManifestSpec(
            manifest_version="2.0",
            openexr_compression="ZIP_SCANLINE",
            passes=passes,
            cryptomatte=crypto,
            depth_near_plane_m=0.2,
            depth_far_plane_m=80.0,
            reconstruction_formula="(Diffuse * AO) + Specular",
        )


def get_domain_hdr_spec(domain: Union[DomainArchetype, str]) -> HdrMetadataSpec:
    """Calibrate realistic mastering display, peak nits, MaxCLL, MaxFALL, and tone mapping across all 6 commercial domain archetypes."""
    domain_key = domain.value if hasattr(domain, "value") else str(domain).lower()

    if "automotive" in domain_key:
        return HdrMetadataSpec(
            transfer_function=HdrTransferFunction.SMPTE_ST_2084_PQ,
            mastering_display=HdrMasteringDisplaySpec(
                peak_luminance_nits=1500.0,
                black_level_nits=0.0001,
                color_volume=ColorVolumeGamut.BT_2020,
            ),
            max_cll_nits=1450.0,
            max_fall_nits=520.0,
            tone_mapping=ToneMappingOperator.ACES_SPLINE,
            target_gamut=ColorVolumeGamut.BT_2020,
        )
    elif "culinary" in domain_key:
        return HdrMetadataSpec(
            transfer_function=HdrTransferFunction.ARIB_STD_B67_HLG,
            mastering_display=HdrMasteringDisplaySpec(
                peak_luminance_nits=1000.0,
                black_level_nits=0.0001,
                color_volume=ColorVolumeGamut.BT_2020,
            ),
            max_cll_nits=920.0,
            max_fall_nits=310.0,
            tone_mapping=ToneMappingOperator.REINHARD_EXTENDED,
            target_gamut=ColorVolumeGamut.BT_2020,
        )
    elif "luxury" in domain_key or "fashion" in domain_key:
        return HdrMetadataSpec(
            transfer_function=HdrTransferFunction.SMPTE_ST_2084_PQ,
            mastering_display=HdrMasteringDisplaySpec(
                peak_luminance_nits=1000.0,
                black_level_nits=0.0001,
                color_volume=ColorVolumeGamut.DCI_P3_D65,
            ),
            max_cll_nits=880.0,
            max_fall_nits=280.0,
            tone_mapping=ToneMappingOperator.REINHARD_EXTENDED,
            target_gamut=ColorVolumeGamut.DCI_P3_D65,
        )
    elif "kinetic" in domain_key:
        return HdrMetadataSpec(
            transfer_function=HdrTransferFunction.SMPTE_ST_2084_PQ,
            mastering_display=HdrMasteringDisplaySpec(
                peak_luminance_nits=2000.0,
                black_level_nits=0.0001,
                color_volume=ColorVolumeGamut.BT_2020,
            ),
            max_cll_nits=1950.0,
            max_fall_nits=680.0,
            tone_mapping=ToneMappingOperator.BT_2446_METHOD_A,
            target_gamut=ColorVolumeGamut.BT_2020,
        )
    elif "hardware" in domain_key or "tech" in domain_key:
        return HdrMetadataSpec(
            transfer_function=HdrTransferFunction.SMPTE_ST_2084_PQ,
            mastering_display=HdrMasteringDisplaySpec(
                peak_luminance_nits=1200.0,
                black_level_nits=0.0001,
                color_volume=ColorVolumeGamut.BT_2020,
            ),
            max_cll_nits=1150.0,
            max_fall_nits=420.0,
            tone_mapping=ToneMappingOperator.ACES_SPLINE,
            target_gamut=ColorVolumeGamut.BT_2020,
        )
    else:  # architectural_sanctuary
        return HdrMetadataSpec(
            transfer_function=HdrTransferFunction.SMPTE_ST_2084_PQ,
            mastering_display=HdrMasteringDisplaySpec(
                peak_luminance_nits=1000.0,
                black_level_nits=0.0001,
                color_volume=ColorVolumeGamut.BT_2020,
            ),
            max_cll_nits=980.0,
            max_fall_nits=360.0,
            tone_mapping=ToneMappingOperator.ACES_SPLINE,
            target_gamut=ColorVolumeGamut.BT_2020,
        )


def get_domain_stripboard_spec(
    domain: Union[DomainArchetype, str],
    scenes: Optional[List[ScenePromptSpec]] = None,
) -> MasterStripboardScheduleSpec:
    """Generate calibrated stripboard schedules with strips and DOOD records tailored for each domain."""
    domain_key = domain.value if hasattr(domain, "value") else str(domain).lower()

    if scenes is not None and len(scenes) > 0:
        from types import SimpleNamespace
        temp_obj = SimpleNamespace(
            project_title=f"{domain_key.replace('_', ' ').title()} Production",
            scenes=scenes,
            characters=[],
        )
        return generate_stripboard_schedule(temp_obj)

    clean_domain = domain_key.replace("_", "-")
    preset_key = ARCHETYPE_PRESET_FALLBACKS.get(clean_domain, "ikea-asmr")
    if preset_key in PRESETS:
        preset_bible = PRESETS[preset_key].model_copy(deep=True)
        return generate_stripboard_schedule(preset_bible)

    craft = CraftCameraSpec(
        rig_type="Studio Tripod Prime",
        focal_length_mm=35,
        composition="Wide architectural framing",
        route="Locked-off observational static frame",
        action_anchor="Subject anchor",
        focus_axis="Deep focus",
        tone_rig="Cinematic standard",
    )
    fallback_scenes = [
        ScenePromptSpec(
            scene_index=1,
            scene_title="Initial Establishing Frame",
            timestamp_range="00:00 - 00:05",
            craft_camera=craft,
            omni_prose_prompt=f"EXT. {domain_key.upper()} LOCATION - DAY. The scene opens on an expansive establishing shot.",
            action_beats=["Beat 1: Establishing wide shot", "Beat 2: Core action begins"],
        ),
        ScenePromptSpec(
            scene_index=2,
            scene_title="Kinetic Climax Sequence",
            timestamp_range="00:05 - 00:10",
            craft_camera=craft,
            omni_prose_prompt=f"INT. {domain_key.upper()} STUDIO - NIGHT. Close-up detailed kinetic action unfolds under dynamic lighting.",
            action_beats=["Beat 1: Movement accelerates", "Beat 2: Kinetic climax and hero resolve"],
        ),
    ]
    fallback_bible = MasterProductionBible(
        project_title=f"{domain_key.replace('_', ' ').title()} Master Schedule",
        logline=f"Master production schedule for {domain_key}",
        domain_archetype=domain_key,
        scenes=fallback_scenes,
    )
    return generate_stripboard_schedule(fallback_bible)


def get_domain_film_emulation_spec(domain: Union[DomainArchetype, str]) -> FilmStockSpec:
    """Calibrate physical film stock chemistry, grain, halation, and gate weave across commercial domain archetypes (PM-FEAT-017)."""
    domain_key = domain.value if hasattr(domain, "value") else str(domain).lower()

    if "culinary" in domain_key:
        return FilmStockSpec(
            stock_name="Kodak Vision3 500T",
            stock_code="5219",
            manufacturer=FilmStockManufacturer.KODAK,
            gauge=FilmGaugeFormat.GAUGE_35MM_4PERF,
            iso_rating=500,
            color_temp_k=3200,
            push_pull_stops=0.0,
            grain=GrainPhysicsSpec(
                rms_granularity=4.2,
                grain_size_microns=8.5,
                shadow_grain_weight=1.1,
                midtone_grain_weight=1.4,
                highlight_grain_weight=0.6,
            ),
            halation=HalationPhysicsSpec(
                halation_radius_pixels=6.0,
                halation_intensity=0.40,
                rem_jet_opacity=0.88,
                specular_threshold_nits=350.0,
                chromatic_tint_rgb=[1.0, 0.35, 0.08],
            ),
            gate_weave=GateWeavePhysicsSpec(
                lateral_drift_microns=0.8,
                vertical_judder_microns=0.5,
                registration_pin_type="bell_howell_2709",
                frequency_hz=24.0,
            ),
            description="Kodak Vision3 500T 5219 (35mm 4-perf, warm rich tones, RMS 4.2, subtle amber halation, minimal gate weave 0.8μm)",
        )
    elif "luxury" in domain_key:
        return FilmStockSpec(
            stock_name="Fuji Eterna 500T",
            stock_code="8543",
            manufacturer=FilmStockManufacturer.FUJI,
            gauge=FilmGaugeFormat.GAUGE_35MM_4PERF,
            iso_rating=500,
            color_temp_k=3200,
            push_pull_stops=0.0,
            grain=GrainPhysicsSpec(
                rms_granularity=4.0,
                grain_size_microns=8.0,
                shadow_grain_weight=1.1,
                midtone_grain_weight=1.3,
                highlight_grain_weight=0.7,
            ),
            halation=HalationPhysicsSpec(
                halation_radius_pixels=7.5,
                halation_intensity=0.42,
                rem_jet_opacity=0.82,
                specular_threshold_nits=320.0,
                chromatic_tint_rgb=[0.95, 0.35, 0.15],
            ),
            gate_weave=GateWeavePhysicsSpec(
                lateral_drift_microns=0.6,
                vertical_judder_microns=0.4,
                registration_pin_type="mitchell_dual_pin",
                frequency_hz=24.0,
            ),
            description="Fuji Eterna 500T 8543 (35mm 4-perf, soft pastel desaturation, creamy halation radius 7.5px, smooth gate weave 0.6μm)",
        )
    elif "automotive" in domain_key:
        return FilmStockSpec(
            stock_name="Kodak Vision3 250D",
            stock_code="5207",
            manufacturer=FilmStockManufacturer.KODAK,
            gauge=FilmGaugeFormat.GAUGE_65MM_IMAX,
            iso_rating=250,
            color_temp_k=5500,
            push_pull_stops=0.0,
            grain=GrainPhysicsSpec(
                rms_granularity=2.8,
                grain_size_microns=5.5,
                shadow_grain_weight=0.8,
                midtone_grain_weight=1.1,
                highlight_grain_weight=0.5,
            ),
            halation=HalationPhysicsSpec(
                halation_radius_pixels=4.5,
                halation_intensity=0.30,
                rem_jet_opacity=0.92,
                specular_threshold_nits=420.0,
                chromatic_tint_rgb=[1.0, 0.22, 0.05],
            ),
            gate_weave=GateWeavePhysicsSpec(
                lateral_drift_microns=0.4,
                vertical_judder_microns=0.3,
                registration_pin_type="mitchell_dual_pin",
                frequency_hz=24.0,
            ),
            description="Kodak Vision3 250D 5207 (65mm IMAX, micro-fine grain RMS 2.8, sharp edge registration, gate weave 0.4μm)",
        )
    elif "kinetic" in domain_key:
        return FilmStockSpec(
            stock_name="Kodak Vision3 500T",
            stock_code="5219",
            manufacturer=FilmStockManufacturer.KODAK,
            gauge=FilmGaugeFormat.GAUGE_35MM_2PERF,
            iso_rating=500,
            color_temp_k=3200,
            push_pull_stops=0.0,
            grain=GrainPhysicsSpec(
                rms_granularity=4.8,
                grain_size_microns=9.5,
                shadow_grain_weight=1.3,
                midtone_grain_weight=1.5,
                highlight_grain_weight=0.8,
            ),
            halation=HalationPhysicsSpec(
                halation_radius_pixels=8.0,
                halation_intensity=0.55,
                rem_jet_opacity=0.78,
                specular_threshold_nits=290.0,
                chromatic_tint_rgb=[1.0, 0.25, 0.05],
            ),
            gate_weave=GateWeavePhysicsSpec(
                lateral_drift_microns=1.4,
                vertical_judder_microns=1.0,
                registration_pin_type="bell_howell_2709",
                frequency_hz=24.0,
            ),
            description="Kodak Vision3 500T 5219 (35mm 2-perf Techniscope, gritty punchy grain RMS 4.8, dynamic red halation 8.0px, rapid gate weave 1.4μm)",
        )
    elif "hardware" in domain_key:
        return FilmStockSpec(
            stock_name="Kodak Vision3 50D",
            stock_code="5203",
            manufacturer=FilmStockManufacturer.KODAK,
            gauge=FilmGaugeFormat.GAUGE_35MM_4PERF,
            iso_rating=50,
            color_temp_k=5500,
            push_pull_stops=0.0,
            grain=GrainPhysicsSpec(
                rms_granularity=2.1,
                grain_size_microns=4.2,
                shadow_grain_weight=0.7,
                midtone_grain_weight=1.0,
                highlight_grain_weight=0.4,
            ),
            halation=HalationPhysicsSpec(
                halation_radius_pixels=3.5,
                halation_intensity=0.25,
                rem_jet_opacity=0.95,
                specular_threshold_nits=480.0,
                chromatic_tint_rgb=[1.0, 0.20, 0.05],
            ),
            gate_weave=GateWeavePhysicsSpec(
                lateral_drift_microns=0.3,
                vertical_judder_microns=0.2,
                registration_pin_type="mitchell_dual_pin",
                frequency_hz=24.0,
            ),
            description="Kodak Vision3 50D 5203 (35mm 4-perf, ultra-fine grain RMS 2.1, cleanroom precision, crisp specular preservation, gate weave 0.3μm)",
        )
    elif "architectural" in domain_key:
        return FilmStockSpec(
            stock_name="Kodak Vision3 250D",
            stock_code="5207",
            manufacturer=FilmStockManufacturer.KODAK,
            gauge=FilmGaugeFormat.GAUGE_65MM_IMAX,
            iso_rating=250,
            color_temp_k=5500,
            push_pull_stops=0.0,
            grain=GrainPhysicsSpec(
                rms_granularity=2.6,
                grain_size_microns=5.0,
                shadow_grain_weight=0.8,
                midtone_grain_weight=1.1,
                highlight_grain_weight=0.4,
            ),
            halation=HalationPhysicsSpec(
                halation_radius_pixels=5.0,
                halation_intensity=0.32,
                rem_jet_opacity=0.90,
                specular_threshold_nits=400.0,
                chromatic_tint_rgb=[1.0, 0.25, 0.06],
            ),
            gate_weave=GateWeavePhysicsSpec(
                lateral_drift_microns=0.3,
                vertical_judder_microns=0.2,
                registration_pin_type="mitchell_dual_pin",
                frequency_hz=24.0,
            ),
            description="Kodak Vision3 250D 5207 (65mm IMAX, wide dynamic range, balanced natural halation, rock-solid registration 0.3μm)",
        )
    else:
        return FilmStockSpec(
            stock_name="Kodak Vision3 500T",
            stock_code="5219",
            manufacturer=FilmStockManufacturer.KODAK,
            gauge=FilmGaugeFormat.GAUGE_35MM_4PERF,
            iso_rating=500,
            color_temp_k=3200,
            push_pull_stops=0.0,
            grain=GrainPhysicsSpec(
                rms_granularity=4.2,
                grain_size_microns=8.5,
                shadow_grain_weight=1.1,
                midtone_grain_weight=1.4,
                highlight_grain_weight=0.6,
            ),
            halation=HalationPhysicsSpec(
                halation_radius_pixels=6.5,
                halation_intensity=0.45,
                rem_jet_opacity=0.85,
                specular_threshold_nits=350.0,
                chromatic_tint_rgb=[1.0, 0.28, 0.08],
            ),
            gate_weave=GateWeavePhysicsSpec(
                lateral_drift_microns=1.2,
                vertical_judder_microns=0.8,
                registration_pin_type="bell_howell_2709",
                frequency_hz=24.0,
            ),
            description="Kodak Vision3 500T 5219 35mm fallback stock",
        )


def get_domain_clapper_slate_spec(
    domain: Union[DomainArchetype, str],
    scenes: Optional[List[ScenePromptSpec]] = None,
    project_title: str = "Omni Production",
    director: str = "Omni Director",
    dp: str = "Omni DP",
) -> MasterProductionSlateSpec:
    """Calibrate SMPTE 12M production clapper slates and ASC-MHL v2.0 offload manifest across domain archetypes (PM-FEAT-018)."""
    domain_key = domain.value if hasattr(domain, "value") else str(domain).lower()

    if "culinary" in domain_key:
        def_day_night = "DAY"
        def_int_ext = "INT"
        def_shutter = 180.0
        def_filter = "Clear / Linear Polarizer"
        def_cam_roll_prefix = "A"
    elif "luxury" in domain_key:
        def_day_night = "NIGHT"
        def_int_ext = "INT"
        def_shutter = 180.0
        def_filter = "Black Pro-Mist 1/4"
        def_cam_roll_prefix = "A"
    elif "automotive" in domain_key:
        def_day_night = "DAY"
        def_int_ext = "EXT"
        def_shutter = 90.0
        def_filter = "ND 0.9 / Ultra Polarizer"
        def_cam_roll_prefix = "A"
    elif "kinetic" in domain_key:
        def_day_night = "DAY"
        def_int_ext = "EXT"
        def_shutter = 90.0
        def_filter = "Clear / ND 0.6"
        def_cam_roll_prefix = "A"
    elif "hardware" in domain_key:
        def_day_night = "DAY"
        def_int_ext = "INT"
        def_shutter = 180.0
        def_filter = "Clear Macro Optical"
        def_cam_roll_prefix = "A"
    elif "architectural" in domain_key:
        def_day_night = "DAY"
        def_int_ext = "INT"
        def_shutter = 180.0
        def_filter = "Ultra Pol / ND 0.3"
        def_cam_roll_prefix = "A"
    else:
        def_day_night = "DAY"
        def_int_ext = "INT"
        def_shutter = 180.0
        def_filter = "Clear"
        def_cam_roll_prefix = "A"

    slates: List[ClapperSlateSpec] = []
    current_frame = 24 * 3600  # 01:00:00:00

    if scenes is not None and len(scenes) > 0:
        for idx, sc in enumerate(scenes):
            dur = getattr(sc, "duration_frames", 240)
            existing_slate = getattr(sc, "clapper_slate", None)
            if existing_slate is not None:
                slates.append(existing_slate.model_copy(deep=True))
                tc = getattr(existing_slate, "timecode", None)
                if tc and hasattr(tc, "timecode_out"):
                    try:
                        current_frame = calculate_smpte12m_frames(tc.timecode_out, fps=tc.frame_rate)
                    except Exception:
                        current_frame += dur
                else:
                    current_frame += dur
            else:
                prompt_text = (getattr(sc, "omni_prose_prompt", "") or getattr(sc, "scene_prompt", "")).upper()
                day_night = def_day_night
                if "NIGHT" in prompt_text:
                    day_night = "NIGHT"
                elif "DAY" in prompt_text:
                    day_night = "DAY"

                int_ext = def_int_ext
                if "EXT." in prompt_text or "EXTERIOR" in prompt_text:
                    int_ext = "EXT"
                elif "INT." in prompt_text or "INTERIOR" in prompt_text:
                    int_ext = "INT"

                shutter = def_shutter
                craft = getattr(sc, "craft_camera", None)
                if craft and getattr(craft, "shutter_angle", None) is not None:
                    try:
                        shutter = float(craft.shutter_angle)
                    except (ValueError, TypeError):
                        pass

                tc_in = format_smpte12m_timecode(current_frame, fps=24.0)
                tc_out = format_smpte12m_timecode(current_frame + dur, fps=24.0)

                roll_num = idx + 1
                cam_roll = f"{def_cam_roll_prefix}{roll_num:02d}"
                snd_roll = f"SR{roll_num:02d}"

                slates.append(
                    ClapperSlateSpec(
                        scene_number=idx + 1,
                        take_number=1,
                        camera_roll=cam_roll,
                        sound_roll=snd_roll,
                        camera_id=def_cam_roll_prefix,
                        fps=24.0,
                        day_night=day_night,
                        int_ext=int_ext,
                        filter_pack=def_filter,
                        shutter_angle=shutter,
                        director=director,
                        dp=dp,
                        timecode=Smpte12MTimecodeSpec(
                            timecode_in=tc_in,
                            timecode_out=tc_out,
                            duration_frames=dur,
                            frame_rate=24.0,
                            drop_frame=False,
                        ),
                    )
                )
                current_frame += dur
    else:
        for i in range(1, 4):
            dur = 240
            tc_in = format_smpte12m_timecode(current_frame, fps=24.0)
            tc_out = format_smpte12m_timecode(current_frame + dur, fps=24.0)
            cam_roll = f"{def_cam_roll_prefix}{i:02d}"
            snd_roll = f"SR{i:02d}"

            slates.append(
                ClapperSlateSpec(
                    scene_number=i,
                    take_number=1,
                    camera_roll=cam_roll,
                    sound_roll=snd_roll,
                    camera_id=def_cam_roll_prefix,
                    fps=24.0,
                    day_night=def_day_night,
                    int_ext=def_int_ext,
                    filter_pack=def_filter,
                    shutter_angle=def_shutter,
                    director=director,
                    dp=dp,
                    timecode=Smpte12MTimecodeSpec(
                        timecode_in=tc_in,
                        timecode_out=tc_out,
                        duration_frames=dur,
                        frame_rate=24.0,
                        drop_frame=False,
                    ),
                )
            )
            current_frame += dur

    hash_entries: List[AscMhlHashEntry] = []
    for idx, sl in enumerate(slates):
        f_name = f"{sl.camera_roll}_{sl.scene_number:02d}_take{sl.take_number:02d}.mov"
        mock_seed = f"{project_title}_{f_name}".encode("utf-8")
        hash_entries.append(
            AscMhlHashEntry(
                file_path=f_name,
                file_size_bytes=104857600 * (idx + 1),
                xxhash64=hashlib.sha256(mock_seed).hexdigest()[:16],
                sha1=hashlib.sha1(mock_seed).hexdigest(),
                md5=hashlib.md5(mock_seed).hexdigest(),
                hash_timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )

    asc_mhl = AscMhlManifestSpec(
        mhl_version="2.0",
        project_title=project_title,
        creation_date=datetime.now(timezone.utc).isoformat(),
        hash_entries=hash_entries,
    )

    return MasterProductionSlateSpec(
        project_title=project_title,
        director=director,
        dp=dp,
        scenes=slates,
        asc_mhl=asc_mhl,
    )


def get_domain_drone_spec(domain: Union[DomainArchetype, str]) -> DroneFlightPathSpec:
    """Calibrate aerial drone flight paths, GPS waypoints, gimbal telemetry, and Part 107 compliance (PM-FEAT-019)."""
    domain_key = domain.value if hasattr(domain, "value") else str(domain).lower()

    base_lat = 34.0522
    base_lon = -118.2437
    base_msl = 120.0

    if "automotive" in domain_key:
        aircraft_model = "Freefly Systems Alta X / RED V-Raptor 8K"
        rig = DroneRigType.HEAVY_LIFTER_ALTA_X
        profile = "high_speed_vehicle_pursuit"
        min_alt = 18.0
        max_alt = 35.0  # 35m AGL
        speed = 18.0    # 18 m/s
        duration = 12.0
        dist = round(speed * duration, 1)
        gimbal = GimbalOrientationSpec(
            pitch_deg=-18.0,
            yaw_deg=0.0,
            roll_deg=0.0,
            stabilization_mode="follow_yaw",
            focal_length_equiv_mm=35.0,
        )
        solar = SolarEphemerisSpec(
            solar_elevation_deg=14.5,
            solar_azimuth_deg=248.0,
            golden_hour_active=True,
            lens_flare_risk="moderate",
            color_temperature_kelvin=3200,
        )
        wind = WindDriftVectorSpec(
            wind_speed_knots=9.0,
            wind_direction_deg=260.0,
            gust_speed_knots=14.0,
            drift_compensation_deg=3.5,
            turbulence_rating="light",
        )
        desc = "Freefly Alta X heavy lift cinema quadcopter high-speed vehicle tracking at 18 m/s, 35m AGL with golden hour raking lighting."

    elif "culinary" in domain_key:
        aircraft_model = "Micro Cablecam Hybrid / Sony FX3"
        rig = DroneRigType.CABLE_CAM_HYBRID
        profile = "indoor_slow_orbital_reveal"
        min_alt = 1.2
        max_alt = 3.0   # 3m AGL
        speed = 1.5     # 1.5 m/s
        duration = 16.0
        dist = round(speed * duration, 1)
        gimbal = GimbalOrientationSpec(
            pitch_deg=-38.0,
            yaw_deg=15.0,
            roll_deg=0.0,
            stabilization_mode="follow_yaw",
            focal_length_equiv_mm=50.0,
        )
        solar = SolarEphemerisSpec(
            solar_elevation_deg=50.0,
            solar_azimuth_deg=180.0,
            golden_hour_active=False,
            lens_flare_risk="low",
            color_temperature_kelvin=3200,
        )
        wind = WindDriftVectorSpec(
            wind_speed_knots=0.5,
            wind_direction_deg=0.0,
            gust_speed_knots=1.0,
            drift_compensation_deg=0.0,
            turbulence_rating="none",
        )
        desc = "Micro-quadcopter cablecam hybrid indoor low-altitude (3m AGL) smooth slow orbital reveal (1.5 m/s) with studio lighting."

    elif "luxury" in domain_key:
        aircraft_model = "DJI Inspire 3 / Zenmuse X9-8K Air"
        rig = DroneRigType.COMPACT_CINEMA_INSPIRE3
        profile = "architectural_fashion_sweep"
        min_alt = 8.0
        max_alt = 20.0  # 20m AGL
        speed = 4.5     # smooth pan
        duration = 15.0
        dist = round(speed * duration, 1)
        gimbal = GimbalOrientationSpec(
            pitch_deg=-12.0,
            yaw_deg=-5.0,
            roll_deg=0.0,
            stabilization_mode="follow_yaw",
            focal_length_equiv_mm=40.0,
        )
        solar = SolarEphemerisSpec(
            solar_elevation_deg=11.0,
            solar_azimuth_deg=262.0,
            golden_hour_active=True,
            lens_flare_risk="moderate",
            color_temperature_kelvin=3400,
        )
        wind = WindDriftVectorSpec(
            wind_speed_knots=6.0,
            wind_direction_deg=275.0,
            gust_speed_knots=9.0,
            drift_compensation_deg=2.2,
            turbulence_rating="light",
        )
        desc = "DJI Inspire 3 cinema quadcopter architectural location sweep, 20m AGL with golden hour raking light and smooth horizontal pan."

    elif "kinetic" in domain_key:
        aircraft_model = "Shendrones Thicc FPV Cinelifter / RED Komodo 6K"
        rig = DroneRigType.FPV_CINELIFTER_ACRO
        profile = "dynamic_fpv_canyon_dive"
        min_alt = 6.0
        max_alt = 38.0  # dynamic dive
        speed = 25.0    # 25 m/s
        duration = 10.0
        dist = round(speed * duration, 1)
        gimbal = GimbalOrientationSpec(
            pitch_deg=-42.0,  # aggressive gimbal pitch
            yaw_deg=0.0,
            roll_deg=5.0,
            stabilization_mode="fpv_lock",
            focal_length_equiv_mm=18.0,
        )
        solar = SolarEphemerisSpec(
            solar_elevation_deg=38.0,
            solar_azimuth_deg=220.0,
            golden_hour_active=False,
            lens_flare_risk="moderate",
            color_temperature_kelvin=5600,
        )
        wind = WindDriftVectorSpec(
            wind_speed_knots=14.0,
            wind_direction_deg=285.0,
            gust_speed_knots=22.0,
            drift_compensation_deg=5.8,
            turbulence_rating="moderate",
        )
        desc = "FPV racing cinelifter drone dynamic dive and canyon carve at 25 m/s with aggressive gimbal pitch and high battery draw."

    elif "hardware" in domain_key:
        aircraft_model = "Precision Cleanroom Cablecam / Sony FX3"
        rig = DroneRigType.CABLE_CAM_HYBRID
        profile = "linear_cleanroom_flyover"
        min_alt = 2.0
        max_alt = 5.0   # 5m AGL
        speed = 5.0     # steady 5 m/s
        duration = 14.0
        dist = round(speed * duration, 1)
        gimbal = GimbalOrientationSpec(
            pitch_deg=-45.0,
            yaw_deg=0.0,
            roll_deg=0.0,
            stabilization_mode="follow_yaw",
            focal_length_equiv_mm=28.0,
        )
        solar = SolarEphemerisSpec(
            solar_elevation_deg=62.0,
            solar_azimuth_deg=180.0,
            golden_hour_active=False,
            lens_flare_risk="low",
            color_temperature_kelvin=5500,
        )
        wind = WindDriftVectorSpec(
            wind_speed_knots=1.0,
            wind_direction_deg=0.0,
            gust_speed_knots=2.0,
            drift_compensation_deg=0.0,
            turbulence_rating="none",
        )
        desc = "Precision cablecam cleanroom quadcopter linear flyover at steady 5 m/s with studio high noon top-light illumination."

    elif "architectural" in domain_key:
        aircraft_model = "DJI Inspire 3 / Zenmuse X9-8K Air"
        rig = DroneRigType.COMPACT_CINEMA_INSPIRE3
        profile = "monolithic_orbital_reveal"
        min_alt = 22.0
        max_alt = 45.0  # 45m AGL, FAA Part 107 compliant <= 120m
        speed = 4.0
        duration = 18.0
        dist = round(speed * duration, 1)
        gimbal = GimbalOrientationSpec(
            pitch_deg=-20.0,
            yaw_deg=-10.0,
            roll_deg=0.0,
            stabilization_mode="follow_yaw",
            focal_length_equiv_mm=24.0,
        )
        solar = SolarEphemerisSpec(
            solar_elevation_deg=7.5,
            solar_azimuth_deg=272.0,
            golden_hour_active=True,
            lens_flare_risk="moderate",
            color_temperature_kelvin=3000,
        )
        wind = WindDriftVectorSpec(
            wind_speed_knots=7.0,
            wind_direction_deg=280.0,
            gust_speed_knots=11.0,
            drift_compensation_deg=2.8,
            turbulence_rating="light",
        )
        desc = "DJI Inspire 3 cinema quadcopter slow orbital reveal at 45m AGL under magic hour / golden hour, FAA Part 107 compliant."

    else:
        aircraft_model = "DJI Inspire 3 / Zenmuse X9-8K Air"
        rig = DroneRigType.COMPACT_CINEMA_INSPIRE3
        profile = "cinematic_establishing_sweep"
        min_alt = 10.0
        max_alt = 25.0
        speed = 6.0
        duration = 15.0
        dist = round(speed * duration, 1)
        gimbal = GimbalOrientationSpec(
            pitch_deg=-15.0,
            yaw_deg=0.0,
            roll_deg=0.0,
            stabilization_mode="follow_yaw",
            focal_length_equiv_mm=35.0,
        )
        solar = SolarEphemerisSpec(
            solar_elevation_deg=20.0,
            solar_azimuth_deg=240.0,
            golden_hour_active=True,
            lens_flare_risk="low",
            color_temperature_kelvin=4000,
        )
        wind = WindDriftVectorSpec(
            wind_speed_knots=5.0,
            wind_direction_deg=270.0,
            gust_speed_knots=8.0,
            drift_compensation_deg=1.5,
            turbulence_rating="light",
        )
        desc = f"Calibrated aerial drone flight path for {domain_key}, FAA Part 107 compliant."

    waypoints: List[FlightWaypointGPS] = []
    num_wp = 4
    for i in range(num_wp):
        frac = i / max(1, num_wp - 1)
        cur_lat = round(base_lat + (frac * 0.0018), 6)
        cur_lon = round(base_lon + (frac * 0.0022), 6)
        cur_agl = round(min_alt + (math.sin(frac * math.pi) * (max_alt - min_alt)), 1)
        cur_msl = round(base_msl + cur_agl, 1)
        cur_time = round(frac * duration, 1)
        cue = (
            "Waypoint 1: Aircraft takeoff & camera vector acquisition" if i == 0
            else "Waypoint 2: Mid-flight kinetic sweep & subject lock" if i == 1
            else "Waypoint 3: Apex framing reveal & light glint" if i == 2
            else "Waypoint 4: Terminal deceleration & hero composition hold"
        )
        waypoints.append(
            FlightWaypointGPS(
                waypoint_id=i + 1,
                latitude=cur_lat,
                longitude=cur_lon,
                altitude_m_agl=cur_agl,
                altitude_m_msl=cur_msl,
                speed_mps=speed,
                timestamp_s=cur_time,
                heading_deg=round(frac * 45.0, 1),
                action_cue=cue,
            )
        )

    return DroneFlightPathSpec(
        flight_id=f"DRONE_{domain_key.upper()[:4]}_01",
        aircraft_model=aircraft_model,
        drone_rig=rig,
        flight_profile=profile,
        min_altitude_agl_m=min_alt,
        max_altitude_agl_m=max_alt,
        total_distance_m=dist,
        flight_duration_s=duration,
        waypoints=waypoints,
        gimbal=gimbal,
        solar_ephemeris=solar,
        wind_drift=wind,
        faa_part_107_compliant=True,
        description=desc,
    )


def get_domain_aicp_bid_spec(
    bible_or_domain: Union[MasterProductionBible, DomainArchetype, str],
    total_runtime_seconds: Optional[int] = None,
) -> MasterAicpBidSpec:
    """Calibrate AICP commercial production bid packages and budgets across domain archetypes (PM-FEAT-020)."""
    if isinstance(bible_or_domain, MasterProductionBible):
        domain = bible_or_domain.domain_archetype or classify_brief_domain(f"{bible_or_domain.project_title} {bible_or_domain.logline}")
        title = bible_or_domain.project_title
        runtime = total_runtime_seconds or bible_or_domain.total_runtime_seconds
    elif hasattr(bible_or_domain, "domain_archetype"):
        domain = getattr(bible_or_domain, "domain_archetype", "culinary_asmr")
        title = getattr(bible_or_domain, "project_title", "Commercial Production")
        runtime = total_runtime_seconds or getattr(bible_or_domain, "total_runtime_seconds", 30)
    else:
        domain = bible_or_domain
        title = f"{str(domain).replace('_', ' ').title()} Commercial"
        runtime = total_runtime_seconds or 30

    domain_key = domain.value if hasattr(domain, "value") else str(domain).lower()

    if "automotive" in domain_key:
        # Senior PM Spec: $320k - $480k -> Target Grand Total: $385,000 (Direct: $308,000)
        labor_tier = CrewLaborTier.TIER_UNION_DGA_IATSE
        days = 3
        brand = "AeroDynamics Hypercar Group"
        loc = "Willow Springs Raceway & Mojave Desert, CA"
        line_items = [
            AicpLineItemSpec(account_number="A-101", section=AicpSectionCode.SECTION_A, description="Executive Producer / Line Producer (Prep & Wrap)", crew_tier=labor_tier, rate_basis="prep_wrap", units_count=5.0, unit_rate_usd=2800.0, fringes_pct=0.0, total_cost_usd=14000.0),
            AicpLineItemSpec(account_number="A-102", section=AicpSectionCode.SECTION_A, description="Production Manager & 1st AD", crew_tier=labor_tier, rate_basis="prep_wrap", units_count=4.0, unit_rate_usd=1800.0, fringes_pct=0.0, total_cost_usd=7200.0),
            AicpLineItemSpec(account_number="B-101", section=AicpSectionCode.SECTION_B, description="Director of Photography (DGA/Local 600, 3 Shoot Days)", crew_tier=labor_tier, rate_basis="day", units_count=3.0, unit_rate_usd=4500.0, fringes_pct=0.0, total_cost_usd=13500.0),
            AicpLineItemSpec(account_number="B-102", section=AicpSectionCode.SECTION_B, description="1st AC & 2nd AC Focus Puller Unit", crew_tier=labor_tier, rate_basis="day", units_count=3.0, unit_rate_usd=2200.0, fringes_pct=0.0, total_cost_usd=6600.0),
            AicpLineItemSpec(account_number="B-103", section=AicpSectionCode.SECTION_B, description="Chief Lighting Technician (Gaffer) & Best Boy Electric", crew_tier=labor_tier, rate_basis="day", units_count=3.0, unit_rate_usd=2600.0, fringes_pct=0.0, total_cost_usd=7800.0),
            AicpLineItemSpec(account_number="B-104", section=AicpSectionCode.SECTION_B, description="Key Grip & Precision Rigging Grips", crew_tier=labor_tier, rate_basis="day", units_count=3.0, unit_rate_usd=2600.0, fringes_pct=0.0, total_cost_usd=7800.0),
            AicpLineItemSpec(account_number="B-105", section=AicpSectionCode.SECTION_B, description="Production Sound Mixer & Telemetry Recordist", crew_tier=labor_tier, rate_basis="day", units_count=3.0, unit_rate_usd=1600.0, fringes_pct=0.0, total_cost_usd=4800.0),
            AicpLineItemSpec(account_number="B-106", section=AicpSectionCode.SECTION_B, description="Digital Imaging Technician (DIT) & On-Set Colorist", crew_tier=labor_tier, rate_basis="day", units_count=3.0, unit_rate_usd=1600.0, fringes_pct=0.0, total_cost_usd=4800.0),
            AicpLineItemSpec(account_number="B-107", section=AicpSectionCode.SECTION_B, description="Precision Pursuit Stunt Driver & Russian Arm Tech", crew_tier=labor_tier, rate_basis="day", units_count=3.0, unit_rate_usd=3600.0, fringes_pct=0.0, total_cost_usd=10800.0),
            AicpLineItemSpec(account_number="B-108", section=AicpSectionCode.SECTION_B, description="Heavy Lift Cinema Drone RPIC & Gimbal Operator", crew_tier=labor_tier, rate_basis="day", units_count=3.0, unit_rate_usd=3200.0, fringes_pct=0.0, total_cost_usd=9600.0),
            AicpLineItemSpec(account_number="C-101", section=AicpSectionCode.SECTION_C, description="Raceway Track Rental, Desert BLM Permits & CHP Escort", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=18000.0, fringes_pct=0.0, total_cost_usd=18000.0),
            AicpLineItemSpec(account_number="C-102", section=AicpSectionCode.SECTION_C, description="Crew Lodging, Remote Location Travel & Fuel Logistics", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=10000.0, fringes_pct=0.0, total_cost_usd=10000.0),
            AicpLineItemSpec(account_number="D-101", section=AicpSectionCode.SECTION_D, description="Hero Hypercar Detailing, Carbon Fiber Armor & Racing Wardrobe", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=12000.0, fringes_pct=0.0, total_cost_usd=12000.0),
            AicpLineItemSpec(account_number="E-101", section=AicpSectionCode.SECTION_E, description="ARRI Alexa 35 High-Speed Package & Cooke S7/i Primes", crew_tier=labor_tier, rate_basis="day", units_count=3.0, unit_rate_usd=4800.0, fringes_pct=0.0, total_cost_usd=14400.0),
            AicpLineItemSpec(account_number="E-102", section=AicpSectionCode.SECTION_E, description="10-Ton Grip/Electric Truck & ARRI Skypanel X / Vortex8 Package", crew_tier=labor_tier, rate_basis="day", units_count=3.0, unit_rate_usd=4200.0, fringes_pct=0.0, total_cost_usd=12600.0),
            AicpLineItemSpec(account_number="E-103", section=AicpSectionCode.SECTION_E, description="Russian Arm Flight Head Pursuit Vehicle System Rental", crew_tier=labor_tier, rate_basis="day", units_count=3.0, unit_rate_usd=6800.0, fringes_pct=0.0, total_cost_usd=20400.0),
            AicpLineItemSpec(account_number="E-104", section=AicpSectionCode.SECTION_E, description="Freefly Alta X Octocopter Drone Package & Ground Station", crew_tier=labor_tier, rate_basis="day", units_count=3.0, unit_rate_usd=2800.0, fringes_pct=0.0, total_cost_usd=8400.0),
            AicpLineItemSpec(account_number="F-101", section=AicpSectionCode.SECTION_F, description="Practical Dust/Sparks Atmosphere & Safety Stunt Rigging", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=9000.0, fringes_pct=0.0, total_cost_usd=9000.0),
            AicpLineItemSpec(account_number="G-101", section=AicpSectionCode.SECTION_G, description="Production Catering, Craft Services & Environmental Safety", crew_tier=labor_tier, rate_basis="day", units_count=3.0, unit_rate_usd=2200.0, fringes_pct=0.0, total_cost_usd=6600.0),
            AicpLineItemSpec(account_number="H-101", section=AicpSectionCode.SECTION_H, description="SAG-AFTRA Principal Stunt Pilot / Driver Session Fees", crew_tier=labor_tier, rate_basis="day", units_count=3.0, unit_rate_usd=2600.0, fringes_pct=0.0, total_cost_usd=7800.0),
            AicpLineItemSpec(account_number="I-101", section=AicpSectionCode.SECTION_I, description="Talent Fitted Nomex Racing Suits & Ground Transport", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=3800.0, fringes_pct=0.0, total_cost_usd=3800.0),
            AicpLineItemSpec(account_number="J-101", section=AicpSectionCode.SECTION_J, description="Commercial Offline Picture Editorial & High-Speed Conform", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=11000.0, fringes_pct=0.0, total_cost_usd=11000.0),
            AicpLineItemSpec(account_number="K-101", section=AicpSectionCode.SECTION_K, description="Dyno Engine Foley, Diegetic Spatial Audio & Dolby Atmos Mix", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=10000.0, fringes_pct=0.0, total_cost_usd=10000.0),
            AicpLineItemSpec(account_number="L-101", section=AicpSectionCode.SECTION_L, description="Automotive Paint Rig Removal & Baselight HDR 3D LUT Grade", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=11000.0, fringes_pct=0.0, total_cost_usd=11000.0),
            AicpLineItemSpec(account_number="M-101", section=AicpSectionCode.SECTION_M, description="Precision Vehicle Damage Liability & Negative Insurance", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=6500.0, fringes_pct=0.0, total_cost_usd=6500.0),
        ]

    elif "culinary" in domain_key:
        # Senior PM Spec: $95k - $165k -> Target Grand Total: $125,000 (Direct: $100,000)
        labor_tier = CrewLaborTier.TIER_COMMERCIAL_TIER_2
        days = 1
        brand = "Nordic Gastronomy Artisans"
        loc = "Culinary Soundstage, Stockholm / Brooklyn, NY"
        line_items = [
            AicpLineItemSpec(account_number="A-101", section=AicpSectionCode.SECTION_A, description="Line Producer & Food Production Coordinator", crew_tier=labor_tier, rate_basis="prep_wrap", units_count=4.0, unit_rate_usd=2125.0, fringes_pct=0.0, total_cost_usd=8500.0),
            AicpLineItemSpec(account_number="B-101", section=AicpSectionCode.SECTION_B, description="Director of Photography & Tabletop Macro Specialist", crew_tier=labor_tier, rate_basis="day", units_count=1.0, unit_rate_usd=5000.0, fringes_pct=0.0, total_cost_usd=5000.0),
            AicpLineItemSpec(account_number="B-102", section=AicpSectionCode.SECTION_B, description="Master Food Stylist & Culinary Prep Chefs", crew_tier=labor_tier, rate_basis="day", units_count=1.0, unit_rate_usd=8500.0, fringes_pct=0.0, total_cost_usd=8500.0),
            AicpLineItemSpec(account_number="B-103", section=AicpSectionCode.SECTION_B, description="1st AC & Focus Puller (Macro Probe Precision)", crew_tier=labor_tier, rate_basis="day", units_count=1.0, unit_rate_usd=1800.0, fringes_pct=0.0, total_cost_usd=1800.0),
            AicpLineItemSpec(account_number="B-104", section=AicpSectionCode.SECTION_B, description="Gaffer & Tabletop Fiber Optic Lighting Technician", crew_tier=labor_tier, rate_basis="day", units_count=1.0, unit_rate_usd=2200.0, fringes_pct=0.0, total_cost_usd=2200.0),
            AicpLineItemSpec(account_number="B-105", section=AicpSectionCode.SECTION_B, description="Key Grip & Motion Control Arm Operator", crew_tier=labor_tier, rate_basis="day", units_count=1.0, unit_rate_usd=2500.0, fringes_pct=0.0, total_cost_usd=2500.0),
            AicpLineItemSpec(account_number="B-106", section=AicpSectionCode.SECTION_B, description="High-Resolution Binaural Audio Specialist (ASMR)", crew_tier=labor_tier, rate_basis="day", units_count=1.0, unit_rate_usd=2800.0, fringes_pct=0.0, total_cost_usd=2800.0),
            AicpLineItemSpec(account_number="B-107", section=AicpSectionCode.SECTION_B, description="DIT / ASC CDL Tabletop Color Specialist", crew_tier=labor_tier, rate_basis="day", units_count=1.0, unit_rate_usd=2200.0, fringes_pct=0.0, total_cost_usd=2200.0),
            AicpLineItemSpec(account_number="B-108", section=AicpSectionCode.SECTION_B, description="Micro-Drone Cablecam Indoor Pilot", crew_tier=labor_tier, rate_basis="day", units_count=1.0, unit_rate_usd=7000.0, fringes_pct=0.0, total_cost_usd=7000.0),
            AicpLineItemSpec(account_number="C-101", section=AicpSectionCode.SECTION_C, description="Commercial Kitchen Soundstage Rental & Prep Facility", crew_tier=labor_tier, rate_basis="day", units_count=1.0, unit_rate_usd=11500.0, fringes_pct=0.0, total_cost_usd=11500.0),
            AicpLineItemSpec(account_number="D-101", section=AicpSectionCode.SECTION_D, description="Culinary Hero Props, Artisan Ceramics & Organic Ingredients", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=9000.0, fringes_pct=0.0, total_cost_usd=9000.0),
            AicpLineItemSpec(account_number="E-101", section=AicpSectionCode.SECTION_E, description="Phantom Flex 4K High-Speed & Laowa 24mm Macro Probe Package", crew_tier=labor_tier, rate_basis="day", units_count=1.0, unit_rate_usd=14000.0, fringes_pct=0.0, total_cost_usd=14000.0),
            AicpLineItemSpec(account_number="F-101", section=AicpSectionCode.SECTION_F, description="Piston Pour Rig, Liquid Nitrogen FX & Induction Surfaces", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=4000.0, fringes_pct=0.0, total_cost_usd=4000.0),
            AicpLineItemSpec(account_number="G-101", section=AicpSectionCode.SECTION_G, description="Kitchen Prep Supplies, Commercial Sanitation & Catering", crew_tier=labor_tier, rate_basis="day", units_count=1.0, unit_rate_usd=3000.0, fringes_pct=0.0, total_cost_usd=3000.0),
            AicpLineItemSpec(account_number="H-101", section=AicpSectionCode.SECTION_H, description="SAG-AFTRA Hand Model & Chef Talent Session Fees", crew_tier=labor_tier, rate_basis="day", units_count=1.0, unit_rate_usd=3000.0, fringes_pct=0.0, total_cost_usd=3000.0),
            AicpLineItemSpec(account_number="I-101", section=AicpSectionCode.SECTION_I, description="Talent Wardrobe Styling & Linen Apron Fittings", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=1000.0, fringes_pct=0.0, total_cost_usd=1000.0),
            AicpLineItemSpec(account_number="J-101", section=AicpSectionCode.SECTION_J, description="Tabletop Rhythmic Macro Editorial & Speed-Ramp Assembly", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=4500.0, fringes_pct=0.0, total_cost_usd=4500.0),
            AicpLineItemSpec(account_number="K-101", section=AicpSectionCode.SECTION_K, description="Binaural ASMR Foley Mixing, Liquid Sizzle & Atmos Mastering", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=4500.0, fringes_pct=0.0, total_cost_usd=4500.0),
            AicpLineItemSpec(account_number="L-101", section=AicpSectionCode.SECTION_L, description="Organic Food Color Grading & Microscopic Clean-up", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=3000.0, fringes_pct=0.0, total_cost_usd=3000.0),
            AicpLineItemSpec(account_number="M-101", section=AicpSectionCode.SECTION_M, description="Production Equipment & Tabletop Soundstage Liability Insurance", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=2000.0, fringes_pct=0.0, total_cost_usd=2000.0),
        ]

    elif "luxury" in domain_key:
        # Senior PM Spec: $220k - $380k -> Target Grand Total: $295,000 (Direct: $236,000)
        labor_tier = CrewLaborTier.TIER_COMMERCIAL_TIER_1
        days = 2
        brand = "Maison de Haute Horlogerie Paris"
        loc = "Architectural Villa & Parisian Modernist Studio"
        line_items = [
            AicpLineItemSpec(account_number="A-101", section=AicpSectionCode.SECTION_A, description="Executive Producer & Parisian Line Producer", crew_tier=labor_tier, rate_basis="prep_wrap", units_count=5.0, unit_rate_usd=4400.0, fringes_pct=0.0, total_cost_usd=22000.0),
            AicpLineItemSpec(account_number="B-101", section=AicpSectionCode.SECTION_B, description="Director of Photography (Vogue / Harper's Bazaar Cinematographer)", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=8000.0, fringes_pct=0.0, total_cost_usd=16000.0),
            AicpLineItemSpec(account_number="B-102", section=AicpSectionCode.SECTION_B, description="Haute Couture Fashion Stylist & Tailoring Team", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=7000.0, fringes_pct=0.0, total_cost_usd=14000.0),
            AicpLineItemSpec(account_number="B-103", section=AicpSectionCode.SECTION_B, description="Celebrity Hair, Makeup & SFX Beauty Team", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=6000.0, fringes_pct=0.0, total_cost_usd=12000.0),
            AicpLineItemSpec(account_number="B-104", section=AicpSectionCode.SECTION_B, description="Gaffer & Chic Chiaroscuro Lighting Electricians", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=4000.0, fringes_pct=0.0, total_cost_usd=8000.0),
            AicpLineItemSpec(account_number="B-105", section=AicpSectionCode.SECTION_B, description="Key Grip & Dolly Grip Master", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=3500.0, fringes_pct=0.0, total_cost_usd=7000.0),
            AicpLineItemSpec(account_number="B-106", section=AicpSectionCode.SECTION_B, description="DIT / Film Emulation Look Technician", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=2500.0, fringes_pct=0.0, total_cost_usd=5000.0),
            AicpLineItemSpec(account_number="B-107", section=AicpSectionCode.SECTION_B, description="DJI Inspire 3 Aerial Cinema Drone Pilot & Spotter", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=3000.0, fringes_pct=0.0, total_cost_usd=6000.0),
            AicpLineItemSpec(account_number="C-101", section=AicpSectionCode.SECTION_C, description="Modernist Architectural Estate Location Fee & Permits", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=28000.0, fringes_pct=0.0, total_cost_usd=28000.0),
            AicpLineItemSpec(account_number="D-101", section=AicpSectionCode.SECTION_D, description="Hero Archive Wardrobe, Haute Jewelry & Silk Fabric Scenics", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=24000.0, fringes_pct=0.0, total_cost_usd=24000.0),
            AicpLineItemSpec(account_number="E-101", section=AicpSectionCode.SECTION_E, description="RED V-Raptor XL 8K VV & Anamorphic ARRI Master Prime Lenses", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=19000.0, fringes_pct=0.0, total_cost_usd=38000.0),
            AicpLineItemSpec(account_number="F-101", section=AicpSectionCode.SECTION_F, description="Diffused Silk Overhead Flyswatter & Wind Machine Rig", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=8000.0, fringes_pct=0.0, total_cost_usd=8000.0),
            AicpLineItemSpec(account_number="G-101", section=AicpSectionCode.SECTION_G, description="Executive VIP Hospitality, Green Room & Artisanal Catering", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=3000.0, fringes_pct=0.0, total_cost_usd=6000.0),
            AicpLineItemSpec(account_number="H-101", section=AicpSectionCode.SECTION_H, description="International Runway Supermodel Session Fee (SAG-AFTRA)", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=7000.0, fringes_pct=0.0, total_cost_usd=14000.0),
            AicpLineItemSpec(account_number="I-101", section=AicpSectionCode.SECTION_I, description="VIP First Class Travel, Security Escort & Dressing Suite", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=5000.0, fringes_pct=0.0, total_cost_usd=5000.0),
            AicpLineItemSpec(account_number="J-101", section=AicpSectionCode.SECTION_J, description="High-Fashion Rhythmic Editorial Assembly & Beauty Cut", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=9000.0, fringes_pct=0.0, total_cost_usd=9000.0),
            AicpLineItemSpec(account_number="K-101", section=AicpSectionCode.SECTION_K, description="Bespoke Minimalist Neoclassical Score & Spatial Audio Mix", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=6000.0, fringes_pct=0.0, total_cost_usd=6000.0),
            AicpLineItemSpec(account_number="L-101", section=AicpSectionCode.SECTION_L, description="35mm Film Grain Emulation & Golden Hour 3D LUT Color Grade", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=5000.0, fringes_pct=0.0, total_cost_usd=5000.0),
            AicpLineItemSpec(account_number="M-101", section=AicpSectionCode.SECTION_M, description="High-Value Haute Horlogerie Guarding & Commercial Production Insurance", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=3000.0, fringes_pct=0.0, total_cost_usd=3000.0),
        ]

    elif "kinetic" in domain_key:
        # Senior PM Spec: $280k - $450k -> Target Grand Total: $360,000 (Direct: $288,000)
        labor_tier = CrewLaborTier.TIER_UNION_DGA_IATSE
        days = 2
        brand = "Vanguard Kinetic Athletics"
        loc = "Red Rock Canyon & Industrial Airfield, NV"
        line_items = [
            AicpLineItemSpec(account_number="A-101", section=AicpSectionCode.SECTION_A, description="Executive Producer & Action Stunt Coordinator", crew_tier=labor_tier, rate_basis="prep_wrap", units_count=4.0, unit_rate_usd=4500.0, fringes_pct=0.0, total_cost_usd=18000.0),
            AicpLineItemSpec(account_number="B-101", section=AicpSectionCode.SECTION_B, description="Director of Photography (Action Sports Specialist, 2 Days)", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=6500.0, fringes_pct=0.0, total_cost_usd=13000.0),
            AicpLineItemSpec(account_number="B-102", section=AicpSectionCode.SECTION_B, description="World Champion FPV Racing Drone Pilots (Dual Unit)", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=6500.0, fringes_pct=0.0, total_cost_usd=13000.0),
            AicpLineItemSpec(account_number="B-103", section=AicpSectionCode.SECTION_B, description="Wire Rigging & Extreme Stunt Safety Coordinators", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=5500.0, fringes_pct=0.0, total_cost_usd=11000.0),
            AicpLineItemSpec(account_number="B-104", section=AicpSectionCode.SECTION_B, description="1st AC & High-Speed Optical Remote Technicians", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=3200.0, fringes_pct=0.0, total_cost_usd=6400.0),
            AicpLineItemSpec(account_number="B-105", section=AicpSectionCode.SECTION_B, description="Gaffer & Heavy Sun Guns High-Speed Lighting Unit", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=4200.0, fringes_pct=0.0, total_cost_usd=8400.0),
            AicpLineItemSpec(account_number="B-106", section=AicpSectionCode.SECTION_B, description="Key Grip & Kinetic Track Arm Riggers", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=4200.0, fringes_pct=0.0, total_cost_usd=8400.0),
            AicpLineItemSpec(account_number="C-101", section=AicpSectionCode.SECTION_C, description="Airfield Tarmac & Red Rock Canyon Film Permits / EMT Medical", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=26000.0, fringes_pct=0.0, total_cost_usd=26000.0),
            AicpLineItemSpec(account_number="D-101", section=AicpSectionCode.SECTION_D, description="Kinetic Performance Suits, Stunt Harnesses & Custom Hardware", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=13000.0, fringes_pct=0.0, total_cost_usd=13000.0),
            AicpLineItemSpec(account_number="E-101", section=AicpSectionCode.SECTION_E, description="ARRI Alexa Mini LF, Freefly Wave High-Speed & FPV Cinelifter Rigs", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=24000.0, fringes_pct=0.0, total_cost_usd=48000.0),
            AicpLineItemSpec(account_number="F-101", section=AicpSectionCode.SECTION_F, description="Pneumatic Air Ratchet Stunt Rigs & Crash Mats", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=11000.0, fringes_pct=0.0, total_cost_usd=11000.0),
            AicpLineItemSpec(account_number="G-101", section=AicpSectionCode.SECTION_G, description="Desert Mobile Craft Services, Hydration & Medical Safety", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=2800.0, fringes_pct=0.0, total_cost_usd=5600.0),
            AicpLineItemSpec(account_number="H-101", section=AicpSectionCode.SECTION_H, description="SAG-AFTRA Olympic Parkour / Acrobat Talent Session Fees", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=7200.0, fringes_pct=0.0, total_cost_usd=14400.0),
            AicpLineItemSpec(account_number="I-101", section=AicpSectionCode.SECTION_I, description="Talent Physiotherapy, Custom Padding & Ground Transportation", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=5000.0, fringes_pct=0.0, total_cost_usd=5000.0),
            AicpLineItemSpec(account_number="J-101", section=AicpSectionCode.SECTION_J, description="Dynamic Kinetic Editorial Assembly & Speed Ramp Post-Production", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=10000.0, fringes_pct=0.0, total_cost_usd=10000.0),
            AicpLineItemSpec(account_number="K-101", section=AicpSectionCode.SECTION_K, description="Industrial Electronic Kinetic Beat & 3D Spatial Audio Soundfield", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=8000.0, fringes_pct=0.0, total_cost_usd=8000.0),
            AicpLineItemSpec(account_number="L-101", section=AicpSectionCode.SECTION_L, description="Wire Rig Paint Removal, Speed Blur VFX & Punchy Contrast Grade", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=8000.0, fringes_pct=0.0, total_cost_usd=8000.0),
            AicpLineItemSpec(account_number="M-101", section=AicpSectionCode.SECTION_M, description="Aviation & High-Risk Stunt Commercial Production Insurance", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=5000.0, fringes_pct=0.0, total_cost_usd=5000.0),
        ]

    elif "hardware" in domain_key:
        # Senior PM Spec: $140k - $240k -> Target Grand Total: $185,000 (Direct: $148,000)
        labor_tier = CrewLaborTier.TIER_COMMERCIAL_TIER_1
        days = 2
        brand = "Quantum Nanotech Semiconductor Labs"
        loc = "ISO-5 Cleanroom Facility, Silicon Valley, CA"
        line_items = [
            AicpLineItemSpec(account_number="A-101", section=AicpSectionCode.SECTION_A, description="Line Producer & Cleanroom Protocol Coordinator", crew_tier=labor_tier, rate_basis="prep_wrap", units_count=4.0, unit_rate_usd=3500.0, fringes_pct=0.0, total_cost_usd=14000.0),
            AicpLineItemSpec(account_number="B-101", section=AicpSectionCode.SECTION_B, description="Director of Photography (Macro Tech Specialist, 2 Days)", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=6000.0, fringes_pct=0.0, total_cost_usd=12000.0),
            AicpLineItemSpec(account_number="B-102", section=AicpSectionCode.SECTION_B, description="Motion Control Robotic Cinebot Operator (Bolt Jr+)", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=5500.0, fringes_pct=0.0, total_cost_usd=11000.0),
            AicpLineItemSpec(account_number="B-103", section=AicpSectionCode.SECTION_B, description="1st AC & Focus Puller (Microscopic Depth of Field)", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=2500.0, fringes_pct=0.0, total_cost_usd=5000.0),
            AicpLineItemSpec(account_number="B-104", section=AicpSectionCode.SECTION_B, description="Gaffer & Anti-Reflective Cleanroom Lighting Tech", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=3000.0, fringes_pct=0.0, total_cost_usd=6000.0),
            AicpLineItemSpec(account_number="B-105", section=AicpSectionCode.SECTION_B, description="Precision Cleanroom Cablecam Operator", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=3000.0, fringes_pct=0.0, total_cost_usd=6000.0),
            AicpLineItemSpec(account_number="B-106", section=AicpSectionCode.SECTION_B, description="DIT / Semiconductor Visual Telemetry Specialist", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=2500.0, fringes_pct=0.0, total_cost_usd=5000.0),
            AicpLineItemSpec(account_number="C-101", section=AicpSectionCode.SECTION_C, description="ISO-5 Cleanroom Stage Rental & Bunny Suit Air Shower Protocol", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=12000.0, fringes_pct=0.0, total_cost_usd=12000.0),
            AicpLineItemSpec(account_number="D-101", section=AicpSectionCode.SECTION_D, description="Silicon Wafer Scenics, Laser Anodized Aluminum Fixtures & Props", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=11000.0, fringes_pct=0.0, total_cost_usd=11000.0),
            AicpLineItemSpec(account_number="E-101", section=AicpSectionCode.SECTION_E, description="Sony Venice 2 8K Cinema Camera & Bolt Jr+ High-Speed Cinebot", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=14000.0, fringes_pct=0.0, total_cost_usd=28000.0),
            AicpLineItemSpec(account_number="F-101", section=AicpSectionCode.SECTION_F, description="Laser Alignment Optics, Coherent Ray Effects & Ion Cleaners", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=6000.0, fringes_pct=0.0, total_cost_usd=6000.0),
            AicpLineItemSpec(account_number="G-101", section=AicpSectionCode.SECTION_G, description="Electrostatic Discharge (ESD) Protection Gear & Crew Catering", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=2000.0, fringes_pct=0.0, total_cost_usd=4000.0),
            AicpLineItemSpec(account_number="H-101", section=AicpSectionCode.SECTION_H, description="SAG-AFTRA Lead Scientist / Research Engineer Talent", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=2000.0, fringes_pct=0.0, total_cost_usd=4000.0),
            AicpLineItemSpec(account_number="I-101", section=AicpSectionCode.SECTION_I, description="Cleanroom ESD Uniform Custom Tailoring", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=2000.0, fringes_pct=0.0, total_cost_usd=2000.0),
            AicpLineItemSpec(account_number="J-101", section=AicpSectionCode.SECTION_J, description="Clean Geometric Editorial & CAD Schematic Alignment", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=8000.0, fringes_pct=0.0, total_cost_usd=8000.0),
            AicpLineItemSpec(account_number="K-101", section=AicpSectionCode.SECTION_K, description="Minimalist Micro-Mechanical ASMR Foley & Resonant Sub-Bass Mix", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=5000.0, fringes_pct=0.0, total_cost_usd=5000.0),
            AicpLineItemSpec(account_number="L-101", section=AicpSectionCode.SECTION_L, description="Semiconductor Wafer Cryptomatte Pass & Clean Blue/White Grade", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=6000.0, fringes_pct=0.0, total_cost_usd=6000.0),
            AicpLineItemSpec(account_number="M-101", section=AicpSectionCode.SECTION_M, description="Cleanroom Equipment & Robotic System Liability Insurance", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=3000.0, fringes_pct=0.0, total_cost_usd=3000.0),
        ]

    elif "architectural" in domain_key:
        # Senior PM Spec: $120k - $210k -> Target Grand Total: $160,000 (Direct: $128,000)
        labor_tier = CrewLaborTier.TIER_COMMERCIAL_TIER_2
        days = 2
        brand = "Atelier Sanctuary Works"
        loc = "Brutalist Concrete Pavilion & Zen Water Sanctuary, Kyoto / Switzerland"
        line_items = [
            AicpLineItemSpec(account_number="A-101", section=AicpSectionCode.SECTION_A, description="Line Producer & Architectural Access Permits Supervisor", crew_tier=labor_tier, rate_basis="prep_wrap", units_count=4.0, unit_rate_usd=3000.0, fringes_pct=0.0, total_cost_usd=12000.0),
            AicpLineItemSpec(account_number="B-101", section=AicpSectionCode.SECTION_B, description="Director of Photography (Architectural & Natural Light Master)", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=5500.0, fringes_pct=0.0, total_cost_usd=11000.0),
            AicpLineItemSpec(account_number="B-102", section=AicpSectionCode.SECTION_B, description="1st AC & Geometrical Lens Technician (Shift/Tilt Specialists)", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=2500.0, fringes_pct=0.0, total_cost_usd=5000.0),
            AicpLineItemSpec(account_number="B-103", section=AicpSectionCode.SECTION_B, description="Gaffer & Bounce Board / Negative Fill Grips", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=2500.0, fringes_pct=0.0, total_cost_usd=5000.0),
            AicpLineItemSpec(account_number="B-104", section=AicpSectionCode.SECTION_B, description="Key Grip & Heavy Precision Slider Dolly Operator", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=2500.0, fringes_pct=0.0, total_cost_usd=5000.0),
            AicpLineItemSpec(account_number="B-105", section=AicpSectionCode.SECTION_B, description="DJI Inspire 3 Aerial Drone RPIC (Part 107 Compliant)", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=3500.0, fringes_pct=0.0, total_cost_usd=7000.0),
            AicpLineItemSpec(account_number="B-106", section=AicpSectionCode.SECTION_B, description="DIT / ACES Photographic Colorist", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=2500.0, fringes_pct=0.0, total_cost_usd=5000.0),
            AicpLineItemSpec(account_number="C-101", section=AicpSectionCode.SECTION_C, description="Pritzker Landmark Pavilion Location Fee & Drone Heritage Clearance", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=16000.0, fringes_pct=0.0, total_cost_usd=16000.0),
            AicpLineItemSpec(account_number="D-101", section=AicpSectionCode.SECTION_D, description="Minimalist Bronze Furnishings & Architectural Flora Styling", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=8000.0, fringes_pct=0.0, total_cost_usd=8000.0),
            AicpLineItemSpec(account_number="E-101", section=AicpSectionCode.SECTION_E, description="ARRI Alexa Mini LF & Arri Signature Prime / Tilt-Shift Lens Package", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=12000.0, fringes_pct=0.0, total_cost_usd=24000.0),
            AicpLineItemSpec(account_number="F-101", section=AicpSectionCode.SECTION_F, description="Water Mirror Reflection Rig & Micro-Mist Atmosphere", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=4000.0, fringes_pct=0.0, total_cost_usd=4000.0),
            AicpLineItemSpec(account_number="G-101", section=AicpSectionCode.SECTION_G, description="Quiet Environmental Power Generation & Boutique Catering", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=2000.0, fringes_pct=0.0, total_cost_usd=4000.0),
            AicpLineItemSpec(account_number="H-101", section=AicpSectionCode.SECTION_H, description="Solo Contemplative Figure Talent (SAG-AFTRA)", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=2000.0, fringes_pct=0.0, total_cost_usd=4000.0),
            AicpLineItemSpec(account_number="I-101", section=AicpSectionCode.SECTION_I, description="Architectural Linen Garments & Custom Sandal Fittings", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=2000.0, fringes_pct=0.0, total_cost_usd=2000.0),
            AicpLineItemSpec(account_number="J-101", section=AicpSectionCode.SECTION_J, description="Contemplative Static Framing Editorial Assembly", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=6000.0, fringes_pct=0.0, total_cost_usd=6000.0),
            AicpLineItemSpec(account_number="K-101", section=AicpSectionCode.SECTION_K, description="Acoustic Room Impulse Response & Monastic Drone Soundscape", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=4000.0, fringes_pct=0.0, total_cost_usd=4000.0),
            AicpLineItemSpec(account_number="L-101", section=AicpSectionCode.SECTION_L, description="Pure Concrete Texture Preservation & Zen Neutral Color Grade", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=4000.0, fringes_pct=0.0, total_cost_usd=4000.0),
            AicpLineItemSpec(account_number="M-101", section=AicpSectionCode.SECTION_M, description="Architectural Heritage Site Preservation & Liability Insurance", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=2000.0, fringes_pct=0.0, total_cost_usd=2000.0),
        ]

    else:
        # Default Commercial Production Package
        labor_tier = CrewLaborTier.TIER_COMMERCIAL_TIER_1
        days = 2
        brand = "Global Commercial Advertiser"
        loc = "Universal Studios Soundstage, Los Angeles, CA"
        line_items = [
            AicpLineItemSpec(account_number="A-101", section=AicpSectionCode.SECTION_A, description="Executive Producer & Production Supervisor", crew_tier=labor_tier, rate_basis="prep_wrap", units_count=4.0, unit_rate_usd=3000.0, fringes_pct=0.0, total_cost_usd=12000.0),
            AicpLineItemSpec(account_number="B-101", section=AicpSectionCode.SECTION_B, description="Director of Photography & Camera Operators", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=6000.0, fringes_pct=0.0, total_cost_usd=12000.0),
            AicpLineItemSpec(account_number="B-102", section=AicpSectionCode.SECTION_B, description="Lighting, Grip & Sound Technicians", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=7500.0, fringes_pct=0.0, total_cost_usd=15000.0),
            AicpLineItemSpec(account_number="B-103", section=AicpSectionCode.SECTION_B, description="Aerial Drone Pilot & DIT Offload Specialist", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=4500.0, fringes_pct=0.0, total_cost_usd=9000.0),
            AicpLineItemSpec(account_number="C-101", section=AicpSectionCode.SECTION_C, description="Studio Soundstage & City Filming Permits", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=14000.0, fringes_pct=0.0, total_cost_usd=14000.0),
            AicpLineItemSpec(account_number="D-101", section=AicpSectionCode.SECTION_D, description="Art Direction, Props & Wardrobe Package", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=10000.0, fringes_pct=0.0, total_cost_usd=10000.0),
            AicpLineItemSpec(account_number="E-101", section=AicpSectionCode.SECTION_E, description="Cinema Camera Package, Lighting Truck & Drone System", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=11000.0, fringes_pct=0.0, total_cost_usd=22000.0),
            AicpLineItemSpec(account_number="F-101", section=AicpSectionCode.SECTION_F, description="Practical Effects & Stage Rigging", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=5000.0, fringes_pct=0.0, total_cost_usd=5000.0),
            AicpLineItemSpec(account_number="G-101", section=AicpSectionCode.SECTION_G, description="Production Expenses, Catering & Craft Services", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=2500.0, fringes_pct=0.0, total_cost_usd=5000.0),
            AicpLineItemSpec(account_number="H-101", section=AicpSectionCode.SECTION_H, description="SAG-AFTRA Principal On-Camera Talent", crew_tier=labor_tier, rate_basis="day", units_count=2.0, unit_rate_usd=3000.0, fringes_pct=0.0, total_cost_usd=6000.0),
            AicpLineItemSpec(account_number="I-101", section=AicpSectionCode.SECTION_I, description="Talent Wardrobe Styling & Travel", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=3000.0, fringes_pct=0.0, total_cost_usd=3000.0),
            AicpLineItemSpec(account_number="J-101", section=AicpSectionCode.SECTION_J, description="Offline Editorial & Master Assembly", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=8000.0, fringes_pct=0.0, total_cost_usd=8000.0),
            AicpLineItemSpec(account_number="K-101", section=AicpSectionCode.SECTION_K, description="Diegetic Sound Design, Score & 5.1 Re-Recording Mix", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=6000.0, fringes_pct=0.0, total_cost_usd=6000.0),
            AicpLineItemSpec(account_number="L-101", section=AicpSectionCode.SECTION_L, description="3D LUT Color Grade & Flame Finishing", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=5000.0, fringes_pct=0.0, total_cost_usd=5000.0),
            AicpLineItemSpec(account_number="M-101", section=AicpSectionCode.SECTION_M, description="Production General Liability & Equipment Insurance", crew_tier=labor_tier, rate_basis="flat", units_count=1.0, unit_rate_usd=3000.0, fringes_pct=0.0, total_cost_usd=3000.0),
        ]

    top_sheet = calculate_aicp_top_sheet(line_items, production_fee_pct=15.0, contingency_pct=10.0)

    return MasterAicpBidSpec(
        project_title=title,
        client_brand=brand,
        agency_name="Omni Creative Partners",
        production_company="Omni Studio Productions",
        shoot_days_count=days,
        shoot_location=loc,
        currency="USD",
        labor_tier=labor_tier,
        line_items=line_items,
        top_sheet=top_sheet,
    )


def _normalize_domain_key(bible_or_domain: Union[MasterProductionBible, DomainArchetype, str]) -> str:
    """Resolve a MasterProductionBible, DomainArchetype, or raw string to one of the 6 domain keys."""
    if isinstance(bible_or_domain, MasterProductionBible):
        domain = bible_or_domain.domain_archetype or classify_brief_domain(
            f"{bible_or_domain.project_title} {bible_or_domain.logline}"
        )
    elif hasattr(bible_or_domain, "domain_archetype"):
        domain = getattr(bible_or_domain, "domain_archetype", "architectural_sanctuary") or "architectural_sanctuary"
    else:
        domain = bible_or_domain
    raw = str(domain.value if hasattr(domain, "value") else domain).lower()
    if "automotive" in raw:
        return "automotive_robotics"
    if "culinary" in raw or "asmr" in raw:
        return "culinary_asmr"
    if "luxury" in raw or "fashion" in raw:
        return "luxury_fashion"
    if "kinetic" in raw or "action" in raw:
        return "kinetic_action"
    if "hardware" in raw or "tech" in raw:
        return "tech_hardware"
    return "architectural_sanctuary"


_DOMAIN_REFRAME_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "platforms": [
            SocialDeliveryPlatform.YOUTUBE_SHORTS_9X16,
            SocialDeliveryPlatform.REELS_9X16,
            SocialDeliveryPlatform.TIKTOK_9X16,
            SocialDeliveryPlatform.META_FEED_4X5,
            SocialDeliveryPlatform.CINEMA_239,
        ],
        "pan_mode": ReframePanMode.LINEAR_TRACK,
        "coi_x": 0.50,
        "coi_y": 0.48,
        "cta_endcard_sec": 2.5,
    },
    "culinary_asmr": {
        "platforms": [
            SocialDeliveryPlatform.TIKTOK_9X16,
            SocialDeliveryPlatform.REELS_9X16,
            SocialDeliveryPlatform.META_FEED_4X5,
            SocialDeliveryPlatform.YOUTUBE_SHORTS_9X16,
            SocialDeliveryPlatform.BROADCAST_TV,
        ],
        "pan_mode": ReframePanMode.STATIC_LOCK,
        "coi_x": 0.50,
        "coi_y": 0.48,
        "cta_endcard_sec": 2.0,
    },
    "luxury_fashion": {
        "platforms": [
            SocialDeliveryPlatform.REELS_9X16,
            SocialDeliveryPlatform.META_FEED_4X5,
            SocialDeliveryPlatform.TIKTOK_9X16,
            SocialDeliveryPlatform.CINEMA_239,
            SocialDeliveryPlatform.BROADCAST_TV,
        ],
        "pan_mode": ReframePanMode.EASE_IN_OUT_COI,
        "coi_x": 0.48,
        "coi_y": 0.44,
        "cta_endcard_sec": 2.5,
    },
    "kinetic_action": {
        "platforms": [
            SocialDeliveryPlatform.TIKTOK_9X16,
            SocialDeliveryPlatform.YOUTUBE_SHORTS_9X16,
            SocialDeliveryPlatform.REELS_9X16,
            SocialDeliveryPlatform.META_FEED_4X5,
            SocialDeliveryPlatform.BROADCAST_TV,
        ],
        "pan_mode": ReframePanMode.LINEAR_TRACK,
        "coi_x": 0.50,
        "coi_y": 0.46,
        "cta_endcard_sec": 2.0,
    },
    "tech_hardware": {
        "platforms": [
            SocialDeliveryPlatform.YOUTUBE_SHORTS_9X16,
            SocialDeliveryPlatform.META_FEED_4X5,
            SocialDeliveryPlatform.REELS_9X16,
            SocialDeliveryPlatform.TIKTOK_9X16,
            SocialDeliveryPlatform.BROADCAST_TV,
        ],
        "pan_mode": ReframePanMode.STATIC_LOCK,
        "coi_x": 0.50,
        "coi_y": 0.48,
        "cta_endcard_sec": 2.5,
    },
    "architectural_sanctuary": {
        "platforms": [
            SocialDeliveryPlatform.REELS_9X16,
            SocialDeliveryPlatform.META_FEED_4X5,
            SocialDeliveryPlatform.YOUTUBE_SHORTS_9X16,
            SocialDeliveryPlatform.TIKTOK_9X16,
            SocialDeliveryPlatform.CINEMA_239,
        ],
        "pan_mode": ReframePanMode.PILLARBOX_SAFE,
        "coi_x": 0.50,
        "coi_y": 0.46,
        "cta_endcard_sec": 2.5,
    },
}

_PLATFORM_TO_RATIO: Dict[SocialDeliveryPlatform, DeliverableAspectRatio] = {
    SocialDeliveryPlatform.BROADCAST_TV: DeliverableAspectRatio.RATIO_16_9,
    SocialDeliveryPlatform.TIKTOK_9X16: DeliverableAspectRatio.RATIO_9_16,
    SocialDeliveryPlatform.REELS_9X16: DeliverableAspectRatio.RATIO_9_16,
    SocialDeliveryPlatform.YOUTUBE_SHORTS_9X16: DeliverableAspectRatio.RATIO_9_16,
    SocialDeliveryPlatform.META_FEED_4X5: DeliverableAspectRatio.RATIO_4_5,
    SocialDeliveryPlatform.CINEMA_239: DeliverableAspectRatio.RATIO_2_39_1,
}


def get_domain_reframe_manifest(
    bible_or_domain: Union[MasterProductionBible, DomainArchetype, str],
    scenes: Optional[List[ScenePromptSpec]] = None,
) -> DeliveryReframeManifestSpec:
    """Calibrate multi-aspect social reframe, safe-zone crop windows, and cutdown timelines across all 6 domain archetypes (PM-FEAT-021)."""
    domain_key = _normalize_domain_key(bible_or_domain)
    cfg = _DOMAIN_REFRAME_CALIBRATIONS[domain_key]
    manifest = synthesize_default_reframe_manifest(bible_or_domain, scenes=scenes)
    platforms: List[SocialDeliveryPlatform] = list(cfg["platforms"])
    pan_mode: ReframePanMode = cfg["pan_mode"]
    coi_x: float = cfg["coi_x"]
    coi_y: float = cfg["coi_y"]

    manifest.target_platforms = platforms
    for sr in manifest.scene_reframes:
        sr.center_of_interest_x = coi_x
        sr.center_of_interest_y = coi_y
        sr.pan_mode = pan_mode
        if pan_mode in (ReframePanMode.STATIC_LOCK, ReframePanMode.PILLARBOX_SAFE):
            sr.pan_start_coi_x = coi_x
            sr.pan_end_coi_x = coi_x
        else:
            sr.pan_start_coi_x = max(0.0, round(coi_x - 0.04, 3))
            sr.pan_end_coi_x = min(1.0, round(coi_x + 0.04, 3))
        windows = [
            calculate_aspect_crop_window(
                target_aspect_ratio=_PLATFORM_TO_RATIO[plat],
                center_of_interest_x=coi_x,
                center_of_interest_y=coi_y,
                platform=plat,
                pan_mode=pan_mode,
            )
            for plat in platforms
        ]
        # Include 1:1 social square feed crop alongside primary platform deliverables
        windows.append(
            calculate_aspect_crop_window(
                target_aspect_ratio=DeliverableAspectRatio.RATIO_1_1,
                center_of_interest_x=coi_x,
                center_of_interest_y=coi_y,
                platform=SocialDeliveryPlatform.META_FEED_4X5,
                pan_mode=pan_mode,
            )
        )
        sr.crop_windows = windows
        sr.all_platforms_cleared = all(w.ui_clearance_ok for w in sr.crop_windows)
        sr.prompt_token = format_reframe_prompt_token(sr)

    for cut in manifest.cutdown_versions:
        cut.target_platform = platforms[0]
        cut.cta_endcard_sec = float(cfg["cta_endcard_sec"])

    manifest.safe_zone_audit_passed = all(sr.all_platforms_cleared for sr in manifest.scene_reframes)
    manifest.deliverable_matrix_count = sum(len(sr.crop_windows) for sr in manifest.scene_reframes)
    manifest.prompt_token = format_reframe_prompt_token(manifest)
    return manifest


_DOMAIN_BROADCAST_QC_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "standard": BroadcastLoudnessStandard.ATSC_A85,
        "ad_id_prefix": "AUTO",
        "audio_config": "Stereo L/R + 5.1 Surround (ATSC A/85)",
        "codec_profile": "Apple ProRes 422 HQ / XDCAM HD422 50Mbps",
        "legal_disclaimer": True,
        "territory": "North America Broadcast + Global Paid Digital",
    },
    "culinary_asmr": {
        "standard": BroadcastLoudnessStandard.EBU_R128,
        "ad_id_prefix": "CULN",
        "audio_config": "Binaural Stereo L/R + 5.1 ASMR Bed (EBU R128)",
        "codec_profile": "Apple ProRes 422 HQ 10-bit Rec.709",
        "legal_disclaimer": False,
        "territory": "North America, EMEA & APAC Broadcast + Social",
    },
    "luxury_fashion": {
        "standard": BroadcastLoudnessStandard.EBU_R128,
        "ad_id_prefix": "LUXF",
        "audio_config": "Stereo L/R + 7.1.4 Cinema Master (EBU R128)",
        "codec_profile": "Apple ProRes 4444 XQ / DCP-Ready",
        "legal_disclaimer": False,
        "territory": "Worldwide Flagship, Broadcast & EMEA Cinema",
    },
    "kinetic_action": {
        "standard": BroadcastLoudnessStandard.ATSC_A85,
        "ad_id_prefix": "KINT",
        "audio_config": "Stereo L/R + 5.1 Ambisonic Surround (ATSC A/85)",
        "codec_profile": "Apple ProRes 422 HQ / Broadcast MXF OP1a",
        "legal_disclaimer": True,
        "territory": "Global Broadcast, Stadium & Paid Social",
    },
    "tech_hardware": {
        "standard": BroadcastLoudnessStandard.EBU_R128,
        "ad_id_prefix": "TECH",
        "audio_config": "Stereo L/R + 5.1 Precision Stem (EBU R128)",
        "codec_profile": "Apple ProRes 422 HQ / Keynote 4K60 Master",
        "legal_disclaimer": False,
        "territory": "Worldwide Product Launch, OTT & Keynote",
    },
    "architectural_sanctuary": {
        "standard": BroadcastLoudnessStandard.EBU_R128,
        "ad_id_prefix": "ARCH",
        "audio_config": "B-Format Ambisonic + Stereo L/R (EBU R128)",
        "codec_profile": "Apple ProRes 422 HQ / EBU R103 Broadcast",
        "legal_disclaimer": False,
        "territory": "Global Broadcast, Museum & Architectural Press",
    },
}


def get_domain_broadcast_qc_spec(
    bible_or_domain: Union[MasterProductionBible, DomainArchetype, str],
    scenes: Optional[List[ScenePromptSpec]] = None,
) -> MasterBroadcastQcSpec:
    """Calibrate Broadcast QC, PSE flash-safety, loudness compliance, and rights clearances across all 6 domain archetypes (PM-FEAT-022)."""
    domain_key = _normalize_domain_key(bible_or_domain)
    cfg = _DOMAIN_BROADCAST_QC_CALIBRATIONS[domain_key]
    spec = synthesize_default_broadcast_qc_spec(
        bible_or_domain,
        scenes=scenes,
        standard=cfg["standard"],
    )
    spec.trafficking_slate.ad_id_isci = f"OMNI{cfg['ad_id_prefix']}{spec.trafficking_slate.spot_length_sec:02d}H"
    spec.trafficking_slate.audio_config = cfg["audio_config"]
    spec.trafficking_slate.video_codec_profile = cfg["codec_profile"]
    spec.trafficking_slate.legal_disclaimer_required = bool(cfg["legal_disclaimer"])
    for rec in spec.clearance_records:
        rec.territory = cfg["territory"]
    spec.prompt_token = format_broadcast_qc_prompt_token(spec)
    return spec


_DOMAIN_CONTINUITY_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "culinary_asmr": {
        "screen_direction": ScreenDirection.STATIC_CENTERED,
        "axis_side": "A_SIDE",
        "master_axis_deg": 0.0,
        "shot_scales": [ShotScaleSize.MS, ShotScaleSize.MCU, ShotScaleSize.CU, ShotScaleSize.ECU],
        "cut_type_followup": EditorialCutType.MATCH_ON_ACTION,
        "aim_azimuths": [90.0, 56.0, 122.0, 88.0],
        "focal_lengths": [50, 65, 85, 100],
        "eyeline_deg": 0.0,
        "stage_width": 4.5,
        "stage_depth": 3.5,
        "cam_height": 1.25,
        "cam_distances": [1.8, 1.5, 1.2, 0.9],
        "kelvin": 3600,
        "default_scene_titles": [
            "Tabletop Mise-en-Place",
            "Artisan Prep & Heat",
            "Tactile Pour & Glaze",
            "Hero Garnish & Steam",
        ],
        "primary_entity": ("Chef Prep Hands", "talent", -0.4, 0.1, 0.0, 0.0, 0.0, "#38BDF8"),
        "anchor_entity": ("Hero Culinary Plating Dish", "hero_product", 0.3, 0.4, 180.0, 0.0, 0.0, "#F59E0B"),
        "notes_label": "Tabletop locked A-side axis",
    },
    "automotive_robotics": {
        "screen_direction": ScreenDirection.LEFT_TO_RIGHT,
        "axis_side": "A_SIDE",
        "master_axis_deg": 0.0,
        "shot_scales": [ShotScaleSize.EWS, ShotScaleSize.WS, ShotScaleSize.MLS, ShotScaleSize.MS],
        "cut_type_followup": EditorialCutType.MATCH_ON_ACTION,
        "aim_azimuths": [64.0, 98.0, 60.0, 102.0],
        "focal_lengths": [24, 28, 35, 50],
        "eyeline_deg": 15.0,
        "stage_width": 24.0,
        "stage_depth": 14.0,
        "cam_height": 1.1,
        "cam_distances": [5.2, 4.2, 3.4, 2.8],
        "kelvin": 5600,
        "default_scene_titles": [
            "Rolling Telemetry Ignition",
            "Lateral Pursuit Acceleration",
            "Robotic Chassis Apex",
            "Wet Tarmac Horizon Lock",
        ],
        "primary_entity": ("Autonomous Hypercar Chassis", "vehicle", -2.4, 0.5, 0.0, 4.2, 0.0, "#38BDF8"),
        "anchor_entity": ("Russian Arm Pursuit Rig", "prop", -3.2, -1.8, 0.0, 4.2, 0.0, "#F59E0B"),
        "notes_label": "Lateral left-to-right pursuit vector",
    },
    "luxury_fashion": {
        "screen_direction": ScreenDirection.TOWARD_CAMERA,
        "axis_side": "A_SIDE",
        "master_axis_deg": 0.0,
        "shot_scales": [ShotScaleSize.MCU, ShotScaleSize.CU, ShotScaleSize.MCU, ShotScaleSize.CU],
        "cut_type_followup": EditorialCutType.EYELINE_CUT,
        "aim_azimuths": [90.0, 56.0, 122.0, 88.0],
        "focal_lengths": [65, 85, 50, 85],
        "eyeline_deg": 0.0,
        "stage_width": 10.0,
        "stage_depth": 8.0,
        "cam_height": 1.55,
        "cam_distances": [2.2, 1.7, 2.2, 1.7],
        "kelvin": 4800,
        "default_scene_titles": [
            "Symmetrical Runway Approach",
            "Couture Eyeline Close-Up",
            "Flagship Corridor Stride",
            "Climactic Hero Silhouette",
        ],
        "primary_entity": ("Lead Runway Talent", "talent", 0.0, 0.2, 270.0, 0.0, 1.1, "#38BDF8"),
        "anchor_entity": ("Hero Couture Accessory", "hero_product", 0.5, 0.6, 270.0, 0.0, 0.0, "#F59E0B"),
        "notes_label": "Symmetrical eyeline MCU->CU progression",
    },
    "kinetic_action": {
        "screen_direction": ScreenDirection.LEFT_TO_RIGHT,
        "axis_side": "A_SIDE",
        "master_axis_deg": 0.0,
        "shot_scales": [ShotScaleSize.WS, ShotScaleSize.MS, ShotScaleSize.MCU, ShotScaleSize.CU],
        "cut_type_followup": EditorialCutType.MATCH_ON_ACTION,
        "aim_azimuths": [56.0, 92.0, 126.0, 74.0],
        "focal_lengths": [28, 35, 50, 85],
        "eyeline_deg": 15.0,
        "stage_width": 16.0,
        "stage_depth": 12.0,
        "cam_height": 1.4,
        "cam_distances": [4.0, 3.0, 2.2, 1.8],
        "kelvin": 5200,
        "default_scene_titles": [
            "Kinetic Launch & Vector",
            "Match-on-Action Drive",
            "Aerodynamic Peak Tension",
            "Impact Lock & Settle",
        ],
        "primary_entity": ("Kinetic Athlete / Performer", "talent", -1.4, 0.2, 0.0, 2.6, 0.0, "#38BDF8"),
        "anchor_entity": ("Technical Impact Anchor", "hero_product", 1.6, 0.5, 180.0, 0.0, 0.0, "#F59E0B"),
        "notes_label": "Dynamic match-on-action axis",
    },
    "tech_hardware": {
        "screen_direction": ScreenDirection.STATIC_CENTERED,
        "axis_side": "A_SIDE",
        "master_axis_deg": 0.0,
        "shot_scales": [ShotScaleSize.MS, ShotScaleSize.MCU, ShotScaleSize.CU, ShotScaleSize.ECU],
        "cut_type_followup": EditorialCutType.MATCH_ON_ACTION,
        "aim_azimuths": [55.0, 89.0, 123.0, 72.0],
        "focal_lengths": [50, 65, 85, 100],
        "eyeline_deg": 0.0,
        "stage_width": 6.0,
        "stage_depth": 6.0,
        "cam_height": 1.35,
        "cam_distances": [2.4, 1.9, 1.5, 1.1],
        "kelvin": 6000,
        "default_scene_titles": [
            "Cleanroom Chassis Reveal",
            "Orbital Chamfer Sweep",
            "Precision Hinge Articulation",
            "Silicon Macro Specular",
        ],
        "primary_entity": ("Anodized Hardware Flagship", "hero_product", 0.0, 0.3, 270.0, 0.0, 0.0, "#38BDF8"),
        "anchor_entity": ("Precision Moco Turntable", "prop", 0.0, -0.4, 90.0, 0.0, 0.0, "#F59E0B"),
        "notes_label": "Cleanroom precision orbital axis",
    },
    "architectural_sanctuary": {
        "screen_direction": ScreenDirection.TOWARD_CAMERA,
        "axis_side": "A_SIDE",
        "master_axis_deg": 0.0,
        "shot_scales": [ShotScaleSize.WS, ShotScaleSize.MLS, ShotScaleSize.MS, ShotScaleSize.MCU],
        "cut_type_followup": EditorialCutType.HARD_CUT,
        "aim_azimuths": [90.0, 56.0, 122.0, 88.0],
        "focal_lengths": [24, 35, 50, 65],
        "eyeline_deg": 0.0,
        "stage_width": 14.0,
        "stage_depth": 10.0,
        "cam_height": 1.5,
        "cam_distances": [4.2, 3.3, 2.6, 2.0],
        "kelvin": 5400,
        "default_scene_titles": [
            "Wide Spatial Sanctuary",
            "Architectural Daylight Reveal",
            "Medium Material Harmony",
            "Tactile Sanctuary Anchor",
        ],
        "primary_entity": ("Sanctuary Architectural Anchor", "hero_product", 0.0, 0.8, 270.0, 0.0, 0.0, "#F59E0B"),
        "anchor_entity": ("Bespoke Interior Element", "prop", -1.0, 0.2, 0.0, 0.0, 0.6, "#38BDF8"),
        "notes_label": "Architectural wide-to-medium axial reveal",
    },
}


def get_domain_continuity_blocking_spec(
    bible_or_domain: Union[MasterProductionBible, DomainArchetype, str],
    scenes: Optional[List[ScenePromptSpec]] = None,
    project_title: str = "Omni Production",
) -> MasterContinuityBlockingSpec:
    """Calibrate 180-degree axis lock, shot scale progression, screen direction, and blocking entities across all 6 domain archetypes (PM-FEAT-023)."""
    domain_key = _normalize_domain_key(bible_or_domain)
    cfg = _DOMAIN_CONTINUITY_CALIBRATIONS[domain_key]

    if isinstance(bible_or_domain, MasterProductionBible):
        eff_title = bible_or_domain.project_title if project_title == "Omni Production" else project_title
        eff_scenes: List[Optional[ScenePromptSpec]] = list(scenes if scenes is not None else (bible_or_domain.scenes or []))
        is_mode_b = bible_or_domain.storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
    else:
        eff_title = project_title
        eff_scenes = list(scenes) if scenes is not None else []
        is_mode_b = False

    if not eff_scenes:
        eff_scenes = [None] * len(cfg["default_scene_titles"])

    screen_dir: ScreenDirection = cfg["screen_direction"]
    axis_side: str = cfg["axis_side"]
    axis_deg: float = float(cfg["master_axis_deg"])
    eyeline_deg: float = float(cfg["eyeline_deg"])
    base_kelvin: int = int(cfg["kelvin"])

    blockings: List[SceneBlockingSpec] = []
    prev_kelvin: Optional[int] = None

    for idx, sc in enumerate(eff_scenes, start=1):
        slot = (idx - 1) % len(cfg["shot_scales"])
        eff_idx = sc.scene_index if sc is not None else idx
        eff_scene_title = (
            (sc.scene_title if sc is not None and sc.scene_title else None)
            or cfg["default_scene_titles"][(idx - 1) % len(cfg["default_scene_titles"])]
        )
        shot_scale: ShotScaleSize = cfg["shot_scales"][slot]
        aim_deg: float = float(cfg["aim_azimuths"][slot])
        focal_mm = (
            int(getattr(sc.craft_camera, "focal_length_mm", 0) or 0)
            if sc is not None and getattr(sc, "craft_camera", None) is not None
            else 0
        ) or int(cfg["focal_lengths"][slot])
        fov_deg = round(math.degrees(2.0 * math.atan(36.0 / (2.0 * max(8.0, float(focal_mm))))), 1)

        is_ext = bool(
            is_mode_b
            or (
                sc is not None
                and re.search(r"\+10s|extension", getattr(sc, "timestamp_range", "") or "", re.IGNORECASE)
            )
        )
        if idx == 1:
            cut_in = EditorialCutType.HARD_CUT
        elif is_ext:
            cut_in = EditorialCutType.CONTINUOUS_EXTENSION
        else:
            cut_in = cfg["cut_type_followup"]

        # Resolve Kelvin while guaranteeing <= 1500K continuity across cuts
        scene_kelvin = base_kelvin
        if sc is not None:
            lighting = getattr(sc, "lighting_rig", None)
            if lighting is not None and getattr(lighting, "fixtures", None):
                k_vals = [
                    float(k)
                    for f in lighting.fixtures
                    for k in (getattr(f, "cct_kelvin", getattr(f, "color_temp_k", None)),)
                    if k is not None
                ]
                if k_vals:
                    scene_kelvin = int(round(sum(k_vals) / len(k_vals)))
            else:
                m_k = re.search(r"\b(\d{4})K\b", getattr(sc, "omni_prose_prompt", "") or "")
                if m_k:
                    parsed_k = int(m_k.group(1))
                    if 2000 <= parsed_k <= 12000:
                        scene_kelvin = parsed_k
        if prev_kelvin is not None and abs(scene_kelvin - prev_kelvin) > 1500:
            scene_kelvin = prev_kelvin + (1200 if scene_kelvin > prev_kelvin else -1200)
        prev_kelvin = scene_kelvin

        rad = math.radians(aim_deg)
        cam_dist = float(cfg["cam_distances"][slot])
        cam_x = round(-cam_dist * math.cos(rad), 2)
        cam_y = round(-abs(cam_dist * math.sin(rad)) - 0.5, 2)

        p_label, p_role, px, py, pface, pdx, pdy, phex = cfg["primary_entity"]
        a_label, a_role, ax, ay, aface, adx, ady, ahex = cfg["anchor_entity"]
        entities = [
            StageBlockingEntity(
                entity_id=f"{domain_key}_primary_s{eff_idx}",
                label=p_label,
                role=p_role,
                x_meters=float(px),
                y_meters=float(py),
                facing_deg=float(pface),
                eyeline_deg=eyeline_deg,
                motion_dx_meters=float(pdx),
                motion_dy_meters=float(pdy),
                screen_direction=screen_dir,
                color_hex=phex,
            ),
            StageBlockingEntity(
                entity_id=f"{domain_key}_anchor_s{eff_idx}",
                label=a_label,
                role=a_role,
                x_meters=float(ax),
                y_meters=float(ay),
                facing_deg=float(aface),
                eyeline_deg=-eyeline_deg if eyeline_deg else 0.0,
                motion_dx_meters=float(adx),
                motion_dy_meters=float(ady),
                screen_direction=ScreenDirection.STATIC_CENTERED if adx == 0.0 and ady == 0.0 else screen_dir,
                color_hex=ahex,
            ),
        ]

        cam = CameraAxisPlacement(
            camera_id=f"CAM_{domain_key[:4].upper()}_S{eff_idx}",
            x_meters=cam_x,
            y_meters=cam_y,
            aim_azimuth_deg=round(aim_deg, 1),
            fov_deg=fov_deg,
            focal_length_mm=focal_mm,
            axis_side=axis_side,
            axis_angle_deg=axis_deg,
            height_meters=float(cfg["cam_height"]),
        )

        blk = SceneBlockingSpec(
            scene_index=eff_idx,
            scene_title=eff_scene_title,
            screen_direction=screen_dir,
            shot_scale=shot_scale,
            cut_type_in=cut_in,
            line_of_action_deg=axis_deg,
            axis_side=axis_side,
            eyeline_angle_deg=eyeline_deg,
            one_eighty_lock_ok=True,
            color_temp_kelvin=scene_kelvin,
            stage_width_meters=float(cfg["stage_width"]),
            stage_depth_meters=float(cfg["stage_depth"]),
            camera=cam,
            entities=entities,
            blocking_notes=(
                f"{cfg['notes_label']} ({domain_key}): {axis_side} at {aim_deg:.0f}deg, "
                f"{shot_scale.value} ({focal_mm}mm), dir={screen_dir.value}."
            ),
        )
        blk.prompt_token = format_continuity_prompt_token(blk)
        blockings.append(blk)

    cut_checks: List[InterSceneCutCheckSpec] = []
    for i in range(len(blockings) - 1):
        chk = evaluate_180_axis_and_30_rule(
            blockings[i],
            blockings[i + 1],
            prev_kelvin=blockings[i].color_temp_kelvin,
            next_kelvin=blockings[i + 1].color_temp_kelvin,
        )
        cut_checks.append(chk)

    axis_violations_count = sum(len(c.violations) for c in cut_checks)
    warnings_count = sum(len(c.warnings) for c in cut_checks)
    all_180 = all(b.one_eighty_lock_ok for b in blockings) and all(c.axis_preserved for c in cut_checks)
    all_30 = all(c.thirty_degree_rule_ok for c in cut_checks)
    all_kelvin = all(c.kelvin_continuity_ok for c in cut_checks)
    continuity_passed = all_180 and all_30 and all_kelvin and axis_violations_count == 0
    overall_continuity_score = round(
        max(0.0, 100.0 - (15.0 * axis_violations_count) - (2.0 * warnings_count)),
        2,
    )

    manifest = MasterContinuityBlockingSpec(
        project_title=eff_title,
        dominant_screen_direction=screen_dir,
        master_axis_deg=axis_deg,
        master_axis_side=axis_side,
        scene_blockings=blockings,
        cut_checks=cut_checks,
        all_180_axis_locked=all_180,
        all_30_rule_passed=all_30,
        all_kelvin_continuous=all_kelvin,
        continuity_passed=continuity_passed,
        overall_continuity_score=overall_continuity_score,
        axis_violations_count=axis_violations_count,
    )
    manifest.prompt_token = format_continuity_prompt_token(manifest)
    return manifest


_DOMAIN_CLIENT_REVIEW_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "culinary_asmr": {
        "signoff_by": "Culinary Director & Brand Producer",
        "annotations": [
            (ReviewerRole.DIRECTOR, "Lead Creative Director", "lighting", 0.50, 0.44, "Warm 3600K tungsten key and tactile steam specular highlights verified for appetite appeal."),
            (ReviewerRole.AGENCY_CREATIVE, "Agency Creative Lead", "audio", 0.48, 0.52, "Binaural ASMR sizzle, ceramic clink, and room tone floor verified clean."),
            (ReviewerRole.CLIENT_BRAND, "Brand Creative Lead", "framing", 0.52, 0.46, "Hero dish plating centered in tabletop A-side frame; garnish and packaging legible."),
            (ReviewerRole.POST_PRODUCER, "Finishing Post Producer", "pacing", 0.50, 0.50, "1.0x real-time pour physics and match-on-action cadence signed off."),
        ],
    },
    "automotive_robotics": {
        "signoff_by": "Automotive Director & OEM Brand Lead",
        "annotations": [
            (ReviewerRole.DIRECTOR, "Lead Creative Director", "camera", 0.46, 0.50, "Russian Arm lateral left-to-right pursuit velocity and low-angle horizon lock verified."),
            (ReviewerRole.VFX_SUPERVISOR, "Senior VFX Supervisor", "lighting", 0.54, 0.48, "Raytraced wet tarmac neon reflections and carbon-fiber chassis speculars cleared."),
            (ReviewerRole.CLIENT_BRAND, "OEM Brand Lead", "framing", 0.50, 0.44, "Hero vehicle badge emblem and aerodynamic silhouette clear of social safe-zone HUD margins."),
            (ReviewerRole.AGENCY_CREATIVE, "Agency Creative Lead", "audio", 0.50, 0.54, "Electric torque whine and pneumatic servo transient sync approved for broadcast."),
        ],
    },
    "luxury_fashion": {
        "signoff_by": "Fashion Director & Maison Brand Lead",
        "annotations": [
            (ReviewerRole.DIRECTOR, "Lead Creative Director", "framing", 0.48, 0.40, "Symmetrical eyeline MCU-to-CU progression and 2x anamorphic oval bokeh approved."),
            (ReviewerRole.CLIENT_BRAND, "Maison Brand Director", "wardrobe", 0.52, 0.46, "Hero couture textile sheen and signature brand silhouette verified on talent."),
            (ReviewerRole.AGENCY_CREATIVE, "Agency Creative Lead", "lighting", 0.50, 0.42, "High-contrast key-to-fill edge separation and skin-tone highlight rolloff cleared."),
            (ReviewerRole.POST_PRODUCER, "Finishing Post Producer", "pacing", 0.50, 0.50, "Runway stride inertia and freeze-frame hero product lock signed off."),
        ],
    },
    "kinetic_action": {
        "signoff_by": "Action Director & Global Brand Producer",
        "annotations": [
            (ReviewerRole.DIRECTOR, "Lead Creative Director", "pacing", 0.50, 0.48, "1.0x real-time kinetic contact chain and match-on-action axis continuity verified."),
            (ReviewerRole.VFX_SUPERVISOR, "Senior VFX Supervisor", "camera", 0.46, 0.46, "90-degree shutter motion clarity and aerodynamic streamline particles cleared."),
            (ReviewerRole.AGENCY_CREATIVE, "Agency Creative Lead", "audio", 0.52, 0.52, "Transient impact foley punch and percussive score lock verified at -24 LKFS."),
            (ReviewerRole.CLIENT_BRAND, "Brand Creative Lead", "framing", 0.50, 0.44, "Performance textile tension and hero brand mark legible across all social crops."),
        ],
    },
    "tech_hardware": {
        "signoff_by": "Hardware Industrial Director & Product Lead",
        "annotations": [
            (ReviewerRole.DIRECTOR, "Lead Creative Director", "lighting", 0.50, 0.46, "Cleanroom 6000K precision rim highlight across chamfered metal edges verified."),
            (ReviewerRole.CLIENT_BRAND, "Hardware Product Lead", "framing", 0.50, 0.48, "Hero industrial design proportions and display UI sharpness signed off."),
            (ReviewerRole.VFX_SUPERVISOR, "Senior VFX Supervisor", "camera", 0.48, 0.50, "Orbital motion-control sweep and zero optical distortion on rectilinear lines cleared."),
            (ReviewerRole.AGENCY_CREATIVE, "Agency Creative Lead", "audio", 0.50, 0.52, "Precision mechanical hinge click and minimalist tonal pulse approved."),
        ],
    },
    "architectural_sanctuary": {
        "signoff_by": "Architectural Director & Brand Producer",
        "annotations": [
            (ReviewerRole.DIRECTOR, "Lead Creative Director", "framing", 0.50, 0.46, "Architectural wide-to-medium axial reveal and plumb vertical perspective verified."),
            (ReviewerRole.AGENCY_CREATIVE, "Agency Creative Lead", "lighting", 0.44, 0.48, "Daylight shaft balance across pale ash flooring and matte limewashed walls approved."),
            (ReviewerRole.CLIENT_BRAND, "Brand Creative Lead", "wardrobe", 0.54, 0.50, "Bespoke furniture geometry, textile drape, and brand color palette fidelity signed off."),
            (ReviewerRole.POST_PRODUCER, "Finishing Post Producer", "audio", 0.50, 0.52, "Acoustic room-tone transition from resonant space to dampened sanctuary cleared."),
        ],
    },
}


def get_domain_client_review_spec(
    bible_or_domain: Union[MasterProductionBible, DomainArchetype, str],
    scenes: Optional[List[ScenePromptSpec]] = None,
    project_title: str = "Omni Production",
) -> MasterClientReviewSpec:
    """Calibrate domain-specific director/agency/client pin annotations and resolved approval signoff gate across all 6 domain archetypes (PM-FEAT-024)."""
    domain_key = _normalize_domain_key(bible_or_domain)
    cfg = _DOMAIN_CLIENT_REVIEW_CALIBRATIONS[domain_key]
    cont_cfg = _DOMAIN_CONTINUITY_CALIBRATIONS[domain_key]

    if isinstance(bible_or_domain, MasterProductionBible):
        eff_title = bible_or_domain.project_title if project_title == "Omni Production" else project_title
        eff_scenes: List[Optional[ScenePromptSpec]] = list(scenes if scenes is not None else (bible_or_domain.scenes or []))
        total_runtime = float(bible_or_domain.total_runtime_seconds or 32)
    else:
        eff_title = project_title
        eff_scenes = list(scenes) if scenes is not None else []
        total_runtime = 32.0

    if not eff_scenes:
        eff_scenes = [None] * len(cont_cfg["default_scene_titles"])

    fps = 24
    total_scenes = max(1, len(eff_scenes))
    per_scene_sec = max(2.0, total_runtime / total_scenes)
    scene_reviews: List[SceneReviewSignoffSpec] = []

    for idx, sc in enumerate(eff_scenes, start=1):
        eff_idx = sc.scene_index if sc is not None else idx
        eff_scene_title = (
            (sc.scene_title if sc is not None and sc.scene_title else None)
            or cont_cfg["default_scene_titles"][(idx - 1) % len(cont_cfg["default_scene_titles"])]
        )

        start_s = (idx - 1) * per_scene_sec
        end_s = idx * per_scene_sec
        if sc is not None and getattr(sc, "timestamp_range", None):
            m = re.search(r"(\d+):(\d+)\s*[-–—]\s*(\d+):(\d+)", sc.timestamp_range)
            if m:
                m1, s1, m2, s2 = map(int, m.groups())
                cand_s = float(m1 * 60 + s1)
                cand_e = float(m2 * 60 + s2)
                if cand_e > cand_s:
                    start_s, end_s = cand_s, cand_e

        mid_s = round(start_s + max(0.5, (end_s - start_s) * 0.4), 2)
        frame_num = max(0, int(round(mid_s * fps)))
        tc_smpte = format_smpte12m_timecode(frame_num, fps=fps)

        role, reviewer_name, param, px, py, comment = cfg["annotations"][(idx - 1) % len(cfg["annotations"])]
        note = ReviewAnnotationSpec(
            note_id=f"REV-{domain_key[:4].upper()}-S{eff_idx:02d}-01",
            scene_index=eff_idx,
            timecode_smpte=tc_smpte,
            timecode_sec=mid_s,
            frame_number=frame_num,
            reviewer_role=role,
            reviewer_name=reviewer_name,
            marker_color=MarkerColorTag.GREEN,
            comment=comment,
            target_parameter=param,
            resolved=True,
            blocking_gate=False,
            pin=ReviewPinCoordinate(x_norm=float(px), y_norm=float(py), radius_norm=0.06),
        )
        note.compiled_edit_delta = compile_review_note_to_delta(note, sc)

        sr = SceneReviewSignoffSpec(
            scene_index=eff_idx,
            scene_title=eff_scene_title,
            revision=1,
            approval_status=ReviewApprovalStatus.APPROVED,
            annotations=[note],
            open_notes_count=0,
            resolved_notes_count=1,
            signoff_by=cfg["signoff_by"],
        )
        sr.prompt_token = format_review_prompt_token(sr)
        scene_reviews.append(sr)

    total_notes = sum(len(sr.annotations) for sr in scene_reviews)
    manifest = MasterClientReviewSpec(
        project_title=eff_title,
        revision=1,
        overall_status=ReviewApprovalStatus.APPROVED,
        overall_approval_status=ReviewApprovalStatus.APPROVED,
        scene_reviews=scene_reviews,
        total_notes_count=total_notes,
        open_notes_count=0,
        blocking_notes_count=0,
        unresolved_blockers=0,
        ready_for_live_render=True,
        signoff_summary=(
            f"Revision 1 approved across {len(scene_reviews)} scene(s) ({domain_key}); "
            "all stakeholder pin annotations resolved and live render gate cleared."
        ),
    )
    manifest.prompt_token = format_review_prompt_token(manifest)
    return manifest


_DOMAIN_C2PA_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "tier": SyntheticDisclosureTier.HYBRID_ICVFX_ASSISTED,
        "digital_source_type": IPTC_COMPOSITE_ALGORITHMIC_MEDIA,
        "badge": "Content Credentials (C2PA v2.1) • Hybrid ICVFX & AI-Assisted Automotive Production",
        "summary": "Hybrid LED-volume / Russian Arm telemetry-backed automotive provenance verified (2026 Gemini Matrix).",
        "default_character": ("Autonomous Hypercar & Telemetry Rig", False, LikenessConsentStatus.SYNTHETIC_NON_HUMAN),
    },
    "culinary_asmr": {
        "tier": SyntheticDisclosureTier.FULL_AI_SYNTHETIC,
        "digital_source_type": IPTC_TRAINED_ALGORITHMIC_MEDIA,
        "badge": "Content Credentials (C2PA v2.1) • AI-Generated Culinary & ASMR Production",
        "summary": "Generative culinary tabletop sequence & foley provenance verified under EU AI Act Art. 50.",
        "default_character": ("Culinary Artisan Prep Hands", True, LikenessConsentStatus.ORIGINAL_COMPOSITE_PERSONA),
    },
    "luxury_fashion": {
        "tier": SyntheticDisclosureTier.VIRTUAL_DIGITAL_REPLICA,
        "digital_source_type": IPTC_TRAINED_ALGORITHMIC_MEDIA,
        "badge": "Content Credentials (C2PA v2.1) • AI Synthetic Fashion & Talent Likeness Cleared",
        "summary": "Runway digital persona disclosure, SAG-AFTRA consent gate, and C2PA v2.1 bindings verified.",
        "default_character": ("Lead Runway Fashion Persona", True, LikenessConsentStatus.ORIGINAL_COMPOSITE_PERSONA),
    },
    "kinetic_action": {
        "tier": SyntheticDisclosureTier.HYBRID_ICVFX_ASSISTED,
        "digital_source_type": IPTC_COMPOSITE_ALGORITHMIC_MEDIA,
        "badge": "Content Credentials (C2PA v2.1) • Hybrid Kinetic & Motion-Control AI Production",
        "summary": "High-velocity kinetic action sequence provenance and Bolt Cinebot telemetry verified.",
        "default_character": ("Kinetic Performance Athlete / Technical Rig", True, LikenessConsentStatus.ORIGINAL_COMPOSITE_PERSONA),
    },
    "tech_hardware": {
        "tier": SyntheticDisclosureTier.FULL_AI_SYNTHETIC,
        "digital_source_type": IPTC_TRAINED_ALGORITHMIC_MEDIA,
        "badge": "Content Credentials (C2PA v2.1) • AI-Generated Industrial Design & Hardware Showcase",
        "summary": "Cleanroom synthetic hardware macro renders and optical CAD lineage verified.",
        "default_character": ("Non-Human Anodized Hardware Flagship", False, LikenessConsentStatus.SYNTHETIC_NON_HUMAN),
    },
    "architectural_sanctuary": {
        "tier": SyntheticDisclosureTier.FULL_AI_SYNTHETIC,
        "digital_source_type": IPTC_TRAINED_ALGORITHMIC_MEDIA,
        "badge": "Content Credentials (C2PA v2.1) • AI-Generated Architectural Visualization",
        "summary": "Architectural spatial plate lineage and interior geometry provenance verified.",
        "default_character": ("Non-Human Architectural Sanctuary Subject", False, LikenessConsentStatus.SYNTHETIC_NON_HUMAN),
    },
}


def get_domain_c2pa_provenance_spec(
    bible_or_domain: Union[MasterProductionBible, DomainArchetype, str],
    scenes: Optional[List[ScenePromptSpec]] = None,
    project_title: str = "Omni Production",
) -> MasterC2paProvenanceSpec:
    """Calibrate C2PA v2.1 Content Credentials, EU AI Act Art. 50 disclosure, and talent likeness across all 6 domain archetypes (PM-FEAT-025)."""
    domain_key = _normalize_domain_key(bible_or_domain)
    cal = _DOMAIN_C2PA_CALIBRATIONS[domain_key]
    cont_cfg = _DOMAIN_CONTINUITY_CALIBRATIONS[domain_key]

    if isinstance(bible_or_domain, MasterProductionBible):
        eff_bible = bible_or_domain
        if project_title != "Omni Production" or scenes is not None:
            eff_bible = bible_or_domain.model_copy(deep=False)
            if project_title != "Omni Production":
                eff_bible.project_title = project_title
            if scenes is not None:
                eff_bible.scenes = scenes
        spec = synthesize_default_c2pa_provenance(eff_bible, domain=domain_key)
    else:
        eff_scenes = list(scenes) if scenes else [
            ScenePromptSpec(
                scene_index=idx,
                timestamp_range=f"00:{(idx - 1) * 8:02d} - 00:{idx * 8:02d}",
                scene_title=title,
                omni_prose_prompt=f"{domain_key.replace('_', ' ').title()} scene {idx}: {title}.",
            )
            for idx, title in enumerate(cont_cfg["default_scene_titles"], start=1)
        ]
        char_name, is_human, consent_st = cal["default_character"]
        stub_bible = MasterProductionBible(
            project_title=project_title,
            logline=f"Domain-calibrated {domain_key} commercial production.",
            creative_regime=RegimeType.REGIME_2_KINETIC,
            storytelling_mode=StorytellingMode.MODE_A_PARALLEL_CUT,
            aspect_ratio=AspectRatio.RATIO_16_9,
            total_runtime_seconds=max(8, len(eff_scenes) * 8),
            characters=[
                CharacterTurnaroundSpec(
                    name=char_name,
                    silhouette=f"{domain_key} hero subject silhouette",
                    wardrobe_polarity="High-contrast studio calibration" if is_human else "",
                    movement_signature="Calibrated 1.0x real-time physical trajectory",
                )
            ] if is_human else [],
            environment=MasterEnvironmentSpec(
                location_name=f"{domain_key.replace('_', ' ').title()} Stage",
                spatial_architecture="Calibrated soundstage volume",
                lighting_setup="Calibrated domain key/fill",
                atmospheric_particles="Clean controlled stage air",
            ),
            sonic_blueprint=DiegeticSonicSpec(
                foley_cues=["Primary tactile contact foley"],
                room_acoustics="Calibrated acoustic floor",
            ),
            master_bgm=MasterBgmSpec(
                track_title="Domain Reference Score",
                genre_style="Modern Commercial",
                tempo_bpm=100,
                key_signature="C Minor",
                instrumentation=["Analog synth", "Acoustic percussion"],
                dynamic_arc="Structured commercial arc",
                lyria_prompt="Modern commercial underscore matching domain pacing.",
            ),
            nano_banana_assets=[
                NanoBananaReference(
                    asset_id="<image_1>",
                    job_description=f"Primary {domain_key} hero subject visual anchor",
                    exclusion_clause="Do not alter background geometry.",
                    generation_prompt=f"Studio reference plate for {domain_key} hero subject.",
                )
            ],
            scenes=eff_scenes,
            domain_archetype=domain_key,
        )
        spec = synthesize_default_c2pa_provenance(stub_bible, domain=domain_key)

    spec.synthetic_tier = cal["tier"]
    spec.digital_source_type = cal["digital_source_type"]
    spec.ai_disclosure_badge_text = cal["badge"]
    spec.provenance_summary = (
        f"{cal['summary']} {len(spec.scene_provenances)} scene(s) verified under C2PA v2.1."
    )
    for sp in spec.scene_provenances:
        sp.synthetic_tier = cal["tier"]
        sp.digital_source_type = cal["digital_source_type"]
        sp.prompt_token = format_c2pa_prompt_token(sp)
    spec.prompt_token = format_c2pa_prompt_token(spec)
    return spec


_DOMAIN_SAFETY_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "exclusion_m": 18.0,
        "summary_note": "18.0m Russian Arm / stunt vehicle perimeter + wet tarmac GFCI electrical isolation.",
        "fire_officer": False,
        "ambulance": True,
        "e_stops": ["Video Village Master Console", "Russian Arm Base Controller", "Course Gate Alpha"],
        "hazards": [
            (
                SafetyHazardCategory.STUNT_VEHICLE,
                "High-speed Russian Arm pursuit crane & autonomous hypercar braking envelope on wet tarmac.",
                3, 4, 18.0,
                ["Closed-course barricades & spotter radio lock", "Dual-channel hydraulic arm E-stop & speed governor"],
                ["ANSI Class 3 high-vis vest", "Snell-rated stunt helmet", "5-point harness"],
                "Stunt Coordinator & Precision Driver",
                "CSATF Bulletin #1 (Stunt / Vehicle) & CSATF Bulletin #40 (Camera Crane / Arm).",
            ),
            (
                SafetyHazardCategory.ELECTRICAL_DMX_WET,
                "Wet tarmac high-draw DMX / HMI perimeter isolation and bonded GFCI distribution.",
                2, 3, 6.0,
                ["Class-A 5mA GFCI inline protection", "IP65 weather-sealed DMX splitters & rubber cable ramps"],
                ["EH-rated insulated rubber-sole footwear", "Insulated electrical gloves"],
                "Chief Lighting Technician (Gaffer)",
                "CSATF Bulletin #22 (Electrical / Wet Location Safety).",
            ),
        ],
    },
    "kinetic_action": {
        "exclusion_m": 10.0,
        "summary_note": "10.0m wire rigging & Bolt Cinebot high-speed kinetic sweep envelope + atmospheric SFX.",
        "fire_officer": True,
        "ambulance": False,
        "e_stops": ["Video Village Master Console", "Bolt Cinebot SIL-3 Controller", "Stage Door Alpha"],
        "hazards": [
            (
                SafetyHazardCategory.WIRE_RIGGING_HEIGHT,
                "Tensioned wire rigging, aerodynamic load rig, and Bolt Cinebot 10.0m sweep perimeter.",
                3, 3, 10.0,
                ["SIL-3 hardware E-stop & LiDAR perimeter safety curtain", "5:1 WLL secondary safety cables & load-cell shackles"],
                ["Steel-toe stage footwear", "ANSI Z87.1 eyewear", "Fall-arrest harness (>1.8m)"],
                "Lead Stunt Rigger & MoCo Tech",
                "CSATF Bulletin #1 (Rigging / Fall Protection) & CSATF Bulletin #40 (Motion Control).",
            ),
            (
                SafetyHazardCategory.PYRO_ATMOSPHERIC_SFX,
                "High-velocity wind-tunnel laminar smoke / atmospheric SFX particulate dispersion.",
                2, 3, 8.0,
                ["NFPA 160 atmospheric SFX permit & purge exhaust", "Whip-check cables on high-pressure air manifolds"],
                ["NIOSH N95 particulate respirator", "NRR 26dB hearing protection"],
                "Licensed SFX Coordinator",
                "CSATF Bulletin #16 (Pyrotechnic & Atmospheric Special Effects).",
            ),
        ],
    },
    "luxury_fashion": {
        "exclusion_m": 4.5,
        "summary_note": "4.5m wet cobblestone slip-prevention & Class-A GFCI electrical isolation + overhead truss.",
        "fire_officer": False,
        "ambulance": False,
        "e_stops": ["Video Village Master Console", "Dimmer Rack Main Breaker", "Stage Door Alpha"],
        "hazards": [
            (
                SafetyHazardCategory.ELECTRICAL_DMX_WET,
                "Wet cobblestone exterior reflections with high-wattage HMI / DMX power drops and GFCI protection.",
                2, 3, 4.5,
                ["Class-A 5mA GFCI inline protection on all wet-location drops", "Anti-slip rubber walkways & bonded ground"],
                ["Non-slip EH-rated footwear", "Insulated gaffer gloves"],
                "Chief Lighting Technician (Gaffer)",
                "CSATF Bulletin #1 & CSATF Bulletin #22 (Wet Location Electrical Safety).",
            ),
            (
                SafetyHazardCategory.WIRE_RIGGING_HEIGHT,
                "Overhead softbox trussing & flagship corridor lighting rigging.",
                2, 2, 4.0,
                ["Secondary steel safety cables on all overhead fixtures", "Sandbagged truss bases & barricaded drop zone"],
                ["ANSI Z89.1 hard hat (rigging)", "Closed-toe stage footwear"],
                "Key Grip",
                "CSATF Bulletin #1 (Overhead Rigging Safety).",
            ),
        ],
    },
    "culinary_asmr": {
        "exclusion_m": 3.0,
        "summary_note": "3.0m tabletop thermal induction, sharp culinary cutlery, and Class K fire suppression.",
        "fire_officer": True,
        "ambulance": False,
        "e_stops": ["Video Village Master Console", "Culinary Induction Cutout", "Class-K Fire Station"],
        "hazards": [
            (
                SafetyHazardCategory.FOOD_ALLERGEN_THERMAL,
                "Tabletop high-temperature searing/steam surfaces, sharp cutlery handling, and allergen cross-contact.",
                2, 3, 3.0,
                ["Class K wet-chemical & ABC fire extinguishers within 3.0m", "Insulated induction mats & allergen-segregated prep trays"],
                ["Cut-resistant Kevlar styling glove", "Heat-insulated silicone mitts", "Non-slip closed-toe footwear"],
                "Culinary Food Stylist & 1st AD",
                "CSATF Bulletin #16 (Open Flame / Thermal) & studio culinary SOP.",
            ),
        ],
    },
    "tech_hardware": {
        "exclusion_m": 6.0,
        "summary_note": "6.0m Class 3B/4 laser NOHD RSO clearance + cleanroom Bolt Cinebot orbital envelope.",
        "fire_officer": False,
        "ambulance": False,
        "e_stops": ["Video Village Master Console", "Laser Interlock Shutter", "Bolt Cinebot E-Stop"],
        "hazards": [
            (
                SafetyHazardCategory.LASER_OPTICAL,
                "Class 3B/4 coherent optical scan / specular aluminum reflection NOHD perimeter.",
                2, 4, 6.0,
                ["Certified LSO/RSO beam-stop termination & matte baffles", "Interlocked beam shutter & enclosed viewing barrier"],
                ["OD 4+ wavelength-rated laser safety eyewear", "Cleanroom ESD smock & gloves"],
                "Laser Safety Officer (LSO) / Gaffer",
                "CSATF Bulletin #25 (Laser Safety) & ANSI Z136.1 NOHD.",
            ),
            (
                SafetyHazardCategory.KINETIC_MOCO_ARM,
                "Cleanroom Bolt Cinebot orbital macro sweep around hardware turntable.",
                2, 3, 4.5,
                ["Hardware E-stop lanyard & optical perimeter curtain", "25% velocity dry-run envelope check"],
                ["Steel-toe cleanroom covers", "ANSI Z87.1 eyewear"],
                "Lead MoCo Technician",
                "CSATF Bulletin #40 (Robotic Motion Control Systems).",
            ),
        ],
    },
    "architectural_sanctuary": {
        "exclusion_m": 4.0,
        "summary_note": "4.0m elevated overhead grip rigging & architectural HMI power distribution clearance.",
        "fire_officer": False,
        "ambulance": False,
        "e_stops": ["Video Village Master Console", "Stage Door Alpha"],
        "hazards": [
            (
                SafetyHazardCategory.WIRE_RIGGING_HEIGHT,
                "Elevated grip rigging, overhead daylight bounce frames, and kinetic assembly prop clearance.",
                2, 3, 4.0,
                ["Secondary steel safety cables on overhead frames", "Sandbagged stands & barricaded prop assembly zone"],
                ["ANSI Z89.1 hard hat (rigging)", "Closed-toe footwear", "Work gloves"],
                "Key Grip & 1st AD",
                "CSATF Bulletin #1 (General Stage & Overhead Rigging Safety).",
            ),
            (
                SafetyHazardCategory.ELECTRICAL_DMX_WET,
                "High-output HMI daylight window array cabling and balanced stage power distribution.",
                1, 3, 3.5,
                ["GFCI distribution boxes & ADA cable ramps", "Bonded earth ground & thermal ballast clearance"],
                ["EH-rated footwear", "Insulated gaffer gloves"],
                "Chief Lighting Technician (Gaffer)",
                "CSATF Bulletin #22 (Stage Electrical Safety).",
            ),
        ],
    },
}


def get_domain_safety_risk_spec(
    bible_or_domain: Union[MasterProductionBible, DomainArchetype, str],
    scenes: Optional[List[ScenePromptSpec]] = None,
    project_title: str = "Omni Production",
) -> MasterSafetyRiskSpec:
    """Calibrate on-set stunt, pyro/SFX, rigging, laser, and environmental safety JSA across all 6 domain archetypes (PM-FEAT-026)."""
    domain_key = _normalize_domain_key(bible_or_domain)
    cal = _DOMAIN_SAFETY_CALIBRATIONS[domain_key]
    cont_cfg = _DOMAIN_CONTINUITY_CALIBRATIONS[domain_key]

    if isinstance(bible_or_domain, MasterProductionBible):
        eff_title = bible_or_domain.project_title if project_title == "Omni Production" else project_title
        eff_scenes = list(scenes if scenes is not None else (bible_or_domain.scenes or []))
        eff_bible: Optional[MasterProductionBible] = bible_or_domain
    else:
        eff_title = project_title
        eff_scenes = list(scenes) if scenes is not None else [
            ScenePromptSpec(
                scene_index=idx,
                timestamp_range=f"00:{(idx - 1) * 8:02d} - 00:{idx * 8:02d}",
                scene_title=title,
                omni_prose_prompt=f"{domain_key.replace('_', ' ').title()} scene {idx}: {title}.",
            )
            for idx, title in enumerate(cont_cfg["default_scene_titles"], start=1)
        ]
        eff_bible = None

    if not eff_scenes:
        eff_scenes = [
            ScenePromptSpec(
                scene_index=1,
                timestamp_range="00:00 - 00:08",
                scene_title=cont_cfg["default_scene_titles"][0],
                omni_prose_prompt=f"{domain_key.replace('_', ' ').title()} primary production stage.",
            )
        ]

    scene_specs: List[SceneSafetyRiskSpec] = []
    for pos, sc in enumerate(eff_scenes, start=1):
        s_idx = int(getattr(sc, "scene_index", pos) or pos)
        assessed = assess_scene_hazards(sc, scene_index=s_idx, domain=domain_key, bible=eff_bible)

        # Ensure domain-calibrated hazards and exact domain exclusion envelope are represented
        existing_cats = {h.category for h in assessed.hazards}
        extra_hazards: List[SafetyHazardControlSpec] = list(assessed.hazards)
        for h_idx, (cat, desc, lik, sev, zone_m, ctrls, ppe, sup, notes) in enumerate(cal["hazards"], start=1):
            if cat not in existing_cats:
                rating = lik * sev
                r_lvl = (
                    RiskSeverityLevel.CRITICAL if rating >= 15
                    else RiskSeverityLevel.HIGH if rating >= 10
                    else RiskSeverityLevel.MODERATE if rating >= 5
                    else RiskSeverityLevel.LOW
                )
                res_lvl = RiskSeverityLevel.MODERATE if r_lvl in (RiskSeverityLevel.HIGH, RiskSeverityLevel.CRITICAL) else RiskSeverityLevel.LOW
                sig_st = SafetySignoffStatus.CLEARED if r_lvl == RiskSeverityLevel.LOW else SafetySignoffStatus.MITIGATED
                extra_hazards.append(
                    SafetyHazardControlSpec(
                        hazard_id=f"HAZ-S{s_idx:02d}-C{h_idx:02d}",
                        category=cat,
                        hazard_description=desc,
                        likelihood_score=lik,
                        severity_score=sev,
                        risk_rating=rating,
                        risk_level=r_lvl,
                        residual_risk_level=res_lvl,
                        exclusion_zone_m=zone_m,
                        engineering_controls=ctrls,
                        ppe_required=ppe,
                        responsible_supervisor=sup,
                        mitigation_verified=True,
                        signoff_status=sig_st,
                        notes=notes,
                    )
                )

        # Anchor primary scene exclusion zone to calibrated domain envelope unless higher cue present
        if extra_hazards and max(h.exclusion_zone_m for h in extra_hazards) < cal["exclusion_m"]:
            extra_hazards[0].exclusion_zone_m = float(cal["exclusion_m"])

        ss = SceneSafetyRiskSpec(
            scene_index=s_idx,
            scene_title=str(getattr(sc, "scene_title", f"Scene {s_idx}")),
            hazards=extra_hazards,
            safety_officer_name="Certified 1st AD & CSATF Unit Safety Officer",
            jsa_notes=f"{cal['summary_note']} Tailgate safety briefing verified.",
        )
        ss.prompt_token = format_safety_prompt_token(ss)
        scene_specs.append(ss)

    standby = StandbyMedicalAndEmergencySpec(
        set_medic_on_standby=True,
        medic_qualification="Certified Set Paramedic / EMT-P",
        fire_safety_officer_required=bool(cal["fire_officer"]),
        ambulance_on_standby=bool(cal["ambulance"]),
        nearest_trauma_center="Regional Level-1 Trauma Center (<12 min EMS response)",
        emergency_muster_point="Exterior Stage North Gate Alpha",
        emergency_radio_channel="CH-09 SAFETY",
        e_stop_locations=list(cal["e_stops"]),
        sds_sheets_staged=True,
        safety_briefing_time="07:00 Call Time Tailgate",
    )

    digest = hashlib.sha256(f"{eff_title}|{domain_key}".encode("utf-8")).hexdigest()[:6].upper()
    master = MasterSafetyRiskSpec(
        project_title=eff_title,
        jsa_document_id=f"JSA-{domain_key[:4].upper()}-2026-{digest}",
        production_safety_officer="Certified 1st AD & CSATF Unit Safety Coordinator",
        standby_emergency=standby,
        scene_safety_specs=scene_specs,
        open_holds_count=0,
        all_hazards_mitigated=True,
        jsa_summary=f"{cal['summary_note']} Cleared across {len(scene_specs)} scene(s).",
    )
    master.prompt_token = format_safety_prompt_token(master)
    return master


# ==============================================================================
# PM-FEAT-027: Domain Localization & ADR Dubbing Calibrations (6 Archetypes)
# ==============================================================================

_DOMAIN_LOCALIZATION_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "source_locale": "en-US",
        "default_locales": ["en-US", "de-DE", "ja-JP", "zh-CN", "es-419"],
        "max_allowed_wps": 2.5,
        "max_allowed_drift_ratio": 1.15,
        "supers_char_budget": 30,
        "default_supers_template": "0-100 KM/H IN 2.1S · CARBON",
        "imsc1_profile": "imsc1-text-1.1",
        "emotion_tag": "authoritative",
        "adr_environment_note": "Close-mic dry booth ADR matched to cockpit/telematics acoustics.",
    },
    "culinary_asmr": {
        "source_locale": "en-US",
        "default_locales": ["en-US", "fr-FR", "it-IT", "ja-JP", "es-419", "da-DK"],
        "max_allowed_wps": 2.0,
        "max_allowed_drift_ratio": 1.15,
        "supers_char_budget": 26,
        "default_supers_template": "CRAFTED FOR THE SENSES",
        "imsc1_profile": "imsc1-text-1.1",
        "emotion_tag": "intimate_whisper",
        "adr_environment_note": "Ultra-quiet -60dBFS ASMR vocal booth preserving tactile foley breathing room.",
    },
    "luxury_fashion": {
        "source_locale": "en-US",
        "default_locales": ["en-US", "fr-FR", "it-IT", "zh-CN", "ar-SA", "ko-KR"],
        "max_allowed_wps": 2.2,
        "max_allowed_drift_ratio": 1.12,
        "supers_char_budget": 24,
        "default_supers_template": "L'ATELIER · LONDON PULSE",
        "imsc1_profile": "imsc1-text-1.1",
        "emotion_tag": "poised_editorial",
        "adr_environment_note": "Warm large-diaphragm condenser ADR with prestige couture room bloom.",
    },
    "kinetic_action": {
        "source_locale": "en-US",
        "default_locales": ["en-US", "es-419", "pt-BR", "ja-JP", "ko-KR", "de-DE"],
        "max_allowed_wps": 2.5,
        "max_allowed_drift_ratio": 1.15,
        "supers_char_budget": 28,
        "default_supers_template": "ZERO DRAG · PURE VELOCITY",
        "imsc1_profile": "imsc1-text-1.1",
        "emotion_tag": "urgent_kinetic",
        "adr_environment_note": "High-SPL dynamic ADR projection with wind-shear match EQ.",
    },
    "tech_hardware": {
        "source_locale": "en-US",
        "default_locales": ["en-US", "ja-JP", "zh-CN", "ko-KR", "de-DE", "fr-FR"],
        "max_allowed_wps": 2.5,
        "max_allowed_drift_ratio": 1.15,
        "supers_char_budget": 32,
        "default_supers_template": "PRECISION SILICON ENGINE",
        "imsc1_profile": "imsc1-text-1.1",
        "emotion_tag": "crisp_analytical",
        "adr_environment_note": "Transparent broadcast VO booth with controlled sibilance for spec callouts.",
    },
    "architectural_sanctuary": {
        "source_locale": "en-US",
        "default_locales": ["en-US", "da-DK", "fr-FR", "de-DE", "ja-JP"],
        "max_allowed_wps": 2.1,
        "max_allowed_drift_ratio": 1.15,
        "supers_char_budget": 26,
        "default_supers_template": "SANCTUARY OF NATURAL LIGHT",
        "imsc1_profile": "imsc1-text-1.1",
        "emotion_tag": "serene_contemplative",
        "adr_environment_note": "Naturalistic open-room ADR matched to timber and limestone RT60 decay.",
    },
}


def get_domain_localization_spec(
    domain_key: Optional[Union[MasterProductionBible, DomainArchetype, str]] = None,
) -> Dict[str, Any]:
    """Retrieve calibrated multi-territory localization and ADR parameters for a commercial domain (PM-FEAT-027)."""
    resolved = _normalize_domain_key(domain_key if domain_key is not None else "architectural_sanctuary")
    cfg = _DOMAIN_LOCALIZATION_CALIBRATIONS[resolved]
    out = dict(cfg)
    out["default_locales"] = list(cfg["default_locales"])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-028: Editorial J-Cut / L-Cut & BPM Spotting Calibrations (6 Archetypes)
# ==============================================================================

_DOMAIN_SPOTTING_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "default_bridge_type": AudioBridgeType.J_CUT,
        "j_prelap_frames": 15,
        "l_overhang_frames": 6,
        "beat_snap_tolerance_frames": 2,
        "bar_length_beats": 4,
        "default_bpm": 130.0,
        "sonic_anchor_cue": "Servo actuator & exhaust turbine spool 15f J-Cut",
        "rationale": "12-18f servo/exhaust J-Cut pre-lap builds mechanical torque ahead of chassis cuts.",
        "recommended_nle_track_count": 8,
    },
    "culinary_asmr": {
        "default_bridge_type": AudioBridgeType.JL_OVERLAP,
        "j_prelap_frames": 20,
        "l_overhang_frames": 12,
        "beat_snap_tolerance_frames": 3,
        "bar_length_beats": 4,
        "default_bpm": 84.0,
        "sonic_anchor_cue": "Macro Foley knife/sizzle 20f J-Cut + 12f soft L-Cut decay",
        "rationale": "Macro Foley J-Cuts (16-24f) pull tactile kitchen transients ahead of picture with a soft 12f L-Cut tail.",
        "recommended_nle_track_count": 6,
    },
    "luxury_fashion": {
        "default_bridge_type": AudioBridgeType.L_CUT,
        "j_prelap_frames": 0,
        "l_overhang_frames": 20,
        "beat_snap_tolerance_frames": 2,
        "bar_length_beats": 4,
        "default_bpm": 116.0,
        "sonic_anchor_cue": "Silk movement & harmonic reverb 20f L-Cut tail",
        "rationale": "18-24f L-Cut tails glide vocal poise and harmonic decay across editorial picture transitions.",
        "recommended_nle_track_count": 6,
    },
    "kinetic_action": {
        "default_bridge_type": AudioBridgeType.J_CUT,
        "j_prelap_frames": 8,
        "l_overhang_frames": 0,
        "beat_snap_tolerance_frames": 1,
        "bar_length_beats": 4,
        "default_bpm": 136.0,
        "sonic_anchor_cue": "Tight <=1f beat slam & 8f kinetic whoosh J-Cut",
        "rationale": "Tight <=1f beat-locked transient slam paired with 6-10f kinetic J-Cut pre-lap.",
        "recommended_nle_track_count": 8,
    },
    "tech_hardware": {
        "default_bridge_type": AudioBridgeType.J_CUT,
        "j_prelap_frames": 8,
        "l_overhang_frames": 0,
        "beat_snap_tolerance_frames": 1,
        "bar_length_beats": 4,
        "default_bpm": 118.0,
        "sonic_anchor_cue": "Tactile 8f UI click & anodized latch J-Cut",
        "rationale": "Crisp 8f UI click J-Cut anticipates industrial hardware interaction cleanly on the cut.",
        "recommended_nle_track_count": 6,
    },
    "architectural_sanctuary": {
        "default_bridge_type": AudioBridgeType.L_CUT,
        "j_prelap_frames": 0,
        "l_overhang_frames": 30,
        "beat_snap_tolerance_frames": 4,
        "bar_length_beats": 4,
        "default_bpm": 72.0,
        "sonic_anchor_cue": "Timber & stone room-tone 30f ambience L-Cut",
        "rationale": "24-36f ambience L-Cut preserves serene spatial RT60 continuity across architectural transitions.",
        "recommended_nle_track_count": 6,
    },
}


def get_domain_spotting_spec(
    domain_key: Optional[Union[MasterProductionBible, DomainArchetype, str]] = None,
) -> Dict[str, Any]:
    """Retrieve calibrated J-Cut/L-Cut audio bridge and BPM spotting parameters for a commercial domain (PM-FEAT-028)."""
    resolved = _normalize_domain_key(domain_key if domain_key is not None else "architectural_sanctuary")
    cfg = _DOMAIN_SPOTTING_CALIBRATIONS[resolved]
    out = dict(cfg)
    out["domain_archetype"] = resolved
    return out



# ==============================================================================
# PM-FEAT-029: S3D Stereoscopy Calibrations (6 Archetypes)
# ==============================================================================

_DOMAIN_S3D_CALIBRATIONS = {
    "automotive_robotics": {
        "rig_type": "parallel",
        "spatial_format": "mv_hevc",
        "interaxial_distance_mm": 65.0,
        "convergence_plane_m": 12.0,
        "max_parallax_budget_pct": 2.5,
        "domain_rationale": "High-speed parallel tracking rig to maintain comfortable depth budget at infinity focus while car moves.",
    },
    "culinary_asmr": {
        "rig_type": "beam_splitter",
        "spatial_format": "mv_hevc",
        "interaxial_distance_mm": 15.0,
        "convergence_plane_m": 0.5,
        "max_parallax_budget_pct": 1.5,
        "domain_rationale": "Micro beam-splitter needed for extreme macro food shots to avoid retinal rivalry.",
    },
    "luxury_fashion": {
        "rig_type": "toed_in",
        "spatial_format": "mv_hevc",
        "interaxial_distance_mm": 35.0,
        "convergence_plane_m": 3.0,
        "max_parallax_budget_pct": 2.0,
        "domain_rationale": "Portraits and fabric textures pushed just behind the stereo window.",
    },
    "kinetic_action": {
        "rig_type": "parallel",
        "spatial_format": "mv_hevc",
        "interaxial_distance_mm": 50.0,
        "convergence_plane_m": 5.0,
        "max_parallax_budget_pct": 2.8,
        "domain_rationale": "Dynamic 3D volumes prioritizing pop-out for particles and debris.",
    },
    "tech_hardware": {
        "rig_type": "parallel",
        "spatial_format": "mv_hevc",
        "interaxial_distance_mm": 65.0,
        "convergence_plane_m": 2.0,
        "max_parallax_budget_pct": 1.8,
        "domain_rationale": "Optimized exactly for Apple Vision Pro MV-HEVC 65mm IPD presentation of clean hardware edges.",
    },
    "architectural_sanctuary": {
        "rig_type": "parallel",
        "spatial_format": "mv_hevc",
        "interaxial_distance_mm": 100.0,
        "convergence_plane_m": 15.0,
        "max_parallax_budget_pct": 1.2,
        "domain_rationale": "Hyper-stereo base to accentuate volume and deep spatial architecture.",
    },
}

def get_domain_s3d_spec(
    domain_key: Optional[Union[MasterProductionBible, DomainArchetype, str]] = None,
) -> Dict[str, Any]:
    """Retrieve calibrated S3D Stereoscopy parameters for a commercial domain (PM-FEAT-029)."""
    resolved = _normalize_domain_key(domain_key if domain_key is not None else "architectural_sanctuary")
    cfg = _DOMAIN_S3D_CALIBRATIONS[resolved]
    out = dict(cfg)
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-030: Accessibility & Audio Description Calibrations (6 Archetypes)
# ==============================================================================

_DOMAIN_ACCESSIBILITY_CALIBRATIONS = {
    "automotive_robotics": {
        "ad_profile": "High-kinetic tracking description of mechanical motion.",
        "target_audience": "standard",
        "wcag_contrast_target": "AA",
        "min_wcag_contrast_ratio": 4.5,
        "tactile_descriptive_cues": ["Engine roar vibrating the frame", "Metallic glint of the chassis"],
    },
    "culinary_asmr": {
        "ad_profile": "Sensory-focused description of temperature, texture, and state changes.",
        "target_audience": "extended_cvaa",
        "wcag_contrast_target": "AAA",
        "min_wcag_contrast_ratio": 7.0,
        "tactile_descriptive_cues": ["Sizzling oil popping", "Crisp crunch of crust"],
    },
    "luxury_fashion": {
        "ad_profile": "Detailed tactile material and textile flow descriptions.",
        "target_audience": "standard",
        "wcag_contrast_target": "AA",
        "min_wcag_contrast_ratio": 4.5,
        "tactile_descriptive_cues": ["Smooth glide of silk", "Heavy drape of cashmere", "Catching the light on beadwork"],
    },
    "kinetic_action": {
        "ad_profile": "Paced rhythmic description of continuous chain movements.",
        "target_audience": "standard",
        "wcag_contrast_target": "AA",
        "min_wcag_contrast_ratio": 4.5,
        "tactile_descriptive_cues": ["Sudden camera whip", "Impact tremor", "Debris flying through space"],
    },
    "tech_hardware": {
        "ad_profile": "Geometric and UI-focused clear descriptions.",
        "target_audience": "extended_cvaa",
        "wcag_contrast_target": "AAA",
        "min_wcag_contrast_ratio": 7.0,
        "tactile_descriptive_cues": ["Soft glow of the LED indicator", "Beveled glass curve catching light"],
    },
    "architectural_sanctuary": {
        "ad_profile": "Spatial and atmospheric volume descriptions for blind spatial awareness.",
        "target_audience": "extended_cvaa",
        "wcag_contrast_target": "AAA",
        "min_wcag_contrast_ratio": 7.0,
        "tactile_descriptive_cues": ["Cool concrete echoing footsteps", "Warm light pooling on timber", "Expansive vaulted ceiling distance"],
    },
}

def get_domain_accessibility_spec(
    domain_key: Optional[Union[MasterProductionBible, DomainArchetype, str]] = None,
) -> Dict[str, Any]:
    """Retrieve calibrated Accessibility & Audio Description parameters for a commercial domain (PM-FEAT-030)."""
    resolved = _normalize_domain_key(domain_key if domain_key is not None else "architectural_sanctuary")
    cfg = _DOMAIN_ACCESSIBILITY_CALIBRATIONS[resolved]
    out = dict(cfg)
    out["default_cues"] = list(cfg["tactile_descriptive_cues"])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-031: Wardrobe, Prop Action-State & Art Dressing Calibrations (6 Archetypes)
# ==============================================================================

_DOMAIN_WARDROBE_PROP_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "prop_id": "PROP_KEYFOB_01",
        "prop_name": "Carbon-Fiber Telemetry Keyfob",
        "anchor": "cockpit_console",
        "surface": "matte_carbon_clean",
        "surface_conditions": ["matte_carbon_clean", "wet_tarmac_misted", "track_dusted"],
        "garment": "Tailored charcoal tech-knit racing jacket with matte titanium zipper",
        "weathering": "dry_tailored",
        "accessories": ["titanium_chronograph", "driving_gloves"],
        "dressing_zone": "Garage Wind-Tunnel Bay",
        "material_finish": "Brushed anodized aluminum & wet-look epoxy floor",
        "default_action_state": "intact",
    },
    "culinary_asmr": {
        "prop_id": "PROP_KNIFE_01",
        "prop_name": "Hand-Forged Gyuto Chef Knife",
        "anchor": "end_grain_walnut_block",
        "surface": "honed_damascus_clean",
        "surface_conditions": ["honed_damascus_clean", "light_herb_oil_sheen", "steamed_warm"],
        "garment": "Indigo Japanese canvas chef apron over crisp linen shirt",
        "weathering": "crisp_starched",
        "accessories": ["linen_side_towel"],
        "dressing_zone": "Hero Prep Counter",
        "material_finish": "Oiled walnut butcher block & hand-thrown stoneware",
        "default_action_state": "intact",
    },
    "luxury_fashion": {
        "prop_id": "PROP_CLUTCH_01",
        "prop_name": "Sculpted Calfskin Atelier Clutch",
        "anchor": "travertine_pedestal",
        "surface": "supple_gloss_clean",
        "surface_conditions": ["supple_gloss_clean", "runway_specular_highlight", "dewy_mist_sheen"],
        "garment": "Architectural ivory silk trench coat with structured lapels",
        "weathering": "runway_pressed",
        "accessories": ["brushed_gold_cuff", "silk_scarf"],
        "dressing_zone": "Travertine Salon Gallery",
        "material_finish": "Honed Roman travertine & warm brass architectural trim",
        "default_action_state": "intact",
    },
    "kinetic_action": {
        "prop_id": "PROP_BEACON_01",
        "prop_name": "Reinforced Tactical Relay Beacon",
        "anchor": "utility_belt_holster",
        "surface": "scuffed_anodized_clean",
        "surface_conditions": ["scuffed_anodized_clean", "moisture_dusted", "impact_scuffed"],
        "garment": "Weather-resistant slate ripstop field shell with articulated elbows",
        "weathering": "field_dusted",
        "accessories": ["ballistic_watch", "carabiner_rig"],
        "dressing_zone": "Concrete Rooftop Corridor",
        "material_finish": "Raw poured concrete & galvanized steel conduit",
        "default_action_state": "activated",
    },
    "tech_hardware": {
        "prop_id": "PROP_DEVICE_01",
        "prop_name": "Precision Machined Silicon Unibody Device",
        "anchor": "optical_calibration_plinth",
        "surface": "oleophobic_glass_spotless",
        "surface_conditions": ["oleophobic_glass_spotless", "anti_glare_anodized", "laser_calibrated"],
        "garment": "Minimalist obsidian merino mock-neck with tailored wool trousers",
        "weathering": "studio_immaculate",
        "accessories": ["anti_static_wristband"],
        "dressing_zone": "Cleanroom Acoustic Stage",
        "material_finish": "Bead-blasted aluminum & optical-grade acoustic glass",
        "default_action_state": "intact",
    },
    "architectural_sanctuary": {
        "prop_id": "PROP_VESSEL_01",
        "prop_name": "Hand-Cast Bronze Tea Vessel",
        "anchor": "cedar_low_table",
        "surface": "warm_patina_dry",
        "surface_conditions": ["warm_patina_dry", "sunlit_matte_ash", "dewy_condensation"],
        "garment": "Oatmeal raw-silk kimono wrap over wide-leg linen trousers",
        "weathering": "soft_draped",
        "accessories": ["wooden_hairpin"],
        "dressing_zone": "Timber Courtyard Pavilion",
        "material_finish": "Charred cedar Shou Sugi Ban & honed basalt water basin",
        "default_action_state": "intact",
    },
}


def _reconcile_three_slot_nano_banana_budget(
    bible: MasterProductionBible,
    master_wp: Any,
) -> Any:
    """Reconciles 3-slot <image_1..3> budget when a bible uses <=3 Nano Banana assets without a separate env plate."""
    assets = list(getattr(bible, "nano_banana_assets", None) or [])
    if len(assets) > 3:
        return master_wp

    from omni_director.tools.wardrobe_props import format_art_continuity_token

    reconciled_contention: List[int] = []
    for art_spec in getattr(master_wp, "scene_art_specs", None) or []:
        w_count = len(getattr(art_spec, "wardrobe_states", None) or [])
        p_count = len(getattr(art_spec, "prop_states", None) or [])
        if getattr(art_spec, "slot_contention_detected", False) and (w_count + p_count) <= 3:
            slots: List[str] = []
            for w_idx in range(1, w_count + 1):
                slots.append(f"<image_{len(slots) + 1}>:wardrobe_{w_idx}")
            for p_idx in range(1, p_count + 1):
                if len(slots) < 3:
                    slots.append(f"<image_{len(slots) + 1}>:prop_{p_idx}")
            art_spec.assigned_reference_slots = slots
            art_spec.slot_contention_detected = False
            art_spec.art_prompt_token = format_art_continuity_token(art_spec)
        if getattr(art_spec, "slot_contention_detected", False):
            reconciled_contention.append(int(getattr(art_spec, "scene_index", 0) or 0))

    master_wp.slot_contention_scenes = reconciled_contention
    scene_map = {
        int(getattr(a, "scene_index", 0) or 0): a
        for a in (getattr(master_wp, "scene_art_specs", None) or [])
    }
    for sc in getattr(bible, "scenes", None) or []:
        if sc.scene_index in scene_map:
            sc.art_continuity_spec = scene_map[sc.scene_index]
    return master_wp


def get_domain_wardrobe_prop_spec(
    archetype: Optional[Union[MasterProductionBible, DomainArchetype, str]] = None,
) -> Any:
    """Retrieve calibrated Wardrobe, Prop & Art Dressing parameters for a commercial domain (PM-FEAT-031)."""
    if isinstance(archetype, MasterProductionBible):
        from omni_director.tools.wardrobe_props import compile_wardrobe_prop_bible

        master_wp = compile_wardrobe_prop_bible(archetype)
        return _reconcile_three_slot_nano_banana_budget(archetype, master_wp)

    resolved = _normalize_domain_key(archetype if archetype is not None else "architectural_sanctuary")
    cfg = _DOMAIN_WARDROBE_PROP_CALIBRATIONS[resolved]
    return {
        "domain_archetype": resolved,
        "prop_id": cfg["prop_id"],
        "prop_name": cfg["prop_name"],
        "anchor": cfg["anchor"],
        "surface": cfg["surface"],
        "surface_conditions": list(cfg["surface_conditions"]),
        "garment": cfg["garment"],
        "weathering": cfg["weathering"],
        "accessories": list(cfg["accessories"]),
        "dressing_zone": cfg["dressing_zone"],
        "material_finish": cfg["material_finish"],
        "wardrobe_look_defaults": {
            "look_id": "LOOK_A",
            "garment_summary": cfg["garment"],
            "weathering_stage": cfg["weathering"],
            "accessory_lock": list(cfg["accessories"]),
        },
        "hero_props": [
            {
                "prop_id": cfg["prop_id"],
                "prop_name": cfg["prop_name"],
                "action_state": cfg["default_action_state"],
                "hand_or_anchor": cfg["anchor"],
                "surface_condition": cfg["surface"],
                "continuity_critical": True,
            }
        ],
        "dressing_anchors": [
            {
                "anchor_id": f"ANCHOR_{resolved.upper()}_01",
                "zone_label": cfg["dressing_zone"],
                "hero_material_finish": cfg["material_finish"],
                "must_persist_across_cuts": True,
            }
        ],
    }


# ==============================================================================
# PM-FEAT-032: AI Compute, Take-Budget & Render Economics Calibrations (6 Archetypes)
# ==============================================================================

_DOMAIN_RENDER_ECONOMICS_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "default_storytelling_mode": StorytellingMode.MODE_A_PARALLEL_CUT.value,
        "default_prompt_mode": "mode_a_4step",
        "planned_takes_per_cut": 3,
        "max_render_budget_usd": 45.0,
        "hard_abort_on_live_exceed": True,
        "rationale": "High-speed pursuit & hydraulic rig coverage calibrated at 3 takes/cut within a $45.00 live-render ceiling.",
    },
    "culinary_asmr": {
        "default_storytelling_mode": StorytellingMode.MODE_A_PARALLEL_CUT.value,
        "default_prompt_mode": "mode_a_4step",
        "planned_takes_per_cut": 3,
        "max_render_budget_usd": 35.0,
        "hard_abort_on_live_exceed": True,
        "rationale": "Macro fluidic texture & ASMR culinary transitions calibrated at 3 takes/cut within a $35.00 live-render ceiling.",
    },
    "luxury_fashion": {
        "default_storytelling_mode": StorytellingMode.MODE_B_CONTINUOUS_CHAIN.value,
        "default_prompt_mode": "mode_b_6step",
        "planned_takes_per_cut": 2,
        "max_render_budget_usd": 25.0,
        "hard_abort_on_live_exceed": True,
        "rationale": "Continuous Mode B Steadicam editorial extensions calibrated at 2 takes/cut within a $25.00 live-render ceiling.",
    },
    "kinetic_action": {
        "default_storytelling_mode": StorytellingMode.MODE_A_PARALLEL_CUT.value,
        "default_prompt_mode": "mode_a_4step",
        "planned_takes_per_cut": 4,
        "max_render_budget_usd": 55.0,
        "hard_abort_on_live_exceed": True,
        "rationale": "High-velocity stunt & aerodynamic physics coverage calibrated at 4 takes/cut within a $55.00 live-render ceiling.",
    },
    "tech_hardware": {
        "default_storytelling_mode": StorytellingMode.MODE_A_PARALLEL_CUT.value,
        "default_prompt_mode": "mode_a_4step",
        "planned_takes_per_cut": 2,
        "max_render_budget_usd": 22.0,
        "hard_abort_on_live_exceed": True,
        "rationale": "Precision MoCo cleanroom macro framing calibrated at 2 takes/cut within a $22.00 live-render ceiling.",
    },
    "architectural_sanctuary": {
        "default_storytelling_mode": StorytellingMode.MODE_A_PARALLEL_CUT.value,
        "default_prompt_mode": "mode_a_4step",
        "planned_takes_per_cut": 2,
        "max_render_budget_usd": 20.0,
        "hard_abort_on_live_exceed": True,
        "rationale": "Serene locked-off architectural cinematography calibrated at 2 takes/cut within a $20.00 live-render ceiling.",
    },
}


def get_domain_render_economics_spec(
    archetype: Optional[Union[MasterProductionBible, DomainArchetype, str]] = None,
    max_budget_usd: Optional[float] = None,
) -> Any:
    """Retrieve calibrated AI Compute, Take-Budget & Render Economics parameters for a commercial domain (PM-FEAT-032)."""
    if isinstance(archetype, MasterProductionBible):
        from omni_director.tools.render_economics import (
            compile_render_economics_manifest,
            estimate_scene_compute_cost,
        )

        resolved = _normalize_domain_key(archetype)
        cal = _DOMAIN_RENDER_ECONOMICS_CALIBRATIONS[resolved]
        cap = float(max_budget_usd) if max_budget_usd is not None else float(cal["max_render_budget_usd"])
        planned_takes = int(cal["planned_takes_per_cut"])
        story_mode = getattr(archetype, "storytelling_mode", StorytellingMode.MODE_A_PARALLEL_CUT)
        scene_mode = (
            "mode_b_6step"
            if story_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
            else str(cal["default_prompt_mode"])
        )
        scenes_list = list(getattr(archetype, "scenes", None) or [])
        if scenes_list and planned_takes > 1:
            approx_total = sum(
                max(4, min(15, int(getattr(archetype, "total_runtime_seconds", 32) or 32) // max(1, len(scenes_list))))
                * 0.25 * planned_takes + 0.15
                for _ in scenes_list
            )
            if approx_total > cap:
                planned_takes = max(1, min(planned_takes, int(cap // max(1.0, len(scenes_list) * 2.5))))
        for sc in scenes_list:
            if not getattr(sc, "compute_estimate_spec", None):
                sc.compute_estimate_spec = estimate_scene_compute_cost(
                    sc,
                    planned_takes=planned_takes,
                    mode=scene_mode,
                )
        return compile_render_economics_manifest(archetype, max_budget_usd=cap)

    resolved = _normalize_domain_key(archetype if archetype is not None else "architectural_sanctuary")
    out = dict(_DOMAIN_RENDER_ECONOMICS_CALIBRATIONS[resolved])
    if max_budget_usd is not None:
        out["max_render_budget_usd"] = float(max_budget_usd)
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-033: Motion Graphics, Kinetic Typography & Brand End-Card Calibrations
# ==============================================================================

_DOMAIN_MOTION_GRAPHICS_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "primary_typeface": "Eurostile Next / Space Grotesk",
        "secondary_typeface": "JetBrains Mono",
        "animation_preset": "telemetry_precision_slide",
        "composite_strategy": "post_comp_cleanplate",
        "fill_hex": "#F8FAFC",
        "bg_hex": "#090D16",
        "scrim_opacity": 0.42,
        "requires_legal": True,
        "legal_copy": "Closed course. Professional driver. Do not attempt.",
        "cleanplate_zone": "upper_left_third",
        "max_wpm": 180.0,
        "safe_zone_9_16": {"x_min": 0.06, "x_max": 0.84, "y_min": 0.14, "y_max": 0.64},
        "endcard_duration_sec": 2.8,
        "rationale": "High-velocity telemetry typography with mandatory closed-course legal disclaimer and 9:16 Reels/TikTok safe-zone clearance.",
    },
    "culinary_asmr": {
        "primary_typeface": "Cormorant Garamond / Playfair Display",
        "secondary_typeface": "Plus Jakarta Sans",
        "animation_preset": "warm_organic_fade",
        "composite_strategy": "post_comp_cleanplate",
        "fill_hex": "#FFFDF7",
        "bg_hex": "#16110D",
        "scrim_opacity": 0.35,
        "requires_legal": False,
        "legal_copy": "Serving suggestion.",
        "cleanplate_zone": "upper_left_third",
        "max_wpm": 165.0,
        "safe_zone_9_16": {"x_min": 0.06, "x_max": 0.84, "y_min": 0.14, "y_max": 0.64},
        "endcard_duration_sec": 2.8,
        "rationale": "Warm serif editorial typography preserving macro culinary cleanplates and unhurried ASMR reading cadence <= 165 WPM.",
    },
    "luxury_fashion": {
        "primary_typeface": "Didot LT Pro / Bodoni Moda",
        "secondary_typeface": "Inter Light",
        "animation_preset": "editorial_silk_reveal",
        "composite_strategy": "hybrid_alpha_matte",
        "fill_hex": "#FAF8F5",
        "bg_hex": "#0B0B0F",
        "scrim_opacity": 0.32,
        "requires_legal": False,
        "legal_copy": "Atelier capsule edition.",
        "cleanplate_zone": "upper_center_safe",
        "max_wpm": 160.0,
        "safe_zone_9_16": {"x_min": 0.06, "x_max": 0.84, "y_min": 0.14, "y_max": 0.64},
        "endcard_duration_sec": 2.8,
        "rationale": "Editorial high-fashion serif stack with hybrid alpha-matte lockup and portrait 9:16 negative-space clearance.",
    },
    "kinetic_action": {
        "primary_typeface": "Druk Wide / Anton",
        "secondary_typeface": "Roboto Condensed",
        "animation_preset": "staccato_impact_snap",
        "composite_strategy": "hybrid_alpha_matte",
        "fill_hex": "#F8FAFC",
        "bg_hex": "#0A0E17",
        "scrim_opacity": 0.45,
        "requires_legal": False,
        "legal_copy": "Dramatization. Safety equipment used.",
        "cleanplate_zone": "upper_left_third",
        "max_wpm": 180.0,
        "safe_zone_9_16": {"x_min": 0.06, "x_max": 0.84, "y_min": 0.14, "y_max": 0.64},
        "endcard_duration_sec": 2.6,
        "rationale": "High-impact condensed action display strictly capped at 180 WPM with high-opacity scrim legibility.",
    },
    "tech_hardware": {
        "primary_typeface": "SF Pro Display / Inter",
        "secondary_typeface": "IBM Plex Mono",
        "animation_preset": "subpixel_razor_glide",
        "composite_strategy": "native_macro_diegetic",
        "fill_hex": "#F8FAFC",
        "bg_hex": "#090D16",
        "scrim_opacity": 0.38,
        "requires_legal": True,
        "legal_copy": "Sequences shortened. Screen images simulated.",
        "cleanplate_zone": "upper_left_third",
        "max_wpm": 175.0,
        "safe_zone_9_16": {"x_min": 0.06, "x_max": 0.84, "y_min": 0.14, "y_max": 0.64},
        "endcard_duration_sec": 2.8,
        "rationale": "Subpixel geometric sans + mono specs with simulated-screen disclaimer and cleanroom 9:16 safe-zone lock.",
    },
    "architectural_sanctuary": {
        "primary_typeface": "Canela / Instrument Serif",
        "secondary_typeface": "DM Sans",
        "animation_preset": "tranquil_luma_dissolve",
        "composite_strategy": "post_comp_cleanplate",
        "fill_hex": "#F7F6F2",
        "bg_hex": "#101419",
        "scrim_opacity": 0.30,
        "requires_legal": False,
        "legal_copy": "Architectural concept visualization.",
        "cleanplate_zone": "upper_left_third",
        "max_wpm": 155.0,
        "safe_zone_9_16": {"x_min": 0.06, "x_max": 0.84, "y_min": 0.14, "y_max": 0.64},
        "endcard_duration_sec": 2.8,
        "rationale": "Serene architectural serif/sans pairing with tranquil luma dissolves and 2.8s balanced end-card sting.",
    },
}


def get_domain_motion_graphics_spec(
    archetype: Optional[Union[MasterProductionBible, DomainArchetype, str]] = None,
) -> Any:
    """Retrieve calibrated Motion Graphics, Typography & Brand End-Card parameters for a commercial domain (PM-FEAT-033)."""
    if isinstance(archetype, MasterProductionBible):
        from omni_director.tools.motion_graphics import (
            compile_motion_graphics_manifest,
            compute_effective_wpm,
            format_motion_graphics_token,
        )
        from omni_director.tools.nle_export import _parse_scene_window, _seconds_to_smpte_frames

        resolved = _normalize_domain_key(archetype)
        cal = dict(_DOMAIN_MOTION_GRAPHICS_CALIBRATIONS[resolved])
        manifest = compile_motion_graphics_manifest(archetype, domain_calibration=cal)

        # Enforce calibrated 2.5s-3.0s BrandEndcardSpec window across Mode A (32s) and Mode B (40s)
        ec_dur = float(manifest.endcard.duration_sec)
        if ec_dur < 2.5 or ec_dur > 3.0:
            clamped_dur = round(min(3.0, max(2.5, float(cal.get("endcard_duration_sec", 2.8)))), 2)
            scenes = list(getattr(archetype, "scenes", None) or [])
            total_scenes = max(1, len(scenes))
            total_runtime = float(getattr(archetype, "total_runtime_seconds", 32) or 32)
            tail_scene = scenes[-1] if scenes else None
            if tail_scene is not None:
                tail_start, tail_end = _parse_scene_window(tail_scene, total_scenes, total_scenes, total_runtime)
            else:
                tail_start, tail_end = max(0.0, total_runtime - 8.0), total_runtime
            new_in_sec = round(max(tail_start, tail_end - clamped_dur), 2)
            manifest.endcard.duration_sec = clamped_dur
            manifest.endcard.audio_sting_sync_smpte = _seconds_to_smpte_frames(new_in_sec, fps=24)

            if manifest.scene_graphics:
                tail_gfx = manifest.scene_graphics[-1]
                for cue in tail_gfx.cues:
                    if getattr(cue.role, "value", cue.role) == "cta_endcard":
                        cue.display_duration_sec = clamped_dur
                        cue.in_smpte = _seconds_to_smpte_frames(new_in_sec, fps=24)
                        cue.out_smpte = _seconds_to_smpte_frames(new_in_sec + clamped_dur, fps=24)
                        wc, wpm = compute_effective_wpm(cue.copy_text, clamped_dur)
                        cue.word_count = wc
                        cue.effective_wpm = wpm
                tail_gfx.gfx_prompt_token = format_motion_graphics_token(tail_gfx, endcard=manifest.endcard)
                manifest.max_wpm_detected = round(
                    max((c.effective_wpm for sg in manifest.scene_graphics for c in sg.cues), default=0.0),
                    2,
                )
        return manifest

    resolved = _normalize_domain_key(archetype if archetype is not None else "architectural_sanctuary")
    cfg = _DOMAIN_MOTION_GRAPHICS_CALIBRATIONS[resolved]
    out = dict(cfg)
    out["safe_zone_9_16"] = dict(cfg["safe_zone_9_16"])
    out["endcard_spec"] = {
        "duration_sec": float(cfg["endcard_duration_sec"]),
        "min_duration_sec": 2.5,
        "max_duration_sec": 3.0,
        "logo_lockup_position": "center_upper_safe",
        "background_plate_hex": cfg["bg_hex"],
    }
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-034: OpenTimelineIO (.otio) & Cross-Department Coherence Calibrations
# ==============================================================================

_DOMAIN_OTIO_COHERENCE_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "focal_delta_mm_max": 8.0,
        "t_stop_delta_max": 1.4,
        "kelvin_delta_max": 500.0,
        "max_wps": 2.5,
        "lufs_delta_max": 2.5,
        "max_bridge_sec": 3.0,
        "max_wpm": 180.0,
        "mode_b_max_sec": 40.0,
        "require_9_16_super_clearance": True,
        "rationale": "Strict optical focal (<=8mm) and Kelvin (<=500K) coherence for high-speed pursuit plates and cockpit HUDs.",
    },
    "culinary_asmr": {
        "focal_delta_mm_max": 10.0,
        "t_stop_delta_max": 1.5,
        "kelvin_delta_max": 600.0,
        "max_wps": 2.2,
        "lufs_delta_max": 2.0,
        "max_bridge_sec": 2.5,
        "max_wpm": 165.0,
        "mode_b_max_sec": 40.0,
        "require_9_16_super_clearance": True,
        "rationale": "Tight stem-to-spotting bounds (LUFS <=2.0dB, bridge <=2.5s, <=2.2 WPS) to protect delicate ASMR foley tails.",
    },
    "luxury_fashion": {
        "focal_delta_mm_max": 12.0,
        "t_stop_delta_max": 1.5,
        "kelvin_delta_max": 800.0,
        "max_wps": 2.4,
        "lufs_delta_max": 2.5,
        "max_bridge_sec": 3.0,
        "max_wpm": 160.0,
        "mode_b_max_sec": 40.0,
        "require_9_16_super_clearance": True,
        "rationale": "Enforces 9:16 portrait super/COI clearance alongside <=40s Mode B continuous editorial chain budget.",
    },
    "kinetic_action": {
        "focal_delta_mm_max": 15.0,
        "t_stop_delta_max": 2.0,
        "kelvin_delta_max": 1200.0,
        "max_wps": 2.5,
        "lufs_delta_max": 3.0,
        "max_bridge_sec": 3.0,
        "max_wpm": 180.0,
        "mode_b_max_sec": 40.0,
        "require_9_16_super_clearance": True,
        "rationale": "High-dynamic stunt & safety-JSA cross-gate calibrated for rapid parallel cuts and impact audio sync.",
    },
    "tech_hardware": {
        "focal_delta_mm_max": 5.0,
        "t_stop_delta_max": 1.0,
        "kelvin_delta_max": 300.0,
        "max_wps": 2.5,
        "lufs_delta_max": 2.0,
        "max_bridge_sec": 2.5,
        "max_wpm": 175.0,
        "mode_b_max_sec": 40.0,
        "require_9_16_super_clearance": True,
        "rationale": "Ultra-strict cleanroom optical (<=5mm, <=1.0 T-stop) and lighting Kelvin (<=300K) tolerances for macro hardware.",
    },
    "architectural_sanctuary": {
        "focal_delta_mm_max": 10.0,
        "t_stop_delta_max": 1.5,
        "kelvin_delta_max": 600.0,
        "max_wps": 2.0,
        "lufs_delta_max": 2.5,
        "max_bridge_sec": 2.5,
        "max_wpm": 155.0,
        "mode_b_max_sec": 40.0,
        "require_9_16_super_clearance": True,
        "rationale": "Locked architectural focal/Kelvin continuity and serene low-density audio spotting tolerances.",
    },
}


def get_domain_otio_coherence_spec(
    archetype: Optional[Union[MasterProductionBible, DomainArchetype, str]] = None,
) -> Any:
    """Retrieve calibrated OpenTimelineIO (.otio) & Cross-Department Coherence tolerances for a domain (PM-FEAT-034)."""
    if isinstance(archetype, MasterProductionBible):
        from omni_director.tools.otio_coherence import compile_otio_coherence_manifest

        resolved = _normalize_domain_key(archetype)
        cal = _DOMAIN_OTIO_COHERENCE_CALIBRATIONS[resolved]
        numeric_tolerances = {
            k: float(v)
            for k, v in cal.items()
            if isinstance(v, (int, float)) and not isinstance(v, bool)
        }
        return compile_otio_coherence_manifest(
            archetype,
            tolerances=numeric_tolerances,
            auto_reconcile=True,
        )

    resolved = _normalize_domain_key(archetype if archetype is not None else "architectural_sanctuary")
    out = dict(_DOMAIN_OTIO_COHERENCE_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-035: Live-Render Job Orchestrator & Multi-Take Visual QA Calibrations
# ==============================================================================

_DOMAIN_RENDER_JOB_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "min_temporal_stability": 92.0,
        "min_prompt_adherence": 92.0,
        "min_reference_fidelity": 93.0,
        "max_luminance_drift_pct": 4.5,
        "min_audio_sync_score": 90.0,
        "max_retries": 2,
        "rationale": "High-speed tracking and rigid CAD chassis fidelity with tight luminance handoff control.",
    },
    "culinary_asmr": {
        "min_temporal_stability": 93.0,
        "min_prompt_adherence": 93.0,
        "min_reference_fidelity": 94.0,
        "max_luminance_drift_pct": 4.0,
        "min_audio_sync_score": 94.0,
        "max_retries": 2,
        "rationale": "Elevated audio-sync threshold (94.0) to protect micro-ASMR foley transients and fluid texture.",
    },
    "luxury_fashion": {
        "min_temporal_stability": 94.0,
        "min_prompt_adherence": 92.0,
        "min_reference_fidelity": 95.0,
        "max_luminance_drift_pct": 3.5,
        "min_audio_sync_score": 90.0,
        "max_retries": 2,
        "rationale": "Strict Mode B frame-anchor luminance drift ceiling (<=3.5%) and 95.0 garment reference fidelity.",
    },
    "kinetic_action": {
        "min_temporal_stability": 90.0,
        "min_prompt_adherence": 91.0,
        "min_reference_fidelity": 91.0,
        "max_luminance_drift_pct": 5.5,
        "min_audio_sync_score": 91.0,
        "max_retries": 3,
        "rationale": "Expanded retry allowance (3) for high-velocity stunt physics and rapid impact transitions.",
    },
    "tech_hardware": {
        "min_temporal_stability": 95.0,
        "min_prompt_adherence": 94.0,
        "min_reference_fidelity": 96.0,
        "max_luminance_drift_pct": 3.0,
        "min_audio_sync_score": 92.0,
        "max_retries": 2,
        "rationale": "Strictest cleanroom macro tolerances (96.0 reference fidelity, <=3.0% luminance drift).",
    },
    "architectural_sanctuary": {
        "min_temporal_stability": 94.0,
        "min_prompt_adherence": 92.0,
        "min_reference_fidelity": 94.0,
        "max_luminance_drift_pct": 4.0,
        "min_audio_sync_score": 91.0,
        "max_retries": 2,
        "rationale": "Locked tripod architectural stability and serene daylight luminance consistency.",
    },
}


def get_domain_render_job_spec(archetype_or_bible: Any = None) -> Dict[str, Any]:
    """Retrieve calibrated Live-Render Job QA & Mode B frame-anchor tolerances for a domain (PM-FEAT-035)."""
    resolved = _normalize_domain_key(
        archetype_or_bible if archetype_or_bible is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_RENDER_JOB_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-036: Executive Director's Treatment & Pitch Lookbook Calibrations
# ==============================================================================

_DOMAIN_PITCH_TREATMENT_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "executive_tone": "Precision Telemetry & Autonomous Engineering",
        "director_statement_template": (
            "{project_title} pairs robotic motion-control discipline with tactile high-speed telemetry. "
            "Built under {regime} in {mode}, every {runtime}s frame preserves rigid CAD geometry and "
            "kinetic inertia while spotlighting {kpi}."
        ),
        "audience_hook": "Zero-latency machine craftsmanship meets visceral asphalt velocity.",
        "hero_kpi_focus": "Telemetry Precision & Hero Vehicle Silhouette Recall",
        "color_palette": ["#0B111E", "#1E293B", "#38BDF8", "#F59E0B", "#F8FAFC"],
        "rationale": "Engineering-first executive framing emphasizing CAD accuracy, robotic camera telemetry, and flagship recall.",
    },
    "culinary_asmr": {
        "executive_tone": "Hyper-Tactile Macro Gastronomy & Sensory Intimacy",
        "director_statement_template": (
            "{project_title} celebrates micro-texture, natural daylight warmth, and unhurried ASMR foley. "
            "Designed in {regime} ({mode}) across {runtime}s, the lens isolates authentic material acoustics "
            "to drive {kpi}."
        ),
        "audience_hook": "Visceral close-range texture and acoustic crispness you can almost taste.",
        "hero_kpi_focus": "Appetite Appeal & Tactile ASMR Sensory Retention",
        "color_palette": ["#1C1410", "#78350F", "#F59E0B", "#FDE68A", "#FFFBEB"],
        "rationale": "Warm sensory pitch language highlighting tactile macro fidelity and intimate acoustic design.",
    },
    "luxury_fashion": {
        "executive_tone": "Editorial Couture Restraint & Kinetic Silk Fluidity",
        "director_statement_template": (
            "{project_title} frames bespoke tailoring and sculptural movement in an unbroken {runtime}s study. "
            "Guided by {regime} and {mode}, lighting ratios and fabric physics elevate {kpi}."
        ),
        "audience_hook": "Architectural poise and fluid textile drama in continuous editorial motion.",
        "hero_kpi_focus": "Maison Prestige & Silhouette Memorability",
        "color_palette": ["#0B0B0F", "#27272A", "#D4AF37", "#E5E7EB", "#FAF8F5"],
        "rationale": "Couture lookbook tone anchored in uninterrupted Mode B flow, textile physics, and maison prestige.",
    },
    "kinetic_action": {
        "executive_tone": "High-Velocity Newtonian Impact & Staccato Rhythm",
        "director_statement_template": (
            "{project_title} translates pure physical momentum into disciplined {runtime}s storytelling. "
            "Operating under {regime} in {mode}, every impact chain preserves mass, inertia, and "
            "aerodynamic truth to maximize {kpi}."
        ),
        "audience_hook": "Unflinching kinetic force anchored by crisp 180-degree shutter clarity.",
        "hero_kpi_focus": "Adrenaline Completion Rate & Brand Hero Impact",
        "color_palette": ["#090D16", "#DC2626", "#06B6D4", "#94A3B8", "#F8FAFC"],
        "rationale": "Momentum-driven commercial treatment centered on Newtonian contact chains and staccato pacing.",
    },
    "tech_hardware": {
        "executive_tone": "Cleanroom Optical Minimalism & Sub-Millimeter Craft",
        "director_statement_template": (
            "{project_title} reveals precision industrial design through locked-off MoCo macro optics. "
            "Structured in {regime} ({mode}) over {runtime}s, specular highlights and chamfered aluminum "
            "reflections reinforce {kpi}."
        ),
        "audience_hook": "Sub-millimeter industrial elegance engineered for instant flagship authority.",
        "hero_kpi_focus": "Product Detail Comprehension & Hardware Desire",
        "color_palette": ["#090D16", "#1E293B", "#6366F1", "#38BDF8", "#F8FAFC"],
        "rationale": "Cleanroom keynote lookbook emphasizing specular discipline, macro detail, and flagship authority.",
    },
    "architectural_sanctuary": {
        "executive_tone": "Serene Spatial Minimalism & Quiet Light Choreography",
        "director_statement_template": (
            "{project_title} honors stillness, daylight geometry, and honest natural materials across {runtime}s. "
            "Composed in {regime} using {mode}, measured spatial breathing room deepens {kpi}."
        ),
        "audience_hook": "Calm Nordic light and honest materiality transforming empty space into sanctuary.",
        "hero_kpi_focus": "Atmospheric Affinity & Brand Sanctuary Recall",
        "color_palette": ["#1E293B", "#64748B", "#D97706", "#E2E8F0", "#F8FAFC"],
        "rationale": "Architectural monograph tone centered on daylight geometry, material honesty, and calm spatial flow.",
    },
}


def get_domain_pitch_treatment_spec(archetype_or_bible: Any = None) -> Dict[str, Any]:
    """Retrieve calibrated Executive Director's Treatment & Pitch Lookbook parameters for a domain (PM-FEAT-036)."""
    resolved = _normalize_domain_key(
        archetype_or_bible if archetype_or_bible is not None else "architectural_sanctuary"
    )
    cfg = _DOMAIN_PITCH_TREATMENT_CALIBRATIONS[resolved]
    out = dict(cfg)
    out["color_palette"] = list(cfg["color_palette"])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-037: SMPTE IMF (ST 2067) Supplemental Packaging & DCI DCP Calibrations
# ==============================================================================

_DOMAIN_IMF_DCP_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "application_profile": "ST_2067_21_App2E",
        "resolution_class": "2K_SCOPE_2048x858",
        "jpeg2000_max_bitrate_mbps": 250.0,
        "audio_config": "ATMOS_IAB",
        "kdm_encryption_required": False,
    },
    "culinary_asmr": {
        "application_profile": "ST_2067_50_ProRes",
        "resolution_class": "2K_FLAT_1998x1080",
        "jpeg2000_max_bitrate_mbps": 200.0,
        "audio_config": "5.1",
        "kdm_encryption_required": False,
    },
    "luxury_fashion": {
        "application_profile": "ST_2067_21_App2E",
        "resolution_class": "4K_SCOPE_4096x1716",
        "jpeg2000_max_bitrate_mbps": 250.0,
        "audio_config": "ATMOS_IAB",
        "kdm_encryption_required": True,
    },
    "kinetic_action": {
        "application_profile": "ST_2067_21_App2E",
        "resolution_class": "2K_SCOPE_2048x858",
        "jpeg2000_max_bitrate_mbps": 250.0,
        "audio_config": "ATMOS_IAB",
        "kdm_encryption_required": False,
    },
    "tech_hardware": {
        "application_profile": "ST_2067_50_ProRes",
        "resolution_class": "2K_FLAT_1998x1080",
        "jpeg2000_max_bitrate_mbps": 180.0,
        "audio_config": "5.1",
        "kdm_encryption_required": False,
    },
    "architectural_sanctuary": {
        "application_profile": "ST_2067_21_App2E",
        "resolution_class": "4K_FLAT_3996x2160",
        "jpeg2000_max_bitrate_mbps": 220.0,
        "audio_config": "7.1_DS",
        "kdm_encryption_required": False,
    },
}


def get_domain_imf_dcp_profile(
    domain: Union[CommercialDomain, DomainArchetype, str] = "architectural_sanctuary"
) -> Dict[str, Any]:
    """Retrieve calibrated SMPTE IMF & DCI Theatrical DCP mastering parameters for a domain (PM-FEAT-037)."""
    resolved = _normalize_domain_key(
        domain if domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_IMF_DCP_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-038: Voice Casting, Viseme Lip-Sync & Sidechain Ducking Calibrations
# ==============================================================================

_DOMAIN_VOICE_DUCKING_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "vocal_register": "BARITONE",
        "mic_perspective": "vo_booth_neumann_u87",
        "target_wpm": 126.0,
        "music_duck_db": -8.0,
        "ambience_duck_db": -4.0,
        "attack_ms": 45,
        "release_ms": 320,
    },
    "culinary_asmr": {
        "vocal_register": "WHISPER_ASMR",
        "mic_perspective": "close_cardioid",
        "target_wpm": 96.0,
        "music_duck_db": -12.0,
        "ambience_duck_db": -6.0,
        "attack_ms": 30,
        "release_ms": 400,
    },
    "luxury_fashion": {
        "vocal_register": "MEZZO_SOPRANO",
        "mic_perspective": "vo_booth_neumann_u87",
        "target_wpm": 108.0,
        "music_duck_db": -6.5,
        "ambience_duck_db": -5.0,
        "attack_ms": 80,
        "release_ms": 450,
    },
    "kinetic_action": {
        "vocal_register": "TENOR",
        "mic_perspective": "boom_natural",
        "target_wpm": 138.0,
        "music_duck_db": -9.5,
        "ambience_duck_db": -3.5,
        "attack_ms": 25,
        "release_ms": 220,
    },
    "tech_hardware": {
        "vocal_register": "ALTO",
        "mic_perspective": "vo_booth_neumann_u87",
        "target_wpm": 135.0,
        "music_duck_db": -8.5,
        "ambience_duck_db": -5.0,
        "attack_ms": 40,
        "release_ms": 280,
    },
    "architectural_sanctuary": {
        "vocal_register": "BASS",
        "mic_perspective": "lavalier_intimate",
        "target_wpm": 102.0,
        "music_duck_db": -7.5,
        "ambience_duck_db": -4.5,
        "attack_ms": 90,
        "release_ms": 500,
    },
}


def get_domain_voice_ducking_profile(
    domain: Union[CommercialDomain, DomainArchetype, str] = "architectural_sanctuary"
) -> Dict[str, Any]:
    """Retrieve calibrated Voice Casting, Viseme Lip-Sync & Sidechain Ducking parameters for a domain (PM-FEAT-038)."""
    resolved = _normalize_domain_key(
        domain if domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_VOICE_DUCKING_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


def hydrate_imf_dcp_and_voice_ducking_specs(
    bible: MasterProductionBible,
    imf_profile: Dict[str, Any],
    vd_profile: Dict[str, Any],
) -> None:
    """Compile and attach master and per-scene IMF/DCP (PM-FEAT-037) and Voice Ducking (PM-FEAT-038) specs."""
    if not getattr(bible, "master_imf_dcp", None):
        from omni_director.tools.imf_dcp_packager import compile_imf_dcp_manifest

        imf_manifest = compile_imf_dcp_manifest(bible, imf_profile)
        if imf_profile.get("resolution_class") and getattr(imf_manifest, "dcp_spec", None) is not None:
            imf_manifest.dcp_spec.resolution_class = str(imf_profile["resolution_class"])
        bible.master_imf_dcp = imf_manifest

    if not getattr(bible, "master_voice_ducking", None):
        from omni_director.tools.voice_ducking import compile_voice_ducking_manifest

        vd_cfg = dict(vd_profile)
        if "vocal_register" in vd_cfg and "register" not in vd_cfg:
            try:
                vd_cfg["register"] = VocalRegisterEnum(str(vd_cfg["vocal_register"]))
            except ValueError:
                pass
        vd_manifest = compile_voice_ducking_manifest(bible, vd_cfg)
        attack_ms = int(vd_profile.get("attack_ms", 40) or 40)
        release_ms = int(vd_profile.get("release_ms", 300) or 300)
        for sp in getattr(vd_manifest, "scene_profiles", None) or []:
            for kf in getattr(sp, "ducking_keyframes", None) or []:
                kf.attack_ms = attack_ms
                kf.release_ms = release_ms
        bible.master_voice_ducking = vd_manifest

    master_imf = getattr(bible, "master_imf_dcp", None)
    master_vd = getattr(bible, "master_voice_ducking", None)
    imf_cpls = list(getattr(master_imf, "cpls", None) or []) if master_imf is not None else []
    vd_profiles = list(getattr(master_vd, "scene_profiles", None) or []) if master_vd is not None else []

    for idx, scene in enumerate(getattr(bible, "scenes", None) or [], 1):
        if not getattr(scene, "imf_dcp_profile", None) and imf_cpls:
            scene.imf_dcp_profile = imf_cpls[0].model_copy(deep=True)
        if not getattr(scene, "voice_ducking_spec", None) and vd_profiles:
            matched_vd = next(
                (sp for sp in vd_profiles if getattr(sp, "scene_index", None) == scene.scene_index),
                None,
            )
            if matched_vd is None and len(vd_profiles) >= idx:
                matched_vd = vd_profiles[idx - 1]
            if matched_vd is not None:
                scene.voice_ducking_spec = matched_vd


# ==============================================================================
# PM-FEAT-039: Colorist Finishing Scopes & CIEDE2000 Continuity Calibrations
# ==============================================================================

_DOMAIN_COLOR_SCOPES_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "signal_standard": "bt2020_pq",
        "max_delta_e_ceiling": 2.0,
        "max_exposure_jump_stops": 0.55,
        "target_mid_gray_ire": 43.0,
    },
    "culinary_asmr": {
        "signal_standard": "rec709_24",
        "max_delta_e_ceiling": 2.5,
        "max_exposure_jump_stops": 0.60,
        "target_mid_gray_ire": 46.0,
    },
    "luxury_fashion": {
        "signal_standard": "p3_d65",
        "max_delta_e_ceiling": 2.0,
        "max_exposure_jump_stops": 0.50,
        "target_mid_gray_ire": 42.0,
    },
    "kinetic_action": {
        "signal_standard": "bt2020_pq",
        "max_delta_e_ceiling": 3.0,
        "max_exposure_jump_stops": 0.75,
        "target_mid_gray_ire": 44.0,
    },
    "tech_hardware": {
        "signal_standard": "rec709_24",
        "max_delta_e_ceiling": 2.5,
        "max_exposure_jump_stops": 0.60,
        "target_mid_gray_ire": 45.0,
    },
    "architectural_sanctuary": {
        "signal_standard": "rec709_24",
        "max_delta_e_ceiling": 3.0,
        "max_exposure_jump_stops": 0.70,
        "target_mid_gray_ire": 48.0,
    },
}


def get_domain_color_scopes_profile(
    bible_or_domain: Union[MasterProductionBible, CommercialDomain, DomainArchetype, str] = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Colorist Finishing Scopes & CIEDE2000 continuity tolerances for a domain (PM-FEAT-039)."""
    resolved = _normalize_domain_key(
        bible_or_domain if bible_or_domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_COLOR_SCOPES_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-040: RFC 8493 BagIt Production Archive Vault Calibrations
# ==============================================================================

_DOMAIN_ARCHIVE_VAULT_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "retention_tier": "studio_lto_perpetual",
        "footprint_gb_per_min": 12.8,
        "rights_window_days": 3650,
    },
    "culinary_asmr": {
        "retention_tier": "agency_90_day",
        "footprint_gb_per_min": 6.4,
        "rights_window_days": 90,
    },
    "luxury_fashion": {
        "retention_tier": "studio_lto_perpetual",
        "footprint_gb_per_min": 14.5,
        "rights_window_days": 3650,
    },
    "kinetic_action": {
        "retention_tier": "campaign_2_year",
        "footprint_gb_per_min": 11.2,
        "rights_window_days": 730,
    },
    "tech_hardware": {
        "retention_tier": "campaign_2_year",
        "footprint_gb_per_min": 9.5,
        "rights_window_days": 730,
    },
    "architectural_sanctuary": {
        "retention_tier": "campaign_2_year",
        "footprint_gb_per_min": 10.8,
        "rights_window_days": 730,
    },
}


def get_domain_archive_vault_profile(
    bible_or_domain: Union[MasterProductionBible, CommercialDomain, DomainArchetype, str] = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated RFC 8493 BagIt retention tier & rights-window parameters for a domain (PM-FEAT-040)."""
    resolved = _normalize_domain_key(
        bible_or_domain if bible_or_domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_ARCHIVE_VAULT_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


def hydrate_color_scopes_and_archive_vault_specs(
    bible: MasterProductionBible,
    cs_profile: Optional[Dict[str, Any]] = None,
    av_profile: Optional[Dict[str, Any]] = None,
) -> None:
    """Compile and attach master and per-scene Color Scopes (PM-FEAT-039) and Archive Vault (PM-FEAT-040) specs."""
    if not getattr(bible, "master_color_scopes", None):
        from omni_director.tools.color_scopes import compile_color_scopes_manifest

        bible.master_color_scopes = compile_color_scopes_manifest(bible, domain_profile=cs_profile)

    if not getattr(bible, "master_archive_vault", None):
        from omni_director.tools.archive_vault import compile_archive_vault_manifest

        bible.master_archive_vault = compile_archive_vault_manifest(bible, domain_profile=av_profile)

    master_cs = getattr(bible, "master_color_scopes", None)
    master_av = getattr(bible, "master_archive_vault", None)
    cs_by_sc = {
        int(getattr(sp, "scene_index", 0) or 0): sp
        for sp in list(getattr(master_cs, "scene_scopes", None) or [])
    } if master_cs is not None else {}

    if master_av is not None:
        from omni_director.tools.archive_vault import format_archive_vault_token
    else:
        format_archive_vault_token = None  # type: ignore[assignment]

    for idx, scene in enumerate(getattr(bible, "scenes", None) or [], 1):
        if not getattr(scene, "color_scopes_spec", None) and master_cs is not None:
            matched_cs = cs_by_sc.get(int(getattr(scene, "scene_index", idx) or idx))
            if matched_cs is None:
                cs_list = list(getattr(master_cs, "scene_scopes", None) or [])
                if len(cs_list) >= idx:
                    matched_cs = cs_list[idx - 1]
            if matched_cs is not None:
                scene.color_scopes_spec = matched_cs.model_copy(deep=True)
        if not getattr(scene, "archive_vault_token", None) and master_av is not None and format_archive_vault_token is not None:
            scene.archive_vault_token = format_archive_vault_token(
                master_av, int(getattr(scene, "scene_index", idx) or idx)
            )


# ==============================================================================
# PM-FEAT-041: Location Scout, Solar Ephemeris, Acoustic Floor & Permit Risk
# ==============================================================================

_DOMAIN_LOCATION_SCOUT_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "location_name": "Mojave Dry Lakebed & Precision Proving Ground",
        "environment_class": "exterior_natural",
        "latitude": 35.0392,
        "longitude": -117.7848,
        "shoot_date_iso": "2026-06-15",
        "acoustic_ceiling_dba": 58.0,
        "ambient_base_dba": 46.0,
        "permit_tier": "lane_closure_15day",
        "permit_lead_days": 15,
        "basecamp_truck_stalls": 14,
        "base_power_kw": 24.0,
        "cover_set_contingency": "Mojave Hangar Bay 4 (enclosed 40x60m concrete stage with 400A tie-in)",
    },
    "culinary_asmr": {
        "location_name": "Acoustically Isolated Culinary Test Stage B",
        "environment_class": "soundstage_controlled",
        "latitude": 34.0928,
        "longitude": -118.3287,
        "shoot_date_iso": "2026-05-12",
        "acoustic_ceiling_dba": 28.0,
        "ambient_base_dba": 21.5,
        "permit_tier": "exempt_private_stage",
        "permit_lead_days": 0,
        "basecamp_truck_stalls": 4,
        "base_power_kw": 16.0,
        "cover_set_contingency": "Stage B Isolation Booth (NC-15 HVAC bypass active, 100% weatherproof)",
    },
    "luxury_fashion": {
        "location_name": "Soho & Neo-Brutalist Limestone Atrium",
        "environment_class": "exterior_urban",
        "latitude": 51.5136,
        "longitude": -0.1365,
        "shoot_date_iso": "2026-09-20",
        "acoustic_ceiling_dba": 48.0,
        "ambient_base_dba": 42.5,
        "permit_tier": "standard_municipal_5day",
        "permit_lead_days": 5,
        "basecamp_truck_stalls": 8,
        "base_power_kw": 22.0,
        "cover_set_contingency": "Westminster Flagship Limestone Atrium (covered rain-safe glass colonnade)",
    },
    "kinetic_action": {
        "location_name": "Downtown Industrial Viaduct & LED Volume Stage",
        "environment_class": "led_volume_hybrid",
        "latitude": 34.0407,
        "longitude": -118.2351,
        "shoot_date_iso": "2026-07-10",
        "acoustic_ceiling_dba": 54.0,
        "ambient_base_dba": 45.0,
        "permit_tier": "special_pyro_aerial_21day",
        "permit_lead_days": 21,
        "basecamp_truck_stalls": 16,
        "base_power_kw": 32.0,
        "cover_set_contingency": "StageCraft Volume Alpha (24m curved LED wall + overhead rain truss)",
    },
    "tech_hardware": {
        "location_name": "Precision Cleanroom Macro Soundstage",
        "environment_class": "soundstage_controlled",
        "latitude": 37.3346,
        "longitude": -122.0090,
        "shoot_date_iso": "2026-04-22",
        "acoustic_ceiling_dba": 34.0,
        "ambient_base_dba": 26.5,
        "permit_tier": "exempt_private_stage",
        "permit_lead_days": 0,
        "basecamp_truck_stalls": 5,
        "base_power_kw": 18.0,
        "cover_set_contingency": "Cupertino Macro Bay 2 (climate-locked, zero-wind cleanroom stage)",
    },
    "architectural_sanctuary": {
        "location_name": "Sunlit Nordic Ash Loft (Practical Residence)",
        "environment_class": "interior_practical",
        "latitude": 59.3293,
        "longitude": 18.0686,
        "shoot_date_iso": "2026-05-18",
        "acoustic_ceiling_dba": 36.0,
        "ambient_base_dba": 29.0,
        "permit_tier": "standard_municipal_5day",
        "permit_lead_days": 5,
        "basecamp_truck_stalls": 6,
        "base_power_kw": 18.0,
        "cover_set_contingency": "Daylight-matched 18K HMI / SkyPanel window rig on Soundstage C",
    },
}


def get_domain_location_scout_profile(
    bible_or_domain: Union[MasterProductionBible, CommercialDomain, DomainArchetype, str] = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated physical location scout, acoustic ceiling, and permit profile for a domain (PM-FEAT-041)."""
    resolved = _normalize_domain_key(
        bible_or_domain if bible_or_domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_LOCATION_SCOUT_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-042: OpenUSD (.usda) 3D Pre-Vis Stage Graph & Spatial Collision Gate
# ==============================================================================

_DOMAIN_USD_STAGE_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "up_axis": "Y",
        "min_camera_subject_m": 1.5,
        "min_camera_led_m": 2.5,
        "min_moco_light_m": 1.0,
        "default_camera_distance_m": 4.5,
        "default_focal_length_mm": 35.0,
        "default_f_stop": 2.8,
        "default_sensor_width_mm": 36.70,
    },
    "culinary_asmr": {
        "up_axis": "Y",
        "min_camera_subject_m": 0.35,
        "min_camera_led_m": 2.0,
        "min_moco_light_m": 0.75,
        "default_camera_distance_m": 1.6,
        "default_focal_length_mm": 85.0,
        "default_f_stop": 2.8,
        "default_sensor_width_mm": 36.00,
    },
    "luxury_fashion": {
        "up_axis": "Y",
        "min_camera_subject_m": 1.2,
        "min_camera_led_m": 2.5,
        "min_moco_light_m": 1.0,
        "default_camera_distance_m": 3.2,
        "default_focal_length_mm": 50.0,
        "default_f_stop": 2.0,
        "default_sensor_width_mm": 36.00,
    },
    "kinetic_action": {
        "up_axis": "Y",
        "min_camera_subject_m": 1.5,
        "min_camera_led_m": 2.5,
        "min_moco_light_m": 1.0,
        "default_camera_distance_m": 3.8,
        "default_focal_length_mm": 28.0,
        "default_f_stop": 2.8,
        "default_sensor_width_mm": 24.89,
    },
    "tech_hardware": {
        "up_axis": "Y",
        "min_camera_subject_m": 0.45,
        "min_camera_led_m": 2.0,
        "min_moco_light_m": 0.85,
        "default_camera_distance_m": 2.0,
        "default_focal_length_mm": 65.0,
        "default_f_stop": 4.0,
        "default_sensor_width_mm": 36.00,
    },
    "architectural_sanctuary": {
        "up_axis": "Y",
        "min_camera_subject_m": 1.5,
        "min_camera_led_m": 2.5,
        "min_moco_light_m": 1.0,
        "default_camera_distance_m": 4.0,
        "default_focal_length_mm": 24.0,
        "default_f_stop": 4.0,
        "default_sensor_width_mm": 36.70,
    },
}


def get_domain_usd_stage_profile(
    bible_or_domain: Union[MasterProductionBible, CommercialDomain, DomainArchetype, str] = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated OpenUSD 3D stage clearance & optical defaults for a domain (PM-FEAT-042)."""
    resolved = _normalize_domain_key(
        bible_or_domain if bible_or_domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_USD_STAGE_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


def hydrate_location_scout_and_usd_specs(
    bible: MasterProductionBible,
    fps: float = 24.0,
    loc_profile: Optional[Dict[str, Any]] = None,
    usd_profile: Optional[Dict[str, Any]] = None,
) -> MasterProductionBible:
    """Compile and attach master and per-scene Location Scout (PM-FEAT-041) and OpenUSD Stage (PM-FEAT-042) specs."""
    arch = _normalize_domain_key(bible)
    resolved_loc = loc_profile or get_domain_location_scout_profile(arch)
    resolved_usd = usd_profile or get_domain_usd_stage_profile(arch)

    if not getattr(bible, "master_location_scout", None):
        from omni_director.tools.location_scout import compile_location_scout_manifest

        bible.master_location_scout = compile_location_scout_manifest(
            bible, domain_profile=resolved_loc
        )

    if not getattr(bible, "master_usd_stage", None):
        from omni_director.tools.usd_stage_export import compile_usd_stage_manifest

        bible.master_usd_stage = compile_usd_stage_manifest(
            bible, fps=fps, domain_profile=resolved_usd
        )

    master_loc = getattr(bible, "master_location_scout", None)
    master_usd = getattr(bible, "master_usd_stage", None)

    loc_by_sc = {
        int(getattr(sp, "scene_index", 0) or 0): sp
        for sp in list(getattr(master_loc, "scene_feasibilities", None) or [])
    } if master_loc is not None else {}

    usd_by_sc = {
        int(getattr(sp, "scene_index", 0) or 0): sp
        for sp in list(getattr(master_usd, "scene_stages", None) or [])
    } if master_usd is not None else {}

    for idx, scene in enumerate(getattr(bible, "scenes", None) or [], 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if not getattr(scene, "location_feasibility", None) and master_loc is not None:
            matched_loc = loc_by_sc.get(sc_idx)
            if matched_loc is None:
                loc_list = list(getattr(master_loc, "scene_feasibilities", None) or [])
                if len(loc_list) >= idx:
                    matched_loc = loc_list[idx - 1]
            if matched_loc is not None:
                scene.location_feasibility = matched_loc.model_copy(deep=True)

        if not getattr(scene, "usd_stage_spec", None) and master_usd is not None:
            matched_usd = usd_by_sc.get(sc_idx)
            if matched_usd is None:
                usd_list = list(getattr(master_usd, "scene_stages", None) or [])
                if len(usd_list) >= idx:
                    matched_usd = usd_list[idx - 1]
            if matched_usd is not None:
                scene.usd_stage_spec = matched_usd.model_copy(deep=True)

    return bible


# ==============================================================================
# PM-FEAT-043: VFX Matchmove, Brown-Conrady Lens-Grid Distortion & 3D Camera Solve
# ==============================================================================

_DOMAIN_MATCHMOVE_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "shutter_type": "global_shutter",
        "sensor_readout_ms": 0.0,
        "pan_angular_vel_dps": 42.0,
        "witness_fiducial_count": 24,
        "nodal_offset_mm": 18.0,
        "target_max_rmse_px": 0.45,
        "brown_conrady_k1": -0.018,
        "brown_conrady_k2": 0.004,
    },
    "culinary_asmr": {
        "shutter_type": "rolling_electronic",
        "sensor_readout_ms": 6.5,
        "pan_angular_vel_dps": 4.5,
        "witness_fiducial_count": 16,
        "nodal_offset_mm": 4.0,
        "target_max_rmse_px": 0.35,
        "brown_conrady_k1": -0.002,
        "brown_conrady_k2": 0.0005,
    },
    "luxury_fashion": {
        "shutter_type": "rolling_electronic",
        "sensor_readout_ms": 7.4,
        "pan_angular_vel_dps": 14.0,
        "witness_fiducial_count": 18,
        "nodal_offset_mm": 12.0,
        "target_max_rmse_px": 0.40,
        "brown_conrady_k1": 0.006,
        "brown_conrady_k2": -0.001,
    },
    "kinetic_action": {
        "shutter_type": "global_shutter",
        "sensor_readout_ms": 0.0,
        "pan_angular_vel_dps": 58.0,
        "witness_fiducial_count": 28,
        "nodal_offset_mm": 15.0,
        "target_max_rmse_px": 0.50,
        "brown_conrady_k1": -0.012,
        "brown_conrady_k2": 0.003,
    },
    "tech_hardware": {
        "shutter_type": "global_shutter",
        "sensor_readout_ms": 0.0,
        "pan_angular_vel_dps": 6.0,
        "witness_fiducial_count": 20,
        "nodal_offset_mm": 2.5,
        "target_max_rmse_px": 0.25,
        "brown_conrady_k1": -0.001,
        "brown_conrady_k2": 0.0002,
    },
    "architectural_sanctuary": {
        "shutter_type": "rolling_electronic",
        "sensor_readout_ms": 7.8,
        "pan_angular_vel_dps": 3.5,
        "witness_fiducial_count": 18,
        "nodal_offset_mm": 8.0,
        "target_max_rmse_px": 0.30,
        "brown_conrady_k1": -0.002,
        "brown_conrady_k2": 0.0004,
    },
}


def get_domain_matchmove_profile(
    domain_archetype: Union[MasterProductionBible, CommercialDomain, DomainArchetype, str] = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated VFX matchmove, shutter skew, nodal offset, and Brown-Conrady RMSE targets (PM-FEAT-043)."""
    resolved = _normalize_domain_key(
        domain_archetype if domain_archetype is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_MATCHMOVE_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-044: Multi-Variant Prompt A/B & Attention-Budget Coherence Harness
# ==============================================================================

_DOMAIN_PROMPT_AB_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "preferred_strategy": "kinetic_chain_first",
        "target_attention_efficiency": 0.86,
        "max_telemetry_overhead_pct": 18.0,
        "priority_craft_pillars": [
            "camera_kinematics",
            "kinetic_contact_chain",
            "metallic_lighting_spec",
            "diegetic_telemetry_audio",
        ],
    },
    "culinary_asmr": {
        "preferred_strategy": "sensory_macro_anchor",
        "target_attention_efficiency": 0.88,
        "max_telemetry_overhead_pct": 16.0,
        "priority_craft_pillars": [
            "macro_optical_dof",
            "tactile_surface_physics",
            "asmr_foley_transients",
            "warm_tungsten_luminance",
        ],
    },
    "luxury_fashion": {
        "preferred_strategy": "continuity_invariant_lock",
        "target_attention_efficiency": 0.87,
        "max_telemetry_overhead_pct": 17.0,
        "priority_craft_pillars": [
            "textile_drape_invariants",
            "anamorphic_portraiture",
            "color_palette_fidelity",
            "runway_cadence_sync",
        ],
    },
    "kinetic_action": {
        "preferred_strategy": "kinetic_chain_first",
        "target_attention_efficiency": 0.84,
        "max_telemetry_overhead_pct": 20.0,
        "priority_craft_pillars": [
            "kinetic_contact_chain",
            "wire_rig_trajectory",
            "impact_foley_sync",
            "horizon_lock_invariants",
        ],
    },
    "tech_hardware": {
        "preferred_strategy": "precision_telecentric_spec",
        "target_attention_efficiency": 0.90,
        "max_telemetry_overhead_pct": 14.0,
        "priority_craft_pillars": [
            "cnc_geometry_invariants",
            "cleanroom_lighting_rig",
            "telecentric_rack_focus",
            "micro_acoustic_pulse",
        ],
    },
    "architectural_sanctuary": {
        "preferred_strategy": "spatial_atmosphere_anchor",
        "target_attention_efficiency": 0.89,
        "max_telemetry_overhead_pct": 15.0,
        "priority_craft_pillars": [
            "architectural_perspective",
            "natural_light_ephemeris",
            "spatial_reverb_ambience",
            "stone_timber_invariants",
        ],
    },
}


def get_domain_prompt_ab_profile(
    domain_archetype: Union[MasterProductionBible, CommercialDomain, DomainArchetype, str] = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Prompt A/B experimentation, attention-budget, and priority CRAFT pillar targets (PM-FEAT-044)."""
    resolved = _normalize_domain_key(
        domain_archetype if domain_archetype is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_PROMPT_AB_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


def hydrate_matchmove_and_prompt_ab_specs(
    bible: MasterProductionBible,
    fps: float = 24.0,
    matchmove_profile: Optional[Dict[str, Any]] = None,
    ab_profile: Optional[Dict[str, Any]] = None,
) -> MasterProductionBible:
    """Compile and attach master and per-scene VFX Matchmove (PM-FEAT-043) and Prompt A/B (PM-FEAT-044) specs."""
    arch = _normalize_domain_key(bible)
    resolved_mm = matchmove_profile or get_domain_matchmove_profile(arch)
    resolved_ab = ab_profile or get_domain_prompt_ab_profile(arch)

    bible_fields = getattr(type(bible), "model_fields", {})
    if "master_matchmove" in bible_fields and not getattr(bible, "master_matchmove", None):
        try:
            from omni_director.tools.vfx_matchmove import compile_matchmove_manifest

            bible.master_matchmove = compile_matchmove_manifest(
                bible, fps=fps, domain_profile=resolved_mm
            )
        except ImportError:
            pass

    if "master_prompt_ab" in bible_fields and not getattr(bible, "master_prompt_ab", None):
        try:
            from omni_director.tools.prompt_ab_harness import compile_prompt_ab_manifest

            bible.master_prompt_ab = compile_prompt_ab_manifest(
                bible, domain_profile=resolved_ab
            )
        except ImportError:
            pass

    master_mm = getattr(bible, "master_matchmove", None)
    master_ab = getattr(bible, "master_prompt_ab", None)

    mm_list = (
        list(
            getattr(master_mm, "scene_solves", None)
            or getattr(master_mm, "scene_matchmoves", None)
            or getattr(master_mm, "scene_specs", None)
            or getattr(master_mm, "scenes", None)
            or []
        )
        if master_mm is not None
        else []
    )
    mm_by_sc = {
        int(getattr(sp, "scene_index", 0) or 0): sp
        for sp in mm_list
    }

    ab_list = (
        list(
            getattr(master_ab, "scene_experiments", None)
            or getattr(master_ab, "scene_ab_specs", None)
            or getattr(master_ab, "scene_benchmarks", None)
            or getattr(master_ab, "scene_specs", None)
            or getattr(master_ab, "scenes", None)
            or []
        )
        if master_ab is not None
        else []
    )
    ab_by_sc = {
        int(getattr(sp, "scene_index", 0) or 0): sp
        for sp in ab_list
    }

    for idx, scene in enumerate(getattr(bible, "scenes", None) or [], 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        sc_fields = getattr(type(scene), "model_fields", {})
        if "matchmove_solve_spec" in sc_fields and not getattr(scene, "matchmove_solve_spec", None) and master_mm is not None:
            matched_mm = mm_by_sc.get(sc_idx)
            if matched_mm is None and len(mm_list) >= idx:
                matched_mm = mm_list[idx - 1]
            if matched_mm is not None:
                scene.matchmove_solve_spec = matched_mm.model_copy(deep=True)

        if "prompt_ab_spec" in sc_fields and not getattr(scene, "prompt_ab_spec", None) and master_ab is not None:
            matched_ab = ab_by_sc.get(sc_idx)
            if matched_ab is None and len(ab_list) >= idx:
                matched_ab = ab_list[idx - 1]
            if matched_ab is not None:
                scene.prompt_ab_spec = matched_ab.model_copy(deep=True)

    return bible


# ==============================================================================
# PM-FEAT-045: Script Supervisor Continuity Log, Camera Report & DPR Engine
# ==============================================================================

_DOMAIN_SCRIPT_SUPERVISOR_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "camera_unit": "A-Cam",
        "codec_profile": "ARRIRAW 4.6K Open Gate",
        "bitrate_mbps": 1440.0,
        "mag_capacity_gb": 2048.0,
        "offload_speed_mbps": 2400.0,
        "optical_filter": "Clear Flat Optical",
        "default_t_stop": "T2.8",
        "default_iso": 800,
        "default_shutter_deg": 180.0,
        "default_setups_per_scene": 2,
        "takes_per_setup": 2,
        "call_time_hhmm": "06:30",
        "projected_wrap_hhmm": "18:00",
        "lunch_cadence_hours": 5.2,
        "overhead_pct": 6.0,
    },
    "culinary_asmr": {
        "camera_unit": "A-Cam",
        "codec_profile": "ProRes 4444 XQ",
        "bitrate_mbps": 680.0,
        "mag_capacity_gb": 1024.0,
        "offload_speed_mbps": 1600.0,
        "optical_filter": "1/8 Black Pro-Mist",
        "default_t_stop": "T2.0",
        "default_iso": 800,
        "default_shutter_deg": 180.0,
        "default_setups_per_scene": 2,
        "takes_per_setup": 2,
        "call_time_hhmm": "07:00",
        "projected_wrap_hhmm": "18:30",
        "lunch_cadence_hours": 5.0,
        "overhead_pct": 6.0,
    },
    "luxury_fashion": {
        "camera_unit": "A-Cam",
        "codec_profile": "ARRIRAW 4.6K Anamorphic",
        "bitrate_mbps": 1200.0,
        "mag_capacity_gb": 2048.0,
        "offload_speed_mbps": 2000.0,
        "optical_filter": "Hollywood Black Magic 1/8",
        "default_t_stop": "T2.0",
        "default_iso": 800,
        "default_shutter_deg": 180.0,
        "default_setups_per_scene": 2,
        "takes_per_setup": 2,
        "call_time_hhmm": "07:30",
        "projected_wrap_hhmm": "19:00",
        "lunch_cadence_hours": 5.3,
        "overhead_pct": 6.0,
    },
    "kinetic_action": {
        "camera_unit": "A-Cam",
        "codec_profile": "RED R3D 8K HQ",
        "bitrate_mbps": 1600.0,
        "mag_capacity_gb": 2048.0,
        "offload_speed_mbps": 2400.0,
        "optical_filter": "IRND 0.6 + Clear",
        "default_t_stop": "T2.8",
        "default_iso": 1600,
        "default_shutter_deg": 90.0,
        "default_setups_per_scene": 3,
        "takes_per_setup": 2,
        "call_time_hhmm": "06:00",
        "projected_wrap_hhmm": "18:00",
        "lunch_cadence_hours": 5.4,
        "overhead_pct": 6.5,
    },
    "tech_hardware": {
        "camera_unit": "A-Cam",
        "codec_profile": "ProRes 4444 XQ",
        "bitrate_mbps": 760.0,
        "mag_capacity_gb": 1024.0,
        "offload_speed_mbps": 1800.0,
        "optical_filter": "Linear Polarizer",
        "default_t_stop": "T4.0",
        "default_iso": 400,
        "default_shutter_deg": 180.0,
        "default_setups_per_scene": 2,
        "takes_per_setup": 2,
        "call_time_hhmm": "08:00",
        "projected_wrap_hhmm": "18:30",
        "lunch_cadence_hours": 4.8,
        "overhead_pct": 5.5,
    },
    "architectural_sanctuary": {
        "camera_unit": "A-Cam",
        "codec_profile": "ProRes 4444 XQ",
        "bitrate_mbps": 680.0,
        "mag_capacity_gb": 1024.0,
        "offload_speed_mbps": 1600.0,
        "optical_filter": "Clear Flat",
        "default_t_stop": "T5.6",
        "default_iso": 800,
        "default_shutter_deg": 180.0,
        "default_setups_per_scene": 2,
        "takes_per_setup": 2,
        "call_time_hhmm": "07:00",
        "projected_wrap_hhmm": "18:00",
        "lunch_cadence_hours": 5.0,
        "overhead_pct": 6.0,
    },
}


def get_domain_script_supervisor_profile(
    domain_archetype: Union[MasterProductionBible, CommercialDomain, DomainArchetype, str] = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Script Supervisor camera codec, optical filter, bitrate, and DPR lunch cadence (PM-FEAT-045)."""
    resolved = _normalize_domain_key(
        domain_archetype if domain_archetype is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_SCRIPT_SUPERVISOR_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-046: Foley Cue Sheet, Surface Material Acoustics & M&E Stem Delivery
# ==============================================================================

_DOMAIN_FOLEY_ME_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "surface_material": "carbon_weave",
        "sync_class": "pneumatic_mechanical",
        "mic_rig": "Sanken CO-100K + Schoeps CMC641",
        "transient_attack_ms": 1.2,
        "boom_isolation_db": -74.0,
        "default_rt60_sec": 0.35,
        "target_me_lufs": -24.0,
        "sfx_lufs": -26.5,
        "mus_lufs": -29.0,
        "amb_lufs": -34.0,
        "sync_frame_tolerance_frames": 1,
    },
    "culinary_asmr": {
        "surface_material": "ceramic_counter",
        "sync_class": "micro_texture_asmr",
        "mic_rig": "Sennheiser MKH 8040 Stereo Pair + DPA 4060",
        "transient_attack_ms": 1.0,
        "boom_isolation_db": -76.0,
        "default_rt60_sec": 0.32,
        "target_me_lufs": -24.0,
        "sfx_lufs": -25.8,
        "mus_lufs": -31.0,
        "amb_lufs": -33.5,
        "sync_frame_tolerance_frames": 1,
    },
    "luxury_fashion": {
        "surface_material": "velvet_textile",
        "sync_class": "cloth_movement",
        "mic_rig": "Schoeps CMC641 + DPA 6060",
        "transient_attack_ms": 3.5,
        "boom_isolation_db": -74.0,
        "default_rt60_sec": 0.42,
        "target_me_lufs": -24.0,
        "sfx_lufs": -28.0,
        "mus_lufs": -26.8,
        "amb_lufs": -35.0,
        "sync_frame_tolerance_frames": 1,
    },
    "kinetic_action": {
        "surface_material": "wet_asphalt",
        "sync_class": "hard_sync_impact",
        "mic_rig": "Neumann KMR 81i + Sanken CO-100K",
        "transient_attack_ms": 0.8,
        "boom_isolation_db": -75.0,
        "default_rt60_sec": 0.38,
        "target_me_lufs": -24.0,
        "sfx_lufs": -25.5,
        "mus_lufs": -30.5,
        "amb_lufs": -34.0,
        "sync_frame_tolerance_frames": 1,
    },
    "tech_hardware": {
        "surface_material": "brushed_titanium",
        "sync_class": "pneumatic_mechanical",
        "mic_rig": "Schoeps MK41 + Earthworks QTC50",
        "transient_attack_ms": 0.7,
        "boom_isolation_db": -78.0,
        "default_rt60_sec": 0.28,
        "target_me_lufs": -24.0,
        "sfx_lufs": -26.2,
        "mus_lufs": -29.5,
        "amb_lufs": -36.0,
        "sync_frame_tolerance_frames": 1,
    },
    "architectural_sanctuary": {
        "surface_material": "oak_timber",
        "sync_class": "micro_texture_asmr",
        "mic_rig": "Schoeps CMC641 + Neumann KM184",
        "transient_attack_ms": 1.8,
        "boom_isolation_db": -74.0,
        "default_rt60_sec": 0.40,
        "target_me_lufs": -24.0,
        "sfx_lufs": -26.8,
        "mus_lufs": -29.2,
        "amb_lufs": -32.0,
        "sync_frame_tolerance_frames": 1,
    },
}


def get_domain_foley_me_profile(
    domain_archetype: Union[MasterProductionBible, CommercialDomain, DomainArchetype, str] = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Foley surface material, mic rig, M&E target LUFS, and isolation baseline (PM-FEAT-046)."""
    resolved = _normalize_domain_key(
        domain_archetype if domain_archetype is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_FOLEY_ME_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


def hydrate_script_supervisor_and_foley_me_specs(
    bible: MasterProductionBible,
    fps: float = 24.0,
    script_supervisor_profile: Optional[Dict[str, Any]] = None,
    foley_me_profile: Optional[Dict[str, Any]] = None,
) -> MasterProductionBible:
    """Compile and attach master and per-scene Script Supervisor (PM-FEAT-045) and Foley & M&E (PM-FEAT-046) specs."""
    arch = _normalize_domain_key(bible)
    resolved_ss = script_supervisor_profile or get_domain_script_supervisor_profile(arch)
    resolved_me = foley_me_profile or get_domain_foley_me_profile(arch)

    if not getattr(bible, "master_script_supervisor", None):
        try:
            from omni_director.tools.script_supervisor import compile_script_supervisor_manifest

            bible.master_script_supervisor = compile_script_supervisor_manifest(
                bible, domain_profile=resolved_ss
            )
        except ImportError:
            pass

    if not getattr(bible, "master_foley_me", None):
        try:
            from omni_director.tools.foley_me_delivery import compile_foley_me_manifest

            bible.master_foley_me = compile_foley_me_manifest(
                bible, domain_profile=resolved_me, fps=fps
            )
        except ImportError:
            pass

    master_ss = getattr(bible, "master_script_supervisor", None)
    master_me = getattr(bible, "master_foley_me", None)

    ss_list = list(getattr(master_ss, "scene_logs", None) or []) if master_ss is not None else []
    ss_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in ss_list}

    me_list = list(getattr(master_me, "scene_specs", None) or []) if master_me is not None else []
    me_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in me_list}

    for idx, scene in enumerate(getattr(bible, "scenes", None) or [], 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if not getattr(scene, "script_supervisor_spec", None) and master_ss is not None:
            matched_ss = ss_by_sc.get(sc_idx)
            if matched_ss is None and len(ss_list) >= idx:
                matched_ss = ss_list[idx - 1]
            if matched_ss is not None:
                scene.script_supervisor_spec = matched_ss.model_copy(deep=True)

        if not getattr(scene, "foley_me_spec", None) and master_me is not None:
            matched_me = me_by_sc.get(sc_idx)
            if matched_me is None and len(me_list) >= idx:
                matched_me = me_list[idx - 1]
            if matched_me is not None:
                scene.foley_me_spec = matched_me.model_copy(deep=True)

    return bible


# ==============================================================================
# PM-FEAT-047: Commercial Rights, Legal Disclaimer Supers & Music/Talent Clearance
# ==============================================================================

_DOMAIN_RIGHTS_CLAIMS_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "regulatory_body": "FTC / EPA / NHTSA",
        "regulatory_framework": "FTC / EPA / NHTSA Safety & EV Range Substantiation",
        "risk_tier": "high_regulated_substantiated",
        "claim_template": "Closed course. Professional driver. Prototype vehicle shown.",
        "tail_claim_template": "Closed course. Prototype.",
        "ev_range_footnote": "EPA-estimated EV range varies by trim, driving conditions, and ambient temperature.",
        "substantiation_doc_ref": "SUBST-AUTO-EPA-NHTSA-2026-01",
        "font_height_pct_frame": 3.0,
        "territories": ["global_digital", "north_america_broadcast", "eu_uk_clearcast"],
        "talent_role": "SAG-AFTRA Hero Precision Driver",
        "union_status": "SAG-AFTRA Commercial Principal Buyout",
        "talent_buyout_usd": 4800.0,
        "talent_term_months": 24,
        "expiry_date": "2028-12-31",
        "music_rights_type": "sync_and_master_licensed",
        "pro_society": "ASCAP",
        "sync_fee_usd": 3200.0,
        "master_fee_usd": 3200.0,
    },
    "culinary_asmr": {
        "regulatory_body": "FDA / ASA / FTC",
        "regulatory_framework": "FDA / ASA Food Advertising & Serving Substantiation",
        "risk_tier": "moderate_comparative",
        "claim_template": "Prepared with real food ingredients. Serving suggestion.",
        "tail_claim_template": "Real food. Suggestion.",
        "substantiation_doc_ref": "SUBST-CUL-FDA-ASA-2026-01",
        "font_height_pct_frame": 3.0,
        "territories": ["global_digital", "north_america_broadcast"],
        "talent_role": "Culinary Hand Model / Food Stylist",
        "union_status": "Non-Union / AI Composite Disclosure",
        "talent_buyout_usd": 1800.0,
        "talent_term_months": 18,
        "expiry_date": "2028-06-30",
        "music_rights_type": "original_commissioned_work_for_hire",
        "pro_society": "BMI",
        "sync_fee_usd": 1200.0,
        "master_fee_usd": 1200.0,
    },
    "luxury_fashion": {
        "regulatory_body": "EU Green Claims / FTC / ARPP",
        "regulatory_framework": "EU Green Claims & FTC Made-in-Origin Substantiation",
        "risk_tier": "moderate_comparative",
        "claim_template": "Verified atelier origin and responsible materials. Boutique availability varies.",
        "tail_claim_template": "Verified atelier origin.",
        "substantiation_doc_ref": "SUBST-LUX-EUGREEN-FTC-2026-01",
        "font_height_pct_frame": 2.9,
        "territories": ["global_digital", "cinema_theatrical", "eu_uk_clearcast"],
        "talent_role": "Principal Editorial Runway Model",
        "union_status": "SAG-AFTRA / EU AI Act Art. 50 Cleared",
        "talent_buyout_usd": 6800.0,
        "talent_term_months": 12,
        "expiry_date": "2027-12-31",
        "music_rights_type": "sync_and_master_licensed",
        "pro_society": "PRS / SACEM",
        "sync_fee_usd": 3600.0,
        "master_fee_usd": 3600.0,
    },
    "kinetic_action": {
        "regulatory_body": "FTC / Clearcast / SAG-AFTRA",
        "regulatory_framework": "FTC / Clearcast Stunt Safety & Athletic Apparel Substantiation",
        "risk_tier": "high_regulated_substantiated",
        "claim_template": "Controlled wire-rigged sequence. Professional athletes.",
        "tail_claim_template": "Supervised stunt athletes.",
        "substantiation_doc_ref": "SUBST-ACT-APPAREL-2026-01",
        "font_height_pct_frame": 3.2,
        "territories": ["global_digital", "north_america_broadcast", "apac_social_ott"],
        "talent_role": "Stunt Athlete / Wire-Rig Performer",
        "union_status": "SAG-AFTRA Commercial Stunt Scale",
        "talent_buyout_usd": 5200.0,
        "talent_term_months": 24,
        "expiry_date": "2028-12-31",
        "music_rights_type": "sync_and_master_licensed",
        "pro_society": "ASCAP",
        "sync_fee_usd": 2800.0,
        "master_fee_usd": 2800.0,
    },
    "tech_hardware": {
        "regulatory_body": "FTC / NAD / Clearcast",
        "regulatory_framework": "FTC / NAD Tech Benchmark & Launch Embargo",
        "risk_tier": "high_regulated_substantiated",
        "claim_template": "Screen images simulated. Battery life varies by configuration.",
        "tail_claim_template": "Screen images simulated.",
        "substantiation_doc_ref": "SUBST-TECH-LAB-BENCHMARK-2026-01",
        "embargo_lift_date": "2026-10-15",
        "font_height_pct_frame": 3.0,
        "territories": ["global_digital", "north_america_broadcast", "apac_social_ott"],
        "talent_role": "Studio Hardware Specialist Voiceover",
        "union_status": "Non-Union / AI Composite Disclosure",
        "talent_buyout_usd": 2200.0,
        "talent_term_months": 24,
        "expiry_date": "2028-12-31",
        "music_rights_type": "original_commissioned_work_for_hire",
        "pro_society": "BMI",
        "sync_fee_usd": 1800.0,
        "master_fee_usd": 1800.0,
    },
    "architectural_sanctuary": {
        "regulatory_body": "LEED / BREEAM / ASA",
        "regulatory_framework": "LEED / BREEAM Acoustic & Sustainability Substantiation",
        "risk_tier": "low_observational",
        "claim_template": "LEED and BREEAM certified sanctuary. Architectural staging shown.",
        "tail_claim_template": "LEED certified sanctuary.",
        "substantiation_doc_ref": "SUBST-ARCH-LEED-BREEAM-2026-01",
        "property_release_ref": "PROP-IP-ARCH-2026-01",
        "font_height_pct_frame": 3.0,
        "territories": ["global_digital", "eu_uk_clearcast"],
        "talent_role": "Architectural Property IP & Ambient Resident",
        "union_status": "Architectural Property Release / Non-Union",
        "talent_buyout_usd": 1600.0,
        "talent_term_months": 24,
        "expiry_date": "2028-12-31",
        "music_rights_type": "royalty_free_production_library",
        "pro_society": "ASCAP",
        "sync_fee_usd": 950.0,
        "master_fee_usd": 950.0,
    },
}


def get_domain_rights_claims_profile(
    domain_or_bible: Union[MasterProductionBible, CommercialDomain, DomainArchetype, str] = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Commercial Rights, Legal Disclaimer Supers, and Music/Talent Clearance profile (PM-FEAT-047)."""
    resolved = _normalize_domain_key(
        domain_or_bible if domain_or_bible is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_RIGHTS_CLAIMS_CALIBRATIONS[resolved])
    out["territories"] = list(out["territories"])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-048: Set Power Load, DMX512 Patching & Carbon Sustainability Telemetry
# ==============================================================================

_DOMAIN_POWER_DMX_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "voltage_system": "v208_three_phase_wye",
        "power_source": "hvo100_renewable_diesel_gen",
        "dmx_protocol": "sacn_e1_31",
        "feeder_amps": 200.0,
        "shoot_hours_per_scene": 2.5,
        "default_moco_watts": 1800.0,
        "target_certification_tier": "ema_gold_seal",
        "distribution_note": "208V 3-phase wye HVO100 plant with 150A/200A feeder headroom and sACN E1.31.",
    },
    "culinary_asmr": {
        "voltage_system": "v120_single_phase",
        "power_source": "bess_lithium_battery",
        "dmx_protocol": "dmx512_a_5pin",
        "feeder_amps": 200.0,
        "shoot_hours_per_scene": 2.0,
        "default_moco_watts": 1200.0,
        "acoustic_floor_dba": 0.0,
        "target_certification_tier": "ema_gold_seal",
        "distribution_note": "Silent 0 dBA BESS battery, 120V single-phase, low-draw CRI 98 tubes, DMX512-A 5-pin.",
    },
    "luxury_fashion": {
        "voltage_system": "v400_eu_three_phase",
        "power_source": "studio_grid_clean",
        "dmx_protocol": "artnet_4",
        "feeder_amps": 100.0,
        "shoot_hours_per_scene": 2.2,
        "default_moco_watts": 1350.0,
        "target_certification_tier": "albert_3_star",
        "distribution_note": "400V EU 3-phase clean studio grid with Art-Net 4 and Albert 3-Star sustainability target.",
    },
    "kinetic_action": {
        "voltage_system": "v208_three_phase_wye",
        "power_source": "hvo100_renewable_diesel_gen",
        "dmx_protocol": "crmx_wireless",
        "feeder_amps": 150.0,
        "shoot_hours_per_scene": 2.5,
        "default_moco_watts": 1650.0,
        "target_certification_tier": "ema_gold_seal",
        "distribution_note": "208V 3-phase HVO100 mobile tow-plant with CRMX wireless DMX.",
    },
    "tech_hardware": {
        "voltage_system": "v208_three_phase_wye",
        "power_source": "studio_grid_clean",
        "dmx_protocol": "sacn_e1_31",
        "feeder_amps": 100.0,
        "shoot_hours_per_scene": 2.0,
        "default_moco_watts": 1400.0,
        "target_certification_tier": "ema_gold_seal",
        "distribution_note": "208V 3-phase flicker-free conditioned studio grid, sACN E1.31, EMA Gold Seal target.",
    },
    "architectural_sanctuary": {
        "voltage_system": "v230_240_eu_single",
        "power_source": "bess_lithium_battery",
        "dmx_protocol": "crmx_wireless",
        "feeder_amps": 100.0,
        "shoot_hours_per_scene": 2.5,
        "default_moco_watts": 1200.0,
        "target_certification_tier": "ema_gold_seal",
        "distribution_note": "230/240V EU single-phase solar-assisted BESS battery cart with CRMX wireless DMX.",
    },
}


def get_domain_power_dmx_profile(
    domain_or_bible: Union[MasterProductionBible, CommercialDomain, DomainArchetype, str] = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Set Power Load, DMX512 protocol, and Carbon Sustainability profile (PM-FEAT-048)."""
    resolved = _normalize_domain_key(
        domain_or_bible if domain_or_bible is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_POWER_DMX_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


def hydrate_rights_claims_specs(
    bible: MasterProductionBible,
    rights_claims_profile: Optional[Dict[str, Any]] = None,
) -> MasterProductionBible:
    """Compile and attach master and per-scene Commercial Rights & Legal Supers specs (PM-FEAT-047)."""
    arch = _normalize_domain_key(bible)
    resolved_rc = rights_claims_profile or get_domain_rights_claims_profile(arch)

    if not getattr(bible, "master_rights_claims", None):
        try:
            from omni_director.tools.rights_claims_clearance import (
                compile_rights_claims_manifest,
                evaluate_disclaimer_readability,
                format_rights_claims_token,
            )
            from omni_director.schemas import ClearanceApprovalStatusEnum

            manifest = compile_rights_claims_manifest(bible, domain_profile=resolved_rc)
            # Fit short tail scenes with endcards (e.g. 5s scene - 2.8s endcard = 2.2s window) to <= 3-word Clearcast super
            gfx = getattr(bible, "master_motion_graphics", None)
            endcard = getattr(gfx, "endcard", None) if gfx is not None else None
            endcard_tail_idx = int(getattr(endcard, "reserved_tail_scene_index", 0) or 0) if endcard else 0
            endcard_dur_sec = float(getattr(endcard, "duration_sec", 0.0) or 0.0) if endcard else 0.0
            scenes = list(getattr(bible, "scenes", None) or [])
            total_scenes = max(1, len(scenes))
            total_runtime = float(getattr(bible, "total_runtime_seconds", 32) or 32)
            tail_claim = str(resolved_rc.get("tail_claim_template") or "See full terms.")
            for idx, sc_c in enumerate(list(getattr(manifest, "scene_clearances", None) or []), 1):
                sc_idx = int(getattr(sc_c, "scene_index", idx) or idx)
                sc_obj = scenes[idx - 1] if idx - 1 < len(scenes) else None
                ts = str(getattr(sc_obj, "timestamp_range", "") or "")
                mmss = re.findall(r"(\d{1,2}):(\d{2})", ts)
                if len(mmss) >= 2:
                    t0 = int(mmss[0][0]) * 60 + int(mmss[0][1])
                    t1 = int(mmss[1][0]) * 60 + int(mmss[1][1])
                    sc_dur = max(2.0, round(float(t1 - t0), 2)) if t1 > t0 else max(2.0, round(total_runtime / total_scenes, 2))
                else:
                    nums = [float(m.group(1)) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*s\b", ts, re.IGNORECASE)]
                    sc_dur = (
                        max(2.0, round(nums[1] - nums[0], 2))
                        if len(nums) >= 2 and nums[1] > nums[0]
                        else max(2.0, round(total_runtime / total_scenes, 2))
                    )
                is_tail = endcard is not None and (endcard_tail_idx == sc_idx or idx == len(scenes))
                avail_w = max(2.0, round(sc_dur - endcard_dur_sec, 2)) if (is_tail and sc_dur > endcard_dur_sec) else sc_dur
                needs_tail_fit = any(
                    float(getattr(d, "required_min_hold_sec", 2.0) or 2.0) > avail_w + 0.01
                    or float(getattr(d, "allocated_hold_sec", 2.0) or 2.0) > avail_w + 0.01
                    for d in list(getattr(sc_c, "disclaimers", None) or [])
                )
                if needs_tail_fit and sc_c.disclaimers:
                    fitted = []
                    for d in sc_c.disclaimers:
                        d_copy = d.model_copy(deep=True)
                        d_copy.claim_text = tail_claim
                        fitted.append(
                            evaluate_disclaimer_readability(
                                d_copy,
                                allocated_hold_sec=round(max(2.0, min(avail_w, 2.2)), 2),
                            )
                        )
                    sc_c.disclaimers = fitted
                    sc_c.hold_time_deficit_sec = round(
                        sum(max(0.0, d.required_min_hold_sec - d.allocated_hold_sec) for d in fitted),
                        2,
                    )
                    if sc_c.hold_time_deficit_sec <= 0.0 and all(d.readability_passed for d in fitted):
                        sc_c.clearance_status = ClearanceApprovalStatusEnum.CLEARED
                    sc_c.rights_token = format_rights_claims_token(sc_c)
            manifest.total_claims_count = sum(len(c.disclaimers) for c in manifest.scene_clearances)
            manifest.readable_supers_count = sum(
                1 for c in manifest.scene_clearances for d in c.disclaimers if d.readability_passed
            )
            manifest.blocked_scenes_count = sum(
                1
                for c in manifest.scene_clearances
                if c.clearance_status == ClearanceApprovalStatusEnum.BLOCKED_INSUFFICIENT_HOLD
            )
            manifest.compliance_token = (
                f"[RIGHTS_CLAIMS_MASTER: claims={manifest.total_claims_count} | "
                f"readable={manifest.readable_supers_count}/{manifest.total_claims_count} | "
                f"blocked={manifest.blocked_scenes_count} | "
                f"buyout=${manifest.total_talent_buyout_usd + manifest.total_music_licensing_usd:.0f} | "
                f"exp={manifest.earliest_expiry_date}]"
            )
            bible.master_rights_claims = manifest
        except ImportError:
            pass

    master_rc = getattr(bible, "master_rights_claims", None)
    rc_list = list(getattr(master_rc, "scene_clearances", None) or []) if master_rc is not None else []
    rc_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in rc_list}

    for idx, scene in enumerate(getattr(bible, "scenes", None) or [], 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if not getattr(scene, "rights_claims_spec", None) and master_rc is not None:
            matched_rc = rc_by_sc.get(sc_idx)
            if matched_rc is None and len(rc_list) >= idx:
                matched_rc = rc_list[idx - 1]
            if matched_rc is not None:
                scene.rights_claims_spec = matched_rc.model_copy(deep=True)

    return bible


def hydrate_power_dmx_specs(
    bible: MasterProductionBible,
    power_dmx_profile: Optional[Dict[str, Any]] = None,
) -> MasterProductionBible:
    """Compile and attach master and per-scene Set Power Load, DMX512 & Sustainability specs (PM-FEAT-048)."""
    arch = _normalize_domain_key(bible)
    resolved_pd = power_dmx_profile or get_domain_power_dmx_profile(arch)

    if not getattr(bible, "master_power_dmx", None):
        try:
            from omni_director.tools.power_dmx_sustainability import compile_power_dmx_manifest

            bible.master_power_dmx = compile_power_dmx_manifest(
                bible, domain_profile=resolved_pd
            )
        except ImportError:
            pass

    master_pd = getattr(bible, "master_power_dmx", None)
    pd_list = list(getattr(master_pd, "scene_specs", None) or []) if master_pd is not None else []
    pd_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in pd_list}

    for idx, scene in enumerate(getattr(bible, "scenes", None) or [], 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if not getattr(scene, "power_dmx_spec", None) and master_pd is not None:
            matched_pd = pd_by_sc.get(sc_idx)
            if matched_pd is None and len(pd_list) >= idx:
                matched_pd = pd_list[idx - 1]
            if matched_pd is not None:
                scene.power_dmx_spec = matched_pd.model_copy(deep=True)

    return bible


def hydrate_rights_claims_and_power_dmx_specs(
    bible: MasterProductionBible,
    rights_claims_profile: Optional[Dict[str, Any]] = None,
    power_dmx_profile: Optional[Dict[str, Any]] = None,
) -> MasterProductionBible:
    """Compile and attach master and per-scene Rights & Claims (PM-FEAT-047) and Power & DMX Sustainability (PM-FEAT-048) specs."""
    hydrate_rights_claims_specs(bible, rights_claims_profile=rights_claims_profile)
    hydrate_power_dmx_specs(bible, power_dmx_profile=power_dmx_profile)
    return bible


# ==============================================================================
# PM-FEAT-049: VFX Shot Turnover, Handle-Pull ALE & ShotGrid Vendor Bid
# ==============================================================================

_DOMAIN_VFX_TURNOVER_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "default_handles_frames": 12,
        "primary_complexity_tier": VfxComplexityTierEnum.CG_ASSET_INTEGRATION,
        "secondary_complexity_tier": VfxComplexityTierEnum.PAINT_RIG_REMOVAL,
        "complexity_tier": VfxComplexityTierEnum.CG_ASSET_INTEGRATION,
        "blended_day_rate_usd": 1550.0,
        "base_mandays_per_shot": 1.4,
        "base_mandays": 1.4,
        "requires_hdri_dome": True,
        "requires_macbeth_chart": True,
        "requires_cleanplate": True,
        "requires_lidar_scan": True,
        "requires_matchmove_chan": True,
        "vendor_department": "3D / Matchmove & Compositing",
        "delivery_milestone": "FINAL_EXR",
        "task_summary": "Vehicle rig paint-out, specular reflection cleanup, and LiDAR ground-plane integration",
    },
    "culinary_asmr": {
        "default_handles_frames": 8,
        "primary_complexity_tier": VfxComplexityTierEnum.PAINT_RIG_REMOVAL,
        "secondary_complexity_tier": VfxComplexityTierEnum.COMP_CLEANUP,
        "complexity_tier": VfxComplexityTierEnum.PAINT_RIG_REMOVAL,
        "blended_day_rate_usd": 950.0,
        "base_mandays_per_shot": 0.8,
        "base_mandays": 0.8,
        "requires_hdri_dome": False,
        "requires_macbeth_chart": True,
        "requires_cleanplate": True,
        "requires_lidar_scan": False,
        "requires_matchmove_chan": False,
        "vendor_department": "2D Paint & Tabletop Prep",
        "delivery_milestone": "FINAL_EXR",
        "task_summary": "Motion-rig mount removal, macro condensation enhancement, and dust/blemish paint-out",
    },
    "luxury_fashion": {
        "default_handles_frames": 10,
        "primary_complexity_tier": VfxComplexityTierEnum.COMP_CLEANUP,
        "secondary_complexity_tier": VfxComplexityTierEnum.PAINT_RIG_REMOVAL,
        "complexity_tier": VfxComplexityTierEnum.COMP_CLEANUP,
        "blended_day_rate_usd": 1250.0,
        "base_mandays_per_shot": 1.2,
        "base_mandays": 1.2,
        "requires_hdri_dome": True,
        "requires_macbeth_chart": True,
        "requires_cleanplate": True,
        "requires_lidar_scan": False,
        "requires_matchmove_chan": True,
        "vendor_department": "Beauty & Lookdev Compositing",
        "delivery_milestone": "FINAL_EXR",
        "task_summary": "Set seam cleanup, specular fabric lookdev balance, and subtle atmospheric depth pass",
    },
    "kinetic_action": {
        "default_handles_frames": 12,
        "primary_complexity_tier": VfxComplexityTierEnum.FX_SIM_HERO,
        "secondary_complexity_tier": VfxComplexityTierEnum.CG_ASSET_INTEGRATION,
        "complexity_tier": VfxComplexityTierEnum.FX_SIM_HERO,
        "blended_day_rate_usd": 1650.0,
        "base_mandays_per_shot": 1.35,
        "base_mandays": 1.35,
        "requires_hdri_dome": True,
        "requires_macbeth_chart": True,
        "requires_cleanplate": True,
        "requires_lidar_scan": True,
        "requires_matchmove_chan": True,
        "vendor_department": "FX Simulation & Compositing",
        "delivery_milestone": "FINAL_EXR",
        "task_summary": "Wire/harness removal, dynamic debris/particulate sim enhancement, and deep Z-comp",
    },
    "tech_hardware": {
        "default_handles_frames": 10,
        "primary_complexity_tier": VfxComplexityTierEnum.SCREEN_INSERT_2D,
        "secondary_complexity_tier": VfxComplexityTierEnum.COMP_CLEANUP,
        "complexity_tier": VfxComplexityTierEnum.SCREEN_INSERT_2D,
        "blended_day_rate_usd": 1350.0,
        "base_mandays_per_shot": 1.15,
        "base_mandays": 1.15,
        "requires_hdri_dome": True,
        "requires_macbeth_chart": True,
        "requires_cleanplate": True,
        "requires_lidar_scan": False,
        "requires_matchmove_chan": True,
        "vendor_department": "2D Screen Comp & Tracking",
        "delivery_milestone": "FINAL_EXR",
        "task_summary": "Planar UI screen replacement, anodized chassis specular match, and micro-scratch paint",
    },
    "architectural_sanctuary": {
        "default_handles_frames": 8,
        "primary_complexity_tier": VfxComplexityTierEnum.COMP_CLEANUP,
        "secondary_complexity_tier": VfxComplexityTierEnum.PAINT_RIG_REMOVAL,
        "complexity_tier": VfxComplexityTierEnum.COMP_CLEANUP,
        "blended_day_rate_usd": 1050.0,
        "base_mandays_per_shot": 0.95,
        "base_mandays": 0.95,
        "requires_hdri_dome": True,
        "requires_macbeth_chart": True,
        "requires_cleanplate": True,
        "requires_lidar_scan": False,
        "requires_matchmove_chan": False,
        "vendor_department": "Environment Prep & Compositing",
        "delivery_milestone": "FINAL_EXR",
        "task_summary": "Fixture reflection cleanup, exterior window sky replacement, and atmospheric light-shaft balance",
    },
}


def get_domain_vfx_turnover_profile(
    bible_or_domain: Any = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated VFX Shot Turnover, Handle-Pull & Vendor Bid profile across the 6 archetypes (PM-FEAT-049)."""
    resolved = _normalize_domain_key(
        bible_or_domain if bible_or_domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_VFX_TURNOVER_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-050: Production Insurance COI, Guild Fringe & Wrap Cost Variance
# ==============================================================================

_DOMAIN_INSURANCE_WRAP_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "gl_limit_usd": 5_000_000.0,
        "gl_premium_usd": 2150.0,
        "equip_limit_usd": 2_000_000.0,
        "equip_premium_usd": 1350.0,
        "eo_limit_usd": 3_000_000.0,
        "eo_premium_usd": 1250.0,
        "require_drone_uav": True,
        "include_drone_uav": True,
        "require_stunt_pyro": True,
        "include_stunt_pyro": True,
        "require_eo": True,
        "primary_union": GuildSignatoryUnionEnum.IATSE_AICP,
        "secondary_unions": [
            GuildSignatoryUnionEnum.DGA_COMMERCIAL,
            GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL,
        ],
        "include_dga": True,
        "include_sag": True,
        "include_iatse": True,
        "fringe_rate_pct": 26.5,
        "base_prod_drift_pct": -1.2,
        "contingency_buffer_pct": 10.0,
        "additional_insured_entity": "Automotive OEM Brand, Proving Ground Authority & Agency of Record",
    },
    "culinary_asmr": {
        "gl_limit_usd": 2_000_000.0,
        "gl_premium_usd": 1250.0,
        "equip_limit_usd": 1_000_000.0,
        "equip_premium_usd": 850.0,
        "eo_limit_usd": 2_000_000.0,
        "eo_premium_usd": 950.0,
        "require_drone_uav": False,
        "include_drone_uav": False,
        "require_stunt_pyro": False,
        "include_stunt_pyro": False,
        "require_eo": True,
        "primary_union": GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL,
        "secondary_unions": [],
        "include_dga": False,
        "include_sag": False,
        "include_iatse": False,
        "fringe_rate_pct": 10.5,
        "base_prod_drift_pct": -1.8,
        "contingency_buffer_pct": 10.0,
        "additional_insured_entity": "Culinary Tabletop Stage Host & Brand Client",
    },
    "luxury_fashion": {
        "gl_limit_usd": 5_000_000.0,
        "gl_premium_usd": 1850.0,
        "equip_limit_usd": 1_500_000.0,
        "equip_premium_usd": 1150.0,
        "eo_limit_usd": 3_000_000.0,
        "eo_premium_usd": 1200.0,
        "require_drone_uav": False,
        "include_drone_uav": False,
        "require_stunt_pyro": False,
        "include_stunt_pyro": False,
        "require_eo": True,
        "primary_union": GuildSignatoryUnionEnum.IATSE_AICP,
        "secondary_unions": [
            GuildSignatoryUnionEnum.DGA_COMMERCIAL,
            GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL,
        ],
        "include_dga": True,
        "include_sag": True,
        "include_iatse": True,
        "fringe_rate_pct": 25.5,
        "base_prod_drift_pct": -0.8,
        "contingency_buffer_pct": 10.0,
        "additional_insured_entity": "Maison Fashion House, Soundstage Studio & Agency of Record",
    },
    "kinetic_action": {
        "gl_limit_usd": 5_000_000.0,
        "gl_premium_usd": 2250.0,
        "equip_limit_usd": 2_000_000.0,
        "equip_premium_usd": 1400.0,
        "eo_limit_usd": 3_000_000.0,
        "eo_premium_usd": 1250.0,
        "require_drone_uav": True,
        "include_drone_uav": True,
        "require_stunt_pyro": True,
        "include_stunt_pyro": True,
        "require_eo": True,
        "primary_union": GuildSignatoryUnionEnum.IATSE_AICP,
        "secondary_unions": [
            GuildSignatoryUnionEnum.DGA_COMMERCIAL,
            GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL,
        ],
        "include_dga": True,
        "include_sag": True,
        "include_iatse": True,
        "fringe_rate_pct": 26.5,
        "base_prod_drift_pct": -0.5,
        "contingency_buffer_pct": 12.5,
        "additional_insured_entity": "Athletic Brand, Municipal Film Office & Stunt Rigging Authority",
    },
    "tech_hardware": {
        "gl_limit_usd": 3_000_000.0,
        "gl_premium_usd": 1550.0,
        "equip_limit_usd": 1_500_000.0,
        "equip_premium_usd": 1050.0,
        "eo_limit_usd": 3_000_000.0,
        "eo_premium_usd": 1150.0,
        "require_drone_uav": False,
        "include_drone_uav": False,
        "require_stunt_pyro": False,
        "include_stunt_pyro": False,
        "require_eo": True,
        "primary_union": GuildSignatoryUnionEnum.IATSE_AICP,
        "secondary_unions": [GuildSignatoryUnionEnum.DGA_COMMERCIAL],
        "include_dga": True,
        "include_sag": False,
        "include_iatse": True,
        "fringe_rate_pct": 24.5,
        "base_prod_drift_pct": -1.5,
        "contingency_buffer_pct": 10.0,
        "additional_insured_entity": "Hardware OEM Brand, Cleanroom Stage & Agency of Record",
    },
    "architectural_sanctuary": {
        "gl_limit_usd": 3_000_000.0,
        "gl_premium_usd": 1450.0,
        "equip_limit_usd": 1_250_000.0,
        "equip_premium_usd": 920.0,
        "eo_limit_usd": 2_000_000.0,
        "eo_premium_usd": 1000.0,
        "require_drone_uav": False,
        "include_drone_uav": False,
        "require_stunt_pyro": False,
        "include_stunt_pyro": False,
        "require_eo": True,
        "primary_union": GuildSignatoryUnionEnum.IATSE_AICP,
        "secondary_unions": [],
        "include_dga": False,
        "include_sag": False,
        "include_iatse": True,
        "fringe_rate_pct": 23.5,
        "base_prod_drift_pct": -1.4,
        "contingency_buffer_pct": 10.0,
        "additional_insured_entity": "Architectural Property Owner, Studio Stage & Brand Client",
    },
}


def get_domain_insurance_wrap_profile(
    bible_or_domain: Any = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Production Insurance COI, Guild Fringe & Wrap Variance profile across the 6 archetypes (PM-FEAT-050)."""
    resolved = _normalize_domain_key(
        bible_or_domain if bible_or_domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_INSURANCE_WRAP_CALIBRATIONS[resolved])
    out["secondary_unions"] = list(out["secondary_unions"])
    out["domain_archetype"] = resolved
    return out


def hydrate_vfx_turnover_and_insurance_wrap_specs(
    bible: MasterProductionBible,
    vfx_turnover_profile: Optional[Dict[str, Any]] = None,
    insurance_wrap_profile: Optional[Dict[str, Any]] = None,
    fps: float = 24.0,
) -> MasterProductionBible:
    """Compile and attach master and per-scene VFX Turnover (PM-FEAT-049) and Insurance Wrap (PM-FEAT-050) specs."""
    arch = _normalize_domain_key(bible)
    resolved_vfx = vfx_turnover_profile or get_domain_vfx_turnover_profile(arch)
    resolved_iw = insurance_wrap_profile or get_domain_insurance_wrap_profile(arch)

    existing_vfx = getattr(bible, "master_vfx_turnover", None)
    if existing_vfx is None or not getattr(existing_vfx, "shot_specs", None):
        try:
            from omni_director.tools.vfx_turnover import synthesize_vfx_turnover_manifest

            bible.master_vfx_turnover = synthesize_vfx_turnover_manifest(
                bible,
                fps=fps,
                domain_profile=resolved_vfx,
            )
        except ImportError:
            pass

    master_vfx = getattr(bible, "master_vfx_turnover", None)
    shot_list = list(getattr(master_vfx, "shot_specs", None) or []) if master_vfx is not None else []
    shots_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in shot_list}

    scenes = list(getattr(bible, "scenes", None) or [])
    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if not getattr(scene, "vfx_turnover_spec", None) and master_vfx is not None:
            matched_shot = shots_by_sc.get(sc_idx)
            if matched_shot is None and len(shot_list) >= idx:
                matched_shot = shot_list[idx - 1]
            if matched_shot is not None:
                scene.vfx_turnover_spec = matched_shot.model_copy(deep=True)

    existing_iw = getattr(bible, "master_insurance_wrap", None)
    if existing_iw is None or not (
        getattr(existing_iw, "variance_lines", None) or getattr(existing_iw, "coi_policies", None)
    ):
        try:
            from omni_director.tools.insurance_wrap_actuals import synthesize_insurance_wrap_manifest

            bible.master_insurance_wrap = synthesize_insurance_wrap_manifest(
                bible,
                domain_profile=resolved_iw,
            )
        except ImportError:
            pass

    master_iw = getattr(bible, "master_insurance_wrap", None)
    if master_iw is not None and scenes:
        total_actual = float(getattr(master_iw, "total_actual_committed_usd", 0.0) or 0.0)
        variance_lines = list(getattr(master_iw, "variance_lines", None) or [])
        vfx_line_actual = next(
            (
                float(getattr(ln, "actual_committed_usd", 0.0) or 0.0)
                for ln in variance_lines
                if getattr(ln, "category", "") == "VFX_VENDOR_TURNOVER"
            ),
            0.0,
        )
        non_vfx_share = max(0.0, total_actual - vfx_line_actual) / len(scenes)
        shot_costs = [
            float(getattr(getattr(sc, "vfx_turnover_spec", None), "estimated_shot_cost_usd", 0.0) or 0.0)
            for sc in scenes
        ]
        shot_costs_sum = sum(shot_costs)
        for idx, scene in enumerate(scenes):
            if getattr(scene, "scene_wrap_exposure_usd", None) is None:
                if shot_costs_sum > 0.0:
                    vfx_share = vfx_line_actual * (shot_costs[idx] / shot_costs_sum)
                else:
                    vfx_share = vfx_line_actual / len(scenes)
                scene.scene_wrap_exposure_usd = round(max(0.0, non_vfx_share + vfx_share), 2)

    return bible


# ==============================================================================
# PM-FEAT-051: Broadcast Ad-ID, FFOA Timecode Conform & Multi-Channel Mezzanine Trafficking
# ==============================================================================

_DOMAIN_EDITORIAL_CONFORM_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "ad_id_prefix": "AUTO",
        "default_handles_frames": 12,
        "clearcast_arpp_required": True,
        "broadcast_lufs": -24.0,
        "destinations": [
            TrafficDestinationEnum.LINEAR_BROADCAST,
            TrafficDestinationEnum.CTV_STREAMING,
            TrafficDestinationEnum.YOUTUBE_INSTREAM,
            TrafficDestinationEnum.SOCIAL_VERTICAL_9X16,
            TrafficDestinationEnum.THEATRICAL_PRESHOW,
        ],
        "rationale": "Full Tier-1 broadcast, CTV VAST 4.2, social 9:16, and theatrical DCP mezzanine trafficking with 12f VFX handles.",
    },
    "culinary_asmr": {
        "ad_id_prefix": "CULN",
        "default_handles_frames": 8,
        "clearcast_arpp_required": True,
        "broadcast_lufs": -24.0,
        "destinations": [
            TrafficDestinationEnum.LINEAR_BROADCAST,
            TrafficDestinationEnum.CTV_STREAMING,
            TrafficDestinationEnum.YOUTUBE_INSTREAM,
            TrafficDestinationEnum.SOCIAL_VERTICAL_9X16,
        ],
        "rationale": "Tabletop CTV, linear, YouTube InStream, and social 9:16 mezzanine delivery with ATSC A/85 loudness lock.",
    },
    "luxury_fashion": {
        "ad_id_prefix": "LUXF",
        "default_handles_frames": 10,
        "clearcast_arpp_required": True,
        "broadcast_lufs": -24.0,
        "destinations": [
            TrafficDestinationEnum.LINEAR_BROADCAST,
            TrafficDestinationEnum.CTV_STREAMING,
            TrafficDestinationEnum.YOUTUBE_INSTREAM,
            TrafficDestinationEnum.SOCIAL_VERTICAL_9X16,
            TrafficDestinationEnum.THEATRICAL_PRESHOW,
        ],
        "rationale": "Global maison luxury campaign across 9:16 vertical flagship social, CTV, linear, and cinema pre-show.",
    },
    "kinetic_action": {
        "ad_id_prefix": "KINA",
        "default_handles_frames": 12,
        "clearcast_arpp_required": True,
        "broadcast_lufs": -24.0,
        "destinations": [
            TrafficDestinationEnum.LINEAR_BROADCAST,
            TrafficDestinationEnum.CTV_STREAMING,
            TrafficDestinationEnum.YOUTUBE_INSTREAM,
            TrafficDestinationEnum.SOCIAL_VERTICAL_9X16,
            TrafficDestinationEnum.THEATRICAL_PRESHOW,
        ],
        "rationale": "High-impact sports/stunt broadcast and CTV mezzanine with 12f VFX handle parity and SCTE-35 splice lock.",
    },
    "tech_hardware": {
        "ad_id_prefix": "TECH",
        "default_handles_frames": 10,
        "clearcast_arpp_required": True,
        "broadcast_lufs": -24.0,
        "destinations": [
            TrafficDestinationEnum.LINEAR_BROADCAST,
            TrafficDestinationEnum.CTV_STREAMING,
            TrafficDestinationEnum.YOUTUBE_INSTREAM,
            TrafficDestinationEnum.SOCIAL_VERTICAL_9X16,
        ],
        "rationale": "Global product keynote CTV, YouTube InStream, linear, and vertical mezzanine package with 10f VFX handles.",
    },
    "architectural_sanctuary": {
        "ad_id_prefix": "ARCH",
        "default_handles_frames": 8,
        "clearcast_arpp_required": True,
        "broadcast_lufs": -24.0,
        "destinations": [
            TrafficDestinationEnum.LINEAR_BROADCAST,
            TrafficDestinationEnum.CTV_STREAMING,
            TrafficDestinationEnum.YOUTUBE_INSTREAM,
            TrafficDestinationEnum.SOCIAL_VERTICAL_9X16,
        ],
        "rationale": "Architectural home & design spot calibrated for Clearcast/ARPP linear, CTV VAST 4.2, and 9:16 social cutdowns.",
    },
}


def get_domain_editorial_conform_profile(
    domain_or_bible: Any = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Broadcast Ad-ID, FFOA Conform & Multi-Channel Mezzanine profile across the 6 archetypes (PM-FEAT-051)."""
    resolved = _normalize_domain_key(
        domain_or_bible if domain_or_bible is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_EDITORIAL_CONFORM_CALIBRATIONS[resolved])
    out["destinations"] = list(out["destinations"])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-052: Brand Safety Guardrails, Delta-E Color Lock & Client Revision Patch Engine
# ==============================================================================

_DOMAIN_BRAND_GUARDRAIL_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "primary_brand_hex": "#00F0FF",
        "max_delta_e": 3.0,
        "min_hero_sec": 2.0,
        "min_endcard_hold_sec": 1.5,
        "forbidden_terms": [
            "unbreakable",
            "reckless",
            "illegal street race",
            "zero braking distance",
            "crash-proof",
        ],
        "regulatory_terms": [
            "guaranteed cure",
            "miracle results",
            "self-driving without supervision",
        ],
        "rationale": "Prohibits unsafe driving claims and enforces strict OEM trim Delta-E <= 3.0.",
    },
    "culinary_asmr": {
        "primary_brand_hex": "#D97706",
        "max_delta_e": 3.5,
        "min_hero_sec": 2.0,
        "min_endcard_hold_sec": 1.5,
        "forbidden_terms": [
            "unbreakable",
            "guaranteed miracle",
            "100% cure",
            "zero calories guaranteed",
            "clearance sale",
        ],
        "regulatory_terms": [
            "guaranteed cure",
            "miracle results",
            "scientifically proven to cure",
            "zero side effects",
        ],
        "rationale": "Protects food/beverage health claim compliance and warm appetite color accuracy.",
    },
    "luxury_fashion": {
        "primary_brand_hex": "#FF0055",
        "max_delta_e": 2.5,
        "min_hero_sec": 2.0,
        "min_endcard_hold_sec": 1.5,
        "forbidden_terms": [
            "clearance sale",
            "discount bin",
            "cheap knockoff",
            "unbreakable",
            "guaranteed miracle",
        ],
        "regulatory_terms": [
            "guaranteed cure",
            "miracle results",
            "scientifically proven to cure",
            "zero side effects",
        ],
        "rationale": "Enforces tight maison Delta-E <= 2.5 lipstick/garment fidelity and prestige copy guardrails.",
    },
    "kinetic_action": {
        "primary_brand_hex": "#38BDF8",
        "max_delta_e": 3.5,
        "min_hero_sec": 1.5,
        "min_endcard_hold_sec": 1.5,
        "forbidden_terms": [
            "unbreakable",
            "reckless",
            "illegal street race",
            "zero injury risk",
            "clearance sale",
        ],
        "regulatory_terms": [
            "guaranteed cure",
            "miracle results",
            "zero side effects",
        ],
        "rationale": "Guards athletic stunt safety claims while allowing rapid kinetic cuts (>= 1.5s hero beat).",
    },
    "tech_hardware": {
        "primary_brand_hex": "#6366F1",
        "max_delta_e": 2.5,
        "min_hero_sec": 2.0,
        "min_endcard_hold_sec": 1.5,
        "forbidden_terms": [
            "unbreakable",
            "zero latency everywhere",
            "infinite battery",
            "clearance sale",
            "guaranteed miracle",
        ],
        "regulatory_terms": [
            "guaranteed cure",
            "miracle results",
            "scientifically proven to cure",
        ],
        "rationale": "Enforces hardware industrial finish Delta-E <= 2.5 and prohibits unsubstantiated benchmark superlatives.",
    },
    "architectural_sanctuary": {
        "primary_brand_hex": "#1E293B",
        "max_delta_e": 3.5,
        "min_hero_sec": 2.0,
        "min_endcard_hold_sec": 1.5,
        "forbidden_terms": [
            "unbreakable",
            "clearance sale",
            "guaranteed miracle",
            "100% cure",
            "zero-risk returns",
        ],
        "regulatory_terms": [
            "guaranteed cure",
            "miracle results",
            "scientifically proven to cure",
            "zero side effects",
        ],
        "rationale": "Preserves serene brand voice, architectural finish Delta-E <= 3.5, and clean end-card hold.",
    },
}


def get_domain_brand_guardrail_profile(
    domain_or_bible: Any = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Brand Safety Guardrail & Delta-E profile across the 6 archetypes (PM-FEAT-052)."""
    resolved = _normalize_domain_key(
        domain_or_bible if domain_or_bible is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_BRAND_GUARDRAIL_CALIBRATIONS[resolved])
    out["forbidden_terms"] = list(out["forbidden_terms"])
    out["regulatory_terms"] = list(out["regulatory_terms"])
    if isinstance(domain_or_bible, MasterProductionBible):
        for sw in list(getattr(domain_or_bible, "color_palette", None) or []):
            s_clean = str(sw or "").strip()
            if re.fullmatch(r"#?(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})", s_clean):
                out["primary_brand_hex"] = s_clean if s_clean.startswith("#") else f"#{s_clean}"
                break
    out["domain_archetype"] = resolved
    return out


def hydrate_editorial_conform_and_brand_revision_specs(
    bible: MasterProductionBible,
    conform_profile: Optional[Dict[str, Any]] = None,
    brand_profile: Optional[Dict[str, Any]] = None,
    fps: float = 24.0,
) -> MasterProductionBible:
    """Compile and attach master and per-scene Editorial Conform (PM-FEAT-051) and Brand Revision (PM-FEAT-052) specs."""
    arch = _normalize_domain_key(bible)
    resolved_conform = conform_profile or get_domain_editorial_conform_profile(arch)
    resolved_brand = brand_profile or get_domain_brand_guardrail_profile(arch)

    existing_ec = getattr(bible, "master_editorial_conform", None)
    if existing_ec is None or not getattr(existing_ec, "scene_locks", None):
        try:
            from omni_director.tools.editorial_conform import synthesize_editorial_conform_manifest

            bible.master_editorial_conform = synthesize_editorial_conform_manifest(
                bible,
                domain_profile=resolved_conform,
                fps=fps,
            )
        except ImportError:
            pass

    master_ec = getattr(bible, "master_editorial_conform", None)
    locks_list = list(getattr(master_ec, "scene_locks", None) or []) if master_ec is not None else []
    locks_by_sc = {int(getattr(sl, "scene_number", 0) or 0): sl for sl in locks_list}

    scenes = list(getattr(bible, "scenes", None) or [])
    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if not getattr(scene, "conform_lock_spec", None) and master_ec is not None:
            matched_lock = locks_by_sc.get(sc_idx)
            if matched_lock is None and len(locks_list) >= idx:
                matched_lock = locks_list[idx - 1]
            if matched_lock is not None:
                scene.conform_lock_spec = matched_lock.model_copy(deep=True)

    existing_br = getattr(bible, "master_brand_revision", None)
    if existing_br is None or not getattr(existing_br, "brand_rules", None):
        try:
            from omni_director.tools.brand_revision_engine import (
                DEFAULT_FORBIDDEN_TERMS,
                DEFAULT_REGULATORY_TERMS,
                synthesize_brand_revision_manifest,
            )

            primary_hex = str(resolved_brand.get("primary_brand_hex", "#D4AF37") or "#D4AF37")
            if not bool(resolved_brand.get("override_palette_hex", False)):
                for sw in list(getattr(bible, "color_palette", None) or []):
                    s_clean = str(sw or "").strip()
                    if re.fullmatch(r"#?(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})", s_clean):
                        primary_hex = (s_clean if s_clean.startswith("#") else f"#{s_clean}").upper()
                        break

            _sec_pat = re.compile(
                r"AIza[0-9A-Za-z\-_]+|sk-[0-9A-Za-z\-_]+|ya29\.[0-9A-Za-z\-_]+|ghp_[0-9A-Za-z]+|github_pat_[0-9A-Za-z_]+"
            )
            forb_terms = [
                t
                for t in dict.fromkeys(list(DEFAULT_FORBIDDEN_TERMS) + list(resolved_brand.get("forbidden_terms", [])))
                if not _sec_pat.search(str(t))
            ]
            reg_terms = [
                t
                for t in dict.fromkeys(list(DEFAULT_REGULATORY_TERMS) + list(resolved_brand.get("regulatory_terms", [])))
                if not _sec_pat.search(str(t))
            ]
            rules = [
                BrandGuidelineRuleSpec(
                    rule_id="BR-001",
                    category=BrandRuleCategoryEnum.PALETTE_DELTA_E,
                    max_delta_e=float(resolved_brand.get("max_delta_e", 3.5)),
                    primary_brand_hex=primary_hex,
                ),
                BrandGuidelineRuleSpec(
                    rule_id="BR-002",
                    category=BrandRuleCategoryEnum.FORBIDDEN_TERM,
                    forbidden_terms=forb_terms,
                    primary_brand_hex=primary_hex,
                ),
                BrandGuidelineRuleSpec(
                    rule_id="BR-003",
                    category=BrandRuleCategoryEnum.HERO_SCREEN_TIME,
                    min_hero_sec=float(resolved_brand.get("min_hero_sec", 1.5)),
                    primary_brand_hex=primary_hex,
                ),
                BrandGuidelineRuleSpec(
                    rule_id="BR-004",
                    category=BrandRuleCategoryEnum.ENDCARD_HOLD,
                    min_endcard_hold_sec=float(resolved_brand.get("min_endcard_hold_sec", 1.5)),
                    primary_brand_hex=primary_hex,
                ),
                BrandGuidelineRuleSpec(
                    rule_id="BR-005",
                    category=BrandRuleCategoryEnum.CLAIMS_REGULATORY,
                    forbidden_terms=reg_terms,
                    primary_brand_hex=primary_hex,
                ),
            ]
            bible.master_brand_revision = synthesize_brand_revision_manifest(
                bible,
                brand_rules=rules,
            )
        except ImportError:
            pass

    master_br = getattr(bible, "master_brand_revision", None)
    if master_br is not None:
        viol_by_sc: Dict[int, Any] = {}
        for v in list(getattr(master_br, "violations", None) or []):
            v_sc = int(getattr(v, "scene_number", 0) or 0)
            cur = viol_by_sc.get(v_sc)
            if cur is None or (
                getattr(v, "severity", None) == BrandSafetySeverityEnum.VIOLATION_BLOCK
                and getattr(cur, "severity", None) != BrandSafetySeverityEnum.VIOLATION_BLOCK
            ):
                viol_by_sc[v_sc] = v
        for idx, scene in enumerate(scenes, 1):
            sc_idx = int(getattr(scene, "scene_index", idx) or idx)
            if not getattr(scene, "brand_safety_spec", None) and sc_idx in viol_by_sc:
                scene.brand_safety_spec = viol_by_sc[sc_idx].model_copy(deep=True)

    return bible


# ==============================================================================
# PM-FEAT-053: Multi-Variant DCO Creative Matrix & Compute Deduplication
# ==============================================================================

_DOMAIN_DCO_MATRIX_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "ad_id_prefix": "AUTO",
        "unit_render_cost_usd": 3.50,
        "requires_legal_super": True,
        "legal_hold_sec": 2.0,
        "min_legal_hold_sec": 1.5,
        "locales": ["en-US", "de-DE"],
        "headlines": [
            "Precision Torque. Zero Compromise.",
            "Autonomous Telemetry in Motion.",
            "Engineered for Wet Asphalt Grip.",
        ],
        "body_labels": ["Aero Chassis Proof (15s)", "Sensor Telemetry Cut (24s)"],
        "offer_labels": ["0.9% APR Launch Lease", "Reserve Founder Edition"],
        "cta_copies": ["Configure Yours", "Book Track Drive"],
        "platforms": [
            (DcoPlatformTargetEnum.YOUTUBE_ABCD, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.TIKTOK_SMART_CREATIVE, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.CTV_INNOVID, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_4_5),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_1_1),
        ],
        "rationale": "Automotive OEM multi-SKU trim matrix with 2.0s legal super hold and shared chassis backbone.",
    },
    "culinary_asmr": {
        "ad_id_prefix": "CULN",
        "unit_render_cost_usd": 2.25,
        "requires_legal_super": False,
        "legal_hold_sec": 0.0,
        "min_legal_hold_sec": 1.5,
        "locales": ["en-US", "fr-FR"],
        "headlines": [
            "Hear Every Crisp Caramel Snap.",
            "Hand-Roasted Craft in 96kHz ASMR.",
            "Pure Texture. Zero Shortcuts.",
        ],
        "body_labels": ["Macro Pour & Glaze (15s)", "Chef Mise-en-Place Cut (22s)"],
        "offer_labels": ["Complimentary Tasting Box", "First Order 15% Off"],
        "cta_copies": ["Order Fresh Now", "Explore Tasting Menu"],
        "platforms": [
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.TIKTOK_SMART_CREATIVE, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.YOUTUBE_ABCD, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_4_5),
            (DcoPlatformTargetEnum.CTV_INNOVID, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_1_1),
        ],
        "rationale": "Culinary ASMR DCO hook swaps reusing shared tabletop macro pour backbone across Meta/TikTok/YouTube.",
    },
    "luxury_fashion": {
        "ad_id_prefix": "LUXF",
        "unit_render_cost_usd": 3.20,
        "requires_legal_super": False,
        "legal_hold_sec": 0.0,
        "min_legal_hold_sec": 1.5,
        "locales": ["en-GB", "fr-FR"],
        "headlines": [
            "Midnight Soho. Unbroken Form.",
            "Haute Couture in Liquid Light.",
            "Crafted for the Flagship Hour.",
        ],
        "body_labels": ["Runway Steadicam Cut (15s)", "Atelier Texture Proof (24s)"],
        "offer_labels": ["Private Salon Preview", "Limited Capsule Drop"],
        "cta_copies": ["Shop the Capsule", "Book Private Styling"],
        "platforms": [
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.TIKTOK_SMART_CREATIVE, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.YOUTUBE_ABCD, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.CTV_INNOVID, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_4_5),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_1_1),
        ],
        "rationale": "Maison capsule DCO permutation matrix preserving continuous Steadicam runway backbone under <= 40s ceiling.",
    },
    "kinetic_action": {
        "ad_id_prefix": "KINA",
        "unit_render_cost_usd": 3.40,
        "requires_legal_super": True,
        "legal_hold_sec": 2.0,
        "min_legal_hold_sec": 1.5,
        "locales": ["en-US", "es-MX"],
        "headlines": [
            "Break Inertia at Full Velocity.",
            "Zero Drag. Pure Kinetic Return.",
            "Built for High-G Recovery.",
        ],
        "body_labels": ["Impact Momentum Cut (15s)", "Full Stunt Sequence (22s)"],
        "offer_labels": ["Pro Kit Launch Bundle", "Free Express Shipping"],
        "cta_copies": ["Gear Up Now", "Claim Athlete Drop"],
        "platforms": [
            (DcoPlatformTargetEnum.TIKTOK_SMART_CREATIVE, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.YOUTUBE_ABCD, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.CTV_INNOVID, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_4_5),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_1_1),
        ],
        "rationale": "High-velocity stunt & athletic DCO matrix with KINA Ad-ID derivation and 2.0s safety disclaimer hold.",
    },
    "tech_hardware": {
        "ad_id_prefix": "TECH",
        "unit_render_cost_usd": 2.90,
        "requires_legal_super": False,
        "legal_hold_sec": 0.0,
        "min_legal_hold_sec": 1.5,
        "locales": ["en-US", "ja-JP"],
        "headlines": [
            "Sub-Millimeter Silicon Craft.",
            "All-Day Compute. Whisper Quiet.",
            "Designed at Atomic Tolerance.",
        ],
        "body_labels": ["Anodized Chassis Cut (15s)", "Keynote Spec Proof (24s)"],
        "offer_labels": ["Trade-In Credit Up to $400", "Pre-Order Priority Ship"],
        "cta_copies": ["Pre-Order Now", "Compare Configurations"],
        "platforms": [
            (DcoPlatformTargetEnum.YOUTUBE_ABCD, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.CTV_INNOVID, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.TIKTOK_SMART_CREATIVE, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_4_5),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_1_1),
        ],
        "rationale": "Hardware SKU/trade-in DCO matrix sharing anodized industrial design render plates across YouTube & CTV.",
    },
    "architectural_sanctuary": {
        "ad_id_prefix": "ARCH",
        "unit_render_cost_usd": 2.40,
        "requires_legal_super": False,
        "legal_hold_sec": 0.0,
        "min_legal_hold_sec": 1.5,
        "locales": ["en-US", "sv-SE"],
        "headlines": [
            "A Room That Unfolds Around You.",
            "Nordic Light. Tactile Calm.",
            "Designed for Quiet Living.",
        ],
        "body_labels": ["Modular Unfold Cut (15s)", "Sanctuary Acoustic Cut (24s)"],
        "offer_labels": ["Free Room Planner Session", "10-Year Structural Warranty"],
        "cta_copies": ["Design Your Space", "Shop Living Collection"],
        "platforms": [
            (DcoPlatformTargetEnum.YOUTUBE_ABCD, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.CTV_INNOVID, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_4_5),
            (DcoPlatformTargetEnum.TIKTOK_SMART_CREATIVE, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_1_1),
        ],
        "rationale": "Architectural interior DCO matrix deduplicating core room-unfold plates across global locale CTAs.",
    },
}


def get_domain_dco_matrix_profile(
    bible_or_domain: Any = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Multi-Variant DCO Creative Matrix profile across the 6 archetypes (PM-FEAT-053)."""
    resolved = _normalize_domain_key(
        bible_or_domain if bible_or_domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_DCO_MATRIX_PROFILES[resolved])
    out["locales"] = list(out["locales"])
    out["headlines"] = list(out["headlines"])
    out["body_labels"] = list(out["body_labels"])
    out["offer_labels"] = list(out["offer_labels"])
    out["cta_copies"] = list(out["cta_copies"])
    out["platforms"] = list(out["platforms"])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-054: Pro Tools AAF/OMF Audio Turnover & Picture-Lock Re-Conform
# ==============================================================================

_DOMAIN_AUDIO_TURNOVER_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "turnover_format": AudioTurnoverFormatEnum.AAF_LINKED_BWF,
        "sample_rate_hz": 48000,
        "bit_depth": 24,
        "default_audio_handle_frames": 120,
        "phase_correlation_min": 0.60,
        "broadcast_lufs": -24.0,
        "rationale": "48 kHz / 24-bit linked BWF AAF turnover with 120f handles for dynamic vehicle exhaust & telemetry stems.",
    },
    "culinary_asmr": {
        "turnover_format": AudioTurnoverFormatEnum.AAF_LINKED_BWF,
        "sample_rate_hz": 96000,
        "bit_depth": 24,
        "default_audio_handle_frames": 144,
        "phase_correlation_min": 0.70,
        "broadcast_lufs": -24.0,
        "rationale": "Ultra-high-resolution 96 kHz / 24-bit ASMR BWF capture with 144f handles for delicate foley micro-transients.",
    },
    "luxury_fashion": {
        "turnover_format": AudioTurnoverFormatEnum.AAF_EMBEDDED,
        "sample_rate_hz": 48000,
        "bit_depth": 24,
        "default_audio_handle_frames": 120,
        "phase_correlation_min": 0.60,
        "broadcast_lufs": -24.0,
        "rationale": "Embedded AAF Pro Tools package preserving continuous oner room-tone & whisper ADR across 40s chain.",
    },
    "kinetic_action": {
        "turnover_format": AudioTurnoverFormatEnum.AAF_LINKED_BWF,
        "sample_rate_hz": 48000,
        "bit_depth": 24,
        "default_audio_handle_frames": 144,
        "phase_correlation_min": 0.55,
        "broadcast_lufs": -24.0,
        "rationale": "48 kHz / 24-bit stunt & impact BWF turnover with 144f pre/post handles for transient tail crossfades.",
    },
    "tech_hardware": {
        "turnover_format": AudioTurnoverFormatEnum.AAF_EMBEDDED,
        "sample_rate_hz": 48000,
        "bit_depth": 24,
        "default_audio_handle_frames": 120,
        "phase_correlation_min": 0.65,
        "broadcast_lufs": -24.0,
        "rationale": "48 kHz / 24-bit precision UI chime and keynote VO turnover locked to FFOA 01:00:00:00.",
    },
    "architectural_sanctuary": {
        "turnover_format": AudioTurnoverFormatEnum.AAF_LINKED_BWF,
        "sample_rate_hz": 48000,
        "bit_depth": 24,
        "default_audio_handle_frames": 120,
        "phase_correlation_min": 0.65,
        "broadcast_lufs": -24.0,
        "rationale": "48 kHz / 24-bit acoustic room-tone and tactile foley BWF turnover with 120f handles.",
    },
}


def get_domain_audio_turnover_profile(
    bible_or_domain: Any = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Pro Tools AAF Audio Turnover profile across the 6 archetypes (PM-FEAT-054)."""
    resolved = _normalize_domain_key(
        bible_or_domain if bible_or_domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_AUDIO_TURNOVER_PROFILES[resolved])
    out["domain_archetype"] = resolved
    return out


def hydrate_dco_matrix_and_audio_turnover_specs(
    bible: MasterProductionBible,
    dco_profile: Optional[Dict[str, Any]] = None,
    audio_profile: Optional[Dict[str, Any]] = None,
    fps: float = 24.0,
) -> MasterProductionBible:
    """Compile and attach master and per-scene DCO Matrix (PM-FEAT-053) and Audio AAF Turnover (PM-FEAT-054) specs."""
    arch = _normalize_domain_key(bible)
    resolved_dco = dco_profile or get_domain_dco_matrix_profile(arch)
    resolved_audio = audio_profile or get_domain_audio_turnover_profile(arch)

    existing_dco = getattr(bible, "master_dco_matrix", None)
    if existing_dco is None or not getattr(existing_dco, "variants", None):
        try:
            from omni_director.tools.dco_campaign_matrix import compile_dco_campaign_matrix

            bible.master_dco_matrix = compile_dco_campaign_matrix(
                bible,
                domain_profile=resolved_dco,
            )
        except ImportError:
            pass

    master_dco = getattr(bible, "master_dco_matrix", None)
    part_list = list(getattr(master_dco, "scene_participations", None) or []) if master_dco is not None else []
    part_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in part_list}

    scenes = list(getattr(bible, "scenes", None) or [])
    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if not getattr(scene, "dco_participation_spec", None) and master_dco is not None:
            matched_sp = part_by_sc.get(sc_idx)
            if matched_sp is None and len(part_list) >= idx:
                matched_sp = part_list[idx - 1]
            if matched_sp is not None:
                scene.dco_participation_spec = matched_sp.model_copy(deep=True)

    existing_aaf = getattr(bible, "master_audio_turnover", None)
    if existing_aaf is None or not getattr(existing_aaf, "scene_specs", None):
        try:
            from omni_director.tools.audio_aaf_turnover import compile_audio_turnover_manifest

            bible.master_audio_turnover = compile_audio_turnover_manifest(
                bible,
                domain_profile=resolved_audio,
                fps=fps,
            )
        except ImportError:
            pass

    master_aaf = getattr(bible, "master_audio_turnover", None)
    aaf_list = list(getattr(master_aaf, "scene_specs", None) or []) if master_aaf is not None else []
    aaf_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in aaf_list}

    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if not getattr(scene, "audio_turnover_spec", None) and master_aaf is not None:
            matched_aaf = aaf_by_sc.get(sc_idx)
            if matched_aaf is None and len(aaf_list) >= idx:
                matched_aaf = aaf_list[idx - 1]
            if matched_aaf is not None:
                scene.audio_turnover_spec = matched_aaf.model_copy(deep=True)

    return bible


# ==============================================================================
# PM-FEAT-055: Camera, Grip & Electric Equipment Rental, Prep-House & Truck-Pack
# ==============================================================================

_DOMAIN_EQUIPMENT_RENTAL_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "prep_house_name": "Panavision / ARRI Rental Burbank",
        "camera_body": "ARRI Alexa 35 Production Package (2-Body A/B)",
        "lens_package": "ARRI Rental DNA Anamorphic + Cooke S7/i",
        "specialty_rig": "Russian Arm Flight Head + Freefly Alta X Drone Kit",
        "ge_package": "10-Ton Grip & Electric + SkyPanel X / Vortex8 / M90",
        "power_unit": "HVO100 200A Tow-Plant (208V 3-Phase)",
        "focal_length_mm": 28.0,
        "anamorphic_squeeze": 1.8,
        "required_filter_tray": FilterTraySizeEnum.MATTEBOX_6X6,
        "shoot_days": 3,
        "three_day_week_factor": 1.0,
        "spare_camera_bodies": 1,
        "mag_pool_capacity_gb": 8192.0,
        "aicp_section_e_fallback_usd": 55800.0,
        "coi_equipment_floater_fallback_usd": 2000000.0,
        "truck_stalls_allocated": 7,
        "basecamp_truck_stalls_fallback": 14,
    },
    "culinary_asmr": {
        "prep_house_name": "AbelCine Tabletop & Cinebot House",
        "camera_body": "Phantom Flex 4K + RED V-Raptor VV Body",
        "lens_package": "Zeiss Supreme 100mm Macro + Laowa 24mm Probe",
        "specialty_rig": "Bolt High-Speed Cinebot (3m Precision Track)",
        "ge_package": "3-Ton Silent BESS Grip & Electric + Dedolight DLED9 / LiteMat 4",
        "power_unit": "Silent 0dBA BESS Lithium Cart (120V)",
        "focal_length_mm": 100.0,
        "anamorphic_squeeze": 1.0,
        "required_filter_tray": FilterTraySizeEnum.MATTEBOX_4X565,
        "shoot_days": 1,
        "three_day_week_factor": 0.5,
        "spare_camera_bodies": 1,
        "mag_pool_capacity_gb": 2048.0,
        "aicp_section_e_fallback_usd": 14000.0,
        "coi_equipment_floater_fallback_usd": 1000000.0,
        "truck_stalls_allocated": 2,
        "basecamp_truck_stalls_fallback": 4,
    },
    "luxury_fashion": {
        "prep_house_name": "Panavision London / ARRI Rental",
        "camera_body": "RED V-Raptor XL 8K VV + ARRI Alexa Mini LF",
        "lens_package": "Cooke Anamorphic /i FF+ (50mm/85mm)",
        "specialty_rig": "Technocrane 30ft + Steadicam Ultra2",
        "ge_package": "5-Ton Grip & Electric + IP65 Rain Kit + Orbiter / Titan Tubes",
        "power_unit": "Clean 400V EU Studio Tie-In (100A)",
        "focal_length_mm": 50.0,
        "anamorphic_squeeze": 1.5,
        "required_filter_tray": FilterTraySizeEnum.MATTEBOX_6X6,
        "shoot_days": 2,
        "three_day_week_factor": 0.85,
        "spare_camera_bodies": 1,
        "mag_pool_capacity_gb": 8192.0,
        "aicp_section_e_fallback_usd": 38000.0,
        "coi_equipment_floater_fallback_usd": 1500000.0,
        "truck_stalls_allocated": 4,
        "basecamp_truck_stalls_fallback": 8,
    },
    "kinetic_action": {
        "prep_house_name": "MBS Equipment & Panavision",
        "camera_body": "ARRI Alexa Mini LF + Freefly Wave High-Speed",
        "lens_package": "Panavision Ultra Vista LF (35mm T2.0)",
        "specialty_rig": "CableCam 15m Dual-Winch + FPV Cinelifter Rig",
        "ge_package": "10-Ton Grip & Electric + Stunt Truss + M90 Sun Guns / Vortex8",
        "power_unit": "HVO100 150A Mobile Plant (208V)",
        "focal_length_mm": 35.0,
        "anamorphic_squeeze": 1.33,
        "required_filter_tray": FilterTraySizeEnum.MATTEBOX_4X565,
        "shoot_days": 2,
        "three_day_week_factor": 0.85,
        "spare_camera_bodies": 1,
        "mag_pool_capacity_gb": 8192.0,
        "aicp_section_e_fallback_usd": 48000.0,
        "coi_equipment_floater_fallback_usd": 2000000.0,
        "truck_stalls_allocated": 6,
        "basecamp_truck_stalls_fallback": 16,
    },
    "tech_hardware": {
        "prep_house_name": "Keslow Camera & Leitz Cleanroom",
        "camera_body": "Sony Venice 2 8K (Dual Base ISO + Rialto2)",
        "lens_package": "Leitz Prime Apochromatic Macro 85mm Rig",
        "specialty_rig": "Bolt Jr+ Cinebot (4m Cleanroom Track)",
        "ge_package": "3-Ton Cleanroom Conditioned G&E + Coherent LED Bars",
        "power_unit": "Conditioned Cleanroom Grid (208V)",
        "focal_length_mm": 85.0,
        "anamorphic_squeeze": 1.0,
        "required_filter_tray": FilterTraySizeEnum.MATTEBOX_4X565,
        "shoot_days": 2,
        "three_day_week_factor": 0.85,
        "spare_camera_bodies": 1,
        "mag_pool_capacity_gb": 2048.0,
        "aicp_section_e_fallback_usd": 28000.0,
        "coi_equipment_floater_fallback_usd": 1500000.0,
        "truck_stalls_allocated": 2,
        "basecamp_truck_stalls_fallback": 5,
    },
    "architectural_sanctuary": {
        "prep_house_name": "ARRI Rental Stockholm / Cinelease",
        "camera_body": "ARRI Alexa Mini LF Production Kit",
        "lens_package": "ARRI Signature Prime 24mm + Tilt-Shift Set",
        "specialty_rig": "Motorized Heavy Hydraulic Dolly (6m Silent Track)",
        "ge_package": "5-Ton Silent BESS Grip & Electric + 18K/M40 & SkyPanel S360-C",
        "power_unit": "Solar-Assisted BESS Cart (230/240V)",
        "focal_length_mm": 24.0,
        "anamorphic_squeeze": 1.0,
        "required_filter_tray": FilterTraySizeEnum.MATTEBOX_4X565,
        "shoot_days": 2,
        "three_day_week_factor": 0.85,
        "spare_camera_bodies": 1,
        "mag_pool_capacity_gb": 2048.0,
        "aicp_section_e_fallback_usd": 24000.0,
        "coi_equipment_floater_fallback_usd": 1250000.0,
        "truck_stalls_allocated": 2,
        "basecamp_truck_stalls_fallback": 6,
    },
}


def get_domain_equipment_rental_profile(
    bible_or_domain: Any = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Camera, Grip & Electric rental & truck-pack profile across the 6 archetypes (PM-FEAT-055)."""
    resolved = _normalize_domain_key(
        bible_or_domain if bible_or_domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_EQUIPMENT_RENTAL_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-056: Casting Roster, HMU Continuity & SAG-AFTRA Session/Residual Ledger
# ==============================================================================

_DOMAIN_CASTING_HMU_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "union_signatory": GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL.value,
        "fallback_role": "Precision Pursuit Driver (Principal)",
        "fallback_category": TalentContractCategoryEnum.STUNT_PERFORMER,
        "set_call_hhmm": "06:30",
        "projected_wrap_hhmm": "18:00",
        "chair_time_minutes": 30,
        "hmu_state": HmuContinuityStateEnum.PROSTHETIC_SFX,
        "shade_palette_hex": "#C8A98E",
        "delta_e_tolerance": 2.0,
        "esd_cleanroom_safe": True,
        "hmu_signature_look": "Nomex Collar Matte + Helmet Impression Guard & Anti-Fog Visor Prep",
        "aicp_section_h_fallback_usd": 7800.0,
        "raw_section_h_target_usd": 7400.0,
        "hazard_pay_usd": 750.0,
        "holding_fee_rate": 0.20,
        "rights_expiry_date": "2028-12-31",
    },
    "culinary_asmr": {
        "union_signatory": GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL.value,
        "fallback_role": "Culinary Hand Model & Chef Stylist",
        "fallback_category": TalentContractCategoryEnum.HAND_BODY_MODEL,
        "set_call_hhmm": "07:00",
        "projected_wrap_hhmm": "18:30",
        "chair_time_minutes": 20,
        "hmu_state": HmuContinuityStateEnum.CLEAN_BASE,
        "shade_palette_hex": "#E0B899",
        "delta_e_tolerance": 1.8,
        "esd_cleanroom_safe": True,
        "hmu_signature_look": "Macro-Safe Cuticle & Forearm Matte Prep (Food-Safe Barrier)",
        "aicp_section_h_fallback_usd": 3000.0,
        "raw_section_h_target_usd": 2820.0,
        "hazard_pay_usd": 0.0,
        "holding_fee_rate": 0.10,
        "rights_expiry_date": "2028-06-30",
    },
    "luxury_fashion": {
        "union_signatory": GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL.value,
        "fallback_role": "Editorial Runway Principal Model",
        "fallback_category": TalentContractCategoryEnum.PRINCIPAL_ON_CAMERA,
        "set_call_hhmm": "07:30",
        "projected_wrap_hhmm": "19:00",
        "chair_time_minutes": 60,
        "hmu_state": HmuContinuityStateEnum.BEAUTY_SHADE_LOCK,
        "shade_palette_hex": "#D4A373",
        "delta_e_tolerance": 1.5,
        "esd_cleanroom_safe": True,
        "hmu_signature_look": "Holographic Emerald/Gold Editorial Eye + Crimson Lip Sealer",
        "aicp_section_h_fallback_usd": 14000.0,
        "raw_section_h_target_usd": 13250.0,
        "hazard_pay_usd": 0.0,
        "holding_fee_rate": 0.20,
        "rights_expiry_date": "2027-12-31",
    },
    "kinetic_action": {
        "union_signatory": GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL.value,
        "fallback_role": "Stunt Athlete / Material Lab Double",
        "fallback_category": TalentContractCategoryEnum.STUNT_PERFORMER,
        "set_call_hhmm": "06:00",
        "projected_wrap_hhmm": "18:00",
        "chair_time_minutes": 45,
        "hmu_state": HmuContinuityStateEnum.SWEAT_WEATHERED,
        "shade_palette_hex": "#B88B6A",
        "delta_e_tolerance": 2.0,
        "esd_cleanroom_safe": True,
        "hmu_signature_look": "Sweat-Resistant Mineral Matte + Silicone Impact/Harness Guard",
        "aicp_section_h_fallback_usd": 14400.0,
        "raw_section_h_target_usd": 13650.0,
        "hazard_pay_usd": 1400.0,
        "holding_fee_rate": 0.20,
        "rights_expiry_date": "2028-12-31",
    },
    "tech_hardware": {
        "union_signatory": GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL.value,
        "fallback_role": "Cleanroom Systems Engineer (VO/Hand)",
        "fallback_category": TalentContractCategoryEnum.HAND_BODY_MODEL,
        "set_call_hhmm": "08:00",
        "projected_wrap_hhmm": "18:30",
        "chair_time_minutes": 25,
        "hmu_state": HmuContinuityStateEnum.CLEANROOM_ESD_ZERO,
        "shade_palette_hex": "#DEC2AA",
        "delta_e_tolerance": 1.5,
        "esd_cleanroom_safe": True,
        "hmu_signature_look": "ESD Cleanroom Zero-Lint Skin & Antistatic Hair Seal",
        "aicp_section_h_fallback_usd": 4000.0,
        "raw_section_h_target_usd": 3720.0,
        "hazard_pay_usd": 0.0,
        "holding_fee_rate": 0.10,
        "rights_expiry_date": "2028-12-31",
    },
    "architectural_sanctuary": {
        "union_signatory": GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL.value,
        "fallback_role": "Ambient Spatial Resident / Double",
        "fallback_category": TalentContractCategoryEnum.HAND_BODY_MODEL,
        "set_call_hhmm": "07:00",
        "projected_wrap_hhmm": "18:00",
        "chair_time_minutes": 25,
        "hmu_state": HmuContinuityStateEnum.CLEAN_BASE,
        "shade_palette_hex": "#E2C6AE",
        "delta_e_tolerance": 2.0,
        "esd_cleanroom_safe": True,
        "hmu_signature_look": "Natural Daylight No-Makeup Matte Fidelity",
        "aicp_section_h_fallback_usd": 4000.0,
        "raw_section_h_target_usd": 3720.0,
        "hazard_pay_usd": 0.0,
        "holding_fee_rate": 0.10,
        "rights_expiry_date": "2028-12-31",
    },
}


def get_domain_casting_hmu_profile(
    bible_or_domain: Any = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Casting, HMU Continuity & SAG-AFTRA Residual profile across the 6 archetypes (PM-FEAT-056)."""
    resolved = _normalize_domain_key(
        bible_or_domain if bible_or_domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_CASTING_HMU_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


def hydrate_equipment_rental_and_casting_hmu_specs(
    bible: MasterProductionBible,
    force: bool = False,
    equipment_profile: Optional[Dict[str, Any]] = None,
    casting_profile: Optional[Dict[str, Any]] = None,
) -> MasterProductionBible:
    """Compile and attach master and per-scene Equipment Rental (PM-FEAT-055) and Casting/HMU (PM-FEAT-056) specs."""
    arch = _normalize_domain_key(bible)
    resolved_eq = equipment_profile or get_domain_equipment_rental_profile(arch)
    resolved_cast = casting_profile or get_domain_casting_hmu_profile(arch)

    existing_eq = getattr(bible, "master_equipment_rental", None)
    if force or existing_eq is None or not getattr(existing_eq, "line_items", None):
        try:
            from omni_director.tools.equipment_rental import compile_equipment_rental_manifest

            bible.master_equipment_rental = compile_equipment_rental_manifest(
                bible,
                domain_profile=resolved_eq,
            )
        except ImportError:
            pass

    master_eq = getattr(bible, "master_equipment_rental", None)
    pkg_list = list(getattr(master_eq, "scene_packages", None) or []) if master_eq is not None else []
    pkg_by_sc = {int(getattr(sp, "scene_number", 0) or 0): sp for sp in pkg_list}

    scenes = list(getattr(bible, "scenes", None) or [])
    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if (force or not getattr(scene, "equipment_package_spec", None)) and master_eq is not None:
            matched_pkg = pkg_by_sc.get(sc_idx)
            if matched_pkg is None and len(pkg_list) >= idx:
                matched_pkg = pkg_list[idx - 1]
            if matched_pkg is not None:
                scene.equipment_package_spec = matched_pkg.model_copy(deep=True)

    existing_cast = getattr(bible, "master_casting_hmu", None)
    if force or existing_cast is None or not getattr(existing_cast, "contracts", None):
        try:
            from omni_director.tools.casting_hmu_residuals import compile_casting_hmu_manifest

            bible.master_casting_hmu = compile_casting_hmu_manifest(
                bible,
                domain_profile=resolved_cast,
            )
        except ImportError:
            pass

    master_cast = getattr(bible, "master_casting_hmu", None)
    cast_list = list(getattr(master_cast, "scene_casting", None) or []) if master_cast is not None else []
    cast_by_sc = {int(getattr(sp, "scene_number", 0) or 0): sp for sp in cast_list}

    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if (force or not getattr(scene, "casting_hmu_spec", None)) and master_cast is not None:
            matched_cast = cast_by_sc.get(sc_idx)
            if matched_cast is None and len(cast_list) >= idx:
                matched_cast = cast_list[idx - 1]
            if matched_cast is not None:
                scene.casting_hmu_spec = matched_cast.model_copy(deep=True)

    return bible


# ==============================================================================
# PM-FEAT-057: Temporal Identity Lock & Multi-Clip Consistency QA
# ==============================================================================

_DOMAIN_TEMPORAL_IDENTITY_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "min_cosine_sim": 0.90,
        "base_cosine_sim": 0.935,
        "max_flicker_index": 0.14,
        "base_flicker_index": 0.085,
        "max_boundary_ev_delta": 0.15,
        "base_boundary_ev_delta": 0.06,
        "delta_e_lock": 2.5,
        "motion_velocity_risk": TemporalArtifactRiskEnum.MOTION_SMEAR,
        "standby_retake_reserve_usd": 2.40,
        "per_flagged_retake_usd": 3.00,
    },
    "culinary_asmr": {
        "min_cosine_sim": 0.91,
        "base_cosine_sim": 0.945,
        "max_flicker_index": 0.12,
        "base_flicker_index": 0.060,
        "max_boundary_ev_delta": 0.12,
        "base_boundary_ev_delta": 0.04,
        "delta_e_lock": 3.0,
        "motion_velocity_risk": TemporalArtifactRiskEnum.SPECULAR_ALIASING,
        "standby_retake_reserve_usd": 2.00,
        "per_flagged_retake_usd": 2.50,
    },
    "luxury_fashion": {
        "min_cosine_sim": 0.92,
        "base_cosine_sim": 0.950,
        "max_flicker_index": 0.11,
        "base_flicker_index": 0.055,
        "max_boundary_ev_delta": 0.10,
        "base_boundary_ev_delta": 0.04,
        "delta_e_lock": 2.0,
        "motion_velocity_risk": TemporalArtifactRiskEnum.MORPHING,
        "standby_retake_reserve_usd": 1.80,
        "per_flagged_retake_usd": 2.75,
    },
    "kinetic_action": {
        "min_cosine_sim": 0.88,
        "base_cosine_sim": 0.920,
        "max_flicker_index": 0.16,
        "base_flicker_index": 0.105,
        "max_boundary_ev_delta": 0.18,
        "base_boundary_ev_delta": 0.08,
        "delta_e_lock": 3.2,
        "motion_velocity_risk": TemporalArtifactRiskEnum.MOTION_SMEAR,
        "standby_retake_reserve_usd": 2.60,
        "per_flagged_retake_usd": 3.25,
    },
    "tech_hardware": {
        "min_cosine_sim": 0.93,
        "base_cosine_sim": 0.960,
        "max_flicker_index": 0.10,
        "base_flicker_index": 0.045,
        "max_boundary_ev_delta": 0.10,
        "base_boundary_ev_delta": 0.03,
        "delta_e_lock": 2.2,
        "motion_velocity_risk": TemporalArtifactRiskEnum.SPECULAR_ALIASING,
        "standby_retake_reserve_usd": 1.60,
        "per_flagged_retake_usd": 2.40,
    },
    "architectural_sanctuary": {
        "min_cosine_sim": 0.91,
        "base_cosine_sim": 0.945,
        "max_flicker_index": 0.11,
        "base_flicker_index": 0.050,
        "max_boundary_ev_delta": 0.12,
        "base_boundary_ev_delta": 0.04,
        "delta_e_lock": 3.0,
        "motion_velocity_risk": TemporalArtifactRiskEnum.EXPOSURE_POP,
        "standby_retake_reserve_usd": 1.40,
        "per_flagged_retake_usd": 2.20,
    },
}


def get_domain_temporal_identity_profile(
    bible_or_domain: Any = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Temporal Identity Lock, Flicker & Retake Reserve profile across the 6 archetypes (PM-FEAT-057)."""
    resolved = _normalize_domain_key(
        bible_or_domain if bible_or_domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_TEMPORAL_IDENTITY_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-058: Crew Payroll, Union Signatory & Walkie-Talkie Comms Channel Matrix
# ==============================================================================

_DOMAIN_CREW_PAYROLL_COMMS_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "shoot_days": 3,
        "call_hhmm": "06:30",
        "wrap_hhmm": "18:00",
        "hours_since_meal": 5.2,
        "aicp_section_b_fallback_usd": 65700.0,
        "union_mode": "union",
        "include_dga": True,
    },
    "culinary_asmr": {
        "shoot_days": 1,
        "call_hhmm": "07:00",
        "wrap_hhmm": "18:30",
        "hours_since_meal": 5.0,
        "aicp_section_b_fallback_usd": 32000.0,
        "union_mode": "non_union",
        "include_dga": False,
    },
    "luxury_fashion": {
        "shoot_days": 2,
        "call_hhmm": "07:30",
        "wrap_hhmm": "19:00",
        "hours_since_meal": 5.3,
        "aicp_section_b_fallback_usd": 68000.0,
        "union_mode": "union",
        "include_dga": True,
    },
    "kinetic_action": {
        "shoot_days": 2,
        "call_hhmm": "06:00",
        "wrap_hhmm": "18:00",
        "hours_since_meal": 5.4,
        "aicp_section_b_fallback_usd": 60200.0,
        "union_mode": "union",
        "include_dga": True,
    },
    "tech_hardware": {
        "shoot_days": 2,
        "call_hhmm": "08:00",
        "wrap_hhmm": "18:30",
        "hours_since_meal": 4.8,
        "aicp_section_b_fallback_usd": 45000.0,
        "union_mode": "union",
        "include_dga": True,
    },
    "architectural_sanctuary": {
        "shoot_days": 2,
        "call_hhmm": "07:00",
        "wrap_hhmm": "18:00",
        "hours_since_meal": 5.0,
        "aicp_section_b_fallback_usd": 38000.0,
        "union_mode": "union",
        "include_dga": False,
    },
}


def get_domain_crew_payroll_comms_profile(
    bible_or_domain: Any = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Crew Payroll, Union Signatory & Walkie Comms profile across the 6 archetypes (PM-FEAT-058)."""
    resolved = _normalize_domain_key(
        bible_or_domain if bible_or_domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_CREW_PAYROLL_COMMS_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


def hydrate_temporal_identity_and_crew_comms_specs(
    bible: MasterProductionBible,
    force: bool = False,
    temporal_profile: Optional[Dict[str, Any]] = None,
    crew_profile: Optional[Dict[str, Any]] = None,
) -> MasterProductionBible:
    """Compile and attach master and per-scene Temporal Identity QA (PM-FEAT-057) and Crew Payroll/Comms (PM-FEAT-058) specs."""
    arch = _normalize_domain_key(bible)
    resolved_tid = temporal_profile or get_domain_temporal_identity_profile(arch)
    resolved_crew = crew_profile or get_domain_crew_payroll_comms_profile(arch)

    existing_tid = getattr(bible, "master_temporal_identity", None)
    if force or existing_tid is None or not getattr(existing_tid, "scene_specs", None):
        try:
            from omni_director.tools.temporal_identity_qa import compile_temporal_identity_manifest

            bible.master_temporal_identity = compile_temporal_identity_manifest(
                bible,
                domain_profile=resolved_tid,
            )
        except ImportError:
            pass

    master_tid = getattr(bible, "master_temporal_identity", None)
    tid_list = list(getattr(master_tid, "scene_specs", None) or []) if master_tid is not None else []
    tid_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in tid_list}

    scenes = list(getattr(bible, "scenes", None) or [])
    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if (force or not getattr(scene, "temporal_identity_spec", None)) and master_tid is not None:
            matched_tid = tid_by_sc.get(sc_idx)
            if matched_tid is None and len(tid_list) >= idx:
                matched_tid = tid_list[idx - 1]
            if matched_tid is not None:
                scene.temporal_identity_spec = matched_tid.model_copy(deep=True)

    existing_crew = getattr(bible, "master_crew_payroll_comms", None)
    if force or existing_crew is None or not getattr(existing_crew, "deal_memos", None):
        try:
            from omni_director.tools.crew_payroll_comms import compile_crew_payroll_comms_manifest

            bible.master_crew_payroll_comms = compile_crew_payroll_comms_manifest(
                bible,
                domain_profile=resolved_crew,
            )
        except ImportError:
            pass

    master_crew = getattr(bible, "master_crew_payroll_comms", None)
    crew_list = list(getattr(master_crew, "scene_crew", None) or []) if master_crew is not None else []
    crew_by_sc = {int(getattr(sp, "scene_number", 0) or 0): sp for sp in crew_list}

    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if (force or not getattr(scene, "crew_comms_spec", None)) and master_crew is not None:
            matched_crew = crew_by_sc.get(sc_idx)
            if matched_crew is None and len(crew_list) >= idx:
                matched_crew = crew_list[idx - 1]
            if matched_crew is not None:
                scene.crew_comms_spec = matched_crew.model_copy(deep=True)

    return bible


# ==============================================================================
# PM-FEAT-059: Hero Product / SKU Packshot Geometry Lock, OCR & PBR Look-Dev
# ==============================================================================

_DOMAIN_PRODUCT_PACKSHOT_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "sku_catalog": [
            {
                "sku_id": "SKU-AUTO-01",
                "product_name": "Aerodynamic Chassis Badge & Solid-State LIDAR Pod",
                "width_mm": 210.0,
                "height_mm": 88.0,
                "depth_mm": 34.0,
                "label_zone_width_mm": 148.0,
                "label_zone_height_mm": 54.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
            {
                "sku_id": "SKU-AUTO-02",
                "product_name": "Forged Titanium Caliper & Actuator Housing",
                "width_mm": 265.0,
                "height_mm": 130.0,
                "depth_mm": 115.0,
                "label_zone_width_mm": 120.0,
                "label_zone_height_mm": 46.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
        ],
        "pbr_shaders": [
            {
                "material_id": "MAT-01-ANODIZED",
                "shader_preset": PackshotSurfaceShaderEnum.ANODIZED_ALUMINUM.value,
                "base_color_hex": "#1C2430",
                "metallic": 0.92,
                "roughness": 0.22,
                "ior": 1.50,
                "clearcoat": 0.85,
                "subsurface_radius_mm": 0.0,
                "specular_highlight_kelvin": 6500,
            },
            {
                "material_id": "MAT-02-CARBON",
                "shader_preset": PackshotSurfaceShaderEnum.CARBON_WEAVE.value,
                "base_color_hex": "#22252A",
                "metallic": 0.18,
                "roughness": 0.26,
                "ior": 1.50,
                "clearcoat": 0.75,
                "subsurface_radius_mm": 0.0,
                "specular_highlight_kelvin": 6500,
            },
            {
                "material_id": "MAT-03-TITANIUM",
                "shader_preset": PackshotSurfaceShaderEnum.BRUSHED_TITANIUM.value,
                "base_color_hex": "#8A9096",
                "metallic": 0.95,
                "roughness": 0.30,
                "ior": 1.54,
                "clearcoat": 0.20,
                "subsurface_radius_mm": 0.0,
                "specular_highlight_kelvin": 6500,
            },
        ],
        "shader_presets": [
            (PackshotSurfaceShaderEnum.ANODIZED_ALUMINUM, "#1C2430"),
            (PackshotSurfaceShaderEnum.CARBON_WEAVE, "#22252A"),
            (PackshotSurfaceShaderEnum.BRUSHED_TITANIUM, "#8A9096"),
        ],
        "angle_zones": [
            PackshotAngleZoneEnum.THREE_QUARTER_HERO.value,
            PackshotAngleZoneEnum.FRONT_ORTHO_LABEL.value,
            PackshotAngleZoneEnum.MACRO_TEXTURE_DETAIL.value,
            PackshotAngleZoneEnum.SILHOUETTE_RIM.value,
        ],
        "preferred_angle_zone": PackshotAngleZoneEnum.THREE_QUARTER_HERO.value,
        "max_scale_drift_target_pct": 4.5,
        "camera_distance_m": 1.45,
        "focal_length_mm": 35.0,
        "specular_kelvin": 6500,
    },
    "culinary_asmr": {
        "sku_catalog": [
            {
                "sku_id": "SKU-CUL-01",
                "product_name": "Embossed Borosilicate Sauce & Beverage Vessel",
                "width_mm": 88.0,
                "height_mm": 164.0,
                "depth_mm": 88.0,
                "label_zone_width_mm": 64.0,
                "label_zone_height_mm": 48.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
            {
                "sku_id": "SKU-CUL-02",
                "product_name": "Ceremonial Stoneware Matcha Canister",
                "width_mm": 118.0,
                "height_mm": 142.0,
                "depth_mm": 118.0,
                "label_zone_width_mm": 56.0,
                "label_zone_height_mm": 40.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
        ],
        "pbr_shaders": [
            {
                "material_id": "MAT-01-GLASS",
                "shader_preset": PackshotSurfaceShaderEnum.BOROSILICATE_GLASS.value,
                "base_color_hex": "#E8F4F8",
                "metallic": 0.0,
                "roughness": 0.06,
                "ior": 1.47,
                "clearcoat": 0.88,
                "subsurface_radius_mm": 4.5,
                "specular_highlight_kelvin": 3200,
            },
            {
                "material_id": "MAT-02-CERAMIC",
                "shader_preset": PackshotSurfaceShaderEnum.MATTE_CERAMIC.value,
                "base_color_hex": "#EAE4D7",
                "metallic": 0.02,
                "roughness": 0.68,
                "ior": 1.48,
                "clearcoat": 0.06,
                "subsurface_radius_mm": 0.6,
                "specular_highlight_kelvin": 3200,
            },
            {
                "material_id": "MAT-03-AMBER",
                "shader_preset": PackshotSurfaceShaderEnum.TRANSLUCENT_AMBER.value,
                "base_color_hex": "#B97228",
                "metallic": 0.0,
                "roughness": 0.09,
                "ior": 1.51,
                "clearcoat": 0.72,
                "subsurface_radius_mm": 4.5,
                "specular_highlight_kelvin": 3200,
            },
        ],
        "shader_presets": [
            (PackshotSurfaceShaderEnum.BOROSILICATE_GLASS, "#E8F4F8"),
            (PackshotSurfaceShaderEnum.MATTE_CERAMIC, "#EAE4D7"),
            (PackshotSurfaceShaderEnum.TRANSLUCENT_AMBER, "#B97228"),
        ],
        "angle_zones": [
            PackshotAngleZoneEnum.MACRO_TEXTURE_DETAIL.value,
            PackshotAngleZoneEnum.FRONT_ORTHO_LABEL.value,
            PackshotAngleZoneEnum.THREE_QUARTER_HERO.value,
        ],
        "preferred_angle_zone": PackshotAngleZoneEnum.MACRO_TEXTURE_DETAIL.value,
        "max_scale_drift_target_pct": 3.5,
        "camera_distance_m": 1.15,
        "focal_length_mm": 50.0,
        "specular_kelvin": 3200,
    },
    "luxury_fashion": {
        "sku_catalog": [
            {
                "sku_id": "SKU-LUX-01",
                "product_name": "Atelier Fluted Serum Flacon & Horology Case (50ml)",
                "width_mm": 54.0,
                "height_mm": 128.0,
                "depth_mm": 38.0,
                "label_zone_width_mm": 36.0,
                "label_zone_height_mm": 34.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
            {
                "sku_id": "SKU-LUX-02",
                "product_name": "Brushed Titanium Tourbillon Horology Piece",
                "width_mm": 46.0,
                "height_mm": 96.0,
                "depth_mm": 14.0,
                "label_zone_width_mm": 42.0,
                "label_zone_height_mm": 36.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
        ],
        "pbr_shaders": [
            {
                "material_id": "MAT-01-TITANIUM",
                "shader_preset": PackshotSurfaceShaderEnum.BRUSHED_TITANIUM.value,
                "base_color_hex": "#8D8B86",
                "metallic": 0.94,
                "roughness": 0.28,
                "ior": 1.54,
                "clearcoat": 0.95,
                "subsurface_radius_mm": 0.0,
                "specular_highlight_kelvin": 4400,
            },
            {
                "material_id": "MAT-02-AMBER",
                "shader_preset": PackshotSurfaceShaderEnum.TRANSLUCENT_AMBER.value,
                "base_color_hex": "#D18B3E",
                "metallic": 0.0,
                "roughness": 0.08,
                "ior": 1.54,
                "clearcoat": 0.95,
                "subsurface_radius_mm": 3.5,
                "specular_highlight_kelvin": 4400,
            },
            {
                "material_id": "MAT-03-GLASS",
                "shader_preset": PackshotSurfaceShaderEnum.BOROSILICATE_GLASS.value,
                "base_color_hex": "#F0F5F7",
                "metallic": 0.0,
                "roughness": 0.05,
                "ior": 1.51,
                "clearcoat": 0.92,
                "subsurface_radius_mm": 1.4,
                "specular_highlight_kelvin": 4400,
            },
        ],
        "shader_presets": [
            (PackshotSurfaceShaderEnum.BRUSHED_TITANIUM, "#8D8B86"),
            (PackshotSurfaceShaderEnum.TRANSLUCENT_AMBER, "#D18B3E"),
            (PackshotSurfaceShaderEnum.BOROSILICATE_GLASS, "#F0F5F7"),
        ],
        "angle_zones": [
            PackshotAngleZoneEnum.FRONT_ORTHO_LABEL.value,
        ],
        "preferred_angle_zone": PackshotAngleZoneEnum.FRONT_ORTHO_LABEL.value,
        "max_scale_drift_target_pct": 2.0,
        "camera_distance_m": 1.05,
        "focal_length_mm": 50.0,
        "specular_kelvin": 4400,
    },
    "kinetic_action": {
        "sku_catalog": [
            {
                "sku_id": "SKU-KIN-01",
                "product_name": "Carbon-Fiber Athletic Wearable & Biometric Rig",
                "width_mm": 122.0,
                "height_mm": 138.0,
                "depth_mm": 285.0,
                "label_zone_width_mm": 84.0,
                "label_zone_height_mm": 42.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
            {
                "sku_id": "SKU-KIN-02",
                "product_name": "Ripstop Aero-Weave Performance Shell",
                "width_mm": 380.0,
                "height_mm": 520.0,
                "depth_mm": 110.0,
                "label_zone_width_mm": 92.0,
                "label_zone_height_mm": 44.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
        ],
        "pbr_shaders": [
            {
                "material_id": "MAT-01-CARBON",
                "shader_preset": PackshotSurfaceShaderEnum.CARBON_WEAVE.value,
                "base_color_hex": "#202329",
                "metallic": 0.18,
                "roughness": 0.34,
                "ior": 1.50,
                "clearcoat": 0.70,
                "subsurface_radius_mm": 0.0,
                "specular_highlight_kelvin": 5600,
            },
            {
                "material_id": "MAT-02-TEXTILE",
                "shader_preset": PackshotSurfaceShaderEnum.SATIN_TEXTILE.value,
                "base_color_hex": "#1E2A38",
                "metallic": 0.0,
                "roughness": 0.56,
                "ior": 1.42,
                "clearcoat": 0.05,
                "subsurface_radius_mm": 0.6,
                "specular_highlight_kelvin": 5600,
            },
            {
                "material_id": "MAT-03-ALUMINUM",
                "shader_preset": PackshotSurfaceShaderEnum.ANODIZED_ALUMINUM.value,
                "base_color_hex": "#9EA5AE",
                "metallic": 0.90,
                "roughness": 0.26,
                "ior": 1.48,
                "clearcoat": 0.20,
                "subsurface_radius_mm": 0.0,
                "specular_highlight_kelvin": 5600,
            },
        ],
        "shader_presets": [
            (PackshotSurfaceShaderEnum.CARBON_WEAVE, "#202329"),
            (PackshotSurfaceShaderEnum.SATIN_TEXTILE, "#1E2A38"),
            (PackshotSurfaceShaderEnum.ANODIZED_ALUMINUM, "#9EA5AE"),
        ],
        "angle_zones": [
            PackshotAngleZoneEnum.THREE_QUARTER_HERO.value,
            PackshotAngleZoneEnum.SILHOUETTE_RIM.value,
            PackshotAngleZoneEnum.MACRO_TEXTURE_DETAIL.value,
        ],
        "preferred_angle_zone": PackshotAngleZoneEnum.THREE_QUARTER_HERO.value,
        "max_scale_drift_target_pct": 4.5,
        "camera_distance_m": 1.35,
        "focal_length_mm": 35.0,
        "specular_kelvin": 5600,
    },
    "tech_hardware": {
        "sku_catalog": [
            {
                "sku_id": "SKU-TECH-01",
                "product_name": "Bead-Blasted Unibody Flagship Compute Device",
                "width_mm": 148.0,
                "height_mm": 74.0,
                "depth_mm": 9.2,
                "label_zone_width_mm": 68.0,
                "label_zone_height_mm": 32.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
            {
                "sku_id": "SKU-TECH-02",
                "product_name": "Sapphire & Borosilicate Optical Sensor Module",
                "width_mm": 44.0,
                "height_mm": 44.0,
                "depth_mm": 12.4,
                "label_zone_width_mm": 32.0,
                "label_zone_height_mm": 28.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
        ],
        "pbr_shaders": [
            {
                "material_id": "MAT-01-ALUMINUM",
                "shader_preset": PackshotSurfaceShaderEnum.ANODIZED_ALUMINUM.value,
                "base_color_hex": "#A2A9B1",
                "metallic": 0.92,
                "roughness": 0.20,
                "ior": 1.52,
                "clearcoat": 0.35,
                "subsurface_radius_mm": 0.0,
                "specular_highlight_kelvin": 5800,
            },
            {
                "material_id": "MAT-02-OPTICS",
                "shader_preset": PackshotSurfaceShaderEnum.BOROSILICATE_GLASS.value,
                "base_color_hex": "#E6F2F5",
                "metallic": 0.0,
                "roughness": 0.12,
                "ior": 1.52,
                "clearcoat": 0.92,
                "subsurface_radius_mm": 1.0,
                "specular_highlight_kelvin": 5800,
            },
            {
                "material_id": "MAT-03-TITANIUM",
                "shader_preset": PackshotSurfaceShaderEnum.BRUSHED_TITANIUM.value,
                "base_color_hex": "#6E737B",
                "metallic": 0.95,
                "roughness": 0.30,
                "ior": 1.54,
                "clearcoat": 0.15,
                "subsurface_radius_mm": 0.0,
                "specular_highlight_kelvin": 5800,
            },
        ],
        "shader_presets": [
            (PackshotSurfaceShaderEnum.ANODIZED_ALUMINUM, "#A2A9B1"),
            (PackshotSurfaceShaderEnum.BOROSILICATE_GLASS, "#E6F2F5"),
            (PackshotSurfaceShaderEnum.BRUSHED_TITANIUM, "#6E737B"),
        ],
        "angle_zones": [
            PackshotAngleZoneEnum.FRONT_ORTHO_LABEL.value,
            PackshotAngleZoneEnum.MACRO_TEXTURE_DETAIL.value,
            PackshotAngleZoneEnum.THREE_QUARTER_HERO.value,
        ],
        "preferred_angle_zone": PackshotAngleZoneEnum.FRONT_ORTHO_LABEL.value,
        "max_scale_drift_target_pct": 3.5,
        "camera_distance_m": 1.15,
        "focal_length_mm": 65.0,
        "specular_kelvin": 5800,
    },
    "architectural_sanctuary": {
        "sku_catalog": [
            {
                "sku_id": "SKU-ARCH-01",
                "product_name": "Sculptural Matte Ceramic Acoustic Luminaire",
                "width_mm": 240.0,
                "height_mm": 165.0,
                "depth_mm": 240.0,
                "label_zone_width_mm": 110.0,
                "label_zone_height_mm": 54.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
            {
                "sku_id": "SKU-ARCH-02",
                "product_name": "Honed Limestone & Brushed Brass Sanctuary Fixture",
                "width_mm": 310.0,
                "height_mm": 98.0,
                "depth_mm": 195.0,
                "label_zone_width_mm": 124.0,
                "label_zone_height_mm": 52.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
        ],
        "pbr_shaders": [
            {
                "material_id": "MAT-01-CERAMIC",
                "shader_preset": PackshotSurfaceShaderEnum.MATTE_CERAMIC.value,
                "base_color_hex": "#DFD9CE",
                "metallic": 0.02,
                "roughness": 0.68,
                "ior": 1.48,
                "clearcoat": 0.08,
                "subsurface_radius_mm": 0.8,
                "specular_highlight_kelvin": 3800,
            },
            {
                "material_id": "MAT-02-TITANIUM",
                "shader_preset": PackshotSurfaceShaderEnum.BRUSHED_TITANIUM.value,
                "base_color_hex": "#878B90",
                "metallic": 0.92,
                "roughness": 0.34,
                "ior": 1.54,
                "clearcoat": 0.10,
                "subsurface_radius_mm": 0.0,
                "specular_highlight_kelvin": 3800,
            },
            {
                "material_id": "MAT-03-TEXTILE",
                "shader_preset": PackshotSurfaceShaderEnum.SATIN_TEXTILE.value,
                "base_color_hex": "#6B675E",
                "metallic": 0.0,
                "roughness": 0.58,
                "ior": 1.42,
                "clearcoat": 0.0,
                "subsurface_radius_mm": 0.6,
                "specular_highlight_kelvin": 3800,
            },
        ],
        "shader_presets": [
            (PackshotSurfaceShaderEnum.MATTE_CERAMIC, "#DFD9CE"),
            (PackshotSurfaceShaderEnum.BRUSHED_TITANIUM, "#878B90"),
            (PackshotSurfaceShaderEnum.SATIN_TEXTILE, "#6B675E"),
        ],
        "angle_zones": [
            PackshotAngleZoneEnum.FRONT_ORTHO_LABEL.value,
            PackshotAngleZoneEnum.THREE_QUARTER_HERO.value,
            PackshotAngleZoneEnum.SILHOUETTE_RIM.value,
        ],
        "preferred_angle_zone": PackshotAngleZoneEnum.FRONT_ORTHO_LABEL.value,
        "max_scale_drift_target_pct": 3.5,
        "camera_distance_m": 1.50,
        "focal_length_mm": 35.0,
        "specular_kelvin": 3800,
    },
}


def get_domain_product_packshot_profile(
    bible_or_domain: Any = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Hero SKU Packshot Geometry, OCR & PBR Look-Dev profile across the 6 archetypes (PM-FEAT-059)."""
    resolved = _normalize_domain_key(
        bible_or_domain if bible_or_domain is not None else "architectural_sanctuary"
    )
    src = _DOMAIN_PRODUCT_PACKSHOT_CALIBRATIONS[resolved]
    return {
        **src,
        "sku_catalog": [dict(item) for item in src["sku_catalog"]],
        "pbr_shaders": [dict(item) for item in src["pbr_shaders"]],
        "shader_presets": list(src["shader_presets"]),
        "angle_zones": list(src["angle_zones"]),
        "domain_archetype": resolved,
    }


# ==============================================================================
# PM-FEAT-060: Commercial Cash-Flow Milestone Billing, PO Ledger & Tax Rebates
# ==============================================================================

_DOMAIN_PRODUCTION_FINANCE_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "jurisdiction": TaxIncentiveJurisdictionEnum.US_CA_FILM_CREDIT,
        "rebate_rate_pct": 20.0,
        "po_schedule_terms": "Net 30 Stage & Precision Rigging",
        "target_gross_margin_pct": 18.0,
        "fx_buffer_pct": 0.0,
        "cpa_audit_fee_rate_pct": 2.5,
        "milestone_reserve_tranche": MilestoneTrancheEnum.AWARD_PRE_PROD_50.value,
        "aicp_grand_total_usd": 365000.0,
        "contingency_pct": 10.0,
        "crew_fallback_usd": 65700.0,
        "equipment_fallback_usd": 46240.0,
        "casting_fallback_usd": 13650.0,
        "location_fallback_usd": 48500.0,
        "vfx_fallback_usd": 18400.0,
        "post_compute_fallback_usd": 34200.0,
        "insurance_misc_fallback_usd": 24800.0,
    },
    "culinary_asmr": {
        "jurisdiction": TaxIncentiveJurisdictionEnum.US_NY_COMMERCIAL,
        "rebate_rate_pct": 20.0,
        "po_schedule_terms": "Net 15 Studio Tabletop",
        "target_gross_margin_pct": 18.0,
        "fx_buffer_pct": 0.0,
        "cpa_audit_fee_rate_pct": 2.5,
        "milestone_reserve_tranche": MilestoneTrancheEnum.AWARD_PRE_PROD_50.value,
        "aicp_grand_total_usd": 205000.0,
        "contingency_pct": 10.0,
        "crew_fallback_usd": 35535.0,
        "equipment_fallback_usd": 23120.0,
        "casting_fallback_usd": 4200.0,
        "location_fallback_usd": 24500.0,
        "vfx_fallback_usd": 4500.0,
        "post_compute_fallback_usd": 21800.0,
        "insurance_misc_fallback_usd": 14900.0,
    },
    "luxury_fashion": {
        "jurisdiction": TaxIncentiveJurisdictionEnum.UK_AVEC_EXPENDITURE,
        "rebate_rate_pct": 25.5,
        "po_schedule_terms": "Net 30 Atelier & UK AVEC",
        "target_gross_margin_pct": 18.0,
        "fx_buffer_pct": 3.5,
        "cpa_audit_fee_rate_pct": 2.5,
        "milestone_reserve_tranche": MilestoneTrancheEnum.AWARD_PRE_PROD_50.value,
        "aicp_grand_total_usd": 375000.0,
        "contingency_pct": 10.0,
        "crew_fallback_usd": 73867.5,
        "equipment_fallback_usd": 36550.0,
        "casting_fallback_usd": 13250.0,
        "location_fallback_usd": 52000.0,
        "vfx_fallback_usd": 14500.0,
        "post_compute_fallback_usd": 36800.0,
        "insurance_misc_fallback_usd": 26500.0,
    },
    "kinetic_action": {
        "jurisdiction": TaxIncentiveJurisdictionEnum.US_GA_ENTERTAINMENT,
        "rebate_rate_pct": 30.0,
        "po_schedule_terms": "Net 15 Stunt & Pyro",
        "target_gross_margin_pct": 18.0,
        "fx_buffer_pct": 0.0,
        "cpa_audit_fee_rate_pct": 2.5,
        "milestone_reserve_tranche": MilestoneTrancheEnum.AWARD_PRE_PROD_50.value,
        "aicp_grand_total_usd": 366000.0,
        "contingency_pct": 10.0,
        "crew_fallback_usd": 62400.0,
        "equipment_fallback_usd": 46240.0,
        "casting_fallback_usd": 13650.0,
        "location_fallback_usd": 44000.0,
        "vfx_fallback_usd": 16200.0,
        "post_compute_fallback_usd": 32400.0,
        "insurance_misc_fallback_usd": 25900.0,
    },
    "tech_hardware": {
        "jurisdiction": TaxIncentiveJurisdictionEnum.US_CA_FILM_CREDIT,
        "rebate_rate_pct": 20.0,
        "po_schedule_terms": "Net 30 Post & USD Finishing",
        "target_gross_margin_pct": 18.0,
        "fx_buffer_pct": 0.0,
        "cpa_audit_fee_rate_pct": 2.5,
        "milestone_reserve_tranche": MilestoneTrancheEnum.ROUGH_CUT_25.value,
        "aicp_grand_total_usd": 285000.0,
        "contingency_pct": 10.0,
        "crew_fallback_usd": 45000.0,
        "equipment_fallback_usd": 34800.0,
        "casting_fallback_usd": 6800.0,
        "location_fallback_usd": 36000.0,
        "vfx_fallback_usd": 22500.0,
        "post_compute_fallback_usd": 29500.0,
        "insurance_misc_fallback_usd": 19400.0,
    },
    "architectural_sanctuary": {
        "jurisdiction": TaxIncentiveJurisdictionEnum.CA_ON_OPSTC,
        "rebate_rate_pct": 21.5,
        "po_schedule_terms": "Net 15 Minimal Crew Architectural",
        "target_gross_margin_pct": 18.0,
        "fx_buffer_pct": 1.5,
        "cpa_audit_fee_rate_pct": 2.5,
        "milestone_reserve_tranche": MilestoneTrancheEnum.FINAL_MASTER_25.value,
        "aicp_grand_total_usd": 240000.0,
        "contingency_pct": 10.0,
        "crew_fallback_usd": 38000.0,
        "equipment_fallback_usd": 26500.0,
        "casting_fallback_usd": 5400.0,
        "location_fallback_usd": 32000.0,
        "vfx_fallback_usd": 7800.0,
        "post_compute_fallback_usd": 24000.0,
        "insurance_misc_fallback_usd": 17200.0,
    },
}


def get_domain_production_finance_profile(
    bible_or_domain: Any = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Commercial Cash-Flow Milestone, PO Encumbrance & Tax-Rebate profile across the 6 archetypes (PM-FEAT-060)."""
    resolved = _normalize_domain_key(
        bible_or_domain if bible_or_domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_PRODUCTION_FINANCE_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


def hydrate_packshot_and_finance_specs(
    bible: MasterProductionBible,
    force: bool = False,
    packshot_profile: Optional[Dict[str, Any]] = None,
    finance_profile: Optional[Dict[str, Any]] = None,
) -> MasterProductionBible:
    """Compile and attach master and per-scene Product Packshot Look-Dev (PM-FEAT-059) and Production Finance/Rebate (PM-FEAT-060) specs."""
    arch = _normalize_domain_key(bible)
    resolved_pk = packshot_profile or get_domain_product_packshot_profile(arch)
    resolved_fin = finance_profile or get_domain_production_finance_profile(arch)

    existing_pk = getattr(bible, "master_product_packshot", None)
    if force or existing_pk is None or not getattr(existing_pk, "scene_locks", None):
        try:
            from omni_director.tools.product_packshot_lookdev import compile_product_packshot_manifest

            bible.master_product_packshot = compile_product_packshot_manifest(
                bible,
                domain_profile=resolved_pk,
            )
        except ImportError:
            pass

    master_pk = getattr(bible, "master_product_packshot", None)
    pk_list = list(getattr(master_pk, "scene_locks", None) or []) if master_pk is not None else []
    pk_by_sc = {str(getattr(sp, "scene_id", "") or ""): sp for sp in pk_list}

    scenes = list(getattr(bible, "scenes", None) or [])
    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        sc_id = f"SC{sc_idx:02d}"
        if (force or not getattr(scene, "packshot_lock_spec", None)) and master_pk is not None:
            matched_pk = pk_by_sc.get(sc_id)
            if matched_pk is None and len(pk_list) >= idx:
                matched_pk = pk_list[idx - 1]
            if matched_pk is not None:
                scene.packshot_lock_spec = matched_pk.model_copy(deep=True)

    existing_fin = getattr(bible, "master_production_finance", None)
    if force or existing_fin is None or not getattr(existing_fin, "scene_allocations", None):
        try:
            from omni_director.tools.production_finance_rebates import compile_production_finance_manifest

            bible.master_production_finance = compile_production_finance_manifest(
                bible,
                domain_profile=resolved_fin,
            )
        except ImportError:
            pass

    master_fin = getattr(bible, "master_production_finance", None)
    fin_list = list(getattr(master_fin, "scene_allocations", None) or []) if master_fin is not None else []
    fin_by_sc = {str(getattr(sp, "scene_id", "") or ""): sp for sp in fin_list}

    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        sc_id = f"SC{sc_idx:02d}"
        if (force or not getattr(scene, "finance_allocation_spec", None)) and master_fin is not None:
            matched_fin = fin_by_sc.get(sc_id)
            if matched_fin is None and len(fin_list) >= idx:
                matched_fin = fin_list[idx - 1]
            if matched_fin is not None:
                scene.finance_allocation_spec = matched_fin.model_copy(deep=True)

    return bible


# ==============================================================================
# PM-FEAT-061: Stunt Rigging, Practical SFX Physics & Precision Action Choreography
# ==============================================================================

_DOMAIN_STUNT_SFX_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "discipline": StuntDisciplineEnum.PRECISION_DRIVING,
        "vehicle_speed_kmh": 65.0,
        "surface_friction_mu": 0.42,
        "reaction_sec": 0.25,
        "perimeter_setback_m": 68.0,
        "rated_breaking_strength_kn": 95.0,
        "dynamic_load_kg": 320.0,
        "arrest_g_factor": 2.0,
        "haze_mg_m3": 0.80,
        "sync_tolerance_ms": 10.0,
        "trigger_mode": PracticalSfxTriggerModeEnum.SMPTE_TIMECODE_PULSE,
        "effect_type": "Russian-arm pursuit wetdown tire spray & hydraulic camera-car sync",
        "anchor_point_label": "RUSSIAN-ARM-GANTRY-A1 (Certified Steel Boom Mount)",
        "exclusion_radius_m": 68.0,
        "requires_stunt_coi_rider": True,
        "min_wll_target_x": 12.0,
        "max_haze_target_mg_m3": 1.5,
        "barrier_setback_multiplier": 1.5,
    },
    "culinary_asmr": {
        "discipline": StuntDisciplineEnum.TABLETOP_FLUID_RIG,
        "vehicle_speed_kmh": 0.0,
        "surface_friction_mu": 0.70,
        "reaction_sec": 0.25,
        "perimeter_setback_m": 4.0,
        "rated_breaking_strength_kn": 22.0,
        "dynamic_load_kg": 35.0,
        "arrest_g_factor": 2.0,
        "haze_mg_m3": 0.35,
        "sync_tolerance_ms": 8.0,
        "trigger_mode": PracticalSfxTriggerModeEnum.PNEUMATIC_SOLENOID,
        "effect_type": "Pneumatic precision drop/pour solenoid & high-speed shutter steam sync",
        "anchor_point_label": "TABLETOP-FLUID-RIG-B1 (Speed-Rail Overhead Grid)",
        "exclusion_radius_m": 3.5,
        "requires_stunt_coi_rider": False,
        "min_wll_target_x": 10.0,
        "max_haze_target_mg_m3": 0.5,
        "max_sync_tolerance_target_ms": 8.0,
    },
    "luxury_fashion": {
        "discipline": StuntDisciplineEnum.ATMOSPHERIC_WIND_HAZE,
        "vehicle_speed_kmh": 0.0,
        "surface_friction_mu": 0.70,
        "reaction_sec": 0.25,
        "perimeter_setback_m": 5.0,
        "rated_breaking_strength_kn": 32.0,
        "dynamic_load_kg": 65.0,
        "arrest_g_factor": 2.0,
        "haze_mg_m3": 1.00,
        "sync_tolerance_ms": 12.0,
        "trigger_mode": PracticalSfxTriggerModeEnum.DMX_RELAY,
        "effect_type": "Laminar 6.5 m/s silk wind turbine, optical water-tank slab load & fine MDG glycol haze",
        "anchor_point_label": "ATELIER-GRID-C2 (Rated Box-Truss & Water-Tank Slab Load)",
        "exclusion_radius_m": 4.5,
        "requires_stunt_coi_rider": False,
        "min_wll_target_x": 10.0,
        "max_haze_target_mg_m3": 1.8,
        "laminar_wind_speed_ms": 6.5,
        "water_tank_slab_load_kg_m2": 280.0,
    },
    "kinetic_action": {
        "discipline": StuntDisciplineEnum.WIRE_RIGGING_STUNT,
        "vehicle_speed_kmh": 0.0,
        "surface_friction_mu": 0.72,
        "reaction_sec": 0.25,
        "perimeter_setback_m": 6.0,
        "rated_breaking_strength_kn": 65.0,
        "dynamic_load_kg": 180.0,
        "arrest_g_factor": 2.5,
        "haze_mg_m3": 0.90,
        "sync_tolerance_ms": 10.0,
        "trigger_mode": PracticalSfxTriggerModeEnum.MANUAL_DEADMAN_SWITCH,
        "effect_type": "ANSI E1.6 performer wire descender (2.5G arrest) & cold-spark pyro (>=4.5m clearance)",
        "anchor_point_label": "ANSI-E1.6-FLY-RIG-D1 (Dual-Shackle Rated Bridle)",
        "exclusion_radius_m": 6.0,
        "requires_stunt_coi_rider": True,
        "min_wll_target_x": 12.0,
        "max_haze_target_mg_m3": 1.5,
        "cold_spark_pyro_clearance_m": 4.5,
    },
    "tech_hardware": {
        "discipline": StuntDisciplineEnum.PNEUMATIC_ESD_BENCH,
        "vehicle_speed_kmh": 0.0,
        "surface_friction_mu": 0.75,
        "reaction_sec": 0.25,
        "perimeter_setback_m": 4.0,
        "rated_breaking_strength_kn": 25.0,
        "dynamic_load_kg": 40.0,
        "arrest_g_factor": 2.0,
        "haze_mg_m3": 0.0,
        "sync_tolerance_ms": 6.0,
        "trigger_mode": PracticalSfxTriggerModeEnum.PNEUMATIC_SOLENOID,
        "effect_type": "Vibration-isolated pneumatic actuator, ESD grounding & Class-1 eye-safe optical interlock",
        "anchor_point_label": "CLEANROOM-ESD-BENCH-E1 (Grounded Vibration-Isolated Gantry)",
        "exclusion_radius_m": 3.5,
        "requires_stunt_coi_rider": False,
        "min_wll_target_x": 10.0,
        "max_haze_target_mg_m3": 0.0,
        "esd_grounding_required": True,
        "class1_optical_interlock": True,
    },
    "architectural_sanctuary": {
        "discipline": StuntDisciplineEnum.STRUCTURAL_WATER_WEATHER,
        "vehicle_speed_kmh": 0.0,
        "surface_friction_mu": 0.68,
        "reaction_sec": 0.25,
        "perimeter_setback_m": 6.0,
        "rated_breaking_strength_kn": 48.0,
        "dynamic_load_kg": 110.0,
        "arrest_g_factor": 2.0,
        "haze_mg_m3": 0.60,
        "sync_tolerance_ms": 12.0,
        "trigger_mode": PracticalSfxTriggerModeEnum.DMX_RELAY,
        "effect_type": "Practical rain-tower (45 L/min, slab <= 300 kg/m2) & solar bounce gust cutoff <= 28 km/h",
        "anchor_point_label": "RAIN-TOWER-F1 (Ballasted Truss Span <= 300 kg/m2)",
        "exclusion_radius_m": 6.0,
        "requires_stunt_coi_rider": False,
        "min_wll_target_x": 10.0,
        "max_haze_target_mg_m3": 1.2,
        "rain_tower_flow_l_min": 45.0,
        "slab_load_limit_kg_m2": 300.0,
        "wind_gust_cutoff_kmh": 28.0,
    },
}


def get_domain_stunt_sfx_profile(
    domain: Any = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Stunt Rigging, Practical SFX Physics & OSHA/ANSI WLL profile across the 6 archetypes (PM-FEAT-061)."""
    resolved = _normalize_domain_key(
        domain if domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_STUNT_SFX_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-062: Creative Attention, Visual Saliency & ABCD Hook-Retention Pre-Testing
# ==============================================================================

_DOMAIN_ATTENTION_SALIENCY_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "platform_benchmark": AttentionPlatformBenchmarkEnum.YOUTUBE_ABCD,
        "secondary_platform_benchmark": AttentionPlatformBenchmarkEnum.CTV_LIVING_ROOM,
        "primary_zone": SaliencyFocusZoneEnum.KINETIC_ACTION_VECTOR,
        "end_zone": SaliencyFocusZoneEnum.HERO_SKU_PACKSHOT,
        "contrast_delta": 0.86,
        "motion_energy": 0.85,
        "audio_onset_sec": 0.20,
        "brand_entry_sec": 1.40,
        "brand_fixation_pct": 32.5,
        "super_word_count": 4,
        "active_focal_zones": 2,
        "contrast_ratio": 7.5,
        "base_focal_xy": (0.50, 0.46),
        "min_hook_target": 86.0,
        "min_brand_fixation_target_pct": 26.0,
        "max_clutter_target": 58.0,
        "max_saccade_target_mode_a": 0.45,
        "max_saccade_target_mode_b": 0.25,
    },
    "culinary_asmr": {
        "platform_benchmark": AttentionPlatformBenchmarkEnum.TIKTOK_REELS_9X16,
        "primary_zone": SaliencyFocusZoneEnum.HERO_SKU_PACKSHOT,
        "end_zone": SaliencyFocusZoneEnum.HERO_SKU_PACKSHOT,
        "contrast_delta": 0.84,
        "motion_energy": 0.72,
        "audio_onset_sec": 0.15,
        "brand_entry_sec": 1.20,
        "brand_fixation_pct": 36.0,
        "super_word_count": 3,
        "active_focal_zones": 2,
        "contrast_ratio": 7.2,
        "base_focal_xy": (0.50, 0.48),
        "min_hook_target": 82.0,
        "max_audio_onset_target_sec": 0.35,
        "min_brand_fixation_target_pct": 32.0,
        "max_clutter_target": 45.0,
        "max_saccade_target_mode_a": 0.45,
        "max_saccade_target_mode_b": 0.25,
    },
    "luxury_fashion": {
        "platform_benchmark": AttentionPlatformBenchmarkEnum.META_FEED_4X5,
        "primary_zone": SaliencyFocusZoneEnum.TALENT_GAZE_FACE,
        "end_zone": SaliencyFocusZoneEnum.HERO_SKU_PACKSHOT,
        "contrast_delta": 0.82,
        "motion_energy": 0.68,
        "audio_onset_sec": 0.25,
        "brand_entry_sec": 1.60,
        "brand_fixation_pct": 31.0,
        "super_word_count": 3,
        "active_focal_zones": 2,
        "contrast_ratio": 6.8,
        "base_focal_xy": (0.48, 0.42),
        "min_hook_target": 80.0,
        "min_brand_fixation_target_pct": 24.0,
        "max_clutter_target": 42.0,
        "max_saccade_target_mode_a": 0.45,
        "max_saccade_target_mode_b": 0.25,
    },
    "kinetic_action": {
        "platform_benchmark": AttentionPlatformBenchmarkEnum.YOUTUBE_ABCD,
        "primary_zone": SaliencyFocusZoneEnum.KINETIC_ACTION_VECTOR,
        "end_zone": SaliencyFocusZoneEnum.TYPOGRAPHY_CTA_SUPER,
        "contrast_delta": 0.88,
        "motion_energy": 0.90,
        "audio_onset_sec": 0.18,
        "brand_entry_sec": 1.50,
        "brand_fixation_pct": 29.5,
        "super_word_count": 4,
        "active_focal_zones": 2,
        "contrast_ratio": 7.8,
        "base_focal_xy": (0.52, 0.45),
        "min_hook_target": 88.0,
        "min_brand_fixation_target_pct": 24.0,
        "max_clutter_target": 62.0,
        "max_saccade_target_mode_a": 0.40,
        "max_saccade_target_mode_b": 0.25,
    },
    "tech_hardware": {
        "platform_benchmark": AttentionPlatformBenchmarkEnum.YOUTUBE_ABCD,
        "primary_zone": SaliencyFocusZoneEnum.HERO_SKU_PACKSHOT,
        "end_zone": SaliencyFocusZoneEnum.HERO_SKU_PACKSHOT,
        "contrast_delta": 0.87,
        "motion_energy": 0.74,
        "audio_onset_sec": 0.20,
        "brand_entry_sec": 1.10,
        "brand_fixation_pct": 38.0,
        "super_word_count": 4,
        "active_focal_zones": 2,
        "contrast_ratio": 8.2,
        "base_focal_xy": (0.50, 0.47),
        "min_hook_target": 84.0,
        "min_brand_fixation_target_pct": 30.0,
        "max_clutter_target": 50.0,
        "max_saccade_target_mode_a": 0.45,
        "max_saccade_target_mode_b": 0.25,
    },
    "architectural_sanctuary": {
        "platform_benchmark": AttentionPlatformBenchmarkEnum.CINEMA_PREROLL,
        "primary_zone": SaliencyFocusZoneEnum.ARCHITECTURAL_VANISHING_POINT,
        "end_zone": SaliencyFocusZoneEnum.HERO_SKU_PACKSHOT,
        "contrast_delta": 0.79,
        "motion_energy": 0.62,
        "audio_onset_sec": 0.30,
        "brand_entry_sec": 1.80,
        "brand_fixation_pct": 28.5,
        "super_word_count": 2,
        "active_focal_zones": 2,
        "contrast_ratio": 7.0,
        "base_focal_xy": (0.50, 0.46),
        "min_hook_target": 78.0,
        "min_brand_fixation_target_pct": 25.0,
        "max_clutter_target": 38.0,
        "max_saccade_target_mode_a": 0.45,
        "max_saccade_target_mode_b": 0.25,
    },
}


def get_domain_attention_saliency_profile(
    domain: Any = "architectural_sanctuary",
) -> Dict[str, Any]:
    """Retrieve calibrated Creative Attention, Visual Saliency & ABCD Hook-Retention profile across the 6 archetypes (PM-FEAT-062)."""
    resolved = _normalize_domain_key(
        domain if domain is not None else "architectural_sanctuary"
    )
    out = dict(_DOMAIN_ATTENTION_SALIENCY_CALIBRATIONS[resolved])
    out["domain_archetype"] = resolved
    return out


def hydrate_stunt_sfx_and_attention_specs(
    bible: MasterProductionBible,
    force: bool = False,
    stunt_sfx_profile: Optional[Dict[str, Any]] = None,
    attention_saliency_profile: Optional[Dict[str, Any]] = None,
) -> MasterProductionBible:
    """Compile and attach master and per-scene Stunt/Practical SFX Physics (PM-FEAT-061) and Creative Attention/Saliency QA (PM-FEAT-062) specs."""
    arch = _normalize_domain_key(bible)
    resolved_stunt = stunt_sfx_profile or get_domain_stunt_sfx_profile(arch)
    resolved_attn = attention_saliency_profile or get_domain_attention_saliency_profile(arch)

    existing_stunt = getattr(bible, "master_stunt_sfx", None)
    if force or existing_stunt is None or not getattr(existing_stunt, "scene_specs", None):
        try:
            from omni_director.tools.stunt_sfx_choreography import compile_stunt_sfx_manifest

            bible.master_stunt_sfx = compile_stunt_sfx_manifest(
                bible,
                domain_profile=resolved_stunt,
            )
        except ImportError:
            pass

    master_stunt = getattr(bible, "master_stunt_sfx", None)
    stunt_list = list(getattr(master_stunt, "scene_specs", None) or []) if master_stunt is not None else []
    stunt_by_num = {int(getattr(sp, "scene_number", 0) or 0): sp for sp in stunt_list}

    scenes = list(getattr(bible, "scenes", None) or [])
    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if (force or not getattr(scene, "stunt_sfx_spec", None)) and master_stunt is not None:
            matched_stunt = stunt_by_num.get(sc_idx)
            if matched_stunt is None and len(stunt_list) >= idx:
                matched_stunt = stunt_list[idx - 1]
            if matched_stunt is not None:
                scene.stunt_sfx_spec = matched_stunt.model_copy(deep=True)

    existing_attn = getattr(bible, "master_attention_saliency", None)
    if force or existing_attn is None or not getattr(existing_attn, "scene_specs", None):
        try:
            from omni_director.tools.attention_saliency_qa import compile_attention_saliency_manifest

            bible.master_attention_saliency = compile_attention_saliency_manifest(
                bible,
                domain_profile=resolved_attn,
            )
        except ImportError:
            pass

    master_attn = getattr(bible, "master_attention_saliency", None)
    attn_list = list(getattr(master_attn, "scene_specs", None) or []) if master_attn is not None else []
    attn_by_num = {int(getattr(sp, "scene_number", 0) or 0): sp for sp in attn_list}

    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if (force or not getattr(scene, "attention_saliency_spec", None)) and master_attn is not None:
            matched_attn = attn_by_num.get(sc_idx)
            if matched_attn is None and len(attn_list) >= idx:
                matched_attn = attn_list[idx - 1]
            if matched_attn is not None:
                scene.attention_saliency_spec = matched_attn.model_copy(deep=True)

    return bible


# ==============================================================================
# PM-FEAT-063: Nano Banana Multi-Layer Storyboard Decomposition & Parallax Engine
# ==============================================================================

_DOMAIN_STORYBOARD_LAYERS_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "image_model_ref": "gemini-3-pro-image",
        "lateral_camera_travel_m": 0.95,
        "focal_length_mm": 35.0,
        "sensor_width_mm": 36.0,
        "contrast_ratio": 7.4,
        "base_halo_pct": 0.75,
        "base_feather_px": 1.0,
        "z_planes": {
            StoryboardLayerRoleEnum.SKY_BACKDROP: (45.0, 0.12),
            StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: (14.0, 0.45),
            StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: (4.8, 1.00),
            StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: (2.8, 1.25),
            StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: (1.2, 1.55),
        },
        "hero_bbox": (0.34, 0.24, 0.32, 0.44),
        "sku_bbox": (0.38, 0.34, 0.24, 0.32),
        "palette_fallback": ["#0B1020", "#1E293B", "#38BDF8", "#F97316", "#E2E8F0"],
        "min_alpha_target": 85.0,
        "max_halo_target_pct": 2.5,
        "max_parallax_target_mode_a": 14.0,
        "max_parallax_target_mode_b": 7.5,
    },
    "culinary_asmr": {
        "image_model_ref": "gemini-3-pro-image",
        "lateral_camera_travel_m": 0.22,
        "focal_length_mm": 50.0,
        "sensor_width_mm": 36.0,
        "contrast_ratio": 7.0,
        "base_halo_pct": 0.65,
        "base_feather_px": 0.8,
        "z_planes": {
            StoryboardLayerRoleEnum.SKY_BACKDROP: (12.0, 0.15),
            StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: (4.5, 0.50),
            StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: (2.2, 1.00),
            StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: (1.35, 1.20),
            StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: (0.65, 1.45),
        },
        "hero_bbox": (0.35, 0.22, 0.30, 0.46),
        "sku_bbox": (0.37, 0.30, 0.26, 0.36),
        "palette_fallback": ["#1C130E", "#3B281E", "#D97706", "#F59E0B", "#FEF3C7"],
        "min_alpha_target": 85.0,
        "max_halo_target_pct": 2.5,
        "max_parallax_target_mode_a": 14.0,
        "max_parallax_target_mode_b": 7.5,
    },
    "luxury_fashion": {
        "image_model_ref": "gemini-3-pro-image",
        "lateral_camera_travel_m": 0.48,
        "focal_length_mm": 50.0,
        "sensor_width_mm": 36.0,
        "contrast_ratio": 6.8,
        "base_halo_pct": 0.70,
        "base_feather_px": 1.1,
        "z_planes": {
            StoryboardLayerRoleEnum.SKY_BACKDROP: (28.0, 0.14),
            StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: (9.5, 0.48),
            StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: (3.8, 1.00),
            StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: (2.3, 1.22),
            StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: (1.0, 1.50),
        },
        "hero_bbox": (0.36, 0.18, 0.28, 0.52),
        "sku_bbox": (0.40, 0.32, 0.20, 0.32),
        "palette_fallback": ["#141016", "#2E2233", "#C084FC", "#F4D03F", "#F8FAFC"],
        "min_alpha_target": 85.0,
        "max_halo_target_pct": 2.5,
        "max_parallax_target_mode_a": 14.0,
        "max_parallax_target_mode_b": 7.5,
    },
    "kinetic_action": {
        "image_model_ref": "gemini-3-pro-image",
        "lateral_camera_travel_m": 0.85,
        "focal_length_mm": 28.0,
        "sensor_width_mm": 36.0,
        "contrast_ratio": 7.6,
        "base_halo_pct": 0.85,
        "base_feather_px": 1.0,
        "z_planes": {
            StoryboardLayerRoleEnum.SKY_BACKDROP: (40.0, 0.15),
            StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: (12.0, 0.50),
            StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: (4.2, 1.00),
            StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: (2.5, 1.25),
            StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: (1.1, 1.60),
        },
        "hero_bbox": (0.33, 0.20, 0.34, 0.48),
        "sku_bbox": (0.38, 0.30, 0.24, 0.34),
        "palette_fallback": ["#0F172A", "#1E293B", "#EF4444", "#F59E0B", "#E2E8F0"],
        "min_alpha_target": 85.0,
        "max_halo_target_pct": 2.5,
        "max_parallax_target_mode_a": 14.0,
        "max_parallax_target_mode_b": 7.5,
    },
    "tech_hardware": {
        "image_model_ref": "gemini-3-pro-image",
        "lateral_camera_travel_m": 0.32,
        "focal_length_mm": 50.0,
        "sensor_width_mm": 36.0,
        "contrast_ratio": 8.0,
        "base_halo_pct": 0.55,
        "base_feather_px": 0.75,
        "z_planes": {
            StoryboardLayerRoleEnum.SKY_BACKDROP: (16.0, 0.12),
            StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: (5.8, 0.46),
            StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: (2.6, 1.00),
            StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: (1.55, 1.20),
            StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: (0.75, 1.45),
        },
        "hero_bbox": (0.35, 0.24, 0.30, 0.42),
        "sku_bbox": (0.36, 0.28, 0.28, 0.36),
        "palette_fallback": ["#090D16", "#162033", "#06B6D4", "#818CF8", "#F1F5F9"],
        "min_alpha_target": 85.0,
        "max_halo_target_pct": 2.5,
        "max_parallax_target_mode_a": 14.0,
        "max_parallax_target_mode_b": 7.5,
    },
    "architectural_sanctuary": {
        "image_model_ref": "gemini-3-pro-image",
        "lateral_camera_travel_m": 0.55,
        "focal_length_mm": 35.0,
        "sensor_width_mm": 36.0,
        "contrast_ratio": 6.6,
        "base_halo_pct": 0.72,
        "base_feather_px": 1.0,
        "z_planes": {
            StoryboardLayerRoleEnum.SKY_BACKDROP: (50.0, 0.10),
            StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: (15.0, 0.42),
            StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: (4.6, 1.00),
            StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: (2.7, 1.22),
            StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: (1.15, 1.50),
        },
        "hero_bbox": (0.35, 0.22, 0.30, 0.46),
        "sku_bbox": (0.39, 0.32, 0.22, 0.32),
        "palette_fallback": ["#0E1726", "#243447", "#38BDF8", "#D4AF37", "#E5E7EB"],
        "min_alpha_target": 85.0,
        "max_halo_target_pct": 2.5,
        "max_parallax_target_mode_a": 14.0,
        "max_parallax_target_mode_b": 7.5,
    },
    "general": {
        "image_model_ref": "gemini-3-pro-image",
        "lateral_camera_travel_m": 0.45,
        "focal_length_mm": 40.0,
        "sensor_width_mm": 36.0,
        "contrast_ratio": 7.0,
        "base_halo_pct": 0.70,
        "base_feather_px": 0.95,
        "z_planes": {
            StoryboardLayerRoleEnum.SKY_BACKDROP: (32.0, 0.12),
            StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: (10.5, 0.46),
            StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: (3.6, 1.00),
            StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: (2.1, 1.22),
            StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: (0.95, 1.50),
        },
        "hero_bbox": (0.35, 0.22, 0.30, 0.46),
        "sku_bbox": (0.38, 0.31, 0.24, 0.34),
        "palette_fallback": ["#0F172A", "#1E293B", "#38BDF8", "#F59E0B", "#F8FAFC"],
        "min_alpha_target": 85.0,
        "max_halo_target_pct": 2.5,
        "max_parallax_target_mode_a": 14.0,
        "max_parallax_target_mode_b": 7.5,
    },
}


def get_domain_storyboard_layers_profile(
    domain_or_bible: Any = "general",
) -> Dict[str, Any]:
    """Retrieve calibrated Multi-Layer Storyboard Decomposition & Z-Plane Parallax profile across the 6 archetypes + general default (PM-FEAT-063)."""
    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "general"
    else:
        resolved = _normalize_domain_key(
            domain_or_bible if domain_or_bible is not None else "architectural_sanctuary"
        )
    src = _DOMAIN_STORYBOARD_LAYERS_CALIBRATIONS.get(
        resolved, _DOMAIN_STORYBOARD_LAYERS_CALIBRATIONS["general"]
    )
    out = dict(src)
    out["z_planes"] = dict(src["z_planes"])
    out["palette_fallback"] = list(src["palette_fallback"])
    out["domain_archetype"] = resolved
    return out


# ==============================================================================
# PM-FEAT-064: Post-Production Critical-Path (CPM) Finishing Schedule & Air-Date Engine
# ==============================================================================

_DOMAIN_POST_SCHEDULE_CALIBRATIONS: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "target_window_hours": 168.0,
        "domain_concurrency": 3,
        "aicp_post_budget_fallback_usd": 39520.0,
        "base_vfx_hours": 36.0,
        "base_color_hours": 14.0,
        "base_audio_hours": 12.0,
        "base_gfx_hours": 10.0,
        "shoot_wrap_iso": "2026-06-01T18:00:00Z",
        "min_safe_buffer_hours": 24.0,
        "mode_b_vfx_concurrency": 1,
        "mode_b_color_buffer_multiplier": 1.25,
        "suite_rates": {
            PostSuiteTypeEnum.OFFLINE_EDIT_BAY: 120.0,
            PostSuiteTypeEnum.VFX_FARM_COMP: 185.0,
            PostSuiteTypeEnum.COLOR_HDR_SUITE: 260.0,
            PostSuiteTypeEnum.ATMOS_MIX_STAGE: 220.0,
            PostSuiteTypeEnum.ONLINE_CONFORM_QC: 195.0,
            PostSuiteTypeEnum.LEGAL_CLEARCAST_GATE: 95.0,
            PostSuiteTypeEnum.TRAFFICKING_MASTERING: 135.0,
        },
    },
    "culinary_asmr": {
        "target_window_hours": 144.0,
        "domain_concurrency": 2,
        "aicp_post_budget_fallback_usd": 14820.0,
        "base_vfx_hours": 14.0,
        "base_color_hours": 10.0,
        "base_audio_hours": 12.0,
        "base_gfx_hours": 8.0,
        "shoot_wrap_iso": "2026-06-01T18:00:00Z",
        "min_safe_buffer_hours": 24.0,
        "mode_b_vfx_concurrency": 1,
        "mode_b_color_buffer_multiplier": 1.25,
        "suite_rates": {
            PostSuiteTypeEnum.OFFLINE_EDIT_BAY: 65.0,
            PostSuiteTypeEnum.VFX_FARM_COMP: 95.0,
            PostSuiteTypeEnum.COLOR_HDR_SUITE: 130.0,
            PostSuiteTypeEnum.ATMOS_MIX_STAGE: 115.0,
            PostSuiteTypeEnum.ONLINE_CONFORM_QC: 105.0,
            PostSuiteTypeEnum.LEGAL_CLEARCAST_GATE: 55.0,
            PostSuiteTypeEnum.TRAFFICKING_MASTERING: 75.0,
        },
    },
    "luxury_fashion": {
        "target_window_hours": 156.0,
        "domain_concurrency": 2,
        "aicp_post_budget_fallback_usd": 24700.0,
        "base_vfx_hours": 22.0,
        "base_color_hours": 14.0,
        "base_audio_hours": 10.0,
        "base_gfx_hours": 8.0,
        "shoot_wrap_iso": "2026-06-01T18:00:00Z",
        "min_safe_buffer_hours": 24.0,
        "mode_b_vfx_concurrency": 1,
        "mode_b_color_buffer_multiplier": 1.25,
        "suite_rates": {
            PostSuiteTypeEnum.OFFLINE_EDIT_BAY: 90.0,
            PostSuiteTypeEnum.VFX_FARM_COMP: 135.0,
            PostSuiteTypeEnum.COLOR_HDR_SUITE: 195.0,
            PostSuiteTypeEnum.ATMOS_MIX_STAGE: 155.0,
            PostSuiteTypeEnum.ONLINE_CONFORM_QC: 145.0,
            PostSuiteTypeEnum.LEGAL_CLEARCAST_GATE: 75.0,
            PostSuiteTypeEnum.TRAFFICKING_MASTERING: 105.0,
        },
    },
    "kinetic_action": {
        "target_window_hours": 168.0,
        "domain_concurrency": 3,
        "aicp_post_budget_fallback_usd": 32110.0,
        "base_vfx_hours": 32.0,
        "base_color_hours": 12.0,
        "base_audio_hours": 14.0,
        "base_gfx_hours": 10.0,
        "shoot_wrap_iso": "2026-06-01T18:00:00Z",
        "min_safe_buffer_hours": 24.0,
        "mode_b_vfx_concurrency": 1,
        "mode_b_color_buffer_multiplier": 1.25,
        "suite_rates": {
            PostSuiteTypeEnum.OFFLINE_EDIT_BAY: 105.0,
            PostSuiteTypeEnum.VFX_FARM_COMP: 165.0,
            PostSuiteTypeEnum.COLOR_HDR_SUITE: 215.0,
            PostSuiteTypeEnum.ATMOS_MIX_STAGE: 190.0,
            PostSuiteTypeEnum.ONLINE_CONFORM_QC: 170.0,
            PostSuiteTypeEnum.LEGAL_CLEARCAST_GATE: 85.0,
            PostSuiteTypeEnum.TRAFFICKING_MASTERING: 115.0,
        },
    },
    "tech_hardware": {
        "target_window_hours": 156.0,
        "domain_concurrency": 2,
        "aicp_post_budget_fallback_usd": 23465.0,
        "base_vfx_hours": 24.0,
        "base_color_hours": 12.0,
        "base_audio_hours": 10.0,
        "base_gfx_hours": 12.0,
        "shoot_wrap_iso": "2026-06-01T18:00:00Z",
        "min_safe_buffer_hours": 24.0,
        "mode_b_vfx_concurrency": 1,
        "mode_b_color_buffer_multiplier": 1.25,
        "suite_rates": {
            PostSuiteTypeEnum.OFFLINE_EDIT_BAY: 85.0,
            PostSuiteTypeEnum.VFX_FARM_COMP: 135.0,
            PostSuiteTypeEnum.COLOR_HDR_SUITE: 180.0,
            PostSuiteTypeEnum.ATMOS_MIX_STAGE: 150.0,
            PostSuiteTypeEnum.ONLINE_CONFORM_QC: 140.0,
            PostSuiteTypeEnum.LEGAL_CLEARCAST_GATE: 75.0,
            PostSuiteTypeEnum.TRAFFICKING_MASTERING: 100.0,
        },
    },
    "architectural_sanctuary": {
        "target_window_hours": 144.0,
        "domain_concurrency": 2,
        "aicp_post_budget_fallback_usd": 17290.0,
        "base_vfx_hours": 16.0,
        "base_color_hours": 12.0,
        "base_audio_hours": 10.0,
        "base_gfx_hours": 8.0,
        "shoot_wrap_iso": "2026-06-01T18:00:00Z",
        "min_safe_buffer_hours": 24.0,
        "mode_b_vfx_concurrency": 1,
        "mode_b_color_buffer_multiplier": 1.25,
        "suite_rates": {
            PostSuiteTypeEnum.OFFLINE_EDIT_BAY: 70.0,
            PostSuiteTypeEnum.VFX_FARM_COMP: 105.0,
            PostSuiteTypeEnum.COLOR_HDR_SUITE: 145.0,
            PostSuiteTypeEnum.ATMOS_MIX_STAGE: 125.0,
            PostSuiteTypeEnum.ONLINE_CONFORM_QC: 115.0,
            PostSuiteTypeEnum.LEGAL_CLEARCAST_GATE: 60.0,
            PostSuiteTypeEnum.TRAFFICKING_MASTERING: 80.0,
        },
    },
    "general": {
        "target_window_hours": 156.0,
        "domain_concurrency": 2,
        "aicp_post_budget_fallback_usd": 22000.0,
        "base_vfx_hours": 20.0,
        "base_color_hours": 12.0,
        "base_audio_hours": 10.0,
        "base_gfx_hours": 8.0,
        "shoot_wrap_iso": "2026-06-01T18:00:00Z",
        "min_safe_buffer_hours": 24.0,
        "mode_b_vfx_concurrency": 1,
        "mode_b_color_buffer_multiplier": 1.25,
        "suite_rates": {
            PostSuiteTypeEnum.OFFLINE_EDIT_BAY: 80.0,
            PostSuiteTypeEnum.VFX_FARM_COMP: 125.0,
            PostSuiteTypeEnum.COLOR_HDR_SUITE: 170.0,
            PostSuiteTypeEnum.ATMOS_MIX_STAGE: 145.0,
            PostSuiteTypeEnum.ONLINE_CONFORM_QC: 135.0,
            PostSuiteTypeEnum.LEGAL_CLEARCAST_GATE: 70.0,
            PostSuiteTypeEnum.TRAFFICKING_MASTERING: 95.0,
        },
    },
}


def get_domain_post_schedule_profile(
    domain_or_bible: Any = "general",
) -> Dict[str, Any]:
    """Retrieve calibrated Post-Production CPM Finishing Schedule & Suite Booking profile across the 6 archetypes + general default (PM-FEAT-064)."""
    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "general"
    else:
        resolved = _normalize_domain_key(
            domain_or_bible if domain_or_bible is not None else "architectural_sanctuary"
        )
    src = _DOMAIN_POST_SCHEDULE_CALIBRATIONS.get(
        resolved, _DOMAIN_POST_SCHEDULE_CALIBRATIONS["general"]
    )
    out = dict(src)
    out["suite_rates"] = dict(src["suite_rates"])
    out["domain_archetype"] = resolved
    return out


def hydrate_storyboard_layers_and_post_cpm_specs(
    bible: MasterProductionBible,
    force: bool = False,
    storyboard_layers_profile: Optional[Dict[str, Any]] = None,
    post_schedule_profile: Optional[Dict[str, Any]] = None,
) -> MasterProductionBible:
    """Compile and attach master and per-scene Multi-Layer Storyboard Decomposition (PM-FEAT-063) and Post-Production CPM Finishing Schedule (PM-FEAT-064) specs."""
    arch = _normalize_domain_key(bible)
    resolved_layers = storyboard_layers_profile or get_domain_storyboard_layers_profile(arch)
    resolved_post = post_schedule_profile or get_domain_post_schedule_profile(arch)

    existing_layers = getattr(bible, "master_storyboard_layers", None)
    if force or existing_layers is None or not getattr(existing_layers, "scene_specs", None):
        try:
            from omni_director.tools.storyboard_layer_split import compile_storyboard_layers_manifest

            bible.master_storyboard_layers = compile_storyboard_layers_manifest(
                bible,
                domain_profile=resolved_layers,
            )
        except ImportError:
            pass

    master_layers = getattr(bible, "master_storyboard_layers", None)
    layers_list = list(getattr(master_layers, "scene_specs", None) or []) if master_layers is not None else []
    layers_by_num = {int(getattr(sp, "scene_number", 0) or 0): sp for sp in layers_list}

    scenes = list(getattr(bible, "scenes", None) or [])
    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if (force or not getattr(scene, "storyboard_layers_spec", None)) and master_layers is not None:
            matched_layers = layers_by_num.get(sc_idx)
            if matched_layers is None and len(layers_list) >= idx:
                matched_layers = layers_list[idx - 1]
            if matched_layers is not None:
                scene.storyboard_layers_spec = matched_layers.model_copy(deep=True)

    existing_post = getattr(bible, "master_post_schedule_cpm", None)
    if force or existing_post is None or not getattr(existing_post, "tasks", None):
        try:
            from omni_director.tools.post_schedule_cpm import compile_post_schedule_manifest

            bible.master_post_schedule_cpm = compile_post_schedule_manifest(
                bible,
                domain_profile=resolved_post,
            )
        except ImportError:
            pass

    master_post = getattr(bible, "master_post_schedule_cpm", None)
    post_list = list(getattr(master_post, "scene_specs", None) or []) if master_post is not None else []
    post_by_num = {int(getattr(sp, "scene_number", 0) or 0): sp for sp in post_list}

    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if (force or not getattr(scene, "post_finishing_spec", None)) and master_post is not None:
            matched_post = post_by_num.get(sc_idx)
            if matched_post is None and len(post_list) >= idx:
                matched_post = post_list[idx - 1]
            if matched_post is not None:
                scene.post_finishing_spec = matched_post.model_copy(deep=True)

    return bible


DOMAINS_6: List[str] = list(DOMAIN_ARCHETYPES.keys())


# 1. IKEA ASMR Golden Preset
IKEA_ASMR_BIBLE = MasterProductionBible(
    project_title="IKEA: The Living Room Unfolds",
    logline="In an empty sunlit Scandinavian apartment, an iconic flat-pack IKEA box violently trembles, then mechanically unpacks and self-assembles into a pristine, serene living sanctuary with hyper-tactile ASMR foley.",
    creative_regime=RegimeType.REGIME_2_KINETIC,
    storytelling_mode=StorytellingMode.MODE_A_PARALLEL_CUT,
    aspect_ratio=AspectRatio.RATIO_16_9,
    total_runtime_seconds=32,
    color_palette=["#1E293B", "#F59E0B", "#0284C7", "#F8FAFC"],
    characters=[],
    environment=MasterEnvironmentSpec(
        location_name="Minimalist Stockholm Loft",
        spatial_architecture="An expansive 8x6 meter open-plan apartment with ultra-smooth pale blonde ash hardwood floors, matte-white limewashed walls, and floor-to-ceiling multi-pane Nordic windows on the left wall looking out to quiet birch trees.",
        lighting_setup="Soft, low-angled morning Scandinavian sunlight streaming through the windows at 5200K daylight balance, casting elongated warm rectangular light pools across the floor, filled with soft 6500K ambient room bounce.",
        atmospheric_particles="Delicate, slow-drifting micro-motes of atmospheric dust illuminated in the light beam; zero haze, zero smoke.",
        positive_invariants=[
            "The pale blonde ash floorboards remain mechanically rigid with realistic wood grain that never distorts or changes direction.",
            "The walls remain pristine matte-white with consistent architectural baseboards.",
            "All furniture pieces retain exact Scandinavian minimalist geometry and color-true IKEA fabrics once assembled."
        ]
    ),
    camera_rig=CraftCameraSpec(
        rig_type="Locked-off Studio Tripod on 35mm Prime Lens",
        focal_length_mm=35,
        composition="Wide-angle eye-level architectural framing showing 80% of the room with the flat-pack box dead-center.",
        route="Completely locked-off static camera for the entire duration with zero drift, zero pan, and zero handheld shake.",
        action_anchor="Static frame holds observational discipline while hyper-kinetic assembly erupts within it.",
        focus_axis="Deep f/8 depth of field keeping the center box and back walls tack-sharp.",
        tone_rig="High-end architectural photography."
    ),
    sonic_blueprint=DiegeticSonicSpec(
        foley_cues=[
            "Low resonant cardboard vibration on wood floor",
            "Sharp, satisfying high-frequency tape tear and cardboard seam pop",
            "Crisp wood dowel clicks, rapid mechanical drawer slide swooshes, and solid pine locking thuds",
            "Soft, airy, deep 'fwoomp' of down-filled textiles settling onto wood",
            "Pristine, dead-silent room tone with gentle morning bird chirps outside glass"
        ],
        dialogue_lines=[],
        room_acoustics="Bright, reverberant empty wooden room acoustics during the initial box opening, transitioning smoothly into a warm, dampened, acoustically insulated soundscape as fabrics, rugs, and cushions populate the space."
    ),
    master_bgm=MasterBgmSpec(
        track_title="Nordic Serenity: Tactile Pulse",
        genre_style="Minimalist Acoustic Neo-Classical ASMR",
        tempo_bpm=84,
        key_signature="D Major",
        instrumentation=[
            "Plucked acoustic cello pizzicato",
            "Felted upright piano playing delicate sparse arpeggios",
            "Subtle wooden xylophone clicks tuned to foley impacts",
            "Warm analog sub-bass drone resolving into absolute stillness"
        ],
        dynamic_arc="Seconds 00-08: Tense, playful pizzicato rhythm ticking like a clockwork box. Seconds 08-16: Rapid, polyrhythmic wooden mallet pulses synchronizing with furniture clicks. Seconds 16-24: Swelling warm cello and piano harmony. Seconds 24-32: All music decrescendos instantly on the final blanket drop, leaving only a sustained pure piano chord and serene silence.",
        lyria_prompt="Minimalist Scandinavian ASMR neo-classical acoustic cue, 84 BPM, D Major. Opens with delicate plucked cello pizzicato and light woodblock clicks. Builds into an intricate, satisfying, rhythmic clockwork pattern with felted upright piano. Resolves gracefully into a lush, peaceful ambient string chord that rings out into pristine silence."
    ),
    nano_banana_assets=[
        NanoBananaReference(
            asset_id="<image_1>",
            job_description="Defines the exact cardboard texture, proportions, blue-printed IKEA logo, and packing tape styling of the sealed flat-pack box.",
            exclusion_clause="Do not copy the studio background or white seamless floor from <image_1>.",
            generation_prompt="Commercial product photograph of a pristine, sealed flat-pack IKEA cardboard furniture box resting on a neutral background, sharp corners, kraft corrugated paper texture, classic blue IKEA logo clearly printed on top surface, reinforced brown paper packing tape along seams, clean architectural studio lighting."
        ),
        NanoBananaReference(
            asset_id="<image_2>",
            job_description="Defines the exact Scandinavian living room interior palette, pale ash wood flooring, and floor-to-ceiling window architecture.",
            exclusion_clause="Do not copy any people, pets, or outdoor weather conditions from <image_2>.",
            generation_prompt="Architectural interior photograph of an empty, bright Scandinavian room with wide pale blonde ash plank flooring, pristine matte-white walls, high ceilings, large black-framed multi-pane windows on the left wall with morning sunlight casting geometric light pools across the clean floor, 8k resolution, shot on Hasselblad."
        ),
        NanoBananaReference(
            asset_id="<image_3>",
            job_description="Defines the complete finished furniture suite (grey fabric sofa, oak coffee table, mustard-yellow wool throw blanket, minimalist white bookcase, potted fiddle-leaf fig).",
            exclusion_clause="Do not copy the room layout from <image_3>; use only the furniture design and fabric specifications.",
            generation_prompt="Catalog showcase photograph of a curated IKEA living room set: an ash-grey textured fabric two-seater sofa, a low solid oak oval coffee table, a folded mustard-yellow waffle-knit wool throw blanket, an open white-lacquered shelf unit with art books, and a terracotta potted green fiddle-leaf plant, photorealistic Scandinavian design."
        )
    ],
    scenes=[
        ScenePromptSpec(
            scene_index=1,
            timestamp_range="00:00 - 00:08",
            scene_title="The Awakening Box",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                "The sealed IKEA box sits dead-center on the bare ash floor in total stillness under morning sunlight.",
                "At second 03, the box begins to shudder rapidly with high-frequency tactile micro-vibrations.",
                "At second 07, the reinforced packing tape along the top center seam suddenly splits open with a crisp pop and a tiny puff of kraft paper dust."
            ],
            kinetic_contact_chain="Stillness -> Micro-oscillation of box edges against ash floorboards -> High-tension seam split -> Cardboard flaps spring open 15 degrees -> Settles into open posture.",
            omni_prose_prompt="A locked-off wide-angle architectural shot captures an empty, pristine Scandinavian room with pale blonde ash wood floors and sunlit white walls, based on the spatial layout of <image_2>. In the exact dead-center of the floor rests a sealed kraft cardboard IKEA flat-pack box matching the design in <image_1>. All action occurs at natural, real-time 1.0x playback speed with unyielding physical gravity. For the first three seconds, the box sits in dead stillness under warm morning sunlight streaming through the tall left windows. At second 03, the box begins to tremble and vibrate with intense, tactile micro-tremors, rattling crisply against the rigid hardwood floor without shifting location. At second 07, the center packing tape violently splits open, releasing a small puff of kraft dust as the top cardboard flaps spring slightly upward. The camera remains completely fixed on its tripod with zero movement, zero drift, and tack-sharp deep focus. Synchronized diegetic audio begins with dead-silent empty room tone, followed by the dry resonant woody rattling of cardboard against ash flooring, culminating in a sharp, hyper-tactile cardboard POP and tearing tape sound.",
            conversational_edit_deltas=[
                "Turn 2: Make the box tremble more violently and add visible paper dust curling into the sunbeam.",
                "Turn 3: Change the morning sun to soft overcast afternoon daylight while keeping the box action identical."
            ]
        ),
        ScenePromptSpec(
            scene_index=2,
            timestamp_range="00:08 - 00:16",
            scene_title="The Hyper-Kinetic Self-Assembly",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                "The cardboard flaps fold flat onto the floor like blooming origami petals.",
                "Precision-cut solid oak furniture legs, white shelf panels, and frame components levitate out in structured order.",
                "Components interlock at high velocity into a low coffee table and a minimalist shelving unit with rigid mechanical clicks."
            ],
            kinetic_contact_chain="Flaps burst outward -> Wooden pieces slide on air trajectories -> Dovetail joints collide and snap together -> Base legs strike the hardwood floor with solid acoustic thuds -> Stable resting lock.",
            omni_prose_prompt="A locked-off wide-angle architectural shot from the exact same fixed camera position in the empty Scandinavian room. Continuing at 1.0x real-time speed with no slow motion, the cardboard box flaps instantly burst fully open, laying flat on the blonde ash floor. In a rapid, hyper-satisfying burst of choreographed kinetic assembly, flat-pack components derived from <image_3> erupt in crisp sequence: precision-cut solid oak table legs shoot outward and lock with rigid mechanical authority into an oval coffee table tabletop, while white-lacquered shelf panels slide and click into a vertical bookcase against the rear wall. Every wooden dowel, joint, and cam-lock snaps into place with zero elastic warping or rubbery bending, obeying rigid solid-state geometry. The camera holds perfectly static on its tripod, framing the explosive self-building choreography in tack-sharp focus. Synchronized diegetic ASMR audio features a rapid cascade of hyper-detailed mechanical sounds: high-speed sliding wood panels, sharp rhythmic CLICK-CLACK dowel snaps, metallic fastener clicks, and the deep, solid THUD of oak table legs planting firmly onto the hardwood floorboards, accompanied by playful acoustic cello pizzicato from the master score.",
            conversational_edit_deltas=[
                "Turn 2: Increase the speed of the shelf assembly and add subtle sawdust motes catching the sunlight.",
                "Turn 3: Ensure the bookcase locks against the wall with an audible resonant tap."
            ]
        ),
        ScenePromptSpec(
            scene_index=3,
            timestamp_range="00:16 - 00:24",
            scene_title="Upholstery & Soft Architecture",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                "A textured grey fabric sofa expands smoothly from the center staging area, cushions billowing outward.",
                "A woven natural wool area rug unrolls across the ash floor with rhythmic momentum.",
                "A ceramic table lamp and a potted green fiddle-leaf fig slide gracefully onto their finished surfaces."
            ],
            kinetic_contact_chain="Rug unrolls across floorboards with surface friction -> Sofa cushions drop under gravity -> Potted plant bases contact oak tabletop with ceramic clinks -> Secondary leaf settling oscillation.",
            omni_prose_prompt="The locked-off wide-angle shot maintains unbroken continuous framing of the evolving Scandinavian room. At natural real-time 1.0x speed, a large textured oat-grey fabric two-seater sofa matching <image_3> unfolds with solid mechanical grace in the center-left living space, its dense foam cushions plumping and expanding into taut upholstery. Simultaneously, a dense woven natural wool area rug unrolls rapidly across the ash floorboards from right to left, coming to a dead stop beneath the sofa legs with crisp surface friction. In the background, a white ceramic table lamp with a pleated paper shade and a potted fiddle-leaf plant glide smoothly into position onto the finished oak coffee table and bookcase surfaces, their bases landing with micro-second precision. Maintain rigid prop geometry and lighting continuity from the low morning sun. Synchronized diegetic audio layers the satisfying heavy unrolling friction of thick wool rug against hardwood, the deep, muffled FWUMP of heavy sofa cushions settling, the delicate ceramic tink of the lamp touching wood, and the subtle rustle of green plant leaves coming to rest.",
            conversational_edit_deltas=[
                "Turn 2: Add a soft warm light turning on inside the pleated paper table lamp upon landing.",
                "Turn 3: Make the fiddle-leaf fig leaves oscillate gently for 2 seconds after touching down."
            ]
        ),
        ScenePromptSpec(
            scene_index=4,
            timestamp_range="00:24 - 00:32",
            scene_title="The Final Flourish & The ASMR Stillness",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                "A folded mustard-yellow waffle-knit wool throw blanket arcs gracefully through the air over the sofa.",
                "The blanket lands dead-center on the grey sofa corner, sending a soft, visible air ripple through its knit folds.",
                "All motion abruptly freezes into an immaculate, serene, fully furnished architectural living room."
            ],
            kinetic_contact_chain="Throw blanket trajectory -> Gentle gravitational descent -> Impact with sofa cushion -> Micro-compression of textile knit -> Total static equilibrium.",
            omni_prose_prompt="The fixed wide-angle camera remains perfectly locked on the fully assembled Scandinavian living room under warm morning sunlight. Filmed at real-time 1.0x playback speed, the final missing element—a vibrant mustard-yellow waffle-knit wool throw blanket from <image_3>—descends smoothly through the sunlit air in a gentle, gravity-bound arc. At second 28, the blanket lands gracefully across the right armrest of the textured grey sofa, its soft wool folds settling with natural fabric weight and creating a momentary gentle compression in the seat cushion before coming to complete rest. As the blanket touches down, every moving element in the room reaches absolute, motionless stillness: the plants are static, the furniture is pristine, and warm sunlight bathes the peaceful sanctuary. The camera holds unbroken static discipline with no jump cuts and no morphing. Synchronized diegetic audio captures the gentle, airy fwoosh of the descending wool, followed by a singular, supremely soft and satisfying fwoomp as it cushions onto the sofa fabric. Instantly, all musical and mechanical sounds cut out, leaving only pristine, hushed Scandinavian room tone and the faint, distant chirp of morning birds outside.",
            conversational_edit_deltas=[
                "Turn 2: Add a small steaming white ceramic coffee mug resting on the oak coffee table in the final second.",
                "Turn 3: Softly rack focus to the mustard throw blanket texture in the final 2 seconds."
            ]
        )
    ],
    domain_archetype="architectural_sanctuary",
)

# 2. SEPHORA London Pulse (Mode A Parallel Cut)
SEPHORA_PULSE_BIBLE = MasterProductionBible(
    project_title="SEPHORA: London Pulse (Midnight Velvet)",
    logline="A high-octane, 9:16 vertical fashion collision through rainy midnight Soho, where two avant-garde models strut from London street grit into a gleaming SEPHORA flagship, culminating in a hero product lock.",
    creative_regime=RegimeType.REGIME_2_KINETIC,
    storytelling_mode=StorytellingMode.MODE_A_PARALLEL_CUT,
    aspect_ratio=AspectRatio.RATIO_9_16,
    total_runtime_seconds=32,
    color_palette=["#0A0A10", "#FF0055", "#00F0FF", "#FCEE09"],
    characters=[
        CharacterTurnaroundSpec(
            name="Model Maya (The Neon Siren)",
            silhouette="Tall, athletic, razor-sharp high cheekbones, graphic slicked-back raven architectural bob.",
            wardrobe_polarity="HIGH POLARITY A: Vivid high-gloss scarlet-red patent trench coat with oversized structured lapels, sheer black mesh collar, and metallic silver pointed-toe stiletto boots.",
            movement_signature="Aggressive, predatory, fast-tempo runway stride with zero hip sway and sharp head pivots."
        ),
        CharacterTurnaroundSpec(
            name="Model Kaelen (The Shimmer Rebel)",
            silhouette="Androgynous, dark glowing skin, cropped bleached-platinum buzz cut, sharp jawline.",
            wardrobe_polarity="HIGH POLARITY B: Matte charcoal-grey tailored wool blazer with chalk-white pinstripes on sleeves, jet-black silk camisole, and heavy distressed combat boots.",
            movement_signature="Fluid, rhythm-locked street bounce with syncopated shoulder dips matching the UK Garage groove."
        )
    ],
    environment=MasterEnvironmentSpec(
        location_name="Midnight Soho to SEPHORA Flagship",
        spatial_architecture="Exterior: Rain-slicked London cobblestones and wet asphalt reflecting neon signage. Interior: High-gloss black lacquer and mirrored vanity aisles bathed in brilliant 5600K beauty lighting.",
        lighting_setup="Exterior: Moody 3200K tungsten streetlamps with electric magenta and cyan neon rim light. Interior: 5600K high-CRI diffused beauty lighting.",
        atmospheric_particles="Fine airborne London rain drizzle, water droplets on patent leather, cosmetic shimmer powder catching light.",
        positive_invariants=[
            "The black-and-white SEPHORA shopping bag retains exact vertical stripe geometry and clean typography.",
            "Maya's scarlet trench coat remains high-gloss patent leather without texture drift.",
            "Kaelen's charcoal blazer maintains chalk-white stripe accents without color bleeding."
        ]
    ),
    camera_rig=CraftCameraSpec(
        rig_type="9:16 Vertical Steadicam on 50mm Anamorphic Lens",
        focal_length_mm=50,
        composition="Dynamic vertical framing emphasizing towering model silhouettes, high-fashion angles, and macro beauty details.",
        route="Rapid tracking shots, snappy whip-pans, and stabilizing push-ins.",
        action_anchor="Model facial expressions and tactile product interactions.",
        focus_axis="Shallow f/1.8 depth of field creating vertical oval anamorphic bokeh in wet city lights.",
        tone_rig="High-fashion commercial editorial."
    ),
    sonic_blueprint=DiegeticSonicSpec(
        foley_cues=[
            "Rapid rhythmic stiletto heel clicks on wet cobblestone",
            "Passing double-decker bus wet tire spray and diesel roar",
            "Pneumatic whoosh of glass sliding doors opening",
            "Metallic magnetic click of luxury lipstick cap disengaging",
            "Crisp paper bag snap and handle tension sound"
        ],
        dialogue_lines=["Maya: 'London, wake up.'"],
        room_acoustics="Wet, reverberant London street exterior transitioning sharply into hyper-clean, acoustically dampened luxury retail interior."
    ),
    master_bgm=MasterBgmSpec(
        track_title="Midnight Velvet: UK Garage Pulse",
        genre_style="Syncopated UK Garage / Hyper-Pop Runway Sizzle",
        tempo_bpm=138,
        key_signature="F Minor",
        instrumentation=[
            "Syncopated 2-step drum groove with punchy kick and crisp rimshots",
            "Deep rolling Moog Reese bassline",
            "Glittering hyper-pop synth arpeggios and vocal chops",
            "Dramatic snare roll risers and white-noise sweeps"
        ],
        dynamic_arc="Seconds 00-08: Snappy 2-step rhythm kicks in on the wink. Seconds 08-16: Heavy bassline drops inside flagship. Seconds 16-24: Massive riser sweep building energy. Seconds 24-32: Sudden cut to dead silence on final freeze-frame bag snap, leaving only a sub-bass decay.",
        lyria_prompt="High-energy UK Garage fashion runway track, 138 BPM, F Minor. Syncopated skipping 2-step beats, punchy kick drum, driving Moog bassline, glittering hyper-pop synth arpeggios, and edgy vocal chops. Builds rapidly with dramatic snare roll risers into an explosive, sleek high-fashion drop, ending abruptly on a crisp impact hit."
    ),
    nano_banana_assets=[
        NanoBananaReference(
            asset_id="<image_1>",
            job_description="Defines the exact facial structure, avant-garde graphic eyeliner, and scarlet patent trench coat for Model Maya.",
            exclusion_clause="Do not copy the studio lighting or plain grey background from <image_1>.",
            generation_prompt="Fashion editorial portrait of a striking woman with high cheekbones and slicked-back raven hair, wearing avant-garde metallic holographic graphic eyeliner and bold matte crimson lipstick, dressed in a high-gloss scarlet-red patent leather trench coat, vertical 9:16 framing, Hasselblad high-fashion beauty lighting."
        ),
        NanoBananaReference(
            asset_id="<image_2>",
            job_description="Defines the androgynous facial features, bleached platinum hair, and striped-cuff charcoal blazer for Model Kaelen.",
            exclusion_clause="Do not copy the pose or static background from <image_2>.",
            generation_prompt="Fashion editorial portrait of an androgynous model with dark glowing skin, bleached-platinum short hair, subtle holographic shimmer across cheekbones, wearing an oversized matte-charcoal tailored blazer with chalk-white striped cuffs, confident fierce expression, vertical 9:16 format, sleek editorial aesthetic."
        ),
        NanoBananaReference(
            asset_id="<image_3>",
            job_description="Defines the exact physical construction, black-and-white vertical stripe pattern, braided rope handle, and embossed logo of the SEPHORA shopping bag.",
            exclusion_clause="Do not copy any store background from <image_3>; maintain only the bag's rigid geometry and texture.",
            generation_prompt="Product photograph of an iconic SEPHORA retail shopping bag made of thick matte paper with clean black and vertical white stripes, black braided rope handles, crisp rectangular folds, embossed black SEPHORA logo centered, studio lighting, photorealistic commercial product shot."
        )
    ],
    scenes=[
        ScenePromptSpec(
            scene_index=1,
            timestamp_range="00:00 - 00:08",
            scene_title="The Soho Stare & The Night Pan",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                "Extreme vertical macro close-up on Model Maya's eye with shimmering holographic eyeshadow in Soho rain.",
                "Maya executes a sharp, deliberate runway wink directly into lens at second 02.",
                "On the wink, camera whip-pans 90 degrees right to reveal a rain-slicked Soho street with a motion-blurred red double-decker bus streaking past."
            ],
            kinetic_contact_chain="Micro-eye movement -> High-velocity eyelid closure (wink) -> Triggered camera whip-pan acceleration -> Rapid rotational deceleration -> Wet asphalt perspective stabilization.",
            omni_prose_prompt="A 9:16 vertical high-fashion cinematic sequence begins in an extreme macro close-up on Model Maya's face matching <image_1>, focusing on her left eye adorned with shimmering emerald and gold holographic eyeshadow and immaculate winged eyeliner. Raindrops glisten on her cheek under wet Soho neon lighting at real-time 1.0x playback speed with zero slow motion. At second 02, Maya delivers a sharp, confident wink directly into the lens and whispers: 'London, wake up.' Triggered precisely by the eyelid closing, the vertical 50mm camera executes a high-speed horizontal whip-pan to the right, blurring neon lights into electric streaks before snapping to a halt in a medium-wide shot of a rain-slicked Soho cobblestone avenue, where an iconic red London double-decker bus streaks past in the background with wet asphalt tire hiss. Preserving continuous kinetic momentum and rotational inertia across the rapid whip-pan. Maintain crisp focal planes, rich saturated magenta and cyan reflections, and zero digital artifacting. Synchronized diegetic audio starts with the intimate, dry sound of an eyelid blink and whispered vocal close to mic, slamming instantly into a punching 138 BPM UK Garage drum hit, a whooshing whip-pan sound effect, and the wet tire spray of the passing bus.",
            conversational_edit_deltas=[
                "Turn 2: Enhance the neon reflections in the street puddles and add more visible rain mist.",
                "Turn 3: Change the lipstick color on Maya to a deeper midnight burgundy while keeping the wink identical."
            ]
        ),
        ScenePromptSpec(
            scene_index=2,
            timestamp_range="00:08 - 00:16",
            scene_title="The Flagship Infiltration: Tactile Glamour",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                "Camera pushes forward through glowing glass sliding doors into the hyper-bright SEPHORA flagship.",
                "Model Kaelen slides a metallic gold lipstick casing open, revealing a vibrant crimson bullet.",
                "A large soft makeup brush sweeps across Maya's cheekbone in a rapid beauty montage, dusting fine shimmering particles."
            ],
            kinetic_contact_chain="Door glide -> Hand grips weighted lipstick tube -> Thumb drives cap removal with magnetic click -> Brush fibers compress against cheek skin -> Shimmer cloud dispersion.",
            omni_prose_prompt="Continuing in 9:16 vertical format at 1.0x real-time speed, the camera glides smoothly forward on a stabilized Steadicam through the automatic sliding glass doors of the SEPHORA flagship, transitioning instantly from wet dark Soho into brilliant, 5600K multi-point beauty lighting. Over seconds 08 to 11, Model Kaelen from <image_2> in his charcoal blazer with white-striped cuffs lifts a heavyweight gold metal lipstick tube with precision thumb flick, sliding the cap off with rigid mechanical alignment. Forward camera glide preserves continuous kinetic momentum conservation and physical inertia as the models enter. Over seconds 11 to 14, in a snappy two-beat montage, Maya turns into frame and a plush black makeup brush sweeps firmly across her cheekbone, releasing a delicate micro-burst of golden cosmetic shimmer that catches the ring light. Over seconds 14 to 16, both models exchange a fierce, synchronized side-profile smile in front of a gleaming black lacquer cosmetic display. Keep cosmetics mechanically rigid and textures true to high-end beauty advertising. Synchronized diegetic audio features the heavy pneumatic whoosh of sliding glass doors, the loud, satisfying metallic CLACK of the lipstick cap disengaging, the soft fibrous swoosh of brush on skin, and high-energy driving UK Garage bassline.",
            conversational_edit_deltas=[
                "Turn 2: Make the cosmetic shimmer dust reflect rainbow sparkles under the beauty lights.",
                "Turn 3: Rack focus from the lipstick bullet directly to Kaelen's smiling eyes."
            ]
        ),
        ScenePromptSpec(
            scene_index=3,
            timestamp_range="00:16 - 00:24",
            scene_title="The Soho Runway Strut",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                "Maya and Kaelen strut in synchronized lockstep out of the store entrance onto the wet London sidewalk.",
                "Maya's stiletto heels plant firmly onto the wet pavement with zero slip or float.",
                "Maya swings the iconic black-and-white SEPHORA shopping bag forward in an assertive arc toward camera."
            ],
            kinetic_contact_chain="Stiletto strike on wet cobblestone -> Ground reaction force pushes hip forward -> Arm swings bag from shoulder -> Centrifugal arc of braided handle -> Forward presentation.",
            omni_prose_prompt="A tracking 9:16 vertical Steadicam shot moves backward at a rapid walking pace 2 meters ahead of Maya and Kaelen as they burst through the store exit onto the rainy London pavement in synchronized runway cadence at natural 1.0x speed. Maya and Kaelen preserve forward kinetic momentum conservation and continuous physical inertia with rhythmic stride cadence. Maya wears her glossy scarlet trench coat from <image_1> and Kaelen wears his charcoal blazer from <image_2>, creating stark visual polarity against the night background. Maya's metallic stiletto heels plant firmly onto the wet asphalt with unmistakable physical weight, kicking up micro-droplets of water with each step. At second 21, Maya swings the black-and-white striped SEPHORA shopping bag from <image_3> smoothly forward toward the lens with runway attitude, holding the braided rope handle tight in her leather-gloved fingers. The camera keeps both models centered in vertical profile without crossing the action axis, capturing the glowing neon storefront behind them melting into creamy vertical anamorphic bokeh. Synchronized diegetic audio layers rapid, rhythmic stiletto clicks reverberating off brick walls, wet street splash foley, the crisp cardstock rustle of the shopping bag, and a soaring synth-pop riser sweep peaking in intensity.",
            conversational_edit_deltas=[
                "Turn 2: Increase the stride speed slightly and add dramatic billow to Maya's red trench coat hem.",
                "Turn 3: Add steam rising from a nearby underground subway grate in the background."
            ]
        ),
        ScenePromptSpec(
            scene_index=4,
            timestamp_range="00:24 - 00:32",
            scene_title="The Bag Lock & The Soho Freeze",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                "The camera punches in 60 centimeters directly toward the SEPHORA shopping bag held firmly in Maya's hand.",
                "The bag halts dead-center in the vertical frame, perfectly upright with sharp paper edges.",
                "At second 30, the video cuts to a crisp editorial freeze-frame on the bag and SEPHORA logo, with blurred glowing Soho neon behind."
            ],
            kinetic_contact_chain="Punch-in camera motion -> Arm locks bag at chest height -> Rope handles tension under gravity -> Abrupt momentum cessation -> Total frozen frame.",
            omni_prose_prompt="The vertical 9:16 camera executes a rapid, stabilized punch-in push of 60 centimeters directly toward the iconic black-and-white striped SEPHORA bag held firmly in Maya's gloved hand at chest height. Filmed at real-time 1.0x speed, the punch-in camera preserves kinetic momentum conservation before locking into the static freeze. The bag from <image_3> swings into the exact center of the vertical frame: its braided black rope handles are taut, its folded paper gussets are crisp and unwrinkled, and the embossed black SEPHORA typography is rendered in tack-sharp macro clarity. In the background, the glowing store portal and the wet London night street dissolve into beautiful out-of-focus bokeh circles. At exactly second 30, all motion abruptly halts into a pristine, high-resolution editorial freeze-frame on the bag, holding dead-still for the final two seconds with zero text distortion and zero geometric warping. Synchronized audio reaches its climax as the UK Garage track hits a massive final snare and bass drop, instantly cutting to absolute dead silence punctuated only by a single, crisp, mechanical SNAP sound effect as the frame freezes, with a faint, luxurious reverb tail decaying into the silence.",
            conversational_edit_deltas=[
                "Turn 2: Add a bold white sans-serif kinetic text overlay in the center that pops in reading 'FEEL THE PULSE'.",
                "Turn 3: Shift the background bokeh color balance to rich ambers and golds."
            ]
        )
    ],
    domain_archetype="luxury_fashion",
)

# 3. SEPHORA Continuous Extension 40s (Mode B)
SEPHORA_EXTENSION_40S_BIBLE = MasterProductionBible(
    project_title="SEPHORA: London Pulse (Continuous 40s Oner)",
    logline="A seamless, unbroken 40-second continuous 9:16 vertical Steadicam oner tracking two avant-garde models through rainy midnight Soho into the SEPHORA flagship and back to the wet pavement, linked across four +10s Gemini Omni extensions.",
    creative_regime=RegimeType.REGIME_2_KINETIC,
    storytelling_mode=StorytellingMode.MODE_B_CONTINUOUS_CHAIN,
    aspect_ratio=AspectRatio.RATIO_9_16,
    total_runtime_seconds=40,
    color_palette=["#0A0A10", "#FF0055", "#00F0FF", "#FCEE09"],
    characters=SEPHORA_PULSE_BIBLE.characters,
    environment=SEPHORA_PULSE_BIBLE.environment,
    camera_rig=SEPHORA_PULSE_BIBLE.camera_rig,
    sonic_blueprint=SEPHORA_PULSE_BIBLE.sonic_blueprint,
    master_bgm=MasterBgmSpec(
        track_title="Midnight Velvet: UK Garage Pulse (40s Continuous Oner)",
        genre_style="Syncopated UK Garage / Hyper-Pop Runway Sizzle",
        tempo_bpm=138,
        key_signature="F Minor",
        instrumentation=SEPHORA_PULSE_BIBLE.master_bgm.instrumentation,
        stems={
            "percussion": "Syncopated 2-step garage kicks, snappy rimshots, and shaker syncopations",
            "bass": "Heavy rolling Reese bassline and sub drone",
            "harmony": "Glittering hyper-pop synth arpeggios and atmospheric pads",
            "lead": "Processed vocal chops and staccato melodic hooks",
        },
        dynamic_arc=(
            "Seconds 00-10: Intimate street rain ambiance and skipping 2-step groove during Soho approach. "
            "Seconds 10-20: Rolling Reese bass drops as models enter the flagship, whispering 'London, wake up'. "
            "Seconds 20-30: Soaring hyper-pop synth arpeggios and white-noise riser as bag is lifted. "
            "Seconds 30-40: Climactic percussion impact at second 38 snapping into dead silence on bag freeze."
        ),
        lyria_prompt=SEPHORA_PULSE_BIBLE.master_bgm.lyria_prompt,
    ),
    nano_banana_assets=SEPHORA_PULSE_BIBLE.nano_banana_assets,
    scenes=[
        ScenePromptSpec(
            scene_index=1,
            timestamp_range="00:00 - 00:10 (Base Clip)",
            scene_title="The Soho Approach",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                "Model Maya struts down rain-slicked Soho cobblestones at midnight under glowing neon signage.",
                "A red double-decker bus streaks past with wet tire spray in the background.",
                "Maya reaches the glowing glass facade of the SEPHORA flagship, heels clicking firmly on wet stone."
            ],
            kinetic_contact_chain="Stiletto strike -> Ground reaction force -> Arm swing momentum -> Controlled approach -> Hand touches entrance door handle.",
            omni_prose_prompt="A 10-second continuous 9:16 vertical tracking shot glides backward at natural 1.0x real-time speed ahead of Model Maya matching <image_1>, who struts down a rain-slicked Soho cobblestone avenue at midnight. Maya wears a high-gloss scarlet-red patent trench coat with metallic stiletto boots, her eyes adorned with vivid holographic emerald eyeshadow. Maya's stride preserves forward kinetic momentum conservation and continuous physical inertia with crisp ground contact. Neon signage from vintage clubs reflects across the wet asphalt with genuine physical reflections as an iconic red London bus streaks past in the background with wet asphalt tire hiss. Maya approaches the glowing glass facade of a SEPHORA flagship, her heels clicking crisply against the stones with unyielding physical gravity. Synchronized diegetic audio features rhythmic stiletto clicks, wet tire hisses, city rain mist, and a skipping 138 BPM UK Garage drum rhythm, ending as Maya extends her hand to push open the store entrance.",
            conversational_edit_deltas=["Turn 2: Enhance neon puddle reflections."]
        ),
        ScenePromptSpec(
            scene_index=2,
            timestamp_range="+10s extension (00:10 - 00:20)",
            scene_title="The Store Transition",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                "Camera glides backward without jump cuts through opening glass doors into brilliant 5600K beauty light.",
                "Model Kaelen in charcoal blazer steps into frame alongside Maya.",
                "Kaelen flicks open a gold lipstick case with a crisp mechanical snap as Maya whispers 'London, wake up.'"
            ],
            kinetic_contact_chain="Door glide momentum -> Footfall cadence unchanged -> Thumb drives lipstick cap removal -> Snappy mechanical disengagement -> Side-by-side synchronized stride.",
            omni_prose_prompt="The camera continues backward in one unbroken continuous shot through the opening glass doors as Maya struts inside without missing a beat, continuing at 1.0x real-time speed. The unbroken camera preserves continuous kinetic momentum conservation and physical inertia as both models advance. The lighting shifts dynamically from wet moody London night into brilliant 5600K diffused beauty lighting bouncing off black-lacquered mirrored aisles. Model Kaelen from <image_2>, wearing a tailored charcoal blazer with chalk-white striped cuffs, steps smoothly into frame alongside her. Kaelen flicks open a gold lipstick case with a crisp mechanical snap, smiling as Maya whispers: 'London, wake up.' The 138 BPM music drops into a heavy Moog bassline as both models strut in side-by-side synchronization down the central cosmetics corridor with rigid physical postures. One continuous shot, no jump cuts.",
            conversational_edit_deltas=["Turn 2: Increase beauty light bounce off mirrors."]
        ),
        ScenePromptSpec(
            scene_index=3,
            timestamp_range="+10s extension (00:20 - 00:30)",
            scene_title="The Product Flourish",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                "Vertical tracking camera arcs 45 degrees to frame Maya from a low-angle three-quarter angle.",
                "Maya smoothly picks up the striped SEPHORA shopping bag by its braided rope handles in stride.",
                "The bag swings forward in a controlled arc, catching overhead beauty lights with rigid paper folds."
            ],
            kinetic_contact_chain="Tracking arc -> Fingers grasp braided rope handle -> Upward impulse lifts bag -> Centrifugal acceleration swings bag forward -> Stable chest-height carry.",
            omni_prose_prompt="The camera continues its unbroken vertical tracking movement at 1.0x real-time speed, arcing 45 degrees to frame Maya from a low-angle three-quarter perspective as she reaches a central vanity display. Maya's fluid stride preserves continuous kinetic momentum conservation and physical inertia as the shopping bag swings forward. In one fluid motion without stopping her stride, she picks up the iconic black-and-white striped SEPHORA shopping bag from <image_3> by its braided black rope handles. The bag swings forward in a controlled arc, its sharp paper folds and clean monochrome stripes catching the overhead beauty lights with pristine geometric rigidity and natural fabric weight. Kaelen pivots smoothly in the background, examining a shimmering powder compact. Synchronized diegetic audio features the crisp rustle of thick luxury paper, rope handle tension, stiletto clicks echoing on mirrored tiles, and a building bassline with white-noise sweeps. One continuous shot, no jump cuts.",
            conversational_edit_deltas=["Turn 2: Enhance white-noise sweep intensity."]
        ),
        ScenePromptSpec(
            scene_index=4,
            timestamp_range="+10s extension (00:30 - 00:40)",
            scene_title="The Climactic Hero Lock",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                "Camera punches in 50 centimeters directly toward the SEPHORA bag.",
                "Embossed brand logo locks dead-center at chest height as Maya reaches the outdoor threshold.",
                "At second 38, motion snaps into a high-fashion freeze-frame on the bag, with neon bokeh behind."
            ],
            kinetic_contact_chain="Punch-in deceleration -> Arm locks bag upright -> Rope handles hold vertical tension -> Immediate kinetic freeze -> Sustained static frame.",
            omni_prose_prompt="The camera executes a smooth 50-centimeter punch-in toward the SEPHORA bag from <image_3>, locking the embossed brand logo dead-center in the vertical frame at 1.0x real-time playback speed. The smooth camera move preserves continuous kinetic momentum conservation and physical inertia before snapping into the final static freeze-frame. Maya holds the bag firmly at chest height as she reaches the outdoor threshold once more, glancing over her shoulder directly into the lens. At second 38, all motion snaps into an immaculate high-fashion freeze-frame on the crisp bag with unyielding geometric precision, with Maya's scarlet trench and the glowing store interior blurring into lush bokeh behind. Synchronized audio hits a climactic percussion impact and cuts instantly to dead silence, leaving only a single crisp SNAP and a faint decaying sub-bass hum. One continuous shot, no jump cuts.",
            conversational_edit_deltas=["Turn 2: Shift background bokeh to warm ambers."]
        )
    ],
    domain_archetype="luxury_fashion",
)

# 4. Kinetic Fabric Golden Preset
KINETIC_FABRIC_BIBLE = MasterProductionBible(
    project_title="The Kinetic Fabric: Grounded Innovation",
    logline="A dynamic material exploration of high-performance technical fabric moving from microscopic weave tension to high-velocity athletic aerodynamic turbulence.",
    creative_regime=RegimeType.REGIME_2_KINETIC,
    storytelling_mode=StorytellingMode.MODE_A_PARALLEL_CUT,
    aspect_ratio=AspectRatio.RATIO_16_9,
    total_runtime_seconds=32,
    color_palette=["#0F172A", "#38BDF8", "#F43F5E", "#E2E8F0"],
    characters=[],
    environment=MasterEnvironmentSpec(
        location_name="Aerodynamic Wind Tunnel Test Lab",
        spatial_architecture="High-tech wind tunnel facility with matte-black carbon-fiber walls, illuminated laminar flow nozzles, and a mirror-finish titanium test stage.",
        lighting_setup="High-contrast precision 5600K laser line lighting combined with deep blue ambient wash.",
        atmospheric_particles="Ultra-fine white condensation smoke tracing aerodynamic streamlines with zero random turbulence.",
        positive_invariants=[
            "The woven carbon-fiber grid structure remains mathematically consistent without digital warping.",
            "Laser illumination ribbons maintain clean geometric parallelism."
        ]
    ),
    camera_rig=CraftCameraSpec(
        rig_type="High-Speed Robotic Motion Control Track on 100mm Macro Prime",
        focal_length_mm=100,
        composition="Extreme macro geometric framing focusing on microfiber elasticity, tension vectors, and aerodynamic deflection.",
        route="High-precision linear tracking along the air velocity axis with micro-rotational rolls.",
        action_anchor="Woven yarn contact points and laser streamline vortices.",
        focus_axis="Razor-thin f/2.8 macro depth of field with micro-racks across thread layers.",
        tone_rig="Hyper-technical industrial commercial."
    ),
    sonic_blueprint=DiegeticSonicSpec(
        foley_cues=[
            "High-tension textile stretch creak and microfiber friction",
            "Pneumatic wind tunnel airflow whoosh and turbine hum",
            "High-frequency laser hum and ultrasonic resonance",
            "Tactile snap of fabric reaching maximum tensile load"
        ],
        dialogue_lines=[],
        room_acoustics="Acoustically treated industrial aerodynamic testing chamber with dead reflections and heavy sub-bass air pressure."
    ),
    master_bgm=MasterBgmSpec(
        track_title="Tensile Dynamics: Kinetic Pulse",
        genre_style="Futuristic Minimalist Glitch & Cinematic Sub-Bass",
        tempo_bpm=120,
        key_signature="C Minor",
        instrumentation=[
            "Pulsing analog modular synthesizer bassline",
            "Textured metallic percussion clicks tuned to micro-foley",
            "Granular synth pads that expand with airflow velocity",
            "Low sub-bass drops at maximum tension markers"
        ],
        dynamic_arc="Seconds 00-08: Micro-clicks and quiet sub-hum. Seconds 08-16: Rhythmic drive kicks in. Seconds 16-24: High-energy polyrhythms. Seconds 24-32: Sudden sharp deceleration leaving resonant metallic ring.",
        lyria_prompt="Futuristic industrial electronic score, 120 BPM, C Minor. Crisp tactile clicks, modular synth pulses, deep sub-bass drops, and precise microscopic rhythms. High-tech and aerodynamic aesthetic."
    ),
    nano_banana_assets=[
        NanoBananaReference(
            asset_id="<image_1>",
            job_description="Defines the exact microscopic weave pattern, iridescent cyan and scarlet yarn fibers, and tensile thread geometry.",
            exclusion_clause="Do not copy any human hands or background lab equipment from <image_1>.",
            generation_prompt="Macro photograph of high-performance technical athletic fabric: intricate interlocking weave of matte-black carbon fibers and luminous electric-cyan microfibers, 100mm macro lens, ultra-sharp thread details, precision studio rim lighting."
        ),
        NanoBananaReference(
            asset_id="<image_2>",
            job_description="Defines the titanium test stage, wind tunnel nozzle geometry, and laser illumination setup.",
            exclusion_clause="Do not introduce any human operators or unrelated tools from <image_2>.",
            generation_prompt="Architectural interior of an advanced aerodynamic wind tunnel testing facility: mirror-finish dark titanium floor, matte-black composite walls, high-velocity wind nozzle bathed in electric-blue LED rim lights, clean high-tech industrial aesthetic."
        ),
        NanoBananaReference(
            asset_id="<image_3>",
            job_description="Defines the finished aerodynamic winglet drape showing the fabric under maximum aerodynamic deflection.",
            exclusion_clause="Do not change the fabric weave from <image_1>; inherit only the aerodynamic curve geometry.",
            generation_prompt="Product design photograph of a streamlined athletic aerodynamic fabric winglet mounted on a carbon-fiber arm, flexing under high-speed laminar airflow with visible white smoke streamlines, high-speed photography."
        )
    ],
    scenes=[
        ScenePromptSpec(
            scene_index=1,
            timestamp_range="00:00 - 00:08",
            scene_title="The Microscopic Weave",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                "Extreme macro view of the interlocking cyan and carbon weave in complete stillness.",
                "At second 03, tension applies and individual yarn microfibers stretch taut with visible physical elongation.",
                "Laser line sweeps across the weave, highlighting microscopic fiber textures."
            ],
            kinetic_contact_chain="Relaxed fibers -> Tensile load applied -> Yarn elongation under force -> Surface micro-flattening -> Stable high-tension lock.",
            omni_prose_prompt="An extreme macro 100mm camera shot frames the intricate technical fabric weave from <image_1> resting on the titanium stage of <image_2>. Filmed at 1.0x real-time speed with rigid physics, the intertwined matte-black carbon yarns and luminous cyan microfibers sit in sharp stillness for the first three seconds under deep blue lab lighting. At second 03, mechanical tension applies from the edges, causing the interlocking threads to pull taut with realistic elasticity, elongating slightly without tearing or morphing while maintaining continuous kinetic momentum conservation and tensile inertia under physical load. A crisp emerald laser scan line sweeps smoothly across the surface at second 06, catching the micro-ridges of each fiber in tack-sharp focus. Synchronized diegetic audio layers a deep, tactile microfiber stretch sound, a soft pneumatic pressure release, and high-precision electronic equipment hum.",
            conversational_edit_deltas=["Turn 2: Add visible micro-dust particle displacement upon tension snap."]
        ),
        ScenePromptSpec(
            scene_index=2,
            timestamp_range="00:08 - 00:16",
            scene_title="The Airflow Ignition",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                "Camera pulls back to a medium shot as wind tunnel nozzles ignite with high-speed laminar airflow.",
                "White condensation streamlines wrap smoothly over the taut fabric sheet with zero turbulence.",
                "The fabric ripples rhythmically with high-frequency aerodynamic waves."
            ],
            kinetic_contact_chain="Nozzle airflow discharge -> Air pressure boundary layer forms -> Fluid-structure interaction on fabric -> Aerodynamic ripple wave propagation -> Stable laminar wave state.",
            omni_prose_prompt="The camera executes a smooth backward robotic dolly move at 1.0x real-time playback speed, transitioning from macro into a medium-wide shot of the aerodynamic wind tunnel test bench from <image_2>. At second 09, high-velocity laminar airflow surges from the circular intake nozzle: smooth, parallel ribbons of white condensation smoke glide over the taut cyan-and-black fabric sheet matching <image_1>, adhering perfectly to its surface without turbulent separation while maintaining continuous kinetic momentum conservation and aerodynamic inertia across the high-speed flow. The fabric vibrates with ultra-precise, high-frequency aerodynamic micro-ripples, displaying authentic mass and aerodynamic resistance. The robotic camera holds a perfectly stabilized low-angle tracking position. Synchronized diegetic audio captures the rising pneumatic whoosh of high-speed laminar wind, deep acoustic turbine hum, and the rapid, crisp fluttering friction of synthetic fabric in air.",
            conversational_edit_deltas=["Turn 2: Enhance the brightness of the smoke streamlines under the blue laser light."]
        ),
        ScenePromptSpec(
            scene_index=3,
            timestamp_range="00:16 - 00:24",
            scene_title="The Aerodynamic Deflection",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                "Camera tracks laterally around the fabric as it flexes into an aerodynamic winglet curve.",
                "Laser illumination reveals vortices rolling smoothly off the trailing edge.",
                "The material maintains rigid structural integrity under maximum velocity."
            ],
            kinetic_contact_chain="Peak wind velocity -> Aerodynamic lift force generates deflection -> Flexible composite arm reaches planned bend angle -> Trailing edge sheds micro-vortex -> Dynamic equilibrium under load.",
            omni_prose_prompt="A dynamic lateral tracking arc shot sweeps 90 degrees around the testing rig at natural 1.0x speed. Dynamic tracking preserves continuous kinetic momentum conservation and steady aerodynamic inertia as the winglet flexes under aerodynamic load. The technical fabric sheet, mounted on a sleek carbon-fiber arm like <image_3>, flexes smoothly under extreme aerodynamic pressure into a graceful, low-drag winglet profile. Twin violet laser sheets slice across the trailing edge, illuminating micro-vortices of smoke that curl gracefully off the fabric lip without fluttering into chaotic turbulence. Maintain exact thread pattern geometry and pristine lighting reflections on the dark titanium floor. Synchronized diegetic audio features a powerful, resonant wind tunnel roar, the high-pitch harmonic whistle of shedding vortices, and heavy sub-bass air compression pulses.",
            conversational_edit_deltas=["Turn 2: Increase the camber of the fabric winglet curve."]
        ),
        ScenePromptSpec(
            scene_index=4,
            timestamp_range="00:24 - 00:32",
            scene_title="The Deceleration & The Form Lock",
            regime=RegimeType.REGIME_2_KINETIC,
            action_beats=[
                "Wind tunnel airflow suddenly cuts off with a deep pneumatic thud.",
                "The fabric springs back into its pristine planar resting position with a satisfying tactile snap.",
                "Laser illumination freezes on the pristine weave as smoke gently dissipates into stillness."
            ],
            kinetic_contact_chain="Airflow cutoff -> Pressure drop -> Elastic restoring force snaps fabric -> Momentum damping oscillation -> Absolute static resting state.",
            omni_prose_prompt="The camera punches in smoothly on the fabric center from the front at 1.0x real-time speed, tracking continuous kinetic momentum conservation and physical inertia until the turbines power down and elastic restoring forces bring the textile into static rest. At second 27, the wind tunnel turbines instantly power down with a solid acoustic drop: the high-speed smoke ribbons dissipate into thin air, and the flexed fabric springs crisply back to its initial flat resting plane with a singular, satisfying physical SNAP. The material settles instantly into flawless, motionless stillness, its black-and-cyan weave catching the steady ambient blue glow of the lab with razor-sharp macro clarity. Zero camera drift and zero digital artifacting. Synchronized diegetic audio captures the heavy pneumatic clunk of the wind valves closing, the crisp, singular SNAP of the taut textile rebounding, and the smooth decay of turbine whine into dead-silent lab room tone.",
            conversational_edit_deltas=["Turn 2: Rack focus to the central carbon fiber thread in the final second."]
        )
    ],
    domain_archetype="kinetic_action",
)

SEPHORA_LONDON_PULSE_BIBLE = SEPHORA_PULSE_BIBLE


def _upstream_manifest_snapshot(bible: MasterProductionBible) -> tuple:
    """Content-hash snapshot of upstream master/scene specs excluding OTIO coherence.

    Automatically covers all Optional (default=None) master and scene manifests including
    ``master_high_speed_tabletop`` / ``scene.high_speed_tabletop_spec`` (PM-FEAT-071),
    ``master_video_village`` / ``scene.video_village_spec`` (PM-FEAT-072),
    ``master_grip_crane`` / ``scene.grip_crane_spec`` (PM-FEAT-073),
    ``master_set_construction`` / ``scene.set_construction_spec`` (PM-FEAT-074),
    ``master_production_sound`` / ``scene.production_sound_spec`` (PM-FEAT-075),
    ``master_content_security`` / ``scene.content_security_spec`` (PM-FEAT-076),
    ``master_set_medic`` / ``scene.set_medic_spec`` (PM-FEAT-077),
    ``master_ocio_aces`` / ``scene.ocio_aces_spec`` (PM-FEAT-078),
    ``master_transportation_fleet`` / ``scene.transportation_fleet_spec`` (PM-FEAT-079), and
    ``master_camera_exposure`` / ``scene.camera_exposure_spec`` (PM-FEAT-080).
    """
    _otio_fields = {"master_otio_coherence", "otio_coherence_manifest", "otio_manifest"}

    def _hash_spec(val: Any) -> Optional[str]:
        if val is None:
            return None
        if hasattr(val, "model_dump_json"):
            payload = val.model_dump_json()
        else:
            payload = json.dumps(val, default=str, sort_keys=True)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    bible_sig = tuple(
        (fname, _hash_spec(getattr(bible, fname, None)))
        for fname, finfo in MasterProductionBible.model_fields.items()
        if finfo.default is None and fname not in _otio_fields
    )
    scene_sig = tuple(
        (idx, fname, _hash_spec(getattr(sc, fname, None)))
        for idx, sc in enumerate(list(getattr(bible, "scenes", None) or []))
        for fname, finfo in ScenePromptSpec.model_fields.items()
        if finfo.default is None and fname != "otio_sync_token"
    )
    return (bible_sig, scene_sig)


_DOMAIN_PICTURE_CAR_CALIBRATIONS = {
    "general": {"convoy_spacing_m": 10.0},
    "automotive_robotics": {"convoy_spacing_m": 5.0},
    "culinary_asmr": {"convoy_spacing_m": 15.0},
    "luxury_fashion": {"convoy_spacing_m": 15.0},
    "kinetic_action": {"convoy_spacing_m": 3.0},
    "tech_hardware": {"convoy_spacing_m": 15.0},
    "architectural_sanctuary": {"convoy_spacing_m": 15.0},
}

def get_domain_picture_car_profile(domain_or_bible: Any = "general") -> dict:
    from omni_director.tools.picture_car_logistics import _DEFAULT_DOMAIN_PROFILES

    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "automotive_robotics"
    else:
        resolved = _normalize_domain_key(domain_or_bible if domain_or_bible is not None else "architectural_sanctuary")
    base = _DEFAULT_DOMAIN_PROFILES.get(resolved, _DEFAULT_DOMAIN_PROFILES["automotive_robotics"])
    return dict(base)


def get_domain_volumetric_scan_profile(domain_or_bible: Any = "general") -> dict:
    from omni_director.tools.lidar_photogrammetry import _DEFAULT_DOMAIN_PROFILES

    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "tech_hardware"
    else:
        resolved = _normalize_domain_key(domain_or_bible if domain_or_bible is not None else "architectural_sanctuary")
    base = _DEFAULT_DOMAIN_PROFILES.get(resolved, _DEFAULT_DOMAIN_PROFILES["tech_hardware"])
    return dict(base)

def hydrate_picture_car_and_volumetric_scan_specs(
    bible: Any,
    force: bool = False,
    picture_car_profile: Any = None,
    volumetric_scan_profile: Any = None,
) -> Any:
    try:
        from omni_director.tools.picture_car_logistics import compile_picture_car_manifest
    except ImportError:
        compile_picture_car_manifest = None
    try:
        from omni_director.tools.lidar_photogrammetry import compile_volumetric_scan_manifest
    except ImportError:
        compile_volumetric_scan_manifest = None

    arch = _normalize_domain_key(bible)

    resolved_pc = picture_car_profile or get_domain_picture_car_profile(arch)
    resolved_vs = volumetric_scan_profile or get_domain_volumetric_scan_profile(arch)

    if not getattr(bible, "master_picture_car", None) or force:
        try:
            bible.master_picture_car = compile_picture_car_manifest(bible, resolved_pc) if compile_picture_car_manifest else None
        except Exception:
            pass

    if not getattr(bible, "master_volumetric_scan", None) or force:
        try:
            bible.master_volumetric_scan = compile_volumetric_scan_manifest(bible, resolved_vs) if compile_volumetric_scan_manifest else None
        except Exception:
            pass
            
    return bible


def get_domain_underwater_marine_profile(domain_or_bible: Any = "general") -> dict:
    from omni_director.tools.underwater_marine import _DEFAULT_DOMAIN_PROFILES

    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "automotive_robotics"
    else:
        resolved = _normalize_domain_key(domain_or_bible if domain_or_bible is not None else "architectural_sanctuary")
    base = _DEFAULT_DOMAIN_PROFILES.get(resolved, _DEFAULT_DOMAIN_PROFILES["automotive_robotics"])
    return dict(base)


def get_domain_meteorological_profile(domain_or_bible: Any = "general") -> dict:
    from omni_director.tools.meteorological_forecast import _DEFAULT_DOMAIN_PROFILES

    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "tech_hardware"
    else:
        resolved = _normalize_domain_key(domain_or_bible if domain_or_bible is not None else "architectural_sanctuary")
    base = _DEFAULT_DOMAIN_PROFILES.get(resolved, _DEFAULT_DOMAIN_PROFILES["tech_hardware"])
    return dict(base)


def hydrate_underwater_marine_and_meteorological_specs(
    bible: Any,
    force: bool = False,
    underwater_profile: Any = None,
    meteorological_profile: Any = None,
) -> Any:
    try:
        from omni_director.tools.underwater_marine import compile_underwater_marine_manifest
    except ImportError:
        compile_underwater_marine_manifest = None
    try:
        from omni_director.tools.meteorological_forecast import compile_meteorological_manifest
    except ImportError:
        compile_meteorological_manifest = None

    arch = _normalize_domain_key(bible)

    resolved_uw = underwater_profile or get_domain_underwater_marine_profile(arch)
    resolved_meteo = meteorological_profile or get_domain_meteorological_profile(arch)

    if not getattr(bible, "master_underwater_marine", None) or force:
        try:
            bible.master_underwater_marine = (
                compile_underwater_marine_manifest(bible, profile=resolved_uw)
                if compile_underwater_marine_manifest
                else None
            )
        except Exception:
            pass

    master_uw = getattr(bible, "master_underwater_marine", None)
    uw_scenes = list(getattr(master_uw, "scene_specs", None) or []) if master_uw is not None else []
    uw_by_num = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in uw_scenes}

    if not getattr(bible, "master_meteorological_forecast", None) or force:
        try:
            bible.master_meteorological_forecast = (
                compile_meteorological_manifest(bible, domain_profile=resolved_meteo)
                if compile_meteorological_manifest
                else None
            )
        except Exception:
            pass

    master_meteo = getattr(bible, "master_meteorological_forecast", None)
    meteo_scenes = list(getattr(master_meteo, "scene_specs", None) or []) if master_meteo is not None else []
    meteo_by_num = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in meteo_scenes}

    scenes = list(getattr(bible, "scenes", None) or [])
    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if (force or not getattr(scene, "underwater_marine_spec", None)) and master_uw is not None:
            matched_uw = uw_by_num.get(sc_idx)
            if matched_uw is None and len(uw_scenes) >= idx:
                matched_uw = uw_scenes[idx - 1]
            if matched_uw is not None:
                scene.underwater_marine_spec = (
                    matched_uw.model_copy(deep=True) if hasattr(matched_uw, "model_copy") else matched_uw
                )
        if (force or not getattr(scene, "meteorological_spec", None)) and master_meteo is not None:
            matched_meteo = meteo_by_num.get(sc_idx)
            if matched_meteo is None and len(meteo_scenes) >= idx:
                matched_meteo = meteo_scenes[idx - 1]
            if matched_meteo is not None:
                scene.meteorological_spec = (
                    matched_meteo.model_copy(deep=True) if hasattr(matched_meteo, "model_copy") else matched_meteo
                )

    return bible


def get_domain_rf_spectrum_profile(domain_or_bible: Any = "general") -> Dict[str, Any]:
    """Return 6-domain calibration profile for PM-FEAT-069 RF Spectrum & Genlock Sync."""
    from omni_director.tools.rf_spectrum_sync import _DEFAULT_DOMAIN_PROFILES

    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "automotive_robotics"
    else:
        resolved = _normalize_domain_key(domain_or_bible if domain_or_bible is not None else "architectural_sanctuary")
    base = _DEFAULT_DOMAIN_PROFILES.get(resolved, _DEFAULT_DOMAIN_PROFILES["automotive_robotics"])
    return dict(base)


def get_domain_mocap_volume_profile(domain_or_bible: Any = "general") -> Dict[str, Any]:
    """Return 6-domain calibration profile for PM-FEAT-070 MoCap Optical Volume & Skeletal Retargeting."""
    from omni_director.tools.mocap_performance_capture import _DEFAULT_DOMAIN_PROFILES

    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "kinetic_action"
    else:
        resolved = _normalize_domain_key(domain_or_bible if domain_or_bible is not None else "architectural_sanctuary")
    base = _DEFAULT_DOMAIN_PROFILES.get(resolved, _DEFAULT_DOMAIN_PROFILES["kinetic_action"])
    return dict(base)


def hydrate_rf_spectrum_and_mocap_specs(
    bible: Any,
    force: bool = False,
    rf_spectrum_profile: Any = None,
    mocap_profile: Any = None,
) -> Any:
    """Hydrate PM-FEAT-069 (master_rf_spectrum / scene.rf_spectrum_spec) and
    PM-FEAT-070 (master_mocap_capture / scene.mocap_capture_spec) on a MasterProductionBible.
    """
    try:
        from omni_director.tools.rf_spectrum_sync import compile_rf_spectrum_manifest
    except ImportError:
        compile_rf_spectrum_manifest = None
    try:
        from omni_director.tools.mocap_performance_capture import compile_mocap_capture_manifest
    except ImportError:
        compile_mocap_capture_manifest = None

    arch = _normalize_domain_key(bible)
    scenes = list(getattr(bible, "scenes", None) or [])

    resolved_rf = rf_spectrum_profile if rf_spectrum_profile is not None else get_domain_rf_spectrum_profile(arch)
    resolved_mocap = mocap_profile if mocap_profile is not None else get_domain_mocap_volume_profile(arch)

    if not getattr(bible, "master_rf_spectrum", None) or force:
        try:
            has_existing_rf_scenes = any(getattr(sc, "rf_spectrum_spec", None) is not None for sc in scenes)
            rf_prof_arg = (
                None
                if (rf_spectrum_profile is None and not force and has_existing_rf_scenes)
                else resolved_rf
            )
            bible.master_rf_spectrum = (
                compile_rf_spectrum_manifest(bible, domain_profile=rf_prof_arg)
                if compile_rf_spectrum_manifest
                else None
            )
        except Exception:
            pass

    master_rf = getattr(bible, "master_rf_spectrum", None)
    rf_scenes = list(getattr(master_rf, "scene_specs", None) or []) if master_rf is not None else []
    rf_by_num = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in rf_scenes}

    if not getattr(bible, "master_mocap_capture", None) or force:
        try:
            has_existing_mc_scenes = any(getattr(sc, "mocap_capture_spec", None) is not None for sc in scenes)
            mc_prof_arg = (
                None
                if (mocap_profile is None and not force and has_existing_mc_scenes)
                else resolved_mocap
            )
            bible.master_mocap_capture = (
                compile_mocap_capture_manifest(bible, domain_profile=mc_prof_arg)
                if compile_mocap_capture_manifest
                else None
            )
        except Exception:
            pass

    master_mc = getattr(bible, "master_mocap_capture", None)
    mc_scenes = list(getattr(master_mc, "scene_specs", None) or []) if master_mc is not None else []
    mc_by_num = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in mc_scenes}

    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if (force or not getattr(scene, "rf_spectrum_spec", None)) and master_rf is not None:
            matched_rf = rf_by_num.get(sc_idx)
            if matched_rf is None and len(rf_scenes) >= idx:
                matched_rf = rf_scenes[idx - 1]
            if matched_rf is not None:
                scene.rf_spectrum_spec = (
                    matched_rf.model_copy(deep=True) if hasattr(matched_rf, "model_copy") else matched_rf
                )
        if (force or not getattr(scene, "mocap_capture_spec", None)) and master_mc is not None:
            matched_mc = mc_by_num.get(sc_idx)
            if matched_mc is None and len(mc_scenes) >= idx:
                matched_mc = mc_scenes[idx - 1]
            if matched_mc is not None:
                scene.mocap_capture_spec = (
                    matched_mc.model_copy(deep=True) if hasattr(matched_mc, "model_copy") else matched_mc
                )

    return bible


def get_domain_high_speed_tabletop_profile(domain_or_bible: Any = "general") -> Dict[str, Any]:
    """Return 6-domain calibration profile for PM-FEAT-071 High-Speed Tabletop & Macro Bellows Optics."""
    from omni_director.tools.high_speed_tabletop import _DEFAULT_DOMAIN_PROFILES

    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "culinary_asmr"
    else:
        resolved = _normalize_domain_key(domain_or_bible if domain_or_bible is not None else "architectural_sanctuary")
    base = dict(_DEFAULT_DOMAIN_PROFILES.get(resolved, _DEFAULT_DOMAIN_PROFILES["culinary_asmr"]))

    # Respect Mode B cumulative thermal budget if a multi-scene Mode B bible is passed directly
    if hasattr(domain_or_bible, "storytelling_mode"):
        mode_val = getattr(domain_or_bible, "storytelling_mode", None)
        mode_str = str(getattr(mode_val, "value", mode_val) or "A").upper()
        if mode_val == StorytellingMode.MODE_B_CONTINUOUS_CHAIN or "MODE_B" in mode_str or "CONTINUOUS" in mode_str:
            n_scenes = max(1, len(list(getattr(domain_or_bible, "scenes", None) or [])))
            if n_scenes > 4:
                base["dwell_seconds"] = round(max(2.0, float(base.get("dwell_seconds", 8.0)) * (4.0 / n_scenes)), 2)
    return base


def get_domain_video_village_profile(domain_or_bible: Any = "general") -> Dict[str, Any]:
    """Return 6-domain calibration profile for PM-FEAT-072 Video Village Signal Topology & Monitor Calibration."""
    from omni_director.schemas import CoaxCableTypeEnum, GenlockSyncSourceEnum, VideoTransportProtocolEnum
    from omni_director.tools.video_village_signal import _DEFAULT_DOMAIN_PROFILES

    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "automotive_robotics"
    else:
        resolved = _normalize_domain_key(domain_or_bible if domain_or_bible is not None else "architectural_sanctuary")
    base = dict(_DEFAULT_DOMAIN_PROFILES.get(resolved, _DEFAULT_DOMAIN_PROFILES["automotive_robotics"]))

    # Safeguard long (>70m) trackside/corridor runs onto OS2 fiber even if an external RF manifest lacks PTP ST 2059
    if hasattr(domain_or_bible, "master_rf_spectrum"):
        rf_master = getattr(domain_or_bible, "master_rf_spectrum", None)
        if rf_master is not None and float(base.get("cable_length_m", 0.0) or 0.0) > 70.0:
            rf_sync = getattr(rf_master, "sync_source", None)
            if rf_sync != GenlockSyncSourceEnum.PTP_IEEE1588_ST2059:
                if base.get("primary_protocol_b") == VideoTransportProtocolEnum.SMPTE_ST2110_20_IP:
                    base["primary_protocol_b"] = VideoTransportProtocolEnum.SMPTE_311M_FIBER
                    base["cable_type_b"] = CoaxCableTypeEnum.SINGLE_MODE_OS2_FIBER
                if base.get("primary_protocol_a") == VideoTransportProtocolEnum.SMPTE_ST2110_20_IP:
                    base["primary_protocol_a"] = VideoTransportProtocolEnum.SMPTE_311M_FIBER
                    base["cable_type_a"] = CoaxCableTypeEnum.SINGLE_MODE_OS2_FIBER
    return base


def hydrate_high_speed_and_video_village_specs(
    bible: Any,
    force: bool = False,
    high_speed_profile: Any = None,
    video_village_profile: Any = None,
) -> Any:
    """Hydrate PM-FEAT-071 (master_high_speed_tabletop / scene.high_speed_tabletop_spec) and
    PM-FEAT-072 (master_video_village / scene.video_village_spec) on a MasterProductionBible.
    """
    try:
        from omni_director.tools.high_speed_tabletop import compile_high_speed_tabletop_manifest
    except ImportError:
        compile_high_speed_tabletop_manifest = None
    try:
        from omni_director.tools.video_village_signal import compile_video_village_manifest
    except ImportError:
        compile_video_village_manifest = None

    scenes = list(getattr(bible, "scenes", None) or [])

    resolved_hs = (
        high_speed_profile
        if high_speed_profile is not None
        else get_domain_high_speed_tabletop_profile(bible)
    )
    resolved_vv = (
        video_village_profile
        if video_village_profile is not None
        else get_domain_video_village_profile(bible)
    )

    if not getattr(bible, "master_high_speed_tabletop", None) or force:
        try:
            has_existing_hs_scenes = any(
                getattr(sc, "high_speed_tabletop_spec", None) is not None for sc in scenes
            )
            hs_prof_arg = (
                None
                if (high_speed_profile is None and not force and has_existing_hs_scenes)
                else resolved_hs
            )
            bible.master_high_speed_tabletop = (
                compile_high_speed_tabletop_manifest(bible, domain_profile=hs_prof_arg)
                if compile_high_speed_tabletop_manifest
                else None
            )
        except Exception:
            pass

    master_hs = getattr(bible, "master_high_speed_tabletop", None)
    hs_scenes = list(getattr(master_hs, "scene_specs", None) or []) if master_hs is not None else []
    hs_by_num = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in hs_scenes}

    if not getattr(bible, "master_video_village", None) or force:
        try:
            has_existing_vv_scenes = any(
                getattr(sc, "video_village_spec", None) is not None for sc in scenes
            )
            vv_prof_arg = (
                None
                if (video_village_profile is None and not force and has_existing_vv_scenes)
                else resolved_vv
            )
            bible.master_video_village = (
                compile_video_village_manifest(bible, domain_profile=vv_prof_arg)
                if compile_video_village_manifest
                else None
            )
        except Exception:
            pass

    master_vv = getattr(bible, "master_video_village", None)
    vv_scenes = list(getattr(master_vv, "scene_specs", None) or []) if master_vv is not None else []
    vv_by_num = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in vv_scenes}

    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if (force or not getattr(scene, "high_speed_tabletop_spec", None)) and master_hs is not None:
            matched_hs = hs_by_num.get(sc_idx)
            if matched_hs is None and len(hs_scenes) >= idx:
                matched_hs = hs_scenes[idx - 1]
            if matched_hs is not None:
                scene.high_speed_tabletop_spec = (
                    matched_hs.model_copy(deep=True) if hasattr(matched_hs, "model_copy") else matched_hs
                )
        if (force or not getattr(scene, "video_village_spec", None)) and master_vv is not None:
            matched_vv = vv_by_num.get(sc_idx)
            if matched_vv is None and len(vv_scenes) >= idx:
                matched_vv = vv_scenes[idx - 1]
            if matched_vv is not None:
                scene.video_village_spec = (
                    matched_vv.model_copy(deep=True) if hasattr(matched_vv, "model_copy") else matched_vv
                )

    return bible


def get_domain_grip_crane_profile(domain_or_bible: Any = "general") -> Dict[str, Any]:
    """Return 6-domain calibration profile for PM-FEAT-073 Grip, Crane Rigging & Stabilized Head Physics."""
    from omni_director.tools.grip_crane_rigging import _DEFAULT_DOMAIN_PROFILES

    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "luxury_fashion"
    else:
        resolved = _normalize_domain_key(domain_or_bible if domain_or_bible is not None else "architectural_sanctuary")
    return dict(_DEFAULT_DOMAIN_PROFILES.get(resolved, _DEFAULT_DOMAIN_PROFILES["luxury_fashion"]))


def get_domain_set_construction_profile(domain_or_bible: Any = "general") -> Dict[str, Any]:
    """Return 6-domain calibration profile for PM-FEAT-074 Set Construction, NFPA 701 & Stage HVAC Physics."""
    from omni_director.schemas import ScenicMaterialClassEnum, StageHvacModeEnum

    _profiles: Dict[str, Dict[str, Any]] = {
        "automotive_robotics": {
            "platform_id": "PLAT-AUTO-TURNTABLE",
            "span_m": 4.0,
            "bay_area_m2": 16.0,
            "dead_load_kpa": 1.0,
            "live_load_kpa": 5.0,
            "concentrated_equip_kg": 600.0,
            "beam_ei_nm2": 1.2e7,
            "beam_yield_moment_nm": 48000.0,
            "material_class": ScenicMaterialClassEnum.CLASS_A_TREATED_LAUAN_STEEL,
            "flat_height_m": 5.4,
            "flat_width_m": 4.0,
            "brace_lever_m": 2.2,
            "draft_velocity_mps": 3.5,
            "provided_ballast_kg": 90.0,
            "flame_spread_index": 10,
            "smoke_developed_index": 85,
            "cert_age_days": 30,
            "fire_lane_clearance_m": 1.60,
            "hvac_mode": StageHvacModeEnum.PRECHILL_SILENT_FLYWHEEL_NC20,
            "stage_volume_m3": 18000.0,
            "lighting_heat_kw": 55.0,
            "led_wall_heat_kw": 40.0,
            "crew_headcount": 42,
            "installed_cooling_tons": 45.0,
            "hvac_off_hold_sec": 45.0,
            "stage_noise_dba": 23.0,
            "flat_count": 2,
        },
        "culinary_asmr": {
            "platform_id": "PLAT-CULINARY-ISLAND",
            "span_m": 3.0,
            "bay_area_m2": 10.0,
            "dead_load_kpa": 0.9,
            "live_load_kpa": 3.5,
            "concentrated_equip_kg": 180.0,
            "beam_ei_nm2": 6.5e6,
            "beam_yield_moment_nm": 32000.0,
            "material_class": ScenicMaterialClassEnum.CLASS_A_TREATED_LAUAN_STEEL,
            "flat_height_m": 4.2,
            "flat_width_m": 3.6,
            "brace_lever_m": 2.0,
            "draft_velocity_mps": 2.5,
            "provided_ballast_kg": 45.0,
            "flame_spread_index": 8,
            "smoke_developed_index": 65,
            "cert_age_days": 25,
            "fire_lane_clearance_m": 1.50,
            "hvac_mode": StageHvacModeEnum.PRECHILL_SILENT_FLYWHEEL_NC20,
            "stage_volume_m3": 4500.0,
            "lighting_heat_kw": 22.0,
            "led_wall_heat_kw": 8.0,
            "crew_headcount": 18,
            "installed_cooling_tons": 20.0,
            "hvac_off_hold_sec": 45.0,
            "stage_noise_dba": 21.5,
            "flat_count": 2,
        },
        "luxury_fashion": {
            "platform_id": "PLAT-RUNWAY-CATWALK",
            "span_m": 3.6,
            "bay_area_m2": 14.0,
            "dead_load_kpa": 0.8,
            "live_load_kpa": 4.0,
            "concentrated_equip_kg": 220.0,
            "beam_ei_nm2": 9.0e6,
            "beam_yield_moment_nm": 36000.0,
            "material_class": ScenicMaterialClassEnum.FLAME_RETARDANT_CYCLORAMA_MUSLIN,
            "flat_height_m": 4.8,
            "flat_width_m": 4.0,
            "brace_lever_m": 2.0,
            "draft_velocity_mps": 3.0,
            "provided_ballast_kg": 60.0,
            "flame_spread_index": 10,
            "smoke_developed_index": 85,
            "cert_age_days": 35,
            "fire_lane_clearance_m": 1.60,
            "hvac_mode": StageHvacModeEnum.PRECHILL_SILENT_FLYWHEEL_NC20,
            "stage_volume_m3": 11000.0,
            "lighting_heat_kw": 38.0,
            "led_wall_heat_kw": 18.0,
            "crew_headcount": 32,
            "installed_cooling_tons": 32.0,
            "hvac_off_hold_sec": 45.0,
            "stage_noise_dba": 23.5,
            "flat_count": 2,
        },
        "kinetic_action": {
            "platform_id": "PLAT-STUNT-JUMPDECK",
            "span_m": 3.6,
            "bay_area_m2": 14.0,
            "dead_load_kpa": 1.1,
            "live_load_kpa": 5.5,
            "concentrated_equip_kg": 450.0,
            "beam_ei_nm2": 1.4e7,
            "beam_yield_moment_nm": 52000.0,
            "material_class": ScenicMaterialClassEnum.ALUMINUM_TRUSS_PLYWOOD_DECK,
            "flat_height_m": 5.0,
            "flat_width_m": 4.0,
            "brace_lever_m": 2.2,
            "draft_velocity_mps": 3.8,
            "provided_ballast_kg": 90.0,
            "flame_spread_index": 14,
            "smoke_developed_index": 120,
            "cert_age_days": 40,
            "fire_lane_clearance_m": 1.65,
            "hvac_mode": StageHvacModeEnum.PRECHILL_SILENT_FLYWHEEL_NC20,
            "stage_volume_m3": 16000.0,
            "lighting_heat_kw": 60.0,
            "led_wall_heat_kw": 35.0,
            "crew_headcount": 45,
            "installed_cooling_tons": 50.0,
            "hvac_off_hold_sec": 45.0,
            "stage_noise_dba": 24.0,
            "flat_count": 2,
        },
        "tech_hardware": {
            "platform_id": "PLAT-CLEANROOM-DECK",
            "span_m": 3.2,
            "bay_area_m2": 12.0,
            "dead_load_kpa": 0.8,
            "live_load_kpa": 4.0,
            "concentrated_equip_kg": 240.0,
            "beam_ei_nm2": 8.5e6,
            "beam_yield_moment_nm": 36000.0,
            "material_class": ScenicMaterialClassEnum.FLAME_RETARDANT_CYCLORAMA_MUSLIN,
            "flat_height_m": 4.5,
            "flat_width_m": 3.6,
            "brace_lever_m": 2.0,
            "draft_velocity_mps": 3.0,
            "provided_ballast_kg": 60.0,
            "flame_spread_index": 10,
            "smoke_developed_index": 90,
            "cert_age_days": 30,
            "fire_lane_clearance_m": 1.55,
            "hvac_mode": StageHvacModeEnum.PRECHILL_SILENT_FLYWHEEL_NC20,
            "stage_volume_m3": 9500.0,
            "lighting_heat_kw": 32.0,
            "led_wall_heat_kw": 30.0,
            "crew_headcount": 26,
            "installed_cooling_tons": 35.0,
            "hvac_off_hold_sec": 45.0,
            "stage_noise_dba": 24.5,
            "flat_count": 2,
        },
        "architectural_sanctuary": {
            "platform_id": "PLAT-SILENT-TRACKING",
            "span_m": 3.4,
            "bay_area_m2": 12.0,
            "dead_load_kpa": 0.9,
            "live_load_kpa": 3.8,
            "concentrated_equip_kg": 200.0,
            "beam_ei_nm2": 9.5e6,
            "beam_yield_moment_nm": 38000.0,
            "material_class": ScenicMaterialClassEnum.ARCHITECTURAL_PLASTER_GYPSUM,
            "flat_height_m": 4.8,
            "flat_width_m": 3.8,
            "brace_lever_m": 2.0,
            "draft_velocity_mps": 2.8,
            "provided_ballast_kg": 60.0,
            "flame_spread_index": 5,
            "smoke_developed_index": 40,
            "cert_age_days": 20,
            "fire_lane_clearance_m": 1.60,
            "hvac_mode": StageHvacModeEnum.PRECHILL_SILENT_FLYWHEEL_NC20,
            "stage_volume_m3": 10500.0,
            "lighting_heat_kw": 30.0,
            "led_wall_heat_kw": 15.0,
            "crew_headcount": 24,
            "installed_cooling_tons": 28.0,
            "hvac_off_hold_sec": 45.0,
            "stage_noise_dba": 23.0,
            "flat_count": 2,
        },
    }

    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "tech_hardware"
    else:
        resolved = _normalize_domain_key(domain_or_bible if domain_or_bible is not None else "architectural_sanctuary")
    return dict(_profiles.get(resolved, _profiles["tech_hardware"]))


def hydrate_grip_crane_and_set_construction_specs(
    bible: Any,
    domain: Optional[str] = None,
    force: bool = False,
    grip_crane_profile: Any = None,
    set_construction_profile: Any = None,
) -> Any:
    """Hydrate PM-FEAT-073 (master_grip_crane / scene.grip_crane_spec) and
    PM-FEAT-074 (master_set_construction / scene.set_construction_spec) on a MasterProductionBible.
    """
    try:
        from omni_director.tools.grip_crane_rigging import compile_grip_crane_manifest
    except ImportError:
        compile_grip_crane_manifest = None
    try:
        from omni_director.tools.set_construction_scenic import compile_set_construction_manifest
    except ImportError:
        compile_set_construction_manifest = None

    domain_key = domain if domain is not None else bible
    scenes = list(getattr(bible, "scenes", None) or [])

    resolved_gc = (
        grip_crane_profile
        if grip_crane_profile is not None
        else get_domain_grip_crane_profile(domain_key)
    )
    resolved_sc = (
        set_construction_profile
        if set_construction_profile is not None
        else get_domain_set_construction_profile(domain_key)
    )

    if not getattr(bible, "master_grip_crane", None) or force:
        try:
            has_existing_gc_scenes = any(
                getattr(sc, "grip_crane_spec", None) is not None for sc in scenes
            )
            gc_prof_arg = (
                None
                if (grip_crane_profile is None and not force and has_existing_gc_scenes)
                else resolved_gc
            )
            bible.master_grip_crane = (
                compile_grip_crane_manifest(bible, domain_profile=gc_prof_arg)
                if compile_grip_crane_manifest
                else None
            )
        except Exception:
            pass

    master_gc = getattr(bible, "master_grip_crane", None)
    gc_scenes = list(getattr(master_gc, "scene_specs", None) or []) if master_gc is not None else []
    gc_by_num = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in gc_scenes}

    if not getattr(bible, "master_set_construction", None) or force:
        try:
            has_existing_sc_scenes = any(
                getattr(sc, "set_construction_spec", None) is not None for sc in scenes
            )
            sc_prof_arg = (
                None
                if (set_construction_profile is None and not force and has_existing_sc_scenes)
                else resolved_sc
            )
            bible.master_set_construction = (
                compile_set_construction_manifest(bible, domain_profile=sc_prof_arg)
                if compile_set_construction_manifest
                else None
            )
        except Exception:
            pass

    master_sc = getattr(bible, "master_set_construction", None)
    sc_scenes = list(getattr(master_sc, "scene_specs", None) or []) if master_sc is not None else []
    sc_by_num = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in sc_scenes}

    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if (force or not getattr(scene, "grip_crane_spec", None)) and master_gc is not None:
            matched_gc = gc_by_num.get(sc_idx)
            if matched_gc is None and len(gc_scenes) >= idx:
                matched_gc = gc_scenes[idx - 1]
            if matched_gc is not None:
                scene.grip_crane_spec = (
                    matched_gc.model_copy(deep=True) if hasattr(matched_gc, "model_copy") else matched_gc
                )
        if (force or not getattr(scene, "set_construction_spec", None)) and master_sc is not None:
            matched_sc = sc_by_num.get(sc_idx)
            if matched_sc is None and len(sc_scenes) >= idx:
                matched_sc = sc_scenes[idx - 1]
            if matched_sc is not None:
                scene.set_construction_spec = (
                    matched_sc.model_copy(deep=True) if hasattr(matched_sc, "model_copy") else matched_sc
                )

    return bible


def get_domain_production_sound_profile(domain_or_bible: Any = "general") -> Dict[str, Any]:
    """Return 6-domain calibration profile for PM-FEAT-075 Production Sound, Acoustics & Phase Coherence."""
    from omni_director.tools.production_sound_acoustics import _DEFAULT_DOMAIN_SOUND_PROFILES

    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "tech_hardware"
    else:
        resolved = _normalize_domain_key(domain_or_bible if domain_or_bible is not None else "architectural_sanctuary")
    return dict(_DEFAULT_DOMAIN_SOUND_PROFILES.get(resolved, _DEFAULT_DOMAIN_SOUND_PROFILES["tech_hardware"]))


def get_domain_content_security_profile(domain_or_bible: Any = "general") -> Dict[str, Any]:
    """Return 6-domain calibration profile for PM-FEAT-076 MPA TPN Content Security & Forensic Watermarking."""
    from omni_director.tools.content_security_tpn import _LOCAL_DOMAIN_PROFILES

    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "tech_hardware"
    else:
        resolved = _normalize_domain_key(domain_or_bible if domain_or_bible is not None else "architectural_sanctuary")
    return dict(_LOCAL_DOMAIN_PROFILES.get(resolved, _LOCAL_DOMAIN_PROFILES["tech_hardware"]))


def hydrate_production_sound_and_content_security_specs(
    bible: Any,
    domain: Optional[str] = None,
    force: bool = False,
    production_sound_profile: Any = None,
    content_security_profile: Any = None,
) -> Any:
    """Hydrate PM-FEAT-075 (master_production_sound / scene.production_sound_spec) and
    PM-FEAT-076 (master_content_security / scene.content_security_spec) on a MasterProductionBible.
    """
    try:
        from omni_director.tools.production_sound_acoustics import compile_production_sound_manifest
    except ImportError:
        compile_production_sound_manifest = None
    try:
        from omni_director.tools.content_security_tpn import compile_content_security_manifest
    except ImportError:
        compile_content_security_manifest = None

    domain_key = domain if domain is not None else bible
    scenes = list(getattr(bible, "scenes", None) or [])

    resolved_ps = (
        production_sound_profile
        if production_sound_profile is not None
        else get_domain_production_sound_profile(domain_key)
    )
    resolved_cs = (
        content_security_profile
        if content_security_profile is not None
        else get_domain_content_security_profile(domain_key)
    )

    if not getattr(bible, "master_production_sound", None) or force:
        try:
            has_existing_ps_scenes = any(
                getattr(sc, "production_sound_spec", None) is not None for sc in scenes
            )
            ps_prof_arg = (
                None
                if (production_sound_profile is None and not force and has_existing_ps_scenes)
                else resolved_ps
            )
            bible.master_production_sound = (
                compile_production_sound_manifest(bible, domain_profile=ps_prof_arg)
                if compile_production_sound_manifest
                else None
            )
        except Exception:
            pass

    master_ps = getattr(bible, "master_production_sound", None)
    ps_scenes = list(getattr(master_ps, "scene_specs", None) or []) if master_ps is not None else []
    ps_by_num = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in ps_scenes}

    if not getattr(bible, "master_content_security", None) or force:
        try:
            has_existing_cs_scenes = any(
                getattr(sc, "content_security_spec", None) is not None for sc in scenes
            )
            cs_prof_arg = (
                None
                if (content_security_profile is None and not force and has_existing_cs_scenes)
                else resolved_cs
            )
            bible.master_content_security = (
                compile_content_security_manifest(bible, domain_profile=cs_prof_arg)
                if compile_content_security_manifest
                else None
            )
        except Exception:
            pass

    master_cs = getattr(bible, "master_content_security", None)
    cs_scenes = list(getattr(master_cs, "scene_specs", None) or []) if master_cs is not None else []
    cs_by_num = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in cs_scenes}

    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if (force or not getattr(scene, "production_sound_spec", None)) and master_ps is not None:
            matched_ps = ps_by_num.get(sc_idx)
            if matched_ps is None and len(ps_scenes) >= idx:
                matched_ps = ps_scenes[idx - 1]
            if matched_ps is not None:
                scene.production_sound_spec = (
                    matched_ps.model_copy(deep=True) if hasattr(matched_ps, "model_copy") else matched_ps
                )
        if (force or not getattr(scene, "content_security_spec", None)) and master_cs is not None:
            matched_cs = cs_by_num.get(sc_idx)
            if matched_cs is None and len(cs_scenes) >= idx:
                matched_cs = cs_scenes[idx - 1]
            if matched_cs is not None:
                scene.content_security_spec = (
                    matched_cs.model_copy(deep=True) if hasattr(matched_cs, "model_copy") else matched_cs
                )

    return bible


def get_domain_set_medic_profile(
    domain_archetype: Any = "general",
    storytelling_mode: Any = None,
) -> Dict[str, Any]:
    """Return 6-domain & Mode A/B calibrated profile for PM-FEAT-077 Set Medic & Occupational Physiology."""
    from omni_director.tools.set_medic_health import (
        _DEFAULT_DOMAIN_SET_MEDIC_PROFILES,
        normalize_storytelling_mode,
    )

    if isinstance(domain_archetype, str) and domain_archetype.strip().lower() == "general":
        resolved = "tech_hardware"
    else:
        resolved = _normalize_domain_key(
            domain_archetype if domain_archetype is not None else "architectural_sanctuary"
        )

    mode_source = (
        storytelling_mode
        if storytelling_mode is not None
        else (
            getattr(domain_archetype, "storytelling_mode", "A")
            if hasattr(domain_archetype, "storytelling_mode")
            else "A"
        )
    )
    eff_mode = normalize_storytelling_mode(mode_source)

    prof = dict(
        _DEFAULT_DOMAIN_SET_MEDIC_PROFILES.get(
            resolved, _DEFAULT_DOMAIN_SET_MEDIC_PROFILES["tech_hardware"]
        )
    )
    if eff_mode == "B":
        # Mode B (continuous unbroken oner) enforces tighter WBGT (<=26C), noise dose (<=80%),
        # and Level-1 Trauma ETA (<=12 min) physiology envelopes.
        prof["ambient_temp_c"] = min(float(prof["ambient_temp_c"]), 21.5)
        prof["globe_temp_c"] = min(float(prof["globe_temp_c"]), 23.0)
        prof["trauma_eta_min"] = min(float(prof["trauma_eta_min"]), 10.0)
        prof["aed_walk_distance_m"] = min(float(prof["aed_walk_distance_m"]), 35.0)
        if float(prof["ambient_spl_dba"]) >= 80.0:
            prof["hearing_protection_nrr_db"] = max(float(prof["hearing_protection_nrr_db"]), 30.0)
    prof["storytelling_mode"] = eff_mode
    return prof


def get_domain_ocio_aces_profile(
    domain_archetype: Any = "general",
    storytelling_mode: Any = None,
) -> Dict[str, Any]:
    """Return 6-domain & Mode A/B calibrated profile for PM-FEAT-078 OpenColorIO OCIO v2.4 ACES 2.0."""
    from omni_director.tools.ocio_aces_pipeline import (
        get_domain_ocio_aces_profile as _tool_get_domain_ocio_aces_profile,
        normalize_storytelling_mode,
    )

    if isinstance(domain_archetype, str) and domain_archetype.strip().lower() == "general":
        resolved = "tech_hardware"
    else:
        resolved = _normalize_domain_key(
            domain_archetype if domain_archetype is not None else "architectural_sanctuary"
        )

    mode_source = (
        storytelling_mode
        if storytelling_mode is not None
        else (
            getattr(domain_archetype, "storytelling_mode", "A")
            if hasattr(domain_archetype, "storytelling_mode")
            else "A"
        )
    )
    eff_mode = normalize_storytelling_mode(mode_source)

    prof = _tool_get_domain_ocio_aces_profile(resolved)
    if eff_mode == "B":
        # Mode B (continuous unbroken oner) enforces tighter IDT conditioning (<=3.5), WP neutrality (<=0.005),
        # spectral fidelity (SSI>=82, TLCI>=90), AP1 excursion (<=0.92), and >=128 CV/stop quantization.
        key_k = float(prof["key_cct_k"])
        fill_k = float(prof["fill_cct_k"])
        if abs(key_k - fill_k) > 200.0:
            prof["fill_cct_k"] = key_k - 200.0 if fill_k < key_k else key_k + 200.0
        prof["ssi_base"] = max(float(prof["ssi_base"]), 90.0)
        prof["tlci_base"] = max(float(prof["tlci_base"]), 96.0)
        prof["rgc_enabled"] = True
        prof["matched_idt_lut_applied"] = True
        prof["codec_bit_depth"] = max(int(prof["codec_bit_depth"]), 12)
    prof["storytelling_mode"] = eff_mode
    return prof


def hydrate_set_medic_and_ocio_aces_specs(
    bible: Any,
    domain: Optional[str] = None,
    force: bool = False,
    set_medic_profile: Any = None,
    ocio_aces_profile: Any = None,
) -> Any:
    """Hydrate PM-FEAT-077 (master_set_medic / scene.set_medic_spec) and
    PM-FEAT-078 (master_ocio_aces / scene.ocio_aces_spec) on a MasterProductionBible.
    """
    try:
        from omni_director.tools.set_medic_health import compile_set_medic_manifest
    except ImportError:
        compile_set_medic_manifest = None
    try:
        from omni_director.tools.ocio_aces_pipeline import compile_ocio_aces_manifest
    except ImportError:
        compile_ocio_aces_manifest = None

    domain_key = domain if domain is not None else bible
    story_mode = getattr(bible, "storytelling_mode", "A")
    scenes = list(getattr(bible, "scenes", None) or [])

    resolved_sm = (
        set_medic_profile
        if set_medic_profile is not None
        else get_domain_set_medic_profile(domain_key, storytelling_mode=story_mode)
    )
    resolved_ocio = (
        ocio_aces_profile
        if ocio_aces_profile is not None
        else get_domain_ocio_aces_profile(domain_key, storytelling_mode=story_mode)
    )

    if not getattr(bible, "master_set_medic", None) or force:
        try:
            if force:
                bible.master_set_medic = None
                for sc in scenes:
                    sc.set_medic_spec = None
            has_existing_sm_scenes = any(
                getattr(sc, "set_medic_spec", None) is not None for sc in scenes
            )
            sm_prof_arg = (
                None
                if (set_medic_profile is None and not force and has_existing_sm_scenes)
                else resolved_sm
            )
            bible.master_set_medic = (
                compile_set_medic_manifest(bible, domain_profile=sm_prof_arg)
                if compile_set_medic_manifest
                else None
            )
        except Exception:
            pass

    master_sm = getattr(bible, "master_set_medic", None)
    sm_scenes = list(getattr(master_sm, "scenes", None) or []) if master_sm is not None else []
    sm_by_num = {int(getattr(sp, "scene_number", getattr(sp, "scene_index", 0)) or 0): sp for sp in sm_scenes}

    if not getattr(bible, "master_ocio_aces", None) or force:
        try:
            if force:
                bible.master_ocio_aces = None
                for sc in scenes:
                    sc.ocio_aces_spec = None
            has_existing_ocio_scenes = any(
                getattr(sc, "ocio_aces_spec", None) is not None for sc in scenes
            )
            ocio_prof_arg = (
                None
                if (ocio_aces_profile is None and not force and has_existing_ocio_scenes)
                else resolved_ocio
            )
            bible.master_ocio_aces = (
                compile_ocio_aces_manifest(bible, domain_profile=ocio_prof_arg)
                if compile_ocio_aces_manifest
                else None
            )
        except Exception:
            pass

    master_ocio = getattr(bible, "master_ocio_aces", None)
    ocio_scenes = list(getattr(master_ocio, "scenes", None) or []) if master_ocio is not None else []
    ocio_by_num = {int(getattr(sp, "scene_number", getattr(sp, "scene_index", 0)) or 0): sp for sp in ocio_scenes}

    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if (force or not getattr(scene, "set_medic_spec", None)) and master_sm is not None:
            matched_sm = sm_by_num.get(sc_idx)
            if matched_sm is None and len(sm_scenes) >= idx:
                matched_sm = sm_scenes[idx - 1]
            if matched_sm is not None:
                scene.set_medic_spec = (
                    matched_sm.model_copy(deep=True) if hasattr(matched_sm, "model_copy") else matched_sm
                )
        if (force or not getattr(scene, "ocio_aces_spec", None)) and master_ocio is not None:
            matched_ocio = ocio_by_num.get(sc_idx)
            if matched_ocio is None and len(ocio_scenes) >= idx:
                matched_ocio = ocio_scenes[idx - 1]
            if matched_ocio is not None:
                scene.ocio_aces_spec = (
                    matched_ocio.model_copy(deep=True) if hasattr(matched_ocio, "model_copy") else matched_ocio
                )

    return bible


def get_domain_transportation_fleet_profile(
    domain_archetype: Any = "general",
    storytelling_mode: Any = None,
) -> Dict[str, Any]:
    """Return 6-domain & Mode A/B calibrated profile for PM-FEAT-079 Production Transportation & Fleet Logistics."""
    from omni_director.tools.transportation_fleet import (
        get_domain_transportation_fleet_profile as _tool_get_domain_transportation_fleet_profile,
        normalize_storytelling_mode,
    )

    if isinstance(domain_archetype, str) and domain_archetype.strip().lower() == "general":
        resolved = "tech_hardware"
    else:
        resolved = _normalize_domain_key(
            domain_archetype if domain_archetype is not None else "architectural_sanctuary"
        )

    mode_source = (
        storytelling_mode
        if storytelling_mode is not None
        else (
            getattr(domain_archetype, "storytelling_mode", "A")
            if hasattr(domain_archetype, "storytelling_mode")
            else "A"
        )
    )
    eff_mode = normalize_storytelling_mode(mode_source)

    prof = _tool_get_domain_transportation_fleet_profile(resolved)
    if eff_mode == "B":
        # Mode B (continuous unbroken oner) enforces tighter GVWR (<=90%), FMCSA HOS (<=9h drive / <=12h duty / >=11h rest),
        # swept-path horizontal (>=1.5m) & vertical (>=0.45m) clearances, curb (<=85%), and range reserve (>=35%).
        prof["driving_hours_today"] = min(float(prof["driving_hours_today"]), 8.5)
        prof["on_duty_hours_today"] = min(float(prof["on_duty_hours_today"]), 11.5)
        prof["off_duty_rest_hours"] = max(float(prof["off_duty_rest_hours"]), 11.5)
        prof["corridor_width_m"] = max(float(prof["corridor_width_m"]), 9.0)
        prof["overhead_clearance_m"] = max(float(prof["overhead_clearance_m"]), 4.55)
    prof["storytelling_mode"] = eff_mode
    return prof


def get_domain_camera_exposure_profile(
    domain_archetype: Any = "general",
    storytelling_mode: Any = None,
) -> Dict[str, Any]:
    """Return 6-domain & Mode A/B calibrated profile for PM-FEAT-080 Camera Exposure & Photometry."""
    from omni_director.tools.camera_exposure_photometry import (
        get_domain_camera_exposure_profile as _tool_get_domain_camera_exposure_profile,
        normalize_storytelling_mode,
    )

    if isinstance(domain_archetype, str) and domain_archetype.strip().lower() == "general":
        resolved = "tech_hardware"
    else:
        resolved = _normalize_domain_key(
            domain_archetype if domain_archetype is not None else "architectural_sanctuary"
        )

    mode_source = (
        storytelling_mode
        if storytelling_mode is not None
        else (
            getattr(domain_archetype, "storytelling_mode", "A")
            if hasattr(domain_archetype, "storytelling_mode")
            else "A"
        )
    )
    eff_mode = normalize_storytelling_mode(mode_source)

    prof = _tool_get_domain_camera_exposure_profile(resolved)
    if eff_mode == "B":
        # Mode B (continuous unbroken oner) enforces tighter |dEV| <= 0.25, clip <= 0.20, inter-scene EV jump <= 0.33,
        # Airy ratio <= 1.50, SNR >= 35 dB, DR >= 13.5 stops, and ASC 9s pan-judder ratio <= 0.85.
        hfov = float(prof.get("hfov_deg", 45.0))
        fps = float(prof.get("fps", 24.0))
        max_b_pan = round(0.80 * (hfov / 9.0) * (fps / 24.0), 2)
        prof["pan_deg_per_sec"] = min(float(prof["pan_deg_per_sec"]), max_b_pan)
        prof["ir_cut_filter_present"] = True
        prof["ei_iso"] = float(prof.get("native_base_ei", 800.0))
    prof["storytelling_mode"] = eff_mode
    return prof


def hydrate_transportation_fleet_and_camera_exposure_specs(
    bible: Any,
    domain: Optional[str] = None,
    force: bool = False,
    transportation_fleet_profile: Any = None,
    camera_exposure_profile: Any = None,
) -> Any:
    """Hydrate PM-FEAT-079 (master_transportation_fleet / scene.transportation_fleet_spec) and
    PM-FEAT-080 (master_camera_exposure / scene.camera_exposure_spec) on a MasterProductionBible.
    """
    from omni_director.tools.transportation_fleet import compile_transportation_fleet_manifest
    from omni_director.tools.camera_exposure_photometry import compile_camera_exposure_manifest

    domain_key = domain if domain is not None else bible
    story_mode = getattr(bible, "storytelling_mode", "A")
    scenes = list(getattr(bible, "scenes", None) or [])

    resolved_tf = (
        transportation_fleet_profile
        if transportation_fleet_profile is not None
        else get_domain_transportation_fleet_profile(domain_key, storytelling_mode=story_mode)
    )
    resolved_ce = (
        camera_exposure_profile
        if camera_exposure_profile is not None
        else get_domain_camera_exposure_profile(domain_key, storytelling_mode=story_mode)
    )

    if not getattr(bible, "master_transportation_fleet", None) or force:
        try:
            if force:
                bible.master_transportation_fleet = None
                for sc in scenes:
                    sc.transportation_fleet_spec = None
            has_existing_tf_scenes = any(
                getattr(sc, "transportation_fleet_spec", None) is not None for sc in scenes
            )
            tf_prof_arg = (
                None
                if (transportation_fleet_profile is None and not force and has_existing_tf_scenes)
                else resolved_tf
            )
            bible.master_transportation_fleet = compile_transportation_fleet_manifest(
                bible, domain_profile=tf_prof_arg
            )
        except Exception as exc:
            logger.warning("Failed to hydrate master_transportation_fleet: %s", exc)

    master_tf = getattr(bible, "master_transportation_fleet", None)
    tf_scenes = list(getattr(master_tf, "scenes", None) or []) if master_tf is not None else []
    tf_by_num = {int(getattr(sp, "scene_number", getattr(sp, "scene_index", 0)) or 0): sp for sp in tf_scenes}

    if not getattr(bible, "master_camera_exposure", None) or force:
        try:
            if force:
                bible.master_camera_exposure = None
                for sc in scenes:
                    sc.camera_exposure_spec = None
            has_existing_ce_scenes = any(
                getattr(sc, "camera_exposure_spec", None) is not None for sc in scenes
            )
            ce_prof_arg = (
                None
                if (camera_exposure_profile is None and not force and has_existing_ce_scenes)
                else resolved_ce
            )
            bible.master_camera_exposure = compile_camera_exposure_manifest(
                bible, domain_profile=ce_prof_arg
            )
        except Exception as exc:
            logger.warning("Failed to hydrate master_camera_exposure: %s", exc)

    master_ce = getattr(bible, "master_camera_exposure", None)
    ce_scenes = list(getattr(master_ce, "scenes", None) or []) if master_ce is not None else []
    ce_by_num = {int(getattr(sp, "scene_number", getattr(sp, "scene_index", 0)) or 0): sp for sp in ce_scenes}

    for idx, scene in enumerate(scenes, 1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        if (force or not getattr(scene, "transportation_fleet_spec", None)) and master_tf is not None:
            matched_tf = tf_by_num.get(sc_idx)
            if matched_tf is None and len(tf_scenes) >= idx:
                matched_tf = tf_scenes[idx - 1]
            if matched_tf is not None:
                scene.transportation_fleet_spec = (
                    matched_tf.model_copy(deep=True) if hasattr(matched_tf, "model_copy") else matched_tf
                )
        if (force or not getattr(scene, "camera_exposure_spec", None)) and master_ce is not None:
            matched_ce = ce_by_num.get(sc_idx)
            if matched_ce is None and len(ce_scenes) >= idx:
                matched_ce = ce_scenes[idx - 1]
            if matched_ce is not None:
                scene.camera_exposure_spec = (
                    matched_ce.model_copy(deep=True) if hasattr(matched_ce, "model_copy") else matched_ce
                )

    return bible


def _hydrate_bible_domain_specs(bible: MasterProductionBible) -> MasterProductionBible:
    """Populate any unset master and per-scene technical specs using domain archetype calibrators."""
    _before_upstream_snap = _upstream_manifest_snapshot(bible)
    arch = bible.domain_archetype or classify_brief_domain(f"{bible.project_title} {bible.logline}")
    bible.domain_archetype = arch

    if not bible.master_color_look:
        bible.master_color_look = get_domain_color_look(arch)
    if not bible.master_audio_mixer:
        bible.master_audio_mixer = get_domain_audio_mixer(arch)
    if not bible.master_lens_package:
        bible.master_lens_package = get_domain_optical_lens(arch)
    if not bible.virtual_production:
        bible.virtual_production = get_domain_virtual_production(arch)
    if not getattr(bible, "master_moco_rig", None):
        bible.master_moco_rig = get_domain_moco_rig(arch)
    if not getattr(bible, "master_lighting_rig", None):
        bible.master_lighting_rig = get_domain_lighting_rig(arch)
    if not getattr(bible, "master_dof_spec", None):
        bible.master_dof_spec = get_domain_dof_spec(arch)
    if not getattr(bible, "master_lut_spec", None):
        bible.master_lut_spec = get_domain_lut_spec(arch)
    if not getattr(bible, "master_spatial_audio", None):
        bible.master_spatial_audio = get_domain_spatial_audio_spec(arch)
    if not getattr(bible, "master_vfx_manifest", None):
        bible.master_vfx_manifest = get_domain_vfx_manifest(arch)
    if not getattr(bible, "master_hdr_spec", None):
        bible.master_hdr_spec = get_domain_hdr_spec(arch)
    if not getattr(bible, "master_stripboard_schedule", None):
        bible.master_stripboard_schedule = get_domain_stripboard_spec(arch, bible.scenes)
    if not getattr(bible, "master_film_emulation", None):
        bible.master_film_emulation = get_domain_film_emulation_spec(arch)
    if not getattr(bible, "master_slate_spec", None):
        bible.master_slate_spec = get_domain_clapper_slate_spec(
            arch, bible.scenes, project_title=bible.project_title
        )
    if not getattr(bible, "master_drone_spec", None):
        bible.master_drone_spec = get_domain_drone_spec(arch)
    if not getattr(bible, "master_aicp_bid", None):
        bible.master_aicp_bid = get_domain_aicp_bid_spec(bible)
    if not getattr(bible, "master_reframe_manifest", None):
        bible.master_reframe_manifest = get_domain_reframe_manifest(bible, bible.scenes)
    if not getattr(bible, "master_broadcast_qc", None):
        bible.master_broadcast_qc = get_domain_broadcast_qc_spec(bible, bible.scenes)
    if not getattr(bible, "master_continuity_blocking", None):
        bible.master_continuity_blocking = get_domain_continuity_blocking_spec(
            bible, bible.scenes, project_title=bible.project_title
        )
    if not getattr(bible, "master_client_review", None):
        bible.master_client_review = get_domain_client_review_spec(
            bible, bible.scenes, project_title=bible.project_title
        )
    if not getattr(bible, "master_c2pa_provenance", None):
        bible.master_c2pa_provenance = get_domain_c2pa_provenance_spec(
            bible, bible.scenes, project_title=bible.project_title
        )
    if not getattr(bible, "master_safety_risk", None):
        bible.master_safety_risk = get_domain_safety_risk_spec(
            bible, bible.scenes, project_title=bible.project_title
        )
    if not getattr(bible, "localization_manifest", None):
        from omni_director.tools.localization_adr import compile_localization_manifest
        bible.localization_manifest = compile_localization_manifest(bible)
    if not getattr(bible, "spotting_manifest", None):
        from omni_director.tools.editorial_spotting import build_spotting_manifest
        bible.spotting_manifest = build_spotting_manifest(bible)
    if not getattr(bible, "master_s3d_spec", None):
        from omni_director.tools.stereoscopic_3d import compile_s3d_manifest
        s3d_cal = get_domain_s3d_spec(arch)
        s3d_manifest = compile_s3d_manifest(bible)
        if s3d_cal.get("interaxial_distance_mm"):
            s3d_manifest.baseline_interaxial_mm = float(s3d_cal["interaxial_distance_mm"])
        if s3d_cal.get("max_parallax_budget_pct"):
            s3d_manifest.max_parallax_budget_pct = min(2.95, float(s3d_cal["max_parallax_budget_pct"]))
        bible.master_s3d_spec = s3d_manifest
    if not getattr(bible, "master_accessibility_spec", None):
        from omni_director.schemas import AdTargetAudience
        from omni_director.tools.accessibility_ad import compile_accessibility_manifest
        ad_cal = get_domain_accessibility_spec(arch)
        ad_manifest = compile_accessibility_manifest(bible)
        if ad_cal.get("target_audience"):
            try:
                ad_manifest.target_audience = AdTargetAudience(str(ad_cal["target_audience"]).lower())
            except ValueError:
                pass
        bible.master_accessibility_spec = ad_manifest
    if not getattr(bible, "master_wardrobe_prop_bible", None):
        from omni_director.tools.wardrobe_props import compile_wardrobe_prop_bible
        bible.master_wardrobe_prop_bible = _reconcile_three_slot_nano_banana_budget(
            bible,
            compile_wardrobe_prop_bible(bible),
        )
    if not getattr(bible, "master_render_economics_spec", None):
        from omni_director.tools.render_economics import (
            compile_render_economics_manifest,
            estimate_scene_compute_cost,
        )
        econ_cal = get_domain_render_economics_spec(arch)
        max_budget = float(econ_cal.get("max_render_budget_usd", 50.0))
        planned_takes = int(econ_cal.get("planned_takes_per_cut", 2))
        story_mode = getattr(bible, "storytelling_mode", StorytellingMode.MODE_A_PARALLEL_CUT)
        scene_mode = (
            "mode_b_6step"
            if story_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
            else str(econ_cal.get("default_prompt_mode", "mode_a_4step"))
        )
        scenes_list = list(getattr(bible, "scenes", None) or [])
        if scenes_list and planned_takes > 1:
            approx_total = sum(
                max(4, min(15, int(getattr(bible, "total_runtime_seconds", 32) or 32) // max(1, len(scenes_list))))
                * 0.25 * planned_takes + 0.15
                for _ in scenes_list
            )
            if approx_total > max_budget:
                planned_takes = max(1, min(planned_takes, int(max_budget // max(1.0, len(scenes_list) * 2.5))))
        for sc in scenes_list:
            if not getattr(sc, "compute_estimate_spec", None):
                sc.compute_estimate_spec = estimate_scene_compute_cost(
                    sc,
                    planned_takes=planned_takes,
                    mode=scene_mode,
                )
        bible.master_render_economics_spec = compile_render_economics_manifest(
            bible,
            max_budget_usd=max_budget,
        )
    if not getattr(bible, "master_motion_graphics", None):
        bible.master_motion_graphics = get_domain_motion_graphics_spec(bible)
    if not getattr(bible, "master_render_jobs", None):
        try:
            from omni_director.tools.render_orchestrator import (
                compile_render_job_manifest,
                format_render_job_token,
            )

            render_job_cal = get_domain_render_job_spec(arch)
            bible.master_render_jobs = compile_render_job_manifest(
                bible,
                domain_calibration=render_job_cal,
                dry_run=True,
            )
            _ = format_render_job_token
        except ImportError:
            pass
    if not getattr(bible, "master_pitch_treatment", None):
        from omni_director.tools.pitch_treatment import compile_pitch_treatment

        treatment_cal = get_domain_pitch_treatment_spec(arch)
        bible.master_pitch_treatment = compile_pitch_treatment(
            bible,
            domain_calibration=treatment_cal,
        )

    hydrate_imf_dcp_and_voice_ducking_specs(
        bible,
        get_domain_imf_dcp_profile(arch),
        get_domain_voice_ducking_profile(arch),
    )
    hydrate_color_scopes_and_archive_vault_specs(
        bible,
        get_domain_color_scopes_profile(arch),
        get_domain_archive_vault_profile(arch),
    )
    hydrate_location_scout_and_usd_specs(
        bible,
        fps=24.0,
        loc_profile=get_domain_location_scout_profile(arch),
        usd_profile=get_domain_usd_stage_profile(arch),
    )
    hydrate_matchmove_and_prompt_ab_specs(
        bible,
        fps=24.0,
        matchmove_profile=get_domain_matchmove_profile(arch),
        ab_profile=get_domain_prompt_ab_profile(arch),
    )
    hydrate_script_supervisor_and_foley_me_specs(
        bible,
        fps=24.0,
        script_supervisor_profile=get_domain_script_supervisor_profile(arch),
        foley_me_profile=get_domain_foley_me_profile(arch),
    )
    hydrate_rights_claims_and_power_dmx_specs(
        bible,
        rights_claims_profile=get_domain_rights_claims_profile(arch),
        power_dmx_profile=get_domain_power_dmx_profile(arch),
    )
    hydrate_vfx_turnover_and_insurance_wrap_specs(
        bible,
        vfx_turnover_profile=get_domain_vfx_turnover_profile(arch),
        insurance_wrap_profile=get_domain_insurance_wrap_profile(arch),
    )
    hydrate_editorial_conform_and_brand_revision_specs(
        bible,
        conform_profile=get_domain_editorial_conform_profile(arch),
        brand_profile=get_domain_brand_guardrail_profile(arch),
    )
    hydrate_dco_matrix_and_audio_turnover_specs(
        bible,
        dco_profile=get_domain_dco_matrix_profile(arch),
        audio_profile=get_domain_audio_turnover_profile(arch),
    )
    hydrate_equipment_rental_and_casting_hmu_specs(
        bible,
        equipment_profile=get_domain_equipment_rental_profile(arch),
        casting_profile=get_domain_casting_hmu_profile(arch),
    )
    hydrate_temporal_identity_and_crew_comms_specs(
        bible,
        temporal_profile=get_domain_temporal_identity_profile(arch),
        crew_profile=get_domain_crew_payroll_comms_profile(arch),
    )
    hydrate_packshot_and_finance_specs(
        bible,
        packshot_profile=get_domain_product_packshot_profile(arch),
        finance_profile=get_domain_production_finance_profile(arch),
    )
    hydrate_stunt_sfx_and_attention_specs(
        bible,
        stunt_sfx_profile=get_domain_stunt_sfx_profile(arch),
        attention_saliency_profile=get_domain_attention_saliency_profile(arch),
    )
    hydrate_storyboard_layers_and_post_cpm_specs(
        bible,
        storyboard_layers_profile=get_domain_storyboard_layers_profile(arch),
        post_schedule_profile=get_domain_post_schedule_profile(arch),
    )

    for idx, scene in enumerate(bible.scenes, 1):
        if not scene.speed_ramp:
            scene.speed_ramp = get_domain_speed_ramp(arch)
        if not scene.scene_color_look:
            scene.scene_color_look = bible.master_color_look
        if not scene.optical_lens:
            scene.optical_lens = bible.master_lens_package
        if not scene.virtual_production:
            scene.virtual_production = bible.virtual_production
        if not getattr(scene, "moco_rig", None):
            scene.moco_rig = bible.master_moco_rig
        if not getattr(scene, "lighting_rig", None):
            scene.lighting_rig = bible.master_lighting_rig
        if not getattr(scene, "dof_spec", None):
            scene.dof_spec = bible.master_dof_spec
        if not getattr(scene, "lut_spec", None):
            scene.lut_spec = bible.master_lut_spec
        if not getattr(scene, "spatial_audio", None):
            scene.spatial_audio = bible.master_spatial_audio
        if not getattr(scene, "vfx_compositing", None):
            scene.vfx_compositing = bible.master_vfx_manifest
        if not getattr(scene, "hdr_spec", None):
            scene.hdr_spec = bible.master_hdr_spec
        if not getattr(scene, "breakdown_sheet", None):
            scene.breakdown_sheet = extract_script_breakdown_sheet(scene, idx)
        if not getattr(scene, "film_emulation", None):
            scene.film_emulation = bible.master_film_emulation
        if not getattr(scene, "clapper_slate", None) and bible.master_slate_spec and len(bible.master_slate_spec.scenes) >= idx:
            scene.clapper_slate = bible.master_slate_spec.scenes[idx - 1]
        if not getattr(scene, "drone_flight", None):
            scene.drone_flight = bible.master_drone_spec
        if not getattr(scene, "reframe_spec", None):
            if bible.master_reframe_manifest and len(bible.master_reframe_manifest.scene_reframes) >= idx:
                scene.reframe_spec = bible.master_reframe_manifest.scene_reframes[idx - 1]
            else:
                scene.reframe_spec = synthesize_default_scene_reframe(
                    scene=scene, scene_index=idx, scene_title=scene.scene_title, domain=arch
                )
        if not getattr(scene, "broadcast_qc", None):
            if bible.master_broadcast_qc and len(bible.master_broadcast_qc.scene_qc_profiles) >= idx:
                scene.broadcast_qc = bible.master_broadcast_qc.scene_qc_profiles[idx - 1]
            else:
                scene.broadcast_qc = synthesize_default_scene_qc(
                    scene=scene, scene_index=idx, scene_title=scene.scene_title
                )
        if not getattr(scene, "blocking_spec", None):
            if bible.master_continuity_blocking and len(bible.master_continuity_blocking.scene_blockings) >= idx:
                scene.blocking_spec = bible.master_continuity_blocking.scene_blockings[idx - 1]
            else:
                prev_blk = bible.scenes[idx - 2].blocking_spec if idx > 1 else None
                scene.blocking_spec = synthesize_scene_blocking(
                    scene=scene, scene_index=idx, domain=arch, prev_blocking=prev_blk
                )
        if not getattr(scene, "review_signoff", None):
            if bible.master_client_review and len(bible.master_client_review.scene_reviews) >= idx:
                scene.review_signoff = bible.master_client_review.scene_reviews[idx - 1]
            else:
                scene.review_signoff = synthesize_scene_review_signoff(
                    scene=scene, scene_index=idx, domain=arch
                )
        if not getattr(scene, "c2pa_provenance", None):
            if bible.master_c2pa_provenance and len(bible.master_c2pa_provenance.scene_provenances) >= idx:
                scene.c2pa_provenance = bible.master_c2pa_provenance.scene_provenances[idx - 1]
            else:
                scene.c2pa_provenance = synthesize_scene_c2pa_provenance(
                    scene=scene, scene_index=idx, bible=bible, domain=arch
                )
        if not getattr(scene, "safety_risk", None):
            if bible.master_safety_risk and len(bible.master_safety_risk.scene_safety_specs) >= idx:
                scene.safety_risk = bible.master_safety_risk.scene_safety_specs[idx - 1]
            else:
                scene.safety_risk = assess_scene_hazards(
                    scene=scene, scene_index=idx, domain=arch, bible=bible
                )
        if not getattr(scene, "locale_tracks", None) and getattr(bible, "localization_manifest", None):
            loc_manifest = bible.localization_manifest
            tracks = []
            for terr in loc_manifest.territories:
                terr_cues = [c for c in loc_manifest.adr_cues if c.locale == terr.bcp47_tag]
                for cue, line_spec in zip(terr_cues, terr.lines):
                    if cue.scene_number == scene.scene_index:
                        tracks.append(line_spec)
            scene.locale_tracks = tracks
        if not getattr(scene, "edit_bridge_in", None) and getattr(bible, "spotting_manifest", None):
            for br in bible.spotting_manifest.bridges:
                if br.to_scene == scene.scene_index:
                    scene.edit_bridge_in = br
                    break
        if not getattr(scene, "s3d_spec", None) and getattr(bible, "master_s3d_spec", None):
            s3d_scenes = getattr(bible.master_s3d_spec, "scene_specs", None) or []
            matched_s3d = next(
                (sp for sp in s3d_scenes if getattr(sp, "scene_number", None) == scene.scene_index),
                None,
            )
            if matched_s3d is None and len(s3d_scenes) >= idx:
                matched_s3d = s3d_scenes[idx - 1]
            if matched_s3d is not None:
                scene.s3d_spec = matched_s3d
        if not getattr(scene, "accessibility_spec", None) and getattr(bible, "master_accessibility_spec", None):
            ad_profiles = getattr(bible.master_accessibility_spec, "scene_profiles", None) or []
            matched_ad = next(
                (ap for ap in ad_profiles if getattr(ap, "scene_number", None) == scene.scene_index),
                None,
            )
            if matched_ad is None and len(ad_profiles) >= idx:
                matched_ad = ad_profiles[idx - 1]
            if matched_ad is not None:
                scene.accessibility_spec = matched_ad
        if not getattr(scene, "art_continuity_spec", None) and getattr(bible, "master_wardrobe_prop_bible", None):
            art_specs = getattr(bible.master_wardrobe_prop_bible, "scene_art_specs", None) or []
            matched_art = next(
                (a for a in art_specs if getattr(a, "scene_index", None) == scene.scene_index),
                None,
            )
            if matched_art is None and len(art_specs) >= idx:
                matched_art = art_specs[idx - 1]
            if matched_art is not None:
                scene.art_continuity_spec = matched_art
        if not getattr(scene, "compute_estimate_spec", None) and getattr(bible, "master_render_economics_spec", None):
            econ_scenes = getattr(bible.master_render_economics_spec, "scene_estimates", None) or []
            matched_econ = next(
                (e for e in econ_scenes if getattr(e, "scene_index", None) == scene.scene_index),
                None,
            )
            if matched_econ is None and len(econ_scenes) >= idx:
                matched_econ = econ_scenes[idx - 1]
            if matched_econ is not None:
                scene.compute_estimate_spec = matched_econ
        if not getattr(scene, "motion_graphics_spec", None) and getattr(bible, "master_motion_graphics", None):
            gfx_scenes = getattr(bible.master_motion_graphics, "scene_graphics", None) or []
            matched_gfx = next(
                (g for g in gfx_scenes if getattr(g, "scene_index", None) == scene.scene_index),
                None,
            )
            if matched_gfx is None and len(gfx_scenes) >= idx:
                matched_gfx = gfx_scenes[idx - 1]
            if matched_gfx is not None:
                scene.motion_graphics_spec = matched_gfx
        if not getattr(scene, "render_job_spec", None) and getattr(bible, "master_render_jobs", None):
            rj_jobs = getattr(bible.master_render_jobs, "jobs", None) or []
            matched_rj = next(
                (j for j in rj_jobs if getattr(j, "scene_index", None) == scene.scene_index),
                None,
            )
            if matched_rj is None and len(rj_jobs) >= idx:
                matched_rj = rj_jobs[idx - 1]
            if matched_rj is not None:
                scene.render_job_spec = matched_rj
        if not getattr(scene, "treatment_spec", None) and getattr(bible, "master_pitch_treatment", None):
            tr_slides = [
                sl
                for sl in (getattr(bible.master_pitch_treatment, "slides", None) or [])
                if getattr(getattr(sl, "slide_type", None), "value", getattr(sl, "slide_type", None))
                == "scene_beat_spread"
            ]
            matched_tr = next(
                (sl for sl in tr_slides if getattr(sl, "scene_index", None) == scene.scene_index),
                None,
            )
            if matched_tr is None and len(tr_slides) >= idx:
                matched_tr = tr_slides[idx - 1]
            if matched_tr is not None:
                scene.treatment_spec = matched_tr

    # Hydrate PM-FEAT-034 LAST so all prior department specs are present for cross-department reconciliation.
    # Recompute OTIO coherence whenever unset OR any upstream manifest/scene spec was hydrated/changed.
    hydrate_picture_car_and_volumetric_scan_specs(bible)
    hydrate_underwater_marine_and_meteorological_specs(bible)
    hydrate_rf_spectrum_and_mocap_specs(bible)
    hydrate_high_speed_and_video_village_specs(bible)
    hydrate_grip_crane_and_set_construction_specs(bible)
    hydrate_production_sound_and_content_security_specs(bible)
    hydrate_set_medic_and_ocio_aces_specs(bible)
    hydrate_transportation_fleet_and_camera_exposure_specs(bible)
    upstream_changed = _upstream_manifest_snapshot(bible) != _before_upstream_snap
    if not getattr(bible, "master_otio_coherence", None) or upstream_changed:
        bible.master_otio_coherence = get_domain_otio_coherence_spec(bible)
    # Preserve domain-calibrated tax-rebate rate (e.g. kinetic_action 30.0% GA credit) if OTIO auto-reconcile
    # rebuilt master_production_finance without passing domain_profile["rebate_rate_pct"].
    _fin_post = getattr(bible, "master_production_finance", None)
    if _fin_post is not None and getattr(_fin_post, "tax_incentive", None) is not None:
        _fin_prof = get_domain_production_finance_profile(arch)
        _prof_jur = _fin_prof.get("jurisdiction")
        _prof_rate = _fin_prof.get("rebate_rate_pct")
        if (
            _prof_jur is not None
            and _prof_rate is not None
            and _fin_post.tax_incentive.jurisdiction == _prof_jur
            and abs(float(_fin_post.tax_incentive.rebate_rate_pct) - float(_prof_rate)) > 1e-6
        ):
            _ti = _fin_post.tax_incentive
            _ti.rebate_rate_pct = round(float(_prof_rate), 2)
            _ti.estimated_rebate_usd = round(_ti.qualified_spend_usd * (_ti.rebate_rate_pct / 100.0), 2)
            if _ti.estimated_rebate_usd <= 0.0:
                _ti.audit_cpa_fee_usd = 0.0
            else:
                _ti.audit_cpa_fee_usd = round(
                    min(_ti.estimated_rebate_usd * 0.20, max(1500.0, _ti.estimated_rebate_usd * 0.025)),
                    2,
                )
            _ti.net_effective_rebate_usd = round(max(0.0, _ti.estimated_rebate_usd - _ti.audit_cpa_fee_usd), 2)
            try:
                from omni_director.tools.production_finance_rebates import format_production_finance_token

                _fin_post.production_finance_token = ""
                _fin_post.production_finance_token = format_production_finance_token(_fin_post)
            except ImportError:
                pass
    coherence_tok = getattr(getattr(bible, "master_otio_coherence", None), "coherence_token", "")
    if coherence_tok:
        for sc in bible.scenes:
            if upstream_changed or not getattr(sc, "otio_sync_token", None):
                sc.otio_sync_token = coherence_tok

    return bible


for _bible_inst in [IKEA_ASMR_BIBLE, SEPHORA_PULSE_BIBLE, SEPHORA_EXTENSION_40S_BIBLE, KINETIC_FABRIC_BIBLE]:
    _hydrate_bible_domain_specs(_bible_inst)

def build_ikea_asmr_bible() -> MasterProductionBible:
    """Builds a fresh instance of the IKEA ASMR golden preset bible."""
    return IKEA_ASMR_BIBLE.model_copy(deep=True)


def build_sephora_pulse_bible() -> MasterProductionBible:
    """Builds a fresh instance of the SEPHORA London Pulse preset bible."""
    return SEPHORA_PULSE_BIBLE.model_copy(deep=True)


def build_sephora_extension_40s_bible() -> MasterProductionBible:
    """Builds a fresh instance of the SEPHORA 40s Continuous Extension preset bible."""
    return SEPHORA_EXTENSION_40S_BIBLE.model_copy(deep=True)


def build_kinetic_fabric_bible() -> MasterProductionBible:
    """Builds a fresh instance of the Kinetic Fabric preset bible."""
    return KINETIC_FABRIC_BIBLE.model_copy(deep=True)


def build_sephora_london_pulse_bible() -> MasterProductionBible:
    """Builds a fresh instance of the SEPHORA London Pulse preset bible."""
    return SEPHORA_LONDON_PULSE_BIBLE.model_copy(deep=True)


PRESETS: Dict[str, MasterProductionBible] = {
    "ikea-asmr": IKEA_ASMR_BIBLE,
    "sephora-pulse": SEPHORA_PULSE_BIBLE,
    "sephora-london-pulse": SEPHORA_LONDON_PULSE_BIBLE,
    "sephora-extension-40s": SEPHORA_EXTENSION_40S_BIBLE,
    "kinetic-fabric": KINETIC_FABRIC_BIBLE,
}
CURATED_PRESETS = PRESETS
GOLDEN_PRESET_BIBLES = PRESETS


ARCHETYPE_PRESET_FALLBACKS: Dict[str, str] = {
    "kinetic-action": "kinetic-fabric",
    "culinary-asmr": "ikea-asmr",
    "luxury-fashion": "sephora-pulse",
    "automotive-robotics": "kinetic-fabric",
    "tech-hardware": "sephora-pulse",
    "architectural-sanctuary": "ikea-asmr",
}


def create_bible(
    domain: Union[DomainArchetype, str] = "culinary_asmr",
    title: Optional[str] = None,
    project_title: Optional[str] = None,
    creative_brief: Optional[str] = None,
    scenes: Optional[List[ScenePromptSpec]] = None,
    **kwargs: Any,
) -> MasterProductionBible:
    """Creates a fully populated MasterProductionBible calibrated with domain specifications (PM-FEAT-015, PM-FEAT-016, PM-FEAT-017, PM-FEAT-018)."""
    domain_key = domain.value if hasattr(domain, "value") else str(domain).lower()
    resolved_title = title or project_title or f"Omni Director: {domain_key.replace('_', ' ').title()}"
    brief = creative_brief or f"Cinematic production showcasing {domain_key.replace('_', ' ')}."

    clean_domain = domain_key.replace("_", "-")
    preset_key = ARCHETYPE_PRESET_FALLBACKS.get(clean_domain, "ikea-asmr")
    base_bible = PRESETS.get(preset_key)

    if scenes is None and base_bible:
        bible = base_bible.model_copy(deep=True)
        bible.project_title = resolved_title
        bible.logline = brief
        bible.domain_archetype = domain_key
        _keep_bible_fields = frozenset({
            "version",
            "project_title",
            "logline",
            "creative_regime",
            "storytelling_mode",
            "aspect_ratio",
            "total_runtime_seconds",
            "color_palette",
            "characters",
            "environment",
            "camera_rig",
            "sonic_blueprint",
            "master_bgm",
            "nano_banana_assets",
            "scenes",
            "domain_archetype",
        })
        for _fname, _finfo in MasterProductionBible.model_fields.items():
            if _fname not in _keep_bible_fields and _finfo.default is None:
                setattr(bible, _fname, None)

        _keep_scene_fields = frozenset({
            "scene_index",
            "timestamp_range",
            "scene_title",
            "regime",
            "action_beats",
            "kinetic_contact_chain",
            "craft_camera",
            "diegetic_sonic",
            "omni_prose_prompt",
            "conversational_edit_deltas",
            "keyframe_spec",
        })
        for sc in bible.scenes:
            sc.locale_tracks = []
            for _sfname, _sfinfo in ScenePromptSpec.model_fields.items():
                if _sfname not in _keep_scene_fields and _sfinfo.default is None:
                    setattr(sc, _sfname, None)

        if kwargs:
            for _k, _v in kwargs.items():
                if _k in MasterProductionBible.model_fields:
                    try:
                        MasterProductionBible.__pydantic_validator__.validate_assignment(bible, _k, _v)
                    except Exception:
                        setattr(bible, _k, _v)
                elif hasattr(bible, _k):
                    setattr(bible, _k, _v)
    else:
        bible = MasterProductionBible(
            project_title=resolved_title,
            logline=brief,
            domain_archetype=domain_key,
            scenes=scenes or [],
            **kwargs,
        )

    return _hydrate_bible_domain_specs(bible)


def get_preset_bible(name: str) -> MasterProductionBible:
    """Retrieves a pre-configured MasterProductionBible preset by name."""
    clean_name = name.lower().replace("_", "-")
    if clean_name not in PRESETS and clean_name in ARCHETYPE_PRESET_FALLBACKS:
        clean_name = ARCHETYPE_PRESET_FALLBACKS[clean_name]
    if clean_name not in PRESETS:
        available = ", ".join(PRESETS.keys())
        raise ValueError(f"Unknown preset: '{name}'. Available presets: {available}")
    bible = PRESETS[clean_name].model_copy(deep=True)
    return _hydrate_bible_domain_specs(bible)


def create_preset_bible(
    preset_or_domain: Union[DomainArchetype, str] = "culinary_asmr",
    **kwargs: Any,
) -> MasterProductionBible:
    """Creates or retrieves a preset MasterProductionBible with full domain calibrations."""
    key = str(preset_or_domain.value if hasattr(preset_or_domain, "value") else preset_or_domain).lower().replace("_", "-")
    if key in PRESETS:
        bible = get_preset_bible(key)
        needs_rehydrate = False
        for k, v in kwargs.items():
            if hasattr(bible, k):
                if k in ("storytelling_mode", "domain_archetype") and getattr(bible, k) != v:
                    needs_rehydrate = True
                setattr(bible, k, v)
        if needs_rehydrate:
            _keep_bible_fields = frozenset({
                "version",
                "project_title",
                "logline",
                "creative_regime",
                "storytelling_mode",
                "aspect_ratio",
                "total_runtime_seconds",
                "color_palette",
                "characters",
                "environment",
                "camera_rig",
                "sonic_blueprint",
                "master_bgm",
                "nano_banana_assets",
                "scenes",
                "domain_archetype",
            })
            for _fname, _finfo in MasterProductionBible.model_fields.items():
                if _fname not in _keep_bible_fields and _finfo.default is None:
                    setattr(bible, _fname, None)
            _keep_scene_fields = frozenset({
                "scene_index",
                "timestamp_range",
                "scene_title",
                "regime",
                "action_beats",
                "kinetic_contact_chain",
                "craft_camera",
                "diegetic_sonic",
                "omni_prose_prompt",
                "conversational_edit_deltas",
                "keyframe_spec",
            })
            for sc in bible.scenes:
                sc.locale_tracks = []
                for _sfname, _sfinfo in ScenePromptSpec.model_fields.items():
                    if _sfname not in _keep_scene_fields and _sfinfo.default is None:
                        setattr(sc, _sfname, None)
            _hydrate_bible_domain_specs(bible)
        return bible
    return create_bible(domain=preset_or_domain, **kwargs)


get_preset = get_preset_bible

# Backfill golden preset constants with domain specs at module import time
for _p in PRESETS.values():
    _hydrate_bible_domain_specs(_p)




