# Product Packshot Look-Dev & Label OCR QC Brief — Solarpunk Architectural Sanctuary Featur

- **Telemetry Token**: `[PACKSHOT_LOCK: skus=2 | shaders=3 | min_px=75.5px | max_drift=1.96% | ocr_passed=True]`
- **Min Projected 1080p Label Height**: `75.45 px`
- **Max Cross-Scene Scale Drift**: `1.96%` (Gate `<= 5.0%`)
- **OCR Legibility Gate Passed**: `True`
- **PBR Calibration Summary**: Arch=architectural_sanctuary | MAT-01-CERAMIC[matte_ceramic: IOR=1.48, Pr=0.68, Pm=0.02, F0=0.054, 3800K]; MAT-02-TITANIUM[brushed_titanium: IOR=1.54, Pr=0.34, Pm=0.92, F0=0.786, 3800K]; MAT-03-TEXTILE[satin_textile: IOR=1.42, Pr=0.58, Pm=0.00, F0=0.030, 3800K]

## SKU Dimensional Envelope Catalog
| SKU ID | Product Name | W x H x D (mm) | Label Zone (mm) | Aspect W/H | Min 1080p px | Anchor |
|---|---|---|---|---|---|---|
| `SKU-ARCH-01` | Sculptural Matte Ceramic Acoustic Luminaire | 240.0 x 165.0 x 240.0 | 110.0 x 54.0 | 1.454 | 18.0 px | `<image_2>` |
| `SKU-ARCH-02` | Honed Limestone & Brushed Brass Sanctuary Fixture | 310.0 x 98.0 x 195.0 | 124.0 x 52.0 | 3.163 | 18.0 px | `<image_2>` |

## PBR Surface Shader Calibration
| Material ID | Shader Preset | Hex | Metallic | Roughness | IOR | Clearcoat | SSS (mm) | Specular CCT | Fresnel F0 |
|---|---|---|---|---|---|---|---|---|---|
| `MAT-01-CERAMIC` | `matte_ceramic` | `#1C1917` | 0.02 | 0.68 | 1.48 | 0.08 | 0.80 | 3800K | 0.054 |
| `MAT-02-TITANIUM` | `brushed_titanium` | `#878B90` | 0.92 | 0.34 | 1.54 | 0.10 | 0.00 | 3800K | 0.786 |
| `MAT-03-TEXTILE` | `satin_textile` | `#6B675E` | 0.00 | 0.58 | 1.42 | 0.00 | 0.60 | 3800K | 0.030 |

## Per-Scene Packshot Lock & Reframe Containment
| Scene | SKU | Angle Zone | Label px (1080p) | Scale Drift | Reframe Containment | Legibility | Primary Shader |
|---|---|---|---|---|---|---|---|
| SC01 | `SKU-ARCH-01` | `macro_texture_detail` | 78.35 px | 1.96% | 100.0% | `legible_locked` | `matte_ceramic` |
| SC02 | `SKU-ARCH-02` | `macro_texture_detail` | 75.45 px | 1.88% | 100.0% | `legible_locked` | `brushed_titanium` |
