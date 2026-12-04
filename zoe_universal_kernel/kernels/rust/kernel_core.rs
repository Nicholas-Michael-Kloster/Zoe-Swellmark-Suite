#![no_std]
//! Zoe Swellmark Universal Autonomy Kernel - no_std Core
//!
//! Zero std, zero heap allocation.
//! Constitutional framing (non-clinical computational research only):
//!   advisory_only = true, clinical_action_authorized = false,
//!   cure_claim = false, wet_lab_validation_required = true,
//!   sentience_claimed = false, zoe_clone_claimed = false,
//!   l5_agi_qualified = false

use core::fmt;

pub const MAX_N: usize = 65536;
pub const MAX_TAUS: usize = 32;
pub const P8_MAX_N: usize = 1_048_576;
pub const GRID_11_N: usize = 11;
pub const GRID_21_N: usize = 21;

pub const DEFAULT_TAUS: [f64; 3] = [0.5, 0.7, 0.85];
pub const DEFAULT_THRESHOLDS: [u8; 3] = [128, 179, 217];
pub const GRID_11: [u8; GRID_11_N] = [0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255];

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum HeaderType {
    Compact2,
    P8af,
}

impl HeaderType {
    pub fn as_str(&self) -> &'static str {
        match self {
            HeaderType::Compact2 => "COMPACT2",
            HeaderType::P8af => "P8AF",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum KernelError {
    EmptyThresholds,
    TooManyThresholds,
    InvalidFloat,
    InvalidHeader,
    TruncatedInput,
    TrailingBytes,
    PayloadTooLarge,
    InvalidState,
}

impl fmt::Display for KernelError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            KernelError::EmptyThresholds => write!(f, "thresholds or taus must not be empty"),
            KernelError::TooManyThresholds => write!(f, "thresholds or taus exceed MAX_TAUS"),
            KernelError::InvalidFloat => write!(f, "float must be finite and in [0.0, 1.0]"),
            KernelError::InvalidHeader => write!(f, "invalid .P8 header"),
            KernelError::TruncatedInput => write!(f, "truncated .P8 input"),
            KernelError::TrailingBytes => write!(f, "trailing bytes after .P8 payload"),
            KernelError::PayloadTooLarge => write!(f, "P8 payload exceeds P8_MAX_N"),
            KernelError::InvalidState => write!(f, "invalid P8 stream state"),
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct FloatResult {
    pub n: u64,
    pub mean_p: f64,
    pub n_taus: usize,
    pub taus: [f64; MAX_TAUS],
    pub a_counts: [u64; MAX_TAUS],
    pub a_fractions: [f64; MAX_TAUS],
    pub grid_21_counts: [u64; GRID_21_N],
    pub k_uniform: f64,
    pub k_trapezoid: f64,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct P8Result {
    pub header_type: HeaderType,
    pub n: u64,
    pub sum_p: u64,
    pub mean_p: f64,
    pub n_thresholds: usize,
    pub thresholds: [u8; MAX_TAUS],
    pub counts: [u64; MAX_TAUS],
    pub fractions: [f64; MAX_TAUS],
    pub grid_11_counts: [u64; GRID_11_N],
    pub k_uniform: f64,
    pub k_trapezoid: f64,
}

#[derive(Debug, Clone, Copy)]
pub struct P8Stream {
    header_buf: [u8; 16],
    header_len: usize,
    state: i8,
    header_type: HeaderType,
    expected_n: u64,
    seen_n: u64,
    sum_p: u64,
    n_thresholds: usize,
    thresholds: [u8; MAX_TAUS],
    counts: [u64; MAX_TAUS],
    grid_11_counts: [u64; GRID_11_N],
}

pub fn quantize_u8(p: f64) -> Result<u8, KernelError> {
    if !p.is_finite() || p < 0.0 || p > 1.0 {
        return Err(KernelError::InvalidFloat);
    }
    let scaled = p * 255.0 + 0.5;
    let q = scaled as u32;
    Ok(if q > 255 { 255 } else { q as u8 })
}

pub fn round_2dp_pct(val: f64) -> Result<u8, KernelError> {
    if !val.is_finite() || val < 0.0 || val > 1.0 {
        return Err(KernelError::InvalidFloat);
    }
    let scaled = val * 100.0 + 0.5;
    let pct = scaled as u32;
    Ok(if pct > 100 { 100 } else { pct as u8 })
}

pub fn autonomy_kernel(p_values: &[f64], taus: &[f64]) -> Result<FloatResult, KernelError> {
    if taus.is_empty() {
        return Err(KernelError::EmptyThresholds);
    }
    if taus.len() > MAX_TAUS {
        return Err(KernelError::TooManyThresholds);
    }

    for &t in taus {
        if !t.is_finite() || t < 0.0 || t > 1.0 {
            return Err(KernelError::InvalidFloat);
        }
    }
    for &p in p_values {
        if !p.is_finite() || p < 0.0 || p > 1.0 {
            return Err(KernelError::InvalidFloat);
        }
    }

    let mut res = FloatResult {
        n: p_values.len() as u64,
        mean_p: 0.0,
        n_taus: taus.len(),
        taus: [0.0; MAX_TAUS],
        a_counts: [0; MAX_TAUS],
        a_fractions: [0.0; MAX_TAUS],
        grid_21_counts: [0; GRID_21_N],
        k_uniform: 0.0,
        k_trapezoid: 0.0,
    };

    let mut m = 0usize;
    while m < taus.len() {
        res.taus[m] = if taus[m] == 0.0 { 0.0 } else { taus[m] };
        m += 1;
    }

    if p_values.is_empty() {
        return Ok(res);
    }

    let mut sum_p = 0.0_f64;
    let mut j = 0usize;
    while j < p_values.len() {
        let pj = if p_values[j] == 0.0 { 0.0 } else { p_values[j] };
        sum_p += pj;

        m = 0usize;
        while m < taus.len() {
            if pj > res.taus[m] {
                res.a_counts[m] += 1;
            }
            m += 1;
        }

        let mut i = 0usize;
        while i < GRID_21_N {
            let g = (i as f64) / 20.0;
            if pj > g {
                res.grid_21_counts[i] += 1;
            }
            i += 1;
        }
        j += 1;
    }

    let dn = p_values.len() as f64;
    res.mean_p = sum_p / dn;
    if res.mean_p == 0.0 {
        res.mean_p = 0.0;
    }

    m = 0usize;
    while m < taus.len() {
        res.a_fractions[m] = (res.a_counts[m] as f64) / dn;
        m += 1;
    }

    let mut grid21_sum = 0u64;
    let mut i = 0usize;
    while i < GRID_21_N {
        grid21_sum += res.grid_21_counts[i];
        i += 1;
    }
    res.k_uniform = (grid21_sum as f64) / (21.0 * dn);

    let mut mid_sum = 0u64;
    i = 1usize;
    while i <= 19usize {
        mid_sum += res.grid_21_counts[i];
        i += 1;
    }
    res.k_trapezoid = ((res.grid_21_counts[0] as f64) * 0.5
        + (mid_sum as f64)
        + (res.grid_21_counts[20] as f64) * 0.5)
        / (20.0 * dn);

    Ok(res)
}

impl P8Stream {
    pub fn new(thresholds: &[u8]) -> Result<Self, KernelError> {
        if thresholds.is_empty() {
            return Err(KernelError::EmptyThresholds);
        }
        if thresholds.len() > MAX_TAUS {
            return Err(KernelError::TooManyThresholds);
        }

        let mut st = P8Stream {
            header_buf: [0u8; 16],
            header_len: 0,
            state: 0,
            header_type: HeaderType::Compact2,
            expected_n: 0,
            seen_n: 0,
            sum_p: 0,
            n_thresholds: thresholds.len(),
            thresholds: [0u8; MAX_TAUS],
            counts: [0u64; MAX_TAUS],
            grid_11_counts: [0u64; GRID_11_N],
        };

        let mut i = 0usize;
        while i < thresholds.len() {
            st.thresholds[i] = thresholds[i];
            i += 1;
        }
        Ok(st)
    }

    #[inline]
    fn process_byte(&mut self, b: u8) {
        self.sum_p += b as u64;
        let mut i = 0usize;
        while i < self.n_thresholds {
            if b > self.thresholds[i] {
                self.counts[i] += 1;
            }
            i += 1;
        }
        let mut k = 0usize;
        while k < GRID_11_N {
            if b > GRID_11[k] {
                self.grid_11_counts[k] += 1;
            }
            k += 1;
        }
        self.seen_n += 1;
    }

    fn decode_16byte_header(&mut self) -> Result<(), KernelError> {
        if self.header_buf[0] == 0x50
            && self.header_buf[1] == 0x38
            && self.header_buf[2] == 0x41
            && self.header_buf[3] == 0x46
        {
            let version = u16::from_le_bytes([self.header_buf[4], self.header_buf[5]]);
            let flags = u16::from_le_bytes([self.header_buf[6], self.header_buf[7]]);
            let n_val = u32::from_le_bytes([
                self.header_buf[8],
                self.header_buf[9],
                self.header_buf[10],
                self.header_buf[11],
            ]);
            let reserved = u32::from_le_bytes([
                self.header_buf[12],
                self.header_buf[13],
                self.header_buf[14],
                self.header_buf[15],
            ]);
            if version != 1 || flags != 0 || reserved != 0 {
                self.state = -1;
                return Err(KernelError::InvalidHeader);
            }
            if (n_val as usize) > P8_MAX_N {
                self.state = -1;
                return Err(KernelError::PayloadTooLarge);
            }
            self.header_type = HeaderType::P8af;
            self.expected_n = n_val as u64;
            self.state = 1;
            Ok(())
        } else {
            let n_val = u16::from_le_bytes([self.header_buf[0], self.header_buf[1]]);
            if n_val < 14 {
                self.state = -1;
                return Err(KernelError::TrailingBytes);
            }
            self.header_type = HeaderType::Compact2;
            self.expected_n = n_val as u64;
            self.state = 1;
            let mut i = 2usize;
            while i < 16usize {
                let b = self.header_buf[i];
                self.process_byte(b);
                i += 1;
            }
            Ok(())
        }
    }

    pub fn update(&mut self, chunk: &[u8]) -> Result<(), KernelError> {
        if self.state < 0 || self.state == 2 {
            return Err(KernelError::InvalidState);
        }

        let mut idx = 0usize;
        if self.state == 0 {
            while idx < chunk.len() && self.header_len < 16 {
                self.header_buf[self.header_len] = chunk[idx];
                self.header_len += 1;
                idx += 1;
            }
            if self.header_len == 16 {
                self.decode_16byte_header()?;
            }
        }

        if self.state == 1 {
            while idx < chunk.len() {
                if self.seen_n >= self.expected_n {
                    self.state = -1;
                    return Err(KernelError::TrailingBytes);
                }
                self.process_byte(chunk[idx]);
                idx += 1;
            }
        }

        Ok(())
    }

    pub fn finish(&mut self) -> Result<P8Result, KernelError> {
        if self.state < 0 || self.state == 2 {
            return Err(KernelError::InvalidState);
        }

        if self.state == 0 {
            if self.header_len < 2 {
                self.state = -1;
                return Err(KernelError::TruncatedInput);
            }
            let n_val = u16::from_le_bytes([self.header_buf[0], self.header_buf[1]]);
            let expected_len = (n_val as usize) + 2;
            if self.header_len < expected_len {
                self.state = -1;
                return Err(KernelError::TruncatedInput);
            }
            if self.header_len > expected_len {
                self.state = -1;
                return Err(KernelError::TrailingBytes);
            }
            self.header_type = HeaderType::Compact2;
            self.expected_n = n_val as u64;
            self.state = 1;
            let mut i = 2usize;
            while i < self.header_len {
                let b = self.header_buf[i];
                self.process_byte(b);
                i += 1;
            }
        }

        if self.seen_n != self.expected_n {
            self.state = -1;
            return Err(KernelError::TruncatedInput);
        }

        let mut res = P8Result {
            header_type: self.header_type,
            n: self.expected_n,
            sum_p: self.sum_p,
            mean_p: 0.0,
            n_thresholds: self.n_thresholds,
            thresholds: self.thresholds,
            counts: self.counts,
            fractions: [0.0; MAX_TAUS],
            grid_11_counts: self.grid_11_counts,
            k_uniform: 0.0,
            k_trapezoid: 0.0,
        };

        if res.n > 0 {
            let dn = res.n as f64;
            res.mean_p = (res.sum_p as f64) / (255.0 * dn);

            let mut i = 0usize;
            while i < res.n_thresholds {
                res.fractions[i] = (res.counts[i] as f64) / dn;
                i += 1;
            }

            let mut grid_sum = 0u64;
            i = 0usize;
            while i < GRID_11_N {
                grid_sum += res.grid_11_counts[i];
                i += 1;
            }
            res.k_uniform = (grid_sum as f64) / (11.0 * dn);

            let mut mid_sum = 0u64;
            i = 1usize;
            while i <= 9usize {
                mid_sum += res.grid_11_counts[i];
                i += 1;
            }
            res.k_trapezoid = ((res.grid_11_counts[0] as f64) * 0.5
                + (mid_sum as f64)
                + (res.grid_11_counts[10] as f64) * 0.5)
                / (10.0 * dn);
        }

        self.state = 2;
        Ok(res)
    }
}

pub fn eval_p8(buf: &[u8], thresholds: &[u8]) -> Result<P8Result, KernelError> {
    let mut stream = P8Stream::new(thresholds)?;
    stream.update(buf)?;
    stream.finish()
}
