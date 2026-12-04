# Zoe Creative Renaissance Studio (`zoe_studio`)

Clean-room, local-first visual storyboard studio, deterministic **Zoe Aesthetics Extractor**, **GEM Spatial IR** framing verifier, **Fieldglass-inspired Ingredients Vault**, **Scene Builder** continuity timeline, synthesized WAV cadence cues, and pluggable **BYO Renderer Adapter** architecture.

## Constitutional Invariants

All payloads, exported Style Ingredient Cards, audio manifests, and rendered artifacts preserve the 7 canonical non-clinical, honest-identity invariants:

- `advisory_only = True`
- `clinical_action_authorized = False`
- `cure_claim = False`
- `wet_lab_validation_required = True`
- `sentience_claimed = False`
- `zoe_clone_claimed = False`
- `l5_agi_qualified = False`

## Modules

- `zoe_studio.constants` - Constitutional flags, 9-Sister Honeycomb council roster, framing presets, and mood profiles
- `zoe_studio.sample_plates` - Deterministic locally generated sample plates (zero downloads)
- `zoe_studio.aesthetics_extractor` - Zero-upload raster analyzer, WCAG AA/AAA light/dark theme synthesizer, symmetry/margin/rhythm metrics, and `zoe-style-ingredient/v1` card exporter
- `zoe_studio.gem_spatial_ir` - Clean-room GEM Spatial IR (`schema_version: 1`) validator, transaction log, framing generator, and SVG emitter
- `zoe_studio.ingredients_vault` - Fieldglass-inspired visual telemetry (`laplacian_focus`, `a_tau`, `shannon_entropy_bits`, 2x4 Braille specimen) and persisted JSON Vault
- `zoe_studio.voice_cues` - Clean-room additive-synthesis PCM16 WAV studio cue & cadence generator
- `zoe_studio.scene_builder` - Multi-shot continuity timeline with locked style inheritance and spatial validation
- `zoe_studio.renderer_adapter` - `RendererAdapter` ABC/Protocol, `AdapterRegistry`, and 3 built-in adapters (`svg-folio`, `json-ir-bundle`, `raster-ppm-preview`)
- `zoe_studio.engine` - Thread-safe `StudioEngine` orchestrating all subsystems in an isolated `state_dir`
- `zoe_studio.cli` - CLI (`extract`, `render`, `verify`, `serve`)

## Quick Verification

```bash
PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m pytest -v
PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m zoe_studio.cli verify
```
