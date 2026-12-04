//! Zoe Swellmark Universal Autonomy Kernel - Rust CLI & Log Validator
//!
//! Links against `kernel_core` (#![no_std]).
//! Strictly non-clinical computational research framing:
//!   advisory_only = true, clinical_action_authorized = false,
//!   cure_claim = false, wet_lab_validation_required = true,
//!   sentience_claimed = false, zoe_clone_claimed = false,
//!   l5_agi_qualified = false

use kernel_core::*;
use std::env;
use std::fmt::Write as _;
use std::fs::File;
use std::io::Read;
use std::process;

#[derive(Debug, Clone, PartialEq)]
pub struct LogRecord {
    pub pat: String,
    pub ses: String,
    pub record_type: String,
    pub n: u64,
    pub m: f64,
    pub g: f64,
    pub vg: f64,
    pub k: f64,
}

fn is_id_byte(b: u8) -> bool {
    b.is_ascii_alphanumeric() || b == b'_' || b == b'.' || b == b'-'
}

pub fn validate_log_id(id: &str) -> Result<(), String> {
    let bytes = id.as_bytes();
    if bytes.is_empty() || bytes.len() > 64 {
        return Err("log id length must be 1..64".to_string());
    }
    if id == "." || id == ".." {
        return Err("log id must not be '.' or '..'".to_string());
    }
    if !bytes.iter().all(|&b| is_id_byte(b)) {
        return Err("log id contains invalid characters".to_string());
    }
    if bytes.len() >= 3 && bytes[0..3].eq_ignore_ascii_case(b"mrn") {
        return Err("PII firewall: mrn prefix forbidden".to_string());
    }
    if bytes.len() >= 11 {
        for w in bytes.windows(11) {
            if w[0..3].iter().all(|b| b.is_ascii_digit())
                && w[3] == b'-'
                && w[4..6].iter().all(|b| b.is_ascii_digit())
                && w[6] == b'-'
                && w[7..11].iter().all(|b| b.is_ascii_digit())
            {
                return Err("PII firewall: SSN-like pattern forbidden".to_string());
            }
        }
    }
    Ok(())
}

pub fn parse_decimal_double(token: &str) -> Result<f64, String> {
    let bytes = token.as_bytes();
    if bytes.is_empty() {
        return Err("empty float token".to_string());
    }
    let mut i = 0usize;
    if bytes[i] == b'+' || bytes[i] == b'-' {
        i += 1;
    }
    let mut saw_int = false;
    while i < bytes.len() && bytes[i].is_ascii_digit() {
        saw_int = true;
        i += 1;
    }
    let mut saw_frac = false;
    if i < bytes.len() && bytes[i] == b'.' {
        i += 1;
        while i < bytes.len() && bytes[i].is_ascii_digit() {
            saw_frac = true;
            i += 1;
        }
        if !saw_frac {
            return Err("trailing dot in float token".to_string());
        }
    }
    if i != bytes.len() || (!saw_int && !saw_frac) {
        return Err("invalid decimal float syntax".to_string());
    }

    let val: f64 = token
        .parse()
        .map_err(|_| "failed to parse float".to_string())?;
    if !val.is_finite() || val < 0.0 || val > 1.0 {
        return Err("float out of [0.0, 1.0] range".to_string());
    }
    Ok(if val == 0.0 { 0.0 } else { val })
}

fn parse_log_uint(s: &str) -> Result<u64, String> {
    let bytes = s.as_bytes();
    if bytes.is_empty() {
        return Err("empty uint".to_string());
    }
    if bytes.len() == 1 {
        if !bytes[0].is_ascii_digit() {
            return Err("invalid uint".to_string());
        }
        return Ok((bytes[0] - b'0') as u64);
    }
    if bytes[0] < b'1' || bytes[0] > b'9' || !bytes.iter().all(|b| b.is_ascii_digit()) {
        return Err("invalid uint format".to_string());
    }
    let n: u64 = s.parse().map_err(|_| "uint overflow".to_string())?;
    if n > P8_MAX_N as u64 {
        return Err("N exceeds P8_MAX_N".to_string());
    }
    Ok(n)
}

fn parse_log_frac(s: &str) -> Result<f64, String> {
    let bytes = s.as_bytes();
    if bytes.is_empty() {
        return Err("empty frac".to_string());
    }
    if bytes[0] == b'0' {
        if bytes.len() > 1 {
            if bytes[1] != b'.' || bytes.len() < 3 || bytes.len() > 8 {
                return Err("invalid frac format".to_string());
            }
            if !bytes[2..].iter().all(|b| b.is_ascii_digit()) {
                return Err("invalid frac digits".to_string());
            }
        }
    } else if bytes[0] == b'1' {
        if bytes.len() > 1 {
            if bytes[1] != b'.' || bytes.len() < 3 || bytes.len() > 8 {
                return Err("invalid frac format".to_string());
            }
            if !bytes[2..].iter().all(|&b| b == b'0') {
                return Err("frac exceeds 1.0".to_string());
            }
        }
    } else {
        return Err("frac must start with 0 or 1".to_string());
    }
    parse_decimal_double(s)
}

pub fn parse_log_line(line: &str) -> Result<LogRecord, String> {
    if line.is_empty() {
        return Err("empty log line".to_string());
    }
    if !line.bytes().all(|b| b > 0x20 && b < 0x7F) {
        return Err("whitespace, control, or non-ASCII characters forbidden".to_string());
    }

    let fields: Vec<&str> = line.split(';').collect();
    if fields.len() != 8 {
        return Err("expected exactly 8 semicolon-delimited fields".to_string());
    }

    const KEYS: [&str; 8] = ["PAT", "SES", "TYPE", "N", "M", "G", "VG", "K"];
    let mut vals: [&str; 8] = [""; 8];

    for (idx, field) in fields.iter().enumerate() {
        let eq = field
            .find('=')
            .ok_or_else(|| "missing '=' in field".to_string())?;
        let key = &field[..eq];
        let val = &field[eq + 1..];
        if key != KEYS[idx] {
            return Err(format!("expected key {} got {}", KEYS[idx], key));
        }
        vals[idx] = val;
    }

    validate_log_id(vals[0])?;
    validate_log_id(vals[1])?;
    validate_log_id(vals[2])?;
    let n = parse_log_uint(vals[3])?;
    let m = parse_log_frac(vals[4])?;
    let g = parse_log_frac(vals[5])?;
    let vg = parse_log_frac(vals[6])?;
    let k = parse_log_frac(vals[7])?;

    if n == 0 && (m != 0.0 || g != 0.0 || vg != 0.0 || k != 0.0) {
        return Err("when N=0, M/G/VG/K must all equal 0.0".to_string());
    }

    Ok(LogRecord {
        pat: vals[0].to_string(),
        ses: vals[1].to_string(),
        record_type: vals[2].to_string(),
        n,
        m,
        g,
        vg,
        k,
    })
}

fn format_2dp(val: f64) -> Result<String, String> {
    let pct = round_2dp_pct(val).map_err(|e| e.to_string())?;
    Ok(format!("{}.{:02}", pct / 100, pct % 100))
}

pub fn format_log_line(pat: &str, ses: &str, record_type: &str, res: &P8Result) -> Result<String, String> {
    validate_log_id(pat)?;
    validate_log_id(ses)?;
    validate_log_id(record_type)?;
    if res.n > P8_MAX_N as u64 || res.n_thresholds < 3 {
        return Err("invalid P8Result for .LOG formatting".to_string());
    }
    let m = format_2dp(res.mean_p)?;
    let g = format_2dp(res.fractions[1])?;
    let vg = format_2dp(res.fractions[2])?;
    let k = format_2dp(res.k_uniform)?;
    Ok(format!(
        "PAT={};SES={};TYPE={};N={};M={};G={};VG={};K={}",
        pat, ses, record_type, res.n, m, g, vg, k
    ))
}

fn eval_p8_file(path: &str) -> Result<P8Result, String> {
    let mut f = File::open(path).map_err(|e| format!("failed to open {}: {}", path, e))?;
    let mut stream = P8Stream::new(&DEFAULT_THRESHOLDS).map_err(|e| e.to_string())?;
    let mut buf = [0u8; 4096];
    loop {
        let nr = f.read(&mut buf).map_err(|e| format!("read error: {}", e))?;
        if nr == 0 {
            break;
        }
        stream.update(&buf[..nr]).map_err(|e| e.to_string())?;
    }
    stream.finish().map_err(|e| e.to_string())
}

fn parse_csv_doubles(csv: &str, allow_empty: bool) -> Result<Vec<f64>, String> {
    if csv.is_empty() {
        if allow_empty {
            return Ok(Vec::new());
        }
        return Err("taus_csv must not be empty".to_string());
    }
    let mut out = Vec::new();
    for tok in csv.split(',') {
        if tok.is_empty() {
            return Err("empty token in CSV".to_string());
        }
        out.push(parse_decimal_double(tok)?);
    }
    Ok(out)
}

fn p8_to_json(res: &P8Result) -> String {
    let mut s = String::new();
    let _ = write!(
        s,
        "{{\"format\":\"P8\",\"header_type\":\"{}\",\"n\":{},\"sum_p\":{},\"mean_p\":{},\"thresholds\":[",
        res.header_type.as_str(),
        res.n,
        res.sum_p,
        res.mean_p
    );
    for i in 0..res.n_thresholds {
        if i > 0 {
            s.push(',');
        }
        let _ = write!(s, "{}", res.thresholds[i]);
    }
    s.push_str("],\"counts\":[");
    for i in 0..res.n_thresholds {
        if i > 0 {
            s.push(',');
        }
        let _ = write!(s, "{}", res.counts[i]);
    }
    s.push_str("],\"fractions\":[");
    for i in 0..res.n_thresholds {
        if i > 0 {
            s.push(',');
        }
        let _ = write!(s, "{}", res.fractions[i]);
    }
    s.push_str("],\"grid_11_counts\":[");
    for i in 0..GRID_11_N {
        if i > 0 {
            s.push(',');
        }
        let _ = write!(s, "{}", res.grid_11_counts[i]);
    }
    let _ = write!(
        s,
        "],\"K_uniform\":{},\"K_trapezoid\":{}}}",
        res.k_uniform, res.k_trapezoid
    );
    s
}

fn float_to_json(res: &FloatResult) -> String {
    let mut s = String::new();
    let _ = write!(
        s,
        "{{\"format\":\"FLOAT\",\"n\":{},\"mean_p\":{},\"taus\":[",
        res.n, res.mean_p
    );
    for i in 0..res.n_taus {
        if i > 0 {
            s.push(',');
        }
        let _ = write!(s, "{}", res.taus[i]);
    }
    s.push_str("],\"A_counts\":[");
    for i in 0..res.n_taus {
        if i > 0 {
            s.push(',');
        }
        let _ = write!(s, "{}", res.a_counts[i]);
    }
    s.push_str("],\"A_fractions\":[");
    for i in 0..res.n_taus {
        if i > 0 {
            s.push(',');
        }
        let _ = write!(s, "{}", res.a_fractions[i]);
    }
    s.push_str("],\"grid_21_counts\":[");
    for i in 0..GRID_21_N {
        if i > 0 {
            s.push(',');
        }
        let _ = write!(s, "{}", res.grid_21_counts[i]);
    }
    let _ = write!(
        s,
        "],\"K_uniform\":{},\"K_trapezoid\":{}}}",
        res.k_uniform, res.k_trapezoid
    );
    s
}

fn run_canonical_check() -> Result<String, String> {
    const CANON_P: [f64; 10] = [0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75];
    const CANON_P8: [u8; 12] = [10, 0, 51, 102, 128, 166, 179, 204, 230, 26, 153, 191];
    const EXP_G21: [u64; 21] = [10, 10, 9, 9, 8, 8, 8, 8, 7, 7, 6, 6, 5, 4, 3, 2, 1, 1, 0, 0, 0];
    const EXP_G11: [u64; 11] = [10, 9, 8, 8, 7, 6, 5, 3, 1, 0, 0];

    let fres = autonomy_kernel(&CANON_P, &DEFAULT_TAUS).map_err(|e| e.to_string())?;
    for (i, &p) in CANON_P.iter().enumerate() {
        let q = quantize_u8(p).map_err(|e| e.to_string())?;
        if q != CANON_P8[2 + i] {
            return Err("quantize_u8 canonical mismatch".to_string());
        }
    }
    let pres = eval_p8(&CANON_P8, &DEFAULT_THRESHOLDS).map_err(|e| e.to_string())?;

    if fres.n != 10
        || (fres.mean_p - 0.56).abs() > 1e-12
        || fres.a_counts[0..3] != [6, 3, 1]
        || fres.grid_21_counts != EXP_G21
        || fres.k_uniform != 112.0 / 210.0
        || fres.k_trapezoid != 0.535
    {
        return Err("float canonical expectation mismatch".to_string());
    }

    if pres.n != 10
        || pres.sum_p != 1430
        || pres.mean_p != 1430.0 / 2550.0
        || pres.counts[0..3] != [6, 3, 1]
        || pres.grid_11_counts != EXP_G11
        || pres.k_uniform != 57.0 / 110.0
        || pres.k_trapezoid != 0.52
    {
        return Err("p8 canonical expectation mismatch".to_string());
    }

    Ok(format!(
        "{{\"float_result\":{},\"p8_result\":{},\"ok\":true}}",
        float_to_json(&fres),
        p8_to_json(&pres)
    ))
}

fn run_cli() -> Result<(), String> {
    let args: Vec<String> = env::args().collect();
    if args.len() < 2 {
        return Err("Usage: rust_cli <eval-p8|eval-float|parse-log|to-log|canonical-check> ...".to_string());
    }

    match args[1].as_str() {
        "eval-p8" => {
            if args.len() != 3 {
                return Err("Usage: rust_cli eval-p8 <path>".to_string());
            }
            let res = eval_p8_file(&args[2])?;
            println!("{}", p8_to_json(&res));
            Ok(())
        }
        "eval-float" => {
            if args.len() < 3 || args.len() > 4 {
                return Err("Usage: rust_cli eval-float <p_csv> [taus_csv]".to_string());
            }
            let p_vals = parse_csv_doubles(&args[2], true)?;
            let taus = if args.len() == 4 {
                parse_csv_doubles(&args[3], false)?
            } else {
                DEFAULT_TAUS.to_vec()
            };
            let res = autonomy_kernel(&p_vals, &taus).map_err(|e| e.to_string())?;
            println!("{}", float_to_json(&res));
            Ok(())
        }
        "parse-log" => {
            if args.len() != 3 {
                return Err("Usage: rust_cli parse-log <line>".to_string());
            }
            let rec = parse_log_line(&args[2])?;
            println!(
                "{{\"PAT\":\"{}\",\"SES\":\"{}\",\"TYPE\":\"{}\",\"N\":{},\"M\":{},\"G\":{},\"VG\":{},\"K\":{}}}",
                rec.pat, rec.ses, rec.record_type, rec.n, rec.m, rec.g, rec.vg, rec.k
            );
            Ok(())
        }
        "to-log" => {
            if args.len() != 6 {
                return Err("Usage: rust_cli to-log <pat> <ses> <type> <path.p8>".to_string());
            }
            validate_log_id(&args[2])?;
            validate_log_id(&args[3])?;
            validate_log_id(&args[4])?;
            let res = eval_p8_file(&args[5])?;
            let line = format_log_line(&args[2], &args[3], &args[4], &res)?;
            println!("{}", line);
            Ok(())
        }
        "canonical-check" => {
            if args.len() != 2 {
                return Err("Usage: rust_cli canonical-check".to_string());
            }
            let out = run_canonical_check()?;
            println!("{}", out);
            Ok(())
        }
        other => Err(format!("Unknown subcommand: {}", other)),
    }
}

fn main() {
    if let Err(err) = run_cli() {
        eprintln!("Error: {}", err);
        process::exit(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_canonical_check() {
        let out = run_canonical_check().expect("canonical check should succeed");
        assert!(out.contains("\"ok\":true"));
    }

    #[test]
    fn test_p8_empty_and_boundaries() {
        let empty = [0u8, 0u8];
        let res0 = eval_p8(&empty, &DEFAULT_THRESHOLDS).unwrap();
        assert_eq!(res0.n, 0);
        assert_eq!(res0.sum_p, 0);
        assert_eq!(res0.mean_p, 0.0);
        assert_eq!(res0.k_uniform, 0.0);

        let bbytes = [9u8, 0u8, 127, 128, 129, 178, 179, 180, 216, 217, 218];
        let resb = eval_p8(&bbytes, &DEFAULT_THRESHOLDS).unwrap();
        assert_eq!(resb.counts[0..3], [7, 4, 1]);
    }

    #[test]
    fn test_p8af_and_collision_14416() {
        // N = 14416 starting with "AF" (65, 70) MUST decode as P8AF when encoded with P8AF header
        let mut p8af = vec![
            0x50, 0x38, 0x41, 0x46, // P8AF
            1, 0,                   // version = 1
            0, 0,                   // flags = 0
            0x50, 0x38, 0, 0,       // N = 14416
            0, 0, 0, 0,             // reserved = 0
        ];
        p8af.resize(16 + 14416, 200u8);
        p8af[16] = 65;
        p8af[17] = 70;
        let res = eval_p8(&p8af, &DEFAULT_THRESHOLDS).unwrap();
        assert_eq!(res.header_type, HeaderType::P8af);
        assert_eq!(res.n, 14416);

        // Truncated P8AF (lengths 4..15) must fail
        assert!(eval_p8(&p8af[..10], &DEFAULT_THRESHOLDS).is_err());
    }

    #[test]
    fn test_float_strict_and_invalid() {
        assert!(parse_decimal_double("0.5").is_ok());
        assert!(parse_decimal_double(".5").is_ok());
        assert!(parse_decimal_double("0x1.0p-1").is_err());
        assert!(parse_decimal_double("0.5_0").is_err());
        assert!(parse_decimal_double("NaN").is_err());
        assert!(parse_decimal_double("Inf").is_err());
        assert!(parse_decimal_double("1.").is_err());
        assert!(parse_decimal_double("1.01").is_err());
        assert!(parse_decimal_double("-0.1").is_err());
        assert!(autonomy_kernel(&[0.5, 0.7, 0.85], &DEFAULT_TAUS).unwrap().a_counts[0..3] == [2, 1, 0]);
        assert!(autonomy_kernel(&[f64::NAN], &DEFAULT_TAUS).is_err());
        assert!(autonomy_kernel(&[], &DEFAULT_TAUS).unwrap().n == 0);

        let neg0 = autonomy_kernel(&[-0.0, 0.0], &[-0.0]).unwrap();
        assert_eq!(neg0.mean_p.to_bits(), 0.0_f64.to_bits());
        assert_eq!(neg0.taus[0].to_bits(), 0.0_f64.to_bits());
        assert_eq!(parse_decimal_double("-0.0").unwrap().to_bits(), 0.0_f64.to_bits());
    }

    #[test]
    fn test_log_validator_and_pii_firewall() {
        let valid = "PAT=subj07;SES=week3_day2;TYPE=knee_gait;N=184;M=0.68;G=0.64;VG=0.21;K=0.61";
        let rec = parse_log_line(valid).unwrap();
        assert_eq!(rec.pat, "subj07");
        assert_eq!(rec.n, 184);

        let zero_ok = "PAT=subj07;SES=s0;TYPE=t0;N=0;M=0.00;G=0.0;VG=0;K=0.000000";
        assert!(parse_log_line(zero_ok).is_ok());

        let zero_bad = "PAT=subj07;SES=s0;TYPE=t0;N=0;M=0.01;G=0.0;VG=0;K=0.0";
        assert!(parse_log_line(zero_bad).is_err());

        // PII and malformed checks
        assert!(parse_log_line("MRN=123;SES=s0;TYPE=t0;N=1;M=0.5;G=0.5;VG=0.5;K=0.5").is_err());
        assert!(parse_log_line("PAT=mrn01;SES=s0;TYPE=t0;N=1;M=0.5;G=0.5;VG=0.5;K=0.5").is_err());
        assert!(parse_log_line("PAT=123-45-6789;SES=s0;TYPE=t0;N=1;M=0.5;G=0.5;VG=0.5;K=0.5").is_err());
        assert!(parse_log_line("PAT=.;SES=s0;TYPE=t0;N=1;M=0.5;G=0.5;VG=0.5;K=0.5").is_err());
        assert!(parse_log_line("PAT=..;SES=s0;TYPE=t0;N=1;M=0.5;G=0.5;VG=0.5;K=0.5").is_err());
        assert!(parse_log_line("PAT=a;SES=s0;TYPE=t0;N=1;M=0.5;G=0.5;VG=0.5;K=0.5;").is_err());
        assert!(parse_log_line(" PAT=a;SES=s0;TYPE=t0;N=1;M=0.5;G=0.5;VG=0.5;K=0.5").is_err());
    }
}
