# Product Packshot Look-Dev & Label OCR QC Brief — Cyberpunk Neon-Lit High-Speed Electric M

- **Telemetry Token**: `[PACKSHOT_LOCK: skus=2 | shaders=3 | min_px=38.5px | max_drift=3.37% | ocr_passed=True]`
- **Min Projected 1080p Label Height**: `38.46 px`
- **Max Cross-Scene Scale Drift**: `3.37%` (Gate `<= 5.0%`)
- **OCR Legibility Gate Passed**: `True`
- **PBR Calibration Summary**: Arch=automotive_robotics | MAT-01-ANODIZED[anodized_aluminum: IOR=1.50, Pr=0.22, Pm=0.92, F0=0.785, 6500K]; MAT-02-CARBON[carbon_weave: IOR=1.50, Pr=0.26, Pm=0.18, F0=0.186, 6500K]; MAT-03-TITANIUM[brushed_titanium: IOR=1.54, Pr=0.30, Pm=0.95, F0=0.810, 6500K]

## SKU Dimensional Envelope Catalog
| SKU ID | Product Name | W x H x D (mm) | Label Zone (mm) | Aspect W/H | Min 1080p px | Anchor |
|---|---|---|---|---|---|---|
| `SKU-AUTO-01` | Aerodynamic Chassis Badge & Solid-State LIDAR Pod | 210.0 x 88.0 x 34.0 | 148.0 x 54.0 | 2.386 | 18.0 px | `<image_2>` |
| `SKU-AUTO-02` | Forged Titanium Caliper & Actuator Housing | 265.0 x 130.0 x 115.0 | 120.0 x 46.0 | 2.038 | 18.0 px | `<image_2>` |

## PBR Surface Shader Calibration
| Material ID | Shader Preset | Hex | Metallic | Roughness | IOR | Clearcoat | SSS (mm) | Specular CCT | Fresnel F0 |
|---|---|---|---|---|---|---|---|---|---|
| `MAT-01-ANODIZED` | `anodized_aluminum` | `#0B0E14` | 0.92 | 0.22 | 1.50 | 0.85 | 0.00 | 6500K | 0.785 |
| `MAT-02-CARBON` | `carbon_weave` | `#22252A` | 0.18 | 0.26 | 1.50 | 0.75 | 0.00 | 6500K | 0.186 |
| `MAT-03-TITANIUM` | `brushed_titanium` | `#8A9096` | 0.95 | 0.30 | 1.54 | 0.20 | 0.00 | 6500K | 0.810 |

## Per-Scene Packshot Lock & Reframe Containment
| Scene | SKU | Angle Zone | Label px (1080p) | Scale Drift | Reframe Containment | Legibility | Primary Shader |
|---|---|---|---|---|---|---|---|
| SC01 | `SKU-AUTO-01` | `silhouette_rim` | 45.15 px | 3.37% | 100.0% | `legible_locked` | `anodized_aluminum` |
| SC02 | `SKU-AUTO-02` | `silhouette_rim` | 38.46 px | 3.29% | 100.0% | `legible_locked` | `carbon_weave` |
