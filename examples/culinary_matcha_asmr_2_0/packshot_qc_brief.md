# Product Packshot Look-Dev & Label OCR QC Brief — Artisanal Japanese Culinary Ceremonial M

- **Telemetry Token**: `[PACKSHOT_LOCK: skus=2 | shaders=3 | min_px=115.1px | max_drift=2.28% | ocr_passed=True]`
- **Min Projected 1080p Label Height**: `115.09 px`
- **Max Cross-Scene Scale Drift**: `2.28%` (Gate `<= 5.0%`)
- **OCR Legibility Gate Passed**: `True`
- **PBR Calibration Summary**: Arch=culinary_asmr | MAT-01-GLASS[borosilicate_glass: IOR=1.47, Pr=0.06, Pm=0.00, F0=0.036, 3200K]; MAT-02-CERAMIC[matte_ceramic: IOR=1.48, Pr=0.68, Pm=0.02, F0=0.054, 3200K]; MAT-03-AMBER[translucent_amber: IOR=1.51, Pr=0.09, Pm=0.00, F0=0.041, 3200K]

## SKU Dimensional Envelope Catalog
| SKU ID | Product Name | W x H x D (mm) | Label Zone (mm) | Aspect W/H | Min 1080p px | Anchor |
|---|---|---|---|---|---|---|
| `SKU-CUL-01` | Embossed Borosilicate Sauce & Beverage Vessel | 88.0 x 164.0 x 88.0 | 64.0 x 48.0 | 0.537 | 18.0 px | `<image_2>` |
| `SKU-CUL-02` | Ceremonial Stoneware Matcha Canister | 118.0 x 142.0 x 118.0 | 56.0 x 40.0 | 0.831 | 18.0 px | `<image_2>` |

## PBR Surface Shader Calibration
| Material ID | Shader Preset | Hex | Metallic | Roughness | IOR | Clearcoat | SSS (mm) | Specular CCT | Fresnel F0 |
|---|---|---|---|---|---|---|---|---|---|
| `MAT-01-GLASS` | `borosilicate_glass` | `#1C1917` | 0.00 | 0.06 | 1.47 | 0.88 | 4.50 | 3200K | 0.036 |
| `MAT-02-CERAMIC` | `matte_ceramic` | `#EAE4D7` | 0.02 | 0.68 | 1.48 | 0.06 | 0.60 | 3200K | 0.054 |
| `MAT-03-AMBER` | `translucent_amber` | `#B97228` | 0.00 | 0.09 | 1.51 | 0.72 | 4.50 | 3200K | 0.041 |

## Per-Scene Packshot Lock & Reframe Containment
| Scene | SKU | Angle Zone | Label px (1080p) | Scale Drift | Reframe Containment | Legibility | Primary Shader |
|---|---|---|---|---|---|---|---|
| SC01 | `SKU-CUL-01` | `macro_texture_detail` | 138.11 px | 1.96% | 100.0% | `legible_locked` | `borosilicate_glass` |
| SC02 | `SKU-CUL-02` | `macro_texture_detail` | 115.09 px | 2.28% | 100.0% | `legible_locked` | `matte_ceramic` |
