pub mod accessible_volume;
pub mod prosody_yin;
pub mod resonance;

use std::fs;
use std::sync::Mutex;
use serde::{Deserialize, Serialize};
use tauri::{AppHandle, Manager, State};

use accessible_volume::{solve_bandpass_kkt, BandpassParams, BandpassSolution};
use prosody_yin::{compute_prosodic_entropy, detect_pitch_yin, ProsodyFrameReport};
use resonance::{evaluate_poetic_token, ResonanceConfig, TokenEvalInput, TokenEvalOutput};

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SavedPoemEntry {
    pub id: String,
    pub title: String,
    pub text: String,
    pub mean_resonance: f64,
    pub chill_peaks: usize,
}

#[derive(Default)]
pub struct StudioState {
    pub recent_intervals_ms: Mutex<Vec<f64>>,
}

#[tauri::command]
fn solve_bandpass_command(logits_desc: Vec<f64>, params: BandpassParams) -> BandpassSolution {
    solve_bandpass_kkt(&logits_desc, &params)
}

#[tauri::command]
fn evaluate_stanza_command(
    tokens: Vec<TokenEvalInput>,
    config: ResonanceConfig,
) -> Vec<TokenEvalOutput> {
    let mut outputs = Vec::with_capacity(tokens.len());
    let mut prev_vol: Option<usize> = None;
    for mut tok in tokens {
        tok.prev_a_tau_min = prev_vol;
        let out = evaluate_poetic_token(&tok, &config);
        prev_vol = Some(out.bandpass.a_tau_min_star);
        outputs.push(out);
    }
    outputs
}

#[tauri::command]
fn analyze_prosody_frame_command(
    samples: Vec<f32>,
    sample_rate: f64,
    intervals_ms: Vec<f64>,
    state: State<'_, StudioState>,
) -> ProsodyFrameReport {
    let (f0_hz, clarity, rms_energy) = detect_pitch_yin(&samples, sample_rate, 70.0, 520.0, 0.15);

    let mut guard = state
        .recent_intervals_ms
        .lock()
        .unwrap_or_else(|e| e.into_inner());
    if !intervals_ms.is_empty() {
        *guard = intervals_ms;
    }
    let (prosodic_entropy_bits, prosodic_lock) = compute_prosodic_entropy(&guard, 0.55);
    let pitch_mod = f0_hz
        .filter(|f| f.is_finite())
        .map(|f| ((f - 110.0).abs() / 220.0).min(0.35))
        .unwrap_or(0.0);
    let rms_safe = if rms_energy.is_finite() { rms_energy } else { 0.0 };
    let clarity_safe = if clarity.is_finite() { clarity } else { 0.0 };
    let vocal_texture_phi = (rms_safe * 3.2 * 0.55 + clarity_safe * 0.25 + pitch_mod).clamp(0.18, 1.0);

    ProsodyFrameReport {
        f0_hz,
        clarity,
        rms_energy,
        prosodic_entropy_bits,
        prosodic_lock,
        vocal_texture_phi,
    }
}

#[tauri::command]
fn load_saved_anthology(app: AppHandle) -> Result<Vec<SavedPoemEntry>, String> {
    let dir = app.path().app_data_dir().map_err(|e| e.to_string())?;
    let file = dir.join("anthology.json");
    if !file.exists() {
        return Ok(vec![]);
    }
    let raw = fs::read_to_string(file).map_err(|e| e.to_string())?;
    serde_json::from_str(&raw).map_err(|e| e.to_string())
}

#[tauri::command]
fn save_poem_to_anthology(
    app: AppHandle,
    entry: SavedPoemEntry,
) -> Result<Vec<SavedPoemEntry>, String> {
    let dir = app.path().app_data_dir().map_err(|e| e.to_string())?;
    fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    let file = dir.join("anthology.json");

    let mut list: Vec<SavedPoemEntry> = if file.exists() {
        let raw = fs::read_to_string(&file).unwrap_or_else(|_| "[]".to_string());
        serde_json::from_str(&raw).unwrap_or_default()
    } else {
        vec![]
    };

    list.retain(|item| item.id != entry.id);
    list.insert(0, entry);
    let serialized = serde_json::to_string_pretty(&list).map_err(|e| e.to_string())?;
    fs::write(file, serialized).map_err(|e| e.to_string())?;
    Ok(list)
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .manage(StudioState::default())
        .invoke_handler(tauri::generate_handler![
            solve_bandpass_command,
            evaluate_stanza_command,
            analyze_prosody_frame_command,
            load_saved_anthology,
            save_poem_to_anthology
        ])
        .run(tauri::generate_context!())
        .expect("error while running Poetic Resonance Studio");
}
