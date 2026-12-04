import SwiftUI
import UniformTypeIdentifiers

@MainActor
public final class AutonomyDashboardViewModel: ObservableObject {
    @Published public var records: [MicroLogRecord] = []
    @Published public var activeP8Result: P8Result?
    @Published public var activeLogLine: String = ""
    @Published public var statusMessage: String = "Offline Reference Ready"
    @Published public var isSyncing: Bool = false
    @Published public var errorMessage: String?

    private let client: AM1LocalClient
    private let cacheStore: OfflineSummaryStore

    public init(
        client: AM1LocalClient = AM1LocalClient(),
        cacheStore: OfflineSummaryStore = OfflineSummaryStore()
    ) {
        self.client = client
        self.cacheStore = cacheStore
        loadInitialState()
    }

    public func loadInitialState() {
        let cached = cacheStore.loadCachedSummaries()
        if !cached.isEmpty {
            records = cached
            if let last = cached.last {
                statusMessage = "Loaded \(cached.count) cached sessions (\(last.ses))"
            }
        } else {
            loadDefaultFixtures()
        }

        if let summary = cacheStore.loadLatestSummary() {
            activeP8Result = summary.p8
            activeLogLine = summary.microLog
        } else {
            loadCanonicalDemoP8()
        }
    }

    private func loadDefaultFixtures() {
        let sampleLines = [
            "PAT=subj07;SES=week1_day1;TYPE=knee_gait;N=160;M=0.52;G=0.45;VG=0.12;K=0.47",
            "PAT=subj07;SES=week2_day1;TYPE=knee_gait;N=172;M=0.60;G=0.55;VG=0.17;K=0.54",
            "PAT=subj07;SES=week3_day2;TYPE=knee_gait;N=184;M=0.68;G=0.64;VG=0.21;K=0.61",
            "PAT=golden10;SES=vector_v1;TYPE=canonical_check;N=10;M=0.56;G=0.30;VG=0.10;K=0.52"
        ]
        records = sampleLines.compactMap { try? AutonomyKernel.parseLogLine($0) }
        try? cacheStore.saveSummaries(records)
    }

    private func loadCanonicalDemoP8() {
        let golden10: [UInt8] = [0x0A, 0x00, 51, 102, 128, 166, 179, 204, 230, 26, 153, 191]
        if let res = try? AutonomyKernel.evalP8(data: Data(golden10)) {
            activeP8Result = res
            activeLogLine = (try? AutonomyKernel.formatLogLine(
                pat: "golden10",
                ses: "vector_v1",
                type: "canonical_check",
                p8: res
            )) ?? ""
        }
    }

    public func syncFromAM1() async {
        isSyncing = true
        errorMessage = nil
        defer { isSyncing = false }

        do {
            async let summaryTask = client.fetchLatestSummary()
            async let logsTask = client.fetchSessionLogLines()
            let (summary, fetchedLogs) = try await (summaryTask, logsTask)
            activeP8Result = summary.p8
            activeLogLine = summary.microLog
            if !fetchedLogs.isEmpty {
                records = fetchedLogs
                try? cacheStore.saveSummaries(fetchedLogs)
            }
            try? cacheStore.saveLatestSummary(summary)
            statusMessage = "Synced with http://am1.local/api"
        } catch {
            let cached = cacheStore.loadCachedSummaries()
            if !cached.isEmpty {
                records = cached
            }
            statusMessage = "Offline Cache Active (am1.local unreachable)"
            errorMessage = error.localizedDescription
        }
    }

    public func handleFileImport(_ result: Result<[URL], Error>) {
        errorMessage = nil
        switch result {
        case .failure(let error):
            errorMessage = error.localizedDescription
        case .success(let urls):
            guard let url = urls.first else { return }
            do {
                let imported = try P8DocumentImporter.importFile(at: url)
                switch imported {
                case .p8(let filename, let p8Res, let microLog):
                    activeP8Result = p8Res
                    activeLogLine = microLog
                    if let parsed = try? AutonomyKernel.parseLogLine(microLog) {
                        records.append(parsed)
                        try? cacheStore.saveSummaries(records)
                    }
                    statusMessage = "Imported .P8: \(filename) (N=\(p8Res.n), \(p8Res.headerType))"
                case .log(let filename, let importedRecords):
                    records = importedRecords
                    try? cacheStore.saveSummaries(importedRecords)
                    statusMessage = "Imported .LOG: \(filename) (\(importedRecords.count) lines)"
                }
            } catch {
                errorMessage = error.localizedDescription
            }
        }
    }
}

public struct AutonomyDashboardView: View {
    @StateObject private var viewModel = AutonomyDashboardViewModel()
    @State private var isImporterPresented = false

    public init() {}

    private var latestRecord: MicroLogRecord? {
        viewModel.records.last
    }

    private var coverageK: Double {
        viewModel.activeP8Result?.kUniform ?? latestRecord?.k ?? 0.0
    }

    private var meanM: Double {
        viewModel.activeP8Result?.meanP ?? latestRecord?.m ?? 0.0
    }

    private var goodG: Double {
        if let p8 = viewModel.activeP8Result, p8.fractions.count > 1 {
            return p8.fractions[1]
        }
        return latestRecord?.g ?? 0.0
    }

    private var veryGoodVG: Double {
        if let p8 = viewModel.activeP8Result, p8.fractions.count > 2 {
            return p8.fractions[2]
        }
        return latestRecord?.vg ?? 0.0
    }

    public var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    constitutionalBanner

                    HStack(spacing: 12) {
                        Button {
                            Task { await viewModel.syncFromAM1() }
                        } label: {
                            Label(
                                viewModel.isSyncing ? "Syncing AM-1..." : "Sync am1.local",
                                systemImage: "wifi"
                            )
                            .frame(maxWidth: .infinity, minHeight: 44)
                        }
                        .buttonStyle(.borderedProminent)

                        Button {
                            isImporterPresented = true
                        } label: {
                            Label("Import .P8 / .LOG", systemImage: "square.and.arrow.down")
                                .frame(maxWidth: .infinity, minHeight: 44)
                        }
                        .buttonStyle(.bordered)
                    }

                    Text(viewModel.statusMessage)
                        .font(.footnote)
                        .foregroundStyle(.secondary)

                    if let err = viewModel.errorMessage {
                        Text(err)
                            .font(.footnote)
                            .foregroundStyle(.orange)
                    }

                    donutAndGaugeCard
                    trendChartCard

                    if !viewModel.activeLogLine.isEmpty {
                        VStack(alignment: .leading, spacing: 6) {
                            Text("Micro-Summary (.LOG)")
                                .font(.headline)
                            Text(viewModel.activeLogLine)
                                .font(.system(.caption, design: .monospaced))
                                .textSelection(.enabled)
                                .padding(10)
                                .frame(maxWidth: .infinity, alignment: .leading)
                                .background(Color.secondary.opacity(0.12))
                                .clipShape(RoundedRectangle(cornerRadius: 8))
                        }
                    }
                }
                .padding()
            }
            .navigationTitle("Zoe Swellmark iOS")
            .fileImporter(
                isPresented: $isImporterPresented,
                allowedContentTypes: [.data, .plainText],
                allowsMultipleSelection: false
            ) { result in
                viewModel.handleFileImport(result)
            }
        }
    }

    private var constitutionalBanner: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text("NON-CLINICAL RESEARCH INSTRUMENTATION ONLY")
                .font(.caption.weight(.bold))
            Text("advisory_only=True | clinical_action_authorized=False | cure_claim=False | wet_lab_validation_required=True | sentience_claimed=False | zoe_clone_claimed=False | l5_agi_qualified=False")
                .font(.caption2)
                .foregroundStyle(.secondary)
        }
        .padding(12)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color.blue.opacity(0.10))
        .overlay(
            RoundedRectangle(cornerRadius: 10)
                .stroke(Color.blue.opacity(0.35), lineWidth: 1)
        )
        .clipShape(RoundedRectangle(cornerRadius: 10))
    }

    private var donutAndGaugeCard: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text("Swellmark Coverage & Threshold Gauges")
                .font(.headline)

            HStack(spacing: 20) {
                ZStack {
                    Circle()
                        .stroke(Color.secondary.opacity(0.2), lineWidth: 16)
                    Circle()
                        .trim(from: 0, to: CGFloat(max(0.0, min(1.0, coverageK))))
                        .stroke(Color.teal, style: StrokeStyle(lineWidth: 16, lineCap: .round))
                        .rotationEffect(.degrees(-90))
                    VStack(spacing: 2) {
                        Text(String(format: "%.2f", coverageK))
                            .font(.title2.monospacedDigit().weight(.bold))
                        Text("K_uniform")
                            .font(.caption2)
                            .foregroundStyle(.secondary)
                    }
                }
                .frame(width: 112, height: 112)

                VStack(alignment: .leading, spacing: 10) {
                    gaugeBar(title: "Mean M", value: meanM, color: .blue)
                    gaugeBar(title: "Good G (>179 / 0.70)", value: goodG, color: .green)
                    gaugeBar(title: "Very Good VG (>217 / 0.85)", value: veryGoodVG, color: .indigo)
                }
            }

            if let p8 = viewModel.activeP8Result {
                Text("N=\(p8.n) | Header=\(p8.headerType) | sum_p=\(p8.sumP) | K_trapezoid=\(String(format: "%.4f", p8.kTrapezoid))")
                    .font(.caption.monospacedDigit())
                    .foregroundStyle(.secondary)
            }
        }
        .padding()
        .background(Color.secondary.opacity(0.08))
        .clipShape(RoundedRectangle(cornerRadius: 12))
    }

    private func gaugeBar(title: String, value: Double, color: Color) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack {
                Text(title)
                    .font(.caption)
                Spacer()
                Text(String(format: "%.0f%%", value * 100.0))
                    .font(.caption.monospacedDigit().weight(.semibold))
            }
            GeometryReader { geo in
                ZStack(alignment: .leading) {
                    Capsule().fill(Color.secondary.opacity(0.2))
                    Capsule()
                        .fill(color)
                        .frame(width: geo.size.width * CGFloat(max(0.0, min(1.0, value))))
                }
            }
            .frame(height: 8)
        }
    }

    private var trendChartCard: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("Session Trend (K_uniform & Good G)")
                .font(.headline)

            if viewModel.records.isEmpty {
                Text("No session records cached yet.")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            } else {
                GeometryReader { geo in
                    let recs = viewModel.records
                    let w = geo.size.width
                    let h = geo.size.height

                    ZStack {
                        RoundedRectangle(cornerRadius: 8)
                            .stroke(Color.secondary.opacity(0.25), lineWidth: 1)

                        trendPolyline(values: recs.map(\.k), width: w, height: h)
                            .stroke(Color.teal, lineWidth: 2.5)

                        trendPolyline(values: recs.map(\.g), width: w, height: h)
                            .stroke(Color.green.opacity(0.85), style: StrokeStyle(lineWidth: 2, dash: [4, 3]))
                    }
                }
                .frame(height: 120)

                HStack {
                    Text("Records: \(viewModel.records.count)")
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                    Spacer()
                    Text("Solid: K | Dashed: G")
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                }
            }
        }
        .padding()
        .background(Color.secondary.opacity(0.08))
        .clipShape(RoundedRectangle(cornerRadius: 12))
    }

    private func trendPolyline(values: [Double], width: CGFloat, height: CGFloat) -> Path {
        var path = Path()
        guard !values.isEmpty else { return path }
        let pad: CGFloat = 10
        let usableW = max(1, width - 2 * pad)
        let usableH = max(1, height - 2 * pad)

        for (idx, val) in values.enumerated() {
            let x = values.count == 1
                ? width / 2
                : pad + usableW * (CGFloat(idx) / CGFloat(values.count - 1))
            let clamped = CGFloat(max(0.0, min(1.0, val)))
            let y = pad + usableH * (1.0 - clamped)
            if idx == 0 {
                path.move(to: CGPoint(x: x, y: y))
            } else {
                path.addLine(to: CGPoint(x: x, y: y))
            }
        }
        return path
    }
}
