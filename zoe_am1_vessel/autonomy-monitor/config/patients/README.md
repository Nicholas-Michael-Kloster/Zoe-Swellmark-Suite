# Pseudonymized Subject Configuration Directory

Store only pseudonymized research subject identifiers (`SUBJ001`, `SUBJ002`, etc.).

## Privacy & Constitutional Guardrails

- **Zero PII / MRNs:** Never place real names, dates of birth, medical record numbers (MRNs), or clinical identifiers in filenames, JSON, CSVs, or logs.
- **Non-Clinical Research Only:** All outputs are strictly advisory computational research artifacts (`advisory_only = true`, `clinical_action_authorized = false`).
- **"OK without it" Invariant:** Missing subject metadata falls back safely to documented defaults (`hr_rest_bpm = 70.0`, neutral comfort/fatigue baselines) without blocking operation.
