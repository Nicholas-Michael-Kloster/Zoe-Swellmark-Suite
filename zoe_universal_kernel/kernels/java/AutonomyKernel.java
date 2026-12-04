/*
 * Zoe Swellmark Universal Autonomy Kernel - Java (Android-JVM Compatible) & CLI
 *
 * Constitutional Guardrails:
 *   advisory_only = true
 *   clinical_action_authorized = false
 *   cure_claim = false
 *   wet_lab_validation_required = true
 *   sentience_claimed = false
 *   zoe_clone_claimed = false
 *   l5_agi_qualified = false
 */

import java.io.ByteArrayOutputStream;
import java.io.FileInputStream;
import java.io.IOException;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashSet;
import java.util.Set;
import java.util.regex.Pattern;

public final class AutonomyKernel {

    public static final boolean ADVISORY_ONLY = true;
    public static final boolean CLINICAL_ACTION_AUTHORIZED = false;
    public static final boolean CURE_CLAIM = false;
    public static final boolean WET_LAB_VALIDATION_REQUIRED = true;
    public static final boolean SENTIENCE_CLAIMED = false;
    public static final boolean ZOE_CLONE_CLAIMED = false;
    public static final boolean L5_AGI_QUALIFIED = false;

    public static final int[] T_DEFAULT = new int[] {128, 179, 217};
    public static final int[] GRID_11 = new int[] {0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255};
    public static final double[] DEFAULT_TAUS = new double[] {0.5, 0.7, 0.85};

    public static final int MAX_P8_N = 1048576;
    public static final int MAX_COMPACT_N = 65535;
    private static final int P8AF_COLLISION_N = 14416;

    private static final String[] LOG_KEYS = new String[] {"PAT", "SES", "TYPE", "N", "M", "G", "VG", "K"};
    private static final Set<String> FORBIDDEN_PII_KEYS = Collections.unmodifiableSet(
            new HashSet<>(Arrays.asList(
                    "NAME",
                    "FIRST_NAME",
                    "LAST_NAME",
                    "FULL_NAME",
                    "MRN",
                    "DOB",
                    "SSN",
                    "EMAIL",
                    "PHONE",
                    "ADDRESS",
                    "PATIENT_NAME"
            ))
    );

    private static final Pattern ID_PATTERN = Pattern.compile("\\A[A-Za-z0-9_.-]{1,64}\\z");
    private static final Pattern SSN_LIKE_PATTERN = Pattern.compile("[0-9]{3}-[0-9]{2}-[0-9]{4}");
    private static final Pattern MRN_PREFIX_PATTERN = Pattern.compile("\\Amrn", Pattern.CASE_INSENSITIVE);
    private static final Pattern UINT_PATTERN = Pattern.compile("\\A(?:0|[1-9][0-9]*)\\z");
    private static final Pattern FRAC_PATTERN = Pattern.compile("\\A(?:0(?:\\.[0-9]{1,6})?|1(?:\\.0{1,6})?)\\z");
    private static final Pattern FLOAT_TOKEN_PATTERN =
            Pattern.compile("\\A[+-]?(?:[0-9]+(?:\\.[0-9]+)?|\\.[0-9]+)\\z");

    private AutonomyKernel() {}

    public static final class P8Result {
        public final String headerType;
        public final int n;
        public final long sumP;
        public final double meanP;
        public final int[] thresholds;
        public final long[] counts;
        public final double[] fractions;
        public final long[] grid11Counts;
        public final double kUniform;
        public final double kTrapezoid;

        public P8Result(
                String headerType,
                int n,
                long sumP,
                double meanP,
                int[] thresholds,
                long[] counts,
                double[] fractions,
                long[] grid11Counts,
                double kUniform,
                double kTrapezoid) {
            this.headerType = headerType;
            this.n = n;
            this.sumP = sumP;
            this.meanP = meanP;
            this.thresholds = thresholds;
            this.counts = counts;
            this.fractions = fractions;
            this.grid11Counts = grid11Counts;
            this.kUniform = kUniform;
            this.kTrapezoid = kTrapezoid;
        }
    }

    public static final class FloatResult {
        public final int n;
        public final double meanP;
        public final double[] taus;
        public final long[] aCounts;
        public final double[] aFractions;
        public final long[] grid21Counts;
        public final double kUniform;
        public final double kTrapezoid;

        public FloatResult(
                int n,
                double meanP,
                double[] taus,
                long[] aCounts,
                double[] aFractions,
                long[] grid21Counts,
                double kUniform,
                double kTrapezoid) {
            this.n = n;
            this.meanP = meanP;
            this.taus = taus;
            this.aCounts = aCounts;
            this.aFractions = aFractions;
            this.grid21Counts = grid21Counts;
            this.kUniform = kUniform;
            this.kTrapezoid = kTrapezoid;
        }
    }

    public static final class LogRecord {
        public final String pat;
        public final String ses;
        public final String type;
        public final int n;
        public final double m;
        public final double g;
        public final double vg;
        public final double k;

        public LogRecord(
                String pat,
                String ses,
                String type,
                int n,
                double m,
                double g,
                double vg,
                double k) {
            this.pat = pat;
            this.ses = ses;
            this.type = type;
            this.n = n;
            this.m = m;
            this.g = g;
            this.vg = vg;
            this.k = k;
        }
    }

    private static double validateUnitFloat(double val, String label) {
        if (!Double.isFinite(val) || val < 0.0 || val > 1.0) {
            throw new IllegalArgumentException(label + " must be finite within [0.0, 1.0]");
        }
        return val == 0.0 ? 0.0 : val;
    }

    private static int u16le(byte[] buf, int offset) {
        return (buf[offset] & 0xFF) | ((buf[offset + 1] & 0xFF) << 8);
    }

    private static long u32le(byte[] buf, int offset) {
        return ((long) (buf[offset] & 0xFF))
                | (((long) (buf[offset + 1] & 0xFF)) << 8)
                | (((long) (buf[offset + 2] & 0xFF)) << 16)
                | (((long) (buf[offset + 3] & 0xFF)) << 24);
    }

    public static int quantizeU8(double p) {
        double fval = validateUnitFloat(p, "p");
        int q = (int) Math.floor(fval * 255.0 + 0.5);
        if (q < 0) {
            return 0;
        }
        if (q > 255) {
            return 255;
        }
        return q;
    }

    public static byte[] encodeP8Af(byte[] payload) {
        if (payload == null) {
            throw new IllegalArgumentException("payload cannot be null");
        }
        int n = payload.length;
        if (n > MAX_P8_N) {
            throw new IllegalArgumentException("payload length exceeds max " + MAX_P8_N);
        }
        byte[] out = new byte[16 + n];
        out[0] = 0x50;
        out[1] = 0x38;
        out[2] = 0x41;
        out[3] = 0x46;
        out[4] = 1;
        out[5] = 0;
        out[6] = 0;
        out[7] = 0;
        out[8] = (byte) (n & 0xFF);
        out[9] = (byte) ((n >>> 8) & 0xFF);
        out[10] = (byte) ((n >>> 16) & 0xFF);
        out[11] = (byte) ((n >>> 24) & 0xFF);
        out[12] = 0;
        out[13] = 0;
        out[14] = 0;
        out[15] = 0;
        System.arraycopy(payload, 0, out, 16, n);
        return out;
    }

    public static byte[] encodeP8Compact(byte[] payload) {
        if (payload == null) {
            throw new IllegalArgumentException("payload cannot be null");
        }
        int n = payload.length;
        if (n > MAX_P8_N) {
            throw new IllegalArgumentException("payload length exceeds max " + MAX_P8_N);
        }
        if (n > MAX_COMPACT_N
                || (n == P8AF_COLLISION_N && n >= 2 && (payload[0] & 0xFF) == 65 && (payload[1] & 0xFF) == 70)) {
            return encodeP8Af(payload);
        }
        byte[] out = new byte[2 + n];
        out[0] = (byte) (n & 0xFF);
        out[1] = (byte) ((n >>> 8) & 0xFF);
        System.arraycopy(payload, 0, out, 2, n);
        return out;
    }

    public static P8Result evalP8(byte[] buf) {
        return evalP8(buf, T_DEFAULT);
    }

    public static P8Result evalP8(byte[] buf, int[] thresholds) {
        if (buf == null) {
            throw new IllegalArgumentException("buf cannot be null");
        }
        if (thresholds == null || thresholds.length == 0) {
            throw new IllegalArgumentException("thresholds cannot be null or empty");
        }
        int[] threshCopy = new int[thresholds.length];
        for (int i = 0; i < thresholds.length; i++) {
            int t = thresholds[i];
            if (t < 0 || t > 255) {
                throw new IllegalArgumentException("threshold out of [0, 255]: " + t);
            }
            threshCopy[i] = t;
        }

        final String headerType;
        final int offset;
        final int n;
        int totalLen = buf.length;

        if (totalLen >= 16
                && (buf[0] & 0xFF) == 0x50
                && (buf[1] & 0xFF) == 0x38
                && (buf[2] & 0xFF) == 0x41
                && (buf[3] & 0xFF) == 0x46) {
            int version = u16le(buf, 4);
            int flags = u16le(buf, 6);
            long nLong = u32le(buf, 8);
            long reserved = u32le(buf, 12);
            if (version != 1) {
                throw new IllegalArgumentException("Unsupported P8AF version: " + version);
            }
            if (flags != 0) {
                throw new IllegalArgumentException("Unsupported P8AF flags: " + flags);
            }
            if (reserved != 0L) {
                throw new IllegalArgumentException("Non-zero P8AF reserved field: " + reserved);
            }
            if (nLong > MAX_P8_N) {
                throw new IllegalArgumentException("P8AF payload length exceeds max: " + nLong);
            }
            n = (int) nLong;
            if (totalLen != 16 + n) {
                throw new IllegalArgumentException("P8AF length mismatch");
            }
            headerType = "P8AF";
            offset = 16;
        } else {
            if (totalLen < 2) {
                throw new IllegalArgumentException("Buffer too short for COMPACT2 header");
            }
            n = u16le(buf, 0);
            if (totalLen != 2 + n) {
                throw new IllegalArgumentException("COMPACT2 length mismatch");
            }
            headerType = "COMPACT2";
            offset = 2;
        }

        if (n == 0) {
            return new P8Result(
                    headerType,
                    0,
                    0L,
                    0.0,
                    threshCopy,
                    new long[threshCopy.length],
                    new double[threshCopy.length],
                    new long[11],
                    0.0,
                    0.0);
        }

        long[] hist = new long[256];
        long sumP = 0L;
        for (int j = 0; j < n; j++) {
            int b = buf[offset + j] & 0xFF;
            hist[b] += 1L;
            sumP += b;
        }

        long[] above = new long[256];
        long running = 0L;
        for (int v = 255; v >= 0; v--) {
            above[v] = running;
            running += hist[v];
        }

        double meanP = (double) sumP / (255.0 * (double) n);
        long[] counts = new long[threshCopy.length];
        double[] fractions = new double[threshCopy.length];
        for (int m = 0; m < threshCopy.length; m++) {
            long c = above[threshCopy[m]];
            counts[m] = c;
            fractions[m] = (double) c / (double) n;
        }

        long[] grid11Counts = new long[11];
        long gridSum = 0L;
        for (int k = 0; k < 11; k++) {
            long gc = above[GRID_11[k]];
            grid11Counts[k] = gc;
            gridSum += gc;
        }

        double kUniform = (double) gridSum / (11.0 * (double) n);
        long midSum = 0L;
        for (int k = 1; k <= 9; k++) {
            midSum += grid11Counts[k];
        }
        double kTrapezoid = ((double) grid11Counts[0] * 0.5 + (double) midSum + (double) grid11Counts[10] * 0.5)
                / (10.0 * (double) n);

        return new P8Result(
                headerType,
                n,
                sumP,
                meanP,
                threshCopy,
                counts,
                fractions,
                grid11Counts,
                kUniform,
                kTrapezoid);
    }

    public static FloatResult autonomyKernel(double[] pValues) {
        return autonomyKernel(pValues, DEFAULT_TAUS);
    }

    public static FloatResult autonomyKernel(double[] pValues, double[] taus) {
        if (pValues == null) {
            throw new IllegalArgumentException("pValues cannot be null");
        }
        if (taus == null || taus.length == 0) {
            throw new IllegalArgumentException("taus cannot be null or empty");
        }
        double[] pClean = new double[pValues.length];
        for (int j = 0; j < pValues.length; j++) {
            pClean[j] = validateUnitFloat(pValues[j], "pValues[" + j + "]");
        }
        double[] tauClean = new double[taus.length];
        for (int m = 0; m < taus.length; m++) {
            tauClean[m] = validateUnitFloat(taus[m], "taus[" + m + "]");
        }

        int n = pClean.length;
        if (n == 0) {
            return new FloatResult(
                    0,
                    0.0,
                    tauClean,
                    new long[tauClean.length],
                    new double[tauClean.length],
                    new long[21],
                    0.0,
                    0.0);
        }

        double sumP = 0.0;
        for (int j = 0; j < n; j++) {
            sumP += pClean[j];
        }
        double meanP = sumP / (double) n;

        long[] aCounts = new long[tauClean.length];
        double[] aFractions = new double[tauClean.length];
        for (int m = 0; m < tauClean.length; m++) {
            double tau = tauClean[m];
            long cnt = 0L;
            for (int j = 0; j < n; j++) {
                if (pClean[j] > tau) {
                    cnt += 1L;
                }
            }
            aCounts[m] = cnt;
            aFractions[m] = (double) cnt / (double) n;
        }

        long[] grid21Counts = new long[21];
        long grid21Sum = 0L;
        for (int i = 0; i < 21; i++) {
            double gTau = (double) i / 20.0;
            long cnt = 0L;
            for (int j = 0; j < n; j++) {
                if (pClean[j] > gTau) {
                    cnt += 1L;
                }
            }
            grid21Counts[i] = cnt;
            grid21Sum += cnt;
        }

        double kUniform = (double) grid21Sum / (21.0 * (double) n);
        long midSum = 0L;
        for (int i = 1; i <= 19; i++) {
            midSum += grid21Counts[i];
        }
        double kTrapezoid = ((double) grid21Counts[0] * 0.5 + (double) midSum + (double) grid21Counts[20] * 0.5)
                / (20.0 * (double) n);

        return new FloatResult(
                n,
                meanP,
                tauClean,
                aCounts,
                aFractions,
                grid21Counts,
                kUniform,
                kTrapezoid);
    }

    public static String validateLogId(String value, String label) {
        if (value == null) {
            throw new IllegalArgumentException(label + " cannot be null");
        }
        if (!ID_PATTERN.matcher(value).matches()) {
            throw new IllegalArgumentException("Invalid " + label + " format");
        }
        if (".".equals(value) || "..".equals(value)) {
            throw new IllegalArgumentException(label + " cannot be '.' or '..'");
        }
        if (SSN_LIKE_PATTERN.matcher(value).find()) {
            throw new IllegalArgumentException(label + " rejected by PII firewall (SSN-like pattern)");
        }
        if (MRN_PREFIX_PATTERN.matcher(value).find()) {
            throw new IllegalArgumentException(label + " rejected by PII firewall (MRN prefix)");
        }
        return value;
    }

    public static LogRecord parseLogLine(String line) {
        if (line == null || line.isEmpty()) {
            throw new IllegalArgumentException("Empty or null .LOG line");
        }
        for (int i = 0; i < line.length(); i++) {
            char ch = line.charAt(i);
            if (ch < 32 || ch > 126) {
                throw new IllegalArgumentException("Control or non-ASCII character in .LOG line");
            }
        }
        if (!line.trim().equals(line)) {
            throw new IllegalArgumentException("Leading or trailing whitespace in .LOG line");
        }

        String[] parts = line.split(";", -1);
        if (parts.length != 8) {
            throw new IllegalArgumentException("Expected 8 fields, got " + parts.length);
        }

        String pat = null;
        String ses = null;
        String type = null;
        int nVal = 0;
        double mVal = 0.0;
        double gVal = 0.0;
        double vgVal = 0.0;
        double kVal = 0.0;

        for (int idx = 0; idx < 8; idx++) {
            String part = parts[idx];
            int eq = part.indexOf('=');
            if (eq == -1) {
                throw new IllegalArgumentException("Missing '=' in field: " + part);
            }
            String key = part.substring(0, eq);
            String val = part.substring(eq + 1);
            if (FORBIDDEN_PII_KEYS.contains(key.toUpperCase(java.util.Locale.ROOT))) {
                throw new IllegalArgumentException("Forbidden PII field key: " + key);
            }
            String expectedKey = LOG_KEYS[idx];
            if (!expectedKey.equals(key)) {
                throw new IllegalArgumentException("Expected key " + expectedKey + ", got " + key);
            }
            switch (idx) {
                case 0:
                    pat = validateLogId(val, "PAT");
                    break;
                case 1:
                    ses = validateLogId(val, "SES");
                    break;
                case 2:
                    type = validateLogId(val, "TYPE");
                    break;
                case 3:
                    if (!UINT_PATTERN.matcher(val).matches()) {
                        throw new IllegalArgumentException("Invalid N integer: " + val);
                    }
                    long parsedN = Long.parseLong(val);
                    if (parsedN < 0L || parsedN > MAX_P8_N) {
                        throw new IllegalArgumentException("N out of range: " + val);
                    }
                    nVal = (int) parsedN;
                    break;
                case 4:
                case 5:
                case 6:
                case 7:
                    if (!FRAC_PATTERN.matcher(val).matches()) {
                        throw new IllegalArgumentException("Invalid fraction for " + key + ": " + val);
                    }
                    double fv = Double.parseDouble(val);
                    if (!Double.isFinite(fv) || fv < 0.0 || fv > 1.0) {
                        throw new IllegalArgumentException("Fraction out of range for " + key);
                    }
                    double clean = fv == 0.0 ? 0.0 : fv;
                    if (idx == 4) {
                        mVal = clean;
                    } else if (idx == 5) {
                        gVal = clean;
                    } else if (idx == 6) {
                        vgVal = clean;
                    } else {
                        kVal = clean;
                    }
                    break;
                default:
                    throw new IllegalStateException("Unexpected field index");
            }
        }

        if (nVal == 0) {
            if (mVal != 0.0 || gVal != 0.0 || vgVal != 0.0 || kVal != 0.0) {
                throw new IllegalArgumentException("When N == 0, M, G, VG, and K must all equal 0.0");
            }
        }

        return new LogRecord(pat, ses, type, nVal, mVal, gVal, vgVal, kVal);
    }

    private static String format2dp(double val, String label) {
        double fval = validateUnitFloat(val, label);
        int pct = (int) Math.floor(fval * 100.0 + 0.5);
        if (pct < 0) {
            pct = 0;
        } else if (pct > 100) {
            pct = 100;
        }
        int whole = pct / 100;
        int rem = pct % 100;
        return whole + "." + (rem < 10 ? "0" + rem : Integer.toString(rem));
    }

    public static String formatLogLine(String pat, String ses, String sessionType, P8Result p8Result) {
        String vPat = validateLogId(pat, "PAT");
        String vSes = validateLogId(ses, "SES");
        String vType = validateLogId(sessionType, "TYPE");
        if (p8Result == null) {
            throw new IllegalArgumentException("p8Result cannot be null");
        }
        if (p8Result.n < 0 || p8Result.n > MAX_P8_N) {
            throw new IllegalArgumentException("Invalid n in p8Result");
        }
        if (p8Result.fractions == null || p8Result.fractions.length < 3) {
            throw new IllegalArgumentException("p8Result.fractions must have at least 3 elements");
        }
        String mStr = format2dp(p8Result.meanP, "meanP");
        String gStr = format2dp(p8Result.fractions[1], "fractions[1]");
        String vgStr = format2dp(p8Result.fractions[2], "fractions[2]");
        String kStr = format2dp(p8Result.kUniform, "kUniform");
        return "PAT=" + vPat
                + ";SES=" + vSes
                + ";TYPE=" + vType
                + ";N=" + p8Result.n
                + ";M=" + mStr
                + ";G=" + gStr
                + ";VG=" + vgStr
                + ";K=" + kStr;
    }

    private static double[] parseFloatCsv(String csvText, boolean allowEmpty) {
        if (csvText.isEmpty()) {
            if (allowEmpty) {
                return new double[0];
            }
            throw new IllegalArgumentException("Empty CSV is not allowed here");
        }
        String[] tokens = csvText.split(",", -1);
        double[] out = new double[tokens.length];
        for (int i = 0; i < tokens.length; i++) {
            String tok = tokens[i];
            if (!FLOAT_TOKEN_PATTERN.matcher(tok).matches()) {
                throw new IllegalArgumentException("Invalid ASCII decimal float token: " + tok);
            }
            double val = Double.parseDouble(tok);
            if (!Double.isFinite(val) || val < 0.0 || val > 1.0) {
                throw new IllegalArgumentException("Float token out of [0.0, 1.0]: " + tok);
            }
            out[i] = val == 0.0 ? 0.0 : val;
        }
        return out;
    }

    private static byte[] readFileBytes(String path) throws IOException {
        try (FileInputStream fis = new FileInputStream(path);
                ByteArrayOutputStream baos = new ByteArrayOutputStream()) {
            byte[] buf = new byte[4096];
            int read;
            while ((read = fis.read(buf)) != -1) {
                baos.write(buf, 0, read);
                if (baos.size() > 16 + MAX_P8_N) {
                    throw new IllegalArgumentException("File exceeds maximum allowed .P8 size");
                }
            }
            return baos.toByteArray();
        }
    }

    private static String jsonString(String s) {
        StringBuilder sb = new StringBuilder(s.length() + 2);
        sb.append('"');
        for (int i = 0; i < s.length(); i++) {
            char ch = s.charAt(i);
            if (ch == '"') {
                sb.append("\\\"");
            } else if (ch == '\\') {
                sb.append("\\\\");
            } else if (ch < 0x20) {
                sb.append(String.format("\\u%04x", (int) ch));
            } else {
                sb.append(ch);
            }
        }
        sb.append('"');
        return sb.toString();
    }

    private static String jsonDouble(double val) {
        double clean = val == 0.0 ? 0.0 : val;
        return Double.toString(clean);
    }

    private static String jsonIntArray(int[] arr) {
        StringBuilder sb = new StringBuilder();
        sb.append('[');
        for (int i = 0; i < arr.length; i++) {
            if (i > 0) {
                sb.append(',');
            }
            sb.append(arr[i]);
        }
        sb.append(']');
        return sb.toString();
    }

    private static String jsonLongArray(long[] arr) {
        StringBuilder sb = new StringBuilder();
        sb.append('[');
        for (int i = 0; i < arr.length; i++) {
            if (i > 0) {
                sb.append(',');
            }
            sb.append(arr[i]);
        }
        sb.append(']');
        return sb.toString();
    }

    private static String jsonDoubleArray(double[] arr) {
        StringBuilder sb = new StringBuilder();
        sb.append('[');
        for (int i = 0; i < arr.length; i++) {
            if (i > 0) {
                sb.append(',');
            }
            sb.append(jsonDouble(arr[i]));
        }
        sb.append(']');
        return sb.toString();
    }

    private static String p8ResultToJson(P8Result res) {
        return "{"
                + "\"format\":\"P8\""
                + ",\"header_type\":" + jsonString(res.headerType)
                + ",\"n\":" + res.n
                + ",\"sum_p\":" + res.sumP
                + ",\"mean_p\":" + jsonDouble(res.meanP)
                + ",\"thresholds\":" + jsonIntArray(res.thresholds)
                + ",\"counts\":" + jsonLongArray(res.counts)
                + ",\"fractions\":" + jsonDoubleArray(res.fractions)
                + ",\"grid_11_counts\":" + jsonLongArray(res.grid11Counts)
                + ",\"K_uniform\":" + jsonDouble(res.kUniform)
                + ",\"K_trapezoid\":" + jsonDouble(res.kTrapezoid)
                + "}";
    }

    private static String floatResultToJson(FloatResult res) {
        return "{"
                + "\"format\":\"FLOAT\""
                + ",\"n\":" + res.n
                + ",\"mean_p\":" + jsonDouble(res.meanP)
                + ",\"taus\":" + jsonDoubleArray(res.taus)
                + ",\"A_counts\":" + jsonLongArray(res.aCounts)
                + ",\"A_fractions\":" + jsonDoubleArray(res.aFractions)
                + ",\"grid_21_counts\":" + jsonLongArray(res.grid21Counts)
                + ",\"K_uniform\":" + jsonDouble(res.kUniform)
                + ",\"K_trapezoid\":" + jsonDouble(res.kTrapezoid)
                + "}";
    }

    private static String logRecordToJson(LogRecord rec) {
        return "{"
                + "\"PAT\":" + jsonString(rec.pat)
                + ",\"SES\":" + jsonString(rec.ses)
                + ",\"TYPE\":" + jsonString(rec.type)
                + ",\"N\":" + rec.n
                + ",\"M\":" + jsonDouble(rec.m)
                + ",\"G\":" + jsonDouble(rec.g)
                + ",\"VG\":" + jsonDouble(rec.vg)
                + ",\"K\":" + jsonDouble(rec.k)
                + "}";
    }

    public static String canonicalCheckJson() {
        double[] canonP = new double[] {0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75};
        double[] canonTaus = new double[] {0.5, 0.7, 0.85};
        FloatResult floatRes = autonomyKernel(canonP, canonTaus);

        byte[] quantized = new byte[canonP.length];
        int[] expectedQ = new int[] {51, 102, 128, 166, 179, 204, 230, 26, 153, 191};
        for (int i = 0; i < canonP.length; i++) {
            int q = quantizeU8(canonP[i]);
            if (q != expectedQ[i]) {
                throw new IllegalStateException("Quantization mismatch at index " + i);
            }
            quantized[i] = (byte) q;
        }

        byte[] p8Bytes = encodeP8Compact(quantized);
        P8Result p8Res = evalP8(p8Bytes);

        boolean ok = floatRes.n == 10
                && Math.abs(floatRes.meanP - 0.56) < 1e-12
                && Arrays.equals(floatRes.aCounts, new long[] {6L, 3L, 1L})
                && Arrays.equals(floatRes.aFractions, new double[] {0.6, 0.3, 0.1})
                && Arrays.equals(
                        floatRes.grid21Counts,
                        new long[] {10L, 10L, 9L, 9L, 8L, 8L, 8L, 8L, 7L, 7L, 6L, 6L, 5L, 4L, 3L, 2L, 1L, 1L, 0L, 0L, 0L})
                && floatRes.kUniform == 112.0 / 210.0
                && floatRes.kTrapezoid == 0.535
                && p8Res.n == 10
                && p8Res.sumP == 1430L
                && p8Res.meanP == 1430.0 / 2550.0
                && Arrays.equals(p8Res.counts, new long[] {6L, 3L, 1L})
                && Arrays.equals(p8Res.fractions, new double[] {0.6, 0.3, 0.1})
                && Arrays.equals(p8Res.grid11Counts, new long[] {10L, 9L, 8L, 8L, 7L, 6L, 5L, 3L, 1L, 0L, 0L})
                && p8Res.kUniform == 57.0 / 110.0
                && p8Res.kTrapezoid == 0.52;

        if (!ok) {
            throw new IllegalStateException("Canonical check verification failed");
        }
        return "{"
                + "\"float_result\":" + floatResultToJson(floatRes)
                + ",\"p8_result\":" + p8ResultToJson(p8Res)
                + ",\"ok\":true"
                + "}";
    }

    public static void main(String[] args) {
        if (args.length == 0) {
            System.err.println(
                    "Usage: AutonomyKernel <eval-p8|eval-float|parse-log|to-log|canonical-check> ...");
            System.exit(1);
            return;
        }
        String cmd = args[0];
        try {
            if ("eval-p8".equals(cmd)) {
                if (args.length != 2) {
                    throw new IllegalArgumentException("eval-p8 requires <path>");
                }
                byte[] data = readFileBytes(args[1]);
                System.out.println(p8ResultToJson(evalP8(data)));
            } else if ("eval-float".equals(cmd)) {
                if (args.length != 2 && args.length != 3) {
                    throw new IllegalArgumentException("eval-float requires <p_csv> [taus_csv]");
                }
                double[] pVals = parseFloatCsv(args[1], true);
                double[] taus = args.length == 3 ? parseFloatCsv(args[2], false) : DEFAULT_TAUS;
                System.out.println(floatResultToJson(autonomyKernel(pVals, taus)));
            } else if ("parse-log".equals(cmd)) {
                if (args.length != 2) {
                    throw new IllegalArgumentException("parse-log requires <line>");
                }
                System.out.println(logRecordToJson(parseLogLine(args[1])));
            } else if ("to-log".equals(cmd)) {
                if (args.length != 5) {
                    throw new IllegalArgumentException("to-log requires <pat> <ses> <type> <path.p8>");
                }
                String pat = validateLogId(args[1], "PAT");
                String ses = validateLogId(args[2], "SES");
                String sessionType = validateLogId(args[3], "TYPE");
                byte[] data = readFileBytes(args[4]);
                P8Result p8Res = evalP8(data);
                System.out.println(formatLogLine(pat, ses, sessionType, p8Res));
            } else if ("canonical-check".equals(cmd)) {
                if (args.length != 1) {
                    throw new IllegalArgumentException("canonical-check takes no extra arguments");
                }
                System.out.println(canonicalCheckJson());
            } else {
                throw new IllegalArgumentException("Unknown subcommand: " + cmd);
            }
        } catch (Exception exc) {
            System.err.println("Error: " + exc.getMessage());
            System.exit(1);
        }
    }
}
