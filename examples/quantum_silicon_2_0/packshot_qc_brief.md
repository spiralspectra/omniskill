# Product Packshot Look-Dev & Label OCR QC Brief — Advanced Quantum Computing Silicon Proce

- **Telemetry Token**: `[PACKSHOT_LOCK: skus=2 | shaders=3 | min_px=104.7px | max_drift=2.28% | ocr_passed=True]`
- **Min Projected 1080p Label Height**: `104.73 px`
- **Max Cross-Scene Scale Drift**: `2.28%` (Gate `<= 5.0%`)
- **OCR Legibility Gate Passed**: `True`
- **PBR Calibration Summary**: Arch=tech_hardware | MAT-01-ALUMINUM[anodized_aluminum: IOR=1.52, Pr=0.20, Pm=0.92, F0=0.785, 5800K]; MAT-02-OPTICS[borosilicate_glass: IOR=1.52, Pr=0.12, Pm=0.00, F0=0.043, 5800K]; MAT-03-TITANIUM[brushed_titanium: IOR=1.54, Pr=0.30, Pm=0.95, F0=0.810, 5800K]

## SKU Dimensional Envelope Catalog
| SKU ID | Product Name | W x H x D (mm) | Label Zone (mm) | Aspect W/H | Min 1080p px | Anchor |
|---|---|---|---|---|---|---|
| `SKU-TECH-01` | Bead-Blasted Unibody Flagship Compute Device | 148.0 x 74.0 x 9.2 | 68.0 x 32.0 | 2.000 | 18.0 px | `<image_2>` |
| `SKU-TECH-02` | Sapphire & Borosilicate Optical Sensor Module | 44.0 x 44.0 x 12.4 | 32.0 x 28.0 | 1.000 | 18.0 px | `<image_2>` |

## PBR Surface Shader Calibration
| Material ID | Shader Preset | Hex | Metallic | Roughness | IOR | Clearcoat | SSS (mm) | Specular CCT | Fresnel F0 |
|---|---|---|---|---|---|---|---|---|---|
| `MAT-01-ALUMINUM` | `anodized_aluminum` | `#030712` | 0.92 | 0.20 | 1.52 | 0.35 | 0.00 | 5800K | 0.785 |
| `MAT-02-OPTICS` | `borosilicate_glass` | `#E6F2F5` | 0.00 | 0.12 | 1.52 | 0.92 | 1.00 | 5800K | 0.043 |
| `MAT-03-TITANIUM` | `brushed_titanium` | `#6E737B` | 0.95 | 0.30 | 1.54 | 0.15 | 0.00 | 5800K | 0.810 |

## Per-Scene Packshot Lock & Reframe Containment
| Scene | SKU | Angle Zone | Label px (1080p) | Scale Drift | Reframe Containment | Legibility | Primary Shader |
|---|---|---|---|---|---|---|---|
| SC01 | `SKU-TECH-01` | `macro_texture_detail` | 119.69 px | 2.04% | 100.0% | `legible_locked` | `anodized_aluminum` |
| SC02 | `SKU-TECH-02` | `macro_texture_detail` | 104.73 px | 2.28% | 100.0% | `legible_locked` | `borosilicate_glass` |
