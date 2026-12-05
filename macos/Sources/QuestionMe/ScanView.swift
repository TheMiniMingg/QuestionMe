import QuestionMeCore
import SwiftUI

/// Scan (Watching › Scan…): everything QuestionMe can see, grouped, each with whether it is
/// watched already and about what one of its reviews costs; tick what to watch. Scanning
/// makes no model call and changes nothing (`questionme scan --json`); Watch runs
/// `questionme scan --watch` for each ticked one, which lets QuestionMe read it first when
/// it could not (as Add does).
struct ScanSheet: View {
    @EnvironmentObject var model: AppModel
    @Environment(\.dismiss) private var dismiss
    /// Drawn from this report instead of scanning (`--snapshots`).
    var preset: ScanReport?
    @State private var report: ScanReport?
    @State private var problem: String?
    @State private var scanning = false
    @State private var picked: Set<String> = []
    @State private var offline = false
    @State private var working = false
    /// Counts scans started, so only the newest one's answer is shown (switching Only this
    /// Mac twice quickly starts two).
    @State private var loads = 0

    init(preset: ScanReport? = nil, ticked: Set<String> = []) {
        self.preset = preset
        _report = State(initialValue: preset)
        _picked = State(initialValue: ticked)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(alignment: .firstTextBaseline) {
                Text(tr("What QuestionMe can see")).font(.title2.weight(.semibold))
                Spacer()
                Toggle(tr("Only this Mac"), isOn: $offline)
                    .toggleStyle(.checkbox)
                    .help(tr("Ask no website or service: list only what is on this Mac and in your settings."))
                    .onChange(of: offline) { _ in Task { await load() } }
                    .disabled(scanning)
                Button {
                    Task { await load() }
                } label: {
                    Label(tr("Scan again"), systemImage: "arrow.clockwise")
                }
                .disabled(scanning)
            }
            Text(tr("This scan made no model call and changed nothing. Tick what QuestionMe should watch: a quick review when it changes, and a deeper one on Saturdays."))
                .foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)
            content
                .frame(maxWidth: .infinity, maxHeight: .infinity)
            if let problem, report != nil {
                Label(problem, systemImage: "exclamationmark.triangle")
                    .foregroundStyle(.orange)
                    .fixedSize(horizontal: false, vertical: true)
                    .textSelection(.enabled)
            }
            HStack(alignment: .center) {
                if let report, !chosen.isEmpty {
                    VStack(alignment: .leading, spacing: 2) {
                        Text(report.pickedNote(chosen, warn: false))
                        ForEach(report.warnings(chosen), id: \.self) { warning in
                            Label(warning, systemImage: "exclamationmark.triangle")
                                .foregroundStyle(.orange)
                        }
                    }
                    .font(.callout)
                    .fixedSize(horizontal: false, vertical: true)
                }
                Spacer()
                if working { ProgressView().controlSize(.small) }
                Button(tr("Cancel")) { dismiss() }
                    .keyboardShortcut(.cancelAction)
                Button(watchTitle) { Task { await watch() } }
                    .keyboardShortcut(.defaultAction)
                    .disabled(chosen.isEmpty || working || scanning)
            }
        }
        .padding(24)
        .frame(width: 680, height: 640)
        .task {
            if let preset {
                report = preset
            } else if report == nil {
                await load()
            }
        }
    }

    @ViewBuilder private var content: some View {
        if scanning && report == nil {
            VStack(spacing: 10) {
                ProgressView()
                Text(tr("Looking at what QuestionMe may read…")).foregroundStyle(.secondary)
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
        } else if let report {
            if report.groups.isEmpty {
                VStack(alignment: .leading, spacing: 8) {
                    Text(tr("QuestionMe may read nothing yet."))
                        .font(.headline)
                    Text(tr("Add a folder, a GitHub repository or a web page with Review something…, then scan again."))
                        .foregroundStyle(.secondary)
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
            } else {
                Form {
                    ForEach(report.groups) { group in
                        Section {
                            ForEach(group.items) { item in
                                ScanRow(item: item, picked: binding(item))
                            }
                            if let error = group.error {
                                Label(tr("Could not read the list: {error}", ["error": error]), systemImage: "exclamationmark.triangle")
                                    .font(.caption)
                                    .foregroundStyle(.orange)
                                    .textSelection(.enabled)
                            }
                            if let more = group.more, more > 0 {
                                Text(tr("…and {count} more not shown", ["count": String(more)]))
                                    .font(.caption)
                                    .foregroundStyle(.secondary)
                            }
                        } header: {
                            HStack {
                                Text(ScanReport.title(group.id))
                                Spacer()
                                let open = group.items.filter(\.pickable)
                                if open.count > 1 {
                                    let all = open.allSatisfy { picked.contains($0.locator) }
                                    Button(all ? tr("Untick all") : tr("Tick all")) {
                                        for item in open {
                                            if all { picked.remove(item.locator) } else { picked.insert(item.locator) }
                                        }
                                    }
                                    .buttonStyle(.link)
                                    .font(.caption)
                                }
                            }
                        } footer: {
                            if let note = ScanReport.footer(group) {
                                Text(note).font(.caption).foregroundStyle(.secondary)
                            }
                        }
                    }
                    Section {
                        Text(tr("A watched item gets a quick review when it changes and a deeper one on Saturdays. Changes are noticed from its first review: the Saturday one, or Review now on its row.") + " " + report.costsNote)
                            .font(.caption)
                            .foregroundStyle(.secondary)
                            .fixedSize(horizontal: false, vertical: true)
                    }
                }
                .formStyle(.grouped)
                .overlay(alignment: .top) {
                    if scanning { ProgressView().controlSize(.small).padding(6) }
                }
            }
        } else {
            VStack(alignment: .leading, spacing: 10) {
                Label(problem ?? tr("The scan did not finish."), systemImage: "exclamationmark.triangle")
                    .foregroundStyle(.orange)
                    .textSelection(.enabled)
                    .fixedSize(horizontal: false, vertical: true)
                Button(tr("Try again")) { Task { await load() } }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        }
    }

    /// The ticked rows, in the order shown (the scan may have changed under the ticks).
    private var chosen: [ScanReport.Item] {
        (report?.pickable ?? []).filter { picked.contains($0.locator) }
    }

    private var watchTitle: String {
        chosen.count <= 1 ? tr("Watch") : tr("Watch {count}", ["count": String(chosen.count)])
    }

    private func binding(_ item: ScanReport.Item) -> Binding<Bool> {
        Binding(
            get: { picked.contains(item.locator) },
            set: { on in
                if on { picked.insert(item.locator) } else { picked.remove(item.locator) }
            }
        )
    }

    private func load() async {
        loads += 1
        let mine = loads
        scanning = true
        let (found, error) = await model.scan(offline: offline)
        guard mine == loads else { return }  // a newer scan was started meanwhile
        scanning = false
        if let found {
            report = found
            problem = nil
            // Keep only ticks on rows that can still be ticked.
            picked = picked.intersection(Set(found.pickable.map(\.locator)))
        } else {
            problem = error
        }
    }

    private func watch() async {
        working = true
        let error = await model.watchPicks(chosen.map(\.locator))
        working = false
        guard let error else {
            dismiss()
            return
        }
        // Some may have been watched: scan again so they show as watched, then say why the
        // rest were not.
        await load()
        problem = error
    }
}

/// One row of the scan: a tick box (or why there is none), its name, what and where it is,
/// its state, and about what a review of it costs.
struct ScanRow: View {
    let item: ScanReport.Item
    @Binding var picked: Bool

    var body: some View {
        HStack(alignment: .top, spacing: 10) {
            if item.pickable {
                Toggle(isOn: $picked) { EmptyView() }
                    .toggleStyle(.checkbox)
                    .labelsHidden()
                    .padding(.top, 1)
                    .accessibilityLabel(Text(verbatim: item.name))
            } else {
                Image(systemName: item.state == "watched" ? "checkmark.circle.fill" : "info.circle")
                    .foregroundStyle(item.state == "watched" ? Color.green : Color.secondary)
                    .frame(width: 16)
                    .padding(.top, 1)
                    .help(item.state == "watched" ? tr("Watched already: change it on its row in Watching") : "")
            }
            Image(systemName: icon)
                .foregroundStyle(.secondary)
                .frame(width: 18)
                .padding(.top, 1)
            VStack(alignment: .leading, spacing: 2) {
                Text(verbatim: item.name).font(.body.weight(.semibold))
                Text(ScanReport.detail(item))
                    .font(.caption)
                    .foregroundStyle(item.allowed ? .secondary : Color.orange)
                    .lineLimit(2)
                    .truncationMode(.middle)
                if let cost = ScanReport.cost(item) {
                    Text(cost).font(.caption).foregroundStyle(.secondary)
                }
            }
            // A click on the words ticks too; the box handles its own clicks.
            .contentShape(Rectangle())
            .onTapGesture { if item.pickable { picked.toggle() } }
            Spacer(minLength: 0)
        }
        .padding(.vertical, 2)
    }

    private var icon: String {
        switch item.kind {
        case "github": return "chevron.left.forwardslash.chevron.right"
        case "web": return "globe"
        case "folder", "git": return "folder"
        case "file": return "doc"
        case "pick": return "star"
        case "position": return "chart.line.uptrend.xyaxis"
        case "engine": return "gearshape.2"
        case "trades": return "arrow.left.arrow.right"
        default: return "server.rack"
        }
    }
}
