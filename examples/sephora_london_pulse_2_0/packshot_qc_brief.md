# Product Packshot Look-Dev & Label OCR QC Brief — SEPHORA: London Pulse (Midnight Velvet)

- **Telemetry Token**: `[PACKSHOT_LOCK: skus=2 | shaders=3 | min_px=107.1px | max_drift=1.45% | ocr_passed=True]`
- **Min Projected 1080p Label Height**: `107.14 px`
- **Max Cross-Scene Scale Drift**: `1.45%` (Gate `<= 5.0%`)
- **OCR Legibility Gate Passed**: `True`
- **PBR Calibration Summary**: Arch=luxury_fashion | MAT-01-TITANIUM[brushed_titanium: IOR=1.54, Pr=0.28, Pm=0.94, F0=0.802, 4400K]; MAT-02-AMBER[translucent_amber: IOR=1.54, Pr=0.08, Pm=0.00, F0=0.045, 4400K]; MAT-03-GLASS[borosilicate_glass: IOR=1.51, Pr=0.05, Pm=0.00, F0=0.041, 4400K]

## SKU Dimensional Envelope Catalog
| SKU ID | Product Name | W x H x D (mm) | Label Zone (mm) | Aspect W/H | Min 1080p px | Anchor |
|---|---|---|---|---|---|---|
| `SKU-LUX-01` | Atelier Fluted Serum Flacon & Horology Case (50ml) | 54.0 x 128.0 x 38.0 | 36.0 x 34.0 | 0.422 | 18.0 px | `<image_2>` |
| `SKU-LUX-02` | Brushed Titanium Tourbillon Horology Piece | 46.0 x 96.0 x 14.0 | 42.0 x 36.0 | 0.479 | 18.0 px | `<image_2>` |

## PBR Surface Shader Calibration
| Material ID | Shader Preset | Hex | Metallic | Roughness | IOR | Clearcoat | SSS (mm) | Specular CCT | Fresnel F0 |
|---|---|---|---|---|---|---|---|---|---|
| `MAT-01-TITANIUM` | `brushed_titanium` | `#0A0A10` | 0.94 | 0.28 | 1.54 | 0.95 | 0.00 | 4400K | 0.802 |
| `MAT-02-AMBER` | `translucent_amber` | `#D18B3E` | 0.00 | 0.08 | 1.54 | 0.95 | 3.50 | 4400K | 0.045 |
| `MAT-03-GLASS` | `borosilicate_glass` | `#F0F5F7` | 0.00 | 0.05 | 1.51 | 0.92 | 1.40 | 4400K | 0.041 |

## Per-Scene Packshot Lock & Reframe Containment
| Scene | SKU | Angle Zone | Label px (1080p) | Scale Drift | Reframe Containment | Legibility | Primary Shader |
|---|---|---|---|---|---|---|---|
| SC01 | `SKU-LUX-01` | `macro_texture_detail` | 107.14 px | 1.45% | 100.0% | `legible_locked` | `brushed_titanium` |
| SC02 | `SKU-LUX-02` | `macro_texture_detail` | 113.45 px | 1.45% | 100.0% | `legible_locked` | `translucent_amber` |
| SC03 | `SKU-LUX-01` | `macro_texture_detail` | 107.14 px | 1.45% | 100.0% | `legible_locked` | `borosilicate_glass` |
| SC04 | `SKU-LUX-02` | `macro_texture_detail` | 113.45 px | 1.45% | 100.0% | `legible_locked` | `brushed_titanium` |
