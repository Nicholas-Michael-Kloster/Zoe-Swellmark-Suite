import Foundation

public enum KernelError: Error, LocalizedError, Equatable {
    case invalidInput(String)
    case invalidP8Header(String)
    case invalidLogLine(String)
    case piiViolation(String)
    case networkError(String)

    public var errorDescription: String? {
        switch self {
        case .invalidInput(let msg): return "Invalid input: \(msg)"
        case .invalidP8Header(let msg): return "Invalid .P8 header: \(msg)"
        case .invalidLogLine(let msg): return "Invalid .LOG line: \(msg)"
        case .piiViolation(let msg): return "PII firewall rejection: \(msg)"
        case .networkError(let msg): return "Local AM-1 network error: \(msg)"
        }
    }
}

public struct ConstitutionalGuardrails: Codable, Equatable, Sendable {
    public let advisoryOnly: Bool
    public let clinicalActionAuthorized: Bool
    public let cureClaim: Bool
    public let wetLabValidationRequired: Bool
    public let sentienceClaimed: Bool
    public let zoeCloneClaimed: Bool
    public let l5AgiQualified: Bool

    public static let canonical = ConstitutionalGuardrails(
        advisoryOnly: true,
        clinicalActionAuthorized: false,
        cureClaim: false,
        wetLabValidationRequired: true,
        sentienceClaimed: false,
        zoeCloneClaimed: false,
        l5AgiQualified: false
    )

    enum CodingKeys: String, CodingKey {
        case advisoryOnly = "advisory_only"
        case clinicalActionAuthorized = "clinical_action_authorized"
        case cureClaim = "cure_claim"
        case wetLabValidationRequired = "wet_lab_validation_required"
        case sentienceClaimed = "sentience_claimed"
        case zoeCloneClaimed = "zoe_clone_claimed"
        case l5AgiQualified = "l5_agi_qualified"
    }
}

public struct P8Result: Codable, Equatable, Sendable {
    public let headerType: String
    public let n: Int
    public let sumP: UInt64
    public let meanP: Double
    public let thresholds: [UInt8]
    public let counts: [UInt64]
    public let fractions: [Double]
    public let grid11Counts: [UInt64]
    public let kUniform: Double
    public let kTrapezoid: Double

    enum CodingKeys: String, CodingKey {
        case headerType = "header_type"
        case n
        case sumP = "sum_p"
        case meanP = "mean_p"
        case thresholds
        case counts
        case fractions
        case grid11Counts = "grid_11_counts"
        case kUniform = "K_uniform"
        case kTrapezoid = "K_trapezoid"
    }
}

public struct FloatResult: Codable, Equatable, Sendable {
    public let n: Int
    public let meanP: Double
    public let taus: [Double]
    public let aCounts: [UInt64]
    public let aFractions: [Double]
    public let grid21Counts: [UInt64]
    public let kUniform: Double
    public let kTrapezoid: Double

    enum CodingKeys: String, CodingKey {
        case n
        case meanP = "mean_p"
        case taus
        case aCounts = "A_counts"
        case aFractions = "A_fractions"
        case grid21Counts = "grid_21_counts"
        case kUniform = "K_uniform"
        case kTrapezoid = "K_trapezoid"
    }
}

public struct MicroLogRecord: Codable, Equatable, Identifiable, Sendable {
    public let pat: String
    public let ses: String
    public let type: String
    public let n: Int
    public let m: Double
    public let g: Double
    public let vg: Double
    public let k: Double

    public var id: String { "\(pat)|\(ses)|\(type)|\(n)" }

    enum CodingKeys: String, CodingKey {
        case pat = "PAT"
        case ses = "SES"
        case type = "TYPE"
        case n = "N"
        case m = "M"
        case g = "G"
        case vg = "VG"
        case k = "K"
    }
}

public struct UniversalKernelSummary: Codable, Equatable, Sendable {
    public let schemaVersion: String
    public let brand: String
    public let constitutional: ConstitutionalGuardrails
    public let session: SessionMetadata
    public let p8: P8Result
    public let microLog: String

    public struct SessionMetadata: Codable, Equatable, Sendable {
        public let pat: String
        public let ses: String
        public let type: String

        enum CodingKeys: String, CodingKey {
            case pat = "PAT"
            case ses = "SES"
            case type = "TYPE"
        }
    }

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version"
        case brand
        case constitutional
        case session
        case p8
        case microLog = "micro_log"
    }
}

public struct AutonomyKernel {
    public static let schemaVersion = "zoe.swellmark.universal_kernel.v1"
    public static let brand = "Zoe Swellmark Universal Autonomy Kernel"

    public static let thresholds: [UInt8] = [128, 179, 217]
    public static let defaultThresholds: [UInt8] = [128, 179, 217]
    public static let grid11: [UInt8] = [0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255]
    public static let defaultTaus: [Double] = [0.5, 0.7, 0.85]
    public static let maxP8Samples: Int = 1_048_576

    private static let p8afMagic: [UInt8] = [0x50, 0x38, 0x41, 0x46] // "P8AF"
    private static let forbiddenPiiKeys: Set<String> = [
        "NAME", "FIRST_NAME", "LAST_NAME", "FULL_NAME",
        "MRN", "DOB", "SSN", "EMAIL", "PHONE", "ADDRESS", "PATIENT_NAME"
    ]

    public init() {}

    // MARK: - Quantization

    public static func quantizeU8(_ p: Double) throws -> UInt8 {
        guard p.isFinite, p >= 0.0, p <= 1.0 else {
            throw KernelError.invalidInput("Probability must be finite in [0.0, 1.0]")
        }
        let scaled = Int(floor(p * 255.0 + 0.5))
        return UInt8(max(0, min(255, scaled)))
    }

    // MARK: - .P8 Binary Encode & Decode

    public static func decodeP8(_ data: Data) throws -> (headerType: String, payload: [UInt8]) {
        let bytes = [UInt8](data)
        if bytes.count >= 16 && Array(bytes[0..<4]) == p8afMagic {
            let version = UInt16(bytes[4]) | (UInt16(bytes[5]) << 8)
            let flags = UInt16(bytes[6]) | (UInt16(bytes[7]) << 8)
            let n = UInt32(bytes[8])
                | (UInt32(bytes[9]) << 8)
                | (UInt32(bytes[10]) << 16)
                | (UInt32(bytes[11]) << 24)
            let reserved = UInt32(bytes[12])
                | (UInt32(bytes[13]) << 8)
                | (UInt32(bytes[14]) << 16)
                | (UInt32(bytes[15]) << 24)

            guard version == 1 else {
                throw KernelError.invalidP8Header("P8AF version must equal 1")
            }
            guard flags == 0 else {
                throw KernelError.invalidP8Header("P8AF flags must equal 0")
            }
            guard reserved == 0 else {
                throw KernelError.invalidP8Header("P8AF reserved must equal 0")
            }
            guard n <= UInt32(maxP8Samples) else {
                throw KernelError.invalidP8Header("P8AF N exceeds 1048576")
            }
            guard bytes.count == 16 + Int(n) else {
                throw KernelError.invalidP8Header("P8AF byte length mismatch")
            }
            return ("P8AF", Array(bytes[16..<bytes.count]))
        }

        guard bytes.count >= 2 else {
            throw KernelError.invalidP8Header("COMPACT2 buffer shorter than 2 bytes")
        }
        let n = Int(UInt16(bytes[0]) | (UInt16(bytes[1]) << 8))
        guard bytes.count == 2 + n else {
            throw KernelError.invalidP8Header("COMPACT2 byte length mismatch")
        }
        return ("COMPACT2", Array(bytes[2..<bytes.count]))
    }

    public static func encodeP8Compact(_ payload: [UInt8]) throws -> Data {
        guard payload.count <= 65535 else {
            throw KernelError.invalidP8Header("COMPACT2 supports N <= 65535")
        }
        if payload.count == 14416 && payload.count >= 2 && payload[0] == 65 && payload[1] == 70 {
            throw KernelError.invalidP8Header("Payload triggers P8AF magic collision; use P8AF")
        }
        var out = Data(capacity: 2 + payload.count)
        let n = UInt16(payload.count)
        out.append(UInt8(n & 0xFF))
        out.append(UInt8((n >> 8) & 0xFF))
        out.append(contentsOf: payload)
        return out
    }

    public static func encodeP8AF(_ payload: [UInt8]) throws -> Data {
        guard payload.count <= maxP8Samples else {
            throw KernelError.invalidP8Header("P8AF supports N <= 1048576")
        }
        var out = Data(capacity: 16 + payload.count)
        out.append(contentsOf: p8afMagic)
        out.append(contentsOf: [0x01, 0x00]) // version = 1
        out.append(contentsOf: [0x00, 0x00]) // flags = 0
        let n = UInt32(payload.count)
        out.append(UInt8(n & 0xFF))
        out.append(UInt8((n >> 8) & 0xFF))
        out.append(UInt8((n >> 16) & 0xFF))
        out.append(UInt8((n >> 24) & 0xFF))
        out.append(contentsOf: [0x00, 0x00, 0x00, 0x00]) // reserved = 0
        out.append(contentsOf: payload)
        return out
    }

    public static func encodeP8Auto(_ payload: [UInt8]) throws -> Data {
        if payload.count > 65535 || (payload.count == 14416 && payload.count >= 2 && payload[0] == 65 && payload[1] == 70) {
            return try encodeP8AF(payload)
        }
        return try encodeP8Compact(payload)
    }

    // MARK: - .P8 Byte Evaluation (Exact UInt64 / Double)

    public static func evalP8(data: Data, thresholds: [UInt8] = [128, 179, 217]) throws -> P8Result {
        let (headerType, payload) = try decodeP8(data)
        return evalP8Payload(headerType: headerType, payload: payload, thresholds: thresholds)
    }

    public static func evalP8Payload(
        headerType: String = "RAW",
        payload: [UInt8],
        thresholds: [UInt8] = [128, 179, 217]
    ) -> P8Result {
        let n = payload.count
        if n == 0 {
            return P8Result(
                headerType: headerType,
                n: 0,
                sumP: 0,
                meanP: 0.0,
                thresholds: thresholds,
                counts: Array(repeating: 0, count: thresholds.count),
                fractions: Array(repeating: 0.0, count: thresholds.count),
                grid11Counts: Array(repeating: 0, count: 11),
                kUniform: 0.0,
                kTrapezoid: 0.0
            )
        }

        var sumP: UInt64 = 0
        var counts = Array(repeating: UInt64(0), count: thresholds.count)
        var grid11Counts = Array(repeating: UInt64(0), count: 11)

        for byte in payload {
            sumP &+= UInt64(byte)
            for (idx, thresh) in thresholds.enumerated() {
                if byte > thresh {
                    counts[idx] &+= 1
                }
            }
            for (k, gThresh) in grid11.enumerated() {
                if byte > gThresh {
                    grid11Counts[k] &+= 1
                }
            }
        }

        let nDouble = Double(n)
        let meanP = Double(sumP) / (255.0 * nDouble)
        let fractions = counts.map { Double($0) / nDouble }

        var gridSum: UInt64 = 0
        for c in grid11Counts {
            gridSum &+= c
        }
        let kUniform = Double(gridSum) / (11.0 * nDouble)

        var interiorSum: UInt64 = 0
        for k in 1...9 {
            interiorSum &+= grid11Counts[k]
        }
        let kTrapezoid = (Double(grid11Counts[0]) * 0.5 + Double(interiorSum) + Double(grid11Counts[10]) * 0.5) / (10.0 * nDouble)

        return P8Result(
            headerType: headerType,
            n: n,
            sumP: sumP,
            meanP: meanP,
            thresholds: thresholds,
            counts: counts,
            fractions: fractions,
            grid11Counts: grid11Counts,
            kUniform: kUniform,
            kTrapezoid: kTrapezoid
        )
    }

    // MARK: - Canonical Float API (21-point grid)

    public static func autonomyKernel(
        pValues: [Double],
        taus: [Double] = [0.5, 0.7, 0.85]
    ) throws -> FloatResult {
        guard !taus.isEmpty else {
            throw KernelError.invalidInput("taus must not be empty")
        }
        for p in pValues {
            guard p.isFinite, p >= 0.0, p <= 1.0 else {
                throw KernelError.invalidInput("pValues entries must be finite in [0.0, 1.0]")
            }
        }
        for tau in taus {
            guard tau.isFinite, tau >= 0.0, tau <= 1.0 else {
                throw KernelError.invalidInput("taus entries must be finite in [0.0, 1.0]")
            }
        }

        let n = pValues.count
        if n == 0 {
            return FloatResult(
                n: 0,
                meanP: 0.0,
                taus: taus,
                aCounts: Array(repeating: 0, count: taus.count),
                aFractions: Array(repeating: 0.0, count: taus.count),
                grid21Counts: Array(repeating: 0, count: 21),
                kUniform: 0.0,
                kTrapezoid: 0.0
            )
        }

        // Strict left-to-right IEEE-754 summation
        var sumP = 0.0
        for p in pValues {
            sumP += p
        }
        let nDouble = Double(n)
        let meanP = sumP / nDouble

        var aCounts = Array(repeating: UInt64(0), count: taus.count)
        for (m, tau) in taus.enumerated() {
            var cnt: UInt64 = 0
            for p in pValues {
                if p > tau {
                    cnt &+= 1
                }
            }
            aCounts[m] = cnt
        }
        let aFractions = aCounts.map { Double($0) / nDouble }

        var grid21Counts = Array(repeating: UInt64(0), count: 21)
        var grid21Sum: UInt64 = 0
        for i in 0..<21 {
            let tauGrid = Double(i) / 20.0
            var cnt: UInt64 = 0
            for p in pValues {
                if p > tauGrid {
                    cnt &+= 1
                }
            }
            grid21Counts[i] = cnt
            grid21Sum &+= cnt
        }

        let kUniform = Double(grid21Sum) / (21.0 * nDouble)
        var interiorSum: UInt64 = 0
        for i in 1...19 {
            interiorSum &+= grid21Counts[i]
        }
        let kTrapezoid = (Double(grid21Counts[0]) * 0.5 + Double(interiorSum) + Double(grid21Counts[20]) * 0.5) / (20.0 * nDouble)

        return FloatResult(
            n: n,
            meanP: meanP,
            taus: taus,
            aCounts: aCounts,
            aFractions: aFractions,
            grid21Counts: grid21Counts,
            kUniform: kUniform,
            kTrapezoid: kTrapezoid
        )
    }

    // MARK: - .LOG Micro-Summary Parser, Validator & Formatter

    public static func validateId(_ value: String, fieldName: String) throws {
        guard !value.isEmpty, value.count <= 64 else {
            throw KernelError.invalidLogLine("\(fieldName) length must be 1..64")
        }
        if value == "." || value == ".." {
            throw KernelError.invalidLogLine("\(fieldName) cannot be '.' or '..'")
        }
        for scalar in value.unicodeScalars {
            let v = scalar.value
            let isAlphaNum = (v >= 48 && v <= 57) || (v >= 65 && v <= 90) || (v >= 97 && v <= 122)
            let isAllowedPunct = (v == 95 || v == 46 || v == 45) // _ . -
            if !(isAlphaNum || isAllowedPunct) {
                throw KernelError.invalidLogLine("\(fieldName) contains disallowed character")
            }
        }
        let upper = value.uppercased()
        if upper.hasPrefix("MRN") {
            throw KernelError.piiViolation("\(fieldName) uses forbidden MRN prefix")
        }
        if value.range(of: #"\d{3}-\d{2}-\d{4}"#, options: .regularExpression) != nil {
            throw KernelError.piiViolation("\(fieldName) matches SSN-like pattern")
        }
    }

    public static func parseLogLine(_ line: String) throws -> MicroLogRecord {
        if line.contains("\n") || line.contains("\r") {
            throw KernelError.invalidLogLine("Embedded newline or carriage return is forbidden")
        }
        if line != line.trimmingCharacters(in: .whitespacesAndNewlines) || line.isEmpty {
            throw KernelError.invalidLogLine("Leading/trailing whitespace or empty line is forbidden")
        }
        let parts = line.split(separator: ";", omittingEmptySubsequences: false)
        guard parts.count == 8 else {
            throw KernelError.invalidLogLine("Expected exactly 8 semicolon-separated fields")
        }

        let expectedKeys = ["PAT", "SES", "TYPE", "N", "M", "G", "VG", "K"]
        var parsed: [String: String] = [:]

        for (idx, part) in parts.enumerated() {
            let kv = part.split(separator: "=", maxSplits: 1, omittingEmptySubsequences: false)
            guard kv.count == 2 else {
                throw KernelError.invalidLogLine("Malformed key=value token at index \(idx)")
            }
            let key = String(kv[0])
            let val = String(kv[1])
            if forbiddenPiiKeys.contains(key.uppercased()) {
                throw KernelError.piiViolation("Forbidden PII key '\(key)'")
            }
            guard key == expectedKeys[idx] else {
                throw KernelError.invalidLogLine("Expected key '\(expectedKeys[idx])' at position \(idx), got '\(key)'")
            }
            parsed[key] = val
        }

        let pat = parsed["PAT"]!
        let ses = parsed["SES"]!
        let type = parsed["TYPE"]!
        try validateId(pat, fieldName: "PAT")
        try validateId(ses, fieldName: "SES")
        try validateId(type, fieldName: "TYPE")

        let nStr = parsed["N"]!
        guard nStr.range(of: #"^(0|[1-9][0-9]*)$"#, options: .regularExpression) != nil,
              let n = Int(nStr), n >= 0, n <= maxP8Samples else {
            throw KernelError.invalidLogLine("Invalid integer N: '\(nStr)'")
        }

        func parseFrac(_ key: String) throws -> Double {
            let s = parsed[key]!
            guard s.range(of: #"^(0(\.[0-9]{1,6})?|1(\.0{1,6})?)$"#, options: .regularExpression) != nil,
                  let v = Double(s), v.isFinite, v >= 0.0, v <= 1.0 else {
                throw KernelError.invalidLogLine("Invalid fraction \(key): '\(s)'")
            }
            return v
        }

        let m = try parseFrac("M")
        let g = try parseFrac("G")
        let vg = try parseFrac("VG")
        let k = try parseFrac("K")

        if n == 0 && (m != 0.0 || g != 0.0 || vg != 0.0 || k != 0.0) {
            throw KernelError.invalidLogLine("When N == 0, M, G, VG, and K must all equal 0.0")
        }

        return MicroLogRecord(pat: pat, ses: ses, type: type, n: n, m: m, g: g, vg: vg, k: k)
    }

    public static func round2dp(_ value: Double) -> String {
        let pct = max(0, min(100, Int(floor(value * 100.0 + 0.5))))
        let whole = pct / 100
        let frac = pct % 100
        return String(format: "%d.%02d", whole, frac)
    }

    public static func formatLogLine(pat: String, ses: String, type: String, p8: P8Result) throws -> String {
        try validateId(pat, fieldName: "PAT")
        try validateId(ses, fieldName: "SES")
        try validateId(type, fieldName: "TYPE")
        guard p8.fractions.count >= 3 else {
            throw KernelError.invalidInput("P8Result requires at least 3 threshold fractions")
        }
        let m = round2dp(p8.meanP)
        let g = round2dp(p8.fractions[1])
        let vg = round2dp(p8.fractions[2])
        let k = round2dp(p8.kUniform)
        return "PAT=\(pat);SES=\(ses);TYPE=\(type);N=\(p8.n);M=\(m);G=\(g);VG=\(vg);K=\(k)"
    }

    // MARK: - Canonical 10-Value Self-Check

    public static func canonicalCheck() -> Bool {
        do {
            let pValues = [0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75]
            let fRes = try autonomyKernel(pValues: pValues, taus: defaultTaus)
            let p8Bytes: [UInt8] = [0x0A, 0x00, 51, 102, 128, 166, 179, 204, 230, 26, 153, 191]
            let pRes = try evalP8(data: Data(p8Bytes), thresholds: defaultThresholds)

            let floatOk = fRes.n == 10
                && fRes.aCounts == [6, 3, 1]
                && fRes.grid21Counts == [10, 10, 9, 9, 8, 8, 8, 8, 7, 7, 6, 6, 5, 4, 3, 2, 1, 1, 0, 0, 0]
                && abs(fRes.kUniform - (112.0 / 210.0)) < 1e-12
                && abs(fRes.kTrapezoid - 0.535) < 1e-12

            let p8Ok = pRes.headerType == "COMPACT2"
                && pRes.n == 10
                && pRes.sumP == 1430
                && pRes.counts == [6, 3, 1]
                && pRes.grid11Counts == [10, 9, 8, 8, 7, 6, 5, 3, 1, 0, 0]
                && abs(pRes.kUniform - (57.0 / 110.0)) < 1e-12
                && abs(pRes.kTrapezoid - 0.52) < 1e-12

            return floatOk && p8Ok
        } catch {
            return false
        }
    }
}

// MARK: - Local Wi-Fi AM-1 Client (http://am1.local/api/...)

public final class AM1LocalClient: Sendable {
    public let baseURL: URL
    private let session: URLSession

    public init(baseURL: URL = URL(string: "http://am1.local/api")!, session: URLSession = .shared) {
        self.baseURL = baseURL
        self.session = session
    }

    public func fetchLatestSummary() async throws -> UniversalKernelSummary {
        let url = baseURL.appendingPathComponent("summary/latest")
        let (data, response) = try await session.data(from: url)
        guard let http = response as? HTTPURLResponse, (200...299).contains(http.statusCode) else {
            throw KernelError.networkError("Unexpected HTTP status from \(url.absoluteString)")
        }
        return try JSONDecoder().decode(UniversalKernelSummary.self, from: data)
    }

    public func fetchSessionLogLines() async throws -> [MicroLogRecord] {
        let url = baseURL.appendingPathComponent("logs/sessions")
        let (data, response) = try await session.data(from: url)
        guard let http = response as? HTTPURLResponse, (200...299).contains(http.statusCode) else {
            throw KernelError.networkError("Unexpected HTTP status from \(url.absoluteString)")
        }
        guard let text = String(data: data, encoding: .utf8) else {
            throw KernelError.networkError("Non-UTF8 response from \(url.absoluteString)")
        }
        var out: [MicroLogRecord] = []
        for rawLine in text.components(separatedBy: .newlines) {
            let trimmed = rawLine.trimmingCharacters(in: CharacterSet(charactersIn: "\r"))
            if trimmed.isEmpty { continue }
            out.append(try AutonomyKernel.parseLogLine(trimmed))
        }
        return out
    }

    public func fetchP8Payload(sessionId: String) async throws -> P8Result {
        try AutonomyKernel.validateId(sessionId, fieldName: "SES")
        let url = baseURL.appendingPathComponent("p8/\(sessionId)")
        let (data, response) = try await session.data(from: url)
        guard let http = response as? HTTPURLResponse, (200...299).contains(http.statusCode) else {
            throw KernelError.networkError("Unexpected HTTP status from \(url.absoluteString)")
        }
        return try AutonomyKernel.evalP8(data: data)
    }
}

// MARK: - Offline Cache Store (FileManager + JSONDecoder)

public final class OfflineSummaryStore {
    private let fileManager: FileManager
    private let cacheDirectory: URL

    public init(fileManager: FileManager = .default, customDirectory: URL? = nil) {
        self.fileManager = fileManager
        if let customDirectory {
            self.cacheDirectory = customDirectory
        } else {
            let appSupport = fileManager.urls(for: .applicationSupportDirectory, in: .userDomainMask).first
                ?? fileManager.temporaryDirectory
            self.cacheDirectory = appSupport.appendingPathComponent("ZoeUniversalKernelCache", isDirectory: true)
        }
        try? fileManager.createDirectory(at: cacheDirectory, withIntermediateDirectories: true)
    }

    private var logsCacheURL: URL {
        cacheDirectory.appendingPathComponent("cached_sessions.json")
    }

    private var summaryCacheURL: URL {
        cacheDirectory.appendingPathComponent("cached_latest_summary.json")
    }

    public func saveSummaries(_ logs: [MicroLogRecord]) throws {
        let data = try JSONEncoder().encode(logs)
        try data.write(to: logsCacheURL, options: .atomic)
    }

    public func loadCachedSummaries() -> [MicroLogRecord] {
        guard let data = try? Data(contentsOf: logsCacheURL),
              let decoded = try? JSONDecoder().decode([MicroLogRecord].self, from: data) else {
            return []
        }
        return decoded
    }

    public func saveLatestSummary(_ summary: UniversalKernelSummary) throws {
        let data = try JSONEncoder().encode(summary)
        try data.write(to: summaryCacheURL, options: .atomic)
    }

    public func loadLatestSummary() -> UniversalKernelSummary? {
        guard let data = try? Data(contentsOf: summaryCacheURL),
              let decoded = try? JSONDecoder().decode(UniversalKernelSummary.self, from: data) else {
            return nil
        }
        return decoded
    }
}

// MARK: - Files / AirDrop .P8 & .LOG Importer

public enum ImportedKernelAsset {
    case p8(filename: String, result: P8Result, microLog: String)
    case log(filename: String, records: [MicroLogRecord])
}

public struct P8DocumentImporter {
    public init() {}

    public static func importFile(at url: URL) throws -> ImportedKernelAsset {
        let accessed = url.startAccessingSecurityScopedResource()
        defer {
            if accessed {
                url.stopAccessingSecurityScopedResource()
            }
        }

        let data = try Data(contentsOf: url)
        let ext = url.pathExtension.lowercased()
        let filename = url.lastPathComponent

        if ext == "p8" {
            let result = try AutonomyKernel.evalP8(data: data)
            let stem = url.deletingPathExtension().lastPathComponent
            let safeSes = stem.isEmpty ? "airdrop_import" : String(stem.prefix(64))
            let logLine = try AutonomyKernel.formatLogLine(
                pat: "import_01",
                ses: safeSes,
                type: "files_airdrop",
                p8: result
            )
            return .p8(filename: filename, result: result, microLog: logLine)
        } else if ext == "log" || ext == "txt" {
            guard let text = String(data: data, encoding: .utf8) else {
                throw KernelError.invalidLogLine("Imported .LOG file is not valid UTF-8")
            }
            var records: [MicroLogRecord] = []
            for rawLine in text.components(separatedBy: .newlines) {
                let cleaned = rawLine.trimmingCharacters(in: CharacterSet(charactersIn: "\r"))
                if cleaned.isEmpty { continue }
                records.append(try AutonomyKernel.parseLogLine(cleaned))
            }
            guard !records.isEmpty else {
                throw KernelError.invalidLogLine("Imported .LOG file contained zero records")
            }
            return .log(filename: filename, records: records)
        } else {
            // Auto-probe .P8 first when AirDrop omits or alters file extension
            if let result = try? AutonomyKernel.evalP8(data: data) {
                let logLine = try AutonomyKernel.formatLogLine(
                    pat: "import_01",
                    ses: "airdrop_probe",
                    type: "files_airdrop",
                    p8: result
                )
                return .p8(filename: filename, result: result, microLog: logLine)
            }
            throw KernelError.invalidInput("Unsupported file type '\(ext)'; expected .p8 or .log")
        }
    }
}
