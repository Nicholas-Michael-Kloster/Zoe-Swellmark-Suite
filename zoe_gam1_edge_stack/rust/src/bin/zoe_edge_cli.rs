//! Zoe Swellmark GAM-1 Edge Stack CLI (`zoe_edge_cli`).
//!
//! Standardized Cross-Language CLI Contract (SPEC.md Section 11).
//! Non-clinical computational research tool (`advisory_only=1`, `clinical_action_authorized=0`).

use std::collections::HashMap;
use std::env;
use std::io::{self, BufRead, BufWriter, Write};
use std::path::Path;
use std::process;

use zoe_edge::{
    evaluate_rules, format_g15, p_to_pbin_file, pbin_to_p_file, read_pbin_file, score_ankle_gait,
    score_arm_reach, score_coupled_adl, score_knee_gait, score_wheelchair, summarize_slice,
    swellmark_phi, swellmark_phi_prime, write_pbin_file, AnkleGaitEpisode, ArmReachEpisode,
    ConstitutionalFlags, CoupledAdlEpisode, KneeGaitEpisode, PBinData, PType, RehabPhase,
    SafetyRingBuffer, SessionSummary, SliceItem, WheelchairEpisode,
};

fn fail(msg: &str) -> ! {
    eprintln!("error: {}", msg);
    process::exit(1);
}

fn parse_kv_tokens<'a>(tokens: &'a [&'a str]) -> Result<HashMap<&'a str, &'a str>, String> {
    let mut map = HashMap::new();
    for &tok in tokens {
        let (k, v) = tok
            .split_once('=')
            .ok_or_else(|| format!("expected key=value token, got '{}'", tok))?;
        map.insert(k, v);
    }
    Ok(map)
}

fn get_req<'a>(map: &HashMap<&str, &'a str>, key: &str) -> Result<&'a str, String> {
    map.get(key)
        .copied()
        .ok_or_else(|| format!("missing required key '{}'", key))
}

fn parse_f64(map: &HashMap<&str, &str>, key: &str) -> Result<f64, String> {
    let s = get_req(map, key)?;
    s.parse::<f64>()
        .map_err(|_| format!("invalid float for '{}': '{}'", key, s))
}

fn parse_i32(map: &HashMap<&str, &str>, key: &str) -> Result<i32, String> {
    let s = get_req(map, key)?;
    s.parse::<i32>()
        .map_err(|_| format!("invalid i32 for '{}': '{}'", key, s))
}

fn parse_u32(map: &HashMap<&str, &str>, key: &str) -> Result<u32, String> {
    let s = get_req(map, key)?;
    s.parse::<u32>()
        .map_err(|_| format!("invalid u32 for '{}': '{}'", key, s))
}

fn parse_bool01(map: &HashMap<&str, &str>, key: &str) -> Result<bool, String> {
    let s = get_req(map, key)?;
    match s {
        "0" | "false" => Ok(false),
        "1" | "true" => Ok(true),
        _ => Err(format!("invalid boolean for '{}': '{}'", key, s)),
    }
}

fn parse_phase_lenient(s: &str) -> Result<RehabPhase, String> {
    if let Some(ph) = RehabPhase::from_str_name(s) {
        return Ok(ph);
    }
    let num: i64 = s
        .parse()
        .map_err(|_| format!("invalid phase '{}'", s))?;
    if num < 0 || num > 3 {
        Ok(RehabPhase::Early)
    } else {
        Ok(RehabPhase::from_u8_lenient(num as u8))
    }
}

fn parse_phase_strict(s: &str) -> Result<RehabPhase, String> {
    if let Some(ph) = RehabPhase::from_str_name(s) {
        return Ok(ph);
    }
    let num: u8 = s
        .parse()
        .map_err(|_| format!("invalid phase '{}'", s))?;
    RehabPhase::from_u8_strict(num).ok_or_else(|| format!("out-of-range phase '{}'", s))
}

fn parse_ptype(s: &str) -> Result<PType, String> {
    if let Some(pt) = PType::from_str_name(s) {
        return Ok(pt);
    }
    let num: u8 = s
        .parse()
        .map_err(|_| format!("invalid p_type '{}'", s))?;
    PType::from_u8(num).ok_or_else(|| format!("out-of-range p_type '{}'", s))
}

fn b01(v: bool) -> u8 {
    if v { 1 } else { 0 }
}

fn cli_status(valid: bool) -> &'static str {
    if valid { "ok" } else { "data_incomplete" }
}

fn eval_line(line: &str) -> Result<String, String> {
    let parts: Vec<&str> = line.split_whitespace().collect();
    if parts.is_empty() {
        return Ok(String::new());
    }
    let cmd = parts[0];
    let kv = parse_kv_tokens(&parts[1..])?;

    match cmd {
        "score_knee" => {
            let ep = KneeGaitEpisode {
                stance_stability: parse_f64(&kv, "stance")?,
                swing_flexion_score: parse_f64(&kv, "flex")?,
                user_torque_share: parse_f64(&kv, "share")?,
                m_star: parse_f64(&kv, "m_star")?,
                symmetry: parse_f64(&kv, "sym")?,
                comfort: parse_f64(&kv, "comfort")?,
                max_assist_torque: parse_f64(&kv, "torque")?,
                pain: parse_f64(&kv, "pain")?,
                stumble_event: parse_bool01(&kv, "stumble")?,
                overload_event: parse_bool01(&kv, "overload")?,
                valid_sensors: parse_bool01(&kv, "valid")?,
                rehab_phase: parse_phase_lenient(get_req(&kv, "phase")?)?,
            };
            let r = score_knee_gait(&ep);
            Ok(format!(
                "valid={} p={} linear_p={} gate={} instability={} status={}",
                b01(r.valid),
                format_g15(r.p),
                format_g15(r.linear_p),
                format_g15(r.gate),
                b01(r.instability_event),
                cli_status(r.valid)
            ))
        }
        "score_ankle" => {
            let ep = AnkleGaitEpisode {
                toe_clearance_score: parse_f64(&kv, "clear")?,
                pushoff_timing_score: parse_f64(&kv, "push")?,
                user_torque_share: parse_f64(&kv, "share")?,
                m_star: parse_f64(&kv, "m_star")?,
                joint_load_norm: parse_f64(&kv, "load")?,
                comfort: parse_f64(&kv, "comfort")?,
                pain: parse_f64(&kv, "pain")?,
                drop_foot_catch: parse_bool01(&kv, "dropfoot")?,
                overload_event: parse_bool01(&kv, "overload")?,
                valid_sensors: parse_bool01(&kv, "valid")?,
                rehab_phase: parse_phase_lenient(get_req(&kv, "phase")?)?,
            };
            let r = score_ankle_gait(&ep);
            Ok(format!(
                "valid={} p={} linear_p={} gate={} instability={} status={}",
                b01(r.valid),
                format_g15(r.p),
                format_g15(r.linear_p),
                format_g15(r.gate),
                b01(r.instability_event),
                cli_status(r.valid)
            ))
        }
        "score_arm" => {
            let ep = ArmReachEpisode {
                task_success: parse_bool01(&kv, "succ")?,
                endpoint_error_cm: parse_f64(&kv, "err")?,
                smoothness: parse_f64(&kv, "smooth")?,
                user_force_share: parse_f64(&kv, "share")?,
                m_star: parse_f64(&kv, "m_star")?,
                compensation: parse_f64(&kv, "comp")?,
                max_assist_torque: parse_f64(&kv, "torque")?,
                comfort: parse_f64(&kv, "comfort")?,
                pain: parse_f64(&kv, "pain")?,
                safety_gate_enabled: parse_bool01(&kv, "gate_en")?,
                abort_event: parse_bool01(&kv, "abort")?,
                valid_sensors: parse_bool01(&kv, "valid")?,
                rehab_phase: parse_phase_lenient(get_req(&kv, "phase")?)?,
            };
            let r = score_arm_reach(&ep);
            Ok(format!(
                "valid={} p={} linear_p={} gate={} instability={} status={}",
                b01(r.valid),
                format_g15(r.p),
                format_g15(r.linear_p),
                format_g15(r.gate),
                b01(r.instability_event),
                cli_status(r.valid)
            ))
        }
        "score_wc" => {
            let ep = WheelchairEpisode {
                distance_m: parse_f64(&kv, "dist")?,
                duration_s: parse_f64(&kv, "dur")?,
                n_stops: parse_i32(&kv, "stops")?,
                n_jerky_events: parse_i32(&kv, "jerks")?,
                collisions: parse_i32(&kv, "coll")?,
                near_collisions: parse_i32(&kv, "near")?,
                therapist_interventions: parse_i32(&kv, "interv")?,
                avoidance_triggers: parse_i32(&kv, "avoid")?,
                task_success: parse_bool01(&kv, "succ")?,
                path_deviation_m: parse_f64(&kv, "path")?,
                comfort: parse_f64(&kv, "comfort")?,
                anxiety: parse_f64(&kv, "anx")?,
                fatigue: parse_f64(&kv, "fat")?,
                valid_sensors: parse_bool01(&kv, "valid")?,
                rehab_phase: parse_phase_lenient(get_req(&kv, "phase")?)?,
            };
            let r = score_wheelchair(&ep);
            Ok(format!(
                "valid={} p={} linear_p={} safety_score={} gate={} instability={} status={}",
                b01(r.valid),
                format_g15(r.p),
                format_g15(r.linear_p),
                format_g15(r.safety_score),
                format_g15(r.gate),
                b01(r.instability_event),
                cli_status(r.valid)
            ))
        }
        "score_coupled" => {
            let ep = CoupledAdlEpisode {
                p_knee: parse_f64(&kv, "pk")?,
                valid_knee: parse_bool01(&kv, "vk")?,
                p_ankle: parse_f64(&kv, "pa")?,
                valid_ankle: parse_bool01(&kv, "va")?,
                p_arm: parse_f64(&kv, "parm")?,
                valid_arm: parse_bool01(&kv, "varm")?,
                lambda: parse_f64(&kv, "lam")?,
                valid_sensors: parse_bool01(&kv, "valid")?,
            };
            let r = score_coupled_adl(&ep);
            Ok(format!(
                "valid={} p={} weakest={} instability={} status={}",
                b01(r.valid),
                format_g15(r.p),
                r.weakest_limb,
                b01(r.instability_event),
                cli_status(r.valid)
            ))
        }
        "kernel" => {
            let phase = parse_phase_lenient(get_req(&kv, "phase")?)?;
            let uniform = parse_bool01(&kv, "uniform")?;
            let tau = parse_f64(&kv, "tau")?;
            let phi = swellmark_phi(phase, uniform, tau);
            let phi_prime = swellmark_phi_prime(phase, uniform, tau);
            Ok(format!(
                "phi={} phi_prime={}",
                format_g15(phi),
                format_g15(phi_prime)
            ))
        }
        "summarize" => {
            let phase = parse_phase_lenient(get_req(&kv, "phase")?)?;
            let uniform = parse_bool01(&kv, "uniform")?;
            let items_str = kv.get("items").copied().unwrap_or("none");
            let mut items = Vec::new();
            if !items_str.is_empty() && items_str != "none" {
                for entry in items_str.split(',') {
                    let (p_str, v_str) = entry
                        .split_once(':')
                        .ok_or_else(|| format!("invalid summarize item '{}'", entry))?;
                    let valid_flag = match v_str {
                        "1" | "true" => true,
                        "0" | "false" => false,
                        _ => return Err(format!("invalid valid flag '{}'", v_str)),
                    };
                    let p_val = p_str.parse::<f64>().unwrap_or(f64::NAN);
                    items.push(SliceItem {
                        p: p_val,
                        valid: valid_flag,
                    });
                }
            }
            let s = summarize_slice(&items, phase, uniform);
            Ok(format!(
                "n_total={} n_valid={} incomplete={} valid_coverage={} mean_p={} k_phi={} a50={} a70={} a85={} data_incomplete={}",
                s.n_total,
                s.n_valid,
                s.incomplete_count,
                format_g15(s.valid_coverage),
                format_g15(s.mean_p),
                format_g15(s.k_phi),
                format_g15(s.a50),
                format_g15(s.a70),
                format_g15(s.a85),
                b01(s.data_incomplete)
            ))
        }
        "ring_run" => {
            let modality = parse_ptype(get_req(&kv, "modality")?)?;
            let items_str = kv.get("items").copied().unwrap_or("none");
            let mut rb = SafetyRingBuffer::new(modality);
            if !items_str.is_empty() && items_str != "none" {
                for entry in items_str.split(',') {
                    let mut cols = entry.split(':');
                    let p_str = cols
                        .next()
                        .ok_or_else(|| format!("invalid ring_run item '{}'", entry))?;
                    let inst_str = cols
                        .next()
                        .ok_or_else(|| format!("invalid ring_run item '{}'", entry))?;
                    let valid_str = cols
                        .next()
                        .ok_or_else(|| format!("invalid ring_run item '{}'", entry))?;
                    if cols.next().is_some() {
                        return Err(format!("extra fields in ring_run item '{}'", entry));
                    }
                    let inst = match inst_str {
                        "1" | "true" => true,
                        "0" | "false" => false,
                        _ => return Err(format!("invalid inst flag '{}'", inst_str)),
                    };
                    let valid = match valid_str {
                        "1" | "true" => true,
                        "0" | "false" => false,
                        _ => return Err(format!("invalid valid flag '{}'", valid_str)),
                    };
                    let p_val = p_str.parse::<f64>().unwrap_or(f64::NAN);
                    rb.push(p_val, inst, valid);
                }
            }
            let st = rb.evaluate();
            Ok(format!(
                "n_valid={} incomplete={} warmed_up={} a50={} a70={} a85={} inst10={} safety={} quality={} progression={} advisory_only={} clinical_action_authorized={}",
                st.n_valid,
                st.incomplete_count,
                b01(st.warmed_up),
                format_g15(st.a50_w),
                format_g15(st.a70_w),
                format_g15(st.a85_w),
                st.instability_last_10,
                st.safety as u8,
                st.quality as u8,
                st.progression as u8,
                b01(st.constitution.advisory_only),
                b01(st.constitution.clinical_action_authorized)
            ))
        }
        "rules" => {
            let modality = parse_ptype(get_req(&kv, "modality")?)?;
            let days_no_instab = parse_u32(&kv, "days_no_instab")?;
            let sessions_str = kv.get("sessions").copied().unwrap_or("none");
            let mut sessions = Vec::new();
            if !sessions_str.is_empty() && sessions_str != "none" {
                for entry in sessions_str.split(';') {
                    if entry.is_empty() {
                        continue;
                    }
                    let cols: Vec<&str> = entry.split(':').collect();
                    if cols.len() != 8 {
                        return Err(format!(
                            "expected 8 fields in session '{}', got {}",
                            entry,
                            cols.len()
                        ));
                    }
                    let phase = parse_phase_lenient(cols[0])?;
                    let n_valid: u32 = cols[1]
                        .parse()
                        .map_err(|_| format!("invalid n_valid '{}'", cols[1]))?;
                    let a50: f64 = cols[2]
                        .parse()
                        .map_err(|_| format!("invalid a50 '{}'", cols[2]))?;
                    let a70: f64 = cols[3]
                        .parse()
                        .map_err(|_| format!("invalid a70 '{}'", cols[3]))?;
                    let a85: f64 = cols[4]
                        .parse()
                        .map_err(|_| format!("invalid a85 '{}'", cols[4]))?;
                    let mean_pain: f64 = cols[5]
                        .parse()
                        .map_err(|_| format!("invalid pain '{}'", cols[5]))?;
                    let aborts: u32 = cols[6]
                        .parse()
                        .map_err(|_| format!("invalid aborts '{}'", cols[6]))?;
                    let instability_count: u32 = cols[7]
                        .parse()
                        .map_err(|_| format!("invalid instab '{}'", cols[7]))?;

                    sessions.push(SessionSummary {
                        p_type: modality,
                        rehab_phase: phase,
                        n_valid,
                        n_total: n_valid,
                        incomplete_count: 0,
                        a50,
                        a70,
                        a85,
                        k_phi: a70,
                        mean_pain,
                        aborts,
                        instability_count,
                    });
                }
            }
            let r = evaluate_rules(modality, &sessions, days_no_instab);
            Ok(format!(
                "S1={} S2={} Q1={} Q2={} P1={} P2={} P3={} gate_passed={} advisory_only={} clinical_action_authorized={}",
                b01(r.s1),
                b01(r.s2),
                b01(r.q1),
                b01(r.q2),
                b01(r.p1),
                b01(r.p2),
                b01(r.p3),
                b01(r.conjunctive_gate_passed),
                b01(r.constitution.advisory_only),
                b01(r.constitution.clinical_action_authorized)
            ))
        }
        _ => Err(format!("unknown eval command '{}'", cmd)),
    }
}

fn cmd_eval() {
    let stdin = io::stdin();
    let stdout = io::stdout();
    let mut out = BufWriter::new(stdout.lock());

    for line_res in stdin.lock().lines() {
        let line = match line_res {
            Ok(l) => l,
            Err(e) => fail(&format!("stdin read error: {}", e)),
        };
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        match eval_line(trimmed) {
            Ok(resp) => {
                if !resp.is_empty() {
                    if let Err(e) = writeln!(out, "{}", resp) {
                        fail(&format!("stdout write error: {}", e));
                    }
                }
            }
            Err(e) => fail(&e),
        }
    }
    if let Err(e) = out.flush() {
        fail(&format!("stdout flush error: {}", e));
    }
}

fn validate_cli_id(s: &str, name: &str) {
    let bytes = s.as_bytes();
    if bytes.len() > 32 {
        fail(&format!("{} length {} exceeds 32", name, bytes.len()));
    }
    for &b in bytes {
        if !(0x21..=0x7E).contains(&b) {
            fail(&format!(
                "{} must contain printable non-whitespace ASCII (0x21..0x7E), got 0x{:02X}",
                name, b
            ));
        }
    }
}

fn cmd_write_pbin(args: &[String]) {
    if args.len() != 6 {
        fail("usage: write-pbin <path> <p_type> <phase> <patient_id> <session_id> <comma_p_values>");
    }
    let path = Path::new(&args[0]);
    let p_type = parse_ptype(&args[1]).unwrap_or_else(|e| fail(&e));
    let rehab_phase = parse_phase_strict(&args[2]).unwrap_or_else(|e| fail(&e));
    let patient_id = &args[3];
    let session_id = &args[4];
    validate_cli_id(patient_id, "patient_id");
    validate_cli_id(session_id, "session_id");

    let mut p_values = Vec::new();
    let raw_vals = args[5].trim();
    if !raw_vals.is_empty() && raw_vals != "none" {
        for tok in raw_vals.split(',') {
            let v: f32 = tok
                .trim()
                .parse()
                .unwrap_or_else(|_| fail(&format!("invalid p value '{}'", tok)));
            if !v.is_finite() || v < 0.0 || v > 1.0 {
                fail(&format!("p value {} out of [0, 1]", v));
            }
            p_values.push(v);
        }
    }

    let data = PBinData {
        p_type,
        rehab_phase,
        patient_id: patient_id.clone(),
        session_id: session_id.clone(),
        p_values,
        constitution: ConstitutionalFlags::canonical(),
    };
    if let Err(e) = write_pbin_file(path, &data) {
        fail(&e.to_string());
    }
}

fn cmd_read_pbin(args: &[String]) {
    if args.len() != 1 {
        fail("usage: read-pbin <path>");
    }
    let data = read_pbin_file(Path::new(&args[0])).unwrap_or_else(|e| fail(&e.to_string()));
    let vals: Vec<String> = data
        .p_values
        .iter()
        .map(|&v| format_g15(v as f64))
        .collect();
    println!(
        "p_type={} phase={} n={} patient_id={} session_id={} values={}",
        data.p_type as u8,
        data.rehab_phase as u8,
        data.p_values.len(),
        data.patient_id,
        data.session_id,
        vals.join(",")
    );
}

fn cmd_p_to_pbin(args: &[String]) {
    if args.len() != 2 {
        fail("usage: p-to-pbin <in.p> <out.pbin>");
    }
    if let Err(e) = p_to_pbin_file(Path::new(&args[0]), Path::new(&args[1])) {
        fail(&e.to_string());
    }
}

fn cmd_pbin_to_p(args: &[String]) {
    if args.len() != 2 {
        fail("usage: pbin-to-p <in.pbin> <out.p>");
    }
    if let Err(e) = pbin_to_p_file(Path::new(&args[0]), Path::new(&args[1])) {
        fail(&e.to_string());
    }
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 2 {
        fail("usage: zoe_edge_cli <eval|write-pbin|read-pbin|p-to-pbin|pbin-to-p> ...");
    }
    match args[1].as_str() {
        "eval" => cmd_eval(),
        "write-pbin" => cmd_write_pbin(&args[2..]),
        "read-pbin" => cmd_read_pbin(&args[2..]),
        "p-to-pbin" => cmd_p_to_pbin(&args[2..]),
        "pbin-to-p" => cmd_pbin_to_p(&args[2..]),
        other => fail(&format!("unknown subcommand '{}'", other)),
    }
}
