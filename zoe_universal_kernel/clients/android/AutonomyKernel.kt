package com.zoeswellmark.kernel

import java.io.File
import kotlin.math.abs
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min

class KernelException(message: String) : IllegalArgumentException(message)

data class ConstitutionalGuardrails(
    val advisoryOnly: Boolean = true,
    val clinicalActionAuthorized: Boolean = false,
    val cureClaim: Boolean = false,
    val wetLabValidationRequired: Boolean = true,
    val sentienceClaimed: Boolean = false,
    val zoeCloneClaimed: Boolean = false,
    val l5AgiQualified: Boolean = false
) {
    fun noticeLine(): String =
        "advisory_only=$advisoryOnly | clinical_action_authorized=$clinicalActionAuthorized | " +
            "cure_claim=$cureClaim | wet_lab_validation_required=$wetLabValidationRequired | " +
            "sentience_claimed=$sentienceClaimed | zoe_clone_claimed=$zoeCloneClaimed | " +
            "l5_agi_qualified=$l5AgiQualified"
}

data class P8Result(
    val headerType: String,
    val n: Int,
    val sumP: Long,
    val meanP: Double,
    val thresholds: IntArray,
    val counts: LongArray,
    val fractions: DoubleArray,
    val grid11Counts: LongArray,
    val kUniform: Double,
    val kTrapezoid: Double
)

data class FloatResult(
    val n: Int,
    val meanP: Double,
    val taus: DoubleArray,
    val aCounts: LongArray,
    val aFractions: DoubleArray,
    val grid21Counts: LongArray,
    val kUniform: Double,
    val kTrapezoid: Double
)

data class MicroLogRecord(
    val pat: String,
    val ses: String,
    val type: String,
    val n: Int,
    val m: Double,
    val g: Double,
    val vg: Double,
    val k: Double
) {
    fun toCanonicalLine(): String =
        "PAT=$pat;SES=$ses;TYPE=$type;N=$n;" +
            "M=${AutonomyKernel.round2dp(m)};" +
            "G=${AutonomyKernel.round2dp(g)};" +
            "VG=${AutonomyKernel.round2dp(vg)};" +
            "K=${AutonomyKernel.round2dp(k)}"
}

data class DecodedP8(
    val headerType: String,
    val payload: ByteArray
)

object AutonomyKernel {
    const val SCHEMA_VERSION: String = "zoe.swellmark.universal_kernel.v1"
    const val BRAND: String = "Zoe Swellmark Universal Autonomy Kernel"
    const val MAX_P8_SAMPLES: Int = 1_048_576

    val DEFAULT_THRESHOLDS: IntArray = intArrayOf(128, 179, 217)
    val GRID_11: IntArray = intArrayOf(0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255)
    val DEFAULT_TAUS: DoubleArray = doubleArrayOf(0.5, 0.7, 0.85)
    val CONSTITUTIONAL = ConstitutionalGuardrails()

    private val P8AF_MAGIC = byteArrayOf(0x50, 0x38, 0x41, 0x46) // "P8AF"
    private val ID_REGEX = Regex("^[A-Za-z0-9_.-]{1,64}$")
    private val SSN_REGEX = Regex("\\d{3}-\\d{2}-\\d{4}")
    private val UINT_REGEX = Regex("^(0|[1-9][0-9]*)$")
    private val FRAC_REGEX = Regex("^(0(\\.[0-9]{1,6})?|1(\\.0{1,6})?)$")
    private val FORBIDDEN_PII_KEYS = setOf(
        "NAME", "FIRST_NAME", "LAST_NAME", "FULL_NAME",
        "MRN", "DOB", "SSN", "EMAIL", "PHONE", "ADDRESS", "PATIENT_NAME"
    )

    fun quantizeU8(p: Double): Int {
        if (!p.isFinite() || p < 0.0 || p > 1.0) {
            throw KernelException("Probability must be finite in [0.0, 1.0]")
        }
        val rounded = floor(p * 255.0 + 0.5).toInt()
        return max(0, min(255, rounded))
    }

    fun decodeP8(buf: ByteArray): DecodedP8 {
        if (buf.size >= 16 &&
            buf[0] == P8AF_MAGIC[0] &&
            buf[1] == P8AF_MAGIC[1] &&
            buf[2] == P8AF_MAGIC[2] &&
            buf[3] == P8AF_MAGIC[3]
        ) {
            val version = (buf[4].toInt() and 0xFF) or ((buf[5].toInt() and 0xFF) shl 8)
            val flags = (buf[6].toInt() and 0xFF) or ((buf[7].toInt() and 0xFF) shl 8)
            val nLong = (buf[8].toLong() and 0xFFL) or
                ((buf[9].toLong() and 0xFFL) shl 8) or
                ((buf[10].toLong() and 0xFFL) shl 16) or
                ((buf[11].toLong() and 0xFFL) shl 24)
            val reserved = (buf[12].toLong() and 0xFFL) or
                ((buf[13].toLong() and 0xFFL) shl 8) or
                ((buf[14].toLong() and 0xFFL) shl 16) or
                ((buf[15].toLong() and 0xFFL) shl 24)

            if (version != 1) throw KernelException("P8AF version must equal 1")
            if (flags != 0) throw KernelException("P8AF flags must equal 0")
            if (reserved != 0L) throw KernelException("P8AF reserved must equal 0")
            if (nLong < 0L || nLong > MAX_P8_SAMPLES.toLong()) {
                throw KernelException("P8AF N exceeds $MAX_P8_SAMPLES")
            }
            val n = nLong.toInt()
            if (buf.size != 16 + n) {
                throw KernelException("P8AF byte length mismatch")
            }
            return DecodedP8("P8AF", buf.copyOfRange(16, buf.size))
        }

        if (buf.size < 2) {
            throw KernelException("COMPACT2 buffer shorter than 2 bytes")
        }
        val n = (buf[0].toInt() and 0xFF) or ((buf[1].toInt() and 0xFF) shl 8)
        if (buf.size != 2 + n) {
            throw KernelException("COMPACT2 byte length mismatch")
        }
        return DecodedP8("COMPACT2", buf.copyOfRange(2, buf.size))
    }

    fun encodeP8Compact(payload: ByteArray): ByteArray {
        val n = payload.size
        if (n > 65535) throw KernelException("COMPACT2 supports N <= 65535")
        if (n == 14416 && n >= 2 && (payload[0].toInt() and 0xFF) == 65 && (payload[1].toInt() and 0xFF) == 70) {
            throw KernelException("Payload triggers P8AF magic collision; use encodeP8AF")
        }
        val out = ByteArray(2 + n)
        out[0] = (n and 0xFF).toByte()
        out[1] = ((n ushr 8) and 0xFF).toByte()
        System.arraycopy(payload, 0, out, 2, n)
        return out
    }

    fun encodeP8AF(payload: ByteArray): ByteArray {
        val n = payload.size
        if (n > MAX_P8_SAMPLES) throw KernelException("P8AF supports N <= $MAX_P8_SAMPLES")
        val out = ByteArray(16 + n)
        out[0] = 0x50
        out[1] = 0x38
        out[2] = 0x41
        out[3] = 0x46
        out[4] = 0x01
        out[5] = 0x00
        out[6] = 0x00
        out[7] = 0x00
        out[8] = (n and 0xFF).toByte()
        out[9] = ((n ushr 8) and 0xFF).toByte()
        out[10] = ((n ushr 16) and 0xFF).toByte()
        out[11] = ((n ushr 24) and 0xFF).toByte()
        out[12] = 0x00
        out[13] = 0x00
        out[14] = 0x00
        out[15] = 0x00
        System.arraycopy(payload, 0, out, 16, n)
        return out
    }

    fun encodeP8Auto(payload: ByteArray): ByteArray {
        val n = payload.size
        if (n > 65535 || (n == 14416 && n >= 2 && (payload[0].toInt() and 0xFF) == 65 && (payload[1].toInt() and 0xFF) == 70)) {
            return encodeP8AF(payload)
        }
        return encodeP8Compact(payload)
    }

    fun evalP8(buf: ByteArray, thresholds: IntArray = intArrayOf(128, 179, 217)): P8Result {
        for (t in thresholds) {
            if (t < 0 || t > 255) {
                throw KernelException("Threshold byte must be in 0..255")
            }
        }
        val decoded = decodeP8(buf)
        val payload = decoded.payload
        val n = payload.size
        if (n == 0) {
            return P8Result(
                headerType = decoded.headerType,
                n = 0,
                sumP = 0L,
                meanP = 0.0,
                thresholds = thresholds.copyOf(),
                counts = LongArray(thresholds.size),
                fractions = DoubleArray(thresholds.size),
                grid11Counts = LongArray(11),
                kUniform = 0.0,
                kTrapezoid = 0.0
            )
        }

        var sumP = 0L
        val counts = LongArray(thresholds.size)
        val grid11Counts = LongArray(11)

        for (raw in payload) {
            val b = raw.toInt() and 0xFF
            sumP += b.toLong()
            for (i in thresholds.indices) {
                if (b > thresholds[i]) {
                    counts[i]++
                }
            }
            for (k in GRID_11.indices) {
                if (b > GRID_11[k]) {
                    grid11Counts[k]++
                }
            }
        }

        val nDouble = n.toDouble()
        val meanP = sumP.toDouble() / (255.0 * nDouble)
        val fractions = DoubleArray(thresholds.size) { idx -> counts[idx].toDouble() / nDouble }

        var gridSum = 0L
        for (c in grid11Counts) {
            gridSum += c
        }
        val kUniform = gridSum.toDouble() / (11.0 * nDouble)

        var interiorSum = 0L
        for (k in 1..9) {
            interiorSum += grid11Counts[k]
        }
        val kTrapezoid = (grid11Counts[0].toDouble() * 0.5 + interiorSum.toDouble() + grid11Counts[10].toDouble() * 0.5) /
            (10.0 * nDouble)

        return P8Result(
            headerType = decoded.headerType,
            n = n,
            sumP = sumP,
            meanP = meanP,
            thresholds = thresholds.copyOf(),
            counts = counts,
            fractions = fractions,
            grid11Counts = grid11Counts,
            kUniform = kUniform,
            kTrapezoid = kTrapezoid
        )
    }

    fun autonomyKernel(
        pValues: DoubleArray,
        taus: DoubleArray = DEFAULT_TAUS
    ): FloatResult {
        if (taus.isEmpty()) {
            throw KernelException("taus must not be empty")
        }
        for (p in pValues) {
            if (!p.isFinite() || p < 0.0 || p > 1.0) {
                throw KernelException("pValues entries must be finite in [0.0, 1.0]")
            }
        }
        for (tau in taus) {
            if (!tau.isFinite() || tau < 0.0 || tau > 1.0) {
                throw KernelException("taus entries must be finite in [0.0, 1.0]")
            }
        }

        val n = pValues.size
        if (n == 0) {
            return FloatResult(
                n = 0,
                meanP = 0.0,
                taus = taus.copyOf(),
                aCounts = LongArray(taus.size),
                aFractions = DoubleArray(taus.size),
                grid21Counts = LongArray(21),
                kUniform = 0.0,
                kTrapezoid = 0.0
            )
        }

        // Strict left-to-right IEEE-754 summation
        var sumP = 0.0
        for (p in pValues) {
            sumP += p
        }
        val nDouble = n.toDouble()
        val meanP = sumP / nDouble

        val aCounts = LongArray(taus.size)
        for (m in taus.indices) {
            val tau = taus[m]
            var cnt = 0L
            for (p in pValues) {
                if (p > tau) {
                    cnt++
                }
            }
            aCounts[m] = cnt
        }
        val aFractions = DoubleArray(taus.size) { m -> aCounts[m].toDouble() / nDouble }

        val grid21Counts = LongArray(21)
        var grid21Sum = 0L
        for (i in 0 until 21) {
            val tauGrid = i.toDouble() / 20.0
            var cnt = 0L
            for (p in pValues) {
                if (p > tauGrid) {
                    cnt++
                }
            }
            grid21Counts[i] = cnt
            grid21Sum += cnt
        }

        val kUniform = grid21Sum.toDouble() / (21.0 * nDouble)
        var interiorSum = 0L
        for (i in 1..19) {
            interiorSum += grid21Counts[i]
        }
        val kTrapezoid = (grid21Counts[0].toDouble() * 0.5 + interiorSum.toDouble() + grid21Counts[20].toDouble() * 0.5) /
            (20.0 * nDouble)

        return FloatResult(
            n = n,
            meanP = meanP,
            taus = taus.copyOf(),
            aCounts = aCounts,
            aFractions = aFractions,
            grid21Counts = grid21Counts,
            kUniform = kUniform,
            kTrapezoid = kTrapezoid
        )
    }

    fun validateId(value: String, fieldName: String) {
        if (value.isEmpty() || value.length > 64) {
            throw KernelException("$fieldName length must be 1..64")
        }
        if (value == "." || value == "..") {
            throw KernelException("$fieldName cannot be '.' or '..'")
        }
        if (!ID_REGEX.matches(value)) {
            throw KernelException("$fieldName contains disallowed characters")
        }
        if (value.uppercase().startsWith("MRN")) {
            throw KernelException("PII firewall: $fieldName uses forbidden MRN prefix")
        }
        if (SSN_REGEX.containsMatchIn(value)) {
            throw KernelException("PII firewall: $fieldName matches SSN-like pattern")
        }
    }

    fun parseLogLine(line: String): MicroLogRecord {
        if (line.contains('\n') || line.contains('\r') || line.isEmpty() || line != line.trim()) {
            throw KernelException("Line must be single-line without leading/trailing whitespace")
        }
        val parts = line.split(';')
        if (parts.size != 8) {
            throw KernelException("Expected exactly 8 semicolon-separated fields")
        }
        val expectedKeys = listOf("PAT", "SES", "TYPE", "N", "M", "G", "VG", "K")
        val map = LinkedHashMap<String, String>(8)

        for (i in expectedKeys.indices) {
            val eqIdx = parts[i].indexOf('=')
            if (eqIdx <= 0) {
                throw KernelException("Malformed key=value at field $i")
            }
            val key = parts[i].substring(0, eqIdx)
            val value = parts[i].substring(eqIdx + 1)
            if (FORBIDDEN_PII_KEYS.contains(key.uppercase())) {
                throw KernelException("PII firewall: forbidden key $key")
            }
            if (key != expectedKeys[i]) {
                throw KernelException("Expected key ${expectedKeys[i]} at position $i, got $key")
            }
            map[key] = value
        }

        val pat = map.getValue("PAT")
        val ses = map.getValue("SES")
        val type = map.getValue("TYPE")
        validateId(pat, "PAT")
        validateId(ses, "SES")
        validateId(type, "TYPE")

        val nStr = map.getValue("N")
        if (!UINT_REGEX.matches(nStr)) {
            throw KernelException("Invalid integer N: $nStr")
        }
        val n = nStr.toIntOrNull() ?: throw KernelException("N overflow: $nStr")
        if (n < 0 || n > MAX_P8_SAMPLES) {
            throw KernelException("N out of range: $n")
        }

        fun parseFrac(key: String): Double {
            val s = map.getValue(key)
            if (!FRAC_REGEX.matches(s)) {
                throw KernelException("Invalid fraction $key: $s")
            }
            val v = s.toDoubleOrNull() ?: throw KernelException("Unparseable fraction $key: $s")
            if (!v.isFinite() || v < 0.0 || v > 1.0) {
                throw KernelException("Fraction $key out of [0.0, 1.0]")
            }
            return v
        }

        val m = parseFrac("M")
        val g = parseFrac("G")
        val vg = parseFrac("VG")
        val k = parseFrac("K")

        if (n == 0 && (m != 0.0 || g != 0.0 || vg != 0.0 || k != 0.0)) {
            throw KernelException("When N == 0, M, G, VG, and K must equal 0.0")
        }

        return MicroLogRecord(pat = pat, ses = ses, type = type, n = n, m = m, g = g, vg = vg, k = k)
    }

    fun round2dp(value: Double): String {
        val pct = max(0, min(100, floor(value * 100.0 + 0.5).toInt()))
        val whole = pct / 100
        val frac = pct % 100
        val fracStr = if (frac < 10) "0$frac" else "$frac"
        return "$whole.$fracStr"
    }

    fun formatLogLine(pat: String, ses: String, type: String, p8: P8Result): String {
        validateId(pat, "PAT")
        validateId(ses, "SES")
        validateId(type, "TYPE")
        if (p8.fractions.size < 3) {
            throw KernelException("P8Result requires at least 3 threshold fractions")
        }
        val m = round2dp(p8.meanP)
        val g = round2dp(p8.fractions[1])
        val vg = round2dp(p8.fractions[2])
        val k = round2dp(p8.kUniform)
        return "PAT=$pat;SES=$ses;TYPE=$type;N=${p8.n};M=$m;G=$g;VG=$vg;K=$k"
    }

    fun canonicalCheck(): Boolean {
        val pValues = doubleArrayOf(0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75)
        val fRes = autonomyKernel(pValues, DEFAULT_TAUS)
        val goldenBytes = byteArrayOf(
            0x0A, 0x00, 51, 102, 128.toByte(), 166.toByte(), 179.toByte(),
            204.toByte(), 230.toByte(), 26, 153.toByte(), 191.toByte()
        )
        val pRes = evalP8(goldenBytes, DEFAULT_THRESHOLDS)

        val floatOk = fRes.n == 10 &&
            fRes.aCounts.contentEquals(longArrayOf(6L, 3L, 1L)) &&
            fRes.grid21Counts.contentEquals(
                longArrayOf(10, 10, 9, 9, 8, 8, 8, 8, 7, 7, 6, 6, 5, 4, 3, 2, 1, 1, 0, 0, 0)
            ) &&
            abs(fRes.kUniform - (112.0 / 210.0)) < 1e-12 &&
            abs(fRes.kTrapezoid - 0.535) < 1e-12

        val p8Ok = pRes.headerType == "COMPACT2" &&
            pRes.n == 10 &&
            pRes.sumP == 1430L &&
            pRes.counts.contentEquals(longArrayOf(6L, 3L, 1L)) &&
            pRes.grid11Counts.contentEquals(longArrayOf(10, 9, 8, 8, 7, 6, 5, 3, 1, 0, 0)) &&
            abs(pRes.kUniform - (57.0 / 110.0)) < 1e-12 &&
            abs(pRes.kTrapezoid - 0.52) < 1e-12

        return floatOk && p8Ok
    }
}

class OfflineLogCache(private val cacheFile: File) {
    fun appendLine(line: String) {
        val validated = AutonomyKernel.parseLogLine(line)
        cacheFile.parentFile?.mkdirs()
        cacheFile.appendText(validated.toCanonicalLine() + "\n")
    }

    fun loadAll(): List<MicroLogRecord> {
        if (!cacheFile.exists()) return emptyList()
        return cacheFile.readLines()
            .map { it.trimEnd('\r') }
            .filter { it.isNotEmpty() }
            .mapNotNull { runCatching { AutonomyKernel.parseLogLine(it) }.getOrNull() }
    }
}
