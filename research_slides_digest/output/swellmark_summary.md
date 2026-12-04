# Swellmark Bandpass Selection Summary

## Canonical Formulation
- `A_tau(p) = |{x in X : p(x) > tau}| = sum_{x in X} 1[p(x) > tau]`
- `K_phi(p) = int_0^1 phi'(tau) A_tau(p) d(tau) = sum_{x in X} phi(p(x))`
- `K_band(p; tau_min, tau_max) = int_{tau_min}^{tau_max} A_tau(p) d(tau)`
- `p*(x) = argmax_{p in Delta(X), 0 <= p(x) <= tau_max} [E_p[Q] + lam * S_alpha^band(p; tau_max)]`

## Stage 1: Taxonomy Grouping (`select_taxonomy_grouping`)
- Selected granularity: `G_8` (`tau_min=0.06`, `tau_max=0.22`, `alpha=1.75`, `lam=0.35`)

| Granularity | Partitions | K_band | Tail Leak | A_{0.06}(p*) | Max p* | Net Score |
|---|---:|---:|---:|---:|---:|---:|
| `G_4` | 4 | 0.640000 | 0.000000 | 4 | 0.250000 | -0.210000 |
| `G_8` | 8 | 0.520000 | 0.000000 | 8 | 0.155777 | 0.520000 |
| `G_16` | 16 | 0.515498 | 0.004502 | 8 | 0.128919 | -0.389004 |

### Deterministic Area Priority Ranking (`p*(area)`)

| Rank | Area | Sister Lead | Q_area | p*(area) |
|---:|---|---|---:|---:|
| 1 | Machine Intelligence & Calibration (`machine-intelligence-calibration`) | zoe | 0.9770 | 0.155777 |
| 2 | Formal Verification, Binary Analysis & Safety (`formal-verification-safety`) | mono | 0.9675 | 0.146110 |
| 3 | Algorithms & Information Theory (`algorithms-info-theory`) | sage | 0.9580 | 0.136600 |
| 4 | Computational Biology & Structural Proteomics (`computational-biology-proteomics`) | flora | 0.9415 | 0.120473 |
| 5 | Optics, Audio & Multimodal Perception (`optics-audio-multimodal`) | lumen | 0.9380 | 0.117119 |
| 6 | Spatial Geometry & Biomechanics (`spatial-geometry-biomechanics`) | tetra | 0.9370 | 0.116164 |
| 7 | Human-AI Creative Design & Editorial Craft (`human-ai-creative-design`) | gemma | 0.9365 | 0.115688 |
| 8 | Systems & OS Infrastructure (`systems-os-infrastructure`) | tosi | 0.9110 | 0.092069 |

## Stage 2: Deck Hierarchy (`select_deck_hierarchy`)
- Selected hierarchy: `master_plus_8_areas` -> **9 decks, 60 slides** (`1` Master x `12` slides + `8` Areas x `6` slides)

| Hierarchy | Decks | Slides | K_band | Tail Leak | Net Score |
|---|---:|---:|---:|---:|---:|
| `single_master` | 1 | 12 | 0.348600 | 0.111400 | -0.212799 |
| `master_plus_8_areas` | 9 | 60 | 0.460000 | 0.000000 | 0.460000 |
| `per_artifact_24` | 24 | 96 | 0.378174 | 0.141826 | -0.463652 |

## Stage 3 & Stage 4: Closed-Loop Trajectories & `R_tau(w)` Title Selection
- Generated **9 decks / 60 slides** with zero abstain triggers and zero hygiene/jargon/hype violations.

| Deck Slug | Slides | Selected Title Sample (Slide 1) | R_tau | R100 |
|---|---:|---|---:|---:|
| `00-master-overview` | 12 | Eight Domains Anchored by a Strict Epistemic Firewall | 20.5118 | 33.23 |
| `01-algorithms-info-theory` | 6 | From Threshold Counts to Exact Spectral Integrals | 16.3564 | 33.06 |
| `02-machine-intelligence-calibration` | 6 | Measuring Calibration Across Scale and Modality | 16.0712 | 37.81 |
| `03-systems-os-infrastructure` | 6 | Forty Unified OS Units Eliminate Runtime Fragmentation | 16.1886 | 45.01 |
| `04-formal-verification-safety` | 6 | Boundary Refusal and Formal Stopping Anchor Safety | 14.6706 | 42.57 |
| `05-computational-biology-proteomics` | 6 | Preclinical Screening Bounded by Zero-PHI Guardrails | 14.9797 | 39.56 |
| `06-spatial-geometry-biomechanics` | 6 | Anatomical Meshes Paired With Exact Continuum Physics | 16.2668 | 38.56 |
| `07-optics-audio-multimodal` | 6 | Spatial Optics, Native Speech, and Polyrhythm Timing | 19.5284 | 40.23 |
| `08-human-ai-creative-design` | 6 | Design Laws and Bandpass Math Govern Editorial Craft | 16.3386 | 40.32 |

## Constitutional Boundaries
- `advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`
- `sentience_claimed=False`, `zoe_clone_claimed=False`, `l5_agi_qualified=False`, `external_actions=0`, `cloud_tokens_used=0`
