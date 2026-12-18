import json
import math
import re
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple, Union
from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator

__version__ = "2.40.0"


class RegimeType(str, Enum):
    """The Prescription Spectrum: Low Prescription (Regime 1) vs High Prescription (Regime 2)."""
    REGIME_1_ATMOSPHERIC = "Regime 1: World-Knowledge & Atmospheric Flow"
    REGIME_2_KINETIC = "Regime 2: High-Kinetic & Precision Commercial"


class StorytellingMode(str, Enum):
    """Dual-Mode Storytelling: Parallel montage cuts vs continuous extension chains."""
    MODE_A_PARALLEL_CUT = "Mode A: Parallel Multi-Scene Cut (Montage)"
    MODE_B_CONTINUOUS_CHAIN = "Mode B: Continuous Scene Extension Chain (Oner)"


_MODE_B_REJECT_RE = re.compile(r"\bHYBRID\b", re.IGNORECASE)
_MODE_B_MATCH_RE = re.compile(
    r"^(?:B)$|\bMODE\s+B\b|\bMODEB\b|\bCONTINUOUS\b|\bEXTENSION\b|\bONER\b",
    re.IGNORECASE,
)


def is_mode_b(raw_mode: Any) -> bool:
    """Canonical Mode B detector matching ONLY Mode B continuous-extension modes.

    Matches MODE_B, B, CONTINUOUS, EXTENSION, and whole-word ONER across Enum values
    and strings while explicitly rejecting HYBRID, OWNER, TONER, None, bool, and non-strings.
    """
    if raw_mode is None or isinstance(raw_mode, bool):
        return False
    if raw_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN:
        return True
    if raw_mode == StorytellingMode.MODE_A_PARALLEL_CUT:
        return False
    val = raw_mode.value if isinstance(raw_mode, Enum) else raw_mode
    if not isinstance(val, str):
        return False
    norm = re.sub(r"[^A-Za-z0-9]+", " ", val).strip().upper()
    if not norm:
        return False
    if _MODE_B_REJECT_RE.search(norm):
        return False
    return bool(_MODE_B_MATCH_RE.search(norm))


class AspectRatio(str, Enum):
    """Supported cinematic aspect ratios."""
    RATIO_16_9 = "16:9"
    RATIO_9_16 = "9:16"
    RATIO_1_1 = "1:1"
    RATIO_2_39_1 = "2.39:1"


class DomainArchetype(str, Enum):
    """The 6 Commercial Domain Archetypes."""
    AUTOMOTIVE_ROBOTICS = "automotive_robotics"
    CULINARY_ASMR = "culinary_asmr"
    LUXURY_FASHION = "luxury_fashion"
    KINETIC_ACTION = "kinetic_action"
    TECH_HARDWARE = "tech_hardware"
    ARCHITECTURAL_SANCTUARY = "architectural_sanctuary"

    # Lowercase aliases
    automotive_robotics = "automotive_robotics"
    culinary_asmr = "culinary_asmr"
    luxury_fashion = "luxury_fashion"
    kinetic_action = "kinetic_action"
    tech_hardware = "tech_hardware"
    architectural_sanctuary = "architectural_sanctuary"


CommercialDomain = DomainArchetype



class DirectorIntakeQuestion(BaseModel):
    """High-leverage intake interrogation question."""
    question_id: int
    dimension: str
    question_text: str
    smart_default: str


class DirectorIntakeAnswers(BaseModel):
    """Synthesized answers from the 5-Question Intake Protocol."""
    raw_prompt: str = Field(..., description="Original user prompt or logline")
    regime: RegimeType = Field(default=RegimeType.REGIME_2_KINETIC)
    aspect_ratio: AspectRatio = Field(default=AspectRatio.RATIO_16_9)
    storytelling_mode: StorytellingMode = Field(default=StorytellingMode.MODE_A_PARALLEL_CUT)
    hero_anchors: str = Field(default="", description="Character wardrobe or product details")
    sonic_identity: str = Field(default="", description="Auditory style, tempo, and key foley")
    brand_guidelines: Optional[Dict[str, Any]] = Field(default_factory=dict)
    reference_urls: List[str] = Field(default_factory=list)


class CharacterTurnaroundSpec(BaseModel):
    """Anchor 1: Character & Wardrobe Turnaround Sheet (CHAR_TURNAROUND)."""
    name: str = Field(..., description="Character name or hero subject identifier")
    silhouette: str = Field(..., description="Physical build, height, hair, silhouette")
    wardrobe_polarity: str = Field(
        ...,
        description="High-contrast clothing colors and textures to prevent multi-character visual bleed"
    )
    movement_signature: str = Field(..., description="Gait, velocity, posture, physical behavior")
    generation_prompt: Optional[str] = Field(default=None, description="Nano Banana prompt")
    image_path: Optional[str] = Field(default=None, description="Local path or URI to rendered turnaround plate")
    svg_markup: Optional[str] = Field(default=None, description="Crisp SVG storyboard plate for dry-run/preview")


class MasterEnvironmentSpec(BaseModel):
    """Anchor 2: Master Architectural Environment Plate (ENV_MASTER_PLATE)."""
    location_name: str
    spatial_architecture: str = Field(..., description="Room dimensions, depth planes, floor materials")
    lighting_setup: str = Field(..., description="Key light angle, Kelvin temperature, bounce, fill")
    atmospheric_particles: str = Field(..., description="Air quality, dust motes, rain, mist, smoke")
    positive_invariants: List[str] = Field(
        default_factory=list,
        description="Physical fixtures that must remain geometrically rigid"
    )
    generation_prompt: Optional[str] = Field(default=None, description="Nano Banana prompt")
    image_path: Optional[str] = Field(default=None, description="Local path or URI to master environment plate")
    svg_markup: Optional[str] = Field(default=None, description="Crisp SVG storyboard plate for dry-run/preview")


class AscCdlSpec(BaseModel):
    """ASC CDL (American Society of Cinematographers Color Decision List) grading parameters."""
    slope: Tuple[float, float, float] = Field(default=(1.0, 1.0, 1.0), description="RGB Slope multiplier (gain)")
    offset: Tuple[float, float, float] = Field(default=(0.0, 0.0, 0.0), description="RGB Offset offset (lift)")
    power: Tuple[float, float, float] = Field(default=(1.0, 1.0, 1.0), description="RGB Power exponent (gamma)")
    saturation: float = Field(default=1.0, ge=0.0, le=4.0, description="Color saturation multiplier")


class ColorLookPreset(str, Enum):
    """Cinematic Look & Film Stock Presets."""
    REC709_NEUTRAL = "rec709_neutral"
    KODAK_5219_VISION3 = "kodak_5219_vision3"
    FUJI_ETERNA_500T = "fuji_eterna_500t"
    BLEACH_BYPASS_SILVER = "bleach_bypass_silver"
    TEAL_AND_ORANGE_BLOCKBUSTER = "teal_and_orange_blockbuster"
    MONOCHROME_PANATOMIC_X = "monochrome_panatomic_x"

    # Lowercase aliases
    rec709_neutral = "rec709_neutral"
    kodak_5219_vision3 = "kodak_5219_vision3"
    fuji_eterna_500t = "fuji_eterna_500t"
    bleach_bypass_silver = "bleach_bypass_silver"
    teal_and_orange_blockbuster = "teal_and_orange_blockbuster"
    monochrome_panatomic_x = "monochrome_panatomic_x"


class LutGridDimension(str, Enum):
    """3D LUT cube grid mesh resolution (PM-FEAT-012)."""
    GRID_17 = "17x17x17"
    GRID_33 = "33x33x33"
    GRID_65 = "65x65x65"

    # Shorthand aliases
    grid_17 = "17x17x17"
    grid_33 = "33x33x33"
    grid_65 = "65x65x65"
    dim_17 = "17x17x17"
    dim_33 = "33x33x33"
    dim_65 = "65x65x65"

    @property
    def cube_size(self) -> int:
        if "17" in self.value:
            return 17
        if "65" in self.value:
            return 65
        return 33


class ColorGamutTransform(str, Enum):
    """Camera sensor color space to display transform (PM-FEAT-012)."""
    ACESCG_TO_REC709 = "ACEScg to Rec.709 Gamma 2.4"
    ARRI_LOGC4_TO_REC709 = "ARRI LogC4 to Rec.709"
    RED_LOG3G10_TO_REC709 = "RED Log3G10 to Rec.709"
    SONY_SLOG3_TO_REC709 = "Sony S-Log3 to Rec.709"
    CANON_CLOG2_TO_REC709 = "Canon C-Log2 to Rec.709"
    BMD_FILM_GEN5_TO_REC709 = "Blackmagic Film Gen5 to Rec.709"
    REC709_NEUTRAL = "Rec.709 Neutral Passthrough"

    # Lowercase aliases
    acescg_to_rec709 = "ACEScg to Rec.709 Gamma 2.4"
    arri_logc4_to_rec709 = "ARRI LogC4 to Rec.709"
    red_log3g10_to_rec709 = "RED Log3G10 to Rec.709"
    sony_slog3_to_rec709 = "Sony S-Log3 to Rec.709"
    canon_clog2_to_rec709 = "Canon C-Log2 to Rec.709"
    bmd_film_gen5_to_rec709 = "Blackmagic Film Gen5 to Rec.709"
    rec709_neutral = "Rec.709 Neutral Passthrough"


class ThreeDimensionalLutSpec(BaseModel):
    """Professional 3D Cube Color Grading LUT Specification (PM-FEAT-012)."""
    model_config = ConfigDict(extra="allow")

    lut_title: str = Field(default="OMNI_DIRECTOR_MASTER_3DLUT", description="LUT title identifier in .cube file header")
    grid_dimension: LutGridDimension = Field(default=LutGridDimension.GRID_33, description="3D LUT cube resolution")
    gamut_transform: ColorGamutTransform = Field(default=ColorGamutTransform.ACESCG_TO_REC709, description="Input log color space to target display transform")
    domain_min: Tuple[float, float, float] = Field(default=(0.0, 0.0, 0.0), description="Input domain minimum limits (R, G, B)")
    domain_max: Tuple[float, float, float] = Field(default=(1.0, 1.0, 1.0), description="Input domain maximum limits (R, G, B)")
    cube_file_path: Optional[str] = Field(default=None, description="Relative or absolute path to generated .cube file")
    cdl_applied: Optional[AscCdlSpec] = Field(default=None, description="Baked ASC CDL grading transfer function")
    tetrahedral_interpolation: bool = Field(default=True, description="Enable tetrahedral hardware interpolation flag")
    shaper_lut_enabled: bool = Field(default=False, description="Enable 1D log shaper curve pre-allocation")
    colorist_notes: str = Field(default="", description="DIT / Supervising Colorist technical notes")

    @field_validator("grid_dimension", mode="before")
    @classmethod
    def normalize_grid_dimension(cls, v: Any) -> Any:
        if isinstance(v, int):
            return LutGridDimension.GRID_17 if v <= 17 else (LutGridDimension.GRID_65 if v >= 65 else LutGridDimension.GRID_33)
        if isinstance(v, str):
            v_clean = v.strip().lower()
            _map = {"17": LutGridDimension.GRID_17, "65": LutGridDimension.GRID_65, "33": LutGridDimension.GRID_33}
            return next((val for k, val in _map.items() if k in v_clean), v)
        return v

    @field_validator("gamut_transform", mode="before")
    @classmethod
    def normalize_gamut_transform(cls, v: Any) -> Any:
        if isinstance(v, str):
            v_clean = v.strip().lower()
            for member in ColorGamutTransform:
                if v_clean == member.value.lower() or v_clean == member.name.lower():
                    return member
            _map = {
                "arri": ColorGamutTransform.ARRI_LOGC4_TO_REC709,
                "red": ColorGamutTransform.RED_LOG3G10_TO_REC709,
                "sony": ColorGamutTransform.SONY_SLOG3_TO_REC709,
                "canon": ColorGamutTransform.CANON_CLOG2_TO_REC709,
                "blackmagic": ColorGamutTransform.BMD_FILM_GEN5_TO_REC709,
                "bmd": ColorGamutTransform.BMD_FILM_GEN5_TO_REC709,
                "aces": ColorGamutTransform.ACESCG_TO_REC709,
                "rec709": ColorGamutTransform.REC709_NEUTRAL,
                "rec.709": ColorGamutTransform.REC709_NEUTRAL
            }
            return next((val for k, val in _map.items() if k in v_clean), v)
        return v


class SceneColorContinuityReport(BaseModel):
    """Scene-to-scene color grade continuity and perceptual delta audit report (PM-FEAT-012)."""
    model_config = ConfigDict(extra="allow")

    is_continuous: bool = Field(default=True, description="Flag indicating whether color variance is within commercial broadcast tolerances")
    max_slope_delta: float = Field(default=0.0, description="Maximum RGB slope variance across consecutive scene cuts")
    max_offset_delta: float = Field(default=0.0, description="Maximum RGB offset variance")
    max_power_delta: float = Field(default=0.0, description="Maximum RGB power variance")
    saturation_delta: float = Field(default=0.0, description="Maximum color saturation variance")
    perceptual_delta_e_estimate: float = Field(default=0.0, description="Estimated CIEDE2000 color delta across consecutive scenes")
    warning_messages: List[str] = Field(default_factory=list, description="List of color continuity warnings or recommendations")
    scenes_evaluated: int = Field(default=0, description="Number of scenes analyzed in continuity audit")


# Alias for backward compatibility and tool integration
ColorContinuityAudit = SceneColorContinuityReport


class ColorLookSpec(BaseModel):
    """Scene or Master Color Grading specification."""
    look_preset: ColorLookPreset = Field(default=ColorLookPreset.REC709_NEUTRAL)
    working_color_space: str = Field(default="ACEScg", description="ACEScg, Rec.709, ARRI Wide Gamut 4")
    target_display: str = Field(default="Rec.709 Gamma 2.4", description="Target viewing transform")
    cdl: AscCdlSpec = Field(default_factory=AscCdlSpec)
    contrast_pivot: float = Field(default=0.435, ge=0.0, le=1.0)
    halation_bloom: float = Field(default=0.0, ge=0.0, le=1.0, description="Analog film halation level")
    lut_spec: Optional[ThreeDimensionalLutSpec] = Field(default=None, description="3D LUT .cube specification (PM-FEAT-012)")


class SpeedRampMode(str, Enum):
    """Dynamic speed ramping and time-warp modes."""
    CONSTANT_REALTIME = "constant_realtime"
    DECELERATION_IMPACT = "deceleration_impact"
    ACCELERATION_BURST = "acceleration_burst"
    SNAP_FREEZE_RESUME = "snap_freeze_resume"
    PULSE_TIME_DILATION = "pulse_time_dilation"

    # Lowercase aliases
    constant_realtime = "constant_realtime"
    deceleration_impact = "deceleration_impact"
    acceleration_burst = "acceleration_burst"
    snap_freeze_resume = "snap_freeze_resume"
    pulse_time_dilation = "pulse_time_dilation"


class SpeedRampCurveSpec(BaseModel):
    """Dynamic speed ramp and motion timing specification."""
    mode: SpeedRampMode = Field(default=SpeedRampMode.CONSTANT_REALTIME)
    base_fps: int = Field(default=24, ge=12, le=120)
    peak_capture_fps: int = Field(default=120, ge=24, le=1000)
    shutter_angle_deg: float = Field(default=180.0, ge=11.25, le=360.0)
    curve_keyframe_points: List[Tuple[float, float]] = Field(
        default_factory=lambda: [(0.0, 1.0), (1.0, 1.0)],
        description="List of (normalized_time_0_to_1, speed_multiplier)"
    )
    motion_blur_character: str = Field(
        default="natural 180-degree cinematic blur",
        description="Deterministic kinetic motion blur descriptor"
    )


class SensorFormat(str, Enum):
    """Cinematic camera sensor formats and physical active sensor gate dimensions."""
    SUPER_35 = "Super35 (24.89 x 18.66mm)"
    FULL_FRAME = "Full Frame (36.00 x 24.00mm)"
    ARRI_LF = "Large Format / ARRI LF (36.70 x 25.54mm)"
    IMAX_70MM = "IMAX 15/70mm (70.41 x 52.63mm)"
    VISTAVISION = "VistaVision (40.96 x 21.60mm)"

    # Lowercase / canonical aliases for resilient deserialization
    super_35 = "Super35 (24.89 x 18.66mm)"
    full_frame = "Full Frame (36.00 x 24.00mm)"
    arri_lf = "Large Format / ARRI LF (36.70 x 25.54mm)"
    imax_70mm = "IMAX 15/70mm (70.41 x 52.63mm)"
    vistavision = "VistaVision (40.96 x 21.60mm)"


class AnamorphicSqueeze(float, Enum):
    """Anamorphic optical squeeze ratio factors."""
    SPHERICAL_1_0X = 1.0
    ANAMORPHIC_1_33X = 1.33
    ANAMORPHIC_1_5X = 1.5
    ANAMORPHIC_1_8X = 1.8
    ANAMORPHIC_2_0X = 2.0


class OpticalLensSpec(BaseModel):
    """Cinematic optical lens and sensor framing specification (PM-FEAT-007)."""
    sensor_format: SensorFormat = Field(default=SensorFormat.FULL_FRAME)
    anamorphic_squeeze: float = Field(default=1.0, ge=1.0, le=2.0)
    focal_length_mm: int = Field(default=35, ge=10, le=500)
    aperture_t_stop: float = Field(default=2.8, ge=1.3, le=22.0)
    lens_series: str = Field(default="Cooke S4/i Prime")
    bokeh_characteristic: str = Field(default="circular 9-blade buttery falloff")
    chromatic_aberration: str = Field(default="zero-dispersion apochromatic")
    distortion_profile: str = Field(default="barrel 0.2% edge compression")
    horizontal_fov_deg: Optional[float] = None
    vertical_fov_deg: Optional[float] = None
    hyperfocal_distance_m: Optional[float] = None

    @field_validator("sensor_format", mode="before")
    @classmethod
    def normalize_sensor_format(cls, v: Any) -> Any:
        if isinstance(v, str):
            v_clean = v.strip().lower()
            if "super35" in v_clean or "super_35" in v_clean or "super 35" in v_clean:
                return SensorFormat.SUPER_35
            if "arri" in v_clean or "large format" in v_clean:
                return SensorFormat.ARRI_LF
            if "imax" in v_clean:
                return SensorFormat.IMAX_70MM
            if "vistavision" in v_clean or "vista" in v_clean:
                return SensorFormat.VISTAVISION
            if "full" in v_clean or "frame" in v_clean:
                return SensorFormat.FULL_FRAME
        return v


class ApertureIrisGeometry(str, Enum):
    """Aperture iris blade count and optical bokeh geometry (PM-FEAT-011)."""
    CIRCULAR = "circular_9_blade"
    CIRCULAR_9_BLADE = "circular_9_blade"
    CIRCULAR_11_BLADE = "circular_11_blade"
    POLYGONAL_7_BLADE = "polygonal_7_blade"
    ANAMORPHIC_OVAL_2X = "anamorphic_oval_2x"
    CAT_EYE_PERIPHERAL = "cat_eye_peripheral"
    STAR_6_POINT = "star_6_point"

    # Lowercase aliases
    circular = "circular_9_blade"
    circular_9_blade = "circular_9_blade"
    circular_11_blade = "circular_11_blade"
    polygonal_7_blade = "polygonal_7_blade"
    anamorphic_oval_2x = "anamorphic_oval_2x"
    cat_eye_peripheral = "cat_eye_peripheral"
    star_6_point = "star_6_point"


class OpticalAberrationProfile(BaseModel):
    """Optical lens aberration and imperfection profile (PM-FEAT-011)."""
    model_config = ConfigDict(extra="allow")

    chromatic_aberration: float = Field(default=0.15, ge=0.0, le=1.0, description="Lateral and axial chromatic dispersion fringing")
    spherical_aberration: float = Field(default=0.10, ge=0.0, le=1.0, description="Spherical aberration softness at wide aperture")
    coma: float = Field(default=0.05, ge=0.0, le=1.0, description="Comatic flare on peripheral point highlights")
    astigmatism: float = Field(default=0.05, ge=0.0, le=1.0, description="Sagittal vs tangential optical defocus variance")
    optical_vignetting: float = Field(default=0.20, ge=0.0, le=1.0, description="Mechanical cat-eye optical vignetting at frame edges")
    field_curvature: float = Field(default=0.08, ge=0.0, le=1.0, description="Petzval field curvature of focal plane")


class RackFocusTransitionCurve(str, Enum):
    """Rack focus timing and focus puller interpolation curves (PM-FEAT-011)."""
    CUBIC_EASE_IN_OUT = "cubic_ease_in_out"
    SMOOTHSTEP = "smoothstep"
    LINEAR = "linear"
    EXPONENTIAL_DECEL = "exponential_decel"
    S_CURVE = "s_curve"

    # Lowercase aliases
    cubic_ease_in_out = "cubic_ease_in_out"
    smoothstep = "smoothstep"
    linear = "linear"
    exponential_decel = "exponential_decel"
    s_curve = "s_curve"


class DepthOfFieldSpec(BaseModel):
    """Cinematic Depth of Field, Optical Physics & Focus Pulling specification (PM-FEAT-011)."""
    model_config = ConfigDict(extra="allow")

    focus_distance_m: float = Field(default=2.5, ge=0.1, le=1000.0, description="Critical subject plane focus distance in meters")
    aperture_f_stop: float = Field(default=2.0, ge=0.5, le=32.0, description="Working optical aperture (F-stop / T-stop)")
    focal_length_mm: int = Field(default=50, ge=10, le=500, description="Lens focal length in millimeters")
    sensor_format: SensorFormat = Field(default=SensorFormat.FULL_FRAME, description="Active camera sensor gate format")
    circle_of_confusion_mm: float = Field(default=0.030, ge=0.001, le=0.1, description="Circle of Confusion limit in millimeters")
    near_limit_m: Optional[float] = Field(default=None, description="Near depth of field limit in meters")
    far_limit_m: Optional[float] = Field(default=None, description="Far depth of field limit in meters (float or inf)")
    total_dof_m: Optional[float] = Field(default=None, description="Total depth of field range in meters")
    hyperfocal_m: Optional[float] = Field(default=None, description="Calculated optical hyperfocal distance in meters")
    iris_geometry: ApertureIrisGeometry = Field(default=ApertureIrisGeometry.CIRCULAR_9_BLADE, description="Aperture diaphragm blade geometry")
    aberration_profile: Optional[OpticalAberrationProfile] = Field(default_factory=OpticalAberrationProfile, description="Lens optical aberration characteristics")
    rack_focus_target_m: Optional[float] = Field(default=None, description="Secondary focus distance in meters for rack-focus transition")
    rack_focus_start_time: float = Field(default=0.0, ge=0.0, description="Start timestamp of focus transition in seconds")
    rack_focus_duration_s: float = Field(default=1.5, ge=0.1, le=10.0, description="Duration of rack-focus transition in seconds")
    rack_focus_curve: RackFocusTransitionCurve = Field(default=RackFocusTransitionCurve.CUBIC_EASE_IN_OUT, description="Interpolation curve for rack focus")
    bokeh_descriptor: str = Field(default="creamy circular specular highlights with soft gaussian roll-off", description="Bokeh texture descriptor")
    is_deep_focus: bool = Field(default=False, description="Whether shot utilizes deep focus (stopping down to hyperfocal)")

    @field_validator("iris_geometry", mode="before")
    @classmethod
    def normalize_iris(cls, v: Any) -> Any:
        if isinstance(v, str):
            v_clean = v.strip().lower().replace("-", "_").replace(" ", "_")
            for member in ApertureIrisGeometry:
                if v_clean == member.value:
                    return member
        return v

    @field_validator("rack_focus_curve", mode="before")
    @classmethod
    def normalize_curve(cls, v: Any) -> Any:
        if isinstance(v, str):
            v_clean = v.strip().lower().replace("-", "_").replace(" ", "_")
            for member in RackFocusTransitionCurve:
                if v_clean == member.value:
                    return member
        return v

    @field_validator("sensor_format", mode="before")
    @classmethod
    def normalize_sensor(cls, v: Any) -> Any:
        if isinstance(v, str):
            v_clean = v.strip().lower()
            if "super35" in v_clean or "super_35" in v_clean or "super 35" in v_clean:
                return SensorFormat.SUPER_35
            if "arri" in v_clean or "large format" in v_clean:
                return SensorFormat.ARRI_LF
            if "imax" in v_clean:
                return SensorFormat.IMAX_70MM
            if "vistavision" in v_clean or "vista" in v_clean:
                return SensorFormat.VISTAVISION
            if "full" in v_clean or "frame" in v_clean:
                return SensorFormat.FULL_FRAME
        return v


class DomainDofSpec(BaseModel):
    """Domain archetype depth of field and iris geometry specification (PM-FEAT-011)."""
    model_config = ConfigDict(extra="allow")

    focus_style: str = Field(..., description="Optical focus depth style descriptor")
    aperture_t_stop: float = Field(..., ge=0.5, le=32.0, description="Lens aperture T-stop")
    focal_length_mm: int = Field(..., ge=10, le=500, description="Lens focal length in mm")
    iris_geometry: str = Field(..., description="Aperture blade and iris bokeh geometry (e.g. nonagonal iris)")
    depth_character: str = Field(..., description="Depth of field behavior and focus transition character")
    description: str = Field(..., description="Summary string for prompt synthesis and reporting")

    def __getitem__(self, item: str) -> Any:
        return getattr(self, item)

    def get(self, item: str, default: Any = None) -> Any:
        return getattr(self, item, default)


class DomainLutSpec(BaseModel):
    """Domain archetype 3D LUT color science and film stock emulation specification (PM-FEAT-012)."""
    model_config = ConfigDict(extra="allow")

    lut_name: str = Field(..., description="Descriptive 3D LUT profile name")
    film_emulation: str = Field(..., description="Film stock or color science emulation profile")
    grid_size: int = Field(default=33, ge=17, le=65, description="3D LUT cube dimension grid (e.g. 33x33x33)")
    format: str = Field(default=".cube", description="LUT file format specification")
    cube_filename: str = Field(..., description="Exportable .cube file name")
    description: str = Field(..., description="Summary string for prompt synthesis and grading metadata")

    def __getitem__(self, item: str) -> Any:
        return getattr(self, item)

    def get(self, item: str, default: Any = None) -> Any:
        return getattr(self, item, default)


class LedWallGeometry(BaseModel):
    """Physical and digital geometry of the Virtual Production LED Volume."""
    shape: str = Field(default="curved_horseshoe")
    diameter_meters: float = Field(default=24.0, ge=5.0, le=100.0)
    height_meters: float = Field(default=6.5, ge=2.5, le=25.0)
    pixel_pitch_mm: float = Field(default=2.3)
    resolution_width_px: int = Field(default=15360)
    resolution_height_px: int = Field(default=2880)
    has_ceiling_led: bool = Field(default=True)
    has_floor_led: bool = Field(default=False)


class DmxLightingFixture(BaseModel):
    """DMX512 intelligent lighting fixture mapped to the stage."""
    fixture_id: str
    fixture_type: str = Field(default="Arri SkyPanel S360-C")
    dmx_universe: int = Field(default=1, ge=1, le=255)
    dmx_channel_start: int = Field(default=1, ge=1, le=512)
    intensity_percent: float = Field(default=85.0, ge=0.0, le=100.0)
    color_temp_kelvin: int = Field(default=5600, ge=2000, le=10000)
    gel_tint_cie_xy: Optional[Tuple[float, float]] = None

    @property
    def color_temperature_k(self) -> int:
        return self.color_temp_kelvin


class VirtualProductionStageSpec(BaseModel):
    """Virtual Production LED Volume and Unreal Engine ICVFX Stage manifest (PM-FEAT-008)."""
    stage_name: str = Field(default="StageCraft Volume Alpha")
    led_wall: LedWallGeometry = Field(default_factory=LedWallGeometry)
    frustum_tracking_protocol: str = Field(default="FreeD / OptiTrack Active Optical")
    ue_ndisplay_config_version: str = Field(default="5.4")
    parallax_depth_planes: Dict[str, float] = Field(
        default_factory=lambda: {
            "foreground_prop_m": 1.5,
            "actor_stage_m": 3.5,
            "led_wall_m": 8.0,
            "virtual_bg_infinity_m": 500.0,
        }
    )
    dmx_lighting_rig: List[DmxLightingFixture] = Field(default_factory=list)
    lut_calibration_profile: str = Field(default="ACEScg_OCIO_v1.3")

    @property
    def dmx_fixtures(self) -> List[DmxLightingFixture]:
        return self.dmx_lighting_rig


class MotionControlRigType(str, Enum):
    """Robotic Motion Control (MoCo) camera rig types (PM-FEAT-009)."""
    BOLT_CINEBOT = "bolt_cinebot"
    TECHNOCRANE = "technocrane"
    CABLECAM = "cablecam"
    STEADICAM = "steadicam"
    DRONE_FPV = "drone_fpv"
    RUSSIAN_ARM = "russian_arm"
    MOTORIZED_DOLLY = "motorized_dolly"

    # Lowercase aliases
    bolt_cinebot = "bolt_cinebot"
    technocrane = "technocrane"
    cablecam = "cablecam"
    steadicam = "steadicam"
    drone_fpv = "drone_fpv"
    russian_arm = "russian_arm"
    motorized_dolly = "motorized_dolly"


class TrajectoryWaypoint6DOF(BaseModel):
    """6-DOF spatial waypoint for high-speed motion control camera trajectories."""
    timecode_sec: float = Field(default=0.0, ge=0.0, description="Timecode timestamp in seconds from shot start")
    x_meters: float = Field(default=0.0, description="X translation coordinate in meters (stage coordinate space)")
    y_meters: float = Field(default=0.0, description="Y translation coordinate in meters (stage coordinate space)")
    z_meters: float = Field(default=1.5, description="Z elevation coordinate in meters above stage floor")
    roll_deg: float = Field(default=0.0, description="Camera roll angle in degrees")
    pitch_deg: float = Field(default=0.0, description="Camera pitch angle in degrees")
    yaw_deg: float = Field(default=0.0, description="Camera yaw angle in degrees")
    velocity_mps: float = Field(default=0.0, ge=0.0, description="Camera instantaneous velocity in meters per second")


class MocoRigSpec(BaseModel):
    """Motion Control (MoCo) robotic camera rig specification (PM-FEAT-009)."""
    rig_type: MotionControlRigType = Field(default=MotionControlRigType.BOLT_CINEBOT)
    payload_kg: float = Field(default=15.0, ge=0.5, le=100.0, description="Maximum camera package payload in kilograms")
    track_length_meters: float = Field(default=6.0, ge=0.0, le=100.0, description="Linear track length in meters (0 if stationary arm)")
    max_velocity_mps: float = Field(default=4.5, ge=0.1, le=25.0, description="Peak track / arm velocity in meters per second")
    waypoints: List[TrajectoryWaypoint6DOF] = Field(default_factory=list, description="6-DOF trajectory waypoints")
    locked_roll_stabilization: bool = Field(default=True, description="True if 3-axis horizon / roll lock is mechanically active")
    mechanical_backlash_mm: float = Field(default=0.05, ge=0.0, le=5.0, description="Repeatability tolerance / gear backlash in millimeters")

    @field_validator("rig_type", mode="before")
    @classmethod
    def normalize_rig_type(cls, v: Any) -> Any:
        if isinstance(v, str):
            v_clean = v.strip().lower().replace("-", "_").replace(" ", "_")
            for member in MotionControlRigType:
                if v_clean == member.value:
                    return member
            for member in MotionControlRigType:
                if member.value in v_clean:
                    return member
        return v


class LightingFixtureRole(str, Enum):
    """Calibrated studio lighting fixture functional roles (PM-FEAT-010)."""
    KEY_LIGHT = "key_light"
    FILL_LIGHT = "fill_light"
    RIM_BACKLIGHT = "rim_backlight"
    KICKER = "kicker"
    PRACTICALS = "practicals"
    OVERHEAD_AMBIENT = "overhead_ambient"

    # Lowercase aliases
    key_light = "key_light"
    fill_light = "fill_light"
    rim_backlight = "rim_backlight"
    kicker = "kicker"
    practicals = "practicals"
    overhead_ambient = "overhead_ambient"


class DiffusionGrade(str, Enum):
    """Studio lighting diffusion materials and grades (PM-FEAT-010)."""
    HARD_SPECULAR = "hard_specular"
    QUARTER_GRID = "quarter_grid"
    HALF_GRID = "half_grid"
    FULL_GRID = "full_grid"
    HAMPSHIRE_FROST = "hampshire_frost"
    BLEACHED_MUSLIN = "bleached_muslin"
    CHIMERA_SOFTBOX = "chimera_softbox"

    # Lowercase aliases
    hard_specular = "hard_specular"
    quarter_grid = "quarter_grid"
    half_grid = "half_grid"
    full_grid = "full_grid"
    hampshire_frost = "hampshire_frost"
    bleached_muslin = "bleached_muslin"
    chimera_softbox = "chimera_softbox"


class ParticulateHazeType(str, Enum):
    """Volumetric atmospheric haze and particulate suspension types (PM-FEAT-010)."""
    CLEAN_AIR = "clean_air"
    MINERAL_HAZE = "mineral_haze"
    OIL_FOG = "oil_fog"
    CRYOGENIC_SMOKE = "cryogenic_smoke"
    ATMOSPHERIC_DUST = "atmospheric_dust"

    # Lowercase aliases
    clean_air = "clean_air"
    mineral_haze = "mineral_haze"
    oil_fog = "oil_fog"
    cryogenic_smoke = "cryogenic_smoke"
    atmospheric_dust = "atmospheric_dust"


class StudioLightFixtureSpec(BaseModel):
    """Individual calibrated studio lighting fixture specification (PM-FEAT-010)."""
    fixture_id: str = Field(..., description="Unique fixture identifier (e.g. 'KEY_01', 'RIM_02')")
    role: LightingFixtureRole = Field(default=LightingFixtureRole.KEY_LIGHT)
    fixture_type: str = Field(default="ARRI SkyPanel S360-C", description="Fixture model or lamphead type")
    cct_kelvin: int = Field(default=5600, ge=1800, le=12000, description="Correlated Color Temperature in Kelvin")
    lux_intensity: float = Field(default=2500.0, ge=0.0, description="Incident illumination intensity in lux at target")
    beam_angle_deg: float = Field(default=45.0, ge=5.0, le=180.0, description="Beam spread angle in degrees")
    diffusion_grade: DiffusionGrade = Field(default=DiffusionGrade.HALF_GRID)
    distance_meters: float = Field(default=3.5, ge=0.1, le=50.0, description="Physical distance from subject in meters")
    dmx_channel: int = Field(default=1, ge=1, le=512, description="DMX512 start channel address")

    @field_validator("role", mode="before")
    @classmethod
    def normalize_role(cls, v: Any) -> Any:
        if isinstance(v, str):
            v_clean = v.strip().lower().replace("-", "_").replace(" ", "_")
            for member in LightingFixtureRole:
                if v_clean == member.value:
                    return member
        return v

    @field_validator("diffusion_grade", mode="before")
    @classmethod
    def normalize_diffusion(cls, v: Any) -> Any:
        if isinstance(v, str):
            v_clean = v.strip().lower().replace("-", "_").replace(" ", "_")
            for member in DiffusionGrade:
                if v_clean == member.value:
                    return member
        return v


class AtmosphericHazeSpec(BaseModel):
    """Volumetric atmospheric haze and optical scattering specification (PM-FEAT-010)."""
    haze_type: ParticulateHazeType = Field(default=ParticulateHazeType.MINERAL_HAZE)
    particulate_density: float = Field(default=0.15, ge=0.0, le=1.0, description="Normalized particulate suspension density (0.0=none, 1.0=dense)")
    scattering_coefficient: float = Field(default=0.45, ge=0.0, le=1.0, description="Rayleigh/Mie forward scattering coefficient")
    shaft_visibility: float = Field(default=0.6, ge=0.0, le=1.0, description="Volumetric light shaft visibility ratio")

    @field_validator("haze_type", mode="before")
    @classmethod
    def normalize_haze(cls, v: Any) -> Any:
        if isinstance(v, str):
            v_clean = v.strip().lower().replace("-", "_").replace(" ", "_")
            for member in ParticulateHazeType:
                if v_clean == member.value:
                    return member
        return v


class LightingRigSpec(BaseModel):
    """Complete calibrated multi-fixture lighting rig and atmospheric environment (PM-FEAT-010)."""
    fixtures: List[StudioLightFixtureSpec] = Field(default_factory=list, description="Calibrated lighting fixtures")
    key_to_fill_ratio: float = Field(default=4.0, ge=1.0, le=64.0, description="Key-to-fill contrast lighting ratio (e.g. 4.0 for 4:1)")
    key_to_rim_ratio: float = Field(default=2.0, ge=0.1, le=32.0, description="Key-to-rim accent separation ratio")
    total_lux: float = Field(default=5000.0, ge=0.0, description="Estimated total aggregate incident lux at key subject plane")
    atmospheric_haze: Optional[AtmosphericHazeSpec] = Field(default=None, description="Volumetric particulate atmospheric haze profile")


class CraftCameraSpec(BaseModel):
    """Kinetic Camera Grammar (CRAFT Framework)."""
    rig_type: str = Field(..., description="Locked-off tripod, Dolly track, Steadicam, Technocrane, etc.")
    focal_length_mm: int = Field(default=35, ge=10, le=500, description="Focal length in millimeters (10mm to 500mm)")
    composition: str = Field(..., description="Framing geometry, horizon line, rule of thirds, subject placement")
    route: str = Field(..., description="Trajectory vector, pan/tilt/roll axis, dolly speed")
    action_anchor: str = Field(..., description="Physical subject or contact point that guides tracking")
    focus_axis: str = Field(..., description="Depth of field, rack focus timing, 180-degree axis lock")
    tone_rig: str = Field(..., description="Lens characteristics, anamorphic bokeh, optical texture")
    shutter_angle_deg: float = Field(default=180.0, ge=11.25, le=360.0, description="Shutter angle in degrees (e.g. 180.0 standard, 90.0 staccato)")
    shutter_timing_token: Optional[str] = Field(default=None, description="Cinematic shutter timing prompt token (e.g. '180° shutter at 1/48s')")
    optical_lens: Optional[OpticalLensSpec] = Field(default=None, description="Detailed optical lens and sensor framing specification")
    moco_rig: Optional[MocoRigSpec] = Field(default=None, description="Robotic motion control rig specification (PM-FEAT-009)")
    dof_spec: Optional[DepthOfFieldSpec] = Field(default=None, description="Depth of field, optical physics, and rack focus specification (PM-FEAT-011)")

    def to_summary(self) -> str:
        return f"{self.rig_type} ({self.focal_length_mm}mm) | {self.composition} | Route: {self.route}"


class KineticContactChain(BaseModel):
    """Seedance 2.5 5-Stage Physical Kinetic Contact Chain."""
    initiation: str = Field(..., description="Starting posture, pre-motion anticipation, velocity vector")
    contact_point: str = Field(..., description="Exact microscopic physical interface where force applies")
    force_transfer: str = Field(..., description="Newtonian energy transfer: deformation, acceleration, impulse")
    environmental_evidence: str = Field(..., description="Physical marks, sound wave, dust puffs, skid marks")
    recovery_stance: str = Field(..., description="Momentum dissipation, settling oscillation, static equilibrium")

    def to_chain_str(self) -> str:
        return (
            f"1. Initiation: {self.initiation} -> "
            f"2. Contact: {self.contact_point} -> "
            f"3. Transfer: {self.force_transfer} -> "
            f"4. Evidence: {self.environmental_evidence} -> "
            f"5. Recovery: {self.recovery_stance}"
        )

    def to_prompt_string(self) -> str:
        return self.to_chain_str()


class ActionBeatSpec(BaseModel):
    """A single serialized cause-and-effect action beat within a 10s window."""
    beat_index: int = Field(default=1, ge=1, le=3)
    timestamp: str = Field(default="00:00 - 00:03", description="Timing marker, e.g. '00:00 - 00:03'")
    description: str = Field(default="", description="Concrete physical event or action")
    beat_title: Optional[str] = None
    timecode: Optional[str] = None
    action_description: Optional[str] = None

    @model_validator(mode="before")
    @classmethod
    def normalize_beat(cls, data: Any) -> Any:
        if isinstance(data, cls):
            return data
        if isinstance(data, dict):
            if "timecode" in data and ("timestamp" not in data or not data["timestamp"]):
                data["timestamp"] = data["timecode"]
            if "action_description" in data and ("description" not in data or not data["description"]):
                data["description"] = data["action_description"]
            if "beat_title" in data and ("description" not in data or not data["description"]):
                data["description"] = data["beat_title"]
        return data

    def __str__(self) -> str:
        desc = self.description or self.action_description or self.beat_title or ""
        title = self.beat_title or f"Beat {self.beat_index}"
        return f"{title}: {desc}".strip()


class DiegeticSonicSpec(BaseModel):
    """Synchronized diegetic audio and foley generated natively inside Gemini Omni."""
    foley_cues: List[str] = Field(default_factory=list, description="Tactile material sounds (snaps, friction, thuds)")
    dialogue_lines: List[str] = Field(default_factory=list, description="Exact spoken dialogue with speaker attribution")
    room_acoustics: str = Field(..., description="Reverb decay, space dampening, environmental rumble")


class MasterBgmSpec(BaseModel):
    """Master musical score blueprint for Lyria / Google Audio / <audio> reference."""
    track_title: str
    genre_style: str = Field(..., description="Musical genre and aesthetic")
    tempo_bpm: int = Field(..., ge=40, le=220)
    key_signature: str = Field(..., description="e.g. D Major, F Minor")
    instrumentation: List[str] = Field(default_factory=list)
    stems: Dict[str, str] = Field(
        default_factory=lambda: {
            "percussion": "Rhythmic pulse and transient acoustic hits",
            "bass": "Sub-harmonic foundation and low-end drone",
            "harmony": "Mid-range chord progression and ambient pads",
            "lead": "Hero melodic motif or lead arpeggio",
        },
        description="Acoustic stem layers for dynamic mixing and foley sidechaining"
    )
    dynamic_arc: str = Field(..., description="Progression across runtime (Intro, Build, Climax, Outro)")
    lyria_prompt: str = Field(..., description="Ready-to-use text prompt for Lyria / audio model")


class StemType(str, Enum):
    """Post-production audio stem types."""
    DIALOGUE = "dialogue"
    FOLEY = "foley"
    AMBIENCE = "ambience"
    MUSIC = "music"

    # Lowercase aliases
    dialogue = "dialogue"
    foley = "foley"
    ambience = "ambience"
    music = "music"


class StemChannelStrip(BaseModel):
    """Individual audio stem mixer channel settings."""
    stem: StemType
    label: str
    gain_db: float = Field(default=0.0, ge=-60.0, le=12.0)
    pan: float = Field(default=0.0, ge=-1.0, le=1.0)
    muted: bool = False
    solo: bool = False
    target_lufs: float = Field(default=-24.0, ge=-36.0, le=-12.0)


def _default_audio_stem_channels() -> Dict[str, StemChannelStrip]:
    return {
        "dialogue": StemChannelStrip(stem=StemType.DIALOGUE, label="Dialogue", gain_db=0.0, pan=0.0, target_lufs=-18.0),
        "foley": StemChannelStrip(stem=StemType.FOLEY, label="Foley / SFX", gain_db=0.0, pan=0.0, target_lufs=-20.0),
        "ambience": StemChannelStrip(stem=StemType.AMBIENCE, label="Ambience", gain_db=-3.0, pan=0.0, target_lufs=-24.0),
        "music": StemChannelStrip(stem=StemType.MUSIC, label="BGM Score", gain_db=-2.0, pan=0.0, target_lufs=-18.0),
    }


class AudioStemMixerSpec(BaseModel):
    """Complete 4-stem post-production audio mixing blueprint."""
    master_gain_db: float = Field(default=0.0, ge=-60.0, le=6.0)
    master_lufs_target: float = Field(default=-23.0, description="EBU R128 (-23 LUFS) or ATSC A/85 (-24 LUFS)")
    channels: Dict[str, StemChannelStrip] = Field(default_factory=_default_audio_stem_channels)

    @model_validator(mode="before")
    @classmethod
    def normalize_channels(cls, data: Any) -> Any:
        if isinstance(data, dict) and "channels" in data and isinstance(data["channels"], dict):
            norm_channels = {}
            for k, v in data["channels"].items():
                key_str = k.value if hasattr(k, "value") else str(k)
                norm_channels[key_str] = v
            data["channels"] = norm_channels
        return data

    def __getitem__(self, key: Union[str, StemType]) -> StemChannelStrip:
        key_str = key.value if hasattr(key, "value") else str(key)
        return self.channels[key_str]

    def __contains__(self, key: Union[str, StemType]) -> bool:
        key_str = key.value if hasattr(key, "value") else str(key)
        return key_str in self.channels

    def get(self, key: Union[str, StemType], default: Any = None) -> Any:
        key_str = key.value if hasattr(key, "value") else str(key)
        return self.channels.get(key_str, default)

    @classmethod
    def create_default(cls) -> "AudioStemMixerSpec":
        return cls(
            master_gain_db=0.0,
            master_lufs_target=-23.0,
            channels=_default_audio_stem_channels(),
        )


class AcousticMaterialType(str, Enum):
    """Calibrated acoustic surface absorption materials (PM-FEAT-013)."""
    MARBLE_GLASS = "marble_glass"
    HARDWOOD_CONCRETE = "hardwood_concrete"
    STUDIO_ACOUSTIC_FOAM = "studio_acoustic_foam"
    FURNISHED_RESIDENTIAL = "furnished_residential"
    AUTOMOTIVE_CABIN = "automotive_cabin"
    OPEN_OUTDOOR_DIFFUSE = "open_outdoor_diffuse"

    # Lowercase aliases
    marble_glass = "marble_glass"
    hardwood_concrete = "hardwood_concrete"
    studio_acoustic_foam = "studio_acoustic_foam"
    furnished_residential = "furnished_residential"
    automotive_cabin = "automotive_cabin"
    open_outdoor_diffuse = "open_outdoor_diffuse"


class AcousticRoomImpulseResponse(BaseModel):
    """Room Impulse Response (RIR) acoustic profile and RT60 decay (PM-FEAT-013)."""
    room_name: str = Field(default="Studio Soundstage", description="Descriptive acoustic room environment name")
    room_volume_m3: float = Field(default=150.0, ge=1.0, description="Enclosure interior volume in cubic meters")
    surface_area_m2: float = Field(default=180.0, ge=1.0, description="Total boundary surface area in square meters")
    rt60_decay_sec: float = Field(default=0.45, ge=0.01, le=10.0, description="Sabine/Eyring reverberation decay time to -60dB")
    eyring_rt60_seconds: float = Field(default=0.41, ge=0.01, le=10.0, description="Eyring reverberation decay time to -60dB")
    early_reflections_ms: float = Field(default=18.0, ge=0.0, description="Delay of first prominent reflection in milliseconds")
    air_absorption_hf_db_per_m: float = Field(default=0.02, ge=0.0, description="High-frequency atmospheric attenuation per meter")
    wall_material: AcousticMaterialType = Field(default=AcousticMaterialType.STUDIO_ACOUSTIC_FOAM, description="Boundary material absorption class")

    @property
    def rt60_seconds(self) -> float:
        return self.rt60_decay_sec

    @field_validator("wall_material", mode="before")
    @classmethod
    def normalize_material(cls, v: Any) -> Any:
        if isinstance(v, str):
            v_clean = v.strip().lower().replace("-", "_").replace(" ", "_")
            for member in AcousticMaterialType:
                if v_clean == member.value:
                    return member
            for member in AcousticMaterialType:
                if member.value in v_clean:
                    return member
        return v


class DolbyAtmosBedFormat(str, Enum):
    """Spatial audio soundfield delivery formats (PM-FEAT-013)."""
    BED_7_1_4 = "bed_7_1_4"
    BED_5_1_2 = "bed_5_1_2"
    AMBISONIC_B_FORMAT = "ambisonic_b_format"
    AMBISONIC_HOA_3RD_ORDER = "ambisonic_hoa_3rd_order"
    BINAURAL_HRTF = "binaural_hrtf"

    # Lowercase aliases
    bed_7_1_4 = "bed_7_1_4"
    bed_5_1_2 = "bed_5_1_2"
    ambisonic_b_format = "ambisonic_b_format"
    ambisonic_hoa_3rd_order = "ambisonic_hoa_3rd_order"
    binaural_hrtf = "binaural_hrtf"


class SpatialCoordinate3D(BaseModel):
    """Spherical / Cartesian 3D spatial coordinate for audio objects (PM-FEAT-013)."""
    azimuth_deg: float = Field(default=0.0, ge=-180.0, le=180.0, description="Horizontal angle in degrees (-180° to +180°, 0° = direct front)")
    elevation_deg: float = Field(default=0.0, ge=-90.0, le=90.0, description="Vertical angle in degrees (-90° Nadir to +90° Zenith, 0° = ear height)")
    distance_meters: float = Field(default=1.0, ge=0.1, le=100.0, description="Radial distance from listener in meters")
    spread_deg: float = Field(default=0.0, ge=0.0, le=360.0, description="Apparent sound source angular width in degrees")


class SpatialAudioObjectSpec(BaseModel):
    """Dynamic spatial audio object with 3D coordinate and trajectory (PM-FEAT-013)."""
    object_id: str = Field(..., description="Unique audio object identifier (e.g. 'obj_foley_footsteps')")
    stem_type: Union[StemType, str] = Field(default=StemType.FOLEY, description="Associated audio stem channel")
    label: str = Field(default="", description="Descriptive sound source label")
    initial_position: SpatialCoordinate3D = Field(default_factory=SpatialCoordinate3D)
    trajectory_waypoints: List[SpatialCoordinate3D] = Field(default_factory=list, description="3D waypoints for panning motion")
    lfe_send_db: float = Field(default=-12.0, le=0.0, description="Subwoofer LFE channel send level in decibels")
    directivity_cone_deg: float = Field(default=360.0, ge=10.0, le=360.0, description="Source emission directivity cone in degrees")

    @field_validator("stem_type", mode="before")
    @classmethod
    def normalize_stem(cls, v: Any) -> Any:
        if isinstance(v, str):
            v_clean = v.strip().lower()
            for member in StemType:
                if v_clean == member.value:
                    return member
        return v


class SpatialAudioSoundfieldSpec(BaseModel):
    """Complete 3D spatial soundfield and acoustic environment specification (PM-FEAT-013)."""
    bed_format: DolbyAtmosBedFormat = Field(default=DolbyAtmosBedFormat.BED_7_1_4, description="Multichannel speaker layout or ambisonic order")
    room_acoustics: AcousticRoomImpulseResponse = Field(default_factory=AcousticRoomImpulseResponse, description="Physical enclosure acoustic response")
    audio_objects: List[SpatialAudioObjectSpec] = Field(default_factory=list, description="Positioned spatial audio objects")
    binaural_rendering_enabled: bool = Field(default=True, description="Enables HRTF binaural headphone synthesis preview")

    @field_validator("bed_format", mode="before")
    @classmethod
    def normalize_bed_format(cls, v: Any) -> Any:
        if isinstance(v, str):
            v_clean = v.strip().lower().replace("-", "_").replace(" ", "_").replace(".", "_")
            for member in DolbyAtmosBedFormat:
                if v_clean == member.value:
                    return member
            for member in DolbyAtmosBedFormat:
                if member.value in v_clean:
                    return member
        return v

    @property
    def acoustic_room(self) -> AcousticRoomImpulseResponse:
        return self.room_acoustics


class VfxRenderPassType(str, Enum):
    """Standardized multi-pass VFX render pass decomposition channels (PM-FEAT-014)."""
    BEAUTY_RGB = "beauty_rgb"
    DIFFUSE_ALBEDO = "diffuse_albedo"
    SPECULAR_ROUGHNESS = "specular_roughness"
    SURFACE_NORMALS = "surface_normals"
    DEPTH_Z_PASS = "depth_z_pass"
    AMBIENT_OCCLUSION = "ambient_occlusion"
    CRYPTOMATTE_OBJECT = "cryptomatte_object"
    CRYPTOMATTE_MATERIAL = "cryptomatte_material"
    EMISSIVE_LIGHTING = "emissive_lighting"
    MOTION_VECTORS = "motion_vectors"

    # Lowercase aliases
    beauty_rgb = "beauty_rgb"
    diffuse_albedo = "diffuse_albedo"
    specular_roughness = "specular_roughness"
    surface_normals = "surface_normals"
    depth_z_pass = "depth_z_pass"
    ambient_occlusion = "ambient_occlusion"
    cryptomatte_object = "cryptomatte_object"
    cryptomatte_material = "cryptomatte_material"
    emissive_lighting = "emissive_lighting"
    motion_vectors = "motion_vectors"


class VfxLayerChannelSpec(BaseModel):
    """Single multi-pass render layer channel specification (PM-FEAT-014)."""
    pass_type: VfxRenderPassType = Field(default=VfxRenderPassType.BEAUTY_RGB, description="Decomposition pass archetype")
    channel_name: str = Field(default="beauty.RGB", description="OpenEXR channel name e.g. 'diffuse.RGB', 'depth.Z'")
    bit_depth: str = Field(default="16-bit half float", description="Color channel bit depth representation")
    color_space: str = Field(default="ACEScg", description="Color space encoding (e.g. ACEScg, Linear sRGB, Raw)")
    description: str = Field(default="", description="Functional purpose of this pass in reconstruction")

    @field_validator("pass_type", mode="before")
    @classmethod
    def normalize_pass_type(cls, v: Any) -> Any:
        if isinstance(v, str):
            v_clean = v.strip().lower().replace("-", "_").replace(" ", "_")
            for member in VfxRenderPassType:
                if v_clean == member.value:
                    return member
            for member in VfxRenderPassType:
                if member.value in v_clean:
                    return member
        return v


class CryptomatteManifestSpec(BaseModel):
    """Cryptomatte object and material ID hash manifest (PM-FEAT-014)."""
    object_manifest: Dict[str, str] = Field(default_factory=dict, description="Asset/actor name -> 32-bit hex hash mapping")
    material_manifest: Dict[str, str] = Field(default_factory=dict, description="Shader/material name -> 32-bit hex hash mapping")
    hash_algorithm: str = Field(default="MurmurHash3_32", description="Standard Cryptomatte ID hash algorithm")

    @property
    def matte_entries(self) -> Dict[str, str]:
        combined = dict(self.object_manifest)
        combined.update(self.material_manifest)
        return combined


class VfxCompositingManifestSpec(BaseModel):
    """Complete multi-pass OpenEXR compositing manifest and Nuke script recipe (PM-FEAT-014)."""
    manifest_version: str = Field(default="2.0", description="Manifest schema version")
    openexr_compression: str = Field(default="ZIP_SCANLINE", description="OpenEXR compression codec (e.g. ZIP_SCANLINE, PIZ, DWAA)")
    passes: List[VfxLayerChannelSpec] = Field(default_factory=list, description="Render passes decomposed in OpenEXR bundle")
    cryptomatte: Optional[CryptomatteManifestSpec] = Field(default=None, description="Cryptomatte ID indexing table")
    depth_near_plane_m: float = Field(default=0.1, ge=0.0, description="Z-depth near clipping plane distance in meters")
    depth_far_plane_m: float = Field(default=100.0, ge=0.1, description="Z-depth far clipping plane distance in meters")
    reconstruction_formula: str = Field(
        default="(Diffuse * AO) + Specular + Emissive",
        description="Linear compositing math formula to rebuild Beauty pass"
    )

    @property
    def render_passes(self) -> List[VfxLayerChannelSpec]:
        return self.passes

    @property
    def channel_format(self) -> str:
        return "half_float_16"


# ==============================================================================
# PM-FEAT-015: HDR10 / PQ & HLG Broadcast Color Volume Metadata Schemas
# ==============================================================================


class HdrStandard(str, Enum):
    """Supported broadcast and mastering HDR standards (PM-FEAT-015)."""
    HDR10_STATIC = "hdr10_static"
    HLG_BROADCAST = "hlg_broadcast"
    DOLBY_VISION = "dolby_vision"

    hdr10_static = "hdr10_static"
    hlg_broadcast = "hlg_broadcast"
    dolby_vision = "dolby_vision"


class HdrTransferFunction(str, Enum):
    """Supported HDR electro-optical transfer functions (PM-FEAT-015)."""
    SMPTE_ST_2084_PQ = "smpte_st_2084_pq"
    ARIB_STD_B67_HLG = "arib_std_b67_hlg"
    BT_2100_PQ = "bt_2100_pq"
    BT_2100_HLG = "bt_2100_hlg"
    LINEAR_SCENE = "linear_scene"

    # Lowercase aliases
    smpte_st_2084_pq = "smpte_st_2084_pq"
    arib_std_b67_hlg = "arib_std_b67_hlg"
    bt_2100_pq = "bt_2100_pq"
    bt_2100_hlg = "bt_2100_hlg"
    linear_scene = "linear_scene"


TransferFunctionType = HdrTransferFunction


class ColorVolumeGamut(str, Enum):
    """Target HDR wide color gamut / color volume representations (PM-FEAT-015)."""
    BT_2020 = "bt_2020"
    DCI_P3 = "dci_p3"
    DCI_P3_D65 = "dci_p3_d65"
    REC_709 = "rec_709"

    # Lowercase aliases
    bt_2020 = "bt_2020"
    dci_p3 = "dci_p3"
    dci_p3_d65 = "dci_p3_d65"
    rec_709 = "rec_709"


ColorSpaceStandard = ColorVolumeGamut


class ToneMappingOperator(str, Enum):
    """HDR to SDR / lower-peak tone mapping operators (PM-FEAT-015)."""
    REINHARD_EXTENDED = "reinhard_extended"
    ACES_SPLINE = "aces_spline"
    BT_2446_METHOD_A = "bt_2446_method_a"
    CLIP = "clip"

    # Lowercase aliases
    reinhard_extended = "reinhard_extended"
    aces_spline = "aces_spline"
    bt_2446_method_a = "bt_2446_method_a"
    clip = "clip"


class HdrMasteringDisplaySpec(BaseModel):
    """SMPTE ST 2086 HDR Mastering Display Color Volume specification (PM-FEAT-015)."""
    peak_luminance_nits: float = Field(default=1000.0, ge=100.0, le=10000.0, description="Target mastering peak brightness in nits (cd/m^2)")
    black_level_nits: float = Field(default=0.0001, ge=0.0, le=1.0, description="Target mastering black level in nits")
    color_volume: ColorVolumeGamut = Field(default=ColorVolumeGamut.BT_2020, description="Mastering monitor primary color volume")
    primary_coordinates: Dict[str, Tuple[float, float]] = Field(
        default_factory=lambda: {
            "red": (0.708, 0.292),
            "green": (0.170, 0.797),
            "blue": (0.131, 0.046),
        },
        description="CIE 1931 xy chromaticity coordinates of RGB primaries"
    )
    white_point_d65: Tuple[float, float] = Field(default=(0.3127, 0.3290), description="CIE 1931 xy coordinates of D65 white point")

    @property
    def display_name(self) -> str:
        vol = self.color_volume.value if hasattr(self.color_volume, "value") else str(self.color_volume)
        return f"Mastering Monitor ({vol.upper()}, {self.peak_luminance_nits:.0f} nits)"

    @property
    def color_primaries(self) -> str:
        vol = self.color_volume.value if hasattr(self.color_volume, "value") else str(self.color_volume)
        return vol.upper()


class HdrMetadataSpec(BaseModel):
    """Complete scene and production HDR10 / HLG metadata specification (PM-FEAT-015)."""
    transfer_function: HdrTransferFunction = Field(default=HdrTransferFunction.SMPTE_ST_2084_PQ, description="EOTF / OETF transfer curve")
    mastering_display: HdrMasteringDisplaySpec = Field(default_factory=HdrMasteringDisplaySpec, description="Mastering display color volume")
    max_cll_nits: float = Field(default=1000.0, ge=100.0, le=10000.0, description="Maximum Content Light Level (MaxCLL) in nits")
    max_fall_nits: float = Field(default=400.0, ge=10.0, le=4000.0, description="Maximum Frame Average Light Level (MaxFALL) in nits")
    tone_mapping: ToneMappingOperator = Field(default=ToneMappingOperator.ACES_SPLINE, description="Tone mapping operator for lower-peak displays")
    target_gamut: ColorVolumeGamut = Field(default=ColorVolumeGamut.BT_2020, description="Target broadcast/mastering color volume")
    knee_point_nits: float = Field(default=100.0, ge=10.0, description="Tone mapping compression knee point in nits")
    shoulder_point_nits: float = Field(default=800.0, ge=100.0, description="Tone mapping compression shoulder point in nits")

    @property
    def peak_nits(self) -> float:
        return self.max_cll_nits

    @property
    def peak_luminance_nits(self) -> float:
        if self.mastering_display and self.mastering_display.peak_luminance_nits:
            return self.mastering_display.peak_luminance_nits
        return self.max_cll_nits

    @property
    def standard(self) -> HdrStandard:
        if self.transfer_function in (HdrTransferFunction.ARIB_STD_B67_HLG, HdrTransferFunction.BT_2100_HLG):
            return HdrStandard.HLG_BROADCAST
        return HdrStandard.HDR10_STATIC

    @property
    def target_peak_nits(self) -> float:
        return self.peak_luminance_nits

    @property
    def color_gamut(self) -> ColorVolumeGamut:
        return self.target_gamut

    @property
    def color_space(self) -> ColorVolumeGamut:
        return self.target_gamut

    @property
    def tone_mapping_operator(self) -> ToneMappingOperator:
        return self.tone_mapping


class SceneHdrReport(BaseModel):
    """Luminance and color volume audit report for an individual scene (PM-FEAT-015)."""
    scene_index: int = Field(default=1, description="Scene index")
    transfer_function: HdrTransferFunction = Field(default=HdrTransferFunction.SMPTE_ST_2084_PQ)
    calculated_max_cll_nits: float = Field(default=1000.0)
    calculated_max_fall_nits: float = Field(default=400.0)
    gamut_coverage_percent: float = Field(default=98.5)
    clipping_risk: str = Field(default="none")
    tone_mapping_applied: ToneMappingOperator = Field(default=ToneMappingOperator.ACES_SPLINE)
    prompt_token: str = Field(default="")

    @property
    def scene_number(self) -> int:
        return self.scene_index

    @property
    def max_cll_nits(self) -> float:
        return self.calculated_max_cll_nits

    @property
    def max_fall_nits(self) -> float:
        return self.calculated_max_fall_nits


# ==============================================================================
# PM-FEAT-016: 1st AD Script Breakdown Sheet & Stripboard Production Schedule Schemas
# ==============================================================================


class BreakdownCategory(str, Enum):
    """Standard 12-category 1st AD script breakdown taxonomy (PM-FEAT-016)."""
    CAST_MEMBERS = "cast_members"
    STUNTS = "stunts"
    EXTRAS_SILENT_BITS = "extras_silent_bits"
    VEHICLES = "vehicles"
    PROPS = "props"
    SPECIAL_EFFECTS = "special_effects"
    WARDROBE = "wardrobe"
    MAKEUP_HAIR = "makeup_hair"
    SOUND_EFFECTS = "sound_effects"
    SPECIAL_EQUIPMENT = "special_equipment"
    PRODUCTION_NOTES = "production_notes"
    OPTICAL_VFX = "optical_vfx"

    # Lowercase aliases
    cast_members = "cast_members"
    stunts = "stunts"
    extras_silent_bits = "extras_silent_bits"
    vehicles = "vehicles"
    props = "props"
    special_effects = "special_effects"
    wardrobe = "wardrobe"
    makeup_hair = "makeup_hair"
    sound_effects = "sound_effects"
    special_equipment = "special_equipment"
    production_notes = "production_notes"
    optical_vfx = "optical_vfx"


class ProductionDayType(str, Enum):
    """Production shooting day taxonomy: INT/EXT and DAY/NIGHT (PM-FEAT-016)."""
    INT_DAY = "int_day"
    INT_NIGHT = "int_night"
    EXT_DAY = "ext_day"
    EXT_NIGHT = "ext_night"

    # Lowercase aliases
    int_day = "int_day"
    int_night = "int_night"
    ext_day = "ext_day"
    ext_night = "ext_night"


class StripboardColorCode(str, Enum):
    """Industry standard Movie Magic stripboard color codes (PM-FEAT-016)."""
    YELLOW_DAY_EXT = "yellow_day_ext"
    BLUE_NIGHT_EXT = "blue_night_ext"
    WHITE_DAY_INT = "white_day_int"
    GREEN_NIGHT_INT = "green_night_int"

    # Lowercase aliases
    yellow_day_ext = "yellow_day_ext"
    blue_night_ext = "blue_night_ext"
    white_day_int = "white_day_int"
    green_night_int = "green_night_int"


class ScriptBreakdownSheet(BaseModel):
    """Complete 1st AD script breakdown sheet for a single scene (PM-FEAT-016)."""
    scene_number: int = Field(default=1, description="Scene number")
    page_eighths: int = Field(default=1, ge=1, le=64, description="Scene length measured in 1/8th pages (e.g. 3 = 3/8 page)")
    day_night: str = Field(default="DAY", description="DAY or NIGHT")
    int_ext: str = Field(default="INT", description="INT or EXT")
    location: str = Field(default="", description="Script setting or physical location")
    description: str = Field(default="", description="One-line scene action summary")
    category_elements: Dict[BreakdownCategory, List[str]] = Field(
        default_factory=dict,
        description="Elements tagged into the 12 standard script breakdown categories"
    )

    @property
    def pages_fraction(self) -> str:
        if self.page_eighths < 8:
            return f"{self.page_eighths}/8"
        full = self.page_eighths // 8
        rem = self.page_eighths % 8
        return f"{full} {rem}/8" if rem > 0 else f"{full}"


class StripboardStripSpec(BaseModel):
    """Single production stripboard strip representing one scheduled scene (PM-FEAT-016)."""
    scene_number: int = Field(default=1, description="Scene number")
    day_type: ProductionDayType = Field(default=ProductionDayType.EXT_DAY, description="INT/EXT and DAY/NIGHT")
    color_code: StripboardColorCode = Field(default=StripboardColorCode.YELLOW_DAY_EXT, description="Stripboard card color")
    page_eighths: int = Field(default=1, ge=1, description="Length in 1/8th pages")
    setting_summary: str = Field(default="", description="Location and brief summary")
    cast_ids: List[int] = Field(default_factory=list, description="List of cast member IDs working this strip")
    estimated_shooting_hours: float = Field(default=2.0, ge=0.25, description="Estimated shooting hours for this strip")
    shoot_day: int = Field(default=1, ge=1, description="Assigned shooting day")

    @property
    def int_ext(self) -> str:
        if "INT" in str(self.day_type).upper():
            return "INT"
        return "EXT"

    @property
    def day_night(self) -> str:
        if "NIGHT" in str(self.day_type).upper():
            return "NIGHT"
        return "DAY"

    @property
    def location(self) -> str:
        return self.setting_summary


class DayOutOfDaysRecord(BaseModel):
    """SAG-AFTRA Day-Out-of-Days (DOOD) cast member schedule record (PM-FEAT-016)."""
    cast_id: int = Field(default=1, description="Cast ID number")
    cast_name: str = Field(default="", description="Actor name")
    character_name: str = Field(default="", description="Character name")
    shooting_days: Dict[int, str] = Field(
        default_factory=dict,
        description="Day index (1-based) -> DOOD code (SW, W, H, WF, SWF, etc.)"
    )
    total_work_days: int = Field(default=0, ge=0, description="Total days working (W, SW, WF, SWF)")
    total_hold_days: int = Field(default=0, ge=0, description="Total non-working hold days (H)")
    sag_turnaround_compliant: bool = Field(default=True, description="Complies with SAG-AFTRA 12-hour turnaround rest between shoot days")

    @property
    def sag_aftra_compliant(self) -> bool:
        return self.sag_turnaround_compliant

    @property
    def daily_status(self) -> Dict[int, str]:
        return self.shooting_days

    @property
    def actor_name(self) -> str:
        return self.cast_name


class MasterStripboardScheduleSpec(BaseModel):
    """Complete multi-day master stripboard production schedule and DOOD roster (PM-FEAT-016)."""
    production_title: str = Field(default="", description="Production title")
    total_page_eighths: int = Field(default=0, ge=0, description="Total screenplay length in 1/8th pages")
    total_shooting_days: int = Field(default=1, ge=1, description="Total scheduled shooting days")
    day_breaks: List[int] = Field(
        default_factory=list,
        description="List of strip indices after which an end-of-day break is inserted"
    )
    strips: List[StripboardStripSpec] = Field(default_factory=list, description="Ordered stripboard strips")
    dood_records: List[DayOutOfDaysRecord] = Field(default_factory=list, description="Day-Out-of-Days cast roster")

    @property
    def total_shoot_days(self) -> int:
        return self.total_shooting_days

    @property
    def total_strips(self) -> int:
        return len(self.strips)

    @property
    def dood_matrix(self) -> List[DayOutOfDaysRecord]:
        return self.dood_records

    @property
    def total_pages_str(self) -> str:
        full = self.total_page_eighths // 8
        rem = self.total_page_eighths % 8
        if full == 0:
            return f"{rem}/8 pgs"
        return f"{full} {rem}/8 pgs" if rem > 0 else f"{full} pgs"


# ==============================================================================
# PM-FEAT-017: Physical Film Stock Emulation & Chemical Chemistry Schemas
# ==============================================================================


class FilmStockManufacturer(str, Enum):
    """Film stock manufacturer taxonomy (PM-FEAT-017)."""
    KODAK = "kodak"
    FUJI = "fuji"
    ILFORD = "ilford"
    AGFA = "agfa"

    kodak = "kodak"
    fuji = "fuji"
    ilford = "ilford"
    agfa = "agfa"


class FilmGaugeFormat(str, Enum):
    """Physical film negative gauge and perforation format (PM-FEAT-017)."""
    GAUGE_16MM = "gauge_16mm"
    GAUGE_35MM_2PERF = "gauge_35mm_2perf"
    GAUGE_35MM_3PERF = "gauge_35mm_3perf"
    GAUGE_35MM_4PERF = "gauge_35mm_4perf"
    GAUGE_65MM_IMAX = "gauge_65mm_imax"

    gauge_16mm = "gauge_16mm"
    gauge_35mm_2perf = "gauge_35mm_2perf"
    gauge_35mm_3perf = "gauge_35mm_3perf"
    gauge_35mm_4perf = "gauge_35mm_4perf"
    gauge_65mm_imax = "gauge_65mm_imax"


class GrainPhysicsSpec(BaseModel):
    """Microscopic silver halide / dye cloud grain structure physics (PM-FEAT-017)."""
    rms_granularity: float = Field(default=4.2, ge=0.5, le=25.0, description="Standard diffuse RMS granularity rating x1000")
    grain_size_microns: float = Field(default=8.5, ge=1.0, le=40.0, description="Mean crystal grain size in micrometers (μm)")
    shadow_grain_weight: float = Field(default=1.1, ge=0.0, le=3.0, description="Grain density multiplier in toe/shadow regions")
    midtone_grain_weight: float = Field(default=1.4, ge=0.0, le=3.0, description="Grain density multiplier in midtone zone V")
    highlight_grain_weight: float = Field(default=0.6, ge=0.0, le=3.0, description="Grain density multiplier in shoulder/highlight zone")


class HalationPhysicsSpec(BaseModel):
    """Point-spread optical reflection and rem-jet backing halation physics (PM-FEAT-017)."""
    halation_radius_pixels: float = Field(default=6.5, ge=0.5, le=50.0, description="Diffused red halo PSF blur radius in pixels")
    halation_intensity: float = Field(default=0.45, ge=0.0, le=1.0, description="Peak halation glow intensity gain")
    rem_jet_opacity: float = Field(default=0.85, ge=0.0, le=1.0, description="Carbon anti-halation rem-jet layer opacity (0.0=bare, 1.0=opaque)")
    specular_threshold_nits: float = Field(default=350.0, ge=50.0, le=4000.0, description="Luminance threshold (cd/m²) triggering halation bleed")
    chromatic_tint_rgb: List[float] = Field(default_factory=lambda: [1.0, 0.28, 0.08], description="Normalized [R, G, B] halation reflection tint")


class GateWeavePhysicsSpec(BaseModel):
    """Mechanical camera transport gate registration judder and drift (PM-FEAT-017)."""
    lateral_drift_microns: float = Field(default=1.2, ge=0.0, le=15.0, description="Horizontal gate weave amplitude (μm)")
    vertical_judder_microns: float = Field(default=0.8, ge=0.0, le=15.0, description="Vertical pulldown claw registration judder (μm)")
    registration_pin_type: str = Field(default="bell_howell_2709", description="Camera registration mechanism (e.g. bell_howell_2709, mitchell_dual_pin)")
    frequency_hz: float = Field(default=24.0, ge=1.0, le=120.0, description="Primary transport mechanical oscillation frequency")


class FilmStockSpec(BaseModel):
    """Complete physical film stock chemistry, grain, halation, and gate weave profile (PM-FEAT-017)."""
    stock_name: str = Field(default="Kodak Vision3 500T", description="Commercial film stock emulsion name")
    stock_code: str = Field(default="5219", description="Manufacturer emulsion catalog number")
    manufacturer: FilmStockManufacturer = Field(default=FilmStockManufacturer.KODAK, description="Film manufacturer")
    gauge: FilmGaugeFormat = Field(default=FilmGaugeFormat.GAUGE_35MM_4PERF, description="Negative gauge and pulldown format")
    iso_rating: int = Field(default=500, ge=12, le=3200, description="Base ISO / ASA sensitivity rating")
    color_temp_k: int = Field(default=3200, ge=2000, le=10000, description="Native balance color temperature (K)")
    push_pull_stops: float = Field(default=0.0, ge=-3.0, le=3.0, description="Chemical development compensation in stops")
    grain: GrainPhysicsSpec = Field(default_factory=GrainPhysicsSpec, description="Silver halide grain structure")
    halation: HalationPhysicsSpec = Field(default_factory=HalationPhysicsSpec, description="Anti-halation rem-jet and boundary glow")
    gate_weave: GateWeavePhysicsSpec = Field(default_factory=GateWeavePhysicsSpec, description="Camera gate mechanical weave and judder")
    description: str = Field(default="Kodak Vision3 500T color negative film stock", description="Aesthetic character notes")


# ==============================================================================
# PM-FEAT-018: SMPTE 12M Timecode Sync, Clapper Slate & ASC-MHL Offload Schemas
# ==============================================================================


class TimecodeDropFrameMode(str, Enum):
    """SMPTE 12M drop-frame vs non-drop-frame counting mode (PM-FEAT-018)."""
    NON_DROP_FRAME_NDF = "non_drop_frame_ndf"
    DROP_FRAME_DF = "drop_frame_df"

    non_drop_frame_ndf = "non_drop_frame_ndf"
    drop_frame_df = "drop_frame_df"


class Smpte12MTimecodeSpec(BaseModel):
    """SMPTE 12M broadcast and cinema timecode coordinate specification (PM-FEAT-018)."""
    timecode_in: str = Field(default="01:00:00:00", description="In-point timecode string (HH:MM:SS:FF or HH:MM:SS;FF)")
    timecode_out: str = Field(default="01:00:10:00", description="Out-point timecode string (HH:MM:SS:FF or HH:MM:SS;FF)")
    duration_frames: int = Field(default=240, ge=1, description="Scene duration measured in total frames")
    frame_rate: float = Field(default=24.0, ge=1.0, le=120.0, description="SMPTE 12M nominal timecode frame rate")
    drop_frame: bool = Field(default=False, description="True for drop-frame timecode (e.g. 29.97 DF)")


class ClapperSlateSpec(BaseModel):
    """Production clapper slate identification and dual-system sound sync specification (PM-FEAT-018)."""
    scene_number: int = Field(default=1, ge=1, description="Script scene number")
    take_number: int = Field(default=1, ge=1, description="Scene take number")
    camera_roll: str = Field(default="A01", description="Camera mag / card roll ID (e.g. A01)")
    sound_roll: str = Field(default="SR01", description="Sound recordist roll ID (e.g. SR01)")
    camera_id: str = Field(default="A", description="Camera letter identifier (A, B, C, etc.)")
    fps: float = Field(default=24.0, ge=1.0, le=120.0, description="Camera acquisition frame rate")
    day_night: str = Field(default="DAY", description="Script lighting designation (DAY or NIGHT)")
    int_ext: str = Field(default="INT", description="Script environment designation (INT or EXT)")
    filter_pack: str = Field(default="Clear", description="Camera lens filtration / optical pass (e.g. Clear, ND 0.9, Black Pro-Mist 1/4)")
    shutter_angle: float = Field(default=180.0, ge=1.0, le=360.0, description="Camera shutter angle in degrees")
    director: str = Field(default="Director", description="Director name")
    dp: str = Field(default="Cinematographer", description="Director of Photography name")
    timecode: Smpte12MTimecodeSpec = Field(default_factory=Smpte12MTimecodeSpec, description="SMPTE 12M timecode range")


class AscMhlHashEntry(BaseModel):
    """Single file cryptographic checksum entry in an ASC-MHL v2.0 manifest (PM-FEAT-018)."""
    file_path: str = Field(default="", description="Relative file path from manifest root")
    file_size_bytes: int = Field(default=0, ge=0, description="Exact file size in bytes")
    xxhash64: str = Field(default="", description="XXHash64 hexadecimal digest")
    sha1: str = Field(default="", description="SHA-1 hexadecimal digest")
    md5: str = Field(default="", description="MD5 hexadecimal digest")
    hash_timestamp: str = Field(default="", description="ISO-8601 UTC timestamp of hash computation")


class AscMhlManifestSpec(BaseModel):
    """ASC-MHL (Media Hash List) v2.0 offload verification manifest (PM-FEAT-018)."""
    mhl_version: str = Field(default="2.0", description="ASC-MHL specification version")
    project_title: str = Field(default="", description="Production project title")
    creation_date: str = Field(default="", description="ISO-8601 creation date")
    hash_entries: List[AscMhlHashEntry] = Field(default_factory=list, description="List of verified media file hashes")


class MasterProductionSlateSpec(BaseModel):
    """Complete production clapper slate ledger and DIT media hash offload manifest (PM-FEAT-018)."""
    project_title: str = Field(default="", description="Production title")
    director: str = Field(default="Director", description="Director of record")
    dp: str = Field(default="Cinematographer", description="Director of photography of record")
    scenes: List[ClapperSlateSpec] = Field(default_factory=list, description="Per-scene clapper slate records")
    asc_mhl: Optional[AscMhlManifestSpec] = Field(default=None, description="DIT ASC-MHL media offload verification manifest")


# ==============================================================================
# PM-FEAT-019: Aerial Drone Flight Paths, GPS Waypoints & Gimbal Telemetry Schemas
# ==============================================================================


class DroneRigType(str, Enum):
    """Drone aerial platform and camera gimbal rig taxonomy (PM-FEAT-019)."""
    HEAVY_LIFTER_ALTA_X = "heavy_lifter_alta_x"
    COMPACT_CINEMA_INSPIRE3 = "compact_cinema_inspire3"
    FPV_CINELIFTER_ACRO = "fpv_cinelifter_acro"
    CABLE_CAM_HYBRID = "cable_cam_hybrid"
    TETHERED_SURVEILLANCE = "tethered_surveillance"

    heavy_lifter_alta_x = "heavy_lifter_alta_x"
    compact_cinema_inspire3 = "compact_cinema_inspire3"
    fpv_cinelifter_acro = "fpv_cinelifter_acro"
    cable_cam_hybrid = "cable_cam_hybrid"
    tethered_surveillance = "tethered_surveillance"
    inspire3 = "compact_cinema_inspire3"
    alta_x = "heavy_lifter_alta_x"
    fpv = "fpv_cinelifter_acro"


class FlightWaypointGPS(BaseModel):
    """Single 3D GPS navigation waypoint and flight telemetry state (PM-FEAT-019)."""
    waypoint_id: Union[int, str] = Field(default=1, description="Sequence waypoint index or ID (e.g. 1 or 'WP01')")
    latitude: float = Field(default=34.0522, ge=-90.0, le=90.0, description="WGS84 latitude coordinate")
    longitude: float = Field(default=-118.2437, ge=-180.0, le=180.0, description="WGS84 longitude coordinate")
    altitude_m_agl: float = Field(default=15.0, ge=0.0, le=500.0, description="Altitude Above Ground Level (AGL) in meters")
    altitude_ft_agl: float = Field(default=49.2, ge=0.0, description="Altitude Above Ground Level (AGL) in feet")
    altitude_m_msl: float = Field(default=120.0, ge=-100.0, le=9000.0, description="Altitude Mean Sea Level (MSL) in meters")
    speed_mps: float = Field(default=8.5, ge=0.0, le=60.0, description="Flight velocity in meters per second")
    timestamp_s: float = Field(default=0.0, ge=0.0, description="Relative flight elapsed time in seconds")
    heading_deg: float = Field(default=0.0, ge=0.0, le=360.0, description="Aircraft compass heading in degrees")
    gimbal_pitch_deg: float = Field(default=-15.0, description="Gimbal pitch angle in degrees")
    gimbal_yaw_deg: float = Field(default=0.0, description="Gimbal yaw angle in degrees")
    sun_altitude_deg: float = Field(default=18.5, description="Solar altitude at waypoint")
    sun_azimuth_deg: float = Field(default=245.0, description="Solar azimuth at waypoint")
    solar_phase: str = Field(default="golden_hour", description="Diurnal solar phase")
    crab_angle_deg: float = Field(default=3.2, description="Wind crab angle in degrees")
    battery_pct: float = Field(default=100.0, ge=0.0, le=100.0, description="Remaining battery capacity percentage")
    part_107_cleared: bool = Field(default=True, description="FAA Part 107 regulatory compliance clearance")
    action_cue: str = Field(default="", description="Cinematic action or framing cue at waypoint")
    action_beat: Optional[str] = Field(default=None, description="Cinematic action beat description")


class GimbalOrientationSpec(BaseModel):
    """3-axis camera gimbal orientation and optical framing telemetry (PM-FEAT-019)."""
    pitch_deg: float = Field(default=-15.0, ge=-135.0, le=45.0, description="Gimbal tilt/pitch in degrees (-90 nadir, 0 horizon)")
    yaw_deg: float = Field(default=0.0, ge=-360.0, le=360.0, description="Gimbal pan/yaw relative to flight path")
    roll_deg: float = Field(default=0.0, ge=-45.0, le=45.0, description="Gimbal roll compensation in degrees")
    clamped: bool = Field(default=False, description="Flag indicating if orientation was clamped by mechanical limits")
    stabilization_mode: str = Field(default="follow_yaw", description="Gimbal stabilization mode (follow_yaw, fpv_lock, free_pan)")
    focal_length_equiv_mm: float = Field(default=24.0, ge=12.0, le=200.0, description="Equivalent focal length in mm")


class SolarPhase(str, Enum):
    """Diurnal solar phase classifications (PM-FEAT-019)."""
    GOLDEN_HOUR = "golden_hour"
    BLUE_HOUR = "blue_hour"
    HIGH_NOON = "high_noon"
    DIRECT_DAYLIGHT = "direct_daylight"
    CIVIL_TWILIGHT = "civil_twilight"
    NIGHT = "night"

    golden_hour = "golden_hour"
    blue_hour = "blue_hour"
    high_noon = "high_noon"
    direct_daylight = "direct_daylight"
    civil_twilight = "civil_twilight"
    night = "night"


class SolarEphemerisSpec(BaseModel):
    """Solar celestial position, golden hour azimuth, and optical glare rating (PM-FEAT-019)."""
    solar_elevation_deg: float = Field(default=18.5, ge=-90.0, le=90.0, description="Solar elevation angle above horizon in degrees")
    solar_altitude_deg: float = Field(default=18.5, ge=-90.0, le=90.0, description="Solar elevation angle alias")
    solar_azimuth_deg: float = Field(default=245.0, ge=0.0, le=360.0, description="Sun compass bearing azimuth in degrees")
    solar_phase: str = Field(default="golden_hour", description="Diurnal solar phase (golden_hour, blue_hour, high_noon, civil_twilight)")
    shadow_multiplier: float = Field(default=3.0, ge=0.0, description="Shadow length ratio relative to object height (1/tan(alt))")
    cct_kelvin: int = Field(default=3500, description="Correlated color temperature in Kelvin")
    golden_hour_active: bool = Field(default=True, description="Golden hour low-sun lighting active")
    lens_flare_risk: str = Field(default="moderate", description="Direct lens flare risk assessment (low, moderate, high)")
    color_temperature_kelvin: int = Field(default=3500, ge=2000, le=12000, description="Ambient daylight Kelvin temperature")


class WindDriftVectorSpec(BaseModel):
    """Aerodynamic wind vector, peak gusts, and crab angle compensation (PM-FEAT-019)."""
    wind_speed_knots: float = Field(default=8.0, ge=0.0, le=45.0, description="Ambient wind speed in knots")
    wind_speed_mps: float = Field(default=4.12, ge=0.0, description="Ambient wind speed in m/s")
    wind_direction_deg: float = Field(default=270.0, ge=0.0, le=360.0, description="Wind originating compass direction")
    gust_speed_knots: float = Field(default=12.0, ge=0.0, le=60.0, description="Peak gust speed in knots")
    drift_compensation_deg: float = Field(default=3.2, ge=-90.0, le=90.0, description="Calculated crab angle drift compensation in degrees")
    airspeed_mps: float = Field(default=10.0, ge=0.0, description="Drone true airspeed in m/s")
    ground_speed_mps: float = Field(default=9.5, ge=0.0, description="Computed ground speed after wind vector addition in m/s")
    drone_heading_deg: float = Field(default=0.0, ge=0.0, le=360.0, description="Aircraft compass heading in degrees")
    course_over_ground_deg: float = Field(default=3.2, ge=0.0, le=360.0, description="True course over ground in degrees")
    crab_angle_deg: float = Field(default=3.2, description="Wind crab angle in degrees")
    crosswind_mps: float = Field(default=0.0, description="Crosswind vector component in m/s")
    headwind_mps: float = Field(default=0.0, description="Headwind vector component in m/s")
    turbulence_rating: str = Field(default="light", description="Flight turbulence rating (none, light, moderate, severe)")


class DroneFlightPathSpec(BaseModel):
    """Complete aerial drone flight plan, GPS trajectory, and camera gimbal telemetry (PM-FEAT-019)."""
    flight_id: str = Field(default="FLIGHT_01", description="Unique flight mission plan identifier")
    project_title: str = Field(default="", description="Production project title")
    scene_index: Optional[int] = Field(default=None, description="Target scene index if scene-specific")
    aircraft_model: str = Field(default="DJI Inspire 3 / Zenmuse X9-8K Air", description="Drone airframe and gimbal camera model")
    pilot_in_command: str = Field(default="FAA Part 107 Commercial Remote Pilot", description="Certified pilot in command")
    faa_registration: str = Field(default="FA39A7X901", description="FAA aircraft registration number")
    drone_rig: DroneRigType = Field(default=DroneRigType.COMPACT_CINEMA_INSPIRE3, description="Drone aerial platform")
    flight_profile: str = Field(default="flyover_reveal", description="Flight path choreography profile")
    flight_pattern: str = Field(default="Orbit Reveal", description="Cinematic flight path geometry name")
    min_altitude_agl_m: float = Field(default=5.0, ge=0.0, le=200.0, description="Minimum flight altitude AGL in meters")
    max_altitude_agl_m: float = Field(default=45.0, ge=0.0, le=500.0, description="Maximum flight altitude AGL in meters")
    max_altitude_m_agl: float = Field(default=45.0, description="Maximum flight altitude AGL alias")
    total_distance_m: float = Field(default=250.0, ge=0.0, description="Total 3D path distance in meters")
    flight_duration_s: float = Field(default=15.0, ge=1.0, le=1800.0, description="Total planned flight duration in seconds")
    estimated_flight_duration_s: float = Field(default=15.0, description="Estimated total flight duration alias")
    waypoints: List[FlightWaypointGPS] = Field(default_factory=list, description="Sequence of 3D GPS navigation waypoints")
    gimbal: GimbalOrientationSpec = Field(default_factory=GimbalOrientationSpec, description="3-axis camera gimbal orientation")
    solar_ephemeris: SolarEphemerisSpec = Field(default_factory=SolarEphemerisSpec, description="Sun position and solar ephemeris vector")
    wind_drift: WindDriftVectorSpec = Field(default_factory=WindDriftVectorSpec, description="Aerodynamic wind drift and crab angle compensation")
    part_107_compliant: bool = Field(default=True, description="Strict compliance with FAA Part 107 regulations")
    faa_part_107_compliant: bool = Field(default=True, description="Strict compliance with FAA Part 107 regulations alias")
    prompt_token: Optional[str] = Field(default=None, description="Rendered Gemini Omni prompt token")
    description: str = Field(default="Autonomous GPS waypointed cinematic aerial sweep", description="Mission overview")


# ==============================================================================
# PM-FEAT-020: AICP Commercial Production Bid & Budget Breakdown Top Sheet Schemas
# ==============================================================================


class AicpSectionCode(str, Enum):
    """AICP standardized commercial production cost summary section codes (PM-FEAT-020)."""
    SECTION_A = "A"
    SECTION_B = "B"
    SECTION_C = "C"
    SECTION_D = "D"
    SECTION_E = "E"
    SECTION_F = "F"
    SECTION_G = "G"
    SECTION_H = "H"
    SECTION_I = "I"
    SECTION_J = "J"
    SECTION_K = "K"
    SECTION_L = "L"
    SECTION_M = "M"
    SECTION_N = "N"

    a = "A"
    b = "B"
    c = "C"
    d = "D"
    e = "E"
    f = "F"
    g = "G"
    h = "H"
    i = "I"
    j = "J"
    k = "K"
    l = "L"
    m = "M"
    n = "N"


class CrewLaborTier(str, Enum):
    """Commercial production crew labor tier and union agreement classification (PM-FEAT-020)."""
    TIER_UNION_DGA_IATSE = "union_dga_iatse"
    TIER_COMMERCIAL_TIER_1 = "commercial_tier_1"
    TIER_COMMERCIAL_TIER_2 = "commercial_tier_2"
    TIER_NON_UNION_INDIE = "non_union_indie"

    union_dga_iatse = "union_dga_iatse"
    commercial_tier_1 = "commercial_tier_1"
    commercial_tier_2 = "commercial_tier_2"
    non_union_indie = "non_union_indie"
    union = "union_dga_iatse"
    tier_1 = "commercial_tier_1"
    tier_2 = "commercial_tier_2"
    indie = "non_union_indie"


class AicpLineItemSpec(BaseModel):
    """Detailed commercial budget line item mapped to AICP Chart of Accounts (PM-FEAT-020)."""
    account_number: str = Field(default="B-101", description="AICP Chart of Accounts code, e.g. B-101")
    account_code: str = Field(default="B-101", description="AICP Chart of Accounts code alias")
    section: AicpSectionCode = Field(default=AicpSectionCode.SECTION_B, description="AICP standard section")
    section_code: str = Field(default="B", description="AICP section code letter (A through N)")
    section_name: str = Field(default="Shooting Production Crew", description="AICP section title")
    description: str = Field(default="Director of Photography", description="Labor role, equipment package, or expense title")
    crew_tier: CrewLaborTier = Field(default=CrewLaborTier.TIER_COMMERCIAL_TIER_1, description="Crew labor tier / agreement")
    category: str = Field(default="labor", description="Item classification: labor or non-labor")
    rate_basis: str = Field(default="day", description="Unit basis: day, week, flat, hour, prep_wrap")
    units_count: float = Field(default=1.0, ge=0.0, description="Quantity / days budgeted")
    days_or_qty: float = Field(default=1.0, ge=0.0, description="Days or quantity alias")
    unit_rate_usd: float = Field(default=3500.0, ge=0.0, description="Unit rate in USD")
    rate: float = Field(default=3500.0, ge=0.0, description="Unit rate alias in USD")
    ot_hours: float = Field(default=0.0, ge=0.0, description="Estimated overtime hours")
    subtotal: float = Field(default=3500.0, ge=0.0, description="Base subtotal (rate * days_or_qty)")
    fringes_pct: float = Field(default=23.5, ge=0.0, le=100.0, description="Payroll fringes & union pension/health percentage")
    fringe_pct: float = Field(default=23.5, ge=0.0, le=100.0, description="Payroll fringe percentage alias")
    fringe_amount: float = Field(default=822.5, ge=0.0, description="Calculated fringe dollar amount")
    total_cost_usd: float = Field(default=4322.5, ge=0.0, description="Total budgeted cost for line item")
    total: float = Field(default=4322.5, ge=0.0, description="Total line cost alias")


class AicpTopSheetSummarySpec(BaseModel):
    """Executive AICP Top Sheet production summary and markup breakdown (PM-FEAT-020)."""
    section_totals: Dict[str, float] = Field(default_factory=dict, description="Section subtotals keyed by section code (A-N)")
    gross_production_costs_usd: float = Field(default=0.0, ge=0.0, description="Sum of sections A through G")
    talent_costs_usd: float = Field(default=0.0, ge=0.0, description="Sum of sections H and I")
    post_production_costs_usd: float = Field(default=0.0, ge=0.0, description="Sum of sections J through L")
    insurance_and_fringes_usd: float = Field(default=0.0, ge=0.0, description="Section M insurance and payroll fringes")
    subtotal_direct_costs_usd: float = Field(default=0.0, ge=0.0, description="Subtotal direct costs before markup")
    direct_subtotal: float = Field(default=0.0, ge=0.0, description="Direct subtotal costs alias")
    atl_subtotal: float = Field(default=0.0, ge=0.0, description="Above-The-Line subtotal (Sections A & H)")
    btl_subtotal: float = Field(default=0.0, ge=0.0, description="Below-The-Line subtotal (Sections B-G, I-K)")
    fringe_rate: float = Field(default=0.235, description="Payroll fringe rate percentage (23.5%)")
    total_fringes: float = Field(default=0.0, description="Total payroll fringes in USD")
    insurance_rate: float = Field(default=0.032, description="Production insurance percentage (3.2%)")
    total_insurance: float = Field(default=0.0, description="Total production insurance in USD")
    insurance_usd: float = Field(default=0.0, description="Total production insurance in USD alias")
    production_fee_pct: float = Field(default=18.0, ge=0.0, le=50.0, description="Production company fee percentage")
    markup_rate: float = Field(default=0.18, description="Production company fee percentage alias")
    production_fee_usd: float = Field(default=0.0, ge=0.0, description="Production company fee USD")
    total_markup: float = Field(default=0.0, description="Total production company markup alias")
    contingency_pct: float = Field(default=10.0, ge=0.0, le=30.0, description="Contingency reserve percentage")
    contingency_rate: float = Field(default=0.10, description="Contingency reserve percentage alias")
    contingency_usd: float = Field(default=0.0, ge=0.0, description="Contingency reserve USD")
    total_contingency: float = Field(default=0.0, description="Total contingency USD alias")
    grand_total_bid_usd: float = Field(default=0.0, ge=0.0, description="Final AICP bottom-line commercial bid")
    grand_total: float = Field(default=0.0, ge=0.0, description="Final AICP grand total alias")
    grand_total_bid: float = Field(default=0.0, ge=0.0, description="Grand total bid alias")
    cost_per_second: float = Field(default=0.0, ge=0.0, description="Average Cost-Per-Second (CPS) in USD/s")


class MasterAicpBidSpec(BaseModel):
    """Complete AICP commercial production bid package and budget breakdown (PM-FEAT-020)."""
    project_title: str = Field(default="Commercial Production", description="Commercial project campaign title")
    client_brand: str = Field(default="Commercial Brand", description="Client / Brand advertiser")
    client: str = Field(default="Commercial Client", description="Client name alias")
    agency_name: str = Field(default="Creative Agency", description="Advertising agency of record")
    production_company: str = Field(default="Omni Studio Productions", description="Production company name")
    shoot_days_count: int = Field(default=1, ge=1, le=60, description="Number of budgeted shooting days")
    shoot_days: int = Field(default=1, description="Shooting days alias")
    prep_days: int = Field(default=2, description="Prep days count")
    post_days: int = Field(default=5, description="Post days count")
    total_runtime_seconds: float = Field(default=60.0, ge=1.0, description="Total commercial runtime in seconds")
    shoot_location: str = Field(default="Los Angeles, CA", description="Primary shooting city / studio")
    currency: str = Field(default="USD", description="Bid currency ISO code")
    labor_tier: CrewLaborTier = Field(default=CrewLaborTier.TIER_COMMERCIAL_TIER_1, description="Primary crew labor tier")
    line_items: List[AicpLineItemSpec] = Field(default_factory=list, description="Detailed line items")
    top_sheet: AicpTopSheetSummarySpec = Field(default_factory=AicpTopSheetSummarySpec, description="AICP Top Sheet summary")
    cost_per_second: float = Field(default=0.0, ge=0.0, description="Average Cost-Per-Second (CPS) in USD/s")
    grand_total: float = Field(default=0.0, ge=0.0, description="Final AICP grand total in USD")
    scene_allocations: List[Dict[str, Any]] = Field(default_factory=list, description="Per-scene financial allocations")


# Aliases for PM-FEAT-015, PM-FEAT-016, PM-FEAT-017, PM-FEAT-018, PM-FEAT-019, and PM-FEAT-020
HdrColorSpace = ColorVolumeGamut
HdrToneMapping = ToneMappingOperator
SceneHdrProfileSpec = SceneHdrReport
StripColorCode = StripboardColorCode
ScriptBreakdownItemSpec = ScriptBreakdownSheet
SceneBreakdownSheetSpec = ScriptBreakdownSheet
ScriptBreakdownSheetSpec = ScriptBreakdownSheet
DayOutOfDaysRecordSpec = DayOutOfDaysRecord
FilmStock = FilmStockSpec
ClapperSlate = ClapperSlateSpec
AscMhlManifest = AscMhlManifestSpec
DroneFlight = DroneFlightPathSpec
DroneFlightSpec = DroneFlightPathSpec
AicpBid = MasterAicpBidSpec
AicpBidSpec = MasterAicpBidSpec
AicpLineItem = AicpLineItemSpec
AicpTopSheet = AicpTopSheetSummarySpec


# ==============================================================================
# PM-FEAT-021: Multi-Aspect Social Reframe, Safe-Zone Cropping & Cutdowns
# ==============================================================================


class DeliverableAspectRatio(str, Enum):
    """Supported multi-aspect delivery ratios (PM-FEAT-021)."""
    RATIO_16_9 = "16:9"
    RATIO_9_16 = "9:16"
    RATIO_4_5 = "4:5"
    RATIO_1_1 = "1:1"
    RATIO_2_39_1 = "2.39:1"


class CutdownFormatType(str, Enum):
    """Standard broadcast and paid-social cutdown durations (PM-FEAT-021)."""
    HERO_MASTER = "hero_master"
    CUTDOWN_30S = "cutdown_30s"
    CUTDOWN_15S = "cutdown_15s"
    BUMPER_06S = "bumper_06s"

    # Lowercase aliases
    hero_master = "hero_master"
    cutdown_30s = "cutdown_30s"
    cutdown_15s = "cutdown_15s"
    bumper_06s = "bumper_06s"


class SocialDeliveryPlatform(str, Enum):
    """Target broadcast, social, and theatrical delivery platforms (PM-FEAT-021)."""
    BROADCAST_TV = "broadcast_tv"
    TIKTOK_9X16 = "tiktok_9x16"
    REELS_9X16 = "reels_9x16"
    YOUTUBE_SHORTS_9X16 = "youtube_shorts_9x16"
    META_FEED_4X5 = "meta_feed_4x5"
    CINEMA_239 = "cinema_239"

    # Lowercase aliases
    broadcast_tv = "broadcast_tv"
    tiktok_9x16 = "tiktok_9x16"
    reels_9x16 = "reels_9x16"
    youtube_shorts_9x16 = "youtube_shorts_9x16"
    meta_feed_4x5 = "meta_feed_4x5"
    cinema_239 = "cinema_239"


class ReframePanMode(str, Enum):
    """Pan-and-scan reframe interpolation mode across aspect ratios (PM-FEAT-021)."""
    STATIC_LOCK = "static_lock"
    LINEAR_TRACK = "linear_track"
    EASE_IN_OUT_COI = "ease_in_out_coi"
    PILLARBOX_SAFE = "pillarbox_safe"

    # Lowercase aliases
    static_lock = "static_lock"
    linear_track = "linear_track"
    ease_in_out_coi = "ease_in_out_coi"
    pillarbox_safe = "pillarbox_safe"


class AspectCropWindowSpec(BaseModel):
    """Calculated pan-and-scan crop window and platform UI safe-zone check (PM-FEAT-021)."""
    target_aspect_ratio: DeliverableAspectRatio = Field(default=DeliverableAspectRatio.RATIO_9_16)
    platform: SocialDeliveryPlatform = Field(default=SocialDeliveryPlatform.TIKTOK_9X16)
    source_width_px: int = Field(default=3840, ge=320)
    source_height_px: int = Field(default=2160, ge=240)
    crop_x_px: int = Field(default=1312, ge=0)
    crop_y_px: int = Field(default=0, ge=0)
    crop_width_px: int = Field(default=1216, ge=100)
    crop_height_px: int = Field(default=2160, ge=100)
    output_width_px: int = Field(default=1080, ge=100)
    output_height_px: int = Field(default=1920, ge=100)
    center_of_interest_x: float = Field(default=0.5, ge=0.0, le=1.0, description="Normalized horizontal subject COI [0..1]")
    center_of_interest_y: float = Field(default=0.48, ge=0.0, le=1.0, description="Normalized vertical subject COI [0..1]")
    pan_mode: ReframePanMode = Field(default=ReframePanMode.EASE_IN_OUT_COI)
    safe_zone_top_pct: float = Field(default=14.0, ge=0.0, le=50.0)
    safe_zone_bottom_pct: float = Field(default=35.0, ge=0.0, le=50.0)
    safe_zone_right_pct: float = Field(default=15.0, ge=0.0, le=50.0)
    safe_zone_left_pct: float = Field(default=6.0, ge=0.0, le=50.0)
    ui_clearance_ok: bool = Field(default=True, description="True if COI clears platform UI overlay zones")
    clearance_notes: str = Field(default="Subject COI clears platform UI overlays.")

    @property
    def aspect_ratio(self) -> DeliverableAspectRatio:
        return self.target_aspect_ratio

    @property
    def coi_x(self) -> float:
        return self.center_of_interest_x

    @property
    def coi_y(self) -> float:
        return self.center_of_interest_y


class CutdownSegmentSpec(BaseModel):
    """Single editorial cutdown segment mapped from source master to deliverable timeline (PM-FEAT-021)."""
    scene_index: int = Field(default=1, ge=1)
    scene_title: str = Field(default="")
    source_in_sec: float = Field(default=0.0, ge=0.0)
    source_out_sec: float = Field(default=5.0, ge=0.0)
    record_in_sec: float = Field(default=0.0, ge=0.0)
    record_out_sec: float = Field(default=5.0, ge=0.0)
    duration_sec: float = Field(default=5.0, ge=0.1)
    src_in_smpte: str = Field(default="00:00:00:00")
    src_out_smpte: str = Field(default="00:00:05:00")
    rec_in_smpte: str = Field(default="00:00:00:00")
    rec_out_smpte: str = Field(default="00:00:05:00")
    narrative_role: str = Field(default="hook", description="hook, hero_action, product_reveal, cta_endcard")


class CutdownVersionSpec(BaseModel):
    """Complete broadcast/social cutdown timeline assembly (:30s, :15s, :06s) (PM-FEAT-021)."""
    cutdown_type: CutdownFormatType = Field(default=CutdownFormatType.CUTDOWN_15S)
    label: str = Field(default=":15s Social Cutdown")
    target_duration_sec: float = Field(default=15.0, ge=1.0)
    actual_duration_sec: float = Field(default=15.0, ge=0.1)
    target_aspect_ratio: DeliverableAspectRatio = Field(default=DeliverableAspectRatio.RATIO_9_16)
    target_platform: SocialDeliveryPlatform = Field(default=SocialDeliveryPlatform.TIKTOK_9X16)
    segments: List[CutdownSegmentSpec] = Field(default_factory=list)
    cta_endcard_sec: float = Field(default=2.0, ge=0.0)
    pacing_notes: str = Field(default="Hook within 1.5s, hero product payoff by endcard.")


class SceneReframeSpec(BaseModel):
    """Per-scene multi-aspect reframe and COI tracking specification (PM-FEAT-021)."""
    scene_index: int = Field(default=1, ge=1)
    scene_title: str = Field(default="")
    source_aspect_ratio: DeliverableAspectRatio = Field(default=DeliverableAspectRatio.RATIO_16_9)
    center_of_interest_x: float = Field(default=0.5, ge=0.0, le=1.0)
    center_of_interest_y: float = Field(default=0.48, ge=0.0, le=1.0)
    pan_mode: ReframePanMode = Field(default=ReframePanMode.EASE_IN_OUT_COI)
    pan_start_coi_x: float = Field(default=0.5, ge=0.0, le=1.0)
    pan_end_coi_x: float = Field(default=0.5, ge=0.0, le=1.0)
    crop_windows: List[AspectCropWindowSpec] = Field(default_factory=list)
    all_platforms_cleared: bool = Field(default=True)
    prompt_token: str = Field(default="")

    @property
    def coi_x(self) -> float:
        return self.center_of_interest_x

    @property
    def coi_y(self) -> float:
        return self.center_of_interest_y


class DeliveryReframeManifestSpec(BaseModel):
    """Master multi-aspect social reframe, safe-zone matrix, and cutdown manifest (PM-FEAT-021)."""
    project_title: str = Field(default="Commercial Production")
    source_aspect_ratio: DeliverableAspectRatio = Field(default=DeliverableAspectRatio.RATIO_16_9)
    source_resolution: str = Field(default="3840x2160")
    fps: int = Field(default=24, ge=12, le=120)
    target_platforms: List[SocialDeliveryPlatform] = Field(default_factory=list)
    scene_reframes: List[SceneReframeSpec] = Field(default_factory=list)
    cutdown_versions: List[CutdownVersionSpec] = Field(default_factory=list)
    safe_zone_audit_passed: bool = Field(default=True)
    deliverable_matrix_count: int = Field(default=0, ge=0)
    prompt_token: str = Field(default="")


# ==============================================================================
# PM-FEAT-022: Broadcast QC, PSE Flash-Safety, Loudness & Rights Clearance
# ==============================================================================


class BroadcastLoudnessStandard(str, Enum):
    """Broadcast, streaming, and theatrical audio loudness standards (PM-FEAT-022)."""
    ATSC_A85 = "atsc_a85"
    EBU_R128 = "ebu_r128"
    STREAMING_AES = "streaming_aes"
    THEATRICAL_DCP = "theatrical_dcp"

    # Lowercase aliases
    atsc_a85 = "atsc_a85"
    ebu_r128 = "ebu_r128"
    streaming_aes = "streaming_aes"
    theatrical_dcp = "theatrical_dcp"


class ClearanceCategory(str, Enum):
    """Legal, union, and regulatory rights clearance categories (PM-FEAT-022)."""
    TALENT_USAGE = "talent_usage"
    MUSIC_SYNC_MASTER = "music_sync_master"
    BRAND_TRADEMARK_IP = "brand_trademark_ip"
    LOCATION_PERMIT = "location_permit"
    AERIAL_FAA_WAIVER = "aerial_faa_waiver"

    # Lowercase aliases
    talent_usage = "talent_usage"
    music_sync_master = "music_sync_master"
    brand_trademark_ip = "brand_trademark_ip"
    location_permit = "location_permit"
    aerial_faa_waiver = "aerial_faa_waiver"


class ClearanceStatus(str, Enum):
    """Rights clearance execution status (PM-FEAT-022)."""
    CLEARED = "cleared"
    PENDING_SIGN_OFF = "pending_sign_off"
    RESTRICTED_TERRITORY = "restricted_territory"

    # Lowercase aliases
    cleared = "cleared"
    pending_sign_off = "pending_sign_off"
    restricted_territory = "restricted_territory"


class QcVerdictStatus(str, Enum):
    """Broadcast technical Quality Control verdict status (PM-FEAT-022)."""
    PASS = "PASS"
    WARN = "WARN"
    FAIL = "FAIL"


class BroadcastTraffickingSlateSpec(BaseModel):
    """Ad-ID / ISCI broadcast trafficking slate and delivery spec (PM-FEAT-022)."""
    ad_id_isci: str = Field(default="OMNI0001000H", description="Ad-ID / ISCI commercial trafficking code")
    client_brand: str = Field(default="Omni Commercial Brand")
    campaign_title: str = Field(default="Commercial Production")
    spot_length_sec: int = Field(default=30, ge=1)
    slate_duration_sec: float = Field(default=5.0, ge=0.0)
    first_frame_of_action_tc: str = Field(default="01:00:00:00")
    head_slate_tc: str = Field(default="00:59:50:00")
    two_pop_tc: str = Field(default="00:59:58:00")
    audio_config: str = Field(default="Stereo L/R + 5.1 Surround")
    closed_captions_embedded: bool = Field(default=True, description="EIA-608 / CEA-708 CC embedded")
    video_codec_profile: str = Field(default="Apple ProRes 422 HQ / XDCAM HD422 50Mbps")
    legal_disclaimer_required: bool = Field(default=False)


class LoudnessComplianceSpec(BaseModel):
    """Broadcast loudness and true-peak ceiling compliance specification (PM-FEAT-022)."""
    standard: BroadcastLoudnessStandard = Field(default=BroadcastLoudnessStandard.ATSC_A85)
    target_integrated_lufs: float = Field(default=-24.0)
    measured_integrated_lufs: float = Field(default=-24.0)
    tolerance_lu: float = Field(default=2.0, ge=0.0)
    max_true_peak_dbtp: float = Field(default=-2.0)
    measured_true_peak_dbtp: float = Field(default=-2.2)
    loudness_range_lu: float = Field(default=6.5, ge=0.0)
    dialogue_gated: bool = Field(default=True)
    verdict: QcVerdictStatus = Field(default=QcVerdictStatus.PASS)
    notes: str = Field(default="Compliant with ATSC A/85 CALM Act target (-24.0 LKFS +/- 2 LU, -2.0 dBTP ceiling).")


class PseFlashCheckSpec(BaseModel):
    """ITU-R BT.1702 / Ofcom Harding FPA photosensitive epilepsy flash-safety check (PM-FEAT-022)."""
    standard_reference: str = Field(default="ITU-R BT.1702 / Ofcom Harding FPA")
    max_flash_frequency_hz: float = Field(default=1.0, ge=0.0)
    flash_limit_hz: float = Field(default=3.0)
    max_luminance_delta_nits: float = Field(default=10.0, ge=0.0)
    red_saturation_flash_detected: bool = Field(default=False)
    spatial_pattern_risk: bool = Field(default=False)
    verdict: QcVerdictStatus = Field(default=QcVerdictStatus.PASS)
    remediation_notes: str = Field(default="No photosensitive flash (>3Hz) or saturated red flicker detected.")


class ClearanceRecordSpec(BaseModel):
    """Individual legal, talent, music, brand, location, or FAA clearance record (PM-FEAT-022)."""
    clearance_id: str = Field(default="CLR-001")
    category: ClearanceCategory = Field(default=ClearanceCategory.TALENT_USAGE)
    item_title: str = Field(default="Principal Talent SAG-AFTRA Session & Broadcast Buyout")
    rights_holder: str = Field(default="Production Legal / Talent Agency")
    territory: str = Field(default="Worldwide / North America & EMEA")
    term_duration: str = Field(default="1 Year Broadcast + Digital Paid Social")
    status: ClearanceStatus = Field(default=ClearanceStatus.CLEARED)
    reference_code: str = Field(default="SAG-2026-CLR-01")
    notes: str = Field(default="")


class SceneQcProfileSpec(BaseModel):
    """Per-scene Broadcast QC, PSE flash safety, and chroma legality profile (PM-FEAT-022)."""
    scene_index: int = Field(default=1, ge=1)
    scene_title: str = Field(default="")
    pse_check: PseFlashCheckSpec = Field(default_factory=PseFlashCheckSpec)
    loudness_target_lufs: float = Field(default=-24.0)
    true_peak_ceiling_dbtp: float = Field(default=-2.0)
    chroma_legal_rec709: bool = Field(default=True, description="Broadcast EBU R103 legal IRE/gamut check")
    overall_verdict: QcVerdictStatus = Field(default=QcVerdictStatus.PASS)
    prompt_token: str = Field(default="")


class MasterBroadcastQcSpec(BaseModel):
    """Complete Master Broadcast QC certificate, loudness, PSE, and rights clearance manifest (PM-FEAT-022)."""
    project_title: str = Field(default="Commercial Production")
    trafficking_slate: BroadcastTraffickingSlateSpec = Field(default_factory=BroadcastTraffickingSlateSpec)
    loudness_compliance: LoudnessComplianceSpec = Field(default_factory=LoudnessComplianceSpec)
    scene_qc_profiles: List[SceneQcProfileSpec] = Field(default_factory=list)
    clearance_records: List[ClearanceRecordSpec] = Field(default_factory=list)
    pse_overall_verdict: QcVerdictStatus = Field(default=QcVerdictStatus.PASS)
    legal_clearance_complete: bool = Field(default=True)
    overall_verdict: QcVerdictStatus = Field(default=QcVerdictStatus.PASS)
    qc_certificate_id: str = Field(default="QC-2026-0001")
    prompt_token: str = Field(default="")


# Aliases for PM-FEAT-021 and PM-FEAT-022
ReframeManifest = DeliveryReframeManifestSpec
SceneReframe = SceneReframeSpec
BroadcastQcSpec = MasterBroadcastQcSpec
BroadcastQcManifest = MasterBroadcastQcSpec
SceneQcSpec = SceneQcProfileSpec


# ==============================================================================
# PM-FEAT-023: 180-Degree Continuity Axis, Eyeline Match & Overhead Blocking Floorplan
# ==============================================================================


class ScreenDirection(str, Enum):
    """Canonical screen travel & gaze direction along the 180-degree axis (PM-FEAT-023)."""
    LEFT_TO_RIGHT = "left_to_right"
    RIGHT_TO_LEFT = "right_to_left"
    TOWARD_CAMERA = "toward_camera"
    AWAY_FROM_CAMERA = "away_from_camera"
    STATIC_CENTERED = "static_centered"

    # Lowercase aliases
    left_to_right = "left_to_right"
    right_to_left = "right_to_left"
    toward_camera = "toward_camera"
    away_from_camera = "away_from_camera"
    static_centered = "static_centered"


class ShotScaleSize(str, Enum):
    """Standard cinematic shot scale hierarchy for 30-degree rule validation (PM-FEAT-023)."""
    EWS = "EWS"
    WS = "WS"
    MLS = "MLS"
    MS = "MS"
    MCU = "MCU"
    CU = "CU"
    ECU = "ECU"


class EditorialCutType(str, Enum):
    """Inter-scene editorial transition classification (PM-FEAT-023)."""
    HARD_CUT = "hard_cut"
    MATCH_ON_ACTION = "match_on_action"
    EYELINE_CUT = "eyeline_cut"
    CONTINUOUS_EXTENSION = "continuous_extension"
    L_CUT = "l_cut"
    J_CUT = "j_cut"

    # Lowercase aliases
    hard_cut = "hard_cut"
    match_on_action = "match_on_action"
    eyeline_cut = "eyeline_cut"
    continuous_extension = "continuous_extension"
    l_cut = "l_cut"
    j_cut = "j_cut"


class StageBlockingEntity(BaseModel):
    """Subject, performer, or hero product marker on the 2D overhead stage floorplan (PM-FEAT-023)."""
    entity_id: str = Field(default="subject_1")
    label: str = Field(default="Hero Subject")
    role: str = Field(default="talent", description="talent, hero_product, prop, or vehicle")
    x_meters: float = Field(default=0.0, description="Stage X coordinate in meters (-left / +right)")
    y_meters: float = Field(default=0.0, description="Stage Y coordinate in meters (-upstage / +downstage)")
    facing_deg: float = Field(default=90.0, ge=-360.0, le=360.0, description="Entity facing azimuth in degrees")
    eyeline_deg: float = Field(default=15.0, ge=-180.0, le=180.0, description="Eyeline angle relative to camera axis in degrees")
    motion_dx_meters: float = Field(default=0.0, description="Horizontal displacement across scene in meters")
    motion_dy_meters: float = Field(default=0.0, description="Depth displacement across scene in meters")
    screen_direction: ScreenDirection = Field(default=ScreenDirection.LEFT_TO_RIGHT)
    color_hex: str = Field(default="#38BDF8")


class CameraAxisPlacement(BaseModel):
    """Overhead 2D camera placement, aim azimuth, FOV, and 180-degree axis side (PM-FEAT-023)."""
    camera_id: str = Field(default="CAM_A")
    x_meters: float = Field(default=0.0)
    y_meters: float = Field(default=-3.5)
    aim_azimuth_deg: float = Field(default=90.0, ge=-360.0, le=360.0)
    fov_deg: float = Field(default=48.0, ge=5.0, le=160.0)
    focal_length_mm: int = Field(default=35, ge=8, le=600)
    axis_side: str = Field(default="A_SIDE", description="Side of 180-degree line of action: A_SIDE or B_SIDE")
    axis_angle_deg: float = Field(default=0.0, ge=-180.0, le=180.0)
    height_meters: float = Field(default=1.55, ge=0.0)


class InterSceneCutCheckSpec(BaseModel):
    """Inter-scene continuity verification across 180-degree axis, 30-degree rule, and Kelvin drift (PM-FEAT-023)."""
    from_scene_index: int = Field(default=1, ge=1)
    to_scene_index: int = Field(default=2, ge=1)
    cut_type: EditorialCutType = Field(default=EditorialCutType.MATCH_ON_ACTION)
    axis_preserved: bool = Field(default=True)
    axis_side_from: str = Field(default="A_SIDE")
    axis_side_to: str = Field(default="A_SIDE")
    camera_angle_delta_deg: float = Field(default=35.0, ge=0.0)
    thirty_degree_rule_ok: bool = Field(default=True)
    shot_scale_from: ShotScaleSize = Field(default=ShotScaleSize.WS)
    shot_scale_to: ShotScaleSize = Field(default=ShotScaleSize.MS)
    screen_direction_consistent: bool = Field(default=True)
    eyeline_match_ok: bool = Field(default=True)
    kelvin_delta_k: float = Field(default=0.0, ge=0.0)
    kelvin_continuity_ok: bool = Field(default=True)
    warnings: List[str] = Field(default_factory=list)
    violations: List[str] = Field(default_factory=list)
    passed: bool = Field(default=True)


class SceneBlockingSpec(BaseModel):
    """Per-scene 180-degree axis lock, eyeline angle, shot scale, and 2D stage blocking (PM-FEAT-023)."""
    scene_index: int = Field(default=1, ge=1)
    scene_title: str = Field(default="")
    screen_direction: ScreenDirection = Field(default=ScreenDirection.LEFT_TO_RIGHT)
    shot_scale: ShotScaleSize = Field(default=ShotScaleSize.MS)
    cut_type_in: EditorialCutType = Field(default=EditorialCutType.HARD_CUT)
    line_of_action_deg: float = Field(default=0.0, ge=-180.0, le=180.0)
    axis_side: str = Field(default="A_SIDE")
    eyeline_angle_deg: float = Field(default=15.0, ge=-180.0, le=180.0)
    one_eighty_lock_ok: bool = Field(default=True)
    color_temp_kelvin: int = Field(default=5600, ge=1500, le=15000)
    stage_width_meters: float = Field(default=12.0, gt=0.0)
    stage_depth_meters: float = Field(default=10.0, gt=0.0)
    camera: CameraAxisPlacement = Field(default_factory=CameraAxisPlacement)
    entities: List[StageBlockingEntity] = Field(default_factory=list)
    blocking_notes: str = Field(default="")
    prompt_token: str = Field(default="")


class MasterContinuityBlockingSpec(BaseModel):
    """Master continuity manifest, inter-scene cut audit, and overhead blocking floorplan (PM-FEAT-023)."""
    project_title: str = Field(default="Commercial Production")
    dominant_screen_direction: ScreenDirection = Field(default=ScreenDirection.LEFT_TO_RIGHT)
    master_axis_deg: float = Field(default=0.0, ge=-180.0, le=180.0)
    master_axis_side: str = Field(default="A_SIDE")
    scene_blockings: List[SceneBlockingSpec] = Field(default_factory=list)
    cut_checks: List[InterSceneCutCheckSpec] = Field(default_factory=list)
    all_180_axis_locked: bool = Field(default=True)
    all_30_rule_passed: bool = Field(default=True)
    all_kelvin_continuous: bool = Field(default=True)
    continuity_passed: bool = Field(default=True)
    overall_continuity_score: float = Field(default=100.0, ge=0.0, le=100.0)
    axis_violations_count: int = Field(default=0, ge=0)
    prompt_token: str = Field(default="")

    @model_validator(mode="after")
    def _sync_continuity_metrics(self) -> "MasterContinuityBlockingSpec":
        if self.cut_checks and self.axis_violations_count == 0:
            violations_c = sum(len(c.violations) for c in self.cut_checks)
            if violations_c > 0:
                object.__setattr__(self, "axis_violations_count", violations_c)
        return self


# ==============================================================================
# PM-FEAT-024: Client Review Notes, Frame-Accurate Annotations & Signoff Gate
# ==============================================================================


class ReviewApprovalStatus(str, Enum):
    """Client/agency creative approval state for a scene or master production (PM-FEAT-024)."""
    APPROVED = "approved"
    CHANGES_REQUESTED = "changes_requested"
    PENDING_REVIEW = "pending_review"
    LOCKED_FINAL = "locked_final"

    # Lowercase aliases
    approved = "approved"
    changes_requested = "changes_requested"
    pending_review = "pending_review"
    locked_final = "locked_final"


class ReviewerRole(str, Enum):
    """Stakeholder discipline authoring a timestamped review annotation (PM-FEAT-024)."""
    DIRECTOR = "director"
    AGENCY_CREATIVE = "agency_creative"
    CLIENT_BRAND = "client_brand"
    POST_PRODUCER = "post_producer"
    VFX_SUPERVISOR = "vfx_supervisor"

    # Lowercase aliases
    director = "director"
    agency_creative = "agency_creative"
    client_brand = "client_brand"
    post_producer = "post_producer"
    vfx_supervisor = "vfx_supervisor"


class MarkerColorTag(str, Enum):
    """NLE / DaVinci Resolve / Frame.io marker color tags (PM-FEAT-024)."""
    CYAN = "CYAN"
    AMBER = "AMBER"
    RED = "RED"
    GREEN = "GREEN"
    MAGENTA = "MAGENTA"

    # Lowercase aliases
    cyan = "CYAN"
    amber = "AMBER"
    red = "RED"
    green = "GREEN"
    magenta = "MAGENTA"


class ReviewPinCoordinate(BaseModel):
    """Normalized frame spatial pin coordinate for visual review annotations (PM-FEAT-024)."""
    x_norm: float = Field(default=0.5, ge=0.0, le=1.0)
    y_norm: float = Field(default=0.5, ge=0.0, le=1.0)
    radius_norm: float = Field(default=0.06, ge=0.01, le=0.5)


class ReviewAnnotationSpec(BaseModel):
    """Frame-accurate client/agency review note with optional spatial pin and edit delta (PM-FEAT-024)."""
    note_id: str = Field(default="REV-001")
    scene_index: int = Field(default=1, ge=1)
    timecode_smpte: str = Field(default="00:00:01:00")
    timecode_sec: float = Field(default=1.0, ge=0.0)
    frame_number: int = Field(default=24, ge=0)
    reviewer_role: ReviewerRole = Field(default=ReviewerRole.DIRECTOR)
    reviewer_name: str = Field(default="Lead Creative Director")
    marker_color: MarkerColorTag = Field(default=MarkerColorTag.CYAN)
    comment: str = Field(default="Composition, pacing, and brand visual anchor verified.")
    target_parameter: str = Field(default="lighting")
    resolved: bool = Field(default=True)
    blocking_gate: bool = Field(default=False)
    pin: Optional[ReviewPinCoordinate] = Field(default=None)
    compiled_edit_delta: str = Field(default="")


class SceneReviewSignoffSpec(BaseModel):
    """Per-scene stakeholder signoff status and timestamped review annotations (PM-FEAT-024)."""
    scene_index: int = Field(default=1, ge=1)
    scene_title: str = Field(default="")
    revision: int = Field(default=1, ge=1)
    approval_status: ReviewApprovalStatus = Field(default=ReviewApprovalStatus.APPROVED)
    annotations: List[ReviewAnnotationSpec] = Field(default_factory=list)
    open_notes_count: int = Field(default=0, ge=0)
    resolved_notes_count: int = Field(default=0, ge=0)
    signoff_by: str = Field(default="Director & Agency Producer")
    prompt_token: str = Field(default="")

    @model_validator(mode="after")
    def _sync_note_counts(self) -> "SceneReviewSignoffSpec":
        if self.annotations:
            open_c = sum(1 for a in self.annotations if not a.resolved)
            res_c = sum(1 for a in self.annotations if a.resolved)
            object.__setattr__(self, "open_notes_count", open_c)
            object.__setattr__(self, "resolved_notes_count", res_c)
        return self


class MasterClientReviewSpec(BaseModel):
    """Master client/agency review manifest and live-render approval gate (PM-FEAT-024)."""
    project_title: str = Field(default="Commercial Production")
    revision: int = Field(default=1, ge=1)
    overall_status: ReviewApprovalStatus = Field(default=ReviewApprovalStatus.APPROVED)
    overall_approval_status: Optional[ReviewApprovalStatus] = Field(default=None)
    scene_reviews: List[SceneReviewSignoffSpec] = Field(default_factory=list)
    total_notes_count: int = Field(default=0, ge=0)
    open_notes_count: int = Field(default=0, ge=0)
    blocking_notes_count: int = Field(default=0, ge=0)
    unresolved_blockers: int = Field(default=0, ge=0)
    ready_for_live_render: bool = Field(default=True)
    signoff_summary: str = Field(default="All creative and agency review gates approved for production.")
    prompt_token: str = Field(default="")

    @model_validator(mode="after")
    def _sync_review_gate(self) -> "MasterClientReviewSpec":
        if "overall_status" not in self.model_fields_set and self.overall_approval_status is not None:
            object.__setattr__(self, "overall_status", self.overall_approval_status)
        if "blocking_notes_count" not in self.model_fields_set and self.unresolved_blockers > 0:
            object.__setattr__(self, "blocking_notes_count", self.unresolved_blockers)
        if self.scene_reviews:
            all_notes = [a for sr in self.scene_reviews for a in sr.annotations]
            if all_notes:
                open_c = sum(1 for a in all_notes if not a.resolved)
                block_c = sum(1 for a in all_notes if not a.resolved and a.blocking_gate)
                object.__setattr__(self, "total_notes_count", len(all_notes))
                object.__setattr__(self, "open_notes_count", open_c)
                object.__setattr__(self, "blocking_notes_count", block_c)
            else:
                open_c = sum(sr.open_notes_count for sr in self.scene_reviews)
                if open_c > 0 and self.open_notes_count == 0:
                    object.__setattr__(self, "open_notes_count", open_c)
            if any(sr.approval_status == ReviewApprovalStatus.CHANGES_REQUESTED for sr in self.scene_reviews):
                if self.overall_status in (ReviewApprovalStatus.APPROVED, ReviewApprovalStatus.LOCKED_FINAL):
                    object.__setattr__(self, "overall_status", ReviewApprovalStatus.CHANGES_REQUESTED)
        object.__setattr__(self, "overall_approval_status", self.overall_status)
        object.__setattr__(self, "unresolved_blockers", self.blocking_notes_count)
        if (
            self.overall_status in (ReviewApprovalStatus.CHANGES_REQUESTED, ReviewApprovalStatus.PENDING_REVIEW)
            or self.blocking_notes_count > 0
        ):
            object.__setattr__(self, "ready_for_live_render", False)
        return self

    @property
    def approval_status(self) -> ReviewApprovalStatus:
        return self.overall_status


# Aliases for PM-FEAT-023 and PM-FEAT-024
ContinuityManifest = MasterContinuityBlockingSpec
SceneBlocking = SceneBlockingSpec
ClientReviewManifest = MasterClientReviewSpec
SceneReviewSpec = SceneReviewSignoffSpec


# ==============================================================================
# PM-FEAT-025: C2PA Content Credentials v2.1 & Talent Likeness Disclosure
# ==============================================================================


class SyntheticDisclosureTier(str, Enum):
    """C2PA / EU AI Act Article 50 generative disclosure tier (PM-FEAT-025)."""
    FULL_AI_SYNTHETIC = "full_ai_synthetic"
    HYBRID_ICVFX_ASSISTED = "hybrid_icvfx_assisted"
    LIVE_ACTION_WITH_AI_PREVIS = "live_action_with_ai_previs"
    VIRTUAL_DIGITAL_REPLICA = "virtual_digital_replica"

    # Lowercase aliases
    full_ai_synthetic = "full_ai_synthetic"
    hybrid_icvfx_assisted = "hybrid_icvfx_assisted"
    live_action_with_ai_previs = "live_action_with_ai_previs"
    virtual_digital_replica = "virtual_digital_replica"


class C2paActionType(str, Enum):
    """C2PA Content Credentials v2.1 action assertion taxonomy (PM-FEAT-025)."""
    CREATED = "c2pa.created"
    EDITED = "c2pa.edited"
    TRANSCODED = "c2pa.transcoded"
    COMPOSITED = "c2pa.composited"
    PUBLISHED = "c2pa.published"

    # Lowercase aliases
    created = "c2pa.created"
    edited = "c2pa.edited"
    transcoded = "c2pa.transcoded"
    composited = "c2pa.composited"
    published = "c2pa.published"


class LikenessConsentStatus(str, Enum):
    """Talent likeness & digital replica consent compliance state (PM-FEAT-025)."""
    VERIFIED_CONSENT = "verified_consent"
    SYNTHETIC_NON_HUMAN = "synthetic_non_human"
    ORIGINAL_COMPOSITE_PERSONA = "original_composite_persona"
    PENDING_CONSENT = "pending_consent"
    REVOKED = "revoked"

    # Lowercase aliases
    verified_consent = "verified_consent"
    synthetic_non_human = "synthetic_non_human"
    original_composite_persona = "original_composite_persona"
    pending_consent = "pending_consent"
    revoked = "revoked"


class C2paIngredientSpec(BaseModel):
    """C2PA v2.1 provenance ingredient asset binding (PM-FEAT-025)."""
    ingredient_id: str = Field(default="ING-001")
    title: str = Field(default="Nano Banana Visual Anchor")
    format: str = Field(default="image/svg+xml")
    relationship: str = Field(default="parentOf", description="parentOf, componentOf, or inputTo")
    instance_id: str = Field(default="xmp:iid:omni-2026-001")
    document_id: str = Field(default="xmp:did:omni-2026-001")
    hash_sha256: str = Field(default="")
    generative_model: str = Field(default="gemini-3-pro-image")
    synthetic_tier: SyntheticDisclosureTier = Field(default=SyntheticDisclosureTier.FULL_AI_SYNTHETIC)
    notes: str = Field(default="")


class C2paAssertionActionSpec(BaseModel):
    """C2PA v2.1 c2pa.actions assertion entry (PM-FEAT-025)."""
    model_config = ConfigDict(protected_namespaces=())

    action_id: str = Field(default="ACT-001")
    action: C2paActionType = Field(default=C2paActionType.CREATED)
    digital_source_type: str = Field(
        default="http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"
    )
    software_agent: str = Field(default=f"OmniMovieDirector/{__version__}")
    model_used: str = Field(default="gemini-omni-1.1-flash-preview")
    when_iso8601: str = Field(default="2026-11-21T00:00:00Z")
    parameters: Dict[str, Any] = Field(default_factory=dict)
    description: str = Field(default="Synthesized within the 2026 Gemini Model Matrix provenance pipeline.")


class TalentLikenessRecordSpec(BaseModel):
    """SAG-AFTRA & EU AI Act talent likeness disclosure and digital replica consent record (PM-FEAT-025)."""
    record_id: str = Field(default="LIKENESS-001")
    character_name: str = Field(default="Hero Subject")
    performer_name: Optional[str] = Field(default=None)
    is_human_likeness: bool = Field(default=False)
    is_digital_replica: bool = Field(default=False)
    consent_status: LikenessConsentStatus = Field(default=LikenessConsentStatus.ORIGINAL_COMPOSITE_PERSONA)
    synthetic_tier: SyntheticDisclosureTier = Field(default=SyntheticDisclosureTier.FULL_AI_SYNTHETIC)
    union_jurisdiction: str = Field(default="SAG-AFTRA / EU AI Act Art. 50")
    consent_reference_id: str = Field(default="CONSENT-2026-001")
    voice_cloning_used: bool = Field(default=False)
    territory: str = Field(default="Worldwide")
    expiration_date: Optional[str] = Field(default=None)
    disclosure_label: str = Field(default="Original composite synthetic persona — no human likeness replica.")
    notes: str = Field(default="")


class SceneC2paProvenanceSpec(BaseModel):
    """Per-scene C2PA Content Credentials v2.1 & talent likeness disclosure profile (PM-FEAT-025)."""
    scene_index: int = Field(default=1, ge=1)
    scene_title: str = Field(default="")
    synthetic_tier: SyntheticDisclosureTier = Field(default=SyntheticDisclosureTier.FULL_AI_SYNTHETIC)
    digital_source_type: str = Field(
        default="http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"
    )
    claim_generator: str = Field(default=f"OmniMovieDirector/{__version__}")
    actions: List[C2paAssertionActionSpec] = Field(default_factory=list)
    ingredients: List[C2paIngredientSpec] = Field(default_factory=list)
    talent_likeness_records: List[TalentLikenessRecordSpec] = Field(default_factory=list)
    ai_disclosure_required: bool = Field(default=True)
    eu_ai_act_art50_compliant: bool = Field(default=True)
    watermark_c2pa_soft_binding: bool = Field(default=True)
    consent_gate_passed: bool = Field(default=True)
    provenance_hash_sha256: str = Field(default="")
    prompt_token: str = Field(default="")

    @model_validator(mode="after")
    def _sync_scene_provenance(self) -> "SceneC2paProvenanceSpec":
        if any(
            rec.consent_status in (LikenessConsentStatus.PENDING_CONSENT, LikenessConsentStatus.REVOKED)
            for rec in self.talent_likeness_records
        ):
            object.__setattr__(self, "consent_gate_passed", False)
        return self


class MasterC2paProvenanceSpec(BaseModel):
    """Master C2PA Content Credentials v2.1 manifest and talent likeness disclosure (PM-FEAT-025)."""
    project_title: str = Field(default="Commercial Production")
    c2pa_spec_version: str = Field(default="2.1")
    claim_generator: str = Field(default=f"OmniMovieDirector/{__version__}")
    manifest_id: str = Field(default="urn:c2pa:omni-director:2026:0001")
    synthetic_tier: SyntheticDisclosureTier = Field(default=SyntheticDisclosureTier.FULL_AI_SYNTHETIC)
    digital_source_type: str = Field(
        default="http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"
    )
    actions: List[C2paAssertionActionSpec] = Field(default_factory=list)
    ingredients: List[C2paIngredientSpec] = Field(default_factory=list)
    talent_likeness_records: List[TalentLikenessRecordSpec] = Field(default_factory=list)
    scene_provenances: List[SceneC2paProvenanceSpec] = Field(default_factory=list)
    ai_disclosure_badge_text: str = Field(
        default="Content Credentials (C2PA v2.1) • AI-Assisted Synthetic Production"
    )
    eu_ai_act_art50_compliant: bool = Field(default=True)
    sag_aftra_digital_replica_compliant: bool = Field(default=True)
    all_likeness_consents_verified: bool = Field(default=True)
    manifest_signed: bool = Field(default=True)
    signing_algorithm: str = Field(default="ES256 / Ed25519")
    provenance_summary: str = Field(
        default="C2PA v2.1 Content Credentials verified across generative assets and likeness disclosures."
    )
    prompt_token: str = Field(default="")

    @model_validator(mode="after")
    def _sync_master_provenance(self) -> "MasterC2paProvenanceSpec":
        all_records = list(self.talent_likeness_records)
        for sp in self.scene_provenances:
            all_records.extend(sp.talent_likeness_records)
        unverified = any(
            rec.consent_status in (LikenessConsentStatus.PENDING_CONSENT, LikenessConsentStatus.REVOKED)
            for rec in all_records
        ) or any(not sp.consent_gate_passed for sp in self.scene_provenances)
        if unverified:
            object.__setattr__(self, "all_likeness_consents_verified", False)
            object.__setattr__(self, "sag_aftra_digital_replica_compliant", False)
        return self


# Aliases for PM-FEAT-025
C2paProvenanceSpec = MasterC2paProvenanceSpec
C2paManifest = MasterC2paProvenanceSpec
SceneProvenanceSpec = SceneC2paProvenanceSpec


# ==============================================================================
# PM-FEAT-026: On-Set Stunt, Pyro/SFX, Rigging & Environmental Safety Risk Assessment Matrix / JSA
# ==============================================================================


class SafetyHazardCategory(str, Enum):
    """On-set production hazard categories for Job Safety Analysis (PM-FEAT-026)."""
    KINETIC_MOCO_ARM = "kinetic_moco_arm"
    STUNT_VEHICLE = "stunt_vehicle"
    AERIAL_UAV = "aerial_uav"
    PYRO_ATMOSPHERIC_SFX = "pyro_atmospheric_sfx"
    WIRE_RIGGING_HEIGHT = "wire_rigging_height"
    ELECTRICAL_DMX_WET = "electrical_dmx_wet"
    LASER_OPTICAL = "laser_optical"
    FOOD_ALLERGEN_THERMAL = "food_allergen_thermal"

    # Lowercase aliases
    kinetic_moco_arm = "kinetic_moco_arm"
    stunt_vehicle = "stunt_vehicle"
    aerial_uav = "aerial_uav"
    pyro_atmospheric_sfx = "pyro_atmospheric_sfx"
    wire_rigging_height = "wire_rigging_height"
    electrical_dmx_wet = "electrical_dmx_wet"
    laser_optical = "laser_optical"
    food_allergen_thermal = "food_allergen_thermal"


class RiskSeverityLevel(str, Enum):
    """5x5 JSA risk severity classification tier (PM-FEAT-026)."""
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"

    # Lowercase aliases
    low = "low"
    moderate = "moderate"
    high = "high"
    critical = "critical"


class SafetySignoffStatus(str, Enum):
    """Production safety JSA clearance gate status (PM-FEAT-026)."""
    CLEARED = "cleared"
    MITIGATED = "mitigated"
    HOLD_REQUIRED = "hold_required"

    # Lowercase aliases
    cleared = "cleared"
    mitigated = "mitigated"
    hold_required = "hold_required"


class SafetyHazardControlSpec(BaseModel):
    """Individual on-set hazard assessment, 5x5 risk score, and engineering control (PM-FEAT-026)."""
    hazard_id: str = Field(default="HAZ-001")
    category: SafetyHazardCategory = Field(default=SafetyHazardCategory.KINETIC_MOCO_ARM)
    hazard_description: str = Field(default="Motion control robotic arm sweep and stage perimeter clearance.")
    likelihood_score: int = Field(default=2, ge=1, le=5)
    severity_score: int = Field(default=2, ge=1, le=5)
    risk_rating: int = Field(default=4, ge=1, le=25)
    risk_level: RiskSeverityLevel = Field(default=RiskSeverityLevel.LOW)
    residual_risk_level: RiskSeverityLevel = Field(default=RiskSeverityLevel.LOW)
    exclusion_zone_m: float = Field(default=3.0, ge=0.0)
    engineering_controls: List[str] = Field(
        default_factory=lambda: ["Hardware E-stop interlock", "Laser perimeter curtain"]
    )
    ppe_required: List[str] = Field(
        default_factory=lambda: ["High-visibility stage vest", "ANSI Z87.1 safety eyewear"]
    )
    responsible_supervisor: str = Field(default="1st AD / Key Grip")
    mitigation_verified: bool = Field(default=True)
    signoff_status: SafetySignoffStatus = Field(default=SafetySignoffStatus.CLEARED)
    notes: str = Field(default="")

    @model_validator(mode="after")
    def _sync_risk_matrix(self) -> "SafetyHazardControlSpec":
        computed_rating = self.likelihood_score * self.severity_score
        if "risk_rating" not in self.model_fields_set:
            object.__setattr__(self, "risk_rating", computed_rating)
        active_rating = self.risk_rating
        if "risk_level" not in self.model_fields_set:
            if active_rating >= 15:
                inferred_level = RiskSeverityLevel.CRITICAL
            elif active_rating >= 10:
                inferred_level = RiskSeverityLevel.HIGH
            elif active_rating >= 5:
                inferred_level = RiskSeverityLevel.MODERATE
            else:
                inferred_level = RiskSeverityLevel.LOW
            object.__setattr__(self, "risk_level", inferred_level)
        if not self.mitigation_verified:
            object.__setattr__(self, "signoff_status", SafetySignoffStatus.HOLD_REQUIRED)
        return self


class StandbyMedicalAndEmergencySpec(BaseModel):
    """On-set standby medical, fire safety, E-stop, and trauma response specification (PM-FEAT-026)."""
    set_medic_on_standby: bool = Field(default=True)
    medic_qualification: str = Field(default="Certified Set Paramedic / EMT-P")
    fire_safety_officer_required: bool = Field(default=False)
    ambulance_on_standby: bool = Field(default=False)
    nearest_trauma_center: str = Field(default="Regional Level-1 Trauma Center (<15 min EMS)")
    emergency_muster_point: str = Field(default="Exterior Stage North Gate Alpha")
    emergency_radio_channel: str = Field(default="Channel 1 — Priority Safety Net")
    e_stop_locations: List[str] = Field(
        default_factory=lambda: ["Video Village", "MoCo / Crane Base", "Stage Door B"]
    )
    sds_sheets_staged: bool = Field(default=True)
    safety_briefing_time: str = Field(default="07:00 Call Time Tailgate")


class SceneSafetyRiskSpec(BaseModel):
    """Per-scene Job Safety Analysis (JSA) hazard matrix and exclusion zone spec (PM-FEAT-026)."""
    scene_index: int = Field(default=1, ge=1)
    scene_title: str = Field(default="")
    hazards: List[SafetyHazardControlSpec] = Field(default_factory=list)
    max_risk_rating: int = Field(default=4, ge=1, le=25)
    overall_risk_level: RiskSeverityLevel = Field(default=RiskSeverityLevel.LOW)
    max_exclusion_zone_m: float = Field(default=3.0, ge=0.0)
    signoff_status: SafetySignoffStatus = Field(default=SafetySignoffStatus.CLEARED)
    stunt_coordinator_required: bool = Field(default=False)
    pyro_permit_required: bool = Field(default=False)
    rso_laser_clearance_required: bool = Field(default=False)
    safety_officer_name: str = Field(default="1st AD / Production Safety Officer")
    jsa_notes: str = Field(default="")
    prompt_token: str = Field(default="")

    @model_validator(mode="after")
    def _sync_scene_safety(self) -> "SceneSafetyRiskSpec":
        if self.hazards:
            rank = {
                RiskSeverityLevel.LOW: 1,
                RiskSeverityLevel.MODERATE: 2,
                RiskSeverityLevel.HIGH: 3,
                RiskSeverityLevel.CRITICAL: 4,
            }
            max_rating = max(h.risk_rating for h in self.hazards)
            max_zone = max(h.exclusion_zone_m for h in self.hazards)
            object.__setattr__(self, "max_risk_rating", max_rating)
            object.__setattr__(self, "max_exclusion_zone_m", max_zone)
            if "overall_risk_level" not in self.model_fields_set:
                top_hazard = max(self.hazards, key=lambda h: rank.get(h.risk_level, 1))
                object.__setattr__(self, "overall_risk_level", top_hazard.risk_level)
            if any(
                h.signoff_status == SafetySignoffStatus.HOLD_REQUIRED or not h.mitigation_verified
                for h in self.hazards
            ):
                object.__setattr__(self, "signoff_status", SafetySignoffStatus.HOLD_REQUIRED)
            elif (
                "signoff_status" not in self.model_fields_set
                and any(h.signoff_status == SafetySignoffStatus.MITIGATED for h in self.hazards)
            ):
                object.__setattr__(self, "signoff_status", SafetySignoffStatus.MITIGATED)
            if any(
                h.category in (SafetyHazardCategory.STUNT_VEHICLE, SafetyHazardCategory.WIRE_RIGGING_HEIGHT)
                for h in self.hazards
            ):
                object.__setattr__(self, "stunt_coordinator_required", True)
            if any(h.category == SafetyHazardCategory.PYRO_ATMOSPHERIC_SFX for h in self.hazards):
                object.__setattr__(self, "pyro_permit_required", True)
            if any(h.category == SafetyHazardCategory.LASER_OPTICAL for h in self.hazards):
                object.__setattr__(self, "rso_laser_clearance_required", True)
        return self


class MasterSafetyRiskSpec(BaseModel):
    """Master On-Set Stunt, Pyro/SFX, Rigging & Environmental Safety JSA Manifest (PM-FEAT-026)."""
    project_title: str = Field(default="Commercial Production")
    jsa_document_id: str = Field(default="JSA-2026-0001")
    production_safety_officer: str = Field(default="Certified 1st AD & Unit Safety Coordinator")
    standby_emergency: StandbyMedicalAndEmergencySpec = Field(default_factory=StandbyMedicalAndEmergencySpec)
    scene_safety_specs: List[SceneSafetyRiskSpec] = Field(default_factory=list)
    overall_risk_level: RiskSeverityLevel = Field(default=RiskSeverityLevel.LOW)
    highest_risk_rating: int = Field(default=4, ge=1, le=25)
    total_hazards_identified: int = Field(default=0, ge=0)
    open_holds_count: int = Field(default=0, ge=0)
    signoff_status: SafetySignoffStatus = Field(default=SafetySignoffStatus.CLEARED)
    all_hazards_mitigated: bool = Field(default=True)
    jsa_summary: str = Field(
        default="All stage, kinetic rig, electrical, and environmental hazards assessed and mitigated."
    )
    prompt_token: str = Field(default="")

    @model_validator(mode="after")
    def _sync_master_safety(self) -> "MasterSafetyRiskSpec":
        if self.scene_safety_specs:
            rank = {
                RiskSeverityLevel.LOW: 1,
                RiskSeverityLevel.MODERATE: 2,
                RiskSeverityLevel.HIGH: 3,
                RiskSeverityLevel.CRITICAL: 4,
            }
            all_hazards = [h for ss in self.scene_safety_specs for h in ss.hazards]
            if all_hazards:
                object.__setattr__(self, "total_hazards_identified", len(all_hazards))
                object.__setattr__(self, "highest_risk_rating", max(h.risk_rating for h in all_hazards))
            if "overall_risk_level" not in self.model_fields_set:
                top_scene = max(self.scene_safety_specs, key=lambda ss: rank.get(ss.overall_risk_level, 1))
                object.__setattr__(self, "overall_risk_level", top_scene.overall_risk_level)
            hold_hazards = sum(
                1 for h in all_hazards
                if h.signoff_status == SafetySignoffStatus.HOLD_REQUIRED or not h.mitigation_verified
            )
            hold_scenes = sum(
                1 for ss in self.scene_safety_specs
                if not ss.hazards and ss.signoff_status == SafetySignoffStatus.HOLD_REQUIRED
            )
            total_holds = hold_hazards + hold_scenes
            if total_holds > 0:
                object.__setattr__(self, "open_holds_count", total_holds)
                object.__setattr__(self, "all_hazards_mitigated", False)
                object.__setattr__(self, "signoff_status", SafetySignoffStatus.HOLD_REQUIRED)
            elif (
                "signoff_status" not in self.model_fields_set
                and any(ss.signoff_status == SafetySignoffStatus.MITIGATED for ss in self.scene_safety_specs)
            ):
                object.__setattr__(self, "signoff_status", SafetySignoffStatus.MITIGATED)
        if self.open_holds_count > 0:
            object.__setattr__(self, "all_hazards_mitigated", False)
            object.__setattr__(self, "signoff_status", SafetySignoffStatus.HOLD_REQUIRED)
        return self


# Aliases for PM-FEAT-026
SafetyRiskSpec = MasterSafetyRiskSpec
SafetyJsaManifest = MasterSafetyRiskSpec
SceneSafetySpec = SceneSafetyRiskSpec


# ==============================================================================
# PM-FEAT-027: Multi-Territory Localization, ADR Dubbing Studio, Lip-Sync Timing & Safe-Supers Engine
# ==============================================================================


class LocaleSyncStatus(str, Enum):
    """Lip-sync timing drift status for localized ADR dialogue lines (PM-FEAT-027)."""
    LOCKED = "locked"
    STRETCH_CAUTION = "stretch_caution"
    RESCRIPT_REQUIRED = "rescript_required"

    # Lowercase aliases
    locked = "locked"
    stretch_caution = "stretch_caution"
    rescript_required = "rescript_required"


class SupersSafeStatus(str, Enum):
    """On-screen graphic supers and title safe-zone fit classification (PM-FEAT-027)."""
    CLEAR = "clear"
    TIGHT_WRAP = "tight_wrap"
    SAFE_ZONE_OVERFLOW = "safe_zone_overflow"

    # Lowercase aliases
    clear = "clear"
    tight_wrap = "tight_wrap"
    safe_zone_overflow = "safe_zone_overflow"


class LocalizedLineSpec(BaseModel):
    """Per-locale translated dialogue/VO line with syllable/WPS lip-sync telemetry (PM-FEAT-027)."""
    locale: str
    bcp47_tag: str = ""
    translated_text: str = ""
    syllable_count: int = Field(default=0, ge=0)
    word_count: int = Field(default=0, ge=0)
    target_wps: float = Field(default=2.0, ge=0.0)
    duration_sec: float = Field(default=8.0, ge=0.0)
    lip_sync_ratio: float = Field(default=1.0, ge=0.0)
    sync_status: LocaleSyncStatus = LocaleSyncStatus.LOCKED
    requires_viseme_retime: bool = False


class LocaleAdaptationSpec(BaseModel):
    """Territory-level localization, ADR, and safe-supers compliance profile (PM-FEAT-027)."""
    locale: str
    bcp47_tag: str
    territory_label: str
    direction: str = "ltr"
    adr_required: bool = True
    lines: List[LocalizedLineSpec] = Field(default_factory=list)
    localized_supers_text: str = ""
    supers_expansion_pct: float = 0.0
    supers_status: SupersSafeStatus = SupersSafeStatus.CLEAR
    max_lip_sync_ratio: float = Field(default=1.0, ge=0.0)
    compliance_notes: List[str] = Field(default_factory=list)


class AdrSpottingCueSpec(BaseModel):
    """Frame-accurate ADR dubbing spotting sheet cue with pre-roll beeps (PM-FEAT-027)."""
    cue_id: str
    scene_number: int = Field(..., ge=1)
    character_name: str
    locale: str
    in_tc: str
    out_tc: str
    pre_roll_beeps: int = Field(default=3, ge=0)
    source_line: str = ""
    adapted_line: str = ""
    emotion_tag: str = "neutral"
    lip_sync_ratio: float = Field(default=1.0, ge=0.0)
    loop_group_flag: bool = False


class LocalizationManifestSpec(BaseModel):
    """Master multi-territory localization, ADR dubbing, and IMSC1 timed-text manifest (PM-FEAT-027)."""
    source_locale: str = "en-US"
    target_locales: List[str] = Field(default_factory=list)
    territories: List[LocaleAdaptationSpec] = Field(default_factory=list)
    adr_cues: List[AdrSpottingCueSpec] = Field(default_factory=list)
    imsc1_profile: str = "imsc1-text-1.1"
    max_allowed_wps: float = Field(default=2.5, ge=0.0)
    max_allowed_drift_ratio: float = Field(default=1.15, ge=0.0)
    broadcast_ready: bool = True
    summary_notes: List[str] = Field(default_factory=list)


# ==============================================================================
# PM-FEAT-028: Editorial J-Cut / L-Cut Audio Bridge, BPM Beat-Grid Sync & Music/Foley Spotting Engine
# ==============================================================================


class AudioBridgeType(str, Enum):
    """Split-edit editorial audio bridge taxonomy across scene cuts (PM-FEAT-028)."""
    J_CUT = "j_cut"
    L_CUT = "l_cut"
    JL_OVERLAP = "jl_overlap"
    HARD_BUTT_CUT = "hard_butt_cut"

    # Lowercase aliases
    j_cut = "j_cut"
    l_cut = "l_cut"
    jl_overlap = "jl_overlap"
    hard_butt_cut = "hard_butt_cut"


class EditBridgeSpec(BaseModel):
    """Beat-locked J-Cut / L-Cut audio bridge specification between consecutive scenes (PM-FEAT-028)."""
    from_scene: int = Field(..., ge=1)
    to_scene: int = Field(..., ge=1)
    cut_tc: str
    bridge_type: AudioBridgeType = AudioBridgeType.J_CUT
    j_prelap_frames: int = Field(default=12, ge=0)
    l_overhang_frames: int = Field(default=0, ge=0)
    bridge_duration_sec: float = Field(default=0.5, ge=0.0)
    nearest_beat_index: int = Field(default=0, ge=0)
    beat_offset_frames: int = 0
    beat_locked: bool = True
    sonic_anchor_cue: str = ""
    rationale: str = ""


class SpottingCueEntry(BaseModel):
    """Frame-accurate music and foley spotting sheet cue bound to NLE stem and downbeat (PM-FEAT-028)."""
    cue_id: str
    scene_number: int = Field(..., ge=1)
    cue_category: str
    in_tc: str
    out_tc: str
    duration_frames: int = Field(..., ge=0)
    stem_target: str
    downbeat_bar: int = Field(default=1, ge=1)
    lufs_target: float = -24.0
    description: str = ""


class SpottingManifestSpec(BaseModel):
    """Master editorial J-Cut/L-Cut audio bridge, BPM beat-grid, and spotting manifest (PM-FEAT-028)."""
    fps: int = Field(default=24, ge=1)
    tempo_bpm: float = Field(default=120.0, gt=0.0)
    frames_per_beat: float = Field(default=12.0, gt=0.0)
    bar_length_beats: int = Field(default=4, ge=1)
    beat_grid_tc: List[str] = Field(default_factory=list)
    bridges: List[EditBridgeSpec] = Field(default_factory=list)
    spotting_cues: List[SpottingCueEntry] = Field(default_factory=list)
    beat_alignment_score: float = Field(default=95.0, ge=0.0, le=100.0)
    total_split_edits: int = Field(default=0, ge=0)
    recommended_nle_track_count: int = Field(default=6, ge=1)


class NanoBananaReference(BaseModel):
    """Single reference image specification honoring the 3-image ceiling and 'One Job' contract."""
    asset_id: str = Field(..., description="e.g. <image_1>, <image_2>, <image_3>")
    job_description: str = Field(..., description="The EXACT single duty this reference performs")
    exclusion_clause: str = Field(..., description="Explicitly forbidden visual traits to ignore from this reference")
    generation_prompt: str = Field(..., description="Prompt used to generate this reference with gemini-3-pro-image")
    local_path: Optional[str] = Field(default=None, description="Local file path or URL to generated image")
    svg_markup: Optional[str] = Field(default=None, description="SVG visual representation")


class SceneKeyframeSpec(BaseModel):
    """Anchor 3: Scene Keyframe / Boundary Plate (SCENE_KEYFRAME)."""
    scene_index: int
    scene_title: str
    timestamp_range: str
    craft_camera: Optional[CraftCameraSpec] = None
    initial_blocking: str = Field(..., description="Camera framing, actor posture, depth at second 0.0")
    generation_prompt: Optional[str] = None
    image_path: Optional[str] = None
    svg_markup: Optional[str] = None



# ==============================================================================
# PM-FEAT-029: Spatial Video & Stereoscopic 3D Pipeline
# ==============================================================================

class StereoscopicRigType(str, Enum):
    PARALLEL = "parallel"
    TOED_IN = "toed_in"
    BEAM_SPLITTER = "beam_splitter"
    
    # Aliases
    parallel = "parallel"
    toed_in = "toed_in"
    beam_splitter = "beam_splitter"

class SpatialVideoFormat(str, Enum):
    MV_HEVC = "mv_hevc"
    SIDE_BY_SIDE = "side_by_side"
    OVER_UNDER = "over_under"
    
    # Aliases
    mv_hevc = "mv_hevc"
    side_by_side = "side_by_side"
    over_under = "over_under"

class S3DCameraSpec(BaseModel):
    rig_type: StereoscopicRigType = StereoscopicRigType.PARALLEL
    interaxial_distance_mm: float = Field(default=65.0, gt=0.0)
    convergence_plane_m: float = Field(default=2.5, gt=0.0)
    focal_length_mm: float = Field(default=35.0, gt=0.0)
    sensor_width_mm: float = Field(default=36.0, gt=0.0)
    positive_parallax_pct: float = Field(default=0.0)
    negative_parallax_pct: float = Field(default=0.0)
    z_space_budget_pct: float = Field(default=0.0)
    comfort_compliant: bool = True

class SceneStereoscopicSpec(BaseModel):
    scene_number: int = Field(..., ge=1)
    camera_spec: S3DCameraSpec
    subject_distance_m: float = Field(default=2.5, gt=0.0)
    max_positive_parallax_pct: float = Field(default=0.0)
    max_negative_parallax_pct: float = Field(default=0.0)
    convergence_pull_target_m: Optional[float] = None
    comfort_zone_passed: bool = True
    mv_hevc_profile: str = "Main10"
    stereographer_notes: str = ""

class MasterSpatialVideoSpec(BaseModel):
    target_platform: str = "Apple Vision Pro"
    spatial_format: SpatialVideoFormat = SpatialVideoFormat.MV_HEVC
    field_of_view_deg: float = Field(default=100.0, gt=0.0)
    baseline_interaxial_mm: float = Field(default=65.0, gt=0.0)
    max_parallax_budget_pct: float = Field(default=3.0)
    mv_hevc_codec_tag: str = "hvc1"
    horizontal_fov_rad: float = Field(default=1.745, gt=0.0)
    disparity_adjustment_metric: float = 0.0
    comfort_audit_passed: bool = True
    scene_specs: List[SceneStereoscopicSpec] = Field(default_factory=list)

# ==============================================================================
# PM-FEAT-030: Accessibility & Audio Description (CVAA/WCAG) Compliance
# ==============================================================================

class AdTargetAudience(str, Enum):
    STANDARD = "standard"
    EXTENDED_CVAA = "extended_cvaa"
    
    # Aliases
    standard = "standard"
    extended_cvaa = "extended_cvaa"

class AudioDescriptionCueSpec(BaseModel):
    cue_id: str
    scene_number: int = Field(..., ge=1)
    start_time_sec: float = Field(..., ge=0.0)
    end_time_sec: float = Field(..., ge=0.0)
    descriptive_prose: str
    word_count: int = Field(default=0, ge=0)
    wps: float = Field(default=0.0, ge=0.0)
    overlaps_dialogue: bool = False
    wcag_contrast_minimum: float = 4.5
    contrast_ratio_measured: float = 0.0
    cvaa_compliant: bool = True

class SceneAccessibilityProfileSpec(BaseModel):
    scene_number: int = Field(..., ge=1)
    target_audience: AdTargetAudience = AdTargetAudience.EXTENDED_CVAA
    dialogue_collision_detected: bool = False
    available_gap_sec: float = 0.0
    ad_cues: List[AudioDescriptionCueSpec] = Field(default_factory=list)
    wcag_aa_passed: bool = True
    cvaa_compliant: bool = True

class MasterAccessibilitySpec(BaseModel):
    standard: str = "CVAA & WCAG 2.2 AA"
    target_audience: AdTargetAudience = AdTargetAudience.EXTENDED_CVAA
    ad_track_language: str = "en-US"
    total_ad_cues: int = Field(default=0, ge=0)
    collision_count: int = Field(default=0, ge=0)
    min_wcag_contrast_ratio: float = 0.0
    all_scenes_cvaa_compliant: bool = True
    scene_profiles: List[SceneAccessibilityProfileSpec] = Field(default_factory=list)


# ==============================================================================
# PM-FEAT-031: Wardrobe, Prop & Art Dressing Continuity Engine
# ==============================================================================

PropActionStateEnum = Literal[
    "intact",
    "in_hand_left",
    "in_hand_right",
    "activated",
    "weathered",
    "damaged",
    "stowed",
    "exited_frame",
]


class ScenePropContinuityState(BaseModel):
    """Tracks continuity state of a single hero prop within a scene."""
    prop_id: str
    prop_name: str
    action_state: PropActionStateEnum = "intact"
    hand_or_anchor: str = "center_table"
    surface_condition: str = "dry_clean"
    continuity_critical: bool = True


class SceneWardrobeStateSpec(BaseModel):
    """Tracks character wardrobe look, weathering, and accessory locks within a scene."""
    character_id: str
    look_id: str = "LOOK_A"
    garment_summary: str
    weathering_stage: str = "dry_tailored"
    accessory_lock: List[str] = Field(default_factory=list)


class ArtDressingAnchorSpec(BaseModel):
    """Tracks persistent set dressing and material anchor across cuts."""
    anchor_id: str
    zone_label: str
    hero_material_finish: str
    must_persist_across_cuts: bool = True


class SceneArtContinuitySpec(BaseModel):
    """Scene-level Wardrobe, Prop & Art Dressing continuity contract (PM-FEAT-031)."""
    scene_index: int
    wardrobe_states: List[SceneWardrobeStateSpec] = Field(default_factory=list)
    prop_states: List[ScenePropContinuityState] = Field(default_factory=list)
    dressing_anchors: List[ArtDressingAnchorSpec] = Field(default_factory=list)
    assigned_reference_slots: List[str] = Field(default_factory=list)
    slot_contention_detected: bool = False
    continuity_delta_note: str = ""
    art_prompt_token: str = ""


class MasterWardrobePropBible(BaseModel):
    """Master Wardrobe, Prop & Art Department Pull-List Bible (PM-FEAT-031)."""
    bible_id: str
    archetype: str
    total_looks: int = 1
    total_hero_props: int = 0
    continuity_breaks_detected: int = 0
    slot_contention_scenes: List[int] = Field(default_factory=list)
    wardrobe_looks_summary: List[SceneWardrobeStateSpec] = Field(default_factory=list)
    hero_prop_registry: List[ScenePropContinuityState] = Field(default_factory=list)
    scene_art_specs: List[SceneArtContinuitySpec] = Field(default_factory=list)
    pull_list_ready: bool = True


# ==============================================================================
# PM-FEAT-032: AI Compute, Take-Budget & Render Economics Estimator
# ==============================================================================

class ModelTierRateSpec(BaseModel):
    """2026 Model Matrix unit pricing rate card."""
    model_config = ConfigDict(protected_namespaces=())

    model_id: str
    role_label: str
    input_per_1m_usd: float
    output_per_1m_usd: float
    unit_render_usd: float = 0.0


class TakeVariantRecord(BaseModel):
    """Single deterministic seed / prompt take variant record."""
    take_id: str
    seed: int
    prompt_sha256_prefix: str
    audit_score: int = 95
    estimated_cost_usd: float = 0.0
    selected: bool = False
    director_note: str = ""


class SceneComputeEstimateSpec(BaseModel):
    """Per-scene AI compute, plate render, and take-budget estimate (PM-FEAT-032)."""
    scene_index: int
    duration_seconds: int = 8
    prompt_mode: Literal["mode_a_4step", "mode_b_6step"] = "mode_a_4step"
    planned_takes: int = 2
    plate_renders: int = 1
    reasoning_tokens_est: int = 3500
    estimated_scene_usd: float = 0.0
    takes: List[TakeVariantRecord] = Field(default_factory=list)
    render_profile_token: str = ""


class RenderBudgetGuardrailSpec(BaseModel):
    """Budget guardrail and live-render abort policy (PM-FEAT-032)."""
    max_render_budget_usd: float = 50.0
    estimated_total_usd: float = 0.0
    utilization_pct: float = 0.0
    within_budget: bool = True
    hard_abort_on_live_exceed: bool = True
    simulation_savings_vs_aicp_pct: float = 0.0


class MasterRenderEconomicsManifest(BaseModel):
    """Master AI Compute, Take-Budget & Render Economics Manifest (PM-FEAT-032)."""
    model_config = ConfigDict(protected_namespaces=())

    manifest_id: str
    archetype: str
    model_rates: List[ModelTierRateSpec] = Field(default_factory=list)
    scene_estimates: List[SceneComputeEstimateSpec] = Field(default_factory=list)
    guardrail: RenderBudgetGuardrailSpec
    total_planned_takes: int = 0
    total_video_seconds_planned: int = 0
    dry_run_billable_usd: float = 0.0


# ==============================================================================
# PM-FEAT-033: Motion Graphics, Kinetic Typography & Brand End-Card Specifier
# ==============================================================================


class GraphicLayerRoleEnum(str, Enum):
    """Semantic role of an on-screen motion-graphic or typographic super cue (PM-FEAT-033)."""
    KINETIC_HEADLINE = "kinetic_headline"
    PRODUCT_CALLOUT = "product_callout"
    LEGAL_DISCLAIMER = "legal_disclaimer"
    CTA_ENDCARD = "cta_endcard"
    LOWER_THIRD = "lower_third"
    CHAPTER_CARD = "chapter_card"


class CompositeStrategyEnum(str, Enum):
    """Compositing pipeline strategy for on-screen graphic supers (PM-FEAT-033)."""
    POST_COMP_CLEANPLATE = "post_comp_cleanplate"
    NATIVE_MACRO_DIEGETIC = "native_macro_diegetic"
    HYBRID_ALPHA_MATTE = "hybrid_alpha_matte"


class TypographyPlacementSpec(BaseModel):
    """Safe-zone normalized placement and WCAG contrast styling for a graphic cue (PM-FEAT-033)."""
    anchor_zone: str
    normalized_x: float = Field(..., ge=0.0, le=1.0)
    normalized_y: float = Field(..., ge=0.0, le=1.0)
    max_width_pct: float
    font_family: str
    font_weight: int = 600
    min_font_px_1080p: int
    fill_hex: str = "#F8FAFC"
    backdrop_scrim_opacity: float = 0.35
    wcag_contrast_ratio: float = 7.0


class GraphicSuperCueSpec(BaseModel):
    """Single frame-accurate on-screen graphic super cue specification (PM-FEAT-033)."""
    cue_id: str
    scene_index: int
    role: GraphicLayerRoleEnum
    copy_text: str
    word_count: int
    display_duration_sec: float
    effective_wpm: float
    in_smpte: str
    out_smpte: str
    composite_strategy: CompositeStrategyEnum
    animation_preset: str
    placement: TypographyPlacementSpec
    reframe_cleared_ratios: List[str]
    legibility_audit_passed: bool = True


class BrandEndcardSpec(BaseModel):
    """Tail-scene brand end-card lockup and audio sting sync specification (PM-FEAT-033)."""
    duration_sec: float
    logo_lockup_position: str
    cta_headline: str
    cta_subcopy: str
    url_or_qr_label: str
    audio_sting_sync_smpte: str
    background_plate_hex: str = "#090D16"
    reserved_tail_scene_index: int


class SceneMotionGraphicsSpec(BaseModel):
    """Per-scene motion graphics, negative-space cleanplate, and legibility contract (PM-FEAT-033)."""
    scene_index: int
    cues: List[GraphicSuperCueSpec] = Field(default_factory=list)
    cleanplate_negative_space_pct: float = 32.0
    cleanplate_zone: str = "upper_left_third"
    gfx_prompt_token: str = ""
    legibility_score: float = 100.0


class MasterMotionGraphicsManifest(BaseModel):
    """Master Motion Graphics, Kinetic Typography & Brand End-Card Manifest (PM-FEAT-033)."""
    project_title: str
    domain_archetype: str
    primary_typeface: str
    secondary_typeface: str
    endcard: BrandEndcardSpec
    scene_graphics: List[SceneMotionGraphicsSpec] = Field(default_factory=list)
    total_cues_count: int = 0
    max_wpm_detected: float = 0.0
    all_safe_zones_cleared: bool = True
    legal_supers_compliant: bool = True


# ==============================================================================
# PM-FEAT-034: OpenTimelineIO (OTIO) Multi-Track Assembly & Cross-Department Coherence
# ==============================================================================


class CoherenceDomainPairEnum(str, Enum):
    """Cross-department specification pairs evaluated for shoot-day coherence (PM-FEAT-034)."""
    OPTICS_VS_DOF = "optics_vs_dof"
    LIGHTING_KELVIN_VS_BLOCKING = "lighting_kelvin_vs_blocking"
    AUDIO_STEMS_VS_SPOTTING = "audio_stems_vs_spotting"
    REFRAME_VS_GRAPHICS_BLOCKING = "reframe_vs_graphics_blocking"
    MODE_B_VS_RUNTIME_ECONOMICS = "mode_b_vs_runtime_economics"
    AICP_POST_VS_RENDER_COMPUTE = "aicp_post_vs_render_compute"
    C2PA_VS_CAST_SAFETY = "c2pa_vs_cast_safety"
    VFX_TURNOVER_VS_EDITORIAL_AICP = "vfx_turnover_vs_editorial_aicp"
    INSURANCE_WRAP_VS_RISK_BUDGET = "insurance_wrap_vs_risk_budget"
    EDITORIAL_CONFORM_VS_VFX_QC_TIMECODE = "editorial_conform_vs_vfx_qc_timecode"
    BRAND_GUARDRAIL_VS_REVIEW_PATCH_SYNC = "brand_guardrail_vs_review_patch_sync"
    DCO_MATRIX_VS_RENDER_RIGHTS = "dco_matrix_vs_render_rights"
    AUDIO_TURNOVER_VS_EDITORIAL_CONFORM = "audio_turnover_vs_editorial_conform"
    EQUIPMENT_RENTAL_VS_BUDGET_COI = "equipment_rental_vs_budget_coi"
    CASTING_HMU_VS_DCO_TURNAROUND = "casting_hmu_vs_dco_turnaround"
    TEMPORAL_IDENTITY_VS_RENDER_ECONOMICS = "temporal_identity_vs_render_economics"
    CREW_PAYROLL_VS_AICP_SAFETY = "crew_payroll_vs_aicp_safety"
    PACKSHOT_VS_BRAND_USD_REFRAME = "packshot_vs_brand_usd_reframe"
    FINANCE_ENCUMBRANCE_VS_AICP_LOCATION = "finance_encumbrance_vs_aicp_location"
    KINETIC_VS_STUNT_RIGGING = "kinetic_vs_stunt_rigging"
    VOLUMETRIC_VS_VFX_MATCHMOVE = "volumetric_vs_vfx_matchmove"


    STUNT_SFX_VS_SAFETY_COI = "stunt_sfx_vs_safety_coi"
    ATTENTION_SALIENCY_VS_PACKSHOT_REFRAME = "attention_saliency_vs_packshot_reframe"
    STORYBOARD_LAYERS_VS_VFX_PACKSHOT = "storyboard_layers_vs_vfx_packshot"
    POST_CPM_VS_FINISHING_AIRDATE = "post_cpm_vs_finishing_airdate"
    UNDERWATER_VS_SAFETY_DIVE_LOGISTICS = "underwater_vs_safety_dive_logistics"
    METEOROLOGY_VS_LOCATION_SCOUT_SOLAR = "meteorology_vs_location_scout_solar"
    RF_SPECTRUM_VS_COMMS_GENLOCK = "rf_spectrum_vs_comms_genlock"
    MOCAP_VOLUME_VS_DIGITAL_DOUBLE = "mocap_volume_vs_digital_double"
    HIGH_SPEED_VS_LIGHTING_OFFLOAD = "high_speed_vs_lighting_offload"
    VIDEO_VILLAGE_VS_GENLOCK_HDR = "video_village_vs_genlock_hdr"
    GRIP_CRANE_VS_METEO_STAGE_LOAD = "grip_crane_vs_meteo_stage_load"
    SET_CONSTRUCTION_VS_POWER_HVAC_SAFETY = "set_construction_vs_power_hvac_safety"
    PRODUCTION_SOUND_VS_ACOUSTICS_HVAC_RF = "production_sound_vs_acoustics_hvac_rf"
    CONTENT_SECURITY_VS_TPN_CREW_VIDEO_C2PA = "content_security_vs_tpn_crew_video_c2pa"
    SET_MEDIC_VS_METEO_STAGE_CREW_EMS = "set_medic_vs_meteo_stage_crew_ems"
    OCIO_ACES_VS_LIGHTING_VFX_HDR_VILLAGE = "ocio_aces_vs_lighting_vfx_hdr_village"
    TRANSPORT_FLEET_VS_LOCATION_CREW_CARBON = "transport_fleet_vs_location_crew_carbon"
    CAMERA_EXPOSURE_VS_LIGHTING_DOF_OCIO_HDR = "camera_exposure_vs_lighting_dof_ocio_hdr"


class CoherenceCheckStatusEnum(str, Enum):
    """Outcome status for a cross-department coherence check (PM-FEAT-034)."""
    PASS = "pass"
    WARN = "warn"
    CONFLICT = "conflict"


class CrossDeptCoherenceCheck(BaseModel):
    """Single cross-department coherence verification result and remediation plan (PM-FEAT-034)."""
    check_id: str
    pair: CoherenceDomainPairEnum
    status: CoherenceCheckStatusEnum
    source_spec: str
    target_spec: str
    delta_summary: str
    measured_value: str
    expected_bound: str
    auto_reconcilable: bool = True
    remediation_action: str = ""


class OtioTrackSummarySpec(BaseModel):
    """Summary telemetry for a single OpenTimelineIO track (PM-FEAT-034)."""
    track_name: str
    kind: Literal["Video", "Audio"]
    clip_count: int
    marker_count: int
    total_frames_24fps: int


class MasterOtioCoherenceManifest(BaseModel):
    """Master OpenTimelineIO Multi-Track & Cross-Department Coherence Manifest (PM-FEAT-034)."""
    schema_version: str = "OTIO_0.16_COMPAT"
    project_title: str
    domain_archetype: str
    fps: float = 24.0
    total_frames: int
    tracks: List[OtioTrackSummarySpec] = Field(default_factory=list)
    coherence_checks: List[CrossDeptCoherenceCheck] = Field(default_factory=list)
    coherence_score: float = 100.0
    conflicts_count: int = 0
    warnings_count: int = 0
    otio_sha256: str = ""
    shoot_day_ready: bool = True
    coherence_token: str = ""


# ==============================================================================
# PM-FEAT-035: Live-Render Job Orchestrator, Multi-Take Visual QA & Mode B Frame-Anchor Continuity
# ==============================================================================


class RenderJobStatusEnum(str, Enum):
    """Lifecycle status for a scene live-render or simulated render job (PM-FEAT-035)."""
    QUEUED = "queued"
    SUBMITTED = "submitted"
    POLLING = "polling"
    COMPLETED = "completed"
    QA_PASSED = "qa_passed"
    QA_FLAGGED = "qa_flagged"
    FAILED_RETRY = "failed_retry"


class TakeQaScorecardSpec(BaseModel):
    """Multi-take visual/audio QA scorecard for selecting the hero render take (PM-FEAT-035)."""
    scene_index: int
    take_id: str
    seed: int
    prompt_sha256_prefix: str = ""
    temporal_stability_score: float = Field(default=94.0, ge=0.0, le=100.0)
    prompt_adherence_score: float = Field(default=95.0, ge=0.0, le=100.0)
    audio_sync_rms_db: float = -18.0
    reference_drift_score: float = Field(default=95.0, ge=0.0, le=100.0)
    composite_qa_score: float = Field(default=94.5, ge=0.0, le=100.0)
    promoted_hero: bool = False
    retry_recommended: bool = False


class FrameAnchorHandoffSpec(BaseModel):
    """Mode B frame-anchor continuity handoff between consecutive scene jobs (PM-FEAT-035)."""
    from_scene_index: int
    to_scene_index: int
    end_frame_asset_id: str
    end_frame_sha256: str = ""
    previous_interaction_id: str = ""
    luminance_delta_pct: float = 0.0
    continuity_locked: bool = True


class SceneRenderJobSpec(BaseModel):
    """Per-scene render job orchestration, multi-take QA, and retry state (PM-FEAT-035)."""
    model_config = ConfigDict(protected_namespaces=())

    job_id: str
    scene_index: int
    status: RenderJobStatusEnum = RenderJobStatusEnum.QA_PASSED
    model_id: str = "gemini-omni-1.1-flash-preview"
    selected_take_id: str
    seed: int
    interaction_id: str = ""
    previous_interaction_id: Optional[str] = None
    output_media_path: str = ""
    end_frame_path: str = ""
    qa_scorecard: TakeQaScorecardSpec
    take_scorecards: List[TakeQaScorecardSpec] = Field(default_factory=list)
    retry_count: int = 0
    max_retries: int = 2

    @field_validator("model_id")
    @classmethod
    def validate_2026_model_id(cls, value: str) -> str:
        from omni_director.config import validate_model_identifier

        if not value or not value.strip():
            raise ValueError("SceneRenderJobSpec.model_id must not be empty.")
        validate_model_identifier(value, "SceneRenderJobSpec.model_id")
        return value


class MasterRenderJobManifest(BaseModel):
    """Master Live-Render Job Orchestrator & Multi-Take Visual QA Manifest (PM-FEAT-035)."""
    manifest_id: str
    project_title: str
    domain_archetype: str = "general"
    storytelling_mode: str = "Mode A"
    jobs: List[SceneRenderJobSpec] = Field(default_factory=list)
    frame_anchor_handoffs: List[FrameAnchorHandoffSpec] = Field(default_factory=list)
    overall_qa_score: float = 95.0
    promoted_takes_count: int = 0
    assembly_ready: bool = True
    render_job_token: str = ""


# ==============================================================================
# PM-FEAT-036: Executive Director's Treatment, Print-Ready Pitch Lookbook & Bible Revision Diff
# ==============================================================================


class TreatmentSlideTypeEnum(str, Enum):
    """Canonical slide roles in the Executive Director's Treatment lookbook (PM-FEAT-036)."""
    COVER_LOGLINE = "cover_logline"
    CREATIVE_VISION_REGIME = "creative_vision_regime"
    COLOR_SCRIPT_PALETTE = "color_script_palette"
    CAST_WARDROBE_POLARITY = "cast_wardrobe_polarity"
    ENVIRONMENT_PLATES = "environment_plates"
    SCENE_BEAT_SPREAD = "scene_beat_spread"
    SONIC_BGM_ARC = "sonic_bgm_arc"
    BUDGET_ROI_SUMMARY = "budget_roi_summary"
    DELIVERABLES_SIGNOFF = "deliverables_signoff"


class TreatmentBoardSlideSpec(BaseModel):
    """Single presentation board slide in the Director's Pitch Treatment (PM-FEAT-036)."""
    slide_index: int
    slide_type: TreatmentSlideTypeEnum
    scene_index: Optional[int] = None
    headline: str
    subhead: str = ""
    narrative_copy: str = ""
    visual_plate_ref: str = ""
    color_swatches: List[str] = Field(default_factory=list)
    key_metrics: Dict[str, str] = Field(default_factory=dict)


class BibleRevisionDeltaItem(BaseModel):
    """Single field-level delta between two MasterProductionBible revisions (PM-FEAT-036)."""
    section: str
    field_path: str
    change_type: Literal["added", "removed", "modified"] = "modified"
    previous_value: str = ""
    current_value: str = ""
    impact_severity: Literal["low", "medium", "high"] = "low"
    department_owner: str = "Direction"


class BibleRevisionDiffReport(BaseModel):
    """Structured diff summary comparing baseline vs target MasterProductionBible (PM-FEAT-036)."""
    baseline_title: str
    target_title: str
    baseline_sha256: str = ""
    target_sha256: str = ""
    total_changes: int = 0
    scene_prompt_deltas_count: int = 0
    aicp_budget_delta_usd: float = 0.0
    render_compute_delta_usd: float = 0.0
    council_score_delta: Optional[float] = None
    deltas: List[BibleRevisionDeltaItem] = Field(default_factory=list)


class MasterPitchTreatmentSpec(BaseModel):
    """Master Executive Director's Treatment & Print-Ready Pitch Lookbook (PM-FEAT-036)."""
    treatment_id: str
    project_title: str
    client_brand_label: str = "Brand Partner"
    domain_archetype: str = "general"
    executive_director_statement: str = ""
    target_audience_hook: str = ""
    slides: List[TreatmentBoardSlideSpec] = Field(default_factory=list)
    color_script_strip: List[str] = Field(default_factory=list)
    revision_diff: Optional[BibleRevisionDiffReport] = None
    treatment_token: str = ""


# ==============================================================================
# PM-FEAT-037: SMPTE IMF (ST 2067) Supplemental Packaging & DCI Theatrical DCP Mastering
# ==============================================================================


class ImfApplicationProfileEnum(str, Enum):
    """SMPTE IMF Application Profiles & DCI Theatrical DCP Standards (PM-FEAT-037)."""
    APP_2_EXTENDED = "ST_2067_21_App2E"
    APP_2_PRO_RES = "ST_2067_50_ProRes"
    APP_2 = "ST_2067_20_App2"
    DCI_DCP_SMPTE = "ST_429_DCI_SMPTE"


class ImfAssetTrackSpec(BaseModel):
    """Single MXF/IMSC1 essence track asset inside an IMF ASSETMAP/PKL (PM-FEAT-037)."""
    asset_uuid: str
    track_role: str
    locale_code: str = "en-US"
    codec_profile: str = "JPEG2000_App2E_12bit"
    edit_rate: str = "24/1"
    duration_frames: int = 240
    sha256_digest: str
    is_supplemental: bool = False


class ImfCompositionPlaylistSpec(BaseModel):
    """SMPTE ST 2067-3 Composition Playlist (CPL) linking deduplicated OV & supplemental tracks (PM-FEAT-037)."""
    cpl_uuid: str
    content_title_text: str
    version_tag: str
    application_profile: ImfApplicationProfileEnum = ImfApplicationProfileEnum.APP_2_EXTENDED
    segment_count: int = 1
    total_frames: int = 240
    linked_asset_uuids: List[str] = Field(default_factory=list)
    source_cutdown_label: Optional[str] = None


class DciTheatricalDcpSpec(BaseModel):
    """SMPTE ST 429 Digital Cinema Package (DCP) mastering specification (PM-FEAT-037)."""
    container_standard: str = "SMPTE ST 429-2"
    resolution_class: str = "2K_SCOPE_2048x858"
    color_encoding: str = "CIE_XYZ_12BIT_D65"
    jpeg2000_max_bitrate_mbps: float = 250.0
    audio_config: str = "ATMOS_IAB"
    kdm_encryption_required: bool = False
    reel_count: int = 1


class MasterImfDcpManifest(BaseModel):
    """Master SMPTE IMF Supplemental Package & DCI Theatrical DCP Manifest (PM-FEAT-037)."""
    package_id: str
    assetmap_uuid: str
    pkl_uuid: str
    application_profile: ImfApplicationProfileEnum = ImfApplicationProfileEnum.APP_2_EXTENDED
    assets: List[ImfAssetTrackSpec] = Field(default_factory=list)
    cpls: List[ImfCompositionPlaylistSpec] = Field(default_factory=list)
    dcp_spec: DciTheatricalDcpSpec
    deduplicated_picture_reuse_pct: float = 0.0


# ==============================================================================
# PM-FEAT-038: Voice Casting, Viseme Lip-Sync Timing & Automated Stem Sidechain Ducking
# ==============================================================================


class VocalRegisterEnum(str, Enum):
    """Vocal casting register taxonomy for talent & synthetic VO profiles (PM-FEAT-038)."""
    BARITONE = "BARITONE"
    TENOR = "TENOR"
    ALTO = "ALTO"
    MEZZO_SOPRANO = "MEZZO_SOPRANO"
    BASS = "BASS"
    WHISPER_ASMR = "WHISPER_ASMR"
    SYNTHETIC_NEURAL = "SYNTHETIC_NEURAL"


class VisemeClassEnum(str, Enum):
    """Preston Blair 13-class viseme lip-sync taxonomy (PM-FEAT-038)."""
    SIL = "SIL"
    PP = "PP"
    FF = "FF"
    TH = "TH"
    DD = "DD"
    KK = "KK"
    CH = "CH"
    SS = "SS"
    NN = "NN"
    RR = "RR"
    AA = "AA"
    EE = "EE"
    OO = "OO"


class VoiceCastingProfile(BaseModel):
    """Voice casting, mic perspective, and vocal register profile for a character or VO talent (PM-FEAT-038)."""
    character_id: str
    character_name: str
    vocal_register: VocalRegisterEnum = VocalRegisterEnum.ALTO
    timbre_descriptors: str
    mic_perspective: str = "vo_booth_neumann_u87"
    target_wpm: float = 125.0
    pitch_hz_range: str = "110-190 Hz"
    delivery_notes: str = ""


class VisemeLipSyncCue(BaseModel):
    """Timed spoken dialogue or VO cue with WPS telemetry and dominant Preston Blair visemes (PM-FEAT-038)."""
    scene_index: int
    speaker_id: str
    line_text: str
    start_sec: float
    end_sec: float
    word_count: int
    wps: float
    dominant_visemes: List[VisemeClassEnum] = Field(default_factory=list)
    lip_sync_required_on_camera: bool = False


class SidechainDuckingKeyframe(BaseModel):
    """Sample-accurate stem sidechain attenuation keyframe triggered by dialogue or AD (PM-FEAT-038)."""
    time_sec: float
    trigger_stem: str
    target_stem: str
    attenuation_db: float = Field(default=-8.0, ge=-24.0, le=0.0)
    attack_ms: int = 40
    release_ms: int = 300
    scene_index: int = 1


class SceneVoiceDuckingSpec(BaseModel):
    """Per-scene voice casting, viseme lip-sync, and stem sidechain ducking automation (PM-FEAT-038)."""
    scene_index: int
    active_speakers: List[str] = Field(default_factory=list)
    viseme_cues: List[VisemeLipSyncCue] = Field(default_factory=list)
    ducking_keyframes: List[SidechainDuckingKeyframe] = Field(default_factory=list)
    dialogue_to_bgm_snr_db: float = 9.0


class MasterVoiceDuckingManifest(BaseModel):
    """Master Voice Casting, Viseme Lip-Sync & Automated Stem Sidechain Ducking Manifest (PM-FEAT-038)."""
    casting_roster: List[VoiceCastingProfile] = Field(default_factory=list)
    scene_profiles: List[SceneVoiceDuckingSpec] = Field(default_factory=list)
    default_music_duck_db: float = -8.0
    default_ambience_duck_db: float = -4.5
    dialogue_clarity_snr_min_db: float = 6.0
    lip_sync_pass_rate_pct: float = 100.0


# ==============================================================================
# PM-FEAT-039: Digital Colorimetry Scopes, Waveform/Vectorscope & Shot-Match Continuity
# ==============================================================================


class ScopeSignalStandardEnum(str, Enum):
    """Broadcast & cinema digital colorimetry signal standards (PM-FEAT-039)."""
    REC709_24 = "rec709_24"
    P3_D65 = "p3_d65"
    BT2020_PQ = "bt2020_pq"


class ShotMatchStatusEnum(str, Enum):
    """Inter-scene adjacent-cut colorimetry match verdict (PM-FEAT-039)."""
    MATCHED = "matched"
    TRIM_RECOMMENDED = "trim_recommended"
    OUT_OF_GAMUT = "out_of_gamut"


class SceneScopeTelemetrySpec(BaseModel):
    """Per-scene IRE waveform, RGB balance, vectorscope polar telemetry, and dominant color (PM-FEAT-039)."""
    scene_index: int
    signal_standard: ScopeSignalStandardEnum = ScopeSignalStandardEnum.REC709_24
    luma_min_ire: float = 5.0
    luma_avg_ire: float = 48.0
    luma_peak_ire: float = 92.0
    rgb_balance_pct: Tuple[float, float, float] = (33.3, 33.4, 33.3)
    gamut_utilization_pct: float = 78.0
    waveform_bins: List[float] = Field(default_factory=lambda: [6.25] * 16)
    vectorscope_points: List[Tuple[float, float, str]] = Field(default_factory=list)
    dominant_hex: str = "#808080"


class AdjacentCutColorMatchSpec(BaseModel):
    """Adjacent-cut perceptual CIEDE2000 delta, exposure delta, and CDL trim offset (PM-FEAT-039)."""
    from_scene_index: int
    to_scene_index: int
    delta_e_2000: float = 0.0
    exposure_delta_stops: float = 0.0
    kelvin_delta_k: float = 0.0
    recommended_cdl_offset: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    match_status: ShotMatchStatusEnum = ShotMatchStatusEnum.MATCHED
    notes: str = ""


class MasterColorScopesManifest(BaseModel):
    """Master Digital Colorimetry Scopes & Inter-Scene Shot-Match Continuity Manifest (PM-FEAT-039)."""
    manifest_id: str
    signal_standard: ScopeSignalStandardEnum = ScopeSignalStandardEnum.REC709_24
    max_delta_e_ceiling: float = 3.0
    max_exposure_jump_stops: float = 0.75
    mean_delta_e_2000: float = 0.0
    all_cuts_matched: bool = True
    scene_scopes: List[SceneScopeTelemetrySpec] = Field(default_factory=list)
    cut_matches: List[AdjacentCutColorMatchSpec] = Field(default_factory=list)
    scopes_token: str = ""


# ==============================================================================
# PM-FEAT-040: RFC 8493 BagIt Archive Vault & Agency Delivery Packaging
# ==============================================================================


class ArchiveRetentionTierEnum(str, Enum):
    """Archival retention SLA tiers for agency & studio delivery packages (PM-FEAT-040)."""
    AGENCY_90_DAY = "agency_90_day"
    CAMPAIGN_2_YEAR = "campaign_2_year"
    STUDIO_LTO_PERPETUAL = "studio_lto_perpetual"


class VaultDepartmentEnum(str, Enum):
    """Deterministic production department folder hierarchy inside BagIt data/ payload (PM-FEAT-040)."""
    EDITORIAL_TIMELINES = "01_Editorial_Timelines"
    CAMERA_OPTICS_VP = "02_Camera_Optics_VP"
    COLOR_VFX_HDR = "03_Color_VFX_HDR"
    AUDIO_VOICE_MUSIC = "04_Audio_Voice_Music"
    LEGAL_SAFETY_QC = "05_Legal_Safety_QC"
    MASTERING_IMF_PITCH = "06_Mastering_IMF_Pitch"


class ArchiveVaultEntrySpec(BaseModel):
    """Single checksummed production artifact entry inside the RFC 8493 BagIt archive vault (PM-FEAT-040)."""
    filename: str
    vault_department: VaultDepartmentEnum
    sha256_digest: str
    size_bytes: int = 0
    present_on_disk: bool = False
    mime_type: str = "application/octet-stream"


class DepartmentVaultSummarySpec(BaseModel):
    """Per-department artifact count and byte footprint roll-up inside the archive vault (PM-FEAT-040)."""
    department: VaultDepartmentEnum
    folder_name: str
    artifact_count: int = 0
    verified_count: int = 0
    total_bytes: int = 0


class MasterArchiveVaultManifest(BaseModel):
    """Master RFC 8493 BagIt Archive Vault & Agency Delivery Packaging Manifest (PM-FEAT-040)."""
    bag_id: str
    bagit_version: str = "1.0"
    payload_oxum: str
    retention_tier: ArchiveRetentionTierEnum = ArchiveRetentionTierEnum.STUDIO_LTO_PERPETUAL
    total_artifacts: int = 0
    verified_artifacts: int = 0
    missing_artifacts: int = 0
    total_payload_bytes: int = 0
    estimated_media_footprint_gb: float = 0.0
    rights_expiry_iso: str = ""
    vault_summaries: List[DepartmentVaultSummarySpec] = Field(default_factory=list)
    entries: List[ArchiveVaultEntrySpec] = Field(default_factory=list)
    archive_ready: bool = True
    archive_token: str = ""


# ==============================================================================
# PM-FEAT-041: Location Scout, Solar Ephemeris, Acoustic Floor & Permit Risk
# ==============================================================================


class LocationEnvironmentClassEnum(str, Enum):
    """Physical production environment classification for location scouting (PM-FEAT-041)."""
    SOUNDSTAGE_CONTROLLED = "soundstage_controlled"
    INTERIOR_PRACTICAL = "interior_practical"
    EXTERIOR_URBAN = "exterior_urban"
    EXTERIOR_NATURAL = "exterior_natural"
    LED_VOLUME_HYBRID = "led_volume_hybrid"


class SolarWindowSuitabilityEnum(str, Enum):
    """Solar elevation and color-temperature suitability rating for shoot windows (PM-FEAT-041)."""
    OPTIMAL_GOLDEN_HOUR = "optimal_golden_hour"
    OPTIMAL_BLUE_HOUR = "optimal_blue_hour"
    DAYLIGHT_DIFFUSED = "daylight_diffused"
    HARSH_OVERHEAD_FLAG = "harsh_overhead_flag"
    CONTROLLED_STAGE_ANYTIME = "controlled_stage_anytime"


class AcousticFloorStatusEnum(str, Enum):
    """On-location ambient noise floor compliance status (PM-FEAT-041)."""
    QUIET_CERTIFIED = "quiet_certified"
    BLANKET_MITIGATION_NEEDED = "blanket_mitigation_needed"
    ADR_FALLBACK_REQUIRED = "adr_fallback_required"


class PermitRiskTierEnum(str, Enum):
    """Municipal filming permit complexity and lead-time classification (PM-FEAT-041)."""
    EXEMPT_PRIVATE_STAGE = "exempt_private_stage"
    STANDARD_MUNICIPAL_5DAY = "standard_municipal_5day"
    LANE_CLOSURE_15DAY = "lane_closure_15day"
    SPECIAL_PYRO_AERIAL_21DAY = "special_pyro_aerial_21day"


class SolarShootWindowSpec(BaseModel):
    """Hourly solar ephemeris, shadow ratio, and CCT forecast window (PM-FEAT-041)."""
    hour_local: float
    solar_elevation_deg: float
    solar_azimuth_deg: float
    shadow_length_ratio: float
    estimated_cct_kelvin: int
    suitability: SolarWindowSuitabilityEnum


class SceneLocationFeasibilitySpec(BaseModel):
    """Per-scene location scout feasibility, acoustic floor, power draw, and cover set spec (PM-FEAT-041)."""
    scene_index: int
    scene_title: str
    int_ext_tag: str
    recommended_call_window: str
    target_solar_kelvin: int
    ambient_noise_dba: float
    acoustic_status: AcousticFloorStatusEnum
    estimated_power_kw: float
    recommended_breaker_amps_3ph: float
    cover_set_contingency: str


class MasterLocationScoutManifest(BaseModel):
    """Master Location Scout, Solar Ephemeris, Acoustic Floor & Permit Risk Manifest (PM-FEAT-041)."""
    location_name: str
    environment_class: LocationEnvironmentClassEnum
    latitude: float
    longitude: float
    shoot_date_iso: str
    hourly_solar_arc: List[SolarShootWindowSpec] = Field(default_factory=list)
    optimal_golden_window: str
    peak_power_kw: float
    recommended_generator_kva: float
    max_ambient_noise_dba: float
    acoustic_ceiling_dba: float
    permit_tier: PermitRiskTierEnum
    permit_lead_days: int
    basecamp_truck_stalls: int
    weather_cover_set_ready: bool = True
    scene_feasibilities: List[SceneLocationFeasibilitySpec] = Field(default_factory=list)
    location_scout_token: str = ""
    all_locations_feasible: bool = True


# ==============================================================================
# PM-FEAT-042: OpenUSD (.usda) 3D Pre-Vis Stage Graph & Spatial Collision Gate
# ==============================================================================


class UsdUpAxisEnum(str, Enum):
    """ASWF OpenUSD stage coordinate up-axis convention (PM-FEAT-042)."""
    Y = "Y"
    Z = "Z"


class SpatialClearanceStatusEnum(str, Enum):
    """3D stage spatial clearance & physical collision gate status (PM-FEAT-042)."""
    CLEAR = "clear"
    TIGHT_FOCUS_MARGIN = "tight_focus_margin"
    COLLISION_VIOLATION = "collision_violation"


class UsdPrimTransformSpec(BaseModel):
    """OpenUSD Xform/Camera/Light/Mesh prim spatial transform and bounding radius (PM-FEAT-042)."""
    prim_path: str
    prim_type: str
    translate_xyz: Tuple[float, float, float]
    rotate_xyz_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    scale_xyz: Tuple[float, float, float] = (1.0, 1.0, 1.0)
    bounding_radius_m: float = 0.5


class SpatialCollisionCheckSpec(BaseModel):
    """Pairwise 3D Euclidean clearance check between stage prims (PM-FEAT-042)."""
    check_id: str
    scene_index: int
    prim_a_path: str
    prim_b_path: str
    min_clearance_m: float
    required_clearance_m: float
    status: SpatialClearanceStatusEnum
    remediation: str = ""


class SceneUsdStageSpec(BaseModel):
    """Per-scene OpenUSD camera optics, prim counts, and spatial clearance summary (PM-FEAT-042)."""
    scene_index: int
    scene_title: str
    camera_prim_path: str
    focal_length_mm: float
    horizontal_aperture_mm: float
    f_stop: float
    focus_distance_m: float
    moco_keyframe_count: int
    light_prim_count: int
    actor_prim_count: int
    min_subject_distance_m: float
    clearance_status: SpatialClearanceStatusEnum
    usd_stage_token: str = ""


class MasterUsdStageManifest(BaseModel):
    """Master OpenUSD (.usda) 3D Pre-Vis Stage Graph & Spatial Collision Gate Manifest (PM-FEAT-042)."""
    usd_version: str = "1.0"
    up_axis: UsdUpAxisEnum = UsdUpAxisEnum.Y
    meters_per_unit: float = 1.0
    fps: float = 24.0
    total_prims_count: int = 0
    led_volume_included: bool = False
    min_stage_clearance_m: float = 0.0
    collision_violations_count: int = 0
    spatial_gate_passed: bool = True
    scene_stages: List[SceneUsdStageSpec] = Field(default_factory=list)
    prims: List[UsdPrimTransformSpec] = Field(default_factory=list)
    collision_checks: List[SpatialCollisionCheckSpec] = Field(default_factory=list)
    stage_sha256: str = ""


# ==============================================================================
# PM-FEAT-043: VFX Camera Matchmove, Lens Distortion & Rolling-Shutter Telemetry
# ==============================================================================


class LensDistortionModelEnum(str, Enum):
    """Optical lens distortion model classification (PM-FEAT-043)."""
    BROWN_CONRADY_SPHERICAL = "brown_conrady_spherical"
    ANAMORPHIC_2X_MUMPS = "anamorphic_2x_mumps"
    TELEPHOTO_PINCUSHION = "telephoto_pincushion"
    ULTRA_WIDE_BARREL = "ultra_wide_barrel"


class ShutterReadoutTypeEnum(str, Enum):
    """Camera sensor shutter readout architecture (PM-FEAT-043)."""
    GLOBAL_SHUTTER = "global_shutter"
    FAST_CMOS_3MS = "fast_cmos_3ms"
    STANDARD_CMOS_7MS = "standard_cmos_7ms"
    HIGH_SKEW_11MS = "high_skew_11ms"


class MatchmoveSolveStatusEnum(str, Enum):
    """Camera matchmove solve convergence status (PM-FEAT-043)."""
    SOLVED_SUBPIXEL = "solved_subpixel"
    MARGINAL_ROLLING_SHUTTER = "marginal_rolling_shutter"
    RECALIBRATE_LENS_GRID = "recalibrate_lens_grid"


class BrownConradyCoeffSpec(BaseModel):
    """Brown-Conrady radial/tangential lens distortion & overscan padding spec (PM-FEAT-043)."""
    k1: float
    k2: float
    k3: float
    p1: float
    p2: float
    principal_point_x_norm: float = 0.5
    principal_point_y_norm: float = 0.5
    corner_distortion_pct: float
    max_corner_warp_px: float
    overscan_pad_pct: float
    overscan_width_px: int
    overscan_height_px: int
    focus_breathing_fov_delta_pct: float = 0.0
    edge_anamorphic_squeeze: float = 1.0


class MatchmoveFiducialTrackSpec(BaseModel):
    """Tracked 3D survey witness fiducial marker telemetry (PM-FEAT-043)."""
    fiducial_id: str
    label: str
    world_pos_m: List[float]
    reprojection_error_px: float
    tracked_frames_pct: float = 100.0


class SceneMatchmoveSolveSpec(BaseModel):
    """Per-scene VFX camera matchmove, distortion grid & rolling-shutter spec (PM-FEAT-043)."""
    scene_index: int
    scene_title: str
    focal_length_mm: float
    sensor_format: str
    distortion_model: LensDistortionModelEnum
    distortion_coeffs: BrownConradyCoeffSpec
    shutter_type: ShutterReadoutTypeEnum
    sensor_readout_ms: float
    pan_angular_vel_dps: float
    rolling_shutter_skew_px: float
    nodal_offset_mm: float
    witness_fiducial_count: int
    fiducial_tracks: List[MatchmoveFiducialTrackSpec] = Field(default_factory=list)
    reprojection_rmse_px: float
    solve_status: MatchmoveSolveStatusEnum
    nuke_camera_chan_filename: str = "camera_track_solve.chan"
    stmap_uv_hash: str = ""


class MasterMatchmoveManifest(BaseModel):
    """Master VFX Camera Matchmove, Lens Distortion & Rolling-Shutter Manifest (PM-FEAT-043)."""
    project_title: str
    solve_engine_version: str = Field(default_factory=lambda: __version__)
    fps: float = 24.0
    base_resolution_px: str = "3840x2160"
    max_reprojection_rmse_px: float
    mean_overscan_pad_pct: float
    subpixel_pass_count: int
    flagged_scene_indices: List[int] = Field(default_factory=list)
    lens_grid_slate_code: str
    scene_solves: List[SceneMatchmoveSolveSpec] = Field(default_factory=list)


# ==============================================================================
# PM-FEAT-044: Prompt A/B Benchmark Harness, Attention Budget & Coherence Engine
# ==============================================================================


class PromptVariantStrategyEnum(str, Enum):
    """Prompt A/B variant synthesis strategy (PM-FEAT-044)."""
    BASELINE_CONTROL = "baseline_control"
    KINETIC_COMPRESSED = "kinetic_compressed"
    CONFLICT_RECONCILED = "conflict_reconciled"


class AttentionRiskLevelEnum(str, Enum):
    """Prompt attention budget telemetry saturation risk tier (PM-FEAT-044)."""
    OPTIMAL = "optimal"
    MODERATE_BLOAT = "moderate_bloat"
    SATURATED = "saturated"


class CrossDeptConflictSeverityEnum(str, Enum):
    """Cross-department prompt/spec conflict severity tier (PM-FEAT-044)."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class CrossDeptConflictSpec(BaseModel):
    """Detected cross-department divergence and reconciliation patch (PM-FEAT-044)."""
    conflict_id: str
    scene_index: int
    source_dept_a: str
    source_dept_b: str
    axis: str
    severity: CrossDeptConflictSeverityEnum
    observed_mismatch: str
    reconciliation_patch: str


class AttentionBudgetMetricsSpec(BaseModel):
    """Token/prose attention budget and 5-pillar CRAFT entropy metrics (PM-FEAT-044)."""
    raw_word_count: int
    clean_prose_word_count: int
    machine_token_count: int
    telemetry_overhead_pct: float
    craft_pillar_entropy: float
    attention_efficiency_score: float
    risk_level: AttentionRiskLevelEnum


class PromptVariantCandidateSpec(BaseModel):
    """Evaluated A/B prompt variant candidate scorecard (PM-FEAT-044)."""
    variant_id: str
    strategy: PromptVariantStrategyEnum
    candidate_prompt: str
    clean_prose_preview: str
    audit_score: float
    coherence_score: float
    attention_efficiency_score: float
    composite_benchmark_score: float
    delta_vs_baseline: float
    prompt_sha256_prefix: str
    recommended_winner: bool = False


class ScenePromptABSpec(BaseModel):
    """Per-scene prompt A/B benchmark winner, attention budget & conflict report (PM-FEAT-044)."""
    scene_index: int
    scene_title: str
    winning_variant_id: str
    winning_strategy: PromptVariantStrategyEnum
    baseline_score: float
    winner_score: float
    expected_lift_pts: float
    attention_budget: AttentionBudgetMetricsSpec
    conflicts: List[CrossDeptConflictSpec] = Field(default_factory=list)
    variants: List[PromptVariantCandidateSpec] = Field(default_factory=list)


class MasterPromptABManifest(BaseModel):
    """Master Prompt A/B Benchmark & Cross-Department Coherence Manifest (PM-FEAT-044)."""
    project_title: str
    benchmark_version: str = Field(default_factory=lambda: __version__)
    total_variants_evaluated: int
    mean_baseline_score: float
    mean_winner_score: float
    mean_lift_pts: float
    total_cross_dept_conflicts: int
    critical_conflicts_count: int
    mean_attention_efficiency: float
    winner_distribution: Dict[str, int] = Field(default_factory=dict)
    scene_benchmarks: List[ScenePromptABSpec] = Field(default_factory=list)


# ==============================================================================
# PM-FEAT-045: Script Supervisor Continuity Log, Camera Report & DPR Engine
# ==============================================================================


class CoverageStatusEnum(str, Enum):
    """Scene lined-script coverage status (PM-FEAT-045)."""
    COVERED_CLEAN = "covered_clean"
    PARTIAL_COVERAGE = "partial_coverage"
    PICKUP_REQUIRED = "pickup_required"
    WILD_TRACK_ONLY = "wild_track_only"


class OffloadVerificationEnum(str, Enum):
    """Camera magazine checksum & dual-RAID offload verification status (PM-FEAT-045)."""
    DUAL_RAID_VERIFIED = "dual_raid_verified"
    LTO_PENDING = "lto_pending"
    C2C_PROXY_SYNCED = "c2c_proxy_synced"
    CHECKSUM_MISMATCH = "checksum_mismatch"


class CameraTakeLogSpec(BaseModel):
    """Individual camera/sound take row for Script Supervisor Continuity & Camera Reports (PM-FEAT-045)."""
    take_id: str
    scene_index: int
    setup_letter: str = "A"
    take_number: int = 1
    camera_roll: str = "A001"
    sound_roll: str = "S001"
    proxy_filename: str = "A001_C001_proxy.mp4"
    duration_sec: float = 10.0
    is_circled_print: bool = False
    optical_filter: str = "Clear Flat"
    t_stop: str = "T2.0"
    iso: int = 800
    shutter_deg: float = 180.0
    wb_kelvin: int = 5600
    director_note: str = ""


class MediaMagazineSpec(BaseModel):
    """Digital camera magazine roll capacity, bitrate & offload telemetry (PM-FEAT-045)."""
    mag_id: str
    camera_unit: str = "A-Cam"
    capacity_gb: float = 1024.0
    used_gb: float = 0.0
    fill_pct: float = 0.0
    codec_profile: str = "ProRes 4444 XQ"
    bitrate_mbps: float = 680.0
    offload_speed_mbps: float = 1200.0
    estimated_offload_min: float = 0.0
    offload_status: OffloadVerificationEnum = OffloadVerificationEnum.DUAL_RAID_VERIFIED


class SceneScriptSupervisorSpec(BaseModel):
    """Per-scene Script Supervisor lined-coverage, circled print & continuity flag spec (PM-FEAT-045)."""
    scene_index: int
    scene_title: str
    script_eighths: int = Field(default=1, ge=1)
    page_range_label: str = "1/8"
    lined_coverage_pct: float = Field(default=100.0, ge=0.0, le=100.0)
    coverage_status: CoverageStatusEnum = CoverageStatusEnum.COVERED_CLEAN
    setups_count: int = Field(default=2, ge=1)
    circled_take_id: str = "SC01_A_T02"
    takes: List[CameraTakeLogSpec] = Field(default_factory=list)
    continuity_flags: List[str] = Field(default_factory=list)
    estimated_data_gb: float = 0.0
    supervisor_token: str = ""


class DailyProgressReportSpec(BaseModel):
    """Daily Progress Report (DPR) shoot completion, meal penalty & proxy offload totals (PM-FEAT-045)."""
    shoot_day: int = 1
    scheduled_eighths: int = 8
    completed_eighths: int = 8
    completion_pct: float = 100.0
    call_time_hhmm: str = "07:00"
    projected_wrap_hhmm: str = "18:30"
    hours_since_meal: float = 5.0
    meal_penalty_triggered: bool = False
    total_setups: int = 0
    total_rolled_gb: float = 0.0
    c2c_proxy_mb_total: float = 0.0


class MasterScriptSupervisorManifest(BaseModel):
    """Master Script Supervisor Continuity Log, Camera Report & DPR Manifest (PM-FEAT-045)."""
    project_title: str
    manifest_version: str = Field(default_factory=lambda: __version__)
    domain_archetype: str = "general"
    total_script_eighths: int = 0
    total_setups: int = 0
    circled_prints_count: int = 0
    total_camera_data_gb: float = 0.0
    mean_coverage_pct: float = 100.0
    meal_penalty_risk_count: int = 0
    magazines: List[MediaMagazineSpec] = Field(default_factory=list)
    dpr: DailyProgressReportSpec = Field(default_factory=DailyProgressReportSpec)
    scene_logs: List[SceneScriptSupervisorSpec] = Field(default_factory=list)


# ==============================================================================
# PM-FEAT-046: Foley Cue Sheet, Surface Material Acoustics & M&E Stem Delivery
# ==============================================================================


class FoleySurfaceMaterialEnum(str, Enum):
    """Physical surface material acoustics taxonomy for Foley spotting (PM-FEAT-046)."""
    WET_ASPHALT = "wet_asphalt"
    BRUSHED_TITANIUM = "brushed_titanium"
    CERAMIC_COUNTER = "ceramic_counter"
    CARBON_WEAVE = "carbon_weave"
    OAK_TIMBER = "oak_timber"
    GLASS_CRYSTAL = "glass_crystal"
    VELVET_TEXTILE = "velvet_textile"
    SKIN_CLOTH = "skin_cloth"


class FoleySyncClassEnum(str, Enum):
    """Foley transient synchronization classification (PM-FEAT-046)."""
    HARD_SYNC_IMPACT = "hard_sync_impact"
    CLOTH_MOVEMENT = "cloth_movement"
    MICRO_TEXTURE_ASMR = "micro_texture_asmr"
    PNEUMATIC_MECHANICAL = "pneumatic_mechanical"


class MeBleedStatusEnum(str, Enum):
    """International M&E stem dialogue-bleed isolation verdict (PM-FEAT-046)."""
    CLEAN_ISOLATED = "clean_isolated"
    REVERB_TAIL_RISK = "reverb_tail_risk"
    BLEED_VIOLATION = "bleed_violation"


class FoleyContactCueSpec(BaseModel):
    """Frame-accurate Foley contact cue with physical surface material & DAW track mapping (PM-FEAT-046)."""
    cue_id: str
    scene_index: int
    smpte_in: str = "00:00:00:00"
    smpte_out: str = "00:00:02:00"
    contact_frame: int = 0
    action_description: str = ""
    surface_material: FoleySurfaceMaterialEnum = FoleySurfaceMaterialEnum.OAK_TIMBER
    sync_class: FoleySyncClassEnum = FoleySyncClassEnum.HARD_SYNC_IMPACT
    transient_attack_ms: float = 2.0
    peak_level_dbfs: float = -12.0
    mic_rig: str = "Schoeps CMC641 + Neumann KM184"
    daw_track_name: str = "FOLEY_SYNC_01"


class DawTrackBusSpec(BaseModel):
    """DAW stem routing bus configuration for M&E international delivery (PM-FEAT-046)."""
    track_index: int
    track_name: str
    stem_group: str
    channel_format: str = "5.1"
    included_in_me: bool = True
    bus_trim_db: float = 0.0


class SceneMeDeliverySpec(BaseModel):
    """Per-scene Foley cue sheet & International M&E stem isolation spec (PM-FEAT-046)."""
    scene_index: int
    scene_title: str
    foley_cue_count: int = 0
    me_lufs_integrated: float = -24.0
    me_true_peak_dbtp: float = -2.0
    dialogue_bleed_floor_dbfs: float = -72.0
    me_bleed_status: MeBleedStatusEnum = MeBleedStatusEnum.CLEAN_ISOLATED
    sync_frame_tolerance_frames: int = 1
    foley_cues: List[FoleyContactCueSpec] = Field(default_factory=list)
    me_token: str = ""


class MasterFoleyMeManifest(BaseModel):
    """Master Foley Cue Sheet & International M&E Stem Delivery Manifest (PM-FEAT-046)."""
    project_title: str
    manifest_version: str = Field(default_factory=lambda: __version__)
    domain_archetype: str = "general"
    total_foley_cues: int = 0
    me_compliant_scenes: int = 0
    max_dialogue_bleed_dbfs: float = -72.0
    target_me_lufs: float = -24.0
    daw_session_format: str = "Pro Tools .ptx / BWF WAV 48kHz 24-bit"
    tracks: List[DawTrackBusSpec] = Field(default_factory=list)
    scene_specs: List[SceneMeDeliverySpec] = Field(default_factory=list)
    me_gate_passed: bool = True


# ==============================================================================
# PM-FEAT-047: Commercial Rights, Legal Disclaimer Supers & Music/Talent Clearance
# ==============================================================================


class ClaimRiskTierEnum(str, Enum):
    """Commercial claim substantiation & regulatory risk classification (PM-FEAT-047)."""
    LOW_OBSERVATIONAL = "low_observational"
    MODERATE_COMPARATIVE = "moderate_comparative"
    HIGH_REGULATED_SUBSTANTIATED = "high_regulated_substantiated"


class ClearanceApprovalStatusEnum(str, Enum):
    """Legal super & commercial clearance status (PM-FEAT-047)."""
    CLEARED = "cleared"
    PENDING_LEGAL_REVIEW = "pending_legal_review"
    BLOCKED_INSUFFICIENT_HOLD = "blocked_insufficient_hold"


class MediaUsageTerritoryEnum(str, Enum):
    """Licensed commercial distribution territory classification (PM-FEAT-047)."""
    GLOBAL_DIGITAL = "global_digital"
    NORTH_AMERICA_BROADCAST = "north_america_broadcast"
    EU_UK_CLEARCAST = "eu_uk_clearcast"
    APAC_SOCIAL_OTT = "apac_social_ott"
    CINEMA_THEATRICAL = "cinema_theatrical"


class MusicRightsTypeEnum(str, Enum):
    """Music sync & master rights acquisition category (PM-FEAT-047)."""
    ORIGINAL_COMMISSIONED_WORK_FOR_HIRE = "original_commissioned_work_for_hire"
    SYNC_AND_MASTER_LICENSED = "sync_and_master_licensed"
    ROYALTY_FREE_PRODUCTION_LIBRARY = "royalty_free_production_library"


class LegalDisclaimerSuperSpec(BaseModel):
    """Broadcast-compliant legal disclaimer super specification & readability gate (PM-FEAT-047)."""
    super_id: str
    scene_index: int
    claim_text: str
    substantiation_doc_ref: str = "SUBST-2026-001"
    risk_tier: ClaimRiskTierEnum = ClaimRiskTierEnum.LOW_OBSERVATIONAL
    word_count: int = 0
    required_min_hold_sec: float = 2.0
    allocated_hold_sec: float = 3.0
    font_height_pct_frame: float = 3.0
    rendered_px_1080p: float = 32.4
    readability_passed: bool = True
    approval_status: ClearanceApprovalStatusEnum = ClearanceApprovalStatusEnum.CLEARED

    def __getitem__(self, item: str) -> Any:
        return getattr(self, item)

    def get(self, item: str, default: Any = None) -> Any:
        return getattr(self, item, default)

    def __contains__(self, item: object) -> bool:
        return isinstance(item, str) and hasattr(self, item)


class TalentUsageRightSpec(BaseModel):
    """Talent usage, territory, buyout & C2PA likeness consent alignment record (PM-FEAT-047)."""
    talent_role: str
    union_status: str = "Non-Union / AI Composite Disclosure"
    territories: List[MediaUsageTerritoryEnum] = Field(
        default_factory=lambda: [MediaUsageTerritoryEnum.GLOBAL_DIGITAL]
    )
    term_months: int = 12
    expiry_date: str = "2027-12-31"
    buyout_fee_usd: float = 0.0
    c2pa_consent_aligned: bool = True


class MusicSyncLicenseSpec(BaseModel):
    """Music cue sync & master licensing clearance record (PM-FEAT-047)."""
    cue_id: str
    cue_title: str
    rights_type: MusicRightsTypeEnum = MusicRightsTypeEnum.ORIGINAL_COMMISSIONED_WORK_FOR_HIRE
    master_owner: str = "Omni Production Studio"
    publisher: str = "Omni Score Publishing"
    pro_society: str = "ASCAP"
    territories: List[MediaUsageTerritoryEnum] = Field(
        default_factory=lambda: [MediaUsageTerritoryEnum.GLOBAL_DIGITAL]
    )
    term_months: int = 24
    sync_fee_usd: float = 0.0
    master_fee_usd: float = 0.0
    cleared: bool = True


class SceneRightsClaimsSpec(BaseModel):
    """Per-scene commercial rights, legal disclaimer supers & music clearance spec (PM-FEAT-047)."""
    scene_index: int
    scene_title: str
    regulatory_framework: str = "FTC / Clearcast / NAD"
    disclaimers: List[LegalDisclaimerSuperSpec] = Field(default_factory=list)
    talent_rights_refs: List[str] = Field(default_factory=list)
    music_cue_id: str = "CUE_01"
    hold_time_deficit_sec: float = 0.0
    clearance_status: ClearanceApprovalStatusEnum = ClearanceApprovalStatusEnum.CLEARED
    rights_token: str = ""


class MasterRightsClaimsManifest(BaseModel):
    """Master Commercial Rights, Legal Disclaimer Supers & Music/Talent Clearance Manifest (PM-FEAT-047)."""
    project_title: str
    manifest_version: str = Field(default_factory=lambda: __version__)
    domain_archetype: str = "general"
    regulatory_body: str = "FTC / Clearcast / ASA"
    total_claims_count: int = 0
    readable_supers_count: int = 0
    blocked_scenes_count: int = 0
    total_talent_buyout_usd: float = 0.0
    total_music_licensing_usd: float = 0.0
    earliest_expiry_date: str = "2027-12-31"
    talent_rights: List[TalentUsageRightSpec] = Field(default_factory=list)
    music_licenses: List[MusicSyncLicenseSpec] = Field(default_factory=list)
    scene_clearances: List[SceneRightsClaimsSpec] = Field(default_factory=list)
    compliance_token: str = ""


# ==============================================================================
# PM-FEAT-048: Set Power Load, DMX512 Patching & Carbon Sustainability Telemetry
# ==============================================================================


class PowerSourceTypeEnum(str, Enum):
    """Set electrical power generation & grid source classification (PM-FEAT-048)."""
    STUDIO_GRID_CLEAN = "studio_grid_clean"
    BESS_LITHIUM_BATTERY = "bess_lithium_battery"
    HVO100_RENEWABLE_DIESEL_GEN = "hvo100_renewable_diesel_gen"
    TIER4_DIESEL_GENERATOR = "tier4_diesel_generator"


class VoltageSystemEnum(str, Enum):
    """Set electrical distribution voltage & phase system (PM-FEAT-048)."""
    V120_SINGLE_PHASE = "v120_single_phase"
    V208_THREE_PHASE_WYE = "v208_three_phase_wye"
    V230_240_EU_SINGLE = "v230_240_eu_single"
    V400_EU_THREE_PHASE = "v400_eu_three_phase"


class DmxProtocolEnum(str, Enum):
    """Lighting & stage control DMX network protocol (PM-FEAT-048)."""
    DMX512_A_5PIN = "dmx512_a_5pin"
    SACN_E1_31 = "sacn_e1_31"
    ARTNET_4 = "artnet_4"
    CRMX_WIRELESS = "crmx_wireless"


class GreenCertificationTierEnum(str, Enum):
    """Sustainable production carbon certification tier (PM-FEAT-048)."""
    EMA_GOLD_SEAL = "ema_gold_seal"
    ALBERT_3_STAR = "albert_3_star"
    ALBERT_2_STAR = "albert_2_star"
    UNRATED_HIGH_CARBON = "unrated_high_carbon"


class DmxPatchChannelSpec(BaseModel):
    """DMX512 universe & channel patch assignment for a fixture (PM-FEAT-048)."""
    fixture_id: str
    fixture_name: str
    scene_index: int
    dmx_universe: int = 1
    start_channel: int = 1
    channel_footprint: int = 16
    end_channel: int = 16
    protocol: DmxProtocolEnum = DmxProtocolEnum.DMX512_A_5PIN
    watt_draw: float = 0.0
    assigned_phase_leg: str = "A"


class PhaseLoadBalanceSpec(BaseModel):
    """3-phase electrical leg balance, neutral vector & NEC 80% headroom spec (PM-FEAT-048)."""
    leg_a_amps: float = 0.0
    leg_b_amps: float = 0.0
    leg_c_amps: float = 0.0
    neutral_estimate_amps: float = 0.0
    phase_imbalance_pct: float = 0.0
    total_kva: float = 0.0
    nec_80pct_headroom_pct: float = 100.0
    breaker_safe: bool = True


class ScenePowerDmxSpec(BaseModel):
    """Per-scene electrical load, DMX512 patch map & carbon telemetry spec (PM-FEAT-048)."""
    scene_index: int
    scene_title: str
    voltage_system: VoltageSystemEnum = VoltageSystemEnum.V208_THREE_PHASE_WYE
    power_source: PowerSourceTypeEnum = PowerSourceTypeEnum.BESS_LITHIUM_BATTERY
    lighting_watts: float = 0.0
    vp_led_watts: float = 0.0
    moco_aux_watts: float = 0.0
    total_watts: float = 0.0
    phase_balance: PhaseLoadBalanceSpec = Field(default_factory=PhaseLoadBalanceSpec)
    dmx_patches: List[DmxPatchChannelSpec] = Field(default_factory=list)
    dmx_collision_count: int = 0
    scene_kwh: float = 0.0
    scene_co2e_kg: float = 0.0
    power_dmx_token: str = ""


class MasterPowerDmxSustainabilityManifest(BaseModel):
    """Master Set Power Load, DMX512 Patching & Carbon Sustainability Manifest (PM-FEAT-048)."""
    project_title: str
    manifest_version: str = Field(default_factory=lambda: __version__)
    domain_archetype: str = "general"
    primary_power_source: PowerSourceTypeEnum = PowerSourceTypeEnum.BESS_LITHIUM_BATTERY
    recommended_generator_kva: float = 15.0
    bess_battery_kwh: float = 40.0
    total_kwh: float = 0.0
    total_co2e_kg: float = 0.0
    co2e_per_finished_second: float = 0.0
    diesel_baseline_co2e_kg: float = 0.0
    carbon_savings_pct: float = 0.0
    green_certification_tier: GreenCertificationTierEnum = GreenCertificationTierEnum.EMA_GOLD_SEAL
    dmx_universes_used: int = 1
    total_dmx_collisions: int = 0
    all_phases_nec_safe: bool = True
    scene_specs: List[ScenePowerDmxSpec] = Field(default_factory=list)
    sustainability_token: str = ""


# ==============================================================================
# PM-FEAT-049: VFX Shot Turnover, Handle-Pull ALE & ShotGrid Vendor Bid
# ==============================================================================


class VfxComplexityTierEnum(str, Enum):
    """VFX shot complexity tier for handle-pull & vendor bid estimation (PM-FEAT-049)."""
    PAINT_RIG_REMOVAL = "PAINT_RIG_REMOVAL"
    SCREEN_INSERT_2D = "SCREEN_INSERT_2D"
    COMP_CLEANUP = "COMP_CLEANUP"
    CG_ASSET_INTEGRATION = "CG_ASSET_INTEGRATION"
    FX_SIM_HERO = "FX_SIM_HERO"


class VfxShotTurnoverSpec(BaseModel):
    """Per-shot VFX turnover specification, frame handles & vendor bid estimate (PM-FEAT-049)."""
    shot_id: str
    scene_index: int
    scene_title: str = ""
    complexity_tier: VfxComplexityTierEnum
    task_summary: str = ""
    cut_in_frame: int = 0
    cut_out_frame: int = 144
    head_handle_frames: int = 8
    tail_handle_frames: int = 8
    pull_start_frame: int = 1001
    pull_end_frame: int = 1160
    source_tc_in: str = "01:00:00:00"
    source_tc_out: str = "01:00:06:00"
    source_tape_name: str = "A001C001"
    working_colorspace: str = "ACEScg / AP1 16-bit Half EXR"
    plate_resolution: str = "4096x2160"
    requires_hdri_dome: bool = True
    requires_macbeth_chart: bool = True
    requires_cleanplate: bool = True
    requires_lidar_scan: bool = False
    requires_matchmove_chan: bool = True
    estimated_mandays: float = 2.0
    blended_day_rate_usd: float = 1200.0
    estimated_shot_cost_usd: float = 2400.0
    vendor_department: str = "Compositing"
    delivery_milestone: str = "FINAL_EXR"
    vfx_token: str = ""


class MasterVfxTurnoverManifest(BaseModel):
    """Master VFX Shot Turnover, Handle-Pull ALE & Vendor Bid Manifest (PM-FEAT-049)."""
    project_title: str
    manifest_version: str = Field(default_factory=lambda: __version__)
    domain_key: str = "architectural_sanctuary"
    default_handles_frames: int = 8
    shot_specs: List[VfxShotTurnoverSpec] = Field(default_factory=list)
    total_vfx_shots: int = 0
    total_mandays: float = 0.0
    total_vendor_bid_usd: float = 0.0
    aicp_vfx_allocation_usd: float = 0.0
    bid_vs_aicp_delta_usd: float = 0.0
    within_aicp_vfx_budget: bool = True
    missing_reference_plates_count: int = 0
    turnover_token: str = ""


# ==============================================================================
# PM-FEAT-050: Production Insurance COI, Guild Fringe & Wrap Cost Variance
# ==============================================================================


class InsuranceCoverageTypeEnum(str, Enum):
    """Production insurance policy & endorsement classification (PM-FEAT-050)."""
    GENERAL_LIABILITY = "GENERAL_LIABILITY"
    EQUIPMENT_FLOATER = "EQUIPMENT_FLOATER"
    AVIATION_DRONE_UAV = "AVIATION_DRONE_UAV"
    STUNT_PYRO_ENDORSEMENT = "STUNT_PYRO_ENDORSEMENT"
    ERRORS_AND_OMISSIONS_EO = "ERRORS_AND_OMISSIONS_EO"


class GuildSignatoryUnionEnum(str, Enum):
    """Commercial union/guild signatory classification (PM-FEAT-050)."""
    NON_UNION_COMMERCIAL = "NON_UNION_COMMERCIAL"
    SAG_AFTRA_COMMERCIAL = "SAG_AFTRA_COMMERCIAL"
    IATSE_AICP = "IATSE_AICP"
    DGA_COMMERCIAL = "DGA_COMMERCIAL"


class WrapVarianceStatusEnum(str, Enum):
    """Wrap actuals vs AICP contingency variance status (PM-FEAT-050)."""
    UNDER_BUDGET = "UNDER_BUDGET"
    WITHIN_CONTINGENCY = "WITHIN_CONTINGENCY"
    OVERRUN_HOLD = "OVERRUN_HOLD"


class CoiPolicyRequirement(BaseModel):
    """Certificate of Insurance (COI) & endorsement clearance requirement (PM-FEAT-050)."""
    policy_type: InsuranceCoverageTypeEnum
    required_limit_usd: float
    premium_estimate_usd: float
    additional_insured_entity: str
    linked_risk_source: str
    endorsement_cleared: bool = True
    blocking_reason: str = ""


class GuildFringeBreakdown(BaseModel):
    """Union/guild signatory P&H and payroll tax fringe calculation (PM-FEAT-050)."""
    union: GuildSignatoryUnionEnum
    signatory_active: bool = True
    gross_scale_wages_usd: float = 0.0
    pension_health_rate_pct: float = 0.0
    payroll_tax_fringe_pct: float = 0.0
    overtime_exposure_hours: float = 0.0
    fringe_total_usd: float = 0.0


class WrapCostVarianceLine(BaseModel):
    """AICP category budget vs actual committed wrap variance line item (PM-FEAT-050)."""
    category: str
    budgeted_usd: float = 0.0
    actual_committed_usd: float = 0.0
    variance_usd: float = 0.0
    variance_pct: float = 0.0
    owner: str = "Line Producer"


class MasterInsuranceWrapManifest(BaseModel):
    """Master Production Insurance, COI, Guild Fringe & Wrap Cost Variance Manifest (PM-FEAT-050)."""
    project_title: str
    manifest_version: str = Field(default_factory=lambda: __version__)
    domain_key: str = "architectural_sanctuary"
    coi_policies: List[CoiPolicyRequirement] = Field(default_factory=list)
    all_coi_eo_cleared: bool = True
    open_coi_blocks_count: int = 0
    guild_fringes: List[GuildFringeBreakdown] = Field(default_factory=list)
    total_fringe_usd: float = 0.0
    variance_lines: List[WrapCostVarianceLine] = Field(default_factory=list)
    total_budgeted_usd: float = 0.0
    total_actual_committed_usd: float = 0.0
    net_variance_usd: float = 0.0
    net_variance_pct: float = 0.0
    contingency_buffer_pct: float = 10.0
    wrap_status: WrapVarianceStatusEnum = WrapVarianceStatusEnum.WITHIN_CONTINGENCY
    wrap_compliance_token: str = ""


# ==============================================================================
# PM-FEAT-051: Broadcast Ad-ID, FFOA Timecode Conform & Multi-Channel Mezzanine Trafficking
# ==============================================================================


class TrafficDestinationEnum(str, Enum):
    """Commercial broadcast and digital trafficking destination profiles (PM-FEAT-051)."""
    LINEAR_BROADCAST = "linear_broadcast"
    CTV_STREAMING = "ctv_streaming"
    YOUTUBE_INSTREAM = "youtube_instream"
    SOCIAL_VERTICAL_9X16 = "social_vertical_9x16"
    THEATRICAL_PRESHOW = "theatrical_preshow"


class TimecodeBaseEnum(str, Enum):
    """Timecode base convention across NLE, Broadcast FFOA, and VFX pulls (PM-FEAT-051)."""
    ZERO_BASED_NLE = "zero_based_nle"
    FFOA_01_HOUR = "ffoa_01_hour"
    VFX_1001_PULL = "vfx_1001_pull"


class ConformCheckStatusEnum(str, Enum):
    """Editorial conform frame-lock verification status (PM-FEAT-051)."""
    LOCKED = "locked"
    WARNING = "warning"
    DRIFT_BLOCKED = "drift_blocked"


class AdServerStandardEnum(str, Enum):
    """Ad-serving and broadcast metadata signaling standards (PM-FEAT-051)."""
    VAST_4_2 = "vast_4_2"
    SCTE_35 = "scte_35"
    AD_ID_CLEARCAST = "ad_id_clearcast"


class TimecodeConformOffsetSpec(BaseModel):
    """Per-scene mapping between NLE 00:00, Broadcast FFOA 01:00, and VFX 1001 pulls (PM-FEAT-051)."""
    scene_index: int = Field(..., ge=1)
    nle_tc_in: str
    nle_tc_out: str
    ffoa_tc_in: str
    ffoa_tc_out: str
    vfx_pull_start_frame: int = Field(default=1001, ge=1001)
    vfx_pull_end_frame: int = Field(default=1192, ge=1001)
    promoted_take_id: str = ""
    drift_frames: int = 0
    status: ConformCheckStatusEnum = ConformCheckStatusEnum.LOCKED


class ChannelMezzanineProfileSpec(BaseModel):
    """Channel-specific deliverable mezzanine transcode & loudness spec (PM-FEAT-051)."""
    destination: TrafficDestinationEnum
    ad_id_code: str
    resolution_px: str
    aspect_ratio: str
    codec_container: str
    video_bitrate_mbps: float = Field(default=25.0, gt=0.0)
    audio_lufs_target: float = -24.0
    safe_title_pct: float = 90.0
    ffmpeg_transcode_cmd: str = ""
    clearcast_arpp_required: bool = True


class VastTrackingBeaconSpec(BaseModel):
    """IAB VAST 4.2 quartile/impression tracking beacon specification (PM-FEAT-051)."""
    event_name: str
    offset_sec: float = Field(default=0.0, ge=0.0)
    tracking_url_template: str


class SceneConformLockSpec(BaseModel):
    """Per-scene NLE/VFX/Audio/Subtitle frame-lock parity audit (PM-FEAT-051)."""
    scene_number: int = Field(..., ge=1)
    nle_duration_frames: int = Field(..., ge=1)
    vfx_cut_frames: int = Field(..., ge=1)
    audio_stem_frames: int = Field(..., ge=1)
    subtitle_span_ok: bool = True
    frame_delta: int = 0
    conform_status: ConformCheckStatusEnum = ConformCheckStatusEnum.LOCKED


class MasterEditorialConformManifest(BaseModel):
    """Master Broadcast Ad-ID, FFOA Timecode Conform & Multi-Channel Mezzanine Trafficking Manifest (PM-FEAT-051)."""
    manifest_version: str = Field(default_factory=lambda: __version__)
    domain_key: str = "general"
    ad_id_root: str = ""
    head_slate_tc: str = "00:59:50:00"
    two_pop_tc: str = "00:59:58:00"
    ffoa_tc: str = "01:00:00:00"
    scte35_splice_pts_ticks: int = 0
    total_program_frames: int = Field(default=0, ge=0)
    max_drift_frames: int = Field(default=0, ge=0)
    conform_locked: bool = True
    timecode_offsets: List[TimecodeConformOffsetSpec] = Field(default_factory=list)
    mezzanine_profiles: List[ChannelMezzanineProfileSpec] = Field(default_factory=list)
    vast_beacons: List[VastTrackingBeaconSpec] = Field(default_factory=list)
    scene_locks: List[SceneConformLockSpec] = Field(default_factory=list)


# ==============================================================================
# PM-FEAT-052: Brand Safety Guardrails, Delta-E Color Lock & Client Revision Patch Engine
# ==============================================================================


class BrandSafetySeverityEnum(str, Enum):
    """Severity level for automated brand safety guardrail checks (PM-FEAT-052)."""
    PASS = "pass"
    ADVISORY = "advisory"
    VIOLATION_BLOCK = "violation_block"


class BrandRuleCategoryEnum(str, Enum):
    """Brand compliance rule categories enforced before render/delivery (PM-FEAT-052)."""
    PALETTE_DELTA_E = "palette_delta_e"
    FORBIDDEN_TERM = "forbidden_term"
    HERO_SCREEN_TIME = "hero_screen_time"
    ENDCARD_HOLD = "endcard_hold"
    CLAIMS_REGULATORY = "claims_regulatory"


class RevisionPatchTargetEnum(str, Enum):
    """Target field modified by a structured client revision patch operation (PM-FEAT-052)."""
    SCENE_DURATION = "scene_duration"
    OPTICAL_LENS = "optical_lens"
    LIGHTING_KELVIN = "lighting_kelvin"
    PROMPT_COPY = "prompt_copy"
    AUDIO_LUFS = "audio_lufs"
    BRAND_PALETTE = "brand_palette"


class PatchStatusEnum(str, Enum):
    """Lifecycle status of a client revision patch operation (PM-FEAT-052)."""
    PROPOSED = "proposed"
    APPLIED = "applied"
    REVERTED = "reverted"


class BrandGuidelineRuleSpec(BaseModel):
    """Brand safety & color/copy/hold guardrail rule definition (PM-FEAT-052)."""
    rule_id: str
    category: BrandRuleCategoryEnum
    max_delta_e: float = 3.5
    forbidden_terms: List[str] = Field(default_factory=list)
    min_hero_sec: float = 1.5
    min_endcard_hold_sec: float = 1.5
    primary_brand_hex: str = "#D4AF37"


class BrandSafetyViolationSpec(BaseModel):
    """Per-scene brand safety violation or advisory finding (PM-FEAT-052)."""
    violation_id: str
    scene_number: int = Field(..., ge=1)
    rule_category: BrandRuleCategoryEnum
    severity: BrandSafetySeverityEnum
    measured_value: str
    expected_bound: str
    remediation_patch_hint: str = ""


class RevisionPatchOperationSpec(BaseModel):
    """Structured reversible revision patch derived from client review notes (PM-FEAT-052)."""
    patch_id: str
    source_review_note_id: Optional[str] = None
    scene_number: int = Field(..., ge=1)
    target_field: RevisionPatchTargetEnum
    old_value: str
    new_value: str
    rationale: str = ""
    status: PatchStatusEnum = PatchStatusEnum.PROPOSED


class PatchBlastRadiusSpec(BaseModel):
    """Cross-department cost, runtime, and OTIO blast radius of applied patches (PM-FEAT-052)."""
    delta_runtime_sec: float = 0.0
    delta_aicp_usd: float = 0.0
    delta_compute_usd: float = 0.0
    delta_vfx_bid_usd: float = 0.0
    delta_wrap_variance_usd: float = 0.0
    otio_checks_impacted: List[str] = Field(default_factory=list)
    requires_re_render: bool = False


class MasterBrandRevisionManifest(BaseModel):
    """Master Brand Safety Guardrails, Delta-E Color Lock & Client Revision Patch Manifest (PM-FEAT-052)."""
    manifest_version: str = Field(default_factory=lambda: __version__)
    revision_tag: str = "rev-01"
    domain_key: str = "general"
    brand_safety_score: float = Field(default=100.0, ge=0.0, le=100.0)
    blocking_violations_count: int = Field(default=0, ge=0)
    brand_rules: List[BrandGuidelineRuleSpec] = Field(default_factory=list)
    violations: List[BrandSafetyViolationSpec] = Field(default_factory=list)
    patch_operations: List[RevisionPatchOperationSpec] = Field(default_factory=list)
    blast_radius: PatchBlastRadiusSpec = Field(default_factory=PatchBlastRadiusSpec)
    rollback_snapshot_sha256: str = ""


# ==============================================================================
# PM-FEAT-053: Multi-Variant DCO Creative Matrix & Compute Deduplication
# ==============================================================================


class DcoModuleRoleEnum(str, Enum):
    """Modular creative slot role within a DCO assembly matrix (PM-FEAT-053)."""
    HOOK = "hook"
    BODY = "body"
    OFFER = "offer"
    CTA_ENDCARD = "cta_endcard"


class DcoPlatformTargetEnum(str, Enum):
    """Target ad-serving platform for DCO variant delivery (PM-FEAT-053)."""
    META_ADVANTAGE_PLUS = "meta_advantage_plus"
    YOUTUBE_ABCD = "youtube_abcd"
    TIKTOK_SMART_CREATIVE = "tiktok_smart_creative"
    CTV_INNOVID = "ctv_innovid"


class DcoCellStatusEnum(str, Enum):
    """Trafficking & deduplication status for a single DCO variant cell (PM-FEAT-053)."""
    TRAFFIC_READY = "traffic_ready"
    REQUIRES_LEGAL_HOLD = "requires_legal_hold"
    COMPUTE_DUPLICATE_WARN = "compute_duplicate_warn"


class DcoCreativeModuleSpec(BaseModel):
    """Reusable creative module (hook, body, offer, or CTA endcard) in a DCO matrix (PM-FEAT-053)."""
    module_id: str
    role: DcoModuleRoleEnum
    variant_label: str
    source_scene_indices: List[int] = Field(default_factory=list)
    duration_sec: float = Field(default=5.0, gt=0.0)
    aspect_ratios: List[DeliverableAspectRatio] = Field(default_factory=list)
    locale_tag: str = "en-US"
    headline_copy: str = ""
    cta_copy: str = ""
    requires_legal_super: bool = False
    legal_hold_sec: float = 0.0
    sha256_cache_key: str = ""


class DcoVariantCellSpec(BaseModel):
    """Single rendered ad permutation in the DCO campaign matrix (PM-FEAT-053)."""
    variant_id: str
    ad_id_suffix: str
    platform: DcoPlatformTargetEnum
    aspect_ratio: DeliverableAspectRatio
    hook_module_id: str
    body_module_id: str
    offer_module_id: str
    cta_module_id: str
    target_duration_sec: float = Field(default=15.0, gt=0.0)
    reused_scene_indices: List[int] = Field(default_factory=list)
    unique_render_scenes_count: int = 0
    dedup_compute_saved_usd: float = 0.0
    legal_hold_sec: float = 0.0
    status: DcoCellStatusEnum = DcoCellStatusEnum.TRAFFIC_READY


class SceneDcoParticipationSpec(BaseModel):
    """Per-scene DCO modular participation & shared-backbone telemetry (PM-FEAT-053)."""
    scene_index: int
    module_role: DcoModuleRoleEnum = DcoModuleRoleEnum.BODY
    variant_usage_count: int = 1
    is_shared_backbone: bool = False
    dco_token: str = ""


class MasterDcoCampaignMatrixManifest(BaseModel):
    """Master Multi-Variant DCO Creative Matrix & Compute Deduplication Manifest (PM-FEAT-053)."""
    project_title: str
    domain_archetype: str
    campaign_matrix_id: str
    modules: List[DcoCreativeModuleSpec] = Field(default_factory=list)
    variants: List[DcoVariantCellSpec] = Field(default_factory=list)
    scene_participations: List[SceneDcoParticipationSpec] = Field(default_factory=list)
    total_variants_count: int = 0
    unique_render_units: int = 0
    naive_render_units: int = 0
    deduplicated_compute_savings_pct: float = 0.0
    total_compute_saved_usd: float = 0.0
    all_variants_cleared: bool = True
    blocked_variants_count: int = 0
    dco_master_token: str = ""


# ==============================================================================
# PM-FEAT-054: Pro Tools AAF/OMF Audio Turnover & Picture-Lock Re-Conform
# ==============================================================================


class AudioTurnoverFormatEnum(str, Enum):
    """Supported DAW audio turnover exchange container formats (PM-FEAT-054)."""
    AAF_EMBEDDED = "aaf_embedded"
    AAF_LINKED_BWF = "aaf_linked_bwf"
    OMF_2_0_COMPAT = "omf_2_0_compat"


class SamplePullModeEnum(str, Enum):
    """Audio sample-rate pull-up/pull-down cadence mode (PM-FEAT-054)."""
    NO_PULL_TRUE_24 = "no_pull_true_24"
    PULL_DOWN_01_23976 = "pull_down_01_23976"
    PAL_25_SPEEDUP = "pal_25_speedup"


class ReconChangeOpcodeEnum(str, Enum):
    """EDL/Change-List picture-lock re-conform edit operation code (PM-FEAT-054)."""
    UNCHANGED = "unchanged"
    INSERT = "insert"
    DELETE = "delete"
    TRIM_HEAD = "trim_head"
    TRIM_TAIL = "trim_tail"
    SLIP = "slip"


class ProToolsBusMappingSpec(BaseModel):
    """Pro Tools track-to-bus routing, VCA assignment & loudness spec (PM-FEAT-054)."""
    track_index: int
    track_name: str
    channel_width: str = "Stereo"
    vca_group: str = "VCA_ALL"
    bus_output: str = "MIX_PRINT"
    lufs_target: float = -24.0
    sample_rate_hz: int = 48000
    bit_depth: int = 24


class SceneAudioTurnoverSpec(BaseModel):
    """Per-scene AAF/BWF audio turnover, handle-pull & sample-sync spec (PM-FEAT-054)."""
    scene_index: int
    scene_title: str = ""
    cut_in_tc: str = "01:00:00:00"
    cut_out_tc: str = "01:00:08:00"
    cut_duration_frames: int = 192
    audio_handle_frames: int = 120
    pull_in_tc: str = "00:59:55:00"
    pull_out_tc: str = "01:00:13:00"
    bwf_umid_prefix: str = ""
    stem_clip_count: int = 6
    phase_correlation_min: float = 0.55
    sample_sync_drift_ms: float = 0.0
    audio_turnover_token: str = ""


class PictureLockReconEventSpec(BaseModel):
    """Single picture-lock re-conform delta event across audio stems (PM-FEAT-054)."""
    event_id: str
    scene_index: int
    opcode: ReconChangeOpcodeEnum = ReconChangeOpcodeEnum.UNCHANGED
    old_in_tc: str
    old_out_tc: str
    new_in_tc: str
    new_out_tc: str
    delta_frames: int = 0
    affected_stems: List[str] = Field(default_factory=list)
    reconform_notes: str = ""


class MasterAudioTurnoverManifest(BaseModel):
    """Master Pro Tools AAF/OMF Audio Turnover, BWF Stems & Picture-Lock Re-Conform Manifest (PM-FEAT-054)."""
    project_title: str
    domain_archetype: str
    turnover_format: AudioTurnoverFormatEnum = AudioTurnoverFormatEnum.AAF_LINKED_BWF
    sample_rate_hz: int = 48000
    bit_depth: int = 24
    fps: float = 24.0
    pull_mode: SamplePullModeEnum = SamplePullModeEnum.NO_PULL_TRUE_24
    default_audio_handle_frames: int = 120
    ffoa_tc: str = "01:00:00:00"
    two_pop_tc: str = "00:59:58:00"
    bus_mappings: List[ProToolsBusMappingSpec] = Field(default_factory=list)
    scene_specs: List[SceneAudioTurnoverSpec] = Field(default_factory=list)
    recon_events: List[PictureLockReconEventSpec] = Field(default_factory=list)
    total_bwf_clips: int = 0
    total_recon_delta_frames: int = 0
    zero_drift_verified: bool = True
    turnover_master_token: str = ""


# ==============================================================================
# PM-FEAT-055: Camera, Grip & Electric Equipment Rental Package, Prep-House Checkout & Truck-Pack Logistics
# ==============================================================================


class RentalDepartmentEnum(str, Enum):
    """Production equipment rental department classification (PM-FEAT-055)."""
    CAMERA = "camera"
    GRIP = "grip"
    ELECTRIC = "electric"
    SPECIALTY_RIG = "specialty_rig"
    DIT_MEDIA = "dit_media"


class PrepCheckoutStatusEnum(str, Enum):
    """Prep-house checkout, redundancy, vignette & COI clearance status (PM-FEAT-055)."""
    CLEARED = "cleared"
    REDUNDANCY_HOLD = "redundancy_hold"
    VIGNETTE_WARNING = "vignette_warning"
    COI_CAP_EXCEEDED = "coi_cap_exceeded"


class FilterTraySizeEnum(str, Enum):
    """Matte-box / optical filter tray size standard (PM-FEAT-055)."""
    MATTEBOX_4X565 = "mattebox_4x565"
    MATTEBOX_6X6 = "mattebox_6x6"
    ROUND_138MM = "round_138mm"


class EquipmentRentalLineSpec(BaseModel):
    """Individual Camera, Grip, Electric, or DIT rental line item (PM-FEAT-055)."""
    line_id: str
    department: RentalDepartmentEnum = RentalDepartmentEnum.CAMERA
    item_name: str
    vendor_house: str = "Panavision / MBS Equipment"
    quantity: int = Field(default=1, ge=1)
    daily_rate_usd: float = Field(default=0.0, ge=0.0)
    three_day_week_cost_usd: float = Field(default=0.0, ge=0.0)
    replacement_value_usd: float = Field(default=0.0, ge=0.0)
    weight_kg: float = Field(default=0.0, ge=0.0)
    volume_m3: float = Field(default=0.0, ge=0.0)
    filter_tray_size: Optional[FilterTraySizeEnum] = None
    is_spare_backup: bool = False
    scene_numbers: List[int] = Field(default_factory=list)


class TruckBayLoadSpec(BaseModel):
    """Production truck bay weight, cubic volume & hazmat/tie-down load telemetry (PM-FEAT-055)."""
    bay_id: str
    truck_role: str = "Camera & G&E 5-Ton"
    assigned_departments: List[RentalDepartmentEnum] = Field(default_factory=list)
    gross_weight_kg: float = Field(default=0.0, ge=0.0)
    max_payload_kg: float = Field(default=2500.0, gt=0.0)
    volume_m3: float = Field(default=0.0, ge=0.0)
    max_volume_m3: float = Field(default=28.0, gt=0.0)
    utilization_pct: float = Field(default=0.0, ge=0.0)
    straps_hazmat_ok: bool = True


class SceneEquipmentPackageSpec(BaseModel):
    """Per-scene equipment package, optical filter tray, mag redundancy & spare body spec (PM-FEAT-055)."""
    scene_number: int = Field(..., ge=1)
    focal_length_mm: float = Field(default=35.0, gt=0.0)
    anamorphic_squeeze: float = Field(default=1.0, ge=1.0)
    required_filter_tray: FilterTraySizeEnum = FilterTraySizeEnum.MATTEBOX_4X565
    vignette_clear: bool = True
    spare_camera_bodies: int = Field(default=1, ge=0)
    media_mags_gb: float = Field(default=2048.0, ge=0.0)
    required_redundancy_gb: float = Field(default=1024.0, ge=0.0)
    redundancy_ratio: float = Field(default=2.0, ge=0.0)
    package_weight_kg: float = Field(default=0.0, ge=0.0)
    checkout_status: PrepCheckoutStatusEnum = PrepCheckoutStatusEnum.CLEARED
    rental_cost_usd: float = Field(default=0.0, ge=0.0)
    notes: str = ""


class MasterEquipmentRentalManifest(BaseModel):
    """Master Camera, Grip & Electric Equipment Rental Package, Prep-House Checkout & Truck-Pack Logistics Manifest (PM-FEAT-055)."""
    manifest_id: str
    domain_archetype: str = "general"
    prep_house_name: str = "Panavision / MBS Equipment"
    shoot_days: int = Field(default=3, ge=1)
    three_day_week_factor: float = Field(default=1.0, ge=0.0)
    line_items: List[EquipmentRentalLineSpec] = Field(default_factory=list)
    truck_bays: List[TruckBayLoadSpec] = Field(default_factory=list)
    scene_packages: List[SceneEquipmentPackageSpec] = Field(default_factory=list)
    total_line_items_count: int = Field(default=0, ge=0)
    total_rental_cost_usd: float = Field(default=0.0, ge=0.0)
    aicp_section_e_cap_usd: float = Field(default=0.0, ge=0.0)
    total_replacement_value_usd: float = Field(default=0.0, ge=0.0)
    coi_equipment_floater_limit_usd: float = Field(default=500000.0, ge=0.0)
    coi_cap_ok: bool = True
    total_weight_kg: float = Field(default=0.0, ge=0.0)
    truck_stalls_allocated: int = Field(default=1, ge=0)
    truck_pack_utilization_pct: float = Field(default=0.0, ge=0.0)
    all_vignette_clear: bool = True
    all_mag_redundancy_ok: bool = True
    all_spare_bodies_ok: bool = True
    checkout_status: PrepCheckoutStatusEnum = PrepCheckoutStatusEnum.CLEARED
    rental_token: str = ""


# ==============================================================================
# PM-FEAT-056: Casting Roster, Hair/Makeup/Prosthetics Continuity & SAG-AFTRA Session/Residual Ledger
# ==============================================================================


class TalentContractCategoryEnum(str, Enum):
    """SAG-AFTRA / commercial talent performer category (PM-FEAT-056)."""
    PRINCIPAL_ON_CAMERA = "principal_on_camera"
    STUNT_PERFORMER = "stunt_performer"
    HAND_BODY_MODEL = "hand_body_model"
    VOICE_OVER_ADR = "voice_over_adr"
    BACKGROUND_EXTRAS = "background_extras"


class HmuContinuityStateEnum(str, Enum):
    """Hair, makeup & prosthetics continuity state across scenes (PM-FEAT-056)."""
    CLEAN_BASE = "clean_base"
    BEAUTY_SHADE_LOCK = "beauty_shade_lock"
    SWEAT_WEATHERED = "sweat_weathered"
    PROSTHETIC_SFX = "prosthetic_sfx"
    CLEANROOM_ESD_ZERO = "cleanroom_esd_zero"


class ResidualCycleStatusEnum(str, Enum):
    """Talent session, 13-week holding & DCO residual clearance status (PM-FEAT-056)."""
    SESSION_CLEARED = "session_cleared"
    HOLDING_FEE_ACTIVE = "holding_fee_active"
    DCO_EDIT_SURCHARGE = "dco_edit_surcharge"
    CONSENT_GATE_BLOCKED = "consent_gate_blocked"


class TalentSessionContractSpec(BaseModel):
    """Per-talent SAG-AFTRA / commercial session, holding & DCO residual ledger record (PM-FEAT-056)."""
    talent_id: str
    character_or_role: str = ""
    contract_category: TalentContractCategoryEnum = TalentContractCategoryEnum.PRINCIPAL_ON_CAMERA
    union_status: str = "SAG-AFTRA Commercial"
    taft_hartley_required: bool = False
    session_fee_usd: float = Field(default=0.0, ge=0.0)
    hazard_pay_usd: float = Field(default=0.0, ge=0.0)
    holding_fee_13wk_usd: float = Field(default=0.0, ge=0.0)
    dco_edit_multiplier: float = Field(default=1.0, ge=0.0)
    dco_residual_surcharge_usd: float = Field(default=0.0, ge=0.0)
    total_talent_cost_usd: float = Field(default=0.0, ge=0.0)
    c2pa_consent_verified: bool = True
    residual_status: ResidualCycleStatusEnum = ResidualCycleStatusEnum.SESSION_CLEARED
    scene_numbers: List[int] = Field(default_factory=list)


class HmuLookContinuitySpec(BaseModel):
    """Hair, makeup & prosthetics continuity, chair-time & turnaround spec (PM-FEAT-056)."""
    look_id: str
    talent_id: str
    scene_number: int = Field(..., ge=1)
    hmu_state: HmuContinuityStateEnum = HmuContinuityStateEnum.CLEAN_BASE
    chair_time_minutes: int = Field(default=45, ge=0)
    set_call_hhmm: str = "07:00"
    talent_call_hhmm: str = "06:00"
    turnaround_hours: float = Field(default=12.0, ge=0.0)
    turnaround_ok: bool = True
    shade_palette_hex: str = "#D4A373"
    delta_e_tolerance: float = Field(default=2.0, ge=0.0)
    esd_cleanroom_safe: bool = True
    continuity_notes: str = ""


class SceneCastingHmuSpec(BaseModel):
    """Per-scene casting roster, HMU look schedule & talent consent summary (PM-FEAT-056)."""
    scene_number: int = Field(..., ge=1)
    talent_ids: List[str] = Field(default_factory=list)
    hmu_looks: List[HmuLookContinuitySpec] = Field(default_factory=list)
    max_chair_minutes: int = Field(default=0, ge=0)
    earliest_talent_call_hhmm: str = "06:00"
    turnaround_ok: bool = True
    all_c2pa_consented: bool = True
    scene_talent_cost_usd: float = Field(default=0.0, ge=0.0)
    residual_status: ResidualCycleStatusEnum = ResidualCycleStatusEnum.SESSION_CLEARED


class MasterCastingHmuManifest(BaseModel):
    """Master Casting Roster, Hair/Makeup/Prosthetics Continuity & SAG-AFTRA Session/Residual Ledger Manifest (PM-FEAT-056)."""
    manifest_id: str
    domain_archetype: str = "general"
    union_signatory: str = "SAG-AFTRA Commercial"
    contracts: List[TalentSessionContractSpec] = Field(default_factory=list)
    hmu_looks: List[HmuLookContinuitySpec] = Field(default_factory=list)
    scene_casting: List[SceneCastingHmuSpec] = Field(default_factory=list)
    principals_count: int = Field(default=0, ge=0)
    taft_hartley_count: int = Field(default=0, ge=0)
    hmu_max_chair_minutes: int = Field(default=0, ge=0)
    base_session_total_usd: float = Field(default=0.0, ge=0.0)
    holding_fees_total_usd: float = Field(default=0.0, ge=0.0)
    dco_variants_linked: int = Field(default=0, ge=0)
    dco_residual_multiplier_usd: float = Field(default=0.0, ge=0.0)
    total_casting_cost_usd: float = Field(default=0.0, ge=0.0)
    aicp_section_h_cap_usd: float = Field(default=0.0, ge=0.0)
    turnaround_ok: bool = True
    all_c2pa_consented: bool = True
    residual_status: ResidualCycleStatusEnum = ResidualCycleStatusEnum.SESSION_CLEARED
    casting_hmu_token: str = ""


# ==============================================================================
# PM-FEAT-057: Temporal Identity Lock & Multi-Clip Consistency QA
# ==============================================================================


class IdentityAnchorClassEnum(str, Enum):
    """Subject or visual anchor class tracked for temporal identity lock (PM-FEAT-057)."""
    CHARACTER_FACE = "character_face"
    HERO_PRODUCT = "hero_product"
    WARDROBE_SILHOUETTE = "wardrobe_silhouette"
    ENVIRONMENT_ARCHITECTURE = "environment_architecture"


class TemporalArtifactRiskEnum(str, Enum):
    """Temporal artifact failure mode predicted across clip boundaries (PM-FEAT-057)."""
    FLICKER = "flicker"
    MORPHING = "morphing"
    SPECULAR_ALIASING = "specular_aliasing"
    EXPOSURE_POP = "exposure_pop"
    MOTION_SMEAR = "motion_smear"


class TemporalQaVerdictEnum(str, Enum):
    """Temporal identity & flicker QA disposition verdict (PM-FEAT-057)."""
    LOCKED = "locked"
    REINJECT_ANCHOR = "reinject_anchor"
    RETAKE_REQUIRED = "retake_required"
    VFX_PLATE_FALLBACK = "vfx_plate_fallback"


class IdentityAnchorBudgetSpec(BaseModel):
    """Reference embedding & Delta-E lock budget for a single visual identity anchor (PM-FEAT-057)."""
    anchor_id: str
    anchor_class: IdentityAnchorClassEnum
    min_cosine_sim: float = 0.88
    predicted_cosine_sim: float = 0.92
    delta_e_lock: float = 1.5
    notes: str = ""


class SceneTemporalIdentitySpec(BaseModel):
    """Per-scene temporal identity similarity, flicker index & boundary exposure lock spec (PM-FEAT-057)."""
    scene_index: int
    bound_anchor_ids: List[str] = Field(default_factory=list)
    identity_similarity_score: float = 0.92
    predicted_flicker_index: float = 0.08
    boundary_exposure_delta_ev: float = 0.12
    motion_velocity_risk: TemporalArtifactRiskEnum = TemporalArtifactRiskEnum.FLICKER
    retake_escalation_action: str = "none"
    verdict: TemporalQaVerdictEnum = TemporalQaVerdictEnum.LOCKED


class MasterTemporalIdentityManifest(BaseModel):
    """Master Temporal Identity Lock & Multi-Clip Consistency QA Manifest (PM-FEAT-057)."""
    manifest_id: str
    project_title: str
    domain_archetype: str = "general"
    mean_identity_similarity: float = 0.92
    max_flicker_index: float = 0.09
    locked_scenes_count: int = 0
    retake_flagged_scenes: List[int] = Field(default_factory=list)
    estimated_retake_reserve_usd: float = 0.0
    temporal_qa_passed: bool = True
    anchor_budgets: List[IdentityAnchorBudgetSpec] = Field(default_factory=list)
    scene_specs: List[SceneTemporalIdentitySpec] = Field(default_factory=list)
    temporal_identity_token: str = ""


# ==============================================================================
# PM-FEAT-058: Crew Payroll, Union Signatory & Walkie-Talkie Comms Channel Matrix
# ==============================================================================


class CrewUnionLocalEnum(str, Enum):
    """Production crew union local or non-union classification (PM-FEAT-058)."""
    IATSE_LOCAL_600 = "iatse_local_600"
    IATSE_LOCAL_728 = "iatse_local_728"
    IATSE_LOCAL_80 = "iatse_local_80"
    IATSE_LOCAL_695 = "iatse_local_695"
    IATSE_LOCAL_706 = "iatse_local_706"
    DGA_COMMERCIAL = "dga_commercial"
    NON_UNION = "non_union"


class OvertimeTierEnum(str, Enum):
    """Shoot-day overtime rate tier classification (PM-FEAT-058)."""
    STRAIGHT_8H = "straight_8h"
    TIME_HALF_10H = "time_half_10h"
    DOUBLE_TIME_12H = "double_time_12h"
    GOLDEN_TIME_14H = "golden_time_14h"


class CommsChannelScopeEnum(str, Enum):
    """On-set walkie-talkie radio channel functional assignment (PM-FEAT-058)."""
    OPEN_PRODUCTION = "open_production"
    AD_COORDINATION = "ad_coordination"
    CAMERA_DIT = "camera_dit"
    ELECTRIC_DIMMER = "electric_dimmer"
    GRIP_RIGGING = "grip_rigging"
    ART_HMU = "art_hmu"
    SAFETY_EMERGENCY = "safety_emergency"


class CrewDealMemoSpec(BaseModel):
    """Per-crew union deal memo, overtime tier, turnaround & day-cost ledger (PM-FEAT-058)."""
    crew_id: str
    role_title: str
    department: str
    union_local: CrewUnionLocalEnum
    base_10h_rate_usd: float
    hourly_rate_usd: float
    scheduled_hours: float = 10.0
    overtime_tier: OvertimeTierEnum = OvertimeTierEnum.TIME_HALF_10H
    overtime_usd: float = 0.0
    meal_penalty_usd: float = 0.0
    turnaround_hours: float = 11.0
    turnaround_ok: bool = True
    total_day_cost_usd: float = 0.0


class WalkieChannelAssignmentSpec(BaseModel):
    """On-set walkie-talkie channel assignment, CTCSS privacy tone & safety override spec (PM-FEAT-058)."""
    channel_number: int
    label: str
    scope: CommsChannelScopeEnum
    ctcss_privacy_code: str = "100.0 Hz"
    primary_users: List[str] = Field(default_factory=list)
    emergency_override: bool = False


class SceneCrewCommsSpec(BaseModel):
    """Per-scene active crew call/wrap schedule, day cost & turnaround/meal-penalty risk (PM-FEAT-058)."""
    scene_number: int
    active_crew_ids: List[str] = Field(default_factory=list)
    call_hhmm: str = "07:00"
    wrap_hhmm: str = "18:00"
    projected_shoot_hours: float = 11.0
    crew_day_cost_usd: float = 0.0
    meal_penalty_risk: bool = False
    turnaround_ok: bool = True


class MasterCrewPayrollCommsManifest(BaseModel):
    """Master Crew Payroll, Union Signatory & Walkie-Talkie Comms Channel Matrix Manifest (PM-FEAT-058)."""
    manifest_id: str
    project_title: str
    domain_archetype: str = "general"
    headcount: int = 0
    union_signatory_parity_ok: bool = True
    total_crew_payroll_usd: float = 0.0
    overtime_share_pct: float = 0.0
    aicp_section_b_cap_usd: float = 0.0
    all_turnaround_ok: bool = True
    emergency_channel_aligned: bool = True
    walkie_channels: List[WalkieChannelAssignmentSpec] = Field(default_factory=list)
    deal_memos: List[CrewDealMemoSpec] = Field(default_factory=list)
    scene_crew: List[SceneCrewCommsSpec] = Field(default_factory=list)
    crew_comms_token: str = ""


# ==============================================================================
# PM-FEAT-059: Hero Product / SKU Packshot Geometry Lock, Label OCR Legibility & PBR Material Look-Dev Engine
# ==============================================================================


class PackshotSurfaceShaderEnum(str, Enum):
    """Physically-based surface shader presets for hero SKU packshot look-dev (PM-FEAT-059)."""
    ANODIZED_ALUMINUM = "anodized_aluminum"
    BOROSILICATE_GLASS = "borosilicate_glass"
    MATTE_CERAMIC = "matte_ceramic"
    BRUSHED_TITANIUM = "brushed_titanium"
    GLOSS_LACQUER = "gloss_lacquer"
    SATIN_TEXTILE = "satin_textile"
    CARBON_WEAVE = "carbon_weave"
    TRANSLUCENT_AMBER = "translucent_amber"


class LabelLegibilityStatusEnum(str, Enum):
    """Projected 1080p label OCR legibility disposition for packshot framing (PM-FEAT-059)."""
    LEGIBLE_LOCKED = "legible_locked"
    MARGINAL_SOFT = "marginal_soft"
    ILLEGIBLE_BELOW_THRESHOLD = "illegible_below_threshold"


class PackshotAngleZoneEnum(str, Enum):
    """Canonical packshot camera angle zone classification (PM-FEAT-059)."""
    THREE_QUARTER_HERO = "three_quarter_hero"
    FRONT_ORTHO_LABEL = "front_ortho_label"
    MACRO_TEXTURE_DETAIL = "macro_texture_detail"
    SILHOUETTE_RIM = "silhouette_rim"


class SkuDimensionsSpec(BaseModel):
    """Physical CAD dimensions and label-zone bounds for a hero product SKU (PM-FEAT-059)."""
    sku_id: str
    product_name: str
    width_mm: float
    height_mm: float
    depth_mm: float
    label_zone_width_mm: float
    label_zone_height_mm: float
    aspect_ratio_wh: float
    min_label_px_at_1080p: float = 18.0
    hero_anchor_image_ref: str = "<image_2>"


class PbrMaterialShaderSpec(BaseModel):
    """Calibrated PBR shader parameters and specular highlight Kelvin target (PM-FEAT-059)."""
    material_id: str
    shader_preset: PackshotSurfaceShaderEnum
    base_color_hex: str
    metallic: float = Field(..., ge=0.0, le=1.0)
    roughness: float = Field(..., ge=0.0, le=1.0)
    ior: float = Field(..., ge=1.0, le=2.5)
    clearcoat: float = Field(..., ge=0.0, le=1.0)
    subsurface_radius_mm: float = Field(..., ge=0.0)
    specular_highlight_kelvin: int


class ScenePackshotLockSpec(BaseModel):
    """Per-scene SKU geometry scale drift, 1080p label OCR px, and PBR look-dev lock (PM-FEAT-059)."""
    scene_id: str
    sku_id: str
    angle_zone: PackshotAngleZoneEnum
    projected_label_height_px: float
    scale_drift_pct: float
    reframe_containment_pct: float
    legibility_status: LabelLegibilityStatusEnum
    primary_shader: PackshotSurfaceShaderEnum
    packshot_lock_note: str
    packshot_lookdev_token: str = ""


class MasterProductPackshotManifest(BaseModel):
    """Master Hero Product / SKU Packshot Geometry Lock, Label OCR Legibility & PBR Look-Dev Manifest (PM-FEAT-059)."""
    packshot_lookdev_token: str
    sku_catalog: List[SkuDimensionsSpec] = Field(default_factory=list)
    pbr_shaders: List[PbrMaterialShaderSpec] = Field(default_factory=list)
    scene_locks: List[ScenePackshotLockSpec] = Field(default_factory=list)
    min_projected_label_px: float
    max_scale_drift_pct: float
    ocr_legibility_passed: bool
    pbr_calibration_summary: str


# ==============================================================================
# PM-FEAT-060: Commercial Cash-Flow Milestone Billing (50/25/25), PO Encumbrance Ledger & Film Tax-Incentive Rebate Engine
# ==============================================================================


class MilestoneTrancheEnum(str, Enum):
    """Commercial agency-to-production milestone billing tranche (PM-FEAT-060)."""
    AWARD_PRE_PROD_50 = "award_pre_prod_50"
    ROUGH_CUT_25 = "rough_cut_25"
    FINAL_MASTER_25 = "final_master_25"


class PoEncumbranceStatusEnum(str, Enum):
    """Purchase order encumbrance lifecycle and budget cap status (PM-FEAT-060)."""
    OPEN_COMMITTED = "open_committed"
    PARTIAL_DRAWN = "partial_drawn"
    LIQUIDATED_PAID = "liquidated_paid"
    DISPUTED_OVER_CAP = "disputed_over_cap"


class TaxIncentiveJurisdictionEnum(str, Enum):
    """Production film/commercial tax-incentive & expenditure rebate jurisdiction (PM-FEAT-060)."""
    US_CA_FILM_CREDIT = "us_ca_film_credit"
    US_GA_ENTERTAINMENT = "us_ga_entertainment"
    US_NY_COMMERCIAL = "us_ny_commercial"
    UK_AVEC_EXPENDITURE = "uk_avec_expenditure"
    CA_ON_OPSTC = "ca_on_opstc"
    NON_INCENTIVIZED = "non_incentivized"


class BillingMilestoneSpec(BaseModel):
    """50/25/25 milestone billing tranche, inflow/outflow and net cash balance (PM-FEAT-060)."""
    tranche: MilestoneTrancheEnum
    share_pct: float
    invoice_amount_usd: float
    due_offset_days: int
    cumulative_inflow_usd: float
    projected_outflow_usd: float
    net_cash_balance_usd: float


class PoEncumbranceLineSpec(BaseModel):
    """Vendor purchase order encumbrance line tied to AICP section & rebate eligibility (PM-FEAT-060)."""
    po_number: str
    vendor_department: str
    aicp_section_ref: str
    committed_usd: float
    payment_terms: str
    status: PoEncumbranceStatusEnum
    qualifies_for_rebate: bool


class TaxIncentiveEstimateSpec(BaseModel):
    """Film/commercial tax-incentive rebate & CPA audit fee calculation (PM-FEAT-060)."""
    jurisdiction: TaxIncentiveJurisdictionEnum
    qualified_spend_usd: float
    rebate_rate_pct: float
    estimated_rebate_usd: float
    audit_cpa_fee_usd: float
    net_effective_rebate_usd: float


class SceneFinanceAllocationSpec(BaseModel):
    """Per-scene direct cost, PO encumbrance, qualified spend, and tranche tag (PM-FEAT-060)."""
    scene_id: str
    allocated_direct_cost_usd: float
    po_encumbrance_usd: float
    qualified_incentive_spend_usd: float
    tranche_tag: MilestoneTrancheEnum
    finance_gate_note: str
    production_finance_token: str = ""


class MasterProductionFinanceManifest(BaseModel):
    """Master Commercial Cash-Flow Milestone Billing, PO Encumbrance & Tax-Incentive Rebate Manifest (PM-FEAT-060)."""
    production_finance_token: str
    aicp_grand_total_usd: float
    total_po_committed_usd: float
    unencumbered_contingency_usd: float
    gross_margin_pct: float
    min_cash_trough_usd: float
    liquidity_positive: bool
    milestones: List[BillingMilestoneSpec] = Field(default_factory=list)
    po_ledger: List[PoEncumbranceLineSpec] = Field(default_factory=list)
    tax_incentive: TaxIncentiveEstimateSpec
    scene_allocations: List[SceneFinanceAllocationSpec] = Field(default_factory=list)


# ==============================================================================
# PM-FEAT-061: Precision Stunt Choreography, Practical SFX Rigging Physics & OSHA/ANSI WLL Compliance
# ==============================================================================


class StuntDisciplineEnum(str, Enum):
    """Primary physical stunt or practical SFX rigging discipline for a commercial scene (PM-FEAT-061)."""
    PRECISION_DRIVING = "precision_driving"
    WIRE_RIGGING_STUNT = "wire_rigging_stunt"
    TABLETOP_FLUID_RIG = "tabletop_fluid_rig"
    ATMOSPHERIC_WIND_HAZE = "atmospheric_wind_haze"
    PNEUMATIC_ESD_BENCH = "pneumatic_esd_bench"
    STRUCTURAL_WATER_WEATHER = "structural_water_weather"


class PracticalSfxTriggerModeEnum(str, Enum):
    """Synchronized firing/actuation protocol for on-set practical SFX cues (PM-FEAT-061)."""
    DMX_RELAY = "dmx_relay"
    SMPTE_TIMECODE_PULSE = "smpte_timecode_pulse"
    PNEUMATIC_SOLENOID = "pneumatic_solenoid"
    MANUAL_DEADMAN_SWITCH = "manual_deadman_switch"


class StuntPhysicsClearanceEnum(str, Enum):
    """Deterministic engineering physics clearance disposition for stunt & SFX rigging (PM-FEAT-061)."""
    PHYSICS_CLEARED = "physics_cleared"
    MARGINAL_REVIEW = "marginal_review"
    HOLD_RIGGING_VIOLATION = "hold_rigging_violation"


def _assert_finite_float(v: float) -> float:
    if isinstance(v, bool) or not math.isfinite(float(v)):
        raise ValueError("Float field must be finite (NaN/Inf prohibited)")
    return float(v)


class RiggingLoadSpec(BaseModel):
    """Individual overhead/wire/rigging load spec with ANSI E1.47 / OSHA WLL safety factor (PM-FEAT-061)."""
    rig_id: str
    scene_number: int = Field(..., ge=1)
    discipline: StuntDisciplineEnum
    rated_breaking_strength_kn: float
    dynamic_load_kg: float
    arrest_g_factor: float = 2.0
    wll_safety_factor: float
    wll_compliant: bool
    anchor_point_label: str
    notes: str = ""

    @field_validator("rated_breaking_strength_kn", "dynamic_load_kg", "arrest_g_factor", "wll_safety_factor")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _assert_finite_float(v)


class PracticalSfxCueSpec(BaseModel):
    """SMPTE-synchronized practical SFX cue (haze, wind, fluid, pneumatic, rain) with exclusion radius (PM-FEAT-061)."""
    cue_id: str
    scene_number: int = Field(..., ge=1)
    effect_type: str
    trigger_tc_smpte: str
    trigger_mode: PracticalSfxTriggerModeEnum
    sync_tolerance_ms: float
    haze_mg_m3: float = 0.0
    exclusion_radius_m: float = 3.0
    notes: str = ""

    @field_validator("sync_tolerance_ms", "haze_mg_m3", "exclusion_radius_m")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _assert_finite_float(v)


class SceneStuntSfxSpec(BaseModel):
    """Per-scene stunt physics, vehicle stopping distance, WLL safety factor & haze telemetry (PM-FEAT-061)."""
    scene_number: int = Field(..., ge=1)
    discipline: StuntDisciplineEnum
    vehicle_speed_kmh: float = 0.0
    surface_friction_mu: float = 0.7
    stopping_distance_m: float = 0.0
    perimeter_setback_m: float = 5.0
    wll_safety_factor: float = 12.0
    haze_mg_m3: float = 0.0
    sync_tolerance_ms: float = 12.0
    clearance_status: StuntPhysicsClearanceEnum
    stunt_sfx_token: str = ""
    notes: str = ""

    @field_validator(
        "vehicle_speed_kmh",
        "surface_friction_mu",
        "stopping_distance_m",
        "perimeter_setback_m",
        "wll_safety_factor",
        "haze_mg_m3",
        "sync_tolerance_ms",
    )
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _assert_finite_float(v)


class MasterStuntSfxManifest(BaseModel):
    """Master Stunt Rigging, Practical SFX Physics & WLL/OSHA Compliance Manifest (PM-FEAT-061)."""
    project_title: str
    commercial_domain: str
    storytelling_mode: str
    stunt_sfx_token: str
    rig_count: int = Field(..., ge=0)
    min_wll_safety_factor: float
    max_stopping_distance_m: float
    peak_haze_mg_m3: float
    max_sync_tolerance_ms: float = 12.0
    all_physics_cleared: bool
    requires_stunt_coi_rider: bool
    clearance_status: StuntPhysicsClearanceEnum
    scene_specs: List[SceneStuntSfxSpec] = Field(default_factory=list)
    rigging_loads: List[RiggingLoadSpec] = Field(default_factory=list)
    sfx_cues: List[PracticalSfxCueSpec] = Field(default_factory=list)
    compliance_notes: List[str] = Field(default_factory=list)

    @field_validator(
        "min_wll_safety_factor",
        "max_stopping_distance_m",
        "peak_haze_mg_m3",
        "max_sync_tolerance_ms",
    )
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _assert_finite_float(v)


# ==============================================================================
# PM-FEAT-062: Creative Attention, Visual Saliency & ABCD Hook-Retention Pre-Testing Engine
# ==============================================================================


class AttentionPlatformBenchmarkEnum(str, Enum):
    """Commercial media platform benchmark profile for attention & ABCD pre-testing (PM-FEAT-062)."""
    YOUTUBE_ABCD = "youtube_abcd"
    TIKTOK_REELS_9X16 = "tiktok_reels_9x16"
    CTV_LIVING_ROOM = "ctv_living_room"
    META_FEED_4X5 = "meta_feed_4x5"
    CINEMA_PREROLL = "cinema_preroll"


class SaliencyFocusZoneEnum(str, Enum):
    """Semantic focal zone category for predicted viewer gaze fixation (PM-FEAT-062)."""
    HERO_SKU_PACKSHOT = "hero_sku_packshot"
    TALENT_GAZE_FACE = "talent_gaze_face"
    KINETIC_ACTION_VECTOR = "kinetic_action_vector"
    TYPOGRAPHY_CTA_SUPER = "typography_cta_super"
    ARCHITECTURAL_VANISHING_POINT = "architectural_vanishing_point"


class AttentionPretestVerdictEnum(str, Enum):
    """Pre-test attention & hook-retention readiness verdict (PM-FEAT-062)."""
    PRETEST_CLEARED = "pretest_cleared"
    OPTIMIZE_HOOK_OR_CLUTTER = "optimize_hook_or_clutter"
    BLOCKED_LOW_ATTENTION = "blocked_low_attention"


class SaliencyFixationPointSpec(BaseModel):
    """Normalized (x, y) gaze fixation hotspot anchored to scene timecode and 9:16 safe zone (PM-FEAT-062)."""
    scene_number: int = Field(..., ge=1)
    timecode_smpte: str
    x_norm: float
    y_norm: float
    fixation_weight_pct: float
    zone: SaliencyFocusZoneEnum
    in_9x16_safe_zone: bool = True
    label: str = ""

    @field_validator("x_norm", "y_norm", "fixation_weight_pct")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _assert_finite_float(v)


class AbcdScorecardSpec(BaseModel):
    """YouTube/Commercial ABCD (Attract, Brand, Connect, Direct) creative effectiveness scorecard (PM-FEAT-062)."""
    attract_score: float
    brand_score: float
    connect_score: float
    direct_score: float
    composite_abcd_score: float
    brand_entry_sec: float
    first_3s_scroll_stop_pct: float

    @field_validator(
        "attract_score",
        "brand_score",
        "connect_score",
        "direct_score",
        "composite_abcd_score",
        "brand_entry_sec",
        "first_3s_scroll_stop_pct",
    )
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _assert_finite_float(v)


class SceneAttentionSaliencySpec(BaseModel):
    """Per-scene 3-second hook retention, brand fixation, clutter index & saccade continuity spec (PM-FEAT-062)."""
    scene_number: int = Field(..., ge=1)
    platform_benchmark: Union[AttentionPlatformBenchmarkEnum, str]
    hook_3s_score: float
    brand_fixation_pct: float
    cognitive_clutter_idx: float
    saccade_jump_norm: float
    focal_x_norm: float
    focal_y_norm: float
    primary_zone: SaliencyFocusZoneEnum
    audio_onset_sec: float = 0.25
    super_word_count: int = Field(default=3, ge=0)
    pretest_verdict: AttentionPretestVerdictEnum
    attention_saliency_token: str = ""
    notes: str = ""

    @field_validator(
        "hook_3s_score",
        "brand_fixation_pct",
        "cognitive_clutter_idx",
        "saccade_jump_norm",
        "focal_x_norm",
        "focal_y_norm",
        "audio_onset_sec",
    )
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _assert_finite_float(v)


class MasterAttentionSaliencyManifest(BaseModel):
    """Master Creative Attention, Visual Saliency & ABCD Hook-Retention Pre-Testing Manifest (PM-FEAT-062)."""
    project_title: str
    commercial_domain: str
    storytelling_mode: str
    platform_benchmark: Union[AttentionPlatformBenchmarkEnum, str]
    attention_saliency_token: str
    hook_3s_score: float
    mean_brand_fixation_pct: float
    max_cognitive_clutter_idx: float
    max_saccade_jump_norm: float
    abcd_scorecard: AbcdScorecardSpec
    pretest_verdict: AttentionPretestVerdictEnum
    all_attention_cleared: bool
    scene_specs: List[SceneAttentionSaliencySpec] = Field(default_factory=list)
    fixation_points: List[SaliencyFixationPointSpec] = Field(default_factory=list)
    optimization_notes: List[str] = Field(default_factory=list)

    @field_validator(
        "hook_3s_score",
        "mean_brand_fixation_pct",
        "max_cognitive_clutter_idx",
        "max_saccade_jump_norm",
    )
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _assert_finite_float(v)


# ==============================================================================
# PM-FEAT-063: Multi-Layer Storyboard Decomposition, Alpha Matte Integrity & Z-Plane Parallax Engine
# ==============================================================================


_ALLOWED_ANCHOR_SLOT_REFS = frozenset({"", "<image_1>", "<image_2>", "<image_3>"})
_APPROVED_2026_IMAGE_MODEL_IDS = frozenset({"gemini-3-pro-image"})


def _validate_finite_float(v: float) -> float:
    return _assert_finite_float(v)


def _validate_2026_image_model_ref(v: str) -> str:
    if not isinstance(v, str) or not v.strip():
        raise ValueError("image_model_ref must be a non-empty approved 2026 image model identifier ('gemini-3-pro-image').")
    cleaned = v.strip()
    from omni_director.config import validate_model_identifier

    validate_model_identifier(cleaned, "image_model_ref")
    if cleaned not in _APPROVED_2026_IMAGE_MODEL_IDS:
        raise ValueError(
            f"Unapproved image_model_ref '{cleaned}'. Must match strict 2026 Image Model Matrix "
            f"({sorted(_APPROVED_2026_IMAGE_MODEL_IDS)}); required 'gemini-3-pro-image'."
        )
    return cleaned


def _validate_anchor_slot_ref(v: str) -> str:
    cleaned = str(v or "").strip()
    if cleaned not in _ALLOWED_ANCHOR_SLOT_REFS:
        raise ValueError(
            f"Invalid anchor_slot_ref '{cleaned}'. Must be '' or one of '<image_1>', '<image_2>', '<image_3>'."
        )
    return cleaned


class StoryboardLayerRoleEnum(str, Enum):
    """Semantic compositing depth-plane role in a multi-layer storyboard stack (PM-FEAT-063)."""
    SKY_BACKDROP = "sky_backdrop"
    ENVIRONMENT_CLEANPLATE = "environment_cleanplate"
    HERO_SUBJECT_CUTOUT = "hero_subject_cutout"
    HERO_SKU_PROP_CUTOUT = "hero_sku_prop_cutout"
    ATMOSPHERE_GFX_FOREGROUND = "atmosphere_gfx_foreground"


class AlphaMatteModeEnum(str, Enum):
    """Alpha channel compositing & cleanplate extraction mode for storyboard cutouts (PM-FEAT-063)."""
    STRAIGHT_UNPREMULTIPLIED = "straight_unpremultiplied"
    PREMULTIPLIED_LINEAR = "premultiplied_linear"
    LUMA_KEY_CLEANPLATE = "luma_key_cleanplate"
    OPAQUE_PLATE = "opaque_plate"


class LayerSplitClearanceEnum(str, Enum):
    """Deterministic clearance disposition for multi-layer storyboard Z-planes & mattes (PM-FEAT-063)."""
    LAYERS_LOCKED = "layers_locked"
    EDGE_REVIEW_REQUIRED = "edge_review_required"
    HOLD_Z_OR_MATTE_VIOLATION = "hold_z_or_matte_violation"


class StoryboardLayerPlaneSpec(BaseModel):
    """Individual Z-depth plane with alpha edge integrity, parallax factor & SVG vector group metadata (PM-FEAT-063)."""
    layer_id: str
    scene_number: int = Field(..., ge=1)
    role: StoryboardLayerRoleEnum
    z_depth_m: float = Field(..., gt=0.1)
    parallax_factor: float = Field(..., ge=0.05, le=2.0)
    alpha_mode: AlphaMatteModeEnum
    edge_feather_px: float = Field(default=1.0, ge=0.0)
    halo_bleed_pct: float = Field(default=0.8, ge=0.0, le=100.0)
    alpha_edge_integrity_score: float = Field(default=92.0, ge=0.0, le=100.0)
    bbox_x_norm: float = Field(default=0.0, ge=0.0, le=1.0)
    bbox_y_norm: float = Field(default=0.0, ge=0.0, le=1.0)
    bbox_w_norm: float = Field(default=1.0, ge=0.0, le=1.0)
    bbox_h_norm: float = Field(default=1.0, ge=0.0, le=1.0)
    in_9x16_safe_zone: bool = True
    anchor_slot_ref: str = ""
    svg_group_id: str
    blend_mode: str = "normal"
    editable_vector_nodes: int = Field(default=12, ge=1)

    @field_validator(
        "z_depth_m",
        "parallax_factor",
        "edge_feather_px",
        "halo_bleed_pct",
        "alpha_edge_integrity_score",
        "bbox_x_norm",
        "bbox_y_norm",
        "bbox_w_norm",
        "bbox_h_norm",
    )
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)

    @field_validator("anchor_slot_ref")
    @classmethod
    def _validate_anchor_slot(cls, v: str) -> str:
        return _validate_anchor_slot_ref(v)


class SceneStoryboardLayerSplitSpec(BaseModel):
    """Per-scene decomposed multi-layer storyboard plate specification & Z-plane QA (PM-FEAT-063)."""
    scene_number: int = Field(..., ge=1)
    scene_title: str
    image_model_ref: str = "gemini-3-pro-image"
    layers: List[StoryboardLayerPlaneSpec] = Field(default_factory=list)
    z_monotonic_valid: bool = True
    min_z_separation_m: float = Field(default=0.5, ge=0.0)
    min_alpha_integrity_score: float = Field(default=92.0, ge=0.0, le=100.0)
    max_halo_bleed_pct: float = Field(default=1.0, ge=0.0, le=100.0)
    max_parallax_shift_pct: float = Field(default=4.5, ge=0.0)
    unique_anchor_slots_used: int = Field(default=0, ge=0, le=3)
    hero_cutout_9x16_cleared: bool = True
    clearance_status: LayerSplitClearanceEnum = LayerSplitClearanceEnum.LAYERS_LOCKED
    storyboard_layers_token: str = ""
    notes: str = ""

    @field_validator("image_model_ref")
    @classmethod
    def _validate_image_model(cls, v: str) -> str:
        return _validate_2026_image_model_ref(v)

    @field_validator(
        "min_z_separation_m",
        "min_alpha_integrity_score",
        "max_halo_bleed_pct",
        "max_parallax_shift_pct",
    )
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)


class MasterStoryboardLayersManifest(BaseModel):
    """Master Multi-Layer Storyboard Decomposition, Alpha Matte & Z-Plane Parallax Manifest (PM-FEAT-063)."""
    project_title: str
    manifest_version: str = Field(default_factory=lambda: __version__)
    domain_archetype: str = "general"
    storytelling_mode: str = "mode_a"
    image_model_ref: str = "gemini-3-pro-image"
    total_layers_count: int = Field(default=0, ge=0)
    min_alpha_integrity_score: float = Field(default=92.0, ge=0.0, le=100.0)
    max_halo_bleed_pct: float = Field(default=1.0, ge=0.0, le=100.0)
    max_parallax_shift_pct: float = Field(default=4.5, ge=0.0)
    all_z_planes_monotonic: bool = True
    all_anchor_ceilings_ok: bool = True
    all_layers_cleared: bool = True
    clearance_status: LayerSplitClearanceEnum = LayerSplitClearanceEnum.LAYERS_LOCKED
    scene_specs: List[SceneStoryboardLayerSplitSpec] = Field(default_factory=list)
    storyboard_layers_token: str = ""
    compliance_notes: List[str] = Field(default_factory=list)

    @field_validator("image_model_ref")
    @classmethod
    def _validate_image_model(cls, v: str) -> str:
        return _validate_2026_image_model_ref(v)

    @field_validator(
        "min_alpha_integrity_score",
        "max_halo_bleed_pct",
        "max_parallax_shift_pct",
    )
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)


# ==============================================================================
# PM-FEAT-064: Post-Production Critical-Path (CPM) Finishing Schedule, Suite Bookings & Air-Date Engine
# ==============================================================================


class PostSuiteTypeEnum(str, Enum):
    """Post-production finishing suite & approval bay classification (PM-FEAT-064)."""
    OFFLINE_EDIT_BAY = "offline_edit_bay"
    VFX_FARM_COMP = "vfx_farm_comp"
    COLOR_HDR_SUITE = "color_hdr_suite"
    ATMOS_MIX_STAGE = "atmos_mix_stage"
    ONLINE_CONFORM_QC = "online_conform_qc"
    LEGAL_CLEARCAST_GATE = "legal_clearcast_gate"
    TRAFFICKING_MASTERING = "trafficking_mastering"


class PostMilestoneStageEnum(str, Enum):
    """Canonical commercial post-production milestone DAG stage (PM-FEAT-064)."""
    INGEST_DAILIES = "ingest_dailies"
    OFFLINE_ASSEMBLY = "offline_assembly"
    DIRECTOR_CUT = "director_cut"
    AGENCY_CLIENT_CUT = "agency_client_cut"
    PICTURE_LOCK = "picture_lock"
    VFX_FINAL_DELIVERY = "vfx_final_delivery"
    COLOR_HDR_GRADE = "color_hdr_grade"
    SOUND_MIX_MNE = "sound_mix_mne"
    GRAPHICS_DCO_VERSIONING = "graphics_dco_versioning"
    ONLINE_CONFORM_QC = "online_conform_qc"
    CLEARCAST_LEGAL_APPROVAL = "clearcast_legal_approval"
    MASTER_TRAFFICKING_AIRDATE = "master_trafficking_airdate"


class PostScheduleStatusEnum(str, Enum):
    """Post-production air-date buffer & CPM schedule clearance status (PM-FEAT-064)."""
    ON_SCHEDULE = "on_schedule"
    TIGHT_FLOAT_WARN = "tight_float_warn"
    AIR_DATE_SLIP_HOLD = "air_date_slip_hold"


class PostTaskNodeSpec(BaseModel):
    """Single task node in the post-production CPM finishing dependency DAG (PM-FEAT-064)."""
    task_id: str
    stage: PostMilestoneStageEnum
    title: str
    suite_type: PostSuiteTypeEnum
    owner_role: str
    duration_hours: float = Field(..., gt=0.0)
    predecessor_ids: List[str] = Field(default_factory=list)
    early_start_h: float = Field(default=0.0, ge=0.0)
    early_finish_h: float = Field(default=0.0, ge=0.0)
    late_start_h: float = 0.0
    late_finish_h: float = 0.0
    slack_hours: float = Field(default=0.0, ge=0.0)
    is_critical: bool = False
    suite_rate_usd_per_hr: float = Field(default=0.0, ge=0.0)
    rush_multiplier: float = Field(default=1.0, ge=1.0)
    estimated_suite_cost_usd: float = Field(default=0.0, ge=0.0)
    linked_subsystem: str = ""

    @field_validator(
        "duration_hours",
        "early_start_h",
        "early_finish_h",
        "late_start_h",
        "late_finish_h",
        "slack_hours",
        "suite_rate_usd_per_hr",
        "rush_multiplier",
        "estimated_suite_cost_usd",
    )
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)


class ScenePostFinishingSpec(BaseModel):
    """Per-scene post-production finishing workload across VFX, color, audio & DCO graphics (PM-FEAT-064)."""
    scene_number: int = Field(..., ge=1)
    vfx_finishing_hours: float = Field(default=0.0, ge=0.0)
    color_grade_hours: float = Field(default=0.0, ge=0.0)
    audio_mix_hours: float = Field(default=0.0, ge=0.0)
    graphics_dco_hours: float = Field(default=0.0, ge=0.0)
    total_scene_post_hours: float = Field(default=0.0, ge=0.0)
    critical_bottleneck_dept: str = "vfx_farm_comp"
    rush_shift_required: bool = False
    post_schedule_token: str = ""

    @field_validator(
        "vfx_finishing_hours",
        "color_grade_hours",
        "audio_mix_hours",
        "graphics_dco_hours",
        "total_scene_post_hours",
    )
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)


class MasterPostScheduleCpmManifest(BaseModel):
    """Master Post-Production CPM Finishing Schedule, Suite Bookings & Air-Date Manifest (PM-FEAT-064)."""
    project_title: str
    manifest_version: str = Field(default_factory=lambda: __version__)
    domain_archetype: str = "general"
    storytelling_mode: str = "mode_a"
    shoot_wrap_iso: str
    target_air_date_iso: str
    target_window_hours: float = Field(..., gt=0.0)
    total_makespan_hours: float = Field(default=0.0, ge=0.0)
    air_date_buffer_hours: float = 0.0
    critical_path_task_ids: List[str] = Field(default_factory=list)
    critical_path_count: int = Field(default=0, ge=0)
    total_suite_cost_usd: float = Field(default=0.0, ge=0.0)
    rush_overtime_surcharge_usd: float = Field(default=0.0, ge=0.0)
    aicp_post_budget_usd: float = Field(default=0.0, ge=0.0)
    within_aicp_post_budget: bool = True
    schedule_status: PostScheduleStatusEnum = PostScheduleStatusEnum.ON_SCHEDULE
    all_milestones_cleared: bool = True
    tasks: List[PostTaskNodeSpec] = Field(default_factory=list)
    scene_specs: List[ScenePostFinishingSpec] = Field(default_factory=list)
    post_schedule_token: str = ""
    compliance_notes: List[str] = Field(default_factory=list)

    @field_validator(
        "target_window_hours",
        "total_makespan_hours",
        "air_date_buffer_hours",
        "total_suite_cost_usd",
        "rush_overtime_surcharge_usd",
        "aicp_post_budget_usd",
    )
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)


# PM-FEAT-065: Picture Car Fleet, Insert Trailer & Rolling Roadblock Logistics
class PictureCarClassEnum(str, Enum):
    PRECISION_HERO_VEHICLE = "PRECISION_HERO_VEHICLE"
    CAMERA_TRACKING_ARM_CAR = "CAMERA_TRACKING_ARM_CAR"
    LOW_LOADER_INSERT_TRAILER = "LOW_LOADER_INSERT_TRAILER"
    ELECTRIC_SILENT_TRACKING_RIG = "ELECTRIC_SILENT_TRACKING_RIG"
    STATIC_STUDIO_TURNTABLE = "STATIC_STUDIO_TURNTABLE"
    STUNT_SAFETY_CHASE_UNIT = "STUNT_SAFETY_CHASE_UNIT"

class RollingRoadblockStatusEnum(str, Enum):
    CLEARED = "CLEARED"
    CONDITIONAL_ESCORT = "CONDITIONAL_ESCORT"
    REJECTED = "REJECTED"

class TowingPayloadSpec(BaseModel):
    tow_vehicle_model: str
    trailer_type: str
    payload_kg: float = Field(ge=0.0)
    tow_rating_kg: float = Field(gt=0.0)
    gross_combined_weight_kg: float = Field(ge=0.0)
    base_friction_mu: float = Field(gt=0.0, le=1.5)
    effective_friction_mu: float = Field(ge=0.0, le=1.5)
    tongue_weight_pct: float = Field(ge=0.0, le=100.0)
    drawbar_safety_factor: float = Field(ge=0.0)

    @field_validator("payload_kg", "tow_rating_kg", "gross_combined_weight_kg", "base_friction_mu", "effective_friction_mu", "tongue_weight_pct", "drawbar_safety_factor")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)

class RollingRoadblockItcSpec(BaseModel):
    itc_required: bool = False
    permit_authority: str = "Local Film Office / Highway Patrol"
    escort_motor_units: int = Field(default=0, ge=0)
    lockup_window_minutes: float = Field(default=0.0, ge=0.0)
    closure_corridor_km: float = Field(default=0.0, ge=0.0)
    itc_radio_channel: str = "CH-14 ITC / Safety"
    clearance_status: RollingRoadblockStatusEnum = RollingRoadblockStatusEnum.CLEARED

    @field_validator("lockup_window_minutes", "closure_corridor_km")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)

class SceneConvoySpec(BaseModel):
    scene_index: int = Field(ge=1)
    picture_car_class: PictureCarClassEnum
    is_static_lockoff: bool = False
    convoy_speed_mps: float = Field(ge=0.0)
    reaction_time_sec: float = Field(default=0.75, gt=0.0)
    effective_friction_mu: float = Field(ge=0.0, le=1.5)
    braking_distance_m: float = Field(ge=0.0)
    min_safe_convoy_gap_m: float = Field(ge=0.0)
    planned_convoy_gap_m: float = Field(ge=0.0)
    mode_b_continuous_lock: bool = False
    towing_payload: TowingPayloadSpec
    clearance_status: RollingRoadblockStatusEnum = RollingRoadblockStatusEnum.CLEARED
    prompt_token: str = ""

    @field_validator("convoy_speed_mps", "reaction_time_sec", "effective_friction_mu", "braking_distance_m", "min_safe_convoy_gap_m", "planned_convoy_gap_m")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)

class MasterPictureCarManifest(BaseModel):
    picture_car_token: str
    domain_archetype: str
    storytelling_mode: str = "A"
    fleet_unit_count: int = Field(default=1, ge=0)
    convoy_max_speed_mps: float = Field(default=0.0, ge=0.0)
    max_braking_distance_m: float = Field(default=0.0, ge=0.0)
    trailer_payload_kg: float = Field(default=0.0, ge=0.0)
    min_effective_mu: float = Field(default=0.75, ge=0.0, le=1.5)
    itc_clearance_passed: bool = True
    picture_car_cleared: bool = True
    clearance_status: RollingRoadblockStatusEnum = RollingRoadblockStatusEnum.CLEARED
    roadblock_itc: RollingRoadblockItcSpec
    scene_specs: List[SceneConvoySpec] = Field(default_factory=list)
    violations: List[str] = Field(default_factory=list)
    notes: str = ""

    @field_validator("convoy_max_speed_mps", "max_braking_distance_m", "trailer_payload_kg", "min_effective_mu")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)

# PM-FEAT-066: Volumetric LiDAR Scanning, Photogrammetry & Digital Double Acquisition
class ScanModalityEnum(str, Enum):
    TERRESTRIAL_LIDAR_BLK360 = "TERRESTRIAL_LIDAR_BLK360"
    AERIAL_UAV_LIDAR = "AERIAL_UAV_LIDAR"
    CROSS_POLARIZED_PHOTOGRAMMETRY = "CROSS_POLARIZED_PHOTOGRAMMETRY"
    LIGHTSTAGE_4D_DIGITAL_DOUBLE = "LIGHTSTAGE_4D_DIGITAL_DOUBLE"
    HANDHELD_STRUCTURED_LIGHT = "HANDHELD_STRUCTURED_LIGHT"

class VolumetricScanStatusEnum(str, Enum):
    CLEARED = "CLEARED"
    RESCAN_REQUIRED = "RESCAN_REQUIRED"
    REJECTED = "REJECTED"

class LidarPulseSpec(BaseModel):
    scanner_model: str = "Leica RTC360 / BLK360 G2"
    laser_pulse_rate_hz: float = Field(ge=0.0)
    scan_duration_s: float = Field(gt=0.0)
    scan_area_m2: float = Field(gt=0.0)
    surface_reflectivity_albedo: float = Field(ge=0.0, le=1.0)
    point_cloud_density_m2: float = Field(ge=0.0)
    registration_rmse_mm: float = Field(ge=0.0)

    @field_validator("laser_pulse_rate_hz", "scan_duration_s", "scan_area_m2", "surface_reflectivity_albedo", "point_cloud_density_m2", "registration_rmse_mm")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)

class PhotogrammetryOverlapSpec(BaseModel):
    camera_rig_count: int = Field(default=1, ge=1)
    forward_overlap_pct: float = Field(ge=0.0, le=100.0)
    side_overlap_pct: float = Field(ge=0.0, le=100.0)
    cross_polarized_enabled: bool = True
    specular_suppression_pct: float = Field(ge=0.0, le=100.0)
    ground_sampling_distance_mm: float = Field(gt=0.0)

    @field_validator("forward_overlap_pct", "side_overlap_pct", "specular_suppression_pct", "ground_sampling_distance_mm")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)

class DigitalDoubleSpec(BaseModel):
    subject_id: str
    subject_name: str
    capture_modality: ScanModalityEnum = ScanModalityEnum.LIGHTSTAGE_4D_DIGITAL_DOUBLE
    rig_camera_count: int = Field(default=64, ge=1)
    albedo_bit_depth: int = Field(default=16, ge=8)
    blendshape_count: int = Field(default=72, ge=0)
    consent_linked: bool = True

class SceneVolumetricScanSpec(BaseModel):
    scene_index: int = Field(ge=1)
    scan_modality: ScanModalityEnum
    lidar_pulse: LidarPulseSpec
    photogrammetry: PhotogrammetryOverlapSpec
    digital_doubles: List[DigitalDoubleSpec] = Field(default_factory=list)
    vfx_matchmove_linked: bool = True
    usd_stage_aligned: bool = True
    clearance_status: VolumetricScanStatusEnum = VolumetricScanStatusEnum.CLEARED
    prompt_token: str = ""

class MasterVolumetricScanManifest(BaseModel):
    volumetric_scan_token: str
    domain_archetype: str
    storytelling_mode: str = "A"
    total_scan_stations: int = Field(default=1, ge=0)
    lidar_mean_density_m2: float = Field(default=0.0, ge=0.0)
    photogrammetry_overlap_pct: float = Field(default=80.0, ge=0.0, le=100.0)
    lidar_max_rmse_mm: float = Field(default=1.2, ge=0.0)
    digital_doubles_count: int = Field(default=0, ge=0)
    cross_polarized_verified: bool = True
    volumetric_scan_cleared: bool = True
    clearance_status: VolumetricScanStatusEnum = VolumetricScanStatusEnum.CLEARED
    scene_specs: List[SceneVolumetricScanSpec] = Field(default_factory=list)
    violations: List[str] = Field(default_factory=list)
    notes: str = ""

    @field_validator("lidar_mean_density_m2", "photogrammetry_overlap_pct", "lidar_max_rmse_mm")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)

# PM-FEAT-067: Underwater Cinematography & Marine Logistics Engine
class WaterBodyTypeEnum(str, Enum):
    SPLASH_TROUGH_WADING = "splash_trough_wading"
    TABLETOP_MACRO_IMMERSION = "tabletop_macro_immersion"
    HEATED_STUDIO_TANK = "heated_studio_tank"
    OPEN_OCEAN_OFFSHORE = "open_ocean_offshore"
    INGRESS_TEST_CHAMBER = "ingress_test_chamber"
    REFLECTING_POOL_SKIM = "reflecting_pool_skim"

class UnderwaterHousingTypeEnum(str, Enum):
    HYDROFLEX_SUBMERSIBLE_RIG = "hydroflex_submersible_rig"
    NAUTICAM_CINEMA_DOME = "nauticam_cinema_dome"
    SPLASH_BAG_SURFACE_HOUSING = "splash_bag_surface_housing"
    BOROSILICATE_LAB_PORT = "borosilicate_lab_port"
    MACRO_SUBMERSIBLE_PROBE = "macro_submersible_probe"

class DiveSafetyClearanceEnum(str, Enum):
    CLEARED = "cleared"
    SAFETY_TETHER_REQUIRED = "safety_tether_required"
    DECOMPRESSION_RESTRICTED = "decompression_restricted"
    CURRENT_HOLD = "current_hold"
    REJECTED = "rejected"

class UnderwaterOpticsSpec(BaseModel):
    housing_type: UnderwaterHousingTypeEnum = UnderwaterHousingTypeEnum.SPLASH_BAG_SURFACE_HOUSING
    housing_model: str = "Splash Bag / Rain Spinner IP67"
    port_type: str = "splash_shield"
    water_refraction_index: float = Field(default=1.333, ge=1.0, le=2.0)
    attenuation_alpha_m_inv: float = Field(default=0.05, ge=0.0)
    light_transmission_pct: float = Field(default=98.0, ge=0.0, le=100.0)
    red_channel_loss_pct: float = Field(default=5.0, ge=0.0, le=100.0)
    red_compensation_stops: float = Field(default=0.0, ge=0.0)

    @field_validator("water_refraction_index", "attenuation_alpha_m_inv", "light_transmission_pct", "red_channel_loss_pct", "red_compensation_stops", mode="after")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)

class DiveLogisticsSpec(BaseModel):
    target_depth_m: float = Field(default=0.0, ge=0.0)
    housing_depth_rating_m: float = Field(default=5.0, gt=0.0)
    hydrostatic_pressure_bar: float = Field(default=1.013, ge=0.0)
    water_density_kg_m3: float = Field(default=1000.0, ge=900.0, le=1100.0)
    bottom_time_minutes: float = Field(default=0.0, ge=0.0)
    no_decompression_limit_min: float = Field(default=120.0, ge=0.0)
    water_temp_c: float = Field(default=22.0, ge=-2.0, le=45.0)
    current_speed_knots: float = Field(default=0.0, ge=0.0)
    vessel_required: bool = False
    support_vessels_count: int = Field(default=0, ge=0)
    safety_diver_ratio: float = Field(default=1.0, ge=0.0)
    dive_team_count: int = Field(default=0, ge=0)

    @field_validator("target_depth_m", "housing_depth_rating_m", "hydrostatic_pressure_bar", "water_density_kg_m3", "bottom_time_minutes", "no_decompression_limit_min", "water_temp_c", "current_speed_knots", "safety_diver_ratio", mode="after")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)

class SceneUnderwaterSpec(BaseModel):
    scene_index: int = Field(ge=1)
    water_body_type: WaterBodyTypeEnum = WaterBodyTypeEnum.SPLASH_TROUGH_WADING
    is_submerged: bool = False
    optics: UnderwaterOpticsSpec = Field(default_factory=UnderwaterOpticsSpec)
    dive_logistics: DiveLogisticsSpec = Field(default_factory=DiveLogisticsSpec)
    clearance_status: DiveSafetyClearanceEnum = DiveSafetyClearanceEnum.CLEARED
    prompt_token: str = ""
    violations: List[str] = Field(default_factory=list)

class MasterUnderwaterMarineManifest(BaseModel):
    underwater_marine_token: str = "UM-DEFAULT"
    domain_archetype: str = "general"
    storytelling_mode: str = "A"
    water_body_type: WaterBodyTypeEnum = WaterBodyTypeEnum.SPLASH_TROUGH_WADING
    max_depth_m: float = Field(default=0.0, ge=0.0)
    housing_depth_rating_m: float = Field(default=5.0, gt=0.0)
    max_hydrostatic_pressure_bar: float = Field(default=1.013, ge=0.0)
    water_attenuation_alpha: float = Field(default=0.05, ge=0.0)
    min_light_transmission_pct: float = Field(default=98.0, ge=0.0, le=100.0)
    red_compensation_stops: float = Field(default=0.0, ge=0.0)
    dive_team_count: int = Field(default=0, ge=0)
    vessel_required: bool = False
    open_safety_holds: int = Field(default=0, ge=0)
    underwater_marine_cleared: bool = True
    clearance_status: DiveSafetyClearanceEnum = DiveSafetyClearanceEnum.CLEARED
    scene_specs: List[SceneUnderwaterSpec] = Field(default_factory=list)
    violations: List[str] = Field(default_factory=list)
    notes: str = ""

    @field_validator("max_depth_m", "housing_depth_rating_m", "max_hydrostatic_pressure_bar", "water_attenuation_alpha", "min_light_transmission_pct", "red_compensation_stops", mode="after")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)

# PM-FEAT-068: Meteorological Tracking & Atmospheric Magic-Hour Forecasting Engine
class AtmosphericConditionEnum(str, Enum):
    LED_VOLUME_VIRTUAL_SUN = "led_volume_virtual_sun"
    CLEAR_ARID = "clear_arid"
    MARITIME_HAZE = "maritime_haze"
    SCATTERED_GOLDEN_CLOUDS = "scattered_golden_clouds"
    OVERCAST_DIFFUSED = "overcast_diffused"
    FRONTAL_PRECIPITATION = "frontal_precipitation"
    STORM_CELL_RESTRICTED = "storm_cell_restricted"

class MagicHourPhaseEnum(str, Enum):
    STUDIO_CONTROLLED = "studio_controlled"
    CIVIL_DAWN_BLUE_HOUR = "civil_dawn_blue_hour"
    SUNRISE_GOLDEN_HOUR = "sunrise_golden_hour"
    DIRECT_DAYLIGHT = "direct_daylight"
    SUNSET_GOLDEN_HOUR = "sunset_golden_hour"
    CIVIL_DUSK_BLUE_HOUR = "civil_dusk_blue_hour"
    ASTRONOMICAL_NIGHT = "astronomical_night"

class WeatherCoverActionEnum(str, Enum):
    EXTERIOR_CLEARED = "exterior_cleared"
    STUDIO_LOCKED = "studio_locked"
    MONITOR_LIGHTNING_RADAR = "monitor_lightning_radar"
    PREPARE_COVER_STAGE = "prepare_cover_stage"
    EVACUATE_TO_COVER_SET = "evacuate_to_cover_set"

class MicroclimateReadingSpec(BaseModel):
    barometric_pressure_hpa: float = Field(default=1013.25, ge=850.0, le=1100.0)
    pressure_trend_hpa_per_h: float = 0.0
    ambient_temp_c: float = Field(default=21.0, ge=-40.0, le=60.0)
    relative_humidity_pct: float = Field(default=45.0, ge=0.0, le=100.0)
    dew_point_c: float = Field(default=8.6, ge=-50.0, le=50.0)
    condensation_risk: bool = False
    wind_speed_mps: float = Field(default=0.0, ge=0.0)
    wind_gust_mps: float = Field(default=0.0, ge=0.0)
    cloud_cover_octas: float = Field(default=0.0, ge=0.0, le=8.0)
    precipitation_prob_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    wet_down_tankers_count: int = Field(default=0, ge=0)
    rain_towers_lpm: float = Field(default=0.0, ge=0.0)

    @field_validator("barometric_pressure_hpa", "pressure_trend_hpa_per_h", "ambient_temp_c", "relative_humidity_pct", "dew_point_c", "wind_speed_mps", "wind_gust_mps", "cloud_cover_octas", "precipitation_prob_pct", "rain_towers_lpm", mode="after")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)

class MagicHourWindowSpec(BaseModel):
    phase: MagicHourPhaseEnum = MagicHourPhaseEnum.STUDIO_CONTROLLED
    solar_elevation_deg: float = Field(default=14.0, ge=-90.0, le=90.0)
    solar_azimuth_deg: float = Field(default=240.0, ge=0.0, le=360.0)
    window_start_smpte: str = "01:00:00:00"
    window_duration_minutes: float = Field(default=35.0, ge=0.0)
    effective_cct_kelvin: float = Field(default=3200.0, ge=1800.0, le=15000.0)
    cct_drift_kelvin_per_sec: float = Field(default=0.0, ge=0.0)
    aerosol_optical_depth: float = Field(default=0.12, ge=0.0, le=5.0)
    lux_attenuation_factor: float = Field(default=0.95, ge=0.0, le=1.0)
    estimated_lux: float = Field(default=12000.0, ge=0.0)

    @field_validator("solar_elevation_deg", "solar_azimuth_deg", "window_duration_minutes", "effective_cct_kelvin", "cct_drift_kelvin_per_sec", "aerosol_optical_depth", "lux_attenuation_factor", "estimated_lux", mode="after")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)

class SceneMeteorologicalSpec(BaseModel):
    scene_index: int = Field(ge=1)
    is_exterior: bool = False
    solar_simulation_type: str = "LED_VOLUME_VIRTUAL_SUN"
    condition: AtmosphericConditionEnum = AtmosphericConditionEnum.LED_VOLUME_VIRTUAL_SUN
    microclimate: MicroclimateReadingSpec = Field(default_factory=MicroclimateReadingSpec)
    magic_hour: MagicHourWindowSpec = Field(default_factory=MagicHourWindowSpec)
    weather_action: WeatherCoverActionEnum = WeatherCoverActionEnum.STUDIO_LOCKED
    cover_set_standby: bool = False
    prompt_token: str = ""
    violations: List[str] = Field(default_factory=list)

class MasterMeteorologicalManifest(BaseModel):
    meteorological_token: str = "MF-DEFAULT"
    domain_archetype: str = "general"
    storytelling_mode: str = "A"
    primary_condition: AtmosphericConditionEnum = AtmosphericConditionEnum.LED_VOLUME_VIRTUAL_SUN
    solar_simulation_type: str = "LED_VOLUME_VIRTUAL_SUN"
    solar_elevation_deg: float = Field(default=14.0, ge=-90.0, le=90.0)
    cloud_cover_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    magic_hour_duration_min: float = Field(default=35.0, ge=0.0)
    effective_cct_kelvin: float = Field(default=3200.0, ge=1800.0, le=15000.0)
    max_wind_gust_mps: float = Field(default=0.0, ge=0.0)
    weather_delay_risk_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    lightning_strike_risk: bool = False
    weather_go_no_go: str = "GO"
    meteorological_cleared: bool = True
    weather_action: WeatherCoverActionEnum = WeatherCoverActionEnum.STUDIO_LOCKED
    scene_specs: List[SceneMeteorologicalSpec] = Field(default_factory=list)
    violations: List[str] = Field(default_factory=list)
    notes: str = ""

    @field_validator("solar_elevation_deg", "cloud_cover_pct", "magic_hour_duration_min", "effective_cct_kelvin", "max_wind_gust_mps", "weather_delay_risk_pct", mode="after")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _validate_finite_float(v)


def _validate_strict_finite_float(v: Any) -> float:
    """Fail-closed pre-coercion finite float validator rejecting bool, None, NaN, and +/-Inf."""
    if isinstance(v, bool) or v is None:
        raise ValueError("Float field must be a finite numeric value (bool/None/NaN/Inf prohibited)")
    try:
        f = float(v)
    except (TypeError, ValueError) as exc:
        raise ValueError("Float field must be a finite numeric value") from exc
    if not math.isfinite(f):
        raise ValueError("Float field must be finite (NaN/Inf prohibited)")
    return f


# PM-FEAT-069: On-Set RF Spectrum Coordination, IMD3 Collision Analysis & Genlock/PTP Sync Engine
class RfBandClassEnum(str, Enum):
    UHF_TV_470_608 = "uhf_tv_470_608"
    UHF_941_STL = "uhf_941_stl"
    DECT_1920 = "dect_1920"
    ISM_2400_FIZ = "ism_2400_fiz"
    UNII_5GHZ_VIDEO = "unii_5ghz_video"
    UNII_6GHZ_VIDEO = "unii_6ghz_video"


class GenlockSyncSourceEnum(str, Enum):
    PTP_IEEE1588_ST2059 = "ptp_ieee1588_st2059"
    TRI_LEVEL_BB_MASTER = "tri_level_bb_master"
    AMBIENT_LOCKIT_TCXO = "ambient_lockit_tcxo"
    FREE_RUN_INTERNAL = "free_run_internal"


class RfClearanceStatusEnum(str, Enum):
    CLEARED = "cleared"
    IMD3_COLLISION_HOLD = "imd3_collision_hold"
    MARGIN_DEGRADED_WARN = "margin_degraded_warn"
    FCC_PROHIBITED_BAND_HOLD = "fcc_prohibited_band_hold"
    GENLOCK_DRIFT_HOLD = "genlock_drift_hold"


class RfChannelAssignmentSpec(BaseModel):
    channel_id: str = "RF-CH-01"
    department: str = "Sound"
    device_role: str = "Talent Lav TX"
    band_class: RfBandClassEnum = RfBandClassEnum.UHF_TV_470_608
    frequency_mhz: float = Field(default=512.125, gt=0.0, le=7125.0)
    bandwidth_khz: float = Field(default=200.0, gt=0.0)
    tx_power_mw: float = Field(default=50.0, gt=0.0)
    distance_m: float = Field(default=25.0, ge=0.0)
    wall_loss_db: float = Field(default=0.0, ge=0.0)
    tx_gain_dbi: float = 0.0
    rx_gain_dbi: float = 3.0
    noise_floor_dbm: float = -95.0
    min_snr_db: float = Field(default=20.0, ge=0.0)
    fade_margin_db: float = 25.0
    fcc_part74_legal: bool = True
    imd3_conflict: bool = False
    notes: str = ""

    @field_validator(
        "frequency_mhz",
        "bandwidth_khz",
        "tx_power_mw",
        "distance_m",
        "wall_loss_db",
        "tx_gain_dbi",
        "rx_gain_dbi",
        "noise_floor_dbm",
        "min_snr_db",
        "fade_margin_db",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class GenlockClockSpec(BaseModel):
    sync_source: GenlockSyncSourceEnum = GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER
    master_clock_id: str = "CLK-MASTER-01"
    reference_fps: float = Field(default=24.0, gt=0.0)
    ppm_drift: float = Field(default=0.05, ge=0.0)
    shoot_hours: float = Field(default=10.0, ge=0.0)
    projected_drift_frames: float = Field(default=0.0432, ge=0.0)
    ptp_domain_number: int = Field(default=127, ge=0, le=255)
    st2059_locked: bool = True
    cameras_synced: int = Field(default=2, ge=1)
    word_clock_hz: int = Field(default=48000, ge=8000)
    notes: str = ""

    @field_validator("reference_fps", "ppm_drift", "shoot_hours", "projected_drift_frames", mode="before")
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("word_clock_hz", mode="before")
    @classmethod
    def _validate_word_clock_hz(cls, v: Any) -> int:
        if isinstance(v, bool) or v is None:
            raise ValueError("word_clock_hz must be an integer >= 8000 (bool/None prohibited)")
        return int(v)


class SceneRfSpectrumSpec(BaseModel):
    scene_index: int = Field(ge=1)
    channels: List[RfChannelAssignmentSpec] = Field(default_factory=list)
    genlock: GenlockClockSpec = Field(default_factory=GenlockClockSpec)
    min_fade_margin_db: float = 25.0
    imd3_collisions_count: int = Field(default=0, ge=0)
    imd3_collision_details: List[str] = Field(default_factory=list)
    fcc_band_compliant: bool = True
    projected_drift_frames: float = Field(default=0.0432, ge=0.0)
    clearance_status: RfClearanceStatusEnum = RfClearanceStatusEnum.CLEARED
    prompt_token: str = ""
    violations: List[str] = Field(default_factory=list)

    @field_validator("min_fade_margin_db", "projected_drift_frames", mode="before")
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @property
    def imd3_collision_count(self) -> int:
        return self.imd3_collisions_count


class MasterRfSpectrumManifest(BaseModel):
    rf_spectrum_token: str = "RF-DEFAULT"
    domain_archetype: str = "general"
    storytelling_mode: str = "A"
    total_rf_channels: int = Field(default=0, ge=0)
    min_fade_margin_db: float = 25.0
    imd3_collisions_count: int = Field(default=0, ge=0)
    fcc_band_compliant: bool = True
    sync_source: GenlockSyncSourceEnum = GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER
    max_projected_drift_frames: float = Field(default=0.0432, ge=0.0)
    word_clock_hz: int = Field(default=48000, ge=8000)
    open_rf_holds: int = Field(default=0, ge=0)
    rf_spectrum_cleared: bool = True
    clearance_status: RfClearanceStatusEnum = RfClearanceStatusEnum.CLEARED
    scene_specs: List[SceneRfSpectrumSpec] = Field(default_factory=list)
    violations: List[str] = Field(default_factory=list)
    notes: str = ""

    @field_validator("min_fade_margin_db", "max_projected_drift_frames", mode="before")
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("word_clock_hz", mode="before")
    @classmethod
    def _validate_word_clock_hz(cls, v: Any) -> int:
        if isinstance(v, bool) or v is None:
            raise ValueError("word_clock_hz must be an integer >= 8000 (bool/None prohibited)")
        return int(v)

    @property
    def imd3_collision_count(self) -> int:
        return self.imd3_collisions_count

    @property
    def max_genlock_drift_frames(self) -> float:
        return self.max_projected_drift_frames


# PM-FEAT-070: Motion Capture Volume Calibration, Skeletal Retargeting & Facial Rig Pipeline
class MocapModalityEnum(str, Enum):
    OPTICAL_ACTIVE_VICON = "optical_active_vicon"
    OPTICAL_PASSIVE_OPTITRACK = "optical_passive_optitrack"
    INERTIAL_IMU_XSENS = "inertial_imu_xsens"
    HYBRID_OPTICAL_IMU = "hybrid_optical_imu"
    MARKERLESS_DEPTH_VOLUMETRIC = "markerless_depth_volumetric"


class FacialRigStandardEnum(str, Enum):
    ARKIT_52_BLENDSHAPES = "arkit_52_blendshapes"
    FACS_72_ACTION_UNITS = "facs_72_action_units"
    METAHUMAN_DNA_4D = "metahuman_dna_4d"
    NONE_BODY_ONLY = "none_body_only"


class MocapClearanceStatusEnum(str, Enum):
    CLEARED = "cleared"
    RMSE_CALIBRATION_HOLD = "rmse_calibration_hold"
    FOOT_SKATE_WARN = "foot_skate_warn"
    NYQUIST_FPS_HOLD = "nyquist_fps_hold"
    HMC_ERGONOMIC_HOLD = "hmc_ergonomic_hold"
    CONSENT_HOLD = "consent_hold"


class MocapVolumeGeometrySpec(BaseModel):
    modality: MocapModalityEnum = MocapModalityEnum.OPTICAL_ACTIVE_VICON
    volume_length_m: float = Field(default=12.0, gt=0.0)
    volume_width_m: float = Field(default=10.0, gt=0.0)
    volume_height_m: float = Field(default=5.0, gt=0.0)
    camera_count: int = Field(default=24, ge=1)
    min_visible_cams: int = Field(default=6, ge=0)
    capture_fps: int = Field(default=120, ge=1)
    editorial_fps: int = Field(default=24, ge=1)
    peak_motion_hz: float = Field(default=15.0, ge=0.0)
    pixel_err_px: float = Field(default=0.12, ge=0.0)
    mean_cam_dist_mm: float = Field(default=5500.0, gt=0.0)
    focal_length_px: float = Field(default=1800.0, gt=0.0)
    triangulation_rmse_mm: float = Field(default=0.15, ge=0.0)
    nyquist_compliant: bool = True
    fps_divisible_by_editorial: bool = True
    notes: str = ""

    @field_validator(
        "volume_length_m",
        "volume_width_m",
        "volume_height_m",
        "peak_motion_hz",
        "pixel_err_px",
        "mean_cam_dist_mm",
        "focal_length_px",
        "triangulation_rmse_mm",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class SkeletalRetargetSpec(BaseModel):
    performer_id: str = "PERF-01"
    performer_name: str = "Lead Performance Artist"
    skeleton_hierarchy_root: str = "Hips"
    joint_count: int = Field(default=53, ge=1)
    actor_height_cm: float = Field(default=178.0, gt=0.0)
    target_height_cm: float = Field(default=182.0, gt=0.0)
    sliding_vel_mm_s: float = Field(default=48.0, ge=0.0)
    foot_skate_mm_per_frame: float = Field(default=0.41, ge=0.0)
    facial_rig_standard: FacialRigStandardEnum = FacialRigStandardEnum.FACS_72_ACTION_UNITS
    hmc_mounted: bool = True
    hmc_mass_kg: float = Field(default=0.35, ge=0.0)
    hmc_boom_arm_m: float = Field(default=0.18, ge=0.0)
    hmc_cervical_torque_nm: float = Field(default=0.62, ge=0.0)
    biometric_consent_verified: bool = True
    notes: str = ""

    @field_validator(
        "actor_height_cm",
        "target_height_cm",
        "sliding_vel_mm_s",
        "foot_skate_mm_per_frame",
        "hmc_mass_kg",
        "hmc_boom_arm_m",
        "hmc_cervical_torque_nm",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @property
    def hmc_torque_nm(self) -> float:
        return self.hmc_cervical_torque_nm


class SceneMocapCaptureSpec(BaseModel):
    scene_index: int = Field(ge=1)
    volume_geometry: MocapVolumeGeometrySpec = Field(default_factory=MocapVolumeGeometrySpec)
    retarget_specs: List[SkeletalRetargetSpec] = Field(default_factory=list)
    triangulation_rmse_mm: float = Field(default=0.15, ge=0.0)
    max_foot_skate_mm_per_frame: float = Field(default=0.41, ge=0.0)
    max_hmc_torque_nm: float = Field(default=0.62, ge=0.0)
    capture_fps: int = Field(default=120, ge=1)
    all_biometric_consents_verified: bool = True
    clearance_status: MocapClearanceStatusEnum = MocapClearanceStatusEnum.CLEARED
    prompt_token: str = ""
    violations: List[str] = Field(default_factory=list)

    @field_validator("triangulation_rmse_mm", "max_foot_skate_mm_per_frame", "max_hmc_torque_nm", mode="before")
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @property
    def volume(self) -> MocapVolumeGeometrySpec:
        return self.volume_geometry

    @property
    def retarget_rigs(self) -> List[SkeletalRetargetSpec]:
        return self.retarget_specs


class MasterMocapCaptureManifest(BaseModel):
    mocap_volume_token: str = "MC-DEFAULT"
    domain_archetype: str = "general"
    storytelling_mode: str = "A"
    primary_modality: MocapModalityEnum = MocapModalityEnum.OPTICAL_ACTIVE_VICON
    primary_facial_rig: FacialRigStandardEnum = FacialRigStandardEnum.FACS_72_ACTION_UNITS
    total_cameras: int = Field(default=24, ge=0)
    capture_fps: int = Field(default=120, ge=1)
    max_triangulation_rmse_mm: float = Field(default=0.15, ge=0.0)
    max_foot_skate_mm_per_frame: float = Field(default=0.41, ge=0.0)
    max_hmc_torque_nm: float = Field(default=0.62, ge=0.0)
    all_biometric_consents_verified: bool = True
    open_mocap_holds: int = Field(default=0, ge=0)
    mocap_capture_cleared: bool = True
    clearance_status: MocapClearanceStatusEnum = MocapClearanceStatusEnum.CLEARED
    scene_specs: List[SceneMocapCaptureSpec] = Field(default_factory=list)
    violations: List[str] = Field(default_factory=list)
    notes: str = ""

    @field_validator("max_triangulation_rmse_mm", "max_foot_skate_mm_per_frame", "max_hmc_torque_nm", mode="before")
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @property
    def total_mocap_cameras(self) -> int:
        return self.total_cameras

    @property
    def mocap_volume_cleared(self) -> bool:
        return self.mocap_capture_cleared


def _validate_strict_int(v: Any) -> int:
    """Fail-closed pre-coercion integer validator rejecting bool, None, NaN, +/-Inf, and fractional floats."""
    if isinstance(v, bool) or v is None:
        raise ValueError("Integer field must be a valid integer (bool/None prohibited)")
    if isinstance(v, int):
        return v
    try:
        f = float(v)
    except (TypeError, ValueError) as exc:
        raise ValueError("Integer field must be a valid integer") from exc
    if not math.isfinite(f) or abs(f - round(f)) > 1e-6:
        raise ValueError("Integer field must be a finite whole integer")
    return int(round(f))


# PM-FEAT-071: High-Speed Tabletop Cinematography, Macro Bellows Optics & Flicker/Thermal Safety Engine
class HighSpeedCameraSystemEnum(str, Enum):
    PHANTOM_FLEX4K = "phantom_flex4k"
    PHANTOM_VEO4K = "phantom_veo4k"
    PHANTOM_TMV_7510 = "phantom_tmv_7510"
    SONY_VENICE2_HFR = "sony_venice2_hfr"
    ARRI_ALEXA35_HFR = "arri_alexa35_hfr"


class LightingBallastTypeEnum(str, Enum):
    DC_FLICKER_FREE_LED = "dc_flicker_free_led"
    HIGH_SPEED_HMI_1000HZ = "high_speed_hmi_1000hz"
    TUNGSTEN_CONTINUOUS = "tungsten_continuous"
    AC_MAGNETIC_60HZ = "ac_magnetic_60hz"
    LOW_FREQ_PWM_LED = "low_freq_pwm_led"


class HighSpeedClearanceStatusEnum(str, Enum):
    CLEARED = "cleared"
    FLICKER_BANDING_HOLD = "flicker_banding_hold"
    RAM_BUFFER_OVERFLOW_HOLD = "ram_buffer_overflow_hold"
    THERMAL_MELT_HOLD = "thermal_melt_hold"
    LUX_DEFICIT_WARN = "lux_deficit_warn"


class MacroOpticsBellowsSpec(BaseModel):
    nominal_t_stop: float = Field(default=2.8, gt=0.0)
    magnification_ratio: float = Field(default=0.5, ge=0.0)
    effective_t_stop: float = Field(default=4.2, gt=0.0)
    bellows_light_loss_stops: float = Field(default=1.17, ge=0.0)
    circle_of_confusion_mm: float = Field(default=0.019, gt=0.0)
    macro_dof_mm: float = Field(default=0.45, ge=0.0)
    working_distance_mm: float = Field(default=120.0, gt=0.0)

    @field_validator(
        "nominal_t_stop",
        "magnification_ratio",
        "effective_t_stop",
        "bellows_light_loss_stops",
        "circle_of_confusion_mm",
        "macro_dof_mm",
        "working_distance_mm",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class HighSpeedBurstSpec(BaseModel):
    camera_system: HighSpeedCameraSystemEnum = HighSpeedCameraSystemEnum.PHANTOM_FLEX4K
    capture_fps: float = Field(default=1000.0, gt=0.0)
    editorial_fps: int = Field(default=24, ge=1)
    shutter_angle_deg: float = Field(default=180.0, gt=0.0, le=360.0)
    exposure_us: float = Field(default=500.0, gt=0.0)
    resolution_w: int = Field(default=4096, ge=1)
    resolution_h: int = Field(default=2160, ge=1)
    bit_depth: int = Field(default=12, ge=8)
    ram_buffer_gb: float = Field(default=128.0, gt=0.0)
    burst_duration_sec: float = Field(default=2.0, gt=0.0)
    raw_data_rate_gbps: float = Field(default=106.17, ge=0.0)
    max_ram_record_sec: float = Field(default=9.64, ge=0.0)
    playback_dilation_x: float = Field(default=41.67, gt=0.0)
    pre_trigger_pct: float = Field(default=50.0, ge=0.0, le=100.0)
    sustained_stream_gbps: float = Field(default=0.0, ge=0.0)

    @field_validator(
        "capture_fps",
        "shutter_angle_deg",
        "exposure_us",
        "ram_buffer_gb",
        "burst_duration_sec",
        "raw_data_rate_gbps",
        "max_ram_record_sec",
        "playback_dilation_x",
        "pre_trigger_pct",
        "sustained_stream_gbps",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("editorial_fps", "resolution_w", "resolution_h", "bit_depth", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class FlickerThermalSafetySpec(BaseModel):
    ballast_type: LightingBallastTypeEnum = LightingBallastTypeEnum.DC_FLICKER_FREE_LED
    mains_hz: float = Field(default=60.0, gt=0.0)
    pwm_freq_hz: float = Field(default=25000.0, gt=0.0)
    flicker_modulation_pct: float = Field(default=0.1, ge=0.0)
    flicker_free_ok: bool = True
    required_lux: float = Field(default=24000.0, ge=0.0)
    luminous_efficacy_lm_w: float = Field(default=95.0, gt=0.0)
    radiant_irradiance_w_m2: float = Field(default=252.63, ge=0.0)
    dwell_seconds: float = Field(default=12.0, ge=0.0)
    subject_temp_rise_c: float = Field(default=0.22, ge=0.0)
    max_safe_temp_rise_c: float = Field(default=4.0, gt=0.0)
    thermal_safe_ok: bool = True

    @field_validator(
        "mains_hz",
        "pwm_freq_hz",
        "flicker_modulation_pct",
        "required_lux",
        "luminous_efficacy_lm_w",
        "radiant_irradiance_w_m2",
        "dwell_seconds",
        "subject_temp_rise_c",
        "max_safe_temp_rise_c",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class SceneHighSpeedTabletopSpec(BaseModel):
    scene_index: int = Field(ge=1)
    camera_system: HighSpeedCameraSystemEnum = HighSpeedCameraSystemEnum.PHANTOM_FLEX4K
    burst: HighSpeedBurstSpec = Field(default_factory=HighSpeedBurstSpec)
    macro_optics: MacroOpticsBellowsSpec = Field(default_factory=MacroOpticsBellowsSpec)
    flicker_thermal: FlickerThermalSafetySpec = Field(default_factory=FlickerThermalSafetySpec)
    total_light_loss_stops: float = Field(default=6.55, ge=0.0)
    clearance_status: HighSpeedClearanceStatusEnum = HighSpeedClearanceStatusEnum.CLEARED
    violations: List[str] = Field(default_factory=list)
    prompt_token: str = ""

    @field_validator("total_light_loss_stops", mode="before")
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("scene_index", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class MasterHighSpeedTabletopManifest(BaseModel):
    high_speed_token: str = "HS-DEFAULT"
    project_title: str = ""
    domain_archetype: str = "general"
    storytelling_mode: str = "A"
    primary_camera_system: HighSpeedCameraSystemEnum = HighSpeedCameraSystemEnum.PHANTOM_FLEX4K
    peak_capture_fps: float = Field(default=1000.0, gt=0.0)
    max_light_loss_stops: float = Field(default=6.55, ge=0.0)
    max_flicker_modulation_pct: float = Field(default=0.1, ge=0.0)
    max_subject_temp_rise_c: float = Field(default=0.22, ge=0.0)
    total_burst_offload_gb: float = Field(default=26.54, ge=0.0)
    all_flicker_free: bool = True
    all_thermal_safe: bool = True
    high_speed_cleared: bool = True
    open_high_speed_holds: int = Field(default=0, ge=0)
    clearance_status: HighSpeedClearanceStatusEnum = HighSpeedClearanceStatusEnum.CLEARED
    violations: List[str] = Field(default_factory=list)
    scene_specs: List[SceneHighSpeedTabletopSpec] = Field(default_factory=list)
    prompt_token: str = ""

    @field_validator(
        "peak_capture_fps",
        "max_light_loss_stops",
        "max_flicker_modulation_pct",
        "max_subject_temp_rise_c",
        "total_burst_offload_gb",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("open_high_speed_holds", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


# PM-FEAT-072: Video Village Signal Topology, 12G-SDI / SMPTE ST 2110 IP Routing & Reference Monitor Calibration
class VideoTransportProtocolEnum(str, Enum):
    SDI_12G_ST2082 = "sdi_12g_st2082"
    SDI_6G_ST2081 = "sdi_6g_st2081"
    SDI_3G_ST424 = "sdi_3g_st424"
    SMPTE_ST2110_20_IP = "smpte_st2110_20_ip"
    SMPTE_311M_FIBER = "smpte_311m_fiber"
    WIRELESS_ZERO_DELAY_6G = "wireless_zero_delay_6g"
    PROXY_WIFI_HLS = "proxy_wifi_hls"


class CoaxCableTypeEnum(str, Enum):
    BELDEN_4794R_12G = "belden_4794r_12g"
    BELDEN_1694A_RG6 = "belden_1694a_rg6"
    BELDEN_1855A_MINI = "belden_1855a_mini"
    SINGLE_MODE_OS2_FIBER = "single_mode_os2_fiber"
    CAT6A_25GBE_DAC = "cat6a_25gbe_dac"
    WIRELESS_RF = "wireless_rf"


class MonitorCalibrationGradeEnum(str, Enum):
    GRADE1_OLED_REFERENCE = "grade1_oled_reference"
    GRADE2_CLIENT_VILLAGE = "grade2_client_village"
    FIELD_FOCUS_7IN = "field_focus_7in"
    WIRELESS_DIRECTOR_HANDHELD = "wireless_director_handheld"


class VideoSignalClearanceEnum(str, Enum):
    CLEARED = "cleared"
    SDI_ATTENUATION_CLIFF_HOLD = "sdi_attenuation_cliff_hold"
    ST2110_FABRIC_CONGESTION_HOLD = "st2110_fabric_congestion_hold"
    LATENCY_BUDGET_HOLD = "latency_budget_hold"
    MONITOR_CALIBRATION_HOLD = "monitor_calibration_hold"
    PTP_SYNC_MISSING_HOLD = "ptp_sync_missing_hold"


class SignalLinkSpec(BaseModel):
    link_id: str = "LINK-01"
    source_device: str = "A-Cam SDI Out"
    destination_device: str = "DIT Cart Router"
    protocol: VideoTransportProtocolEnum = VideoTransportProtocolEnum.SDI_12G_ST2082
    cable_type: CoaxCableTypeEnum = CoaxCableTypeEnum.BELDEN_4794R_12G
    cable_length_m: float = Field(default=45.0, ge=0.0)
    resolution_w: int = Field(default=3840, ge=1)
    resolution_h: int = Field(default=2160, ge=1)
    fps: float = Field(default=24.0, gt=0.0)
    bit_depth: int = Field(default=10, ge=8)
    chroma_subsampling: str = "4:2:2"
    nyquist_ghz: float = Field(default=6.0, gt=0.0)
    insertion_loss_db: float = Field(default=0.0, ge=0.0)
    max_safe_loss_db: float = Field(default=32.0, gt=0.0)
    fiber_cutover_required: bool = False
    bitrate_gbps: float = Field(default=0.0, ge=0.0)
    fabric_capacity_gbps: float = Field(default=25.0, gt=0.0)
    link_latency_ms: float = Field(default=12.0, ge=0.0)
    link_cleared: bool = True

    @field_validator(
        "cable_length_m",
        "fps",
        "nyquist_ghz",
        "insertion_loss_db",
        "max_safe_loss_db",
        "bitrate_gbps",
        "fabric_capacity_gbps",
        "link_latency_ms",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("resolution_w", "resolution_h", "bit_depth", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class ReferenceMonitorSpec(BaseModel):
    monitor_id: str = "MON-DIT-01"
    role_label: str = "DIT Grade-1 Reference OLED"
    grade: MonitorCalibrationGradeEnum = MonitorCalibrationGradeEnum.GRADE1_OLED_REFERENCE
    panel_peak_nits: float = Field(default=1000.0, gt=0.0)
    supports_hdr_pq: bool = True
    calibration_age_days: int = Field(default=5, ge=0)
    delta_e_2000: float = Field(default=0.75, ge=0.0)
    whitepoint_duv: float = Field(default=0.0012, ge=0.0)
    ambient_surround_nits: float = Field(default=4.0, ge=0.0)
    lut_box_active: bool = True
    calibration_cleared: bool = True

    @field_validator(
        "panel_peak_nits",
        "delta_e_2000",
        "whitepoint_duv",
        "ambient_surround_nits",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("calibration_age_days", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class SceneVideoVillageSpec(BaseModel):
    scene_index: int = Field(ge=1)
    links: List[SignalLinkSpec] = Field(default_factory=list)
    monitors: List[ReferenceMonitorSpec] = Field(default_factory=list)
    max_insertion_loss_db: float = Field(default=0.0, ge=0.0)
    total_st2110_bitrate_gbps: float = Field(default=0.0, ge=0.0)
    fabric_utilization_pct: float = Field(default=0.0, ge=0.0)
    max_glass_to_glass_ms: float = Field(default=0.0, ge=0.0)
    max_monitor_delta_e: float = Field(default=0.0, ge=0.0)
    ptp_st2059_required: bool = False
    ptp_st2059_locked: bool = True
    clearance_status: VideoSignalClearanceEnum = VideoSignalClearanceEnum.CLEARED
    violations: List[str] = Field(default_factory=list)
    prompt_token: str = ""

    @field_validator(
        "max_insertion_loss_db",
        "total_st2110_bitrate_gbps",
        "fabric_utilization_pct",
        "max_glass_to_glass_ms",
        "max_monitor_delta_e",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("scene_index", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class MasterVideoVillageManifest(BaseModel):
    video_village_token: str = "VV-DEFAULT"
    project_title: str = ""
    domain_archetype: str = "general"
    storytelling_mode: str = "A"
    total_signal_links: int = Field(default=0, ge=0)
    total_reference_monitors: int = Field(default=0, ge=0)
    max_sdi_loss_db: float = Field(default=0.0, ge=0.0)
    peak_st2110_utilization_pct: float = Field(default=0.0, ge=0.0)
    max_latency_ms: float = Field(default=0.0, ge=0.0)
    max_monitor_delta_e: float = Field(default=0.0, ge=0.0)
    all_monitors_calibrated: bool = True
    video_village_cleared: bool = True
    open_signal_holds: int = Field(default=0, ge=0)
    clearance_status: VideoSignalClearanceEnum = VideoSignalClearanceEnum.CLEARED
    violations: List[str] = Field(default_factory=list)
    scene_specs: List[SceneVideoVillageSpec] = Field(default_factory=list)
    prompt_token: str = ""

    @field_validator(
        "max_sdi_loss_db",
        "peak_st2110_utilization_pct",
        "max_latency_ms",
        "max_monitor_delta_e",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("total_signal_links", "total_reference_monitors", "open_signal_holds", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


_CSV_LEADING_WS_RE = re.compile(r"^[\s\x00-\x20\u00a0\u2000-\u200f\u2028\u2029\u3000\ufeff]+")


def neutralize_csv_cell(value: object) -> str:
    """Neutralizes CSV formula injection across leading ASCII/control bytes, UTF-8 BOM,
    Unicode whitespace, and leading tab/CR/LF while preserving benign leading spaces.
    """
    if value is None:
        return ""
    raw = str(value)
    stripped = _CSV_LEADING_WS_RE.sub("", raw.lstrip())
    if stripped.startswith(("=", "+", "-", "@")) or raw.startswith(("\t", "\r", "\n")):
        return f"'{raw}"
    return raw


# PM-FEAT-073: Precision Grip, Telescoping Crane (Technocrane), Dolly Track & Stabilized Remote Head Structural Physics Engine
class GripSupportSystemEnum(str, Enum):
    TECHNOCRANE_50FT = "technocrane_50ft"
    TECHNOCRANE_30FT = "technocrane_30ft"
    SUPERTECHNO_15FT = "supertechno_15ft"
    RUSSIAN_ARM_UCRANE = "russian_arm_ucrane"
    FISHER_11_DOLLY_TRACK = "fisher_11_dolly_track"
    CHAPMAN_PEEWEE_SLIDER = "chapman_peewee_slider"
    UNBRACED_PNEUMATIC_DOLLY = "unbraced_pneumatic_dolly"


class StabilizedHeadTypeEnum(str, Enum):
    FLIGHT_HEAD_APEX_GYRO = "flight_head_apex_gyro"
    LIBRA_3AXIS_STABILIZED = "libra_3axis_stabilized"
    SCORPIO_STABILIZED_HEAD = "scorpio_stabilized_head"
    OCONNOR_FLUID_HEAD = "oconnor_fluid_head"
    NON_STABILIZED_FLUID_HEAD = "non_stabilized_fluid_head"


class FloorSurfaceClassEnum(str, Enum):
    HISTORIC_MARBLE_WOOD_120KPA = "historic_marble_wood_120kpa"
    SOUNDSTAGE_STEEL_GRID_250KPA = "soundstage_steel_grid_250kpa"
    ASPHALT_TARMAC_400KPA = "asphalt_tarmac_400kpa"
    REINFORCED_CONCRETE_600KPA = "reinforced_concrete_600kpa"


class GripCraneClearanceEnum(str, Enum):
    CLEARED = "cleared"
    TIP_OVER_STABILITY_HOLD = "tip_over_stability_hold"
    FLOOR_BEARING_OVERLOAD_HOLD = "floor_bearing_overload_hold"
    BOOM_DEFLECTION_HOLD = "boom_deflection_hold"
    HEAD_RESONANCE_PAYLOAD_HOLD = "head_resonance_payload_hold"
    WEATHER_WIND_HOLD = "weather_wind_hold"


class CraneBoomStabilitySpec(BaseModel):
    support_system: GripSupportSystemEnum = GripSupportSystemEnum.TECHNOCRANE_30FT
    boom_extension_m: float = Field(default=7.5, gt=0.0)
    rear_lever_arm_m: float = Field(default=2.4, gt=0.0)
    camera_head_mass_kg: float = Field(default=32.0, gt=0.0)
    boom_mass_kg: float = Field(default=185.0, ge=0.0)
    counterweight_kg: float = Field(default=620.0, ge=0.0)
    chassis_mass_kg: float = Field(default=480.0, gt=0.0)
    outrigger_span_m: float = Field(default=2.8, gt=0.0)
    outrigger_pad_count: int = Field(default=4, ge=1)
    outrigger_pad_area_m2: float = Field(default=0.36, gt=0.0)
    floor_surface: FloorSurfaceClassEnum = FloorSurfaceClassEnum.SOUNDSTAGE_STEEL_GRID_250KPA
    floor_allowable_kpa: float = Field(default=250.0, gt=0.0)
    wind_gust_mps: float = Field(default=3.0, ge=0.0)
    lateral_slew_accel_mps2: float = Field(default=1.5, ge=0.0)
    boom_ei_nm2: float = Field(default=8.5e6, gt=0.0)
    overturning_moment_nm: float = Field(default=0.0, ge=0.0)
    restoring_moment_nm: float = Field(default=0.0, ge=0.0)
    tip_over_safety_factor: float = Field(default=2.8, ge=0.0)
    ground_bearing_kpa: float = Field(default=11.2, ge=0.0)
    floor_utilization_pct: float = Field(default=4.5, ge=0.0)
    boom_tip_sag_mm: float = Field(default=5.2, ge=0.0)
    stability_cleared: bool = True

    @field_validator(
        "boom_extension_m",
        "rear_lever_arm_m",
        "camera_head_mass_kg",
        "boom_mass_kg",
        "counterweight_kg",
        "chassis_mass_kg",
        "outrigger_span_m",
        "outrigger_pad_area_m2",
        "floor_allowable_kpa",
        "wind_gust_mps",
        "lateral_slew_accel_mps2",
        "boom_ei_nm2",
        "overturning_moment_nm",
        "restoring_moment_nm",
        "tip_over_safety_factor",
        "ground_bearing_kpa",
        "floor_utilization_pct",
        "boom_tip_sag_mm",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("outrigger_pad_count", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class DollyStabilizedHeadSpec(BaseModel):
    head_type: StabilizedHeadTypeEnum = StabilizedHeadTypeEnum.LIBRA_3AXIS_STABILIZED
    head_max_payload_kg: float = Field(default=45.0, gt=0.0)
    camera_package_mass_kg: float = Field(default=22.0, gt=0.0)
    head_payload_util_pct: float = Field(default=48.9, ge=0.0)
    track_length_m: float = Field(default=12.0, ge=0.0)
    track_level_error_mm_per_m: float = Field(default=0.35, ge=0.0)
    isolator_natural_freq_hz: float = Field(default=3.0, gt=0.0)
    excitation_freq_hz: float = Field(default=12.0, gt=0.0)
    damping_ratio_zeta: float = Field(default=0.18, ge=0.0)
    vibration_transmissibility: float = Field(default=0.11, ge=0.0)
    in_resonance_band: bool = False
    head_acoustic_dba: float = Field(default=24.0, ge=0.0)
    head_cleared: bool = True

    @field_validator(
        "head_max_payload_kg",
        "camera_package_mass_kg",
        "head_payload_util_pct",
        "track_length_m",
        "track_level_error_mm_per_m",
        "isolator_natural_freq_hz",
        "excitation_freq_hz",
        "damping_ratio_zeta",
        "vibration_transmissibility",
        "head_acoustic_dba",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class SceneGripCraneSpec(BaseModel):
    scene_index: int = Field(ge=1)
    support_system: GripSupportSystemEnum = GripSupportSystemEnum.TECHNOCRANE_30FT
    boom_stability: CraneBoomStabilitySpec = Field(default_factory=CraneBoomStabilitySpec)
    dolly_head: DollyStabilizedHeadSpec = Field(default_factory=DollyStabilizedHeadSpec)
    clearance_status: GripCraneClearanceEnum = GripCraneClearanceEnum.CLEARED
    prompt_token: str = ""
    violations: List[str] = Field(default_factory=list)

    @field_validator("scene_index", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class MasterGripCraneManifest(BaseModel):
    grip_crane_token: str = "GC-DEFAULT"
    project_title: str = ""
    domain_archetype: str = "general"
    storytelling_mode: str = "A"
    primary_support_system: GripSupportSystemEnum = GripSupportSystemEnum.TECHNOCRANE_30FT
    min_tip_over_safety_factor: float = Field(default=2.8, ge=0.0)
    max_ground_bearing_kpa: float = Field(default=11.2, ge=0.0)
    max_boom_tip_sag_mm: float = Field(default=5.2, ge=0.0)
    max_head_payload_util_pct: float = Field(default=48.9, ge=0.0)
    max_vibration_transmissibility: float = Field(default=0.11, ge=0.0)
    all_stability_cleared: bool = True
    all_heads_cleared: bool = True
    grip_crane_cleared: bool = True
    open_grip_holds: int = Field(default=0, ge=0)
    clearance_status: GripCraneClearanceEnum = GripCraneClearanceEnum.CLEARED
    violations: List[str] = Field(default_factory=list)
    scene_specs: List[SceneGripCraneSpec] = Field(default_factory=list)
    prompt_token: str = ""

    @field_validator(
        "min_tip_over_safety_factor",
        "max_ground_bearing_kpa",
        "max_boom_tip_sag_mm",
        "max_head_payload_util_pct",
        "max_vibration_transmissibility",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("open_grip_holds", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


# PM-FEAT-074: Scenic Construction, Structural Platform/Flat Engineering, NFPA 701 Fire-Marshal & Stage HVAC Thermal-Acoustic Engine
class ScenicMaterialClassEnum(str, Enum):
    CLASS_A_TREATED_LAUAN_STEEL = "class_a_treated_lauan_steel"
    FLAME_RETARDANT_CYCLORAMA_MUSLIN = "flame_retardant_cyclorama_muslin"
    ALUMINUM_TRUSS_PLYWOOD_DECK = "aluminum_truss_plywood_deck"
    ARCHITECTURAL_PLASTER_GYPSUM = "architectural_plaster_gypsum"
    UNTREATED_RAW_FOAM_FABRIC = "untreated_raw_foam_fabric"


class StageHvacModeEnum(str, Enum):
    CONTINUOUS_NC25_ACTIVE = "continuous_nc25_active"
    PRECHILL_SILENT_FLYWHEEL_NC20 = "prechill_silent_flywheel_nc20"
    EXTERIOR_NATURAL_VENTILATION = "exterior_natural_ventilation"
    HIGH_VELOCITY_UNBAFFLED = "high_velocity_unbaffled"


class SetConstructionClearanceEnum(str, Enum):
    CLEARED = "cleared"
    STRUCTURAL_DEFLECTION_HOLD = "structural_deflection_hold"
    FLAT_BALLAST_TIPPING_HOLD = "flat_ballast_tipping_hold"
    FIRE_MARSHAL_NFPA701_HOLD = "fire_marshal_nfpa701_hold"
    HVAC_THERMAL_ACOUSTIC_HOLD = "hvac_thermal_acoustic_hold"


class ScenicPlatformLoadSpec(BaseModel):
    platform_id: str = "PLAT-01"
    span_m: float = Field(default=3.6, gt=0.0)
    bay_area_m2: float = Field(default=12.0, gt=0.0)
    dead_load_kpa: float = Field(default=0.8, ge=0.0)
    live_load_kpa: float = Field(default=4.0, ge=0.0)
    concentrated_equip_kg: float = Field(default=250.0, ge=0.0)
    beam_ei_nm2: float = Field(default=8.5e6, gt=0.0)
    beam_yield_moment_nm: float = Field(default=38000.0, gt=0.0)
    total_load_kpa: float = Field(default=5.0, ge=0.0)
    bending_deflection_mm: float = Field(default=1.29, ge=0.0)
    deflection_ratio_l_over: float = Field(default=2790.0, ge=0.0)
    structural_safety_factor: float = Field(default=4.69, ge=0.0)
    platform_cleared: bool = True

    @field_validator(
        "span_m",
        "bay_area_m2",
        "dead_load_kpa",
        "live_load_kpa",
        "concentrated_equip_kg",
        "beam_ei_nm2",
        "beam_yield_moment_nm",
        "total_load_kpa",
        "bending_deflection_mm",
        "deflection_ratio_l_over",
        "structural_safety_factor",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class ScenicFlatFireSpec(BaseModel):
    flat_id: str = "FLAT-01"
    material_class: ScenicMaterialClassEnum = ScenicMaterialClassEnum.CLASS_A_TREATED_LAUAN_STEEL
    height_m: float = Field(default=4.8, gt=0.0)
    width_m: float = Field(default=3.6, gt=0.0)
    brace_lever_m: float = Field(default=2.0, gt=0.0)
    draft_velocity_mps: float = Field(default=3.5, ge=0.0)
    provided_ballast_kg: float = Field(default=45.0, ge=0.0)
    required_ballast_kg: float = Field(default=22.0, ge=0.0)
    brace_safety_factor: float = Field(default=4.1, ge=0.0)
    nfpa701_certified: bool = True
    flame_spread_index: int = Field(default=12, ge=0)
    smoke_developed_index: int = Field(default=95, ge=0)
    cert_age_days: int = Field(default=45, ge=0)
    fire_lane_clearance_m: float = Field(default=1.50, ge=0.0)
    flat_fire_cleared: bool = True

    @field_validator(
        "height_m",
        "width_m",
        "brace_lever_m",
        "draft_velocity_mps",
        "provided_ballast_kg",
        "required_ballast_kg",
        "brace_safety_factor",
        "fire_lane_clearance_m",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("flame_spread_index", "smoke_developed_index", "cert_age_days", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class StageHvacThermalSpec(BaseModel):
    hvac_mode: StageHvacModeEnum = StageHvacModeEnum.PRECHILL_SILENT_FLYWHEEL_NC20
    stage_volume_m3: float = Field(default=9000.0, gt=0.0)
    lighting_heat_kw: float = Field(default=35.0, ge=0.0)
    led_wall_heat_kw: float = Field(default=25.0, ge=0.0)
    crew_headcount: int = Field(default=28, ge=0)
    total_heat_load_kw: float = Field(default=63.36, ge=0.0)
    required_cooling_tons: float = Field(default=18.02, ge=0.0)
    installed_cooling_tons: float = Field(default=35.0, ge=0.0)
    hvac_off_hold_sec: float = Field(default=45.0, ge=0.0)
    projected_stage_temp_rise_c: float = Field(default=0.26, ge=0.0)
    stage_noise_dba: float = Field(default=23.5, ge=0.0)
    hvac_cleared: bool = True

    @field_validator(
        "stage_volume_m3",
        "lighting_heat_kw",
        "led_wall_heat_kw",
        "total_heat_load_kw",
        "required_cooling_tons",
        "installed_cooling_tons",
        "hvac_off_hold_sec",
        "projected_stage_temp_rise_c",
        "stage_noise_dba",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("crew_headcount", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class SceneSetConstructionSpec(BaseModel):
    scene_index: int = Field(ge=1)
    platform: ScenicPlatformLoadSpec = Field(default_factory=ScenicPlatformLoadSpec)
    flats: List[ScenicFlatFireSpec] = Field(default_factory=list)
    hvac_thermal: StageHvacThermalSpec = Field(default_factory=StageHvacThermalSpec)
    clearance_status: SetConstructionClearanceEnum = SetConstructionClearanceEnum.CLEARED
    prompt_token: str = ""
    violations: List[str] = Field(default_factory=list)

    @field_validator("scene_index", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class MasterSetConstructionManifest(BaseModel):
    set_construction_token: str = "SC-DEFAULT"
    project_title: str = ""
    domain_archetype: str = "general"
    storytelling_mode: str = "A"
    total_flats_count: int = Field(default=0, ge=0)
    min_structural_sf: float = Field(default=4.69, ge=0.0)
    min_deflection_l_over: float = Field(default=2790.0, ge=0.0)
    total_ballast_kg: float = Field(default=90.0, ge=0.0)
    peak_hvac_cooling_tons: float = Field(default=35.0, ge=0.0)
    max_stage_noise_dba: float = Field(default=23.5, ge=0.0)
    max_stage_temp_rise_c: float = Field(default=0.26, ge=0.0)
    all_nfpa701_cleared: bool = True
    all_hvac_cleared: bool = True
    set_construction_cleared: bool = True
    open_construction_holds: int = Field(default=0, ge=0)
    clearance_status: SetConstructionClearanceEnum = SetConstructionClearanceEnum.CLEARED
    violations: List[str] = Field(default_factory=list)
    scene_specs: List[SceneSetConstructionSpec] = Field(default_factory=list)
    prompt_token: str = ""

    @field_validator(
        "min_structural_sf",
        "min_deflection_l_over",
        "total_ballast_kg",
        "peak_hvac_cooling_tons",
        "max_stage_noise_dba",
        "max_stage_temp_rise_c",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("total_flats_count", "open_construction_holds", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


# PM-FEAT-075: Production Sound, Sabine-Eyring Room Acoustics, Boom-to-Lav Phase Delay & Multi-Track BWF Engine
class MicPolarPatternEnum(str, Enum):
    OMNI_LAV = "omni_lav"
    CARDIOID = "cardioid"
    HYPERCARDIOID = "hypercardioid"
    SHORT_SHOTGUN = "short_shotgun"
    LONG_SHOTGUN = "long_shotgun"
    CONTACT_PIEZO = "contact_piezo"


class SoundRecorderFormatEnum(str, Enum):
    BWF_48K_24BIT = "bwf_48k_24bit"
    BWF_48K_32BIT_FLOAT = "bwf_48k_32bit_float"
    BWF_96K_24BIT = "bwf_96k_24bit"
    BWF_96K_32BIT_FLOAT = "bwf_96k_32bit_float"


class ProductionSoundClearanceEnum(str, Enum):
    CLEARED = "cleared"
    TREATMENT_REQUIRED = "treatment_required"
    ACOUSTIC_ADR_MANDATORY_HOLD = "acoustic_adr_mandatory_hold"
    PHASE_CONFLICT_HOLD = "phase_conflict_hold"


class RoomAcousticsSpec(BaseModel):
    room_name: str = "Soundstage A"
    room_volume_m3: float = 450.0
    surface_area_m2: float = 360.0
    avg_absorption_coeff: float = 0.42
    sabine_eyring_rt60_sec: float = 0.37
    critical_distance_m: float = 4.0
    hvac_noise_dba: float = 22.0
    location_noise_dba: float = 24.0
    rig_motor_noise_dba: float = 21.0
    camera_fan_noise_dba: float = 19.0
    composite_noise_floor_dba: float = 27.9
    dialogue_active: bool = True
    adr_fallback_signed_off: bool = False

    @field_validator(
        "room_volume_m3",
        "surface_area_m2",
        "avg_absorption_coeff",
        "sabine_eyring_rt60_sec",
        "critical_distance_m",
        "hvac_noise_dba",
        "location_noise_dba",
        "rig_motor_noise_dba",
        "camera_fan_noise_dba",
        "composite_noise_floor_dba",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class BoomLavPhaseSpec(BaseModel):
    mic_polar_pattern: MicPolarPatternEnum = MicPolarPatternEnum.HYPERCARDIOID
    primary_boom_mic: str = "Schoeps Colette MK41"
    lav_mic_model: str = "DPA 6060 Core"
    directivity_factor_q: float = 4.0
    boom_distance_m: float = 0.55
    lav_distance_m: float = 0.20
    talent_spacing_m: float = 1.20
    dialogue_spl_1m_dba: float = 65.0
    direct_to_reverb_ratio_db: float = 15.0
    dialogue_snr_db: float = 40.0
    raw_phase_delay_ms: float = 1.02
    delay_compensation_ms: float = 1.02
    residual_phase_delay_ms: float = 0.0
    first_comb_notch_hz: float = 490.3
    automix_isolated: bool = False
    frame_top_m: float = 2.05
    boom_tip_height_m: float = 2.30
    key_light_elevation_deg: float = 48.0
    boom_shadow_cleared: bool = True
    three_to_one_rule_passed: bool = True

    @field_validator(
        "directivity_factor_q",
        "boom_distance_m",
        "lav_distance_m",
        "talent_spacing_m",
        "dialogue_spl_1m_dba",
        "direct_to_reverb_ratio_db",
        "dialogue_snr_db",
        "raw_phase_delay_ms",
        "delay_compensation_ms",
        "residual_phase_delay_ms",
        "first_comb_notch_hz",
        "frame_top_m",
        "boom_tip_height_m",
        "key_light_elevation_deg",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class SoundRollBwfSpec(BaseModel):
    sound_roll_id: str = "SR-001"
    recorder_format: SoundRecorderFormatEnum = SoundRecorderFormatEnum.BWF_48K_24BIT
    sample_rate_hz: int = 48000
    bit_depth: int = 24
    iso_track_count: int = 6
    wireless_lav_channels: int = 3
    scene_duration_sec: float = 10.0
    room_tone_duration_sec: float = 60.0
    storage_rate_mb_per_min: float = 49.44
    estimated_roll_storage_gb: float = 0.08
    timecode_fps: float = 24.0

    @field_validator(
        "scene_duration_sec",
        "room_tone_duration_sec",
        "storage_rate_mb_per_min",
        "estimated_roll_storage_gb",
        "timecode_fps",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator(
        "sample_rate_hz",
        "bit_depth",
        "iso_track_count",
        "wireless_lav_channels",
        mode="before",
    )
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class SceneProductionSoundSpec(BaseModel):
    scene_index: int = Field(default=1, ge=1)
    room_acoustics: RoomAcousticsSpec = Field(default_factory=RoomAcousticsSpec)
    boom_lav_phase: BoomLavPhaseSpec = Field(default_factory=BoomLavPhaseSpec)
    sound_roll: SoundRollBwfSpec = Field(default_factory=SoundRollBwfSpec)
    clearance_status: ProductionSoundClearanceEnum = ProductionSoundClearanceEnum.CLEARED
    sound_cleared: bool = True
    violations: List[str] = Field(default_factory=list)
    prompt_token: str = ""

    @field_validator("scene_index", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class MasterProductionSoundManifest(BaseModel):
    production_sound_token: str = ""
    project_title: str = ""
    domain_archetype: str = "tech_hardware"
    storytelling_mode: str = "Mode A"
    max_rt60_sec: float = 0.37
    min_dr_ratio_db: float = 15.0
    max_noise_floor_dba: float = 27.9
    min_dialogue_snr_db: float = 40.0
    max_phase_delay_ms: float = 0.0
    total_storage_gb: float = 0.24
    sample_rate_hz: int = 48000
    all_rt60_cleared: bool = True
    all_snr_cleared: bool = True
    all_phase_cleared: bool = True
    production_sound_cleared: bool = True
    open_sound_holds: int = 0
    clearance_status: ProductionSoundClearanceEnum = ProductionSoundClearanceEnum.CLEARED
    violations: List[str] = Field(default_factory=list)
    scene_specs: List[SceneProductionSoundSpec] = Field(default_factory=list)
    prompt_token: str = ""

    @field_validator(
        "max_rt60_sec",
        "min_dr_ratio_db",
        "max_noise_floor_dba",
        "min_dialogue_snr_db",
        "max_phase_delay_ms",
        "total_storage_gb",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("sample_rate_hz", "open_sound_holds", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


# PM-FEAT-076: Content Security & MPA TPN Production Security, Forensic Steganography & Telephoto Standoff Hoarding Engine
class EmbargoSecurityTierEnum(str, Enum):
    TIER_1_STANDARD = "tier_1_standard"
    TIER_2_CREW_NDA = "tier_2_crew_nda"
    TIER_3_PROTOTYPE_VAULT = "tier_3_prototype_vault"
    TIER_4_BLACK_SITE_EMBARGO = "tier_4_black_site_embargo"


class WatermarkMethodEnum(str, Enum):
    SESSION_AB_FORENSIC = "session_ab_forensic"
    VISIBLE_BURNIN_PROXY = "visible_burnin_proxy"
    DUAL_FORENSIC_AND_BURNIN = "dual_forensic_and_burnin"
    NONE = "none"


class TpnClearanceStatusEnum(str, Enum):
    CLEARED = "cleared"
    REMEDIATION_REQUIRED = "remediation_required"
    TPN_UNENCRYPTED_PROXY_HOLD = "tpn_unencrypted_proxy_hold"
    EMBARGO_NDA_COVERAGE_HOLD = "embargo_nda_coverage_hold"
    TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD = "telephoto_sightline_exposure_hold"


class OpticalSightlineSpec(BaseModel):
    indoor_blackout_stage: bool = True
    standoff_distance_m: float = 500.0
    threat_focal_length_mm: float = 600.0
    sensor_pixel_pitch_um: float = 4.5
    hostile_gsd_mm_per_px: float = 3.75
    vantage_height_m: float = 6.0
    hero_asset_height_m: float = 1.8
    barrier_offset_m: float = 25.0
    required_hoarding_height_m: float = 2.31
    provided_hoarding_height_m: float = 4.20
    sightline_cleared: bool = True

    @field_validator(
        "standoff_distance_m",
        "threat_focal_length_mm",
        "sensor_pixel_pitch_um",
        "hostile_gsd_mm_per_px",
        "vantage_height_m",
        "hero_asset_height_m",
        "barrier_offset_m",
        "required_hoarding_height_m",
        "provided_hoarding_height_m",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class ForensicWatermarkSpec(BaseModel):
    watermark_method: WatermarkMethodEnum = WatermarkMethodEnum.DUAL_FORENSIC_AND_BURNIN
    payload_bits: int = 64
    spread_factor: float = 2.0
    frame_rate_fps: float = 24.0
    bits_per_frame: float = 2.0
    extraction_window_sec: float = 2.67
    scene_duration_sec: float = 10.0
    perceptual_vmaf_delta: float = 0.15
    watermark_cleared: bool = True

    @field_validator(
        "spread_factor",
        "frame_rate_fps",
        "bits_per_frame",
        "extraction_window_sec",
        "scene_duration_sec",
        "perceptual_vmaf_delta",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("payload_bits", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class TpnAccessControlSpec(BaseModel):
    embargo_tier: EmbargoSecurityTierEnum = EmbargoSecurityTierEnum.TIER_4_BLACK_SITE_EMBARGO
    asset_codename: str = "PROJECT-AEGIS"
    prototype_custody_tag: str = "TPN-TAG-001"
    air_gapped_vlan: bool = True
    aes256_gcm_enabled: bool = True
    fips_140_3_validated: bool = True
    unauthenticated_public_link: bool = False
    total_onset_headcount: int = 26
    nda_signed_count: int = 26
    faraday_sealed_count: int = 26
    nda_seal_coverage_pct: float = 100.0
    tpn_compliance_score: float = 100.0

    @field_validator(
        "nda_seal_coverage_pct",
        "tpn_compliance_score",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator(
        "total_onset_headcount",
        "nda_signed_count",
        "faraday_sealed_count",
        mode="before",
    )
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class SceneContentSecuritySpec(BaseModel):
    scene_index: int = Field(default=1, ge=1)
    sightline_spec: OpticalSightlineSpec = Field(default_factory=OpticalSightlineSpec)
    watermark_spec: ForensicWatermarkSpec = Field(default_factory=ForensicWatermarkSpec)
    access_control: TpnAccessControlSpec = Field(default_factory=TpnAccessControlSpec)
    clearance_status: TpnClearanceStatusEnum = TpnClearanceStatusEnum.CLEARED
    security_cleared: bool = True
    violations: List[str] = Field(default_factory=list)
    prompt_token: str = ""

    @field_validator("scene_index", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class MasterContentSecurityManifest(BaseModel):
    content_security_token: str = ""
    project_title: str = ""
    domain_archetype: str = "tech_hardware"
    storytelling_mode: str = "Mode A"
    embargo_tier: EmbargoSecurityTierEnum = EmbargoSecurityTierEnum.TIER_4_BLACK_SITE_EMBARGO
    min_tpn_compliance_score: float = 100.0
    min_sightline_gsd_mm: float = 3.75
    max_wm_extract_sec: float = 2.67
    max_vmaf_delta: float = 0.15
    min_nda_seal_coverage_pct: float = 100.0
    all_sightlines_cleared: bool = True
    all_watermarks_cleared: bool = True
    all_access_controls_cleared: bool = True
    content_security_cleared: bool = True
    open_security_holds: int = 0
    clearance_status: TpnClearanceStatusEnum = TpnClearanceStatusEnum.CLEARED
    violations: List[str] = Field(default_factory=list)
    scene_specs: List[SceneContentSecuritySpec] = Field(default_factory=list)
    prompt_token: str = ""

    @field_validator(
        "min_tpn_compliance_score",
        "min_sightline_gsd_mm",
        "max_wm_extract_sec",
        "max_vmaf_delta",
        "min_nda_seal_coverage_pct",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("open_security_holds", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


# ---------------------------------------------------------------------------
# PM-FEAT-077: Set Medic & Occupational Physiology (WBGT, Wind Chill, NIOSH Noise & EMS Trauma)
# ---------------------------------------------------------------------------

class MedicTierEnum(str, Enum):
    EMT_BASIC = "emt_basic"
    ALS_PARAMEDIC = "als_paramedic"
    ALS_AMBULANCE_UNIT = "als_ambulance_unit"


class ClothingThermalClassEnum(str, Enum):
    COTTON_STANDARD = "cotton_standard"
    FR_NOMEX_STUNT = "fr_nomex_stunt"
    CLEANROOM_TYVEK = "cleanroom_tyvek"
    DRYSUIT_MARINE = "drysuit_marine"


class SetMedicClearanceEnum(str, Enum):
    CLEARED = "cleared"
    HEAT_STROKE_STOP_WORK_HOLD = "heat_stroke_stop_work_hold"
    HYPOTHERMIA_FROSTBITE_HOLD = "hypothermia_frostbite_hold"
    ACOUSTIC_TRAUMA_IMPULSE_HOLD = "acoustic_trauma_impulse_hold"
    EMS_TRAUMA_STANDBY_HOLD = "ems_trauma_standby_hold"
    REMEDIATION_REQUIRED = "remediation_required"


class ThermalPhysiologySpec(BaseModel):
    ambient_temp_c: float = 22.0
    globe_temp_c: float = 24.0
    relative_humidity_pct: float = 48.0
    wind_speed_kmh: float = 8.0
    is_outdoor: bool = True
    clothing_class: ClothingThermalClassEnum = ClothingThermalClassEnum.COTTON_STANDARD
    clothing_adjustment_c: float = 0.0
    metabolic_load_w: float = 300.0
    wbgt_raw_c: float = 20.0
    wbgt_effective_c: float = 20.0
    wind_chill_c: float = 20.0
    work_rest_ratio_label: str = "Continuous (100% work)"
    hydration_liters_per_hr: float = 0.5
    active_cooling_or_cover_set: bool = False

    @field_validator(
        "ambient_temp_c",
        "globe_temp_c",
        "relative_humidity_pct",
        "wind_speed_kmh",
        "clothing_adjustment_c",
        "metabolic_load_w",
        "wbgt_raw_c",
        "wbgt_effective_c",
        "wind_chill_c",
        "hydration_liters_per_hr",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class NoiseDosimetrySpec(BaseModel):
    ambient_spl_dba: float = 75.0
    peak_impulse_dbc: float = 95.0
    exposure_hours: float = 8.0
    hearing_protection_nrr_db: float = 0.0
    double_protection_active: bool = False
    effective_spl_dba: float = 75.0
    allowable_hours: float = 80.0
    niosh_noise_dose_pct: float = 10.0

    @field_validator(
        "ambient_spl_dba",
        "peak_impulse_dbc",
        "exposure_hours",
        "hearing_protection_nrr_db",
        "effective_spl_dba",
        "allowable_hours",
        "niosh_noise_dose_pct",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class EmsTraumaReadinessSpec(BaseModel):
    crew_headcount: int = 35
    assigned_medic_count: int = 1
    medic_tier: MedicTierEnum = MedicTierEnum.EMT_BASIC
    als_ambulance_on_site: bool = False
    high_risk_activity: bool = False
    nearest_level1_trauma_center: str = "Metro Level-1 Trauma Center"
    trauma_eta_min: float = 10.0
    aed_walk_distance_m: float = 45.0
    trauma_kit_class: str = "ALS Trauma + Burn + AED"

    @field_validator("trauma_eta_min", "aed_walk_distance_m", mode="before")
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("crew_headcount", "assigned_medic_count", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class SceneSetMedicSpec(BaseModel):
    scene_number: int = Field(
        default=1,
        ge=1,
        validation_alias=AliasChoices("scene_number", "scene_index"),
    )
    scene_title: str = ""
    storytelling_mode: str = "A"
    thermal: ThermalPhysiologySpec = Field(default_factory=ThermalPhysiologySpec)
    noise: NoiseDosimetrySpec = Field(default_factory=NoiseDosimetrySpec)
    ems: EmsTraumaReadinessSpec = Field(default_factory=EmsTraumaReadinessSpec)
    clearance_status: SetMedicClearanceEnum = SetMedicClearanceEnum.CLEARED
    non_healable_holds: List[str] = Field(default_factory=list)
    remediation_notes: List[str] = Field(default_factory=list)
    prompt_token: str = ""

    @field_validator("scene_number", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)

    @property
    def scene_index(self) -> int:
        return self.scene_number


class MasterSetMedicManifest(BaseModel):
    set_medic_token: str = ""
    project_title: str = ""
    domain_archetype: str = "tech_hardware"
    storytelling_mode: str = "A"
    scenes: List[SceneSetMedicSpec] = Field(default_factory=list)
    max_wbgt_effective_c: float = 0.0
    min_wind_chill_c: float = 20.0
    max_niosh_noise_dose_pct: float = 0.0
    max_peak_impulse_dbc: float = 0.0
    max_trauma_eta_min: float = 0.0
    total_hydration_liters_hr: float = 0.0
    cleared: bool = True
    clearance_status: SetMedicClearanceEnum = SetMedicClearanceEnum.CLEARED
    non_healable_holds: List[str] = Field(default_factory=list)
    violations: List[str] = Field(default_factory=list)
    prompt_token: str = ""
    summary: str = ""

    @field_validator(
        "max_wbgt_effective_c",
        "min_wind_chill_c",
        "max_niosh_noise_dose_pct",
        "max_peak_impulse_dbc",
        "max_trauma_eta_min",
        "total_hydration_liters_hr",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @property
    def scene_specs(self) -> List[SceneSetMedicSpec]:
        return self.scenes

    @property
    def set_medic_cleared(self) -> bool:
        return self.cleared


# ---------------------------------------------------------------------------
# PM-FEAT-078: OpenColorIO OCIO v2.4 ACES 2.0 Pipeline, IDT Matrix & Gamut Compression
# ---------------------------------------------------------------------------

class CameraIdtSpaceEnum(str, Enum):
    ARRI_LOGC4_AWG4 = "arri_logc4_awg4"
    SONY_SLOG3_SGAMUT3CINE = "sony_slog3_sgamut3cine"
    RED_LOG3G10_RWG = "red_log3g10_rwg"
    ACESCCT_AP1 = "acescct_ap1"
    ACESCG_EXR_16F = "acescg_exr_16f"


class OdtDisplayTargetEnum(str, Enum):
    REC709_100NIT = "rec709_100nit"
    DCI_P3_D65_48NIT = "dci_p3_d65_48nit"
    REC2020_PQ_1000NIT = "rec2020_pq_1000nit"
    REC2020_HLG_1000NIT = "rec2020_hlg_1000nit"


class OcioClearanceStatusEnum(str, Enum):
    CLEARED = "cleared"
    OCIO_SINGULAR_IDT_MATRIX_HOLD = "ocio_singular_idt_matrix_hold"
    SPECTRAL_METAMERISM_HOLD = "spectral_metamerism_hold"
    AP1_GAMUT_CLIP_HOLD = "ap1_gamut_clip_hold"
    BIT_DEPTH_QUANTIZATION_HOLD = "bit_depth_quantization_hold"
    REMEDIATION_REQUIRED = "remediation_required"


class IdtMatrixSpec(BaseModel):
    camera_space: CameraIdtSpaceEnum = CameraIdtSpaceEnum.ARRI_LOGC4_AWG4
    matrix_3x3: List[List[float]] = Field(
        default_factory=lambda: [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    )
    determinant: float = 1.0
    condition_number: float = 1.0
    white_point_neutrality_err: float = 0.0
    working_space: str = "ACEScg"

    @field_validator(
        "determinant",
        "condition_number",
        "white_point_neutrality_err",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("matrix_3x3", mode="before")
    @classmethod
    def _validate_matrix_3x3(cls, v: Any) -> List[List[float]]:
        if not isinstance(v, (list, tuple)):
            raise ValueError("matrix_3x3 must be a list of lists of finite floats.")
        out: List[List[float]] = []
        for row in v:
            if not isinstance(row, (list, tuple)):
                raise ValueError("Each row of matrix_3x3 must be a list of finite floats.")
            out.append([_validate_strict_finite_float(cell) for cell in row])
        return out


class SpectralMetamerismSpec(BaseModel):
    key_cct_k: float = 5600.0
    fill_cct_k: float = 5600.0
    mixed_camera_vendors: bool = False
    matched_idt_lut_applied: bool = True
    ssi_base: float = 88.0
    tlci_base: float = 95.0
    ssi_effective: float = 88.0
    tlci_effective: float = 95.0

    @field_validator(
        "key_cct_k",
        "fill_cct_k",
        "ssi_base",
        "tlci_base",
        "ssi_effective",
        "tlci_effective",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class GamutQuantizationSpec(BaseModel):
    peak_ap1_rgb: List[float] = Field(default_factory=lambda: [0.85, 0.65, 0.45])
    ap1_gamut_excursion_ratio: float = 0.40
    has_negative_ap1_channel: bool = False
    rgc_enabled: bool = True
    raw_passthrough_locked: bool = False
    codec_bit_depth: int = 12
    is_half_float_exr: bool = False
    dynamic_range_stops: float = 15.0
    cv_per_stop: float = 196.6
    odt_display_target: OdtDisplayTargetEnum = OdtDisplayTargetEnum.REC2020_PQ_1000NIT

    @field_validator(
        "ap1_gamut_excursion_ratio",
        "dynamic_range_stops",
        "cv_per_stop",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("peak_ap1_rgb", mode="before")
    @classmethod
    def _validate_peak_rgb(cls, v: Any) -> List[float]:
        if not isinstance(v, (list, tuple)):
            raise ValueError("peak_ap1_rgb must be a list of finite floats.")
        return [_validate_strict_finite_float(c) for c in v]

    @field_validator("codec_bit_depth", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class SceneOcioAcesSpec(BaseModel):
    scene_number: int = Field(
        default=1,
        ge=1,
        validation_alias=AliasChoices("scene_number", "scene_index"),
    )
    scene_title: str = ""
    storytelling_mode: str = "A"
    idt: IdtMatrixSpec = Field(default_factory=IdtMatrixSpec)
    spectral: SpectralMetamerismSpec = Field(default_factory=SpectralMetamerismSpec)
    gamut: GamutQuantizationSpec = Field(default_factory=GamutQuantizationSpec)
    clearance_status: OcioClearanceStatusEnum = OcioClearanceStatusEnum.CLEARED
    non_healable_holds: List[str] = Field(default_factory=list)
    remediation_notes: List[str] = Field(default_factory=list)
    prompt_token: str = ""

    @field_validator("scene_number", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)

    @property
    def scene_index(self) -> int:
        return self.scene_number


class MasterOcioAcesManifest(BaseModel):
    ocio_aces_token: str = ""
    project_title: str = ""
    domain_archetype: str = "tech_hardware"
    storytelling_mode: str = "A"
    ocio_profile_version: str = "2.4"
    aces_version: str = "2.0"
    working_space: str = "ACEScg"
    scenes: List[SceneOcioAcesSpec] = Field(default_factory=list)
    min_ssi_effective: float = 100.0
    min_tlci_effective: float = 100.0
    max_idt_condition_number: float = 1.0
    max_ap1_gamut_excursion: float = 0.0
    min_cv_per_stop: float = 1024.0
    cleared: bool = True
    clearance_status: OcioClearanceStatusEnum = OcioClearanceStatusEnum.CLEARED
    non_healable_holds: List[str] = Field(default_factory=list)
    violations: List[str] = Field(default_factory=list)
    prompt_token: str = ""
    summary: str = ""

    @field_validator(
        "min_ssi_effective",
        "min_tlci_effective",
        "max_idt_condition_number",
        "max_ap1_gamut_excursion",
        "min_cv_per_stop",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @property
    def scene_specs(self) -> List[SceneOcioAcesSpec]:
        return self.scenes

    @property
    def ocio_aces_cleared(self) -> bool:
        return self.cleared


# ---------------------------------------------------------------------------
# PM-FEAT-079: Production Transportation, Fleet Axle/DOT Bridge Weight, FMCSA HOS & Basecamp Swept-Path Engine
# ---------------------------------------------------------------------------

class FleetVehicleClassEnum(str, Enum):
    GRIP_10TON = "grip_10ton"
    ELECTRIC_10TON = "electric_10ton"
    CAMERA_CUBE = "camera_cube"
    STAR_WAGON_TALENT = "star_wagon_talent"
    HONEYWAGON_RESTROOM = "honeywagon_restroom"
    CATERING_KITCHEN = "catering_kitchen"
    MOBILE_BESS_EV = "mobile_bess_ev"
    CARGO_SPRINTER = "cargo_sprinter"


class FleetPropulsionEnum(str, Enum):
    TIER4_DIESEL = "tier4_diesel"
    HVO_RENEWABLE_DIESEL = "hvo_renewable_diesel"
    BATTERY_ELECTRIC_EV = "battery_electric_ev"
    HYBRID_DIESEL_EV = "hybrid_diesel_ev"


class TransportClearanceEnum(str, Enum):
    CLEARED = "cleared"
    ADVISORY_HOLD = "advisory_hold"
    DOT_BRIDGE_OVERWEIGHT_HOLD = "dot_bridge_overweight_hold"
    FMCSA_HOS_VIOLATION_HOLD = "fmcsa_hos_violation_hold"
    BASECAMP_ACCESS_BLOCKED_HOLD = "basecamp_access_blocked_hold"
    UNIT_MOVE_CURFEW_HOLD = "unit_move_curfew_hold"


class FleetVehicleLoadSpec(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    vehicle_id: str = "TRK-01"
    vehicle_class: FleetVehicleClassEnum = FleetVehicleClassEnum.GRIP_10TON
    propulsion: FleetPropulsionEnum = FleetPropulsionEnum.HVO_RENEWABLE_DIESEL
    gvwr_kg: float = 15000.0
    curb_weight_kg: float = 7500.0
    payload_kg: float = 4200.0
    gross_weight_kg: float = 11700.0
    axle_count: int = 3
    outer_axle_spacing_ft: float = 24.0
    is_tandem_axle: bool = True
    max_axle_load_kg: float = 7800.0
    bridge_limit_kg: float = 24493.99
    gvwr_utilization_pct: float = 78.0
    length_m: float = 10.2
    width_m: float = 2.55
    height_m: float = 3.85
    wheelbase_m: float = 6.2
    front_overhang_m: float = 1.4
    min_turning_radius_m: float = 9.5
    oversize_permit_approved: bool = False
    stall_lon: float = -118.3287
    stall_lat: float = 34.0928

    @field_validator(
        "gvwr_kg",
        "curb_weight_kg",
        "payload_kg",
        "gross_weight_kg",
        "outer_axle_spacing_ft",
        "max_axle_load_kg",
        "bridge_limit_kg",
        "gvwr_utilization_pct",
        "length_m",
        "width_m",
        "height_m",
        "wheelbase_m",
        "front_overhang_m",
        "min_turning_radius_m",
        "stall_lon",
        "stall_lat",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("axle_count", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        return _validate_strict_int(v)


class DriverHosShiftSpec(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    driver_id: str = "DRV-01"
    cdl_class: str = "Class A"
    driving_hours_today: float = 6.5
    on_duty_hours_today: float = 10.0
    off_duty_rest_hours: float = 11.5
    rolling_7day_hours: float = 46.0
    relief_driver_assigned: bool = False
    hos_compliant: bool = True

    @field_validator(
        "driving_hours_today",
        "on_duty_hours_today",
        "off_duty_rest_hours",
        "rolling_7day_hours",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class BasecampSweptPathSpec(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    basecamp_name: str = "Primary Studio Lot Basecamp"
    center_lon: float = -118.3287
    center_lat: float = 34.0928
    corridor_width_m: float = 9.5
    overhead_clearance_m: float = 4.6
    allocated_curb_m: float = 85.0
    overflow_lot_secured: bool = False
    design_vehicle_min_turning_radius_m: float = 9.5
    design_vehicle_width_m: float = 2.55
    design_vehicle_wheelbase_m: float = 6.2
    design_vehicle_front_overhang_m: float = 1.4
    design_vehicle_height_m: float = 3.85
    outer_swept_radius_m: float = 12.13
    inner_swept_radius_m: float = 7.20
    swept_path_width_m: float = 4.93
    horizontal_clearance_margin_m: float = 4.57
    vertical_clearance_margin_m: float = 0.75
    required_curb_m: float = 48.0
    curb_utilization_pct: float = 56.47

    @field_validator(
        "center_lon",
        "center_lat",
        "corridor_width_m",
        "overhead_clearance_m",
        "allocated_curb_m",
        "design_vehicle_min_turning_radius_m",
        "design_vehicle_width_m",
        "design_vehicle_wheelbase_m",
        "design_vehicle_front_overhang_m",
        "design_vehicle_height_m",
        "outer_swept_radius_m",
        "inner_swept_radius_m",
        "swept_path_width_m",
        "horizontal_clearance_margin_m",
        "vertical_clearance_margin_m",
        "required_curb_m",
        "curb_utilization_pct",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class UnitMoveEnergySpec(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    origin_name: str = "Stage Basecamp Alpha"
    destination_name: str = "Hero Exterior Set"
    origin_lon: float = -118.3287
    origin_lat: float = 34.0928
    dest_lon: float = -118.2437
    dest_lat: float = 34.0522
    distance_km: float = 18.0
    avg_convoy_speed_kmh: float = 42.0
    staging_buffer_min: float = 20.0
    unit_move_total_min: float = 45.71
    curfew_window_min: float = 90.0
    hard_curfew_locked: bool = True
    propulsion: FleetPropulsionEnum = FleetPropulsionEnum.HVO_RENEWABLE_DIESEL
    fuel_liters_consumed: float = 14.0
    ev_energy_kwh: float = 42.0
    grid_carbon_intensity_kg_per_kwh: float = 0.22
    hybrid_ev_share_pct: float = 45.0
    tank_or_battery_range_km: float = 260.0
    range_reserve_pct: float = 93.08
    fleet_co2e_kg: float = 7.56

    @field_validator(
        "origin_lon",
        "origin_lat",
        "dest_lon",
        "dest_lat",
        "distance_km",
        "avg_convoy_speed_kmh",
        "staging_buffer_min",
        "unit_move_total_min",
        "curfew_window_min",
        "fuel_liters_consumed",
        "ev_energy_kwh",
        "grid_carbon_intensity_kg_per_kwh",
        "hybrid_ev_share_pct",
        "tank_or_battery_range_km",
        "range_reserve_pct",
        "fleet_co2e_kg",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class SceneTransportationFleetSpec(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    scene_number: int = Field(
        default=1,
        ge=1,
        validation_alias=AliasChoices("scene_number", "scene_index"),
    )
    scene_title: str = ""
    storytelling_mode: str = "A"
    vehicles: List[FleetVehicleLoadSpec] = Field(default_factory=list)
    driver_hos: DriverHosShiftSpec = Field(default_factory=DriverHosShiftSpec)
    basecamp: BasecampSweptPathSpec = Field(default_factory=BasecampSweptPathSpec)
    unit_move: UnitMoveEnergySpec = Field(default_factory=UnitMoveEnergySpec)
    max_gvwr_utilization_pct: float = 0.0
    max_axle_load_kg: float = 0.0
    min_bridge_margin_kg: float = 0.0
    clearance_status: TransportClearanceEnum = TransportClearanceEnum.CLEARED
    non_healable_holds: List[str] = Field(default_factory=list)
    remediation_notes: List[str] = Field(default_factory=list)
    prompt_token: str = ""

    @field_validator("scene_number", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        val = _validate_strict_int(v)
        if val < 1:
            raise ValueError("scene_number must be >= 1")
        return val

    @field_validator(
        "max_gvwr_utilization_pct",
        "max_axle_load_kg",
        "min_bridge_margin_kg",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @property
    def scene_index(self) -> int:
        return self.scene_number


class MasterTransportationFleetManifest(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    transportation_fleet_token: str = ""
    project_title: str = ""
    domain_archetype: str = "tech_hardware"
    storytelling_mode: str = "A"
    scenes: List[SceneTransportationFleetSpec] = Field(default_factory=list)
    total_vehicles: int = 0
    max_gvwr_utilization_pct: float = 0.0
    max_driver_on_duty_hours: float = 0.0
    min_driver_rest_hours: float = 12.0
    min_horizontal_clearance_m: float = 0.0
    min_vertical_clearance_m: float = 0.0
    max_curb_utilization_pct: float = 0.0
    max_unit_move_min: float = 0.0
    min_range_reserve_pct: float = 100.0
    total_fleet_co2e_kg: float = 0.0
    ev_hvo_fleet_share_pct: float = 0.0
    cleared: bool = True
    clearance_status: TransportClearanceEnum = TransportClearanceEnum.CLEARED
    non_healable_holds: List[str] = Field(default_factory=list)
    violations: List[str] = Field(default_factory=list)
    prompt_token: str = ""
    summary: str = ""

    @field_validator("total_vehicles", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        val = _validate_strict_int(v)
        if val < 0:
            raise ValueError("total_vehicles must be >= 0")
        return val

    @field_validator(
        "max_gvwr_utilization_pct",
        "max_driver_on_duty_hours",
        "min_driver_rest_hours",
        "min_horizontal_clearance_m",
        "min_vertical_clearance_m",
        "max_curb_utilization_pct",
        "max_unit_move_min",
        "min_range_reserve_pct",
        "total_fleet_co2e_kg",
        "ev_hvo_fleet_share_pct",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @property
    def scene_specs(self) -> List[SceneTransportationFleetSpec]:
        return self.scenes

    @property
    def transportation_fleet_cleared(self) -> bool:
        return self.cleared


# ---------------------------------------------------------------------------
# PM-FEAT-080: Camera Exposure, Incident Photometry, Optical ND/IR-Cut Stack, EMVA 1288 SNR & Pan-Judder Engine
# ---------------------------------------------------------------------------

class CinemaSensorProfileEnum(str, Enum):
    ARRI_ALEXA_35_S35 = "arri_alexa_35_s35"
    SONY_VENICE_2_8K_FF = "sony_venice_2_8k_ff"
    RED_VRAPTOR_VV_8K = "red_vraptor_vv_8k"
    ARRI_ALEXA_MINI_LF = "arri_alexa_mini_lf"


class NdFiltrationTypeEnum(str, Enum):
    NONE = "none"
    CLEAR_OPTICAL_FLAT = "clear_optical_flat"
    STANDARD_ND = "standard_nd"
    IRND_TRUE_COLOR = "irnd_true_color"
    FSND_FULL_SPECTRUM = "fsnd_full_spectrum"
    ROTAPOLA_IRND = "rotapola_irnd"


class ExposureClearanceEnum(str, Enum):
    CLEARED = "cleared"
    ADVISORY_HOLD = "advisory_hold"
    SENSOR_HIGHLIGHT_CLIP_HOLD = "sensor_highlight_clip_hold"
    IR_POLLUTION_CONTAMINATION_HOLD = "ir_pollution_contamination_hold"
    DIFFRACTION_SOFTENING_HOLD = "diffraction_softening_hold"
    LOW_LIGHT_SNR_COLLAPSE_HOLD = "low_light_snr_collapse_hold"
    PAN_JUDDER_STROBING_HOLD = "pan_judder_strobing_hold"


class IncidentPhotometrySpec(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    incident_lux: float = 1000.0
    t_stop: float = 2.8
    ei_iso: float = 800.0
    fps: float = 24.0
    shutter_angle_deg: float = 180.0
    shutter_time_s: float = 0.020833
    required_lux: float = 117.6
    effective_lux: float = 125.89
    delta_ev_stops: float = 0.10
    ideal_nd_od: float = 0.93
    sensor_highlight_stops: float = 8.0
    peak_specular_stops_above_mid: float = 6.5
    effective_highlight_headroom_stops: float = 7.90
    highlight_clip_stops: float = 0.0
    aperture_locked: bool = False
    nd_slot_available: bool = True

    @field_validator(
        "incident_lux",
        "t_stop",
        "ei_iso",
        "fps",
        "shutter_angle_deg",
        "shutter_time_s",
        "required_lux",
        "effective_lux",
        "delta_ev_stops",
        "ideal_nd_od",
        "sensor_highlight_stops",
        "peak_specular_stops_above_mid",
        "effective_highlight_headroom_stops",
        "highlight_clip_stops",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class OpticalNdStackSpec(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    nd_filtration_type: NdFiltrationTypeEnum = NdFiltrationTypeEnum.FSND_FULL_SPECTRUM
    nd_optical_density: float = 0.9
    polarizer_optical_density: float = 0.0
    total_optical_density: float = 0.9
    ir_cut_filter_present: bool = True
    filter_tray_size: str = "4x5.65 Panavision"
    pixel_pitch_um: float = 6.07
    airy_disk_um: float = 3.758
    airy_to_pitch_ratio: float = 0.619
    ir_pollution_risk: bool = False

    @field_validator(
        "nd_optical_density",
        "polarizer_optical_density",
        "total_optical_density",
        "pixel_pitch_um",
        "airy_disk_um",
        "airy_to_pitch_ratio",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class SensorEmvaSnrSpec(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    sensor_profile: CinemaSensorProfileEnum = CinemaSensorProfileEnum.ARRI_ALEXA_35_S35
    native_base_ei: float = 800.0
    full_well_capacity_e: float = 48000.0
    quantum_efficiency: float = 0.65
    read_noise_e: float = 2.1
    effective_gain: float = 1.0
    mid_gray_electrons: float = 5616.0
    effective_read_noise_e: float = 2.1
    snr_18_db: float = 37.49
    dynamic_range_stops: float = 14.48

    @field_validator(
        "native_base_ei",
        "full_well_capacity_e",
        "quantum_efficiency",
        "read_noise_e",
        "effective_gain",
        "mid_gray_electrons",
        "effective_read_noise_e",
        "snr_18_db",
        "dynamic_range_stops",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)


class PanJudderMotionSpec(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    hfov_deg: float = 44.0
    sensor_width_px: int = 4608
    pan_deg_per_sec: float = 4.0
    critical_pan_period_s: float = 7.0
    max_safe_pan_deg_per_sec: float = 6.29
    pan_judder_ratio: float = 0.636
    motion_blur_px: float = 8.73
    camera_move_locked: bool = False

    @field_validator(
        "hfov_deg",
        "pan_deg_per_sec",
        "critical_pan_period_s",
        "max_safe_pan_deg_per_sec",
        "pan_judder_ratio",
        "motion_blur_px",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @field_validator("sensor_width_px", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        val = _validate_strict_int(v)
        if val < 1:
            raise ValueError("sensor_width_px must be >= 1")
        return val


class SceneCameraExposureSpec(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    scene_number: int = Field(
        default=1,
        ge=1,
        validation_alias=AliasChoices("scene_number", "scene_index"),
    )
    scene_title: str = ""
    storytelling_mode: str = "A"
    photometry: IncidentPhotometrySpec = Field(default_factory=IncidentPhotometrySpec)
    nd_stack: OpticalNdStackSpec = Field(default_factory=OpticalNdStackSpec)
    sensor_snr: SensorEmvaSnrSpec = Field(default_factory=SensorEmvaSnrSpec)
    pan_motion: PanJudderMotionSpec = Field(default_factory=PanJudderMotionSpec)
    inter_scene_ev_jump_stops: float = 0.0
    clearance_status: ExposureClearanceEnum = ExposureClearanceEnum.CLEARED
    non_healable_holds: List[str] = Field(default_factory=list)
    remediation_notes: List[str] = Field(default_factory=list)
    prompt_token: str = ""

    @field_validator("scene_number", mode="before")
    @classmethod
    def _validate_ints(cls, v: Any) -> int:
        val = _validate_strict_int(v)
        if val < 1:
            raise ValueError("scene_number must be >= 1")
        return val

    @field_validator("inter_scene_ev_jump_stops", mode="before")
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @property
    def scene_index(self) -> int:
        return self.scene_number


class MasterCameraExposureManifest(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    camera_exposure_token: str = ""
    project_title: str = ""
    domain_archetype: str = "tech_hardware"
    storytelling_mode: str = "A"
    scenes: List[SceneCameraExposureSpec] = Field(default_factory=list)
    max_abs_delta_ev: float = 0.0
    max_highlight_clip_stops: float = 0.0
    max_inter_scene_ev_jump: float = 0.0
    max_airy_to_pitch_ratio: float = 0.0
    min_snr_18_db: float = 40.0
    min_dynamic_range_stops: float = 15.0
    max_pan_judder_ratio: float = 0.0
    max_nd_optical_density: float = 0.0
    cleared: bool = True
    clearance_status: ExposureClearanceEnum = ExposureClearanceEnum.CLEARED
    non_healable_holds: List[str] = Field(default_factory=list)
    violations: List[str] = Field(default_factory=list)
    prompt_token: str = ""
    summary: str = ""

    @field_validator(
        "max_abs_delta_ev",
        "max_highlight_clip_stops",
        "max_inter_scene_ev_jump",
        "max_airy_to_pitch_ratio",
        "min_snr_18_db",
        "min_dynamic_range_stops",
        "max_pan_judder_ratio",
        "max_nd_optical_density",
        mode="before",
    )
    @classmethod
    def _validate_finite_floats(cls, v: Any) -> float:
        return _validate_strict_finite_float(v)

    @property
    def scene_specs(self) -> List[SceneCameraExposureSpec]:
        return self.scenes

    @property
    def camera_exposure_cleared(self) -> bool:
        return self.cleared

class ScenePromptSpec(BaseModel):
    """Complete specification for a single 8-10 second video scene."""
    scene_index: int = Field(..., description="1-indexed scene number")
    timestamp_range: str = Field(..., description="e.g. '00:00 - 00:08' or '+10s extension'")
    scene_title: str
    regime: RegimeType = Field(default=RegimeType.REGIME_1_ATMOSPHERIC, description="Camera regime")
    action_beats: List[str] = Field(
        default_factory=list,
        max_length=3,
        description="Maximum 3 serialized cause-and-effect action beats for this 8-10s window"
    )
    kinetic_contact_chain: Optional[str] = Field(
        default=None,
        description="Initiation -> Contact Point -> Force Transfer -> Environmental Evidence -> Recovery Stance"
    )
    craft_camera: Optional[CraftCameraSpec] = Field(
        default=None,
        description="CRAFT camera specification for this shot"
    )
    diegetic_sonic: Optional[DiegeticSonicSpec] = Field(
        default=None,
        description="Scene-specific synchronized audio details"
    )
    omni_prose_prompt: str = Field(
        default="",
        description="The clean natural-language prose prompt ready to feed into Gemini Omni (NO markdown headers inside!)"
    )


    s3d_spec: Optional[SceneStereoscopicSpec] = Field(
        default=None,
        description="Scene Stereoscopic 3D metadata (PM-FEAT-029)"
    )
    accessibility_spec: Optional[SceneAccessibilityProfileSpec] = Field(
        default=None,
        description="Scene Accessibility & Audio Description profile (PM-FEAT-030)"
    )
    conversational_edit_deltas: List[str] = Field(
        default_factory=list,
        description="Curated single-turn edit variations (e.g. Turn 2 lighting adjustment)"
    )
    keyframe_spec: Optional[Any] = Field(
        default=None,
        description="Optional pre-rendered keyframe or SVG plate spec"
    )
    speed_ramp: Optional[SpeedRampCurveSpec] = Field(
        default=None,
        description="Dynamic speed ramp and motion timing specification"
    )
    scene_color_look: Optional[ColorLookSpec] = Field(
        default=None,
        description="Scene-specific ASC CDL color grading specification"
    )
    optical_lens: Optional[OpticalLensSpec] = Field(
        default=None,
        description="Scene-specific optical lens and sensor framing specification (PM-FEAT-007)"
    )
    virtual_production: Optional[VirtualProductionStageSpec] = Field(
        default=None,
        description="In-camera VFX / Virtual Production LED volume stage manifest (PM-FEAT-008)"
    )
    moco_rig: Optional[MocoRigSpec] = Field(
        default=None,
        description="Scene-specific motion control rig specification (PM-FEAT-009)"
    )
    lighting_rig: Optional[LightingRigSpec] = Field(
        default=None,
        description="Scene-specific studio lighting rig specification (PM-FEAT-010)"
    )
    dof_spec: Optional[Union[DepthOfFieldSpec, DomainDofSpec]] = Field(
        default=None,
        description="Scene-specific depth of field and rack focus specification (PM-FEAT-011)"
    )
    lut_spec: Optional[Union[ThreeDimensionalLutSpec, DomainLutSpec]] = Field(
        default=None,
        description="Scene-specific 3D LUT specification (PM-FEAT-012)"
    )
    spatial_audio: Optional[SpatialAudioSoundfieldSpec] = Field(
        default=None,
        description="Scene-specific 3D spatial audio and acoustic soundfield specification (PM-FEAT-013)"
    )
    vfx_compositing: Optional[VfxCompositingManifestSpec] = Field(
        default=None,
        description="Scene-specific multi-pass VFX compositing manifest (PM-FEAT-014)"
    )
    hdr_spec: Optional[HdrMetadataSpec] = Field(
        default=None,
        description="Scene-specific HDR10 / PQ / HLG broadcast signal specification (PM-FEAT-015)"
    )
    breakdown_sheet: Optional[ScriptBreakdownSheet] = Field(
        default=None,
        description="1st AD scene script breakdown sheet and element manifest (PM-FEAT-016)"
    )
    film_emulation: Optional[FilmStockSpec] = Field(
        default=None,
        description="Physical film stock grain, halation, and gate weave emulation (PM-FEAT-017)"
    )
    clapper_slate: Optional[ClapperSlateSpec] = Field(
        default=None,
        description="SMPTE 12M sync clapper slate and camera/sound take record (PM-FEAT-018)"
    )
    drone_flight: Optional[DroneFlightPathSpec] = Field(
        default=None,
        description="Scene-specific aerial drone flight path, GPS waypoints, and gimbal telemetry (PM-FEAT-019)"
    )
    reframe_spec: Optional[SceneReframeSpec] = Field(
        default=None,
        description="Scene-specific multi-aspect social reframe and safe-zone crop specification (PM-FEAT-021)"
    )
    broadcast_qc: Optional[SceneQcProfileSpec] = Field(
        default=None,
        description="Scene-specific Broadcast QC, PSE flash safety, and loudness profile (PM-FEAT-022)"
    )
    blocking_spec: Optional[SceneBlockingSpec] = Field(
        default=None,
        validation_alias=AliasChoices("blocking_spec", "continuity_blocking", "blocking"),
        description="Scene-specific 180-degree continuity axis, eyeline, and overhead blocking specification (PM-FEAT-023)"
    )
    review_signoff: Optional[SceneReviewSignoffSpec] = Field(
        default=None,
        validation_alias=AliasChoices("review_signoff", "review_spec", "client_review"),
        description="Scene-specific client review signoff, pin annotations, and revision gate (PM-FEAT-024)"
    )
    c2pa_provenance: Optional[SceneC2paProvenanceSpec] = Field(
        default=None,
        validation_alias=AliasChoices("c2pa_provenance", "provenance_spec", "content_credentials"),
        description="Scene-specific C2PA Content Credentials v2.1 and talent likeness disclosure (PM-FEAT-025)"
    )
    safety_risk: Optional[SceneSafetyRiskSpec] = Field(
        default=None,
        validation_alias=AliasChoices("safety_risk", "safety_spec", "jsa_spec"),
        description="Scene-specific on-set stunt, pyro/SFX, rigging, and environmental safety JSA (PM-FEAT-026)"
    )
    locale_tracks: List[LocalizedLineSpec] = Field(
        default_factory=list,
        description="Per-locale translated ADR/VO dialogue lines and lip-sync telemetry for this scene (PM-FEAT-027)"
    )
    edit_bridge_in: Optional[EditBridgeSpec] = Field(
        default=None,
        validation_alias=AliasChoices("edit_bridge_in", "audio_bridge_in", "j_l_bridge"),
        description="Incoming editorial J-Cut/L-Cut audio bridge entering this scene (PM-FEAT-028)"
    )
    art_continuity_spec: Optional[SceneArtContinuitySpec] = Field(
        default=None,
        description="Scene Wardrobe, Prop & Art Dressing continuity spec (PM-FEAT-031)"
    )
    compute_estimate_spec: Optional[SceneComputeEstimateSpec] = Field(
        default=None,
        description="Scene AI Compute, Take-Budget & Render Economics spec (PM-FEAT-032)"
    )
    motion_graphics_spec: Optional[SceneMotionGraphicsSpec] = Field(
        default=None,
        validation_alias=AliasChoices("motion_graphics_spec", "motion_graphics", "gfx_spec"),
        description="Scene Motion Graphics, Kinetic Typography & Brand End-Card spec (PM-FEAT-033)"
    )
    otio_sync_token: Optional[str] = Field(
        default=None,
        description="OpenTimelineIO frame-accurate sync token (PM-FEAT-034)"
    )
    render_job_spec: Optional[SceneRenderJobSpec] = Field(
        default=None,
        validation_alias=AliasChoices("render_job_spec", "render_job", "job_spec"),
        description="Scene Live-Render Job Orchestrator & Multi-Take QA specification (PM-FEAT-035)"
    )
    treatment_spec: Optional[TreatmentBoardSlideSpec] = Field(
        default=None,
        validation_alias=AliasChoices("treatment_spec", "pitch_slide"),
        description="Scene Executive Director's Treatment & Pitch Lookbook slide specification (PM-FEAT-036)"
    )
    imf_dcp_profile: Optional[ImfCompositionPlaylistSpec] = Field(
        default=None,
        validation_alias=AliasChoices("imf_dcp_profile", "imf_cpl"),
        description="Scene SMPTE IMF Composition Playlist & DCI DCP profile (PM-FEAT-037)"
    )
    voice_ducking_spec: Optional[SceneVoiceDuckingSpec] = Field(
        default=None,
        validation_alias=AliasChoices("voice_ducking_spec", "voice_ducking"),
        description="Scene voice casting, viseme lip-sync & stem sidechain ducking spec (PM-FEAT-038)"
    )
    color_scopes_spec: Optional[SceneScopeTelemetrySpec] = Field(
        default=None,
        validation_alias=AliasChoices("color_scopes_spec", "color_scopes"),
        description="Scene digital colorimetry, waveform/vectorscope telemetry & shot-match spec (PM-FEAT-039)"
    )
    archive_vault_token: Optional[str] = Field(
        default=None,
        description="RFC 8493 BagIt archive vault & asset checksum token (PM-FEAT-040)"
    )
    location_feasibility: Optional[SceneLocationFeasibilitySpec] = Field(
        default=None,
        validation_alias=AliasChoices("location_feasibility", "location_scout", "location_scout_spec"),
        description="Scene location scout feasibility, solar window, acoustic floor, and power draw (PM-FEAT-041)"
    )
    usd_stage_spec: Optional[SceneUsdStageSpec] = Field(
        default=None,
        validation_alias=AliasChoices("usd_stage_spec", "usd_stage"),
        description="Scene OpenUSD 3D pre-vis stage graph & spatial collision gate spec (PM-FEAT-042)"
    )
    matchmove_solve_spec: Optional[SceneMatchmoveSolveSpec] = Field(
        default=None,
        validation_alias=AliasChoices("matchmove_solve_spec", "matchmove_solve"),
        description="Scene VFX camera matchmove, Brown-Conrady distortion & rolling shutter spec (PM-FEAT-043)"
    )
    prompt_ab_spec: Optional[ScenePromptABSpec] = Field(
        default=None,
        validation_alias=AliasChoices("prompt_ab_spec", "prompt_ab"),
        description="Scene prompt A/B benchmark, attention budget & cross-dept conflict spec (PM-FEAT-044)"
    )
    script_supervisor_spec: Optional[SceneScriptSupervisorSpec] = Field(
        default=None,
        validation_alias=AliasChoices("script_supervisor_spec", "script_supervisor", "continuity_log"),
        description="Scene Script Supervisor continuity, circled takes & camera report spec (PM-FEAT-045)"
    )
    foley_me_spec: Optional[SceneMeDeliverySpec] = Field(
        default=None,
        validation_alias=AliasChoices("foley_me_spec", "foley_me", "foley_cue_spec"),
        description="Scene Foley cue sheet & M&E international stem isolation spec (PM-FEAT-046)"
    )
    rights_claims_spec: Optional[SceneRightsClaimsSpec] = Field(
        default=None,
        validation_alias=AliasChoices("rights_claims_spec", "rights_claims"),
        description="Scene commercial rights, legal disclaimer supers & music clearance spec (PM-FEAT-047)"
    )
    power_dmx_spec: Optional[ScenePowerDmxSpec] = Field(
        default=None,
        validation_alias=AliasChoices("power_dmx_spec", "power_dmx", "dmx_power_spec"),
        description="Scene set power load, DMX512 patch map & carbon telemetry spec (PM-FEAT-048)"
    )
    vfx_turnover_spec: Optional[VfxShotTurnoverSpec] = Field(
        default=None,
        validation_alias=AliasChoices("vfx_turnover_spec", "vfx_turnover", "vfx_shot_turnover"),
        description="Scene VFX shot turnover, handle-pull & vendor bid spec (PM-FEAT-049)"
    )
    scene_wrap_exposure_usd: Optional[float] = Field(
        default=None,
        validation_alias=AliasChoices("scene_wrap_exposure_usd", "wrap_exposure_usd"),
        description="Scene production insurance wrap & cost variance exposure in USD (PM-FEAT-050)"
    )
    conform_lock_spec: Optional[SceneConformLockSpec] = Field(
        default=None,
        validation_alias=AliasChoices("conform_lock_spec", "conform_lock"),
        description="Scene editorial conform & FFOA timecode lock specification (PM-FEAT-051)"
    )
    brand_safety_spec: Optional[BrandSafetyViolationSpec] = Field(
        default=None,
        validation_alias=AliasChoices("brand_safety_spec", "brand_guard_spec"),
        description="Scene brand safety guardrail evaluation or violation specification (PM-FEAT-052)"
    )
    dco_participation_spec: Optional[SceneDcoParticipationSpec] = Field(
        default=None,
        validation_alias=AliasChoices("dco_participation_spec", "dco_spec"),
        description="Scene DCO modular creative participation & shared-backbone specification (PM-FEAT-053)"
    )
    audio_turnover_spec: Optional[SceneAudioTurnoverSpec] = Field(
        default=None,
        validation_alias=AliasChoices("audio_turnover_spec", "aaf_turnover_spec"),
        description="Scene Pro Tools AAF/BWF audio turnover & handle-pull specification (PM-FEAT-054)"
    )
    equipment_package_spec: Optional[SceneEquipmentPackageSpec] = Field(
        default=None,
        validation_alias=AliasChoices("equipment_package_spec", "equipment_rental_spec", "equipment_package"),
        description="Scene Camera, Grip & Electric equipment rental package & checkout spec (PM-FEAT-055)"
    )
    casting_hmu_spec: Optional[SceneCastingHmuSpec] = Field(
        default=None,
        validation_alias=AliasChoices("casting_hmu_spec", "casting_hmu", "hmu_spec"),
        description="Scene casting roster, HMU continuity & talent residual spec (PM-FEAT-056)"
    )
    temporal_identity_spec: Optional[SceneTemporalIdentitySpec] = Field(
        default=None,
        validation_alias=AliasChoices("temporal_identity_spec", "temporal_identity"),
        description="Scene temporal identity lock, flicker index & boundary EV continuity spec (PM-FEAT-057)"
    )
    crew_comms_spec: Optional[SceneCrewCommsSpec] = Field(
        default=None,
        validation_alias=AliasChoices("crew_comms_spec", "crew_comms"),
        description="Scene active crew payroll, turnaround & walkie comms spec (PM-FEAT-058)"
    )
    packshot_lock_spec: Optional[ScenePackshotLockSpec] = Field(
        default=None,
        validation_alias=AliasChoices("packshot_lock_spec", "product_packshot", "packshot_lock"),
        description="Scene hero SKU packshot geometry lock, label OCR px & PBR shader spec (PM-FEAT-059)"
    )
    finance_allocation_spec: Optional[SceneFinanceAllocationSpec] = Field(
        default=None,
        validation_alias=AliasChoices("finance_allocation_spec", "production_finance", "finance_allocation"),
        description="Scene direct cost, PO encumbrance & tax-incentive tranche allocation spec (PM-FEAT-060)"
    )
    stunt_sfx_spec: Optional[SceneStuntSfxSpec] = Field(
        default=None,
        validation_alias=AliasChoices("stunt_sfx_spec", "stunt_sfx"),
        description="Scene precision stunt rigging physics, stopping distance, WLL & practical SFX spec (PM-FEAT-061)"
    )
    attention_saliency_spec: Optional[SceneAttentionSaliencySpec] = Field(
        default=None,
        validation_alias=AliasChoices("attention_saliency_spec", "attention_saliency"),
        description="Scene creative attention, visual saliency, clutter & ABCD hook-retention spec (PM-FEAT-062)"
    )
    storyboard_layers_spec: Optional[SceneStoryboardLayerSplitSpec] = Field(
        default=None,
        validation_alias=AliasChoices("storyboard_layers_spec", "storyboard_layers", "layer_split_spec"),
        description="Scene multi-layer storyboard decomposition, alpha matte & Z-plane parallax spec (PM-FEAT-063)"
    )
    post_finishing_spec: Optional[ScenePostFinishingSpec] = Field(
        default=None,
        validation_alias=AliasChoices("post_finishing_spec", "post_schedule_spec", "post_cpm_spec"),
        description="Scene post-production finishing hours, bottleneck department & CPM schedule spec (PM-FEAT-064)"
    )
    picture_car_spec: Optional[SceneConvoySpec] = Field(
        default=None,
        validation_alias=AliasChoices("picture_car_spec", "convoy_spec", "picture_car"),
        description="Scene picture car fleet, insert trailer payload & rolling roadblock convoy spec (PM-FEAT-065)"
    )
    volumetric_scan_spec: Optional[SceneVolumetricScanSpec] = Field(
        default=None,
        validation_alias=AliasChoices("volumetric_scan_spec", "lidar_spec", "volumetric_scan"),
        description="Scene volumetric LiDAR scanning, photogrammetry & 4D digital double spec (PM-FEAT-066)"
    )
    underwater_marine_spec: Optional[SceneUnderwaterSpec] = Field(
        default=None,
        validation_alias=AliasChoices("underwater_marine_spec", "underwater_spec", "marine_spec"),
        description="Scene underwater cinematography, optics & dive safety logistics spec (PM-FEAT-067)"
    )
    meteorological_spec: Optional[SceneMeteorologicalSpec] = Field(
        default=None,
        validation_alias=AliasChoices("meteorological_spec", "meteorological_forecast_spec", "weather_spec"),
        description="Scene meteorological microclimate, magic-hour window & weather cover spec (PM-FEAT-068)"
    )
    rf_spectrum_spec: Optional[SceneRfSpectrumSpec] = Field(
        default=None,
        validation_alias=AliasChoices("rf_spectrum_spec", "rf_spectrum"),
        description="Scene RF spectrum channel coordination, IMD3 analysis & genlock/PTP sync spec (PM-FEAT-069)"
    )
    mocap_capture_spec: Optional[SceneMocapCaptureSpec] = Field(
        default=None,
        validation_alias=AliasChoices("mocap_capture_spec", "mocap_capture"),
        description="Scene motion capture volume calibration, skeletal retargeting & HMC ergonomics spec (PM-FEAT-070)"
    )
    high_speed_tabletop_spec: Optional[SceneHighSpeedTabletopSpec] = Field(
        default=None,
        validation_alias=AliasChoices("high_speed_tabletop_spec", "high_speed_spec"),
        description="Scene high-speed tabletop burst, macro bellows optics & flicker/thermal safety spec (PM-FEAT-071)"
    )
    video_village_spec: Optional[SceneVideoVillageSpec] = Field(
        default=None,
        validation_alias=AliasChoices("video_village_spec", "signal_routing_spec"),
        description="Scene video village 12G-SDI / ST 2110 routing & reference monitor calibration spec (PM-FEAT-072)"
    )
    grip_crane_spec: Optional[SceneGripCraneSpec] = Field(
        default=None,
        validation_alias=AliasChoices("grip_crane_spec", "crane_rigging_spec"),
        description="Scene precision grip, telescoping crane stability, dolly track & stabilized head spec (PM-FEAT-073)"
    )
    set_construction_spec: Optional[SceneSetConstructionSpec] = Field(
        default=None,
        validation_alias=AliasChoices("set_construction_spec", "scenic_construction_spec"),
        description="Scene scenic construction platform/flat structural, NFPA 701 fire & stage HVAC thermal-acoustic spec (PM-FEAT-074)"
    )
    production_sound_spec: Optional[SceneProductionSoundSpec] = Field(
        default=None,
        validation_alias=AliasChoices("production_sound_spec", "sound_acoustics_spec"),
        description="Scene production sound, Sabine-Eyring acoustics, boom-lav phase & BWF roll spec (PM-FEAT-075)"
    )
    content_security_spec: Optional[SceneContentSecuritySpec] = Field(
        default=None,
        validation_alias=AliasChoices("content_security_spec", "tpn_security_spec"),
        description="Scene content security, MPA TPN access control, sightline hoarding & forensic watermark spec (PM-FEAT-076)"
    )
    set_medic_spec: Optional[SceneSetMedicSpec] = Field(
        default=None,
        validation_alias=AliasChoices("set_medic_spec", "medic_health_spec"),
        description="Scene Set Medic & occupational physiology WBGT, wind chill, NIOSH noise dosimetry & EMS trauma spec (PM-FEAT-077)"
    )
    ocio_aces_spec: Optional[SceneOcioAcesSpec] = Field(
        default=None,
        validation_alias=AliasChoices("ocio_aces_spec", "ocio_pipeline_spec"),
        description="Scene OpenColorIO OCIO v2.4 ACES 2.0 IDT matrix, spectral metamerism & AP1 gamut quantization spec (PM-FEAT-078)"
    )
    transportation_fleet_spec: Optional[SceneTransportationFleetSpec] = Field(
        default=None,
        validation_alias=AliasChoices("transportation_fleet_spec", "transport_fleet_spec", "fleet_spec"),
        description="Scene production transportation fleet axle/DOT bridge load, FMCSA HOS, basecamp swept-path & unit-move energy spec (PM-FEAT-079)"
    )
    camera_exposure_spec: Optional[SceneCameraExposureSpec] = Field(
        default=None,
        validation_alias=AliasChoices("camera_exposure_spec", "exposure_photometry_spec", "exposure_spec"),
        description="Scene camera exposure incident photometry, optical ND/IR-cut stack, EMVA 1288 SNR & pan-judder spec (PM-FEAT-080)"
    )

    @model_validator(mode="before")
    @classmethod
    def _validate_scene_prompt_aliases(cls, values: Any) -> Any:
        if isinstance(values, dict):
            if "omni_prose_prompt" not in values or not values.get("omni_prose_prompt"):
                if "visual_prompt_text" in values:
                    values["omni_prose_prompt"] = values["visual_prompt_text"]
                elif "prompt" in values:
                    values["omni_prose_prompt"] = values["prompt"]
            if "regime" not in values:
                values["regime"] = RegimeType.REGIME_1_ATMOSPHERIC
            if "action_beats" not in values:
                values["action_beats"] = []
        return values

    @model_validator(mode="before")
    @classmethod
    def normalize_scene_inputs(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "prompt_text" in data and "omni_prose_prompt" not in data:
                data["omni_prose_prompt"] = data["prompt_text"]
            if "camera_spec" in data and "craft_camera" not in data:
                data["craft_camera"] = data["camera_spec"]
            if "diegetic_sound" in data and "diegetic_sonic" not in data:
                data["diegetic_sonic"] = data["diegetic_sound"]
            if "color_look" in data and "scene_color_look" not in data:
                data["scene_color_look"] = data["color_look"]
            if "speed_ramp_spec" in data and "speed_ramp" not in data:
                data["speed_ramp"] = data["speed_ramp_spec"]
            if "speed_ramp_curve" in data and "speed_ramp" not in data:
                data["speed_ramp"] = data["speed_ramp_curve"]
            if "lens_spec" in data and "optical_lens" not in data:
                data["optical_lens"] = data["lens_spec"]
            if "optical_lens_spec" in data and "optical_lens" not in data:
                data["optical_lens"] = data["optical_lens_spec"]
            if "virtual_production_spec" in data and "virtual_production" not in data:
                data["virtual_production"] = data["virtual_production_spec"]
            if "vp_stage" in data and "virtual_production" not in data:
                data["virtual_production"] = data["vp_stage"]
            if "moco_rig_spec" in data and "moco_rig" not in data:
                data["moco_rig"] = data["moco_rig_spec"]
            if "moco" in data and "moco_rig" not in data:
                data["moco_rig"] = data["moco"]
            if "lighting_rig_spec" in data and "lighting_rig" not in data:
                data["lighting_rig"] = data["lighting_rig_spec"]
            if "lighting" in data and "lighting_rig" not in data and isinstance(data["lighting"], (dict, LightingRigSpec)):
                data["lighting_rig"] = data["lighting"]
            if "spatial_audio_spec" in data and "spatial_audio" not in data:
                data["spatial_audio"] = data["spatial_audio_spec"]
            if "soundfield" in data and "spatial_audio" not in data:
                data["spatial_audio"] = data["soundfield"]
            if "vfx_manifest" in data and "vfx_compositing" not in data:
                data["vfx_compositing"] = data["vfx_manifest"]
            if "vfx_compositing_spec" in data and "vfx_compositing" not in data:
                data["vfx_compositing"] = data["vfx_compositing_spec"]
            if "vfx" in data and "vfx_compositing" not in data and isinstance(data["vfx"], (dict, VfxCompositingManifestSpec)):
                data["vfx_compositing"] = data["vfx"]
            if "hdr_metadata" in data and "hdr_spec" not in data:
                data["hdr_spec"] = data["hdr_metadata"]
            if "hdr" in data and "hdr_spec" not in data and isinstance(data["hdr"], (dict, HdrMetadataSpec)):
                data["hdr_spec"] = data["hdr"]
            if "script_breakdown" in data and "breakdown_sheet" not in data:
                data["breakdown_sheet"] = data["script_breakdown"]
            if "breakdown" in data and "breakdown_sheet" not in data and isinstance(data["breakdown"], (dict, ScriptBreakdownSheet)):
                data["breakdown_sheet"] = data["breakdown"]
            if "film_spec" in data and "film_emulation" not in data:
                data["film_emulation"] = data["film_spec"]
            if "film_stock" in data and "film_emulation" not in data:
                data["film_emulation"] = data["film_stock"]
            if "film" in data and "film_emulation" not in data and isinstance(data["film"], (dict, FilmStockSpec)):
                data["film_emulation"] = data["film"]
            if "slate_spec" in data and "clapper_slate" not in data:
                data["clapper_slate"] = data["slate_spec"]
            if "slate" in data and "clapper_slate" not in data and isinstance(data["slate"], (dict, ClapperSlateSpec)):
                data["clapper_slate"] = data["slate"]
            if "clapper" in data and "clapper_slate" not in data:
                data["clapper_slate"] = data["clapper"]
            if "drone_flight_spec" in data and "drone_flight" not in data:
                data["drone_flight"] = data["drone_flight_spec"]
            if "drone_spec" in data and "drone_flight" not in data:
                data["drone_flight"] = data["drone_spec"]
            if "drone_path" in data and "drone_flight" not in data:
                data["drone_flight"] = data["drone_path"]
            if "drone" in data and "drone_flight" not in data and isinstance(data["drone"], (dict, DroneFlightPathSpec)):
                data["drone_flight"] = data["drone"]
            if "reframe" in data and "reframe_spec" not in data:
                data["reframe_spec"] = data["reframe"]
            if "aspect_reframe" in data and "reframe_spec" not in data:
                data["reframe_spec"] = data["aspect_reframe"]
            if "delivery_reframe" in data and "reframe_spec" not in data:
                data["reframe_spec"] = data["delivery_reframe"]
            if "qc_spec" in data and "broadcast_qc" not in data:
                data["broadcast_qc"] = data["qc_spec"]
            if "pse_qc" in data and "broadcast_qc" not in data:
                data["broadcast_qc"] = data["pse_qc"]
            if "trafficking_qc" in data and "broadcast_qc" not in data:
                data["broadcast_qc"] = data["trafficking_qc"]
            if "continuity_blocking" in data and "blocking_spec" not in data:
                data["blocking_spec"] = data["continuity_blocking"]
            if "blocking" in data and "blocking_spec" not in data and isinstance(data["blocking"], (dict, SceneBlockingSpec)):
                data["blocking_spec"] = data["blocking"]
            if "review_spec" in data and "review_signoff" not in data:
                data["review_signoff"] = data["review_spec"]
            if "client_review" in data and "review_signoff" not in data and isinstance(data["client_review"], (dict, SceneReviewSignoffSpec)):
                data["review_signoff"] = data["client_review"]
            if "provenance_spec" in data and "c2pa_provenance" not in data:
                data["c2pa_provenance"] = data["provenance_spec"]
            if "content_credentials" in data and "c2pa_provenance" not in data:
                data["c2pa_provenance"] = data["content_credentials"]
            if "safety_spec" in data and "safety_risk" not in data:
                data["safety_risk"] = data["safety_spec"]
            if "jsa_spec" in data and "safety_risk" not in data:
                data["safety_risk"] = data["jsa_spec"]
            if "locale_tracks" in data and data["locale_tracks"] is None:
                data["locale_tracks"] = []
            if "kinetic_contact_chain" in data and isinstance(data["kinetic_contact_chain"], KineticContactChain):
                data["kinetic_contact_chain"] = data["kinetic_contact_chain"].to_prompt_string()
            if "action_beats" in data and isinstance(data["action_beats"], list):
                norm_beats = []
                for b in data["action_beats"]:
                    if isinstance(b, str):
                        norm_beats.append(b)
                    elif isinstance(b, ActionBeatSpec):
                        norm_beats.append(str(b))
                    elif isinstance(b, dict):
                        desc = b.get("description") or b.get("action_description") or b.get("beat_title") or ""
                        title = b.get("beat_title") or f"Beat {b.get('beat_index', 1)}"
                        norm_beats.append(f"{title}: {desc}".strip())
                    else:
                        norm_beats.append(str(b))
                data["action_beats"] = norm_beats
        return data

    @property
    def scene_prompt(self) -> str:
        return self.omni_prose_prompt

    @scene_prompt.setter
    def scene_prompt(self, value: str) -> None:
        self.omni_prose_prompt = value

    @property
    def prompt_text(self) -> str:
        return self.omni_prose_prompt

    @prompt_text.setter
    def prompt_text(self, value: str) -> None:
        self.omni_prose_prompt = value

    @property
    def camera_spec(self) -> Optional[CraftCameraSpec]:
        return self.craft_camera

    @camera_spec.setter
    def camera_spec(self, value: Optional[CraftCameraSpec]) -> None:
        self.craft_camera = value

    @property
    def diegetic_sound(self) -> Optional[DiegeticSonicSpec]:
        return self.diegetic_sonic

    @diegetic_sound.setter
    def diegetic_sound(self, value: Optional[DiegeticSonicSpec]) -> None:
        self.diegetic_sonic = value

    @property
    def lens_spec(self) -> Optional[OpticalLensSpec]:
        return self.optical_lens

    @lens_spec.setter
    def lens_spec(self, value: Optional[OpticalLensSpec]) -> None:
        self.optical_lens = value

    @property
    def vp_stage(self) -> Optional[VirtualProductionStageSpec]:
        return self.virtual_production

    @vp_stage.setter
    def vp_stage(self, value: Optional[VirtualProductionStageSpec]) -> None:
        self.virtual_production = value

    @property
    def spatial_soundfield(self) -> Optional[SpatialAudioSoundfieldSpec]:
        return self.spatial_audio

    @spatial_soundfield.setter
    def spatial_soundfield(self, value: Optional[SpatialAudioSoundfieldSpec]) -> None:
        self.spatial_audio = value

    @property
    def vfx_manifest(self) -> Optional[VfxCompositingManifestSpec]:
        return self.vfx_compositing

    @vfx_manifest.setter
    def vfx_manifest(self, value: Optional[VfxCompositingManifestSpec]) -> None:
        self.vfx_compositing = value

    @property
    def drone_spec(self) -> Optional[DroneFlightPathSpec]:
        return self.drone_flight

    @drone_spec.setter
    def drone_spec(self, value: Optional[DroneFlightPathSpec]) -> None:
        self.drone_flight = value

    @property
    def reframe(self) -> Optional[SceneReframeSpec]:
        return self.reframe_spec

    @reframe.setter
    def reframe(self, value: Optional[SceneReframeSpec]) -> None:
        self.reframe_spec = value

    @property
    def aspect_reframe(self) -> Optional[SceneReframeSpec]:
        return self.reframe_spec

    @aspect_reframe.setter
    def aspect_reframe(self, value: Optional[SceneReframeSpec]) -> None:
        self.reframe_spec = value

    @property
    def delivery_reframe(self) -> Optional[SceneReframeSpec]:
        return self.reframe_spec

    @delivery_reframe.setter
    def delivery_reframe(self, value: Optional[SceneReframeSpec]) -> None:
        self.reframe_spec = value

    @property
    def qc_spec(self) -> Optional[SceneQcProfileSpec]:
        return self.broadcast_qc

    @qc_spec.setter
    def qc_spec(self, value: Optional[SceneQcProfileSpec]) -> None:
        self.broadcast_qc = value

    @property
    def pse_qc(self) -> Optional[SceneQcProfileSpec]:
        return self.broadcast_qc

    @pse_qc.setter
    def pse_qc(self, value: Optional[SceneQcProfileSpec]) -> None:
        self.broadcast_qc = value

    @property
    def trafficking_qc(self) -> Optional[SceneQcProfileSpec]:
        return self.broadcast_qc

    @trafficking_qc.setter
    def trafficking_qc(self, value: Optional[SceneQcProfileSpec]) -> None:
        self.broadcast_qc = value

    @property
    def continuity_blocking(self) -> Optional[SceneBlockingSpec]:
        return self.blocking_spec

    @continuity_blocking.setter
    def continuity_blocking(self, value: Optional[SceneBlockingSpec]) -> None:
        self.blocking_spec = value

    @property
    def blocking(self) -> Optional[SceneBlockingSpec]:
        return self.blocking_spec

    @blocking.setter
    def blocking(self, value: Optional[SceneBlockingSpec]) -> None:
        self.blocking_spec = value

    @property
    def review_spec(self) -> Optional[SceneReviewSignoffSpec]:
        return self.review_signoff

    @review_spec.setter
    def review_spec(self, value: Optional[SceneReviewSignoffSpec]) -> None:
        self.review_signoff = value

    @property
    def client_review(self) -> Optional[SceneReviewSignoffSpec]:
        return self.review_signoff

    @client_review.setter
    def client_review(self, value: Optional[SceneReviewSignoffSpec]) -> None:
        self.review_signoff = value

    @property
    def provenance_spec(self) -> Optional[SceneC2paProvenanceSpec]:
        return self.c2pa_provenance

    @provenance_spec.setter
    def provenance_spec(self, value: Optional[SceneC2paProvenanceSpec]) -> None:
        self.c2pa_provenance = value

    @property
    def content_credentials(self) -> Optional[SceneC2paProvenanceSpec]:
        return self.c2pa_provenance

    @content_credentials.setter
    def content_credentials(self, value: Optional[SceneC2paProvenanceSpec]) -> None:
        self.c2pa_provenance = value

    @property
    def safety_spec(self) -> Optional[SceneSafetyRiskSpec]:
        return self.safety_risk

    @safety_spec.setter
    def safety_spec(self, value: Optional[SceneSafetyRiskSpec]) -> None:
        self.safety_risk = value

    @property
    def jsa_spec(self) -> Optional[SceneSafetyRiskSpec]:
        return self.safety_risk

    @jsa_spec.setter
    def jsa_spec(self, value: Optional[SceneSafetyRiskSpec]) -> None:
        self.safety_risk = value

    @property
    def location_scout_spec(self) -> Optional[SceneLocationFeasibilitySpec]:
        return self.location_feasibility

    @location_scout_spec.setter
    def location_scout_spec(self, value: Optional[SceneLocationFeasibilitySpec]) -> None:
        self.location_feasibility = value

    @property
    def usd_stage(self) -> Optional[SceneUsdStageSpec]:
        return self.usd_stage_spec

    @usd_stage.setter
    def usd_stage(self, value: Optional[SceneUsdStageSpec]) -> None:
        self.usd_stage_spec = value

    @property
    def color_scopes(self) -> Optional[SceneScopeTelemetrySpec]:
        return self.color_scopes_spec

    @color_scopes.setter
    def color_scopes(self, value: Optional[SceneScopeTelemetrySpec]) -> None:
        self.color_scopes_spec = value

    @property
    def voice_ducking(self) -> Optional[SceneVoiceDuckingSpec]:
        return self.voice_ducking_spec

    @voice_ducking.setter
    def voice_ducking(self, value: Optional[SceneVoiceDuckingSpec]) -> None:
        self.voice_ducking_spec = value

    @property
    def imf_cpl(self) -> Optional[ImfCompositionPlaylistSpec]:
        return self.imf_dcp_profile

    @imf_cpl.setter
    def imf_cpl(self, value: Optional[ImfCompositionPlaylistSpec]) -> None:
        self.imf_dcp_profile = value

    @property
    def matchmove_solve(self) -> Optional[SceneMatchmoveSolveSpec]:
        return self.matchmove_solve_spec

    @matchmove_solve.setter
    def matchmove_solve(self, value: Optional[SceneMatchmoveSolveSpec]) -> None:
        self.matchmove_solve_spec = value

    @property
    def prompt_ab(self) -> Optional[ScenePromptABSpec]:
        return self.prompt_ab_spec

    @prompt_ab.setter
    def prompt_ab(self, value: Optional[ScenePromptABSpec]) -> None:
        self.prompt_ab_spec = value

    @property
    def script_supervisor(self) -> Optional[SceneScriptSupervisorSpec]:
        return self.script_supervisor_spec

    @script_supervisor.setter
    def script_supervisor(self, value: Optional[SceneScriptSupervisorSpec]) -> None:
        self.script_supervisor_spec = value

    @property
    def continuity_log(self) -> Optional[SceneScriptSupervisorSpec]:
        return self.script_supervisor_spec

    @continuity_log.setter
    def continuity_log(self, value: Optional[SceneScriptSupervisorSpec]) -> None:
        self.script_supervisor_spec = value

    @property
    def foley_me(self) -> Optional[SceneMeDeliverySpec]:
        return self.foley_me_spec

    @foley_me.setter
    def foley_me(self, value: Optional[SceneMeDeliverySpec]) -> None:
        self.foley_me_spec = value

    @property
    def foley_cue_spec(self) -> Optional[SceneMeDeliverySpec]:
        return self.foley_me_spec

    @foley_cue_spec.setter
    def foley_cue_spec(self, value: Optional[SceneMeDeliverySpec]) -> None:
        self.foley_me_spec = value

    @property
    def rights_claims(self) -> Optional[SceneRightsClaimsSpec]:
        return self.rights_claims_spec

    @rights_claims.setter
    def rights_claims(self, value: Optional[SceneRightsClaimsSpec]) -> None:
        self.rights_claims_spec = value

    @property
    def power_dmx(self) -> Optional[ScenePowerDmxSpec]:
        return self.power_dmx_spec

    @power_dmx.setter
    def power_dmx(self, value: Optional[ScenePowerDmxSpec]) -> None:
        self.power_dmx_spec = value

    @property
    def dmx_power_spec(self) -> Optional[ScenePowerDmxSpec]:
        return self.power_dmx_spec

    @dmx_power_spec.setter
    def dmx_power_spec(self, value: Optional[ScenePowerDmxSpec]) -> None:
        self.power_dmx_spec = value

    @property
    def vfx_turnover(self) -> Optional[VfxShotTurnoverSpec]:
        return self.vfx_turnover_spec

    @vfx_turnover.setter
    def vfx_turnover(self, value: Optional[VfxShotTurnoverSpec]) -> None:
        self.vfx_turnover_spec = value

    @property
    def vfx_shot_turnover(self) -> Optional[VfxShotTurnoverSpec]:
        return self.vfx_turnover_spec

    @vfx_shot_turnover.setter
    def vfx_shot_turnover(self, value: Optional[VfxShotTurnoverSpec]) -> None:
        self.vfx_turnover_spec = value

    @property
    def wrap_exposure_usd(self) -> Optional[float]:
        return self.scene_wrap_exposure_usd

    @wrap_exposure_usd.setter
    def wrap_exposure_usd(self, value: Optional[float]) -> None:
        self.scene_wrap_exposure_usd = value

    @property
    def conform_lock(self) -> Optional[SceneConformLockSpec]:
        return self.conform_lock_spec

    @conform_lock.setter
    def conform_lock(self, value: Optional[SceneConformLockSpec]) -> None:
        self.conform_lock_spec = value

    @property
    def brand_guard_spec(self) -> Optional[BrandSafetyViolationSpec]:
        return self.brand_safety_spec

    @brand_guard_spec.setter
    def brand_guard_spec(self, value: Optional[BrandSafetyViolationSpec]) -> None:
        self.brand_safety_spec = value

    @property
    def dco_spec(self) -> Optional[SceneDcoParticipationSpec]:
        return self.dco_participation_spec

    @dco_spec.setter
    def dco_spec(self, value: Optional[SceneDcoParticipationSpec]) -> None:
        self.dco_participation_spec = value

    @property
    def aaf_turnover_spec(self) -> Optional[SceneAudioTurnoverSpec]:
        return self.audio_turnover_spec

    @aaf_turnover_spec.setter
    def aaf_turnover_spec(self, value: Optional[SceneAudioTurnoverSpec]) -> None:
        self.audio_turnover_spec = value

    @property
    def equipment_rental_spec(self) -> Optional[SceneEquipmentPackageSpec]:
        return self.equipment_package_spec

    @equipment_rental_spec.setter
    def equipment_rental_spec(self, value: Optional[SceneEquipmentPackageSpec]) -> None:
        self.equipment_package_spec = value

    @property
    def equipment_package(self) -> Optional[SceneEquipmentPackageSpec]:
        return self.equipment_package_spec

    @equipment_package.setter
    def equipment_package(self, value: Optional[SceneEquipmentPackageSpec]) -> None:
        self.equipment_package_spec = value

    @property
    def casting_hmu(self) -> Optional[SceneCastingHmuSpec]:
        return self.casting_hmu_spec

    @casting_hmu.setter
    def casting_hmu(self, value: Optional[SceneCastingHmuSpec]) -> None:
        self.casting_hmu_spec = value

    @property
    def hmu_spec(self) -> Optional[SceneCastingHmuSpec]:
        return self.casting_hmu_spec

    @hmu_spec.setter
    def hmu_spec(self, value: Optional[SceneCastingHmuSpec]) -> None:
        self.casting_hmu_spec = value

    @property
    def temporal_identity(self) -> Optional[SceneTemporalIdentitySpec]:
        return self.temporal_identity_spec

    @temporal_identity.setter
    def temporal_identity(self, value: Optional[SceneTemporalIdentitySpec]) -> None:
        self.temporal_identity_spec = value

    @property
    def crew_comms(self) -> Optional[SceneCrewCommsSpec]:
        return self.crew_comms_spec

    @crew_comms.setter
    def crew_comms(self, value: Optional[SceneCrewCommsSpec]) -> None:
        self.crew_comms_spec = value

    @property
    def packshot_lock(self) -> Optional[ScenePackshotLockSpec]:
        return self.packshot_lock_spec

    @packshot_lock.setter
    def packshot_lock(self, value: Optional[ScenePackshotLockSpec]) -> None:
        self.packshot_lock_spec = value

    @property
    def product_packshot(self) -> Optional[ScenePackshotLockSpec]:
        return self.packshot_lock_spec

    @product_packshot.setter
    def product_packshot(self, value: Optional[ScenePackshotLockSpec]) -> None:
        self.packshot_lock_spec = value

    @property
    def finance_allocation(self) -> Optional[SceneFinanceAllocationSpec]:
        return self.finance_allocation_spec

    @finance_allocation.setter
    def finance_allocation(self, value: Optional[SceneFinanceAllocationSpec]) -> None:
        self.finance_allocation_spec = value

    @property
    def production_finance(self) -> Optional[SceneFinanceAllocationSpec]:
        return self.finance_allocation_spec

    @production_finance.setter
    def production_finance(self, value: Optional[SceneFinanceAllocationSpec]) -> None:
        self.finance_allocation_spec = value

    @property
    def stunt_sfx(self) -> Optional[SceneStuntSfxSpec]:
        return self.stunt_sfx_spec

    @stunt_sfx.setter
    def stunt_sfx(self, value: Optional[SceneStuntSfxSpec]) -> None:
        self.stunt_sfx_spec = value

    @property
    def attention_saliency(self) -> Optional[SceneAttentionSaliencySpec]:
        return self.attention_saliency_spec

    @attention_saliency.setter
    def attention_saliency(self, value: Optional[SceneAttentionSaliencySpec]) -> None:
        self.attention_saliency_spec = value

    @property
    def storyboard_layers(self) -> Optional[SceneStoryboardLayerSplitSpec]:
        return self.storyboard_layers_spec

    @storyboard_layers.setter
    def storyboard_layers(self, value: Optional[SceneStoryboardLayerSplitSpec]) -> None:
        self.storyboard_layers_spec = value

    @property
    def layer_split_spec(self) -> Optional[SceneStoryboardLayerSplitSpec]:
        return self.storyboard_layers_spec

    @layer_split_spec.setter
    def layer_split_spec(self, value: Optional[SceneStoryboardLayerSplitSpec]) -> None:
        self.storyboard_layers_spec = value

    @property
    def post_schedule_spec(self) -> Optional[ScenePostFinishingSpec]:
        return self.post_finishing_spec

    @post_schedule_spec.setter
    def post_schedule_spec(self, value: Optional[ScenePostFinishingSpec]) -> None:
        self.post_finishing_spec = value

    @property
    def post_cpm_spec(self) -> Optional[ScenePostFinishingSpec]:
        return self.post_finishing_spec

    @post_cpm_spec.setter
    def post_cpm_spec(self, value: Optional[ScenePostFinishingSpec]) -> None:
        self.post_finishing_spec = value

    @property
    def convoy_spec(self) -> Optional[SceneConvoySpec]:
        return self.picture_car_spec

    @convoy_spec.setter
    def convoy_spec(self, value: Optional[SceneConvoySpec]) -> None:
        self.picture_car_spec = value

    @property
    def lidar_spec(self) -> Optional[SceneVolumetricScanSpec]:
        return self.volumetric_scan_spec

    @lidar_spec.setter
    def lidar_spec(self, value: Optional[SceneVolumetricScanSpec]) -> None:
        self.volumetric_scan_spec = value

    @property
    def underwater_spec(self) -> Optional[SceneUnderwaterSpec]:
        return self.underwater_marine_spec

    @underwater_spec.setter
    def underwater_spec(self, value: Optional[SceneUnderwaterSpec]) -> None:
        self.underwater_marine_spec = value

    @property
    def marine_spec(self) -> Optional[SceneUnderwaterSpec]:
        return self.underwater_marine_spec

    @marine_spec.setter
    def marine_spec(self, value: Optional[SceneUnderwaterSpec]) -> None:
        self.underwater_marine_spec = value

    @property
    def meteorological_forecast_spec(self) -> Optional[SceneMeteorologicalSpec]:
        return self.meteorological_spec

    @meteorological_forecast_spec.setter
    def meteorological_forecast_spec(self, value: Optional[SceneMeteorologicalSpec]) -> None:
        self.meteorological_spec = value

    @property
    def weather_spec(self) -> Optional[SceneMeteorologicalSpec]:
        return self.meteorological_spec

    @weather_spec.setter
    def weather_spec(self, value: Optional[SceneMeteorologicalSpec]) -> None:
        self.meteorological_spec = value

    @property
    def rf_spectrum(self) -> Optional[SceneRfSpectrumSpec]:
        return self.rf_spectrum_spec

    @rf_spectrum.setter
    def rf_spectrum(self, value: Optional[SceneRfSpectrumSpec]) -> None:
        self.rf_spectrum_spec = value

    @property
    def mocap_capture(self) -> Optional[SceneMocapCaptureSpec]:
        return self.mocap_capture_spec

    @mocap_capture.setter
    def mocap_capture(self, value: Optional[SceneMocapCaptureSpec]) -> None:
        self.mocap_capture_spec = value

    @property
    def high_speed_spec(self) -> Optional[SceneHighSpeedTabletopSpec]:
        return self.high_speed_tabletop_spec

    @high_speed_spec.setter
    def high_speed_spec(self, value: Optional[SceneHighSpeedTabletopSpec]) -> None:
        self.high_speed_tabletop_spec = value

    @property
    def signal_routing_spec(self) -> Optional[SceneVideoVillageSpec]:
        return self.video_village_spec

    @signal_routing_spec.setter
    def signal_routing_spec(self, value: Optional[SceneVideoVillageSpec]) -> None:
        self.video_village_spec = value

    @property
    def crane_rigging_spec(self) -> Optional[SceneGripCraneSpec]:
        return self.grip_crane_spec

    @crane_rigging_spec.setter
    def crane_rigging_spec(self, value: Optional[SceneGripCraneSpec]) -> None:
        self.grip_crane_spec = value

    @property
    def scenic_construction_spec(self) -> Optional[SceneSetConstructionSpec]:
        return self.set_construction_spec

    @scenic_construction_spec.setter
    def scenic_construction_spec(self, value: Optional[SceneSetConstructionSpec]) -> None:
        self.set_construction_spec = value

    @property
    def sound_acoustics_spec(self) -> Optional[SceneProductionSoundSpec]:
        return self.production_sound_spec

    @sound_acoustics_spec.setter
    def sound_acoustics_spec(self, value: Optional[SceneProductionSoundSpec]) -> None:
        self.production_sound_spec = value

    @property
    def tpn_security_spec(self) -> Optional[SceneContentSecuritySpec]:
        return self.content_security_spec

    @tpn_security_spec.setter
    def tpn_security_spec(self, value: Optional[SceneContentSecuritySpec]) -> None:
        self.content_security_spec = value

    @property
    def medic_health_spec(self) -> Optional[SceneSetMedicSpec]:
        return self.set_medic_spec

    @medic_health_spec.setter
    def medic_health_spec(self, value: Optional[SceneSetMedicSpec]) -> None:
        self.set_medic_spec = value

    @property
    def ocio_pipeline_spec(self) -> Optional[SceneOcioAcesSpec]:
        return self.ocio_aces_spec

    @ocio_pipeline_spec.setter
    def ocio_pipeline_spec(self, value: Optional[SceneOcioAcesSpec]) -> None:
        self.ocio_aces_spec = value

    @property
    def transport_fleet_spec(self) -> Optional[SceneTransportationFleetSpec]:
        return self.transportation_fleet_spec

    @transport_fleet_spec.setter
    def transport_fleet_spec(self, value: Optional[SceneTransportationFleetSpec]) -> None:
        self.transportation_fleet_spec = value

    @property
    def fleet_spec(self) -> Optional[SceneTransportationFleetSpec]:
        return self.transportation_fleet_spec

    @fleet_spec.setter
    def fleet_spec(self, value: Optional[SceneTransportationFleetSpec]) -> None:
        self.transportation_fleet_spec = value

    @property
    def exposure_photometry_spec(self) -> Optional[SceneCameraExposureSpec]:
        return self.camera_exposure_spec

    @exposure_photometry_spec.setter
    def exposure_photometry_spec(self, value: Optional[SceneCameraExposureSpec]) -> None:
        self.camera_exposure_spec = value

    @property
    def exposure_spec(self) -> Optional[SceneCameraExposureSpec]:
        return self.camera_exposure_spec

    @exposure_spec.setter
    def exposure_spec(self, value: Optional[SceneCameraExposureSpec]) -> None:
        self.camera_exposure_spec = value

    def __setattr__(self, name: str, value: Any) -> None:
        if name in ("reframe", "aspect_reframe", "delivery_reframe"):
            super().__setattr__("reframe_spec", value)
            return
        if name in ("qc_spec", "pse_qc", "trafficking_qc"):
            super().__setattr__("broadcast_qc", value)
            return
        if name in ("continuity_blocking", "blocking"):
            super().__setattr__("blocking_spec", value)
            return
        if name in ("review_spec", "client_review"):
            super().__setattr__("review_signoff", value)
            return
        if name in ("provenance_spec", "content_credentials"):
            super().__setattr__("c2pa_provenance", value)
            return
        if name in ("safety_spec", "jsa_spec"):
            super().__setattr__("safety_risk", value)
            return
        if name in ("motion_graphics", "gfx_spec"):
            super().__setattr__("motion_graphics_spec", value)
            return
        if name == "location_scout_spec":
            super().__setattr__("location_feasibility", value)
            return
        if name == "usd_stage":
            super().__setattr__("usd_stage_spec", value)
            return
        if name == "color_scopes":
            super().__setattr__("color_scopes_spec", value)
            return
        if name == "voice_ducking":
            super().__setattr__("voice_ducking_spec", value)
            return
        if name == "imf_cpl":
            super().__setattr__("imf_dcp_profile", value)
            return
        if name == "matchmove_solve":
            super().__setattr__("matchmove_solve_spec", value)
            return
        if name == "prompt_ab":
            super().__setattr__("prompt_ab_spec", value)
            return
        if name in ("script_supervisor", "continuity_log"):
            super().__setattr__("script_supervisor_spec", value)
            return
        if name in ("foley_me", "foley_cue_spec"):
            super().__setattr__("foley_me_spec", value)
            return
        if name == "rights_claims":
            super().__setattr__("rights_claims_spec", value)
            return
        if name in ("power_dmx", "dmx_power_spec"):
            super().__setattr__("power_dmx_spec", value)
            return
        if name in ("vfx_turnover", "vfx_shot_turnover"):
            super().__setattr__("vfx_turnover_spec", value)
            return
        if name == "wrap_exposure_usd":
            super().__setattr__("scene_wrap_exposure_usd", value)
            return
        if name == "conform_lock":
            super().__setattr__("conform_lock_spec", value)
            return
        if name == "brand_guard_spec":
            super().__setattr__("brand_safety_spec", value)
            return
        if name == "dco_spec":
            super().__setattr__("dco_participation_spec", value)
            return
        if name == "aaf_turnover_spec":
            super().__setattr__("audio_turnover_spec", value)
            return
        if name in ("equipment_rental_spec", "equipment_package"):
            super().__setattr__("equipment_package_spec", value)
            return
        if name in ("casting_hmu", "hmu_spec"):
            super().__setattr__("casting_hmu_spec", value)
            return
        if name == "temporal_identity":
            super().__setattr__("temporal_identity_spec", value)
            return
        if name == "crew_comms":
            super().__setattr__("crew_comms_spec", value)
            return
        if name in ("product_packshot", "packshot_lock"):
            super().__setattr__("packshot_lock_spec", value)
            return
        if name in ("production_finance", "finance_allocation"):
            super().__setattr__("finance_allocation_spec", value)
            return
        if name == "stunt_sfx":
            super().__setattr__("stunt_sfx_spec", value)
            return
        if name == "attention_saliency":
            super().__setattr__("attention_saliency_spec", value)
            return
        if name in ("storyboard_layers", "layer_split_spec"):
            super().__setattr__("storyboard_layers_spec", value)
            return
        if name in ("post_schedule_spec", "post_cpm_spec"):
            super().__setattr__("post_finishing_spec", value)
            return
        if name in ("convoy_spec", "picture_car"):
            super().__setattr__("picture_car_spec", value)
            return
        if name in ("lidar_spec", "volumetric_scan"):
            super().__setattr__("volumetric_scan_spec", value)
            return
        if name in ("underwater_spec", "marine_spec"):
            super().__setattr__("underwater_marine_spec", value)
            return
        if name in ("meteorological_forecast_spec", "weather_spec"):
            super().__setattr__("meteorological_spec", value)
            return
        if name == "rf_spectrum":
            super().__setattr__("rf_spectrum_spec", value)
            return
        if name == "mocap_capture":
            super().__setattr__("mocap_capture_spec", value)
            return
        if name == "high_speed_spec":
            super().__setattr__("high_speed_tabletop_spec", value)
            return
        if name == "signal_routing_spec":
            super().__setattr__("video_village_spec", value)
            return
        if name == "crane_rigging_spec":
            super().__setattr__("grip_crane_spec", value)
            return
        if name == "scenic_construction_spec":
            super().__setattr__("set_construction_spec", value)
            return
        if name == "sound_acoustics_spec":
            super().__setattr__("production_sound_spec", value)
            return
        if name == "tpn_security_spec":
            super().__setattr__("content_security_spec", value)
            return
        if name == "medic_health_spec":
            super().__setattr__("set_medic_spec", value)
            return
        if name == "ocio_pipeline_spec":
            super().__setattr__("ocio_aces_spec", value)
            return
        if name in ("transport_fleet_spec", "fleet_spec"):
            super().__setattr__("transportation_fleet_spec", value)
            return
        if name in ("exposure_photometry_spec", "exposure_spec"):
            super().__setattr__("camera_exposure_spec", value)
            return
        super().__setattr__(name, value)

    @field_validator("action_beats")
    @classmethod
    def validate_action_beats_cap(cls, beats: List[str]) -> List[str]:
        if len(beats) > 3:
            raise ValueError(
                f"Action beats cap exceeded: found {len(beats)} beats. "
                f"Gemini Omni enforces a strict maximum of 3 serialized beats per 10-second window."
            )
        return beats


class MasterProductionBible(BaseModel):
    """Master Production Bible (Single Source of Truth 2.0)."""
    version: str = Field(default_factory=lambda: __version__, description="Omni Director schema version")
    project_title: str
    logline: str
    creative_regime: RegimeType
    storytelling_mode: StorytellingMode
    aspect_ratio: AspectRatio
    total_runtime_seconds: int = Field(default=32, ge=8, le=60)
    color_palette: List[str] = Field(
        default_factory=lambda: ["#2C3E50", "#E74C3C", "#ECF0F1", "#F39C12"],
        description="Hex color script codes"
    )
    characters: List[CharacterTurnaroundSpec] = Field(default_factory=list)
    environment: MasterEnvironmentSpec
    camera_rig: Optional[CraftCameraSpec] = None
    sonic_blueprint: DiegeticSonicSpec
    master_bgm: MasterBgmSpec
    nano_banana_assets: List[NanoBananaReference] = Field(
        ...,
        max_length=3,
        description="Gemini Omni accepts a maximum ceiling of 3 image references"
    )
    scenes: List[ScenePromptSpec]
    domain_archetype: Optional[str] = None
    master_color_look: Optional[ColorLookSpec] = Field(
        default=None,
        description="Master ASC CDL color grading specification and look preset"
    )
    master_audio_mixer: Optional[AudioStemMixerSpec] = Field(
        default=None,
        description="Master 4-stem post-production audio mixing blueprint"
    )
    master_lens_package: Optional[OpticalLensSpec] = Field(
        default=None,
        description="Master optical lens package and sensor framing specification (PM-FEAT-007)"
    )
    virtual_production: Optional[VirtualProductionStageSpec] = Field(
        default=None,
        description="Virtual Production LED Volume & Unreal Engine Stage Manifest (PM-FEAT-008)"
    )
    master_moco_rig: Optional[MocoRigSpec] = Field(
        default=None,
        description="Master motion control camera rig specification (PM-FEAT-009)"
    )
    master_lighting_rig: Optional[LightingRigSpec] = Field(
        default=None,
        description="Master studio lighting rig specification (PM-FEAT-010)"
    )
    master_dof_spec: Optional[Union[DepthOfFieldSpec, DomainDofSpec]] = Field(
        default=None,
        description="Master depth of field and optical focus specification (PM-FEAT-011)"
    )
    dof_spec: Optional[Union[DepthOfFieldSpec, DomainDofSpec]] = Field(
        default=None,
        description="Master depth of field and optical focus specification alias (PM-FEAT-011)"
    )
    master_lut_spec: Optional[Union[ThreeDimensionalLutSpec, DomainLutSpec]] = Field(
        default=None,
        description="Master 3D LUT grading profile specification (PM-FEAT-012)"
    )
    lut_spec: Optional[Union[ThreeDimensionalLutSpec, DomainLutSpec]] = Field(
        default=None,
        description="Master 3D LUT grading profile specification alias (PM-FEAT-012)"
    )
    master_spatial_audio: Optional[SpatialAudioSoundfieldSpec] = Field(
        default=None,
        description="Master 3D spatial audio soundfield and acoustic RIR specification (PM-FEAT-013)"
    )
    spatial_audio: Optional[SpatialAudioSoundfieldSpec] = Field(
        default=None,
        description="Master 3D spatial audio soundfield specification alias (PM-FEAT-013)"
    )
    master_vfx_manifest: Optional[VfxCompositingManifestSpec] = Field(
        default=None,
        description="Master multi-pass VFX compositing and render pass manifest (PM-FEAT-014)"
    )
    vfx_manifest: Optional[VfxCompositingManifestSpec] = Field(
        default=None,
        description="Master multi-pass VFX compositing manifest alias (PM-FEAT-014)"
    )
    master_hdr_spec: Optional[HdrMetadataSpec] = Field(
        default=None,
        description="Master HDR10 / PQ / HLG signal and color volume specification (PM-FEAT-015)"
    )
    hdr_spec: Optional[HdrMetadataSpec] = Field(
        default=None,
        description="Master HDR specification alias (PM-FEAT-015)"
    )
    master_stripboard_schedule: Optional[MasterStripboardScheduleSpec] = Field(
        default=None,
        description="Master 1st AD stripboard production schedule and script breakdown (PM-FEAT-016)"
    )
    stripboard_schedule: Optional[MasterStripboardScheduleSpec] = Field(
        default=None,
        description="Master stripboard schedule alias (PM-FEAT-016)"
    )
    master_film_emulation: Optional[FilmStockSpec] = Field(
        default=None,
        description="Master physical film stock grain, halation, and gate weave emulation (PM-FEAT-017)"
    )
    film_emulation: Optional[FilmStockSpec] = Field(
        default=None,
        description="Master film stock emulation alias (PM-FEAT-017)"
    )
    master_slate_spec: Optional[MasterProductionSlateSpec] = Field(
        default=None,
        description="Master SMPTE 12M production slate specification and ASC-MHL manifest (PM-FEAT-018)"
    )
    slate_spec: Optional[MasterProductionSlateSpec] = Field(
        default=None,
        description="Master slate specification alias (PM-FEAT-018)"
    )
    master_drone_spec: Optional[DroneFlightPathSpec] = Field(
        default=None,
        description="Master aerial drone flight path and GPS mission specification (PM-FEAT-019)"
    )
    drone_spec: Optional[DroneFlightPathSpec] = Field(
        default=None,
        description="Master drone flight path specification alias (PM-FEAT-019)"
    )
    master_drone_flight: Optional[DroneFlightPathSpec] = Field(
        default=None,
        description="Master drone flight path specification alias (PM-FEAT-019)"
    )
    drone_flight: Optional[DroneFlightPathSpec] = Field(
        default=None,
        description="Master drone flight path specification alias (PM-FEAT-019)"
    )
    master_aicp_bid: Optional[MasterAicpBidSpec] = Field(
        default=None,
        description="Master AICP commercial production bid and budget breakdown top sheet (PM-FEAT-020)"
    )
    aicp_bid: Optional[MasterAicpBidSpec] = Field(
        default=None,
        description="Master AICP commercial bid alias (PM-FEAT-020)"
    )
    master_aicp_budget: Optional[MasterAicpBidSpec] = Field(
        default=None,
        description="Master AICP commercial budget alias (PM-FEAT-020)"
    )
    aicp_budget: Optional[MasterAicpBidSpec] = Field(
        default=None,
        description="Master AICP commercial budget alias (PM-FEAT-020)"
    )
    master_reframe_manifest: Optional[DeliveryReframeManifestSpec] = Field(
        default=None,
        description="Master multi-aspect social reframe, safe-zone crop matrix, and cutdown manifest (PM-FEAT-021)"
    )
    reframe_manifest: Optional[DeliveryReframeManifestSpec] = Field(
        default=None,
        description="Master reframe manifest alias (PM-FEAT-021)"
    )
    delivery_reframe: Optional[DeliveryReframeManifestSpec] = Field(
        default=None,
        description="Master delivery reframe manifest alias (PM-FEAT-021)"
    )
    master_broadcast_qc: Optional[MasterBroadcastQcSpec] = Field(
        default=None,
        description="Master Broadcast QC certificate, loudness, PSE flash safety, and rights clearance manifest (PM-FEAT-022)"
    )
    broadcast_qc: Optional[MasterBroadcastQcSpec] = Field(
        default=None,
        description="Master broadcast QC alias (PM-FEAT-022)"
    )
    qc_manifest: Optional[MasterBroadcastQcSpec] = Field(
        default=None,
        description="Master QC manifest alias (PM-FEAT-022)"
    )
    trafficking_spec: Optional[MasterBroadcastQcSpec] = Field(
        default=None,
        description="Master broadcast trafficking spec alias (PM-FEAT-022)"
    )
    master_continuity_blocking: Optional[MasterContinuityBlockingSpec] = Field(
        default=None,
        validation_alias=AliasChoices("master_continuity_blocking", "continuity_blocking", "blocking_floorplan"),
        description="Master 180-degree continuity axis, 30-degree rule, and overhead blocking floorplan manifest (PM-FEAT-023)"
    )
    continuity_blocking: Optional[MasterContinuityBlockingSpec] = Field(
        default=None,
        description="Master continuity blocking alias (PM-FEAT-023)"
    )
    blocking_floorplan: Optional[MasterContinuityBlockingSpec] = Field(
        default=None,
        description="Master blocking floorplan alias (PM-FEAT-023)"
    )
    master_client_review: Optional[MasterClientReviewSpec] = Field(
        default=None,
        validation_alias=AliasChoices("master_client_review", "client_review", "review_manifest"),
        description="Master client review signoff, timestamped annotations, and live-render gate manifest (PM-FEAT-024)"
    )
    client_review: Optional[MasterClientReviewSpec] = Field(
        default=None,
        description="Master client review alias (PM-FEAT-024)"
    )
    review_manifest: Optional[MasterClientReviewSpec] = Field(
        default=None,
        description="Master review manifest alias (PM-FEAT-024)"
    )
    master_c2pa_provenance: Optional[MasterC2paProvenanceSpec] = Field(
        default=None,
        validation_alias=AliasChoices("master_c2pa_provenance", "c2pa_provenance", "content_credentials", "provenance_manifest"),
        description="Master C2PA Content Credentials v2.1 manifest and talent likeness disclosure (PM-FEAT-025)"
    )
    c2pa_provenance: Optional[MasterC2paProvenanceSpec] = Field(
        default=None,
        description="Master C2PA provenance alias (PM-FEAT-025)"
    )
    content_credentials: Optional[MasterC2paProvenanceSpec] = Field(
        default=None,
        description="Master C2PA content credentials alias (PM-FEAT-025)"
    )
    provenance_manifest: Optional[MasterC2paProvenanceSpec] = Field(
        default=None,
        description="Master C2PA provenance manifest alias (PM-FEAT-025)"
    )
    master_safety_risk: Optional[MasterSafetyRiskSpec] = Field(
        default=None,
        validation_alias=AliasChoices("master_safety_risk", "safety_risk", "safety_manifest", "jsa_manifest"),
        description="Master on-set stunt, pyro/SFX, rigging, and environmental safety JSA manifest (PM-FEAT-026)"
    )
    safety_risk: Optional[MasterSafetyRiskSpec] = Field(
        default=None,
        description="Master safety risk alias (PM-FEAT-026)"
    )
    safety_manifest: Optional[MasterSafetyRiskSpec] = Field(
        default=None,
        description="Master safety manifest alias (PM-FEAT-026)"
    )
    jsa_manifest: Optional[MasterSafetyRiskSpec] = Field(
        default=None,
        description="Master JSA manifest alias (PM-FEAT-026)"
    )
    localization_manifest: Optional[LocalizationManifestSpec] = Field(
        default=None,
        validation_alias=AliasChoices(
            "localization_manifest", "master_localization_manifest", "master_localization", "adr_manifest"
        ),
        description="Master multi-territory localization, ADR dubbing, lip-sync timing, and safe-supers manifest (PM-FEAT-027)"
    )
    spotting_manifest: Optional[SpottingManifestSpec] = Field(
        default=None,
        validation_alias=AliasChoices(
            "spotting_manifest", "master_spotting_manifest", "master_spotting", "editorial_spotting"
        ),
        description="Master editorial J-Cut/L-Cut audio bridge, BPM beat-grid sync, and music/foley spotting manifest (PM-FEAT-028)"
    )


    master_s3d_spec: Optional[MasterSpatialVideoSpec] = Field(
        default=None,
        validation_alias=AliasChoices("master_s3d_spec", "master_s3d", "s3d_manifest"),
        description="Master Spatial Video & Stereoscopic 3D spec (PM-FEAT-029)"
    )
    master_accessibility_spec: Optional[MasterAccessibilitySpec] = Field(
        default=None,
        validation_alias=AliasChoices("master_accessibility_spec", "master_accessibility", "accessibility_manifest"),
        description="Master Accessibility & Audio Description spec (PM-FEAT-030)"
    )
    master_wardrobe_prop_bible: Optional[MasterWardrobePropBible] = Field(
        default=None,
        validation_alias=AliasChoices("master_wardrobe_prop_bible", "wardrobe_prop_bible", "art_continuity_bible"),
        description="Master Wardrobe, Prop & Art Continuity Bible (PM-FEAT-031)"
    )
    master_render_economics_spec: Optional[MasterRenderEconomicsManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_render_economics_spec", "render_economics_manifest", "render_economics_spec"),
        description="Master AI Compute, Take-Budget & Render Economics Manifest (PM-FEAT-032)"
    )
    master_motion_graphics: Optional[MasterMotionGraphicsManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_motion_graphics", "motion_graphics_manifest", "motion_graphics_spec"),
        description="Master Motion Graphics, Kinetic Typography & Brand End-Card Manifest (PM-FEAT-033)"
    )
    master_otio_coherence: Optional[MasterOtioCoherenceManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_otio_coherence", "otio_coherence_manifest", "otio_manifest"),
        description="Master OpenTimelineIO Multi-Track & Cross-Department Coherence Manifest (PM-FEAT-034)"
    )
    master_render_jobs: Optional[MasterRenderJobManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_render_jobs", "render_jobs_manifest", "render_job_manifest"),
        description="Master Live-Render Job Orchestrator & Multi-Take Visual QA Manifest (PM-FEAT-035)"
    )
    master_pitch_treatment: Optional[MasterPitchTreatmentSpec] = Field(
        default=None,
        validation_alias=AliasChoices("master_pitch_treatment", "pitch_treatment", "director_treatment"),
        description="Master Executive Director's Treatment & Print-Ready Pitch Lookbook Manifest (PM-FEAT-036)"
    )
    master_imf_dcp: Optional[MasterImfDcpManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_imf_dcp", "imf_dcp_manifest", "imf_manifest"),
        description="Master SMPTE IMF Supplemental Packaging & DCI Theatrical DCP Manifest (PM-FEAT-037)"
    )
    master_voice_ducking: Optional[MasterVoiceDuckingManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_voice_ducking", "voice_casting_manifest", "ducking_manifest"),
        description="Master Voice Casting, Viseme Lip-Sync & Automated Stem Sidechain Ducking Manifest (PM-FEAT-038)"
    )
    master_color_scopes: Optional[MasterColorScopesManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_color_scopes", "color_scopes_manifest", "color_scopes"),
        description="Master Digital Colorimetry Scopes & Inter-Scene Shot-Match Continuity Manifest (PM-FEAT-039)"
    )
    master_archive_vault: Optional[MasterArchiveVaultManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_archive_vault", "archive_vault_manifest", "archive_vault"),
        description="Master RFC 8493 BagIt Archive Vault & Agency Delivery Packaging Manifest (PM-FEAT-040)"
    )
    master_location_scout: Optional[MasterLocationScoutManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_location_scout", "location_scout_manifest", "location_scout"),
        description="Master Location Scout, Solar Ephemeris, Acoustic Floor & Permit Risk Manifest (PM-FEAT-041)"
    )
    master_usd_stage: Optional[MasterUsdStageManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_usd_stage", "usd_stage_manifest", "usd_stage"),
        description="Master OpenUSD (.usda) 3D Pre-Vis Stage Graph & Spatial Collision Gate Manifest (PM-FEAT-042)"
    )
    master_matchmove: Optional[MasterMatchmoveManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_matchmove", "matchmove_manifest", "vfx_matchmove"),
        description="Master VFX Camera Matchmove, Lens Distortion & Rolling-Shutter Manifest (PM-FEAT-043)"
    )
    master_prompt_ab: Optional[MasterPromptABManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_prompt_ab", "prompt_ab_manifest", "prompt_ab"),
        description="Master Prompt A/B Benchmark & Cross-Department Coherence Manifest (PM-FEAT-044)"
    )
    master_script_supervisor: Optional[MasterScriptSupervisorManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_script_supervisor", "script_supervisor", "dailies_manifest"),
        description="Master Script Supervisor Continuity Log, Camera Report & DPR Manifest (PM-FEAT-045)"
    )
    master_foley_me: Optional[MasterFoleyMeManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_foley_me", "foley_me", "me_delivery"),
        description="Master Foley Cue Sheet & International M&E Stem Delivery Manifest (PM-FEAT-046)"
    )
    master_rights_claims: Optional[MasterRightsClaimsManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_rights_claims", "rights_claims"),
        description="Master Commercial Rights, Legal Disclaimer Supers & Music/Talent Clearance Manifest (PM-FEAT-047)"
    )
    master_power_dmx: Optional[MasterPowerDmxSustainabilityManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_power_dmx", "power_dmx_sustainability", "power_dmx"),
        description="Master Set Power Load, DMX512 Patching & Carbon Sustainability Manifest (PM-FEAT-048)"
    )
    master_vfx_turnover: Optional[MasterVfxTurnoverManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_vfx_turnover", "vfx_turnover_manifest", "vfx_turnover"),
        description="Master VFX Shot Turnover, Handle-Pull ALE & Vendor Bid Manifest (PM-FEAT-049)"
    )
    master_insurance_wrap: Optional[MasterInsuranceWrapManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_insurance_wrap", "insurance_wrap_manifest", "insurance_wrap"),
        description="Master Production Insurance, COI, Guild Fringe & Wrap Cost Variance Manifest (PM-FEAT-050)"
    )
    master_editorial_conform: Optional[MasterEditorialConformManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_editorial_conform", "editorial_conform", "editorial_conform_manifest"),
        description="Master Broadcast Ad-ID, FFOA Timecode Conform & Multi-Channel Mezzanine Trafficking Manifest (PM-FEAT-051)"
    )
    master_brand_revision: Optional[MasterBrandRevisionManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_brand_revision", "brand_revision", "brand_revision_manifest"),
        description="Master Brand Safety Guardrails, Delta-E Color Lock & Client Revision Patch Manifest (PM-FEAT-052)"
    )
    master_dco_matrix: Optional[MasterDcoCampaignMatrixManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_dco_matrix", "dco_matrix", "dco_campaign_matrix"),
        description="Master Multi-Variant DCO Creative Matrix & Compute Deduplication Manifest (PM-FEAT-053)"
    )
    master_audio_turnover: Optional[MasterAudioTurnoverManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_audio_turnover", "audio_turnover", "audio_aaf_turnover"),
        description="Master Pro Tools AAF/OMF Audio Turnover, BWF Stems & Picture-Lock Re-Conform Manifest (PM-FEAT-054)"
    )
    master_equipment_rental: Optional[MasterEquipmentRentalManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_equipment_rental", "equipment_rental", "equipment_rental_manifest"),
        description="Master Camera, Grip & Electric Equipment Rental Package, Prep-House Checkout & Truck-Pack Logistics Manifest (PM-FEAT-055)"
    )
    master_casting_hmu: Optional[MasterCastingHmuManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_casting_hmu", "casting_hmu", "casting_hmu_manifest"),
        description="Master Casting Roster, Hair/Makeup/Prosthetics Continuity & SAG-AFTRA Session/Residual Ledger Manifest (PM-FEAT-056)"
    )
    master_temporal_identity: Optional[MasterTemporalIdentityManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_temporal_identity", "temporal_identity", "temporal_identity_manifest"),
        description="Master Temporal Identity Lock & Multi-Clip Consistency QA Manifest (PM-FEAT-057)"
    )
    master_crew_payroll_comms: Optional[MasterCrewPayrollCommsManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_crew_payroll_comms", "crew_payroll_comms", "crew_comms_manifest"),
        description="Master Crew Payroll, Union Signatory & Walkie-Talkie Comms Channel Matrix Manifest (PM-FEAT-058)"
    )
    master_product_packshot: Optional[MasterProductPackshotManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_product_packshot", "product_packshot", "packshot_manifest"),
        description="Master Hero Product / SKU Packshot Geometry Lock, Label OCR Legibility & PBR Look-Dev Manifest (PM-FEAT-059)"
    )
    master_production_finance: Optional[MasterProductionFinanceManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_production_finance", "production_finance", "finance_manifest"),
        description="Master Commercial Cash-Flow Milestone Billing, PO Encumbrance & Tax-Incentive Rebate Manifest (PM-FEAT-060)"
    )
    master_stunt_sfx: Optional[MasterStuntSfxManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_stunt_sfx", "stunt_sfx", "stunt_sfx_manifest"),
        description="Master Stunt Rigging, Practical SFX Physics & WLL/OSHA Compliance Manifest (PM-FEAT-061)"
    )
    master_attention_saliency: Optional[MasterAttentionSaliencyManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_attention_saliency", "attention_saliency", "attention_saliency_manifest"),
        description="Master Creative Attention, Visual Saliency & ABCD Hook-Retention Pre-Testing Manifest (PM-FEAT-062)"
    )
    master_storyboard_layers: Optional[MasterStoryboardLayersManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_storyboard_layers", "storyboard_layers", "storyboard_layers_manifest"),
        description="Master Multi-Layer Storyboard Decomposition, Alpha Matte & Z-Plane Parallax Manifest (PM-FEAT-063)"
    )
    master_post_schedule_cpm: Optional[MasterPostScheduleCpmManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_post_schedule_cpm", "post_schedule_cpm", "post_schedule_manifest"),
        description="Master Post-Production Critical-Path (CPM) Finishing Schedule & Suite Bookings Manifest (PM-FEAT-064)"
    )
    master_picture_car: Optional[MasterPictureCarManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_picture_car", "picture_car", "picture_car_manifest"),
        description="Master Picture Car Fleet, Insert Trailer & Rolling Roadblock ITC Manifest (PM-FEAT-065)"
    )
    master_volumetric_scan: Optional[MasterVolumetricScanManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_volumetric_scan", "volumetric_scan", "volumetric_scan_manifest"),
        description="Master Volumetric LiDAR Scanning, Photogrammetry & Digital Double Manifest (PM-FEAT-066)"
    )
    master_underwater_marine: Optional[MasterUnderwaterMarineManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_underwater_marine", "underwater_marine", "underwater_manifest", "master_marine"),
        description="Master Underwater Cinematography, Submersible Optics & Dive Safety Manifest (PM-FEAT-067)"
    )
    master_meteorological_forecast: Optional[MasterMeteorologicalManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_meteorological_forecast", "meteorological_forecast", "meteorology_manifest", "master_meteorological"),
        description="Master Meteorological Tracking & Atmospheric Magic-Hour Forecasting Manifest (PM-FEAT-068)"
    )
    master_rf_spectrum: Optional[MasterRfSpectrumManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_rf_spectrum", "rf_spectrum", "rf_spectrum_manifest"),
        description="Master On-Set RF Spectrum Coordination, IMD3 Collision Analysis & PTP/Genlock Sync Manifest (PM-FEAT-069)"
    )
    master_mocap_capture: Optional[MasterMocapCaptureManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_mocap_capture", "mocap_capture", "mocap_capture_manifest"),
        description="Master Motion Capture Volume Calibration, Skeletal Retargeting & Facial Rig Manifest (PM-FEAT-070)"
    )
    master_high_speed_tabletop: Optional[MasterHighSpeedTabletopManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_high_speed_tabletop", "high_speed_tabletop", "high_speed_manifest"),
        description="Master High-Speed Tabletop Cinematography, Macro Bellows Optics & Flicker/Thermal Safety Manifest (PM-FEAT-071)"
    )
    master_video_village: Optional[MasterVideoVillageManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_video_village", "video_village", "signal_topology_manifest"),
        description="Master Video Village Signal Topology, 12G-SDI / ST 2110 IP Routing & Reference Monitor Calibration Manifest (PM-FEAT-072)"
    )
    master_grip_crane: Optional[MasterGripCraneManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_grip_crane", "grip_crane", "grip_crane_manifest"),
        description="Master Precision Grip, Telescoping Crane (Technocrane), Dolly Track & Stabilized Remote Head Manifest (PM-FEAT-073)"
    )
    master_set_construction: Optional[MasterSetConstructionManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_set_construction", "set_construction", "scenic_construction_manifest"),
        description="Master Scenic Construction, Structural Platform/Flat Engineering, NFPA 701 Fire-Marshal & Stage HVAC Thermal-Acoustic Manifest (PM-FEAT-074)"
    )
    master_production_sound: Optional[MasterProductionSoundManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_production_sound", "production_sound", "production_sound_manifest"),
        description="Master Production Sound, Sabine-Eyring Room Acoustics, Boom-to-Lav Phase Delay & Multi-Track BWF Manifest (PM-FEAT-075)"
    )
    master_content_security: Optional[MasterContentSecurityManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_content_security", "content_security", "content_security_manifest", "mpa_tpn_manifest"),
        description="Master Content Security & MPA TPN Production Security, Forensic Steganography & Telephoto Standoff Hoarding Manifest (PM-FEAT-076)"
    )
    master_set_medic: Optional[MasterSetMedicManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_set_medic", "set_medic_manifest", "set_medic"),
        description="Master Set Medic & Occupational Physiology WBGT, Wind Chill, NIOSH Noise Dosimetry & EMS Trauma Readiness Manifest (PM-FEAT-077)"
    )
    master_ocio_aces: Optional[MasterOcioAcesManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_ocio_aces", "ocio_aces_manifest", "ocio_pipeline", "ocio_aces"),
        description="Master OpenColorIO OCIO v2.4 ACES 2.0 Color Pipeline, IDT Matrix, Spectral Metamerism & AP1 Gamut Manifest (PM-FEAT-078)"
    )
    master_transportation_fleet: Optional[MasterTransportationFleetManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_transportation_fleet", "transportation_fleet_manifest", "master_transport_fleet", "transportation_fleet"),
        description="Master Production Transportation Fleet Axle/DOT Bridge Weight, FMCSA HOS, Basecamp Swept-Path & Unit-Move Energy Manifest (PM-FEAT-079)"
    )
    master_camera_exposure: Optional[MasterCameraExposureManifest] = Field(
        default=None,
        validation_alias=AliasChoices("master_camera_exposure", "camera_exposure_manifest", "master_exposure_photometry", "camera_exposure"),
        description="Master Camera Exposure Incident Photometry, Optical ND/IR-Cut Stack, EMVA 1288 SNR & Pan-Judder Manifest (PM-FEAT-080)"
    )
    @field_validator("nano_banana_assets")
    @classmethod
    def validate_reference_ceiling(cls, assets: List[NanoBananaReference]) -> List[NanoBananaReference]:
        if len(assets) > 3:
            raise ValueError(
                f"Reference ceiling exceeded: {len(assets)} image references provided. "
                f"Gemini Omni enforces an architectural ceiling of at most 3 image references (<image_1>, <image_2>, <image_3>)."
            )
        return assets

    @model_validator(mode="after")
    def validate_character_wardrobe_polarity(self) -> "MasterProductionBible":
        """Enforces high-contrast wardrobe polarity when 2 or more characters are present."""
        if len(self.characters) >= 2:
            polarities = [c.wardrobe_polarity.strip().lower() for c in self.characters if c.wardrobe_polarity]
            if len(polarities) < len(self.characters):
                raise ValueError(
                    "High-contrast wardrobe polarity violation: When 2+ characters are present, "
                    "every character MUST define an explicit wardrobe_polarity to prevent visual entanglement in Gemini Omni."
                )
            if len(set(polarities)) < len(polarities):
                raise ValueError(
                    "High-contrast wardrobe polarity collision: Multiple characters have identical wardrobe descriptions. "
                    "Distinct colors/fabrics are required to prevent limb/identity blend in video generation."
                )
        if self.storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN and self.total_runtime_seconds > 40:
            raise ValueError(
                f"Mode B continuous chain runtime violation: total_runtime_seconds={self.total_runtime_seconds} "
                "exceeds the 40-second ceiling (maximum 4 continuous 10s extensions)."
            )
        # Synchronize DoF and LUT spec aliases
        if self.master_dof_spec is not None and self.dof_spec is None:
            object.__setattr__(self, "dof_spec", self.master_dof_spec)
        elif self.dof_spec is not None and self.master_dof_spec is None:
            object.__setattr__(self, "master_dof_spec", self.dof_spec)

        if self.master_lut_spec is not None and self.lut_spec is None:
            object.__setattr__(self, "lut_spec", self.master_lut_spec)
        elif self.lut_spec is not None and self.master_lut_spec is None:
            object.__setattr__(self, "master_lut_spec", self.lut_spec)

        # Synchronize Spatial Audio and VFX manifest spec aliases
        if self.master_spatial_audio is not None and self.spatial_audio is None:
            object.__setattr__(self, "spatial_audio", self.master_spatial_audio)
        elif self.spatial_audio is not None and self.master_spatial_audio is None:
            object.__setattr__(self, "master_spatial_audio", self.spatial_audio)

        if self.master_vfx_manifest is not None and self.vfx_manifest is None:
            object.__setattr__(self, "vfx_manifest", self.master_vfx_manifest)
        elif self.vfx_manifest is not None and self.master_vfx_manifest is None:
            object.__setattr__(self, "master_vfx_manifest", self.vfx_manifest)

        # Synchronize HDR and Stripboard schedule spec aliases (PM-FEAT-015 & PM-FEAT-016)
        if self.master_hdr_spec is not None and self.hdr_spec is None:
            object.__setattr__(self, "hdr_spec", self.master_hdr_spec)
        elif self.hdr_spec is not None and self.master_hdr_spec is None:
            object.__setattr__(self, "master_hdr_spec", self.hdr_spec)

        if self.master_stripboard_schedule is not None and self.stripboard_schedule is None:
            object.__setattr__(self, "stripboard_schedule", self.master_stripboard_schedule)
        elif self.stripboard_schedule is not None and self.master_stripboard_schedule is None:
            object.__setattr__(self, "master_stripboard_schedule", self.stripboard_schedule)

        # Synchronize Film Emulation and Slate spec aliases (PM-FEAT-017 & PM-FEAT-018)
        if self.master_film_emulation is not None and self.film_emulation is None:
            object.__setattr__(self, "film_emulation", self.master_film_emulation)
        elif self.film_emulation is not None and self.master_film_emulation is None:
            object.__setattr__(self, "master_film_emulation", self.film_emulation)

        if self.master_slate_spec is not None and self.slate_spec is None:
            object.__setattr__(self, "slate_spec", self.master_slate_spec)
        elif self.slate_spec is not None and self.master_slate_spec is None:
            object.__setattr__(self, "master_slate_spec", self.slate_spec)

        # Synchronize Drone Flight and AICP Bid spec aliases (PM-FEAT-019 & PM-FEAT-020)
        drone_source = self.master_drone_spec or self.drone_spec or self.master_drone_flight or self.drone_flight
        if drone_source is not None:
            if self.master_drone_spec is None:
                object.__setattr__(self, "master_drone_spec", drone_source)
            if self.drone_spec is None:
                object.__setattr__(self, "drone_spec", drone_source)
            if self.master_drone_flight is None:
                object.__setattr__(self, "master_drone_flight", drone_source)
            if self.drone_flight is None:
                object.__setattr__(self, "drone_flight", drone_source)

        bid_source = self.master_aicp_bid or self.aicp_bid or self.master_aicp_budget or self.aicp_budget
        if bid_source is not None:
            if self.master_aicp_bid is None:
                object.__setattr__(self, "master_aicp_bid", bid_source)
            if self.aicp_bid is None:
                object.__setattr__(self, "aicp_bid", bid_source)
            if self.master_aicp_budget is None:
                object.__setattr__(self, "master_aicp_budget", bid_source)
            if self.aicp_budget is None:
                object.__setattr__(self, "aicp_budget", bid_source)

        # Synchronize Reframe Manifest and Broadcast QC spec aliases (PM-FEAT-021 & PM-FEAT-022)
        reframe_source = self.master_reframe_manifest or self.reframe_manifest or self.delivery_reframe
        if reframe_source is not None:
            if self.master_reframe_manifest is None:
                object.__setattr__(self, "master_reframe_manifest", reframe_source)
            if self.reframe_manifest is None:
                object.__setattr__(self, "reframe_manifest", reframe_source)
            if self.delivery_reframe is None:
                object.__setattr__(self, "delivery_reframe", reframe_source)

        qc_source = self.master_broadcast_qc or self.broadcast_qc or self.qc_manifest or self.trafficking_spec
        if qc_source is not None:
            if self.master_broadcast_qc is None:
                object.__setattr__(self, "master_broadcast_qc", qc_source)
            if self.broadcast_qc is None:
                object.__setattr__(self, "broadcast_qc", qc_source)
            if self.qc_manifest is None:
                object.__setattr__(self, "qc_manifest", qc_source)
            if self.trafficking_spec is None:
                object.__setattr__(self, "trafficking_spec", qc_source)

        # Synchronize Continuity Blocking and Client Review aliases (PM-FEAT-023 & PM-FEAT-024)
        blocking_source = self.master_continuity_blocking or self.continuity_blocking or self.blocking_floorplan
        if blocking_source is not None:
            if self.master_continuity_blocking is None:
                object.__setattr__(self, "master_continuity_blocking", blocking_source)
            if self.continuity_blocking is None:
                object.__setattr__(self, "continuity_blocking", blocking_source)
            if self.blocking_floorplan is None:
                object.__setattr__(self, "blocking_floorplan", blocking_source)

        review_source = self.master_client_review or self.client_review or self.review_manifest
        if review_source is not None:
            if self.master_client_review is None:
                object.__setattr__(self, "master_client_review", review_source)
            if self.client_review is None:
                object.__setattr__(self, "client_review", review_source)
            if self.review_manifest is None:
                object.__setattr__(self, "review_manifest", review_source)

        # Synchronize C2PA Content Credentials and On-Set Safety JSA aliases (PM-FEAT-025 & PM-FEAT-026)
        c2pa_source = (
            self.master_c2pa_provenance
            or self.c2pa_provenance
            or self.content_credentials
            or self.provenance_manifest
        )
        if c2pa_source is not None:
            if self.master_c2pa_provenance is None:
                object.__setattr__(self, "master_c2pa_provenance", c2pa_source)
            if self.c2pa_provenance is None:
                object.__setattr__(self, "c2pa_provenance", c2pa_source)
            if self.content_credentials is None:
                object.__setattr__(self, "content_credentials", c2pa_source)
            if self.provenance_manifest is None:
                object.__setattr__(self, "provenance_manifest", c2pa_source)

        safety_source = (
            self.master_safety_risk
            or self.safety_risk
            or self.safety_manifest
            or self.jsa_manifest
        )
        if safety_source is not None:
            if self.master_safety_risk is None:
                object.__setattr__(self, "master_safety_risk", safety_source)
            if self.safety_risk is None:
                object.__setattr__(self, "safety_risk", safety_source)
            if self.safety_manifest is None:
                object.__setattr__(self, "safety_manifest", safety_source)
            if self.jsa_manifest is None:
                object.__setattr__(self, "jsa_manifest", safety_source)

        return self

    def __setattr__(self, name: str, value: Any) -> None:
        alias_targets = {
            "wardrobe_prop_bible": "master_wardrobe_prop_bible",
            "art_continuity_bible": "master_wardrobe_prop_bible",
            "render_economics_manifest": "master_render_economics_spec",
            "render_economics_spec": "master_render_economics_spec",
            "motion_graphics_manifest": "master_motion_graphics",
            "motion_graphics_spec": "master_motion_graphics",
            "otio_coherence_manifest": "master_otio_coherence",
            "otio_manifest": "master_otio_coherence",
            "master_localization": "localization_manifest",
            "master_localization_manifest": "localization_manifest",
            "adr_manifest": "localization_manifest",
            "master_spotting": "spotting_manifest",
            "master_spotting_manifest": "spotting_manifest",
            "editorial_spotting": "spotting_manifest",
            "master_s3d": "master_s3d_spec",
            "s3d_manifest": "master_s3d_spec",
            "master_accessibility": "master_accessibility_spec",
            "accessibility_manifest": "master_accessibility_spec",
            "render_jobs_manifest": "master_render_jobs",
            "render_job_manifest": "master_render_jobs",
            "pitch_treatment": "master_pitch_treatment",
            "director_treatment": "master_pitch_treatment",
            "imf_dcp_manifest": "master_imf_dcp",
            "imf_manifest": "master_imf_dcp",
            "voice_casting_manifest": "master_voice_ducking",
            "ducking_manifest": "master_voice_ducking",
            "color_scopes_manifest": "master_color_scopes",
            "color_scopes": "master_color_scopes",
            "archive_vault_manifest": "master_archive_vault",
            "archive_vault": "master_archive_vault",
            "location_scout_manifest": "master_location_scout",
            "location_scout": "master_location_scout",
            "usd_stage_manifest": "master_usd_stage",
            "usd_stage": "master_usd_stage",
            "matchmove_manifest": "master_matchmove",
            "vfx_matchmove": "master_matchmove",
            "prompt_ab_manifest": "master_prompt_ab",
            "prompt_ab": "master_prompt_ab",
            "script_supervisor": "master_script_supervisor",
            "dailies_manifest": "master_script_supervisor",
            "foley_me": "master_foley_me",
            "me_delivery": "master_foley_me",
            "rights_claims": "master_rights_claims",
            "power_dmx_sustainability": "master_power_dmx",
            "power_dmx": "master_power_dmx",
            "vfx_turnover_manifest": "master_vfx_turnover",
            "vfx_turnover": "master_vfx_turnover",
            "insurance_wrap_manifest": "master_insurance_wrap",
            "insurance_wrap": "master_insurance_wrap",
            "editorial_conform": "master_editorial_conform",
            "editorial_conform_manifest": "master_editorial_conform",
            "brand_revision": "master_brand_revision",
            "brand_revision_manifest": "master_brand_revision",
            "dco_matrix": "master_dco_matrix",
            "dco_campaign_matrix": "master_dco_matrix",
            "audio_turnover": "master_audio_turnover",
            "audio_aaf_turnover": "master_audio_turnover",
            "equipment_rental": "master_equipment_rental",
            "equipment_rental_manifest": "master_equipment_rental",
            "casting_hmu": "master_casting_hmu",
            "casting_hmu_manifest": "master_casting_hmu",
            "temporal_identity": "master_temporal_identity",
            "temporal_identity_manifest": "master_temporal_identity",
            "crew_payroll_comms": "master_crew_payroll_comms",
            "crew_comms_manifest": "master_crew_payroll_comms",
            "product_packshot": "master_product_packshot",
            "packshot_manifest": "master_product_packshot",
            "production_finance": "master_production_finance",
            "finance_manifest": "master_production_finance",
            "stunt_sfx": "master_stunt_sfx",
            "stunt_sfx_manifest": "master_stunt_sfx",
            "attention_saliency": "master_attention_saliency",
            "attention_saliency_manifest": "master_attention_saliency",
            "storyboard_layers": "master_storyboard_layers",
            "storyboard_layers_manifest": "master_storyboard_layers",
            "post_schedule_cpm": "master_post_schedule_cpm",
            "post_schedule_manifest": "master_post_schedule_cpm",
            "picture_car": "master_picture_car",
            "picture_car_manifest": "master_picture_car",
            "volumetric_scan": "master_volumetric_scan",
            "volumetric_scan_manifest": "master_volumetric_scan",
            "underwater_marine": "master_underwater_marine",
            "underwater_manifest": "master_underwater_marine",
            "master_marine": "master_underwater_marine",
            "meteorological_forecast": "master_meteorological_forecast",
            "meteorology_manifest": "master_meteorological_forecast",
            "master_meteorological": "master_meteorological_forecast",
            "rf_spectrum": "master_rf_spectrum",
            "rf_spectrum_manifest": "master_rf_spectrum",
            "mocap_capture": "master_mocap_capture",
            "mocap_capture_manifest": "master_mocap_capture",
            "high_speed_tabletop": "master_high_speed_tabletop",
            "high_speed_manifest": "master_high_speed_tabletop",
            "video_village": "master_video_village",
            "signal_topology_manifest": "master_video_village",
            "grip_crane": "master_grip_crane",
            "grip_crane_manifest": "master_grip_crane",
            "set_construction": "master_set_construction",
            "scenic_construction_manifest": "master_set_construction",
            "production_sound": "master_production_sound",
            "production_sound_manifest": "master_production_sound",
            "content_security": "master_content_security",
            "content_security_manifest": "master_content_security",
            "mpa_tpn_manifest": "master_content_security",
            "set_medic_manifest": "master_set_medic",
            "set_medic": "master_set_medic",
            "ocio_aces_manifest": "master_ocio_aces",
            "ocio_pipeline": "master_ocio_aces",
            "ocio_aces": "master_ocio_aces",
            "transportation_fleet_manifest": "master_transportation_fleet",
            "master_transport_fleet": "master_transportation_fleet",
            "transportation_fleet": "master_transportation_fleet",
            "camera_exposure_manifest": "master_camera_exposure",
            "master_exposure_photometry": "master_camera_exposure",
            "camera_exposure": "master_camera_exposure",
        }
        if name in alias_targets:
            super().__setattr__(alias_targets[name], value)
            return
        super().__setattr__(name, value)
        if name in ("master_aicp_bid", "aicp_bid", "master_aicp_budget", "aicp_budget") and value is not None:
            super().__setattr__("master_aicp_bid", value)
            super().__setattr__("aicp_bid", value)
            super().__setattr__("master_aicp_budget", value)
            super().__setattr__("aicp_budget", value)
        if name in ("master_drone_spec", "drone_spec", "master_drone_flight", "drone_flight") and value is not None:
            super().__setattr__("master_drone_spec", value)
            super().__setattr__("drone_spec", value)
            super().__setattr__("master_drone_flight", value)
            super().__setattr__("drone_flight", value)
        if name in ("master_reframe_manifest", "reframe_manifest", "delivery_reframe") and value is not None:
            super().__setattr__("master_reframe_manifest", value)
            super().__setattr__("reframe_manifest", value)
            super().__setattr__("delivery_reframe", value)
        if name in ("master_broadcast_qc", "broadcast_qc", "qc_manifest", "trafficking_spec") and value is not None:
            super().__setattr__("master_broadcast_qc", value)
            super().__setattr__("broadcast_qc", value)
            super().__setattr__("qc_manifest", value)
            super().__setattr__("trafficking_spec", value)
        if name in ("master_continuity_blocking", "continuity_blocking", "blocking_floorplan") and value is not None:
            super().__setattr__("master_continuity_blocking", value)
            super().__setattr__("continuity_blocking", value)
            super().__setattr__("blocking_floorplan", value)
        if name in ("master_client_review", "client_review", "review_manifest") and value is not None:
            super().__setattr__("master_client_review", value)
            super().__setattr__("client_review", value)
            super().__setattr__("review_manifest", value)
        if name in ("master_c2pa_provenance", "c2pa_provenance", "content_credentials", "provenance_manifest") and value is not None:
            super().__setattr__("master_c2pa_provenance", value)
            super().__setattr__("c2pa_provenance", value)
            super().__setattr__("content_credentials", value)
            super().__setattr__("provenance_manifest", value)
        if name in ("master_safety_risk", "safety_risk", "safety_manifest", "jsa_manifest") and value is not None:
            super().__setattr__("master_safety_risk", value)
            super().__setattr__("safety_risk", value)
            super().__setattr__("safety_manifest", value)
            super().__setattr__("jsa_manifest", value)

    @property
    def wardrobe_prop_bible(self) -> Optional[MasterWardrobePropBible]:
        return self.master_wardrobe_prop_bible

    @wardrobe_prop_bible.setter
    def wardrobe_prop_bible(self, value: Optional[MasterWardrobePropBible]) -> None:
        super().__setattr__("master_wardrobe_prop_bible", value)

    @property
    def art_continuity_bible(self) -> Optional[MasterWardrobePropBible]:
        return self.master_wardrobe_prop_bible

    @art_continuity_bible.setter
    def art_continuity_bible(self, value: Optional[MasterWardrobePropBible]) -> None:
        super().__setattr__("master_wardrobe_prop_bible", value)

    @property
    def render_economics_manifest(self) -> Optional[MasterRenderEconomicsManifest]:
        return self.master_render_economics_spec

    @render_economics_manifest.setter
    def render_economics_manifest(self, value: Optional[MasterRenderEconomicsManifest]) -> None:
        super().__setattr__("master_render_economics_spec", value)

    @property
    def render_economics_spec(self) -> Optional[MasterRenderEconomicsManifest]:
        return self.master_render_economics_spec

    @render_economics_spec.setter
    def render_economics_spec(self, value: Optional[MasterRenderEconomicsManifest]) -> None:
        super().__setattr__("master_render_economics_spec", value)

    @property
    def motion_graphics_manifest(self) -> Optional[MasterMotionGraphicsManifest]:
        return self.master_motion_graphics

    @motion_graphics_manifest.setter
    def motion_graphics_manifest(self, value: Optional[MasterMotionGraphicsManifest]) -> None:
        super().__setattr__("master_motion_graphics", value)

    @property
    def motion_graphics_spec(self) -> Optional[MasterMotionGraphicsManifest]:
        return self.master_motion_graphics

    @motion_graphics_spec.setter
    def motion_graphics_spec(self, value: Optional[MasterMotionGraphicsManifest]) -> None:
        super().__setattr__("master_motion_graphics", value)

    @property
    def otio_coherence_manifest(self) -> Optional[MasterOtioCoherenceManifest]:
        return self.master_otio_coherence

    @otio_coherence_manifest.setter
    def otio_coherence_manifest(self, value: Optional[MasterOtioCoherenceManifest]) -> None:
        super().__setattr__("master_otio_coherence", value)

    @property
    def otio_manifest(self) -> Optional[MasterOtioCoherenceManifest]:
        return self.master_otio_coherence

    @otio_manifest.setter
    def otio_manifest(self, value: Optional[MasterOtioCoherenceManifest]) -> None:
        super().__setattr__("master_otio_coherence", value)

    @property
    def master_localization(self) -> Optional[LocalizationManifestSpec]:
        return self.localization_manifest

    @master_localization.setter
    def master_localization(self, value: Optional[LocalizationManifestSpec]) -> None:
        super().__setattr__("localization_manifest", value)

    @property
    def master_spotting(self) -> Optional[SpottingManifestSpec]:
        return self.spotting_manifest

    @master_spotting.setter
    def master_spotting(self, value: Optional[SpottingManifestSpec]) -> None:
        super().__setattr__("spotting_manifest", value)

    @property
    def s3d_manifest(self) -> Optional[MasterSpatialVideoSpec]:
        return self.master_s3d_spec

    @s3d_manifest.setter
    def s3d_manifest(self, value: Optional[MasterSpatialVideoSpec]) -> None:
        super().__setattr__("master_s3d_spec", value)

    @property
    def accessibility_manifest(self) -> Optional[MasterAccessibilitySpec]:
        return self.master_accessibility_spec

    @accessibility_manifest.setter
    def accessibility_manifest(self, value: Optional[MasterAccessibilitySpec]) -> None:
        super().__setattr__("master_accessibility_spec", value)

    @property
    def color_scopes_manifest(self) -> Optional[MasterColorScopesManifest]:
        return self.master_color_scopes

    @color_scopes_manifest.setter
    def color_scopes_manifest(self, value: Optional[MasterColorScopesManifest]) -> None:
        super().__setattr__("master_color_scopes", value)

    @property
    def color_scopes(self) -> Optional[MasterColorScopesManifest]:
        return self.master_color_scopes

    @color_scopes.setter
    def color_scopes(self, value: Optional[MasterColorScopesManifest]) -> None:
        super().__setattr__("master_color_scopes", value)

    @property
    def archive_vault_manifest(self) -> Optional[MasterArchiveVaultManifest]:
        return self.master_archive_vault

    @archive_vault_manifest.setter
    def archive_vault_manifest(self, value: Optional[MasterArchiveVaultManifest]) -> None:
        super().__setattr__("master_archive_vault", value)

    @property
    def archive_vault(self) -> Optional[MasterArchiveVaultManifest]:
        return self.master_archive_vault

    @archive_vault.setter
    def archive_vault(self, value: Optional[MasterArchiveVaultManifest]) -> None:
        super().__setattr__("master_archive_vault", value)

    @property
    def location_scout_manifest(self) -> Optional[MasterLocationScoutManifest]:
        return self.master_location_scout

    @location_scout_manifest.setter
    def location_scout_manifest(self, value: Optional[MasterLocationScoutManifest]) -> None:
        super().__setattr__("master_location_scout", value)

    @property
    def location_scout(self) -> Optional[MasterLocationScoutManifest]:
        return self.master_location_scout

    @location_scout.setter
    def location_scout(self, value: Optional[MasterLocationScoutManifest]) -> None:
        super().__setattr__("master_location_scout", value)

    @property
    def usd_stage_manifest(self) -> Optional[MasterUsdStageManifest]:
        return self.master_usd_stage

    @usd_stage_manifest.setter
    def usd_stage_manifest(self, value: Optional[MasterUsdStageManifest]) -> None:
        super().__setattr__("master_usd_stage", value)

    @property
    def usd_stage(self) -> Optional[MasterUsdStageManifest]:
        return self.master_usd_stage

    @usd_stage.setter
    def usd_stage(self, value: Optional[MasterUsdStageManifest]) -> None:
        super().__setattr__("master_usd_stage", value)

    @property
    def matchmove_manifest(self) -> Optional[MasterMatchmoveManifest]:
        return self.master_matchmove

    @matchmove_manifest.setter
    def matchmove_manifest(self, value: Optional[MasterMatchmoveManifest]) -> None:
        super().__setattr__("master_matchmove", value)

    @property
    def vfx_matchmove(self) -> Optional[MasterMatchmoveManifest]:
        return self.master_matchmove

    @vfx_matchmove.setter
    def vfx_matchmove(self, value: Optional[MasterMatchmoveManifest]) -> None:
        super().__setattr__("master_matchmove", value)

    @property
    def prompt_ab_manifest(self) -> Optional[MasterPromptABManifest]:
        return self.master_prompt_ab

    @prompt_ab_manifest.setter
    def prompt_ab_manifest(self, value: Optional[MasterPromptABManifest]) -> None:
        super().__setattr__("master_prompt_ab", value)

    @property
    def prompt_ab(self) -> Optional[MasterPromptABManifest]:
        return self.master_prompt_ab

    @prompt_ab.setter
    def prompt_ab(self, value: Optional[MasterPromptABManifest]) -> None:
        super().__setattr__("master_prompt_ab", value)

    @property
    def script_supervisor(self) -> Optional[MasterScriptSupervisorManifest]:
        return self.master_script_supervisor

    @script_supervisor.setter
    def script_supervisor(self, value: Optional[MasterScriptSupervisorManifest]) -> None:
        super().__setattr__("master_script_supervisor", value)

    @property
    def dailies_manifest(self) -> Optional[MasterScriptSupervisorManifest]:
        return self.master_script_supervisor

    @dailies_manifest.setter
    def dailies_manifest(self, value: Optional[MasterScriptSupervisorManifest]) -> None:
        super().__setattr__("master_script_supervisor", value)

    @property
    def foley_me(self) -> Optional[MasterFoleyMeManifest]:
        return self.master_foley_me

    @foley_me.setter
    def foley_me(self, value: Optional[MasterFoleyMeManifest]) -> None:
        super().__setattr__("master_foley_me", value)

    @property
    def me_delivery(self) -> Optional[MasterFoleyMeManifest]:
        return self.master_foley_me

    @me_delivery.setter
    def me_delivery(self, value: Optional[MasterFoleyMeManifest]) -> None:
        super().__setattr__("master_foley_me", value)

    @property
    def rights_claims(self) -> Optional[MasterRightsClaimsManifest]:
        return self.master_rights_claims

    @rights_claims.setter
    def rights_claims(self, value: Optional[MasterRightsClaimsManifest]) -> None:
        super().__setattr__("master_rights_claims", value)

    @property
    def power_dmx_sustainability(self) -> Optional[MasterPowerDmxSustainabilityManifest]:
        return self.master_power_dmx

    @power_dmx_sustainability.setter
    def power_dmx_sustainability(self, value: Optional[MasterPowerDmxSustainabilityManifest]) -> None:
        super().__setattr__("master_power_dmx", value)

    @property
    def power_dmx(self) -> Optional[MasterPowerDmxSustainabilityManifest]:
        return self.master_power_dmx

    @power_dmx.setter
    def power_dmx(self, value: Optional[MasterPowerDmxSustainabilityManifest]) -> None:
        super().__setattr__("master_power_dmx", value)

    @property
    def vfx_turnover_manifest(self) -> Optional[MasterVfxTurnoverManifest]:
        return self.master_vfx_turnover

    @vfx_turnover_manifest.setter
    def vfx_turnover_manifest(self, value: Optional[MasterVfxTurnoverManifest]) -> None:
        super().__setattr__("master_vfx_turnover", value)

    @property
    def vfx_turnover(self) -> Optional[MasterVfxTurnoverManifest]:
        return self.master_vfx_turnover

    @vfx_turnover.setter
    def vfx_turnover(self, value: Optional[MasterVfxTurnoverManifest]) -> None:
        super().__setattr__("master_vfx_turnover", value)

    @property
    def insurance_wrap_manifest(self) -> Optional[MasterInsuranceWrapManifest]:
        return self.master_insurance_wrap

    @insurance_wrap_manifest.setter
    def insurance_wrap_manifest(self, value: Optional[MasterInsuranceWrapManifest]) -> None:
        super().__setattr__("master_insurance_wrap", value)

    @property
    def insurance_wrap(self) -> Optional[MasterInsuranceWrapManifest]:
        return self.master_insurance_wrap

    @insurance_wrap.setter
    def insurance_wrap(self, value: Optional[MasterInsuranceWrapManifest]) -> None:
        super().__setattr__("master_insurance_wrap", value)

    @property
    def editorial_conform(self) -> Optional[MasterEditorialConformManifest]:
        return self.master_editorial_conform

    @editorial_conform.setter
    def editorial_conform(self, value: Optional[MasterEditorialConformManifest]) -> None:
        super().__setattr__("master_editorial_conform", value)

    @property
    def editorial_conform_manifest(self) -> Optional[MasterEditorialConformManifest]:
        return self.master_editorial_conform

    @editorial_conform_manifest.setter
    def editorial_conform_manifest(self, value: Optional[MasterEditorialConformManifest]) -> None:
        super().__setattr__("master_editorial_conform", value)

    @property
    def brand_revision(self) -> Optional[MasterBrandRevisionManifest]:
        return self.master_brand_revision

    @brand_revision.setter
    def brand_revision(self, value: Optional[MasterBrandRevisionManifest]) -> None:
        super().__setattr__("master_brand_revision", value)

    @property
    def brand_revision_manifest(self) -> Optional[MasterBrandRevisionManifest]:
        return self.master_brand_revision

    @brand_revision_manifest.setter
    def brand_revision_manifest(self, value: Optional[MasterBrandRevisionManifest]) -> None:
        super().__setattr__("master_brand_revision", value)

    @property
    def dco_matrix(self) -> Optional[MasterDcoCampaignMatrixManifest]:
        return self.master_dco_matrix

    @dco_matrix.setter
    def dco_matrix(self, value: Optional[MasterDcoCampaignMatrixManifest]) -> None:
        super().__setattr__("master_dco_matrix", value)

    @property
    def dco_campaign_matrix(self) -> Optional[MasterDcoCampaignMatrixManifest]:
        return self.master_dco_matrix

    @dco_campaign_matrix.setter
    def dco_campaign_matrix(self, value: Optional[MasterDcoCampaignMatrixManifest]) -> None:
        super().__setattr__("master_dco_matrix", value)

    @property
    def audio_turnover(self) -> Optional[MasterAudioTurnoverManifest]:
        return self.master_audio_turnover

    @audio_turnover.setter
    def audio_turnover(self, value: Optional[MasterAudioTurnoverManifest]) -> None:
        super().__setattr__("master_audio_turnover", value)

    @property
    def audio_aaf_turnover(self) -> Optional[MasterAudioTurnoverManifest]:
        return self.master_audio_turnover

    @audio_aaf_turnover.setter
    def audio_aaf_turnover(self, value: Optional[MasterAudioTurnoverManifest]) -> None:
        super().__setattr__("master_audio_turnover", value)

    @property
    def equipment_rental(self) -> Optional[MasterEquipmentRentalManifest]:
        return self.master_equipment_rental

    @equipment_rental.setter
    def equipment_rental(self, value: Optional[MasterEquipmentRentalManifest]) -> None:
        super().__setattr__("master_equipment_rental", value)

    @property
    def equipment_rental_manifest(self) -> Optional[MasterEquipmentRentalManifest]:
        return self.master_equipment_rental

    @equipment_rental_manifest.setter
    def equipment_rental_manifest(self, value: Optional[MasterEquipmentRentalManifest]) -> None:
        super().__setattr__("master_equipment_rental", value)

    @property
    def casting_hmu(self) -> Optional[MasterCastingHmuManifest]:
        return self.master_casting_hmu

    @casting_hmu.setter
    def casting_hmu(self, value: Optional[MasterCastingHmuManifest]) -> None:
        super().__setattr__("master_casting_hmu", value)

    @property
    def casting_hmu_manifest(self) -> Optional[MasterCastingHmuManifest]:
        return self.master_casting_hmu

    @casting_hmu_manifest.setter
    def casting_hmu_manifest(self, value: Optional[MasterCastingHmuManifest]) -> None:
        super().__setattr__("master_casting_hmu", value)

    @property
    def temporal_identity(self) -> Optional[MasterTemporalIdentityManifest]:
        return self.master_temporal_identity

    @temporal_identity.setter
    def temporal_identity(self, value: Optional[MasterTemporalIdentityManifest]) -> None:
        super().__setattr__("master_temporal_identity", value)

    @property
    def temporal_identity_manifest(self) -> Optional[MasterTemporalIdentityManifest]:
        return self.master_temporal_identity

    @temporal_identity_manifest.setter
    def temporal_identity_manifest(self, value: Optional[MasterTemporalIdentityManifest]) -> None:
        super().__setattr__("master_temporal_identity", value)

    @property
    def crew_payroll_comms(self) -> Optional[MasterCrewPayrollCommsManifest]:
        return self.master_crew_payroll_comms

    @crew_payroll_comms.setter
    def crew_payroll_comms(self, value: Optional[MasterCrewPayrollCommsManifest]) -> None:
        super().__setattr__("master_crew_payroll_comms", value)

    @property
    def crew_comms_manifest(self) -> Optional[MasterCrewPayrollCommsManifest]:
        return self.master_crew_payroll_comms

    @crew_comms_manifest.setter
    def crew_comms_manifest(self, value: Optional[MasterCrewPayrollCommsManifest]) -> None:
        super().__setattr__("master_crew_payroll_comms", value)

    @property
    def product_packshot(self) -> Optional[MasterProductPackshotManifest]:
        return self.master_product_packshot

    @product_packshot.setter
    def product_packshot(self, value: Optional[MasterProductPackshotManifest]) -> None:
        super().__setattr__("master_product_packshot", value)

    @property
    def packshot_manifest(self) -> Optional[MasterProductPackshotManifest]:
        return self.master_product_packshot

    @packshot_manifest.setter
    def packshot_manifest(self, value: Optional[MasterProductPackshotManifest]) -> None:
        super().__setattr__("master_product_packshot", value)

    @property
    def production_finance(self) -> Optional[MasterProductionFinanceManifest]:
        return self.master_production_finance

    @production_finance.setter
    def production_finance(self, value: Optional[MasterProductionFinanceManifest]) -> None:
        super().__setattr__("master_production_finance", value)

    @property
    def finance_manifest(self) -> Optional[MasterProductionFinanceManifest]:
        return self.master_production_finance

    @finance_manifest.setter
    def finance_manifest(self, value: Optional[MasterProductionFinanceManifest]) -> None:
        super().__setattr__("master_production_finance", value)

    @property
    def stunt_sfx(self) -> Optional[MasterStuntSfxManifest]:
        return self.master_stunt_sfx

    @stunt_sfx.setter
    def stunt_sfx(self, value: Optional[MasterStuntSfxManifest]) -> None:
        super().__setattr__("master_stunt_sfx", value)

    @property
    def stunt_sfx_manifest(self) -> Optional[MasterStuntSfxManifest]:
        return self.master_stunt_sfx

    @stunt_sfx_manifest.setter
    def stunt_sfx_manifest(self, value: Optional[MasterStuntSfxManifest]) -> None:
        super().__setattr__("master_stunt_sfx", value)

    @property
    def attention_saliency(self) -> Optional[MasterAttentionSaliencyManifest]:
        return self.master_attention_saliency

    @attention_saliency.setter
    def attention_saliency(self, value: Optional[MasterAttentionSaliencyManifest]) -> None:
        super().__setattr__("master_attention_saliency", value)

    @property
    def attention_saliency_manifest(self) -> Optional[MasterAttentionSaliencyManifest]:
        return self.master_attention_saliency

    @attention_saliency_manifest.setter
    def attention_saliency_manifest(self, value: Optional[MasterAttentionSaliencyManifest]) -> None:
        super().__setattr__("master_attention_saliency", value)

    @property
    def storyboard_layers(self) -> Optional[MasterStoryboardLayersManifest]:
        return self.master_storyboard_layers

    @storyboard_layers.setter
    def storyboard_layers(self, value: Optional[MasterStoryboardLayersManifest]) -> None:
        super().__setattr__("master_storyboard_layers", value)

    @property
    def storyboard_layers_manifest(self) -> Optional[MasterStoryboardLayersManifest]:
        return self.master_storyboard_layers

    @storyboard_layers_manifest.setter
    def storyboard_layers_manifest(self, value: Optional[MasterStoryboardLayersManifest]) -> None:
        super().__setattr__("master_storyboard_layers", value)

    @property
    def post_schedule_cpm(self) -> Optional[MasterPostScheduleCpmManifest]:
        return self.master_post_schedule_cpm

    @post_schedule_cpm.setter
    def post_schedule_cpm(self, value: Optional[MasterPostScheduleCpmManifest]) -> None:
        super().__setattr__("master_post_schedule_cpm", value)

    @property
    def post_schedule_manifest(self) -> Optional[MasterPostScheduleCpmManifest]:
        return self.master_post_schedule_cpm

    @post_schedule_manifest.setter
    def post_schedule_manifest(self, value: Optional[MasterPostScheduleCpmManifest]) -> None:
        super().__setattr__("master_post_schedule_cpm", value)

    @property
    def picture_car(self) -> Optional[MasterPictureCarManifest]:
        return self.master_picture_car

    @picture_car.setter
    def picture_car(self, value: Optional[MasterPictureCarManifest]) -> None:
        super().__setattr__("master_picture_car", value)

    @property
    def picture_car_manifest(self) -> Optional[MasterPictureCarManifest]:
        return self.master_picture_car

    @picture_car_manifest.setter
    def picture_car_manifest(self, value: Optional[MasterPictureCarManifest]) -> None:
        super().__setattr__("master_picture_car", value)

    @property
    def volumetric_scan(self) -> Optional[MasterVolumetricScanManifest]:
        return self.master_volumetric_scan

    @volumetric_scan.setter
    def volumetric_scan(self, value: Optional[MasterVolumetricScanManifest]) -> None:
        super().__setattr__("master_volumetric_scan", value)

    @property
    def volumetric_scan_manifest(self) -> Optional[MasterVolumetricScanManifest]:
        return self.master_volumetric_scan

    @volumetric_scan_manifest.setter
    def volumetric_scan_manifest(self, value: Optional[MasterVolumetricScanManifest]) -> None:
        super().__setattr__("master_volumetric_scan", value)

    @property
    def underwater_marine(self) -> Optional[MasterUnderwaterMarineManifest]:
        return self.master_underwater_marine

    @underwater_marine.setter
    def underwater_marine(self, value: Optional[MasterUnderwaterMarineManifest]) -> None:
        super().__setattr__("master_underwater_marine", value)

    @property
    def underwater_manifest(self) -> Optional[MasterUnderwaterMarineManifest]:
        return self.master_underwater_marine

    @underwater_manifest.setter
    def underwater_manifest(self, value: Optional[MasterUnderwaterMarineManifest]) -> None:
        super().__setattr__("master_underwater_marine", value)

    @property
    def meteorological_forecast(self) -> Optional[MasterMeteorologicalManifest]:
        return self.master_meteorological_forecast

    @meteorological_forecast.setter
    def meteorological_forecast(self, value: Optional[MasterMeteorologicalManifest]) -> None:
        super().__setattr__("master_meteorological_forecast", value)

    @property
    def meteorology_manifest(self) -> Optional[MasterMeteorologicalManifest]:
        return self.master_meteorological_forecast

    @meteorology_manifest.setter
    def meteorology_manifest(self, value: Optional[MasterMeteorologicalManifest]) -> None:
        super().__setattr__("master_meteorological_forecast", value)

    @property
    def rf_spectrum(self) -> Optional[MasterRfSpectrumManifest]:
        return self.master_rf_spectrum

    @rf_spectrum.setter
    def rf_spectrum(self, value: Optional[MasterRfSpectrumManifest]) -> None:
        super().__setattr__("master_rf_spectrum", value)

    @property
    def rf_spectrum_manifest(self) -> Optional[MasterRfSpectrumManifest]:
        return self.master_rf_spectrum

    @rf_spectrum_manifest.setter
    def rf_spectrum_manifest(self, value: Optional[MasterRfSpectrumManifest]) -> None:
        super().__setattr__("master_rf_spectrum", value)

    @property
    def mocap_capture(self) -> Optional[MasterMocapCaptureManifest]:
        return self.master_mocap_capture

    @mocap_capture.setter
    def mocap_capture(self, value: Optional[MasterMocapCaptureManifest]) -> None:
        super().__setattr__("master_mocap_capture", value)

    @property
    def mocap_capture_manifest(self) -> Optional[MasterMocapCaptureManifest]:
        return self.master_mocap_capture

    @mocap_capture_manifest.setter
    def mocap_capture_manifest(self, value: Optional[MasterMocapCaptureManifest]) -> None:
        super().__setattr__("master_mocap_capture", value)

    @property
    def high_speed_tabletop(self) -> Optional[MasterHighSpeedTabletopManifest]:
        return self.master_high_speed_tabletop

    @high_speed_tabletop.setter
    def high_speed_tabletop(self, value: Optional[MasterHighSpeedTabletopManifest]) -> None:
        super().__setattr__("master_high_speed_tabletop", value)

    @property
    def high_speed_manifest(self) -> Optional[MasterHighSpeedTabletopManifest]:
        return self.master_high_speed_tabletop

    @high_speed_manifest.setter
    def high_speed_manifest(self, value: Optional[MasterHighSpeedTabletopManifest]) -> None:
        super().__setattr__("master_high_speed_tabletop", value)

    @property
    def video_village(self) -> Optional[MasterVideoVillageManifest]:
        return self.master_video_village

    @video_village.setter
    def video_village(self, value: Optional[MasterVideoVillageManifest]) -> None:
        super().__setattr__("master_video_village", value)

    @property
    def signal_topology_manifest(self) -> Optional[MasterVideoVillageManifest]:
        return self.master_video_village

    @signal_topology_manifest.setter
    def signal_topology_manifest(self, value: Optional[MasterVideoVillageManifest]) -> None:
        super().__setattr__("master_video_village", value)

    @property
    def grip_crane(self) -> Optional[MasterGripCraneManifest]:
        return self.master_grip_crane

    @grip_crane.setter
    def grip_crane(self, value: Optional[MasterGripCraneManifest]) -> None:
        super().__setattr__("master_grip_crane", value)

    @property
    def grip_crane_manifest(self) -> Optional[MasterGripCraneManifest]:
        return self.master_grip_crane

    @grip_crane_manifest.setter
    def grip_crane_manifest(self, value: Optional[MasterGripCraneManifest]) -> None:
        super().__setattr__("master_grip_crane", value)

    @property
    def set_construction(self) -> Optional[MasterSetConstructionManifest]:
        return self.master_set_construction

    @set_construction.setter
    def set_construction(self, value: Optional[MasterSetConstructionManifest]) -> None:
        super().__setattr__("master_set_construction", value)

    @property
    def scenic_construction_manifest(self) -> Optional[MasterSetConstructionManifest]:
        return self.master_set_construction

    @scenic_construction_manifest.setter
    def scenic_construction_manifest(self, value: Optional[MasterSetConstructionManifest]) -> None:
        super().__setattr__("master_set_construction", value)

    @property
    def production_sound(self) -> Optional[MasterProductionSoundManifest]:
        return self.master_production_sound

    @production_sound.setter
    def production_sound(self, value: Optional[MasterProductionSoundManifest]) -> None:
        super().__setattr__("master_production_sound", value)

    @property
    def production_sound_manifest(self) -> Optional[MasterProductionSoundManifest]:
        return self.master_production_sound

    @production_sound_manifest.setter
    def production_sound_manifest(self, value: Optional[MasterProductionSoundManifest]) -> None:
        super().__setattr__("master_production_sound", value)

    @property
    def content_security(self) -> Optional[MasterContentSecurityManifest]:
        return self.master_content_security

    @content_security.setter
    def content_security(self, value: Optional[MasterContentSecurityManifest]) -> None:
        super().__setattr__("master_content_security", value)

    @property
    def content_security_manifest(self) -> Optional[MasterContentSecurityManifest]:
        return self.master_content_security

    @content_security_manifest.setter
    def content_security_manifest(self, value: Optional[MasterContentSecurityManifest]) -> None:
        super().__setattr__("master_content_security", value)

    @property
    def mpa_tpn_manifest(self) -> Optional[MasterContentSecurityManifest]:
        return self.master_content_security

    @mpa_tpn_manifest.setter
    def mpa_tpn_manifest(self, value: Optional[MasterContentSecurityManifest]) -> None:
        super().__setattr__("master_content_security", value)

    @property
    def set_medic_manifest(self) -> Optional[MasterSetMedicManifest]:
        return self.master_set_medic

    @set_medic_manifest.setter
    def set_medic_manifest(self, value: Optional[MasterSetMedicManifest]) -> None:
        super().__setattr__("master_set_medic", value)

    @property
    def set_medic(self) -> Optional[MasterSetMedicManifest]:
        return self.master_set_medic

    @set_medic.setter
    def set_medic(self, value: Optional[MasterSetMedicManifest]) -> None:
        super().__setattr__("master_set_medic", value)

    @property
    def ocio_aces_manifest(self) -> Optional[MasterOcioAcesManifest]:
        return self.master_ocio_aces

    @ocio_aces_manifest.setter
    def ocio_aces_manifest(self, value: Optional[MasterOcioAcesManifest]) -> None:
        super().__setattr__("master_ocio_aces", value)

    @property
    def ocio_pipeline(self) -> Optional[MasterOcioAcesManifest]:
        return self.master_ocio_aces

    @ocio_pipeline.setter
    def ocio_pipeline(self, value: Optional[MasterOcioAcesManifest]) -> None:
        super().__setattr__("master_ocio_aces", value)

    @property
    def ocio_aces(self) -> Optional[MasterOcioAcesManifest]:
        return self.master_ocio_aces

    @ocio_aces.setter
    def ocio_aces(self, value: Optional[MasterOcioAcesManifest]) -> None:
        super().__setattr__("master_ocio_aces", value)

    @property
    def transportation_fleet_manifest(self) -> Optional[MasterTransportationFleetManifest]:
        return self.master_transportation_fleet

    @transportation_fleet_manifest.setter
    def transportation_fleet_manifest(self, value: Optional[MasterTransportationFleetManifest]) -> None:
        super().__setattr__("master_transportation_fleet", value)

    @property
    def master_transport_fleet(self) -> Optional[MasterTransportationFleetManifest]:
        return self.master_transportation_fleet

    @master_transport_fleet.setter
    def master_transport_fleet(self, value: Optional[MasterTransportationFleetManifest]) -> None:
        super().__setattr__("master_transportation_fleet", value)

    @property
    def transportation_fleet(self) -> Optional[MasterTransportationFleetManifest]:
        return self.master_transportation_fleet

    @transportation_fleet.setter
    def transportation_fleet(self, value: Optional[MasterTransportationFleetManifest]) -> None:
        super().__setattr__("master_transportation_fleet", value)

    @property
    def camera_exposure_manifest(self) -> Optional[MasterCameraExposureManifest]:
        return self.master_camera_exposure

    @camera_exposure_manifest.setter
    def camera_exposure_manifest(self, value: Optional[MasterCameraExposureManifest]) -> None:
        super().__setattr__("master_camera_exposure", value)

    @property
    def master_exposure_photometry(self) -> Optional[MasterCameraExposureManifest]:
        return self.master_camera_exposure

    @master_exposure_photometry.setter
    def master_exposure_photometry(self, value: Optional[MasterCameraExposureManifest]) -> None:
        super().__setattr__("master_camera_exposure", value)

    @property
    def camera_exposure(self) -> Optional[MasterCameraExposureManifest]:
        return self.master_camera_exposure

    @camera_exposure.setter
    def camera_exposure(self, value: Optional[MasterCameraExposureManifest]) -> None:
        super().__setattr__("master_camera_exposure", value)


    @property
    def is_mode_b_continuous(self) -> bool:
        """Validates that a Mode B production bible preserves continuity and runtime invariants."""
        if self.storytelling_mode != StorytellingMode.MODE_B_CONTINUOUS_CHAIN:
            return False
        if len(self.scenes) <= 1:
            return True
        # Mode B maximum runtime is capped at 40s (4x 10s extensions)
        if self.total_runtime_seconds > 40:
            return False
        return True

    @property
    def title(self) -> str:
        return self.project_title


class AuditResult(BaseModel):
    """Results from auditing a scene prompt against the 7-Point Gemini Omni prompt standards."""
    scene_index: int
    passed: bool
    score: float = Field(default=100.0, ge=0.0, le=100.0)
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    details: Dict[str, Any] = Field(default_factory=dict)
    drone_flight_compliant: bool = True
    reframe_compliant: bool = True
    broadcast_qc_compliant: bool = True
    continuity_blocking_compliant: bool = True
    review_gate_compliant: bool = True
    c2pa_provenance_compliant: bool = True
    safety_risk_compliant: bool = True
    localization_adr_compliant: bool = True
    spotting_sync_compliant: bool = True
    s3d_rig_compliant: bool = True
    ad_cue_compliant: bool = True
    art_continuity_compliant: bool = True
    render_economics_compliant: bool = True
    motion_graphics_compliant: bool = True
    otio_coherence_compliant: bool = True
    render_orchestrator_compliant: bool = True
    pitch_treatment_compliant: bool = True
    imf_dcp_compliant: bool = True
    voice_ducking_compliant: bool = True
    color_scopes_compliant: bool = True
    archive_vault_compliant: bool = True
    location_scout_compliant: bool = True
    usd_stage_compliant: bool = True
    matchmove_compliant: bool = True
    prompt_ab_compliant: bool = True
    script_supervisor_compliant: bool = True
    foley_me_compliant: bool = True
    rights_claims_compliant: bool = True
    power_dmx_compliant: bool = True
    vfx_turnover_compliant: bool = True
    insurance_wrap_compliant: bool = True
    conform_lock_compliant: bool = True
    brand_guard_compliant: bool = True
    dco_matrix_compliant: bool = True
    audio_turnover_compliant: bool = True
    equipment_rental_compliant: bool = True
    casting_hmu_compliant: bool = True
    temporal_identity_compliant: bool = True
    crew_payroll_compliant: bool = True
    packshot_lookdev_compliant: bool = True
    production_finance_compliant: bool = True
    stunt_sfx_compliant: bool = True
    attention_saliency_compliant: bool = True
    storyboard_layers_compliant: bool = True
    post_schedule_compliant: bool = True
    picture_car_compliant: bool = True
    volumetric_scan_compliant: bool = True
    underwater_marine_compliant: bool = True
    meteorological_forecast_compliant: bool = True
    rf_spectrum_compliant: bool = True
    mocap_volume_compliant: bool = True
    high_speed_tabletop_compliant: bool = True
    video_village_compliant: bool = True
    grip_crane_compliant: bool = True
    set_construction_compliant: bool = True
    production_sound_compliant: bool = True
    content_security_compliant: bool = True
    set_medic_compliant: bool = True
    ocio_aces_compliant: bool = True
    transportation_fleet_compliant: bool = True
    camera_exposure_compliant: bool = True
    pii_spi_compliant: bool = True

    @property
    def rule_details(self) -> Dict[str, Any]:
        return {
            "rule_1_no_markdown_headers": {
                "passed": not any("Rule 1" in e for e in self.errors),
            },
            "rule_2_action_beats_cap": {
                "passed": not any("Rule 2" in e for e in self.errors),
            },
            "rule_3_speed_lock_regime_2": {
                "passed": not any("Rule 3" in e for e in self.errors),
            },
            "rule_4_craft_camera": {
                "passed": not any("Rule 4" in e for e in self.errors),
            },
            "rule_5_nano_banana_references": {
                "passed": not any("Rule 5" in e for e in self.errors),
            },
            "rule_6_diegetic_audio_cues": {
                "passed": not any("Rule 6" in e for e in self.errors),
            },
            "rule_7_continuous_continuity": {
                "passed": not any("Rule 7" in e for e in self.errors),
            },
            "underwater_marine_compliant": {
                "passed": self.underwater_marine_compliant,
            },
            "meteorological_forecast_compliant": {
                "passed": self.meteorological_forecast_compliant,
            },
            "rf_spectrum_compliant": {
                "passed": self.rf_spectrum_compliant,
            },
            "mocap_volume_compliant": {
                "passed": self.mocap_volume_compliant,
            },
            "high_speed_tabletop_compliant": {
                "passed": self.high_speed_tabletop_compliant,
            },
            "video_village_compliant": {
                "passed": self.video_village_compliant,
            },
            "grip_crane_compliant": {
                "passed": self.grip_crane_compliant,
            },
            "set_construction_compliant": {
                "passed": self.set_construction_compliant,
            },
            "production_sound_compliant": {
                "passed": self.production_sound_compliant,
            },
            "content_security_compliant": {
                "passed": self.content_security_compliant,
            },
            "set_medic_compliant": {
                "passed": self.set_medic_compliant,
            },
            "ocio_aces_compliant": {
                "passed": self.ocio_aces_compliant,
            },
            "transportation_fleet_compliant": {
                "passed": self.transportation_fleet_compliant,
            },
            "camera_exposure_compliant": {
                "passed": self.camera_exposure_compliant,
            },
            "pii_spi_compliant": {
                "passed": self.pii_spi_compliant,
            },
        }


PromptAuditResult = AuditResult


SENIOR_PM_PERSONA_PROMPT = (
    "You are a world-class senior product manager that recently joined this project "
    "from a top software company. You will inspect everything about this product and "
    "recommend new features and improvements to the product council who will then implement it."
)


class CouncilPersona(str, Enum):
    """The four scoring disciplines of the Autonomous Product Council plus the Senior Product Manager."""
    FORWARD_DEPLOYED_ENGINEER = "council-fde"
    AGENT_SYSTEMS_ENGINEER = "council-agent-engineer"
    AGENT_STRATEGIST = "council-strategist"
    UX_UI_DESIGNER = "council-ux-designer"
    PRODUCT_MANAGER = "council-product-manager"

    # Aliases
    COUNCIL_FDE = "council-fde"
    COUNCIL_AGENT_ENGINEER = "council-agent-engineer"
    COUNCIL_STRATEGIST = "council-strategist"
    COUNCIL_UX_DESIGNER = "council-ux-designer"
    COUNCIL_PRODUCT_MANAGER = "council-product-manager"


class ProductFeatureProposal(BaseModel):
    """A feature or product improvement recommended by the Senior Product Manager."""
    feature_id: str
    title: str
    problem_statement: str
    proposed_solution: str
    target_modules: List[str] = Field(default_factory=list)
    priority: str = "P0"
    status: str = "implemented"


class CouncilFindingSeverity(str, Enum):
    """Severity classification for Product Council audit findings."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    # Aliases
    HIGH = "warning"
    MEDIUM = "warning"
    LOW = "info"


class CouncilFinding(BaseModel):
    """A specific evaluation finding produced by a Council persona."""
    severity: CouncilFindingSeverity = CouncilFindingSeverity.INFO
    category: str
    message: str
    remediation: Optional[str] = None
    suggested_fix: Optional[str] = None
    details: Optional[Dict[str, Any]] = None

    @model_validator(mode="after")
    def sync_remediation(self) -> "CouncilFinding":
        if self.suggested_fix and not self.remediation:
            self.remediation = self.suggested_fix
        elif self.remediation and not self.suggested_fix:
            self.suggested_fix = self.remediation
        return self


class PersonaReviewResult(BaseModel):
    """Evaluation score and findings from a single council persona (max 25.0 pts)."""
    persona: CouncilPersona
    score: float = Field(default=25.0, ge=0.0, le=25.0)
    max_score: float = 25.0
    passed: bool = True
    persona_title: str = ""
    findings: List[CouncilFinding] = Field(default_factory=list)
    summary: str = ""

    @property
    def critical_count(self) -> int:
        return sum(
            1 for f in self.findings
            if str(f.severity).lower() in ("critical", "councilfindingseverity.critical")
        )


class ProductCouncilReport(BaseModel):
    """Unified 100-point 4-persona Product Council evaluation report with Senior PM roadmap."""
    version: str = Field(default_factory=lambda: __version__)
    project_title: str = ""
    timestamp: str = ""
    overall_score: float = Field(default=100.0, ge=0.0, le=100.0)
    passed: bool = True
    critical_findings_count: int = 0
    reviews: List[PersonaReviewResult] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    pm_persona_prompt: str = SENIOR_PM_PERSONA_PROMPT
    pm_recommendations: List[ProductFeatureProposal] = Field(default_factory=list)

    @property
    def persona_reviews(self) -> Dict[str, PersonaReviewResult]:
        res: Dict[str, PersonaReviewResult] = {}
        for r in self.reviews:
            key = r.persona.value if hasattr(r.persona, "value") else str(r.persona)
            res[key] = r
        return res

    @property
    def persona_results(self) -> Dict[str, PersonaReviewResult]:
        return self.persona_reviews


class ProductionBundle(BaseModel):
    """Complete compiled production output bundle."""
    bible: MasterProductionBible
    storyboard_html_path: str
    bundle_json_path: str
    visual_plates: Dict[str, str] = Field(default_factory=dict, description="Asset ID -> file path or SVG")
    rendered_videos: Optional[List[Dict[str, Any]]] = Field(default=None)
    audit_reports: List[AuditResult] = Field(default_factory=list)
    mode: str = Field(default="dry-run", description="dry-run, hybrid, or full-render")
    telemetry: Optional[Dict[str, Any]] = Field(default=None)
    council_report: Optional[ProductCouncilReport] = Field(default=None)

    def __getitem__(self, key: str) -> Any:
        if hasattr(self, key):
            return getattr(self, key)
        raise KeyError(key)

    def get(self, key: str, default: Any = None) -> Any:
        return getattr(self, key, default)

    def __contains__(self, key: str) -> bool:
        return hasattr(self, key)


def load_bible_from_json(path_or_payload: Union[MasterProductionBible, ProductionBundle, str, Path, Dict[str, Any]]) -> MasterProductionBible:
    """Loads and validates a MasterProductionBible from a file path, JSON string, dict, or object.

    Accepts either a raw MasterProductionBible dictionary or a ProductionBundle dictionary
    containing a "bible" key. Raises ValueError on invalid inputs or missing files.
    """
    if isinstance(path_or_payload, MasterProductionBible):
        return path_or_payload
    if isinstance(path_or_payload, ProductionBundle):
        return path_or_payload.bible

    if isinstance(path_or_payload, (str, Path)):
        path = Path(path_or_payload)
        if path.is_file():
            try:
                content = path.read_text(encoding="utf-8")
                data = json.loads(content)
            except Exception as e:
                raise ValueError(f"Failed to read or parse JSON file '{path}': {e}") from e
        else:
            raw_str = str(path_or_payload).strip()
            if raw_str.startswith("{"):
                try:
                    data = json.loads(raw_str)
                except Exception as e:
                    raise ValueError(f"Failed to parse JSON string: {e}") from e
            else:
                raise ValueError(f"Bible file not found: {path_or_payload}")
    elif isinstance(path_or_payload, dict):
        data = path_or_payload
    else:
        raise ValueError(f"Unsupported payload type for load_bible_from_json: {type(path_or_payload)}")

    if not isinstance(data, dict):
        raise ValueError("Decoded JSON payload must be an object/dict")

    try:
        if "bible" in data and isinstance(data["bible"], dict):
            return MasterProductionBible.model_validate(data["bible"])
        return MasterProductionBible.model_validate(data)
    except Exception as e:
        raise ValueError(f"Invalid MasterProductionBible schema: {e}") from e


# ADK 2.0 Architectural Schema Aliases
ScenePromptPayload = ScenePromptSpec


__all__ = [
    "DomainArchetype",
    "CommercialDomain",
    "StorytellingMode",
    "is_mode_b",
    "RegimeType",
    "SensorFormat",
    "OpticalAberrationProfile",
    "DiffusionGrade",
    "ParticulateHazeType",
    "OpticalLensSpec",
    "AudioStemsSpec",
    "StemType",
    "StemChannelStrip",
    "DiegeticSonicSpec",
    "ColorLookSpec",
    "SpeedRampMode",
    "SpeedRampCurveSpec",
    "ActionBeatSpec",
    "CraftCameraSpec",
    "SceneKeyframeSpec",
    "NanoBananaReference",
    "ScenePromptSpec",
    "ScenePromptPayload",
    "MasterCharacterSpec",
    "MasterEnvironmentSpec",
    "MasterBgmSpec",
    "MasterProductionBible",
    "PromptAuditResult",
    "ProductionBundle",
    "AuditFinding",
    "AuditResult",
    "LedWallGeometry",
    "VirtualProductionStageSpec",
    "DmxLightingFixture",
    "MotionControlRigType",
    "TrajectoryWaypoint6DOF",
    "MocoRigSpec",
    "LightingFixtureRole",
    "StudioLightFixtureSpec",
    "LightingRigSpec",
    "RackFocusTransitionCurve",
    "DepthOfFieldSpec",
    "DomainDofSpec",
    "LutGridDimension",
    "ThreeDimensionalLutSpec",
    "DomainLutSpec",
    "SceneColorContinuityReport",
    "DolbyAtmosBedFormat",
    "SpatialCoordinate3D",
    "SpatialAudioObjectSpec",
    "SpatialAudioSoundfieldSpec",
    "VfxRenderPassType",
    "VfxLayerChannelSpec",
    "VfxCompositingManifestSpec",
    "HdrStandard",
    "HdrTransferFunction",
    "ColorVolumeGamut",
    "HdrColorSpace",
    "ToneMappingOperator",
    "HdrToneMapping",
    "HdrMasteringDisplaySpec",
    "HdrMetadataSpec",
    "SceneHdrReport",
    "SceneHdrProfileSpec",
    "BreakdownCategory",
    "ProductionDayType",
    "StripboardColorCode",
    "StripColorCode",
    "ScriptBreakdownSheet",
    "ScriptBreakdownItemSpec",
    "SceneBreakdownSheetSpec",
    "ScriptBreakdownSheetSpec",
    "StripboardStripSpec",
    "DayOutOfDaysRecord",
    "DayOutOfDaysRecordSpec",
    "MasterStripboardScheduleSpec",
    # PM-FEAT-017: Physical Film Emulation Schemas
    "FilmStockManufacturer",
    "FilmGaugeFormat",
    "GrainPhysicsSpec",
    "HalationPhysicsSpec",
    "GateWeavePhysicsSpec",
    "FilmStockSpec",
    "FilmStock",
    # PM-FEAT-018: SMPTE 12M Timecode Sync & Clapper Slate Schemas
    "TimecodeDropFrameMode",
    "Smpte12MTimecodeSpec",
    "ClapperSlateSpec",
    "ClapperSlate",
    "AscMhlHashEntry",
    "AscMhlManifestSpec",
    "AscMhlManifest",
    "MasterProductionSlateSpec",
    # PM-FEAT-019: Aerial Drone Flight Paths & GPS Waypoints
    "DroneRigType",
    "FlightWaypointGPS",
    "GimbalOrientationSpec",
    "SolarPhase",
    "SolarEphemerisSpec",
    "WindDriftVectorSpec",
    "DroneFlightPathSpec",
    "DroneFlight",
    "DroneFlightSpec",
    # PM-FEAT-020: AICP Commercial Production Bid & Budget Breakdown
    "AicpSectionCode",
    "CrewLaborTier",
    "AicpLineItemSpec",
    "AicpTopSheetSummarySpec",
    "MasterAicpBidSpec",
    "AicpBid",
    "AicpBidSpec",
    "AicpLineItem",
    "AicpTopSheet",
    # PM-FEAT-021: Multi-Aspect Social Reframe, Safe-Zone Cropping & Cutdowns
    "DeliverableAspectRatio",
    "CutdownFormatType",
    "SocialDeliveryPlatform",
    "ReframePanMode",
    "AspectCropWindowSpec",
    "CutdownSegmentSpec",
    "CutdownVersionSpec",
    "SceneReframeSpec",
    "DeliveryReframeManifestSpec",
    "ReframeManifest",
    "SceneReframe",
    # PM-FEAT-022: Broadcast QC, PSE Flash-Safety, Loudness & Rights Clearance
    "BroadcastLoudnessStandard",
    "ClearanceCategory",
    "ClearanceStatus",
    "QcVerdictStatus",
    "BroadcastTraffickingSlateSpec",
    "LoudnessComplianceSpec",
    "PseFlashCheckSpec",
    "ClearanceRecordSpec",
    "SceneQcProfileSpec",
    "MasterBroadcastQcSpec",
    "BroadcastQcSpec",
    "BroadcastQcManifest",
    "SceneQcSpec",
    # PM-FEAT-023: 180-Degree Continuity Axis, Eyeline Match & Overhead Blocking Floorplan
    "ScreenDirection",
    "ShotScaleSize",
    "EditorialCutType",
    "StageBlockingEntity",
    "CameraAxisPlacement",
    "InterSceneCutCheckSpec",
    "SceneBlockingSpec",
    "MasterContinuityBlockingSpec",
    "ContinuityManifest",
    "SceneBlocking",
    # PM-FEAT-024: Client Review Notes, Frame-Accurate Annotations & Signoff Gate
    "ReviewApprovalStatus",
    "ReviewerRole",
    "MarkerColorTag",
    "ReviewPinCoordinate",
    "ReviewAnnotationSpec",
    "SceneReviewSignoffSpec",
    "MasterClientReviewSpec",
    "ClientReviewManifest",
    "SceneReviewSpec",
    # PM-FEAT-025: C2PA Content Credentials v2.1 & Talent Likeness Disclosure
    "SyntheticDisclosureTier",
    "C2paActionType",
    "LikenessConsentStatus",
    "C2paIngredientSpec",
    "C2paAssertionActionSpec",
    "TalentLikenessRecordSpec",
    "SceneC2paProvenanceSpec",
    "MasterC2paProvenanceSpec",
    "C2paProvenanceSpec",
    "C2paManifest",
    "SceneProvenanceSpec",
    # PM-FEAT-026: On-Set Stunt, Pyro/SFX, Rigging & Environmental Safety Risk Assessment Matrix / JSA
    "SafetyHazardCategory",
    "RiskSeverityLevel",
    "SafetySignoffStatus",
    "SafetyHazardControlSpec",
    "StandbyMedicalAndEmergencySpec",
    "SceneSafetyRiskSpec",
    "MasterSafetyRiskSpec",
    "SafetyRiskSpec",
    "SafetyJsaManifest",
    "SceneSafetySpec",
    # PM-FEAT-027: Multi-Territory Localization, ADR Dubbing Studio, Lip-Sync Timing & Safe-Supers Engine
    "LocaleSyncStatus",
    "SupersSafeStatus",
    "LocalizedLineSpec",
    "LocaleAdaptationSpec",
    "AdrSpottingCueSpec",
    "LocalizationManifestSpec",
    # PM-FEAT-028: Editorial J-Cut / L-Cut Audio Bridge, BPM Beat-Grid Sync & Music/Foley Spotting Engine
    "AudioBridgeType",
    "EditBridgeSpec",
    "SpottingCueEntry",
    "SpottingManifestSpec",
    # Council Schemas
    "CouncilPersona",
    "CouncilFindingSeverity",
    "CouncilFinding",
    "PersonaReviewResult",
    "ProductCouncilReport",
    "ProductFeatureProposal",
    "SENIOR_PM_PERSONA_PROMPT",
    # PM-FEAT-029: Spatial Video & Stereoscopic 3D Pipeline
    "StereoscopicRigType",
    "SpatialVideoFormat",
    "S3DCameraSpec",
    "SceneStereoscopicSpec",
    "MasterSpatialVideoSpec",
    # PM-FEAT-030: Accessibility & Audio Description (CVAA/WCAG) Compliance
    "AdTargetAudience",
    "AudioDescriptionCueSpec",
    "SceneAccessibilityProfileSpec",
    "MasterAccessibilitySpec",
    # PM-FEAT-031: Wardrobe, Prop & Art Dressing Continuity Schemas
    "PropActionStateEnum",
    "ScenePropContinuityState",
    "SceneWardrobeStateSpec",
    "ArtDressingAnchorSpec",
    "SceneArtContinuitySpec",
    "MasterWardrobePropBible",
    # PM-FEAT-032: AI Compute, Take-Budget & Render Economics Schemas
    "ModelTierRateSpec",
    "TakeVariantRecord",
    "SceneComputeEstimateSpec",
    "RenderBudgetGuardrailSpec",
    "MasterRenderEconomicsManifest",
    # PM-FEAT-033: Motion Graphics, Kinetic Typography & Brand End-Card Schemas
    "GraphicLayerRoleEnum",
    "CompositeStrategyEnum",
    "TypographyPlacementSpec",
    "GraphicSuperCueSpec",
    "BrandEndcardSpec",
    "SceneMotionGraphicsSpec",
    "MasterMotionGraphicsManifest",
    # PM-FEAT-034: OpenTimelineIO (OTIO) Multi-Track Assembly & Cross-Department Coherence Schemas
    "CoherenceDomainPairEnum",
    "CoherenceCheckStatusEnum",
    "CrossDeptCoherenceCheck",
    "OtioTrackSummarySpec",
    "MasterOtioCoherenceManifest",
    # PM-FEAT-035: Live-Render Job Orchestrator, Multi-Take Visual QA & Mode B Frame-Anchor Continuity
    "RenderJobStatusEnum",
    "TakeQaScorecardSpec",
    "FrameAnchorHandoffSpec",
    "SceneRenderJobSpec",
    "MasterRenderJobManifest",
    # PM-FEAT-036: Executive Director's Treatment, Print-Ready Pitch Lookbook & Bible Revision Diff
    "TreatmentSlideTypeEnum",
    "TreatmentBoardSlideSpec",
    "BibleRevisionDeltaItem",
    "BibleRevisionDiffReport",
    "MasterPitchTreatmentSpec",
    # PM-FEAT-037: SMPTE IMF Supplemental Packaging & DCI Theatrical DCP Mastering
    "ImfApplicationProfileEnum",
    "ImfAssetTrackSpec",
    "ImfCompositionPlaylistSpec",
    "DciTheatricalDcpSpec",
    "MasterImfDcpManifest",
    # PM-FEAT-038: Voice Casting, Viseme Lip-Sync Timing & Automated Stem Sidechain Ducking
    "VocalRegisterEnum",
    "VisemeClassEnum",
    "VoiceCastingProfile",
    "VisemeLipSyncCue",
    "SidechainDuckingKeyframe",
    "SceneVoiceDuckingSpec",
    "MasterVoiceDuckingManifest",
    # PM-FEAT-039: Digital Colorimetry Scopes, Waveform/Vectorscope & Shot-Match Continuity
    "ScopeSignalStandardEnum",
    "ShotMatchStatusEnum",
    "SceneScopeTelemetrySpec",
    "AdjacentCutColorMatchSpec",
    "MasterColorScopesManifest",
    # PM-FEAT-040: RFC 8493 BagIt Archive Vault & Agency Delivery Packaging
    "ArchiveRetentionTierEnum",
    "VaultDepartmentEnum",
    "ArchiveVaultEntrySpec",
    "DepartmentVaultSummarySpec",
    "MasterArchiveVaultManifest",
    # PM-FEAT-041: Location Scout, Solar Ephemeris, Acoustic Floor & Permit Risk
    "LocationEnvironmentClassEnum",
    "SolarWindowSuitabilityEnum",
    "AcousticFloorStatusEnum",
    "PermitRiskTierEnum",
    "SolarShootWindowSpec",
    "SceneLocationFeasibilitySpec",
    "MasterLocationScoutManifest",
    # PM-FEAT-042: OpenUSD (.usda) 3D Pre-Vis Stage Graph & Spatial Collision Gate
    "UsdUpAxisEnum",
    "SpatialClearanceStatusEnum",
    "UsdPrimTransformSpec",
    "SpatialCollisionCheckSpec",
    "SceneUsdStageSpec",
    "MasterUsdStageManifest",
    # PM-FEAT-043: VFX Camera Matchmove, Lens Distortion & Rolling-Shutter Telemetry
    "LensDistortionModelEnum",
    "ShutterReadoutTypeEnum",
    "MatchmoveSolveStatusEnum",
    "BrownConradyCoeffSpec",
    "MatchmoveFiducialTrackSpec",
    "SceneMatchmoveSolveSpec",
    "MasterMatchmoveManifest",
    # PM-FEAT-044: Prompt A/B Benchmark Harness, Attention Budget & Coherence Engine
    "PromptVariantStrategyEnum",
    "AttentionRiskLevelEnum",
    "CrossDeptConflictSeverityEnum",
    "CrossDeptConflictSpec",
    "AttentionBudgetMetricsSpec",
    "PromptVariantCandidateSpec",
    "ScenePromptABSpec",
    "MasterPromptABManifest",
    # PM-FEAT-045: Script Supervisor Continuity Log, Camera Report & DPR Engine
    "CoverageStatusEnum",
    "OffloadVerificationEnum",
    "CameraTakeLogSpec",
    "MediaMagazineSpec",
    "SceneScriptSupervisorSpec",
    "DailyProgressReportSpec",
    "MasterScriptSupervisorManifest",
    # PM-FEAT-046: Foley Cue Sheet, Surface Material Acoustics & M&E Stem Delivery
    "FoleySurfaceMaterialEnum",
    "FoleySyncClassEnum",
    "MeBleedStatusEnum",
    "FoleyContactCueSpec",
    "DawTrackBusSpec",
    "SceneMeDeliverySpec",
    "MasterFoleyMeManifest",
    # PM-FEAT-047: Commercial Rights, Legal Disclaimer Supers & Music/Talent Clearance
    "ClaimRiskTierEnum",
    "ClearanceApprovalStatusEnum",
    "MediaUsageTerritoryEnum",
    "MusicRightsTypeEnum",
    "LegalDisclaimerSuperSpec",
    "TalentUsageRightSpec",
    "MusicSyncLicenseSpec",
    "SceneRightsClaimsSpec",
    "MasterRightsClaimsManifest",
    # PM-FEAT-048: Set Power Load, DMX512 Patching & Carbon Sustainability Telemetry
    "PowerSourceTypeEnum",
    "VoltageSystemEnum",
    "DmxProtocolEnum",
    "GreenCertificationTierEnum",
    "DmxPatchChannelSpec",
    "PhaseLoadBalanceSpec",
    "ScenePowerDmxSpec",
    "MasterPowerDmxSustainabilityManifest",
    # PM-FEAT-049: VFX Shot Turnover, Handle-Pull ALE & ShotGrid Vendor Bid
    "VfxComplexityTierEnum",
    "VfxShotTurnoverSpec",
    "MasterVfxTurnoverManifest",
    # PM-FEAT-050: Production Insurance COI, Guild Fringe & Wrap Cost Variance
    "InsuranceCoverageTypeEnum",
    "GuildSignatoryUnionEnum",
    "WrapVarianceStatusEnum",
    "CoiPolicyRequirement",
    "GuildFringeBreakdown",
    "WrapCostVarianceLine",
    "MasterInsuranceWrapManifest",
    # PM-FEAT-051: Broadcast Ad-ID, FFOA Timecode Conform & Multi-Channel Mezzanine Trafficking
    "TrafficDestinationEnum",
    "TimecodeBaseEnum",
    "ConformCheckStatusEnum",
    "AdServerStandardEnum",
    "TimecodeConformOffsetSpec",
    "ChannelMezzanineProfileSpec",
    "VastTrackingBeaconSpec",
    "SceneConformLockSpec",
    "MasterEditorialConformManifest",
    # PM-FEAT-052: Brand Safety Guardrails, Delta-E Color Lock & Client Revision Patch Engine
    "BrandSafetySeverityEnum",
    "BrandRuleCategoryEnum",
    "RevisionPatchTargetEnum",
    "PatchStatusEnum",
    "BrandGuidelineRuleSpec",
    "BrandSafetyViolationSpec",
    "RevisionPatchOperationSpec",
    "PatchBlastRadiusSpec",
    "MasterBrandRevisionManifest",
    # PM-FEAT-053: Multi-Variant DCO Creative Matrix & Compute Deduplication
    "DcoModuleRoleEnum",
    "DcoPlatformTargetEnum",
    "DcoCellStatusEnum",
    "DcoCreativeModuleSpec",
    "DcoVariantCellSpec",
    "SceneDcoParticipationSpec",
    "MasterDcoCampaignMatrixManifest",
    # PM-FEAT-054: Pro Tools AAF/OMF Audio Turnover & Picture-Lock Re-Conform
    "AudioTurnoverFormatEnum",
    "SamplePullModeEnum",
    "ReconChangeOpcodeEnum",
    "ProToolsBusMappingSpec",
    "SceneAudioTurnoverSpec",
    "PictureLockReconEventSpec",
    "MasterAudioTurnoverManifest",
    # PM-FEAT-055: Camera, Grip & Electric Equipment Rental Package, Prep-House Checkout & Truck-Pack Logistics
    "RentalDepartmentEnum",
    "PrepCheckoutStatusEnum",
    "FilterTraySizeEnum",
    "EquipmentRentalLineSpec",
    "TruckBayLoadSpec",
    "SceneEquipmentPackageSpec",
    "MasterEquipmentRentalManifest",
    # PM-FEAT-056: Casting Roster, Hair/Makeup/Prosthetics Continuity & SAG-AFTRA Session/Residual Ledger
    "TalentContractCategoryEnum",
    "HmuContinuityStateEnum",
    "ResidualCycleStatusEnum",
    "TalentSessionContractSpec",
    "HmuLookContinuitySpec",
    "SceneCastingHmuSpec",
    "MasterCastingHmuManifest",
    # PM-FEAT-057: Temporal Identity Lock & Multi-Clip Consistency QA
    "IdentityAnchorClassEnum",
    "TemporalArtifactRiskEnum",
    "TemporalQaVerdictEnum",
    "IdentityAnchorBudgetSpec",
    "SceneTemporalIdentitySpec",
    "MasterTemporalIdentityManifest",
    # PM-FEAT-058: Crew Payroll, Union Signatory & Walkie-Talkie Comms Channel Matrix
    "CrewUnionLocalEnum",
    "OvertimeTierEnum",
    "CommsChannelScopeEnum",
    "CrewDealMemoSpec",
    "WalkieChannelAssignmentSpec",
    "SceneCrewCommsSpec",
    "MasterCrewPayrollCommsManifest",
    # PM-FEAT-059: Hero Product / SKU Packshot Geometry Lock, Label OCR Legibility & PBR Material Look-Dev Engine
    "PackshotSurfaceShaderEnum",
    "LabelLegibilityStatusEnum",
    "PackshotAngleZoneEnum",
    "SkuDimensionsSpec",
    "PbrMaterialShaderSpec",
    "ScenePackshotLockSpec",
    "MasterProductPackshotManifest",
    # PM-FEAT-060: Commercial Cash-Flow Milestone Billing (50/25/25), PO Encumbrance Ledger & Film Tax-Incentive Rebate Engine
    "MilestoneTrancheEnum",
    "PoEncumbranceStatusEnum",
    "TaxIncentiveJurisdictionEnum",
    "BillingMilestoneSpec",
    "PoEncumbranceLineSpec",
    "TaxIncentiveEstimateSpec",
    "SceneFinanceAllocationSpec",
    "MasterProductionFinanceManifest",
    # PM-FEAT-061: Precision Stunt Choreography, Practical SFX Rigging Physics & OSHA/ANSI WLL Compliance
    "StuntDisciplineEnum",
    "PracticalSfxTriggerModeEnum",
    "StuntPhysicsClearanceEnum",
    "RiggingLoadSpec",
    "PracticalSfxCueSpec",
    "SceneStuntSfxSpec",
    "MasterStuntSfxManifest",
    # PM-FEAT-062: Creative Attention, Visual Saliency & ABCD Hook-Retention Pre-Testing Engine
    "AttentionPlatformBenchmarkEnum",
    "SaliencyFocusZoneEnum",
    "AttentionPretestVerdictEnum",
    "SaliencyFixationPointSpec",
    "AbcdScorecardSpec",
    "SceneAttentionSaliencySpec",
    "MasterAttentionSaliencyManifest",
    # PM-FEAT-063: Multi-Layer Storyboard Decomposition, Alpha Matte QA & 2.5D Parallax Rigging
    "StoryboardLayerRoleEnum",
    "AlphaMatteModeEnum",
    "LayerSplitClearanceEnum",
    "StoryboardLayerPlaneSpec",
    "SceneStoryboardLayerSplitSpec",
    "MasterStoryboardLayersManifest",
    # PM-FEAT-064: Post-Production Critical-Path (CPM) Finishing Schedule, Suite Bookings & Air-Date Engine
    "PostSuiteTypeEnum",
    "PostMilestoneStageEnum",
    "PostScheduleStatusEnum",
    "PostTaskNodeSpec",
    "ScenePostFinishingSpec",
    "MasterPostScheduleCpmManifest",
    # PM-FEAT-065: Picture Car Fleet, Insert Trailer & Rolling Roadblock Logistics
    "PictureCarClassEnum",
    "RollingRoadblockStatusEnum",
    "TowingPayloadSpec",
    "RollingRoadblockItcSpec",
    "SceneConvoySpec",
    "MasterPictureCarManifest",
    # PM-FEAT-066: Volumetric LiDAR Scanning, Photogrammetry & Digital Double Acquisition
    "ScanModalityEnum",
    "VolumetricScanStatusEnum",
    "LidarPulseSpec",
    "PhotogrammetryOverlapSpec",
    "DigitalDoubleSpec",
    "SceneVolumetricScanSpec",
    "MasterVolumetricScanManifest",
    # PM-FEAT-067: Underwater Cinematography & Marine Logistics Engine
    "WaterBodyTypeEnum",
    "UnderwaterHousingTypeEnum",
    "DiveSafetyClearanceEnum",
    "UnderwaterOpticsSpec",
    "DiveLogisticsSpec",
    "SceneUnderwaterSpec",
    "MasterUnderwaterMarineManifest",
    # PM-FEAT-068: Meteorological Tracking & Atmospheric Magic-Hour Forecasting Engine
    "AtmosphericConditionEnum",
    "MagicHourPhaseEnum",
    "WeatherCoverActionEnum",
    "MicroclimateReadingSpec",
    "MagicHourWindowSpec",
    "SceneMeteorologicalSpec",
    "MasterMeteorologicalManifest",
    # PM-FEAT-069: On-Set RF Spectrum Coordination, IMD3 Collision Analysis & Genlock/PTP Sync Engine
    "RfBandClassEnum",
    "GenlockSyncSourceEnum",
    "RfClearanceStatusEnum",
    "RfChannelAssignmentSpec",
    "GenlockClockSpec",
    "SceneRfSpectrumSpec",
    "MasterRfSpectrumManifest",
    # PM-FEAT-070: Motion Capture Volume Calibration, Skeletal Retargeting & Facial Rig Pipeline
    "MocapModalityEnum",
    "FacialRigStandardEnum",
    "MocapClearanceStatusEnum",
    "MocapVolumeGeometrySpec",
    "SkeletalRetargetSpec",
    "SceneMocapCaptureSpec",
    "MasterMocapCaptureManifest",
    # PM-FEAT-071: High-Speed Tabletop Cinematography, Macro Bellows Optics & Flicker/Thermal Safety Engine
    "HighSpeedCameraSystemEnum",
    "LightingBallastTypeEnum",
    "HighSpeedClearanceStatusEnum",
    "MacroOpticsBellowsSpec",
    "HighSpeedBurstSpec",
    "FlickerThermalSafetySpec",
    "SceneHighSpeedTabletopSpec",
    "MasterHighSpeedTabletopManifest",
    # PM-FEAT-072: Video Village Signal Topology, 12G-SDI / SMPTE ST 2110 IP Routing & Reference Monitor Calibration
    "VideoTransportProtocolEnum",
    "CoaxCableTypeEnum",
    "MonitorCalibrationGradeEnum",
    "VideoSignalClearanceEnum",
    "SignalLinkSpec",
    "ReferenceMonitorSpec",
    "SceneVideoVillageSpec",
    "MasterVideoVillageManifest",
    # Shared CSV formula-injection neutralization utility (v2.38.0)
    "neutralize_csv_cell",
    # PM-FEAT-073: Precision Grip, Telescoping Crane (Technocrane), Dolly Track & Stabilized Remote Head Structural Physics Engine
    "GripSupportSystemEnum",
    "StabilizedHeadTypeEnum",
    "FloorSurfaceClassEnum",
    "GripCraneClearanceEnum",
    "CraneBoomStabilitySpec",
    "DollyStabilizedHeadSpec",
    "SceneGripCraneSpec",
    "MasterGripCraneManifest",
    # PM-FEAT-074: Scenic Construction, Structural Platform/Flat Engineering, NFPA 701 Fire-Marshal & Stage HVAC Thermal-Acoustic Engine
    "ScenicMaterialClassEnum",
    "StageHvacModeEnum",
    "SetConstructionClearanceEnum",
    "ScenicPlatformLoadSpec",
    "ScenicFlatFireSpec",
    "StageHvacThermalSpec",
    "SceneSetConstructionSpec",
    "MasterSetConstructionManifest",
    # PM-FEAT-075: Production Sound, Sabine-Eyring Room Acoustics, Boom-to-Lav Phase Delay & Multi-Track BWF Engine
    "MicPolarPatternEnum",
    "SoundRecorderFormatEnum",
    "ProductionSoundClearanceEnum",
    "RoomAcousticsSpec",
    "BoomLavPhaseSpec",
    "SoundRollBwfSpec",
    "SceneProductionSoundSpec",
    "MasterProductionSoundManifest",
    # PM-FEAT-076: Content Security & MPA TPN Production Security, Forensic Steganography & Telephoto Standoff Hoarding Engine
    "EmbargoSecurityTierEnum",
    "WatermarkMethodEnum",
    "TpnClearanceStatusEnum",
    "OpticalSightlineSpec",
    "ForensicWatermarkSpec",
    "TpnAccessControlSpec",
    "SceneContentSecuritySpec",
    "MasterContentSecurityManifest",
    # PM-FEAT-077: Set Medic & Occupational Physiology (WBGT, Wind Chill, NIOSH Noise & EMS Trauma)
    "MedicTierEnum",
    "ClothingThermalClassEnum",
    "SetMedicClearanceEnum",
    "ThermalPhysiologySpec",
    "NoiseDosimetrySpec",
    "EmsTraumaReadinessSpec",
    "SceneSetMedicSpec",
    "MasterSetMedicManifest",
    # PM-FEAT-078: OpenColorIO OCIO v2.4 ACES 2.0 Pipeline, IDT Matrix & Gamut Compression
    "CameraIdtSpaceEnum",
    "OdtDisplayTargetEnum",
    "OcioClearanceStatusEnum",
    "IdtMatrixSpec",
    "SpectralMetamerismSpec",
    "GamutQuantizationSpec",
    "SceneOcioAcesSpec",
    "MasterOcioAcesManifest",
    # PM-FEAT-079: Production Transportation, Fleet Axle/DOT Bridge Weight, FMCSA HOS & Basecamp Swept-Path Engine
    "FleetVehicleClassEnum",
    "FleetPropulsionEnum",
    "TransportClearanceEnum",
    "FleetVehicleLoadSpec",
    "DriverHosShiftSpec",
    "BasecampSweptPathSpec",
    "UnitMoveEnergySpec",
    "SceneTransportationFleetSpec",
    "MasterTransportationFleetManifest",
    # PM-FEAT-080: Camera Exposure, Incident Photometry, Optical ND/IR-Cut Stack, EMVA 1288 SNR & Pan-Judder Engine
    "CinemaSensorProfileEnum",
    "NdFiltrationTypeEnum",
    "ExposureClearanceEnum",
    "IncidentPhotometrySpec",
    "OpticalNdStackSpec",
    "SensorEmvaSnrSpec",
    "PanJudderMotionSpec",
    "SceneCameraExposureSpec",
    "MasterCameraExposureManifest",
    "load_bible_from_json",
]



