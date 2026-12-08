# Product Packshot Look-Dev & Label OCR QC Brief — The Kinetic Fabric: Grounded Innovation

- **Telemetry Token**: `[PACKSHOT_LOCK: skus=2 | shaders=3 | min_px=72.1px | max_drift=2.28% | ocr_passed=True]`
- **Min Projected 1080p Label Height**: `72.06 px`
- **Max Cross-Scene Scale Drift**: `2.28%` (Gate `<= 5.0%`)
- **OCR Legibility Gate Passed**: `True`
- **PBR Calibration Summary**: Arch=kinetic_action | MAT-01-CARBON[carbon_weave: IOR=1.50, Pr=0.34, Pm=0.18, F0=0.186, 5600K]; MAT-02-TEXTILE[satin_textile: IOR=1.42, Pr=0.56, Pm=0.00, F0=0.030, 5600K]; MAT-03-ALUMINUM[anodized_aluminum: IOR=1.48, Pr=0.26, Pm=0.90, F0=0.769, 5600K]

## SKU Dimensional Envelope Catalog
| SKU ID | Product Name | W x H x D (mm) | Label Zone (mm) | Aspect W/H | Min 1080p px | Anchor |
|---|---|---|---|---|---|---|
| `SKU-KIN-01` | Carbon-Fiber Athletic Wearable & Biometric Rig | 122.0 x 138.0 x 285.0 | 84.0 x 42.0 | 0.884 | 18.0 px | `<image_2>` |
| `SKU-KIN-02` | Ripstop Aero-Weave Performance Shell | 380.0 x 520.0 x 110.0 | 92.0 x 44.0 | 0.731 | 18.0 px | `<image_2>` |

## PBR Surface Shader Calibration
| Material ID | Shader Preset | Hex | Metallic | Roughness | IOR | Clearcoat | SSS (mm) | Specular CCT | Fresnel F0 |
|---|---|---|---|---|---|---|---|---|---|
| `MAT-01-CARBON` | `carbon_weave` | `#0F172A` | 0.18 | 0.34 | 1.50 | 0.70 | 0.00 | 5600K | 0.186 |
| `MAT-02-TEXTILE` | `satin_textile` | `#1E2A38` | 0.00 | 0.56 | 1.42 | 0.05 | 0.60 | 5600K | 0.030 |
| `MAT-03-ALUMINUM` | `anodized_aluminum` | `#9EA5AE` | 0.90 | 0.26 | 1.48 | 0.20 | 0.00 | 5600K | 0.769 |

## Per-Scene Packshot Lock & Reframe Containment
| Scene | SKU | Angle Zone | Label px (1080p) | Scale Drift | Reframe Containment | Legibility | Primary Shader |
|---|---|---|---|---|---|---|---|
| SC01 | `SKU-KIN-01` | `macro_texture_detail` | 72.06 px | 1.96% | 100.0% | `legible_locked` | `carbon_weave` |
| SC02 | `SKU-KIN-02` | `macro_texture_detail` | 75.49 px | 1.80% | 100.0% | `legible_locked` | `satin_textile` |
| SC03 | `SKU-KIN-01` | `macro_texture_detail` | 72.06 px | 2.28% | 100.0% | `legible_locked` | `anodized_aluminum` |
| SC04 | `SKU-KIN-02` | `macro_texture_detail` | 75.49 px | 1.88% | 100.0% | `legible_locked` | `carbon_weave` |
