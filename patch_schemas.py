import re

with open("omni_director/schemas.py", "r") as f:
    content = f.read()

# 1. Refactor ActionBeatSpec.normalize_beat
old_normalize_beat = """    @model_validator(mode="before")
    @classmethod
    def normalize_beat(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "timecode" in data and ("timestamp" not in data or not data["timestamp"]):
                data["timestamp"] = data["timecode"]
            if "action_description" in data and ("description" not in data or not data["description"]):
                data["description"] = data["action_description"]
            if "beat_title" in data and ("description" not in data or not data["description"]):
                data["description"] = data["beat_title"]
        return data"""

new_normalize_beat = """    @model_validator(mode="before")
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
        return data"""
content = content.replace(old_normalize_beat, new_normalize_beat)

# 2. Refactor normalize_grid_dimension and normalize_gamut_transform
old_grid = """    @field_validator("grid_dimension", mode="before")
    @classmethod
    def normalize_grid_dimension(cls, v: Any) -> Any:
        if isinstance(v, int):
            if v <= 17:
                return LutGridDimension.GRID_17
            elif v >= 65:
                return LutGridDimension.GRID_65
            else:
                return LutGridDimension.GRID_33
        if isinstance(v, str):
            v_clean = v.strip().lower()
            if "17" in v_clean:
                return LutGridDimension.GRID_17
            if "65" in v_clean:
                return LutGridDimension.GRID_65
            if "33" in v_clean:
                return LutGridDimension.GRID_33
        return v"""

new_grid = """    @field_validator("grid_dimension", mode="before")
    @classmethod
    def normalize_grid_dimension(cls, v: Any) -> Any:
        if isinstance(v, int):
            return LutGridDimension.GRID_17 if v <= 17 else (LutGridDimension.GRID_65 if v >= 65 else LutGridDimension.GRID_33)
        if isinstance(v, str):
            v_clean = v.strip().lower()
            _map = {"17": LutGridDimension.GRID_17, "65": LutGridDimension.GRID_65, "33": LutGridDimension.GRID_33}
            return next((val for k, val in _map.items() if k in v_clean), v)
        return v"""
content = content.replace(old_grid, new_grid)

old_gamut = """    @field_validator("gamut_transform", mode="before")
    @classmethod
    def normalize_gamut_transform(cls, v: Any) -> Any:
        if isinstance(v, str):
            v_clean = v.strip().lower()
            for member in ColorGamutTransform:
                if v_clean == member.value.lower() or v_clean == member.name.lower():
                    return member
            if "arri" in v_clean:
                return ColorGamutTransform.ARRI_LOGC4_TO_REC709
            if "red" in v_clean:
                return ColorGamutTransform.RED_LOG3G10_TO_REC709
            if "sony" in v_clean:
                return ColorGamutTransform.SONY_SLOG3_TO_REC709
            if "canon" in v_clean:
                return ColorGamutTransform.CANON_CLOG2_TO_REC709
            if "blackmagic" in v_clean or "bmd" in v_clean:
                return ColorGamutTransform.BMD_FILM_GEN5_TO_REC709
            if "aces" in v_clean:
                return ColorGamutTransform.ACESCG_TO_REC709
            if "rec709" in v_clean or "rec.709" in v_clean:
                return ColorGamutTransform.REC709_NEUTRAL
        return v"""

new_gamut = """    @field_validator("gamut_transform", mode="before")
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
        return v"""
content = content.replace(old_gamut, new_gamut)

# Add new schemas before class ScenePromptSpec
insertion_point = "class ScenePromptSpec(BaseModel):"

new_schemas = """# PM-FEAT-065: Picture Car Fleet, Insert Trailer & Rolling Roadblock Logistics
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

class ScenePromptSpec(BaseModel):"""
content = content.replace(insertion_point, new_schemas)

# ScenePromptSpec attributes
old_sps = """    post_finishing_spec: Optional[ScenePostFinishingSpec] = Field(
        default=None,
        description="Post-production CPM finishing schedule specification"
    )"""

new_sps = """    post_finishing_spec: Optional[ScenePostFinishingSpec] = Field(
        default=None,
        description="Post-production CPM finishing schedule specification"
    )
    picture_car_spec: Optional[SceneConvoySpec] = None
    volumetric_scan_spec: Optional[SceneVolumetricScanSpec] = None"""
content = content.replace(old_sps, new_sps)

# ScenePromptSpec setattr
old_sps_setattr = """        if name in ("post_cpm", "cpm_schedule"):
            super().__setattr__("post_finishing_spec", value)
            return
        super().__setattr__(name, value)"""

new_sps_setattr = """        if name in ("post_cpm", "cpm_schedule"):
            super().__setattr__("post_finishing_spec", value)
            return
        if name in ("picture_car", "convoy_spec"):
            super().__setattr__("picture_car_spec", value)
            return
        if name in ("volumetric_scan", "lidar_spec"):
            super().__setattr__("volumetric_scan_spec", value)
            return
        super().__setattr__(name, value)"""
content = content.replace(old_sps_setattr, new_sps_setattr)

# MasterProductionBible attributes
old_mpb = """    master_post_schedule: Optional[MasterPostScheduleCpmManifest] = Field(
        default=None,
        description="Post-Production Critical-Path (CPM) Finishing Schedule (PM-FEAT-064)"
    )"""

new_mpb = """    master_post_schedule: Optional[MasterPostScheduleCpmManifest] = Field(
        default=None,
        description="Post-Production Critical-Path (CPM) Finishing Schedule (PM-FEAT-064)"
    )
    master_picture_car: Optional[MasterPictureCarManifest] = Field(
        default=None,
        description="Picture Car Fleet, Insert Trailer & Rolling Roadblock Logistics (PM-FEAT-065)"
    )
    master_volumetric_scan: Optional[MasterVolumetricScanManifest] = Field(
        default=None,
        description="Volumetric LiDAR Scanning, Photogrammetry & Digital Double Acquisition (PM-FEAT-066)"
    )"""
content = content.replace(old_mpb, new_mpb)

# MasterProductionBible setattr
old_mpb_setattr = """        if name in ("post_schedule_manifest", "cpm_manifest"):
            super().__setattr__("master_post_schedule", value)
            return
        super().__setattr__(name, value)"""

new_mpb_setattr = """        if name in ("post_schedule_manifest", "cpm_manifest"):
            super().__setattr__("master_post_schedule", value)
            return
        if name in ("picture_car_manifest", "master_picture_car_manifest"):
            super().__setattr__("master_picture_car", value)
            return
        if name in ("volumetric_scan_manifest", "master_volumetric_scan_manifest"):
            super().__setattr__("master_volumetric_scan", value)
            return
        super().__setattr__(name, value)"""
content = content.replace(old_mpb_setattr, new_mpb_setattr)

# AuditResult attributes
old_ar = """    post_schedule_compliant: bool = True"""
new_ar = """    post_schedule_compliant: bool = True
    picture_car_compliant: bool = True
    volumetric_scan_compliant: bool = True"""
content = content.replace(old_ar, new_ar)

# __all__ 
old_all = """    "ScenePostFinishingSpec",
    "MasterPostScheduleCpmManifest",
    "load_bible_from_json",
]"""

new_all = """    "ScenePostFinishingSpec",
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
    "load_bible_from_json",
]"""
content = content.replace(old_all, new_all)

with open("omni_director/schemas.py", "w") as f:
    f.write(content)
print("Updated schemas.py successfully")
