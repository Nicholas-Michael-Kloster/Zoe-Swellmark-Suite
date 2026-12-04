# Poetic Resonance Studio — Tauri 2.0 (Rust + WebGPU)

A native cross-platform **Linux** (`x86_64` & `ARM64` Debian/Ubuntu) and **Android** application implementing the **Accessible-Volume Poetic Resonance Engine**:

$$A_{\tau}(p) = |\{x \in X : p(x) > \tau\}| = \sum_{x \in X} \mathbf{1}[p(x) > \tau]$$

$$p_t^*(x) = \operatorname{clip}\!\left(\left[\frac{(\alpha - 1)\bigl(Q_t(x) - \mu_t^*\bigr)}{\alpha \lambda_t}\right]_+^{\frac{1}{\alpha - 1}}, \; 0, \; \tau_{\max, t}\right), \qquad \sum_{x \in X} p_t^*(x) = 1$$

## Architecture Overview

- **Native Rust Backend (`src-tauri/src/`)**:
  - `accessible_volume.rs` — Strict superlevel-set cardinality $A_\tau(p)$, layer-cake Capped-Tsallis bandpass functional $K_{\text{band}}(p^*)$, and 56-iteration IEEE-754 bisection solver for dual threshold $\mu_t^*$.
  - `prosody_yin.rs` — Real-time YIN fundamental frequency ($F_0$) estimator (Cumulative Mean Normalized Difference Function + parabolic interpolation) and inter-onset Shannon prosodic entropy $H_{\text{meter}}(t)$.
  - `resonance.rs` — Unified Poetic Resonance Functional $\mathcal{R}(\mathbf{w})$ with closed-loop **Diverge $\to$ Crystallize** trajectory annealing across stanza lines.
  - `lib.rs` — `#[cfg_attr(mobile, tauri::mobile_entry_point)]` exposing all IPC commands + persistent native JSON anthology in `app_data_dir()`.
- **WebGPU / ONNX Frontend Worker (`src/llm_worker.js`)**:
  - Runs `@huggingface/transformers` (`onnx-community/SmolLM2-135M-ONNX`, `HuggingFaceTB/SmolLM2-135M-Instruct`, or `Xenova/gpt2`) on **WebGPU** (`q4f16` / `q4`) with automatic **WASM (`q8`)** fallback, plus offline `onnx-community/whisper-tiny.en` ASR fallback for Linux WebKitGTK and Android WebView.

## 1. Linux Build & Run (`x86_64` or `aarch64` Debian/Ubuntu)

### System Prerequisites
```bash
sudo apt update
sudo apt install -y libwebkit2gtk-4.1-dev build-essential curl wget file \
  libxdo-dev libssl-dev libayatana-appindicator3-dev librsvg2-dev libasound2-dev
```

### Install, Test & Launch
```bash
npm install
npm run test:math          # Verifies KKT simplex, Markov bounds & YIN F0 accuracy
cargo test --manifest-path src-tauri/Cargo.toml
npm run tauri:dev          # Launches native Linux desktop studio
npm run tauri:build        # Produces .deb / .AppImage in src-tauri/target/release/bundle/
```

## 2. Android Build & Live Device Deploy (e.g., Google Pixel ARM64)

### Prerequisites
1. Android SDK + NDK installed (`ANDROID_HOME` and `NDK_HOME` exported).
2. Add Rust Android targets:
   ```bash
   rustup target add aarch64-linux-android armv7-linux-androideabi x86_64-linux-android i686-linux-android
   ```

### Initialize Android Target & Patch Two-Layer Microphone Permissions
Android WebView requires both OS Manifest declarations (`RECORD_AUDIO` + `MODIFY_AUDIO_SETTINGS`) and a `WebChromeClient.onPermissionRequest` override in `MainActivity.kt` so `getUserMedia({ audio: true })` succeeds without `NotAllowedError`:

```bash
npm run android:init
```
*(This runs `tauri android init` followed automatically by `python3 scripts/patch_android_audio.py`.)*

### Run Live on Connected Android Phone or Build APK / AAB
```bash
TAURI_DEV_HOST=$(hostname -I | awk '{print $1}') npm run android:dev
npm run android:build
```
