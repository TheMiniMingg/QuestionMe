import AppKit
import QuestionMeCore
import SwiftUI

/// What QuestionMe looks at: your folders, repositories and pages (watched ones first),
/// each with Review now; and what background work runs on its own, with when.
struct WatchingView: View {
    @EnvironmentObject var model: AppModel
    @State private var showScan = false

    var body: some View {
        Form {
            Section {
                HStack(alignment: .top, spacing: 12) {
                    VStack(alignment: .leading, spacing: 4) {
                        Text(tr("Point QuestionMe at what you are working on")).font(.headline)
                        Text(tr("A folder, a GitHub repository or a web page. It reads it, never changes it, and asks what you may have missed."))
                            .font(.callout)
                            .foregroundStyle(.secondary)
                            .fixedSize(horizontal: false, vertical: true)
                    }
                    Spacer()
                    VStack(alignment: .trailing, spacing: 6) {
                        Button(tr("Review something…")) { model.showAdd = true }
                            .buttonStyle(.borderedProminent)
                            .controlSize(.large)
                        Button(tr("Scan…")) { showScan = true }
                            .controlSize(.large)
                            .disabled(model.busy != nil)
                            .help(tr("List everything QuestionMe can see, and tick what to watch. Scanning is free: it makes no model call."))
                    }
                }
                .padding(.vertical, 4)
                if model.noTopicsYet {
                    NoTopicsNote()
                }
            }
            Section {
                if targets.isEmpty {
                    Text(tr("Nothing yet. Add a folder, a GitHub repository or a web page above."))
                        .foregroundStyle(.secondary)
                }
                if !targets.isEmpty {
                    DepthPicker()
                }
                ForEach(targets) { target in
                    TargetRow(target: target)
                }
            } header: {
                Text(tr("Your folders, repositories and pages"))
            } footer: {
                if let cap = model.state?.spend?.limits.review {
                    Text(tr("Review now costs at most ${cap} each (your limit per review). Watched ones get a quick review when they change and a deeper one on Saturdays, within your limits for scheduled reviews.", ["cap": cap]))
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
            }
            Section(tr("Runs on its own")) {
                if model.state?.background?.installed != true {
                    HStack {
                        Text(tr("Background work is off, so none of this runs."))
                            .foregroundStyle(.secondary)
                        Spacer()
                        Button(tr("Start")) { Task { await model.startBackground() } }
                            .disabled(model.busy != nil)
                    }
                }
                ForEach(jobs) { job in
                    LabeledContent(Self.jobName(job.name)) {
                        Text(job.next.flatMap(RunStatus.parseDate).map { AppModel.when($0) } ?? tr("not scheduled"))
                            .foregroundStyle(.secondary)
                    }
                }
                Button(tr("Change what runs, and when")) { model.showSettings(.jobs) }
                    .buttonStyle(.link)
            }
        }
        .formStyle(.grouped)
        .textFieldStyle(.roundedBorder)  // a field looks like one, and an example in it like an example
        .sheet(isPresented: $showScan) {
            ScanSheet().environmentObject(model).environment(\.locale, model.lang.locale)
        }
    }

    private var targets: [AppState.Target] { model.state?.targets ?? [] }

    /// Jobs that would do something (their source is connected...).
    private var jobs: [AppState.Job] { (model.state?.background?.jobs ?? []).filter(\.active) }

    static func jobName(_ name: String) -> String {
        switch name {
        case "morning_digest": return tr("Morning digest")
        case "learning_report": return tr("Monthly learning report")
        case "trade_check": return tr("Trade check")
        case "change_triggers": return tr("Check watched things for changes")
        case "weekly_deep_review": return tr("Deep review of watched things")
        // A job an add-on brings in: its name, readable.
        default:
            let words = name.replacingOccurrences(of: "_", with: " ")
            return words.prefix(1).uppercased() + words.dropFirst()
        }
    }
}

/// Before anything is spent: a review now would ask only about missing context, because
/// no topic's exam is passed yet. With the cost of the exams and a button for them.
struct NoTopicsNote: View {
    @EnvironmentObject var model: AppModel
    var onExams: (() -> Void)?

    var body: some View {
        HStack(alignment: .top, spacing: 10) {
            Image(systemName: "exclamationmark.triangle.fill").foregroundStyle(.orange)
            Text(model.noTopicsNote)
                .font(.callout)
                .fixedSize(horizontal: false, vertical: true)
            Spacer(minLength: 8)
            Button(tr("Take the exams…")) {
                if let onExams {
                    // A sheet closes first: the question comes once it has gone.
                    onExams()
                    DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) { model.askToTakeExams() }
                } else {
                    model.askToTakeExams()
                }
            }
            .disabled(model.busy != nil)
        }
        .padding(10)
        .background(RoundedRectangle(cornerRadius: 8).fill(Color.orange.opacity(0.12)))
    }
}

struct TargetRow: View {
    @EnvironmentObject var model: AppModel
    let target: AppState.Target
    @State private var confirmReview = false
    @State private var showOptions = false

    var body: some View {
        HStack(alignment: .top, spacing: 10) {
            Image(systemName: icon)
                .foregroundStyle(.secondary)
                .frame(width: 20)
                .padding(.top, 2)
            VStack(alignment: .leading, spacing: 3) {
                HStack(spacing: 6) {
                    Text(verbatim: target.name).font(.body.weight(.semibold))
                    if target.openQuestions > 0 {
                        Text(target.openQuestions == 1
                             ? tr("1 open question")
                             : tr("{count} open questions", ["count": String(target.openQuestions)]))
                            .font(.caption)
                            .padding(.horizontal, 6)
                            .padding(.vertical, 1)
                            .background(Capsule().fill(Color.accentColor.opacity(0.15)))
                    }
                }
                Button(place) { reveal() }
                    .buttonStyle(.link)
                    .font(.caption)
                    .lineLimit(1)
                    .truncationMode(.middle)
                    .help(revealHelp)
                FlowLayout(spacing: 4) {
                    Text(watchLine)
                    if let last = target.lastReview {
                        Text(verbatim: "·")
                        // The review itself: its questions, or why it failed, what it read
                        // and what it spent.
                        Button(lastReviewLine(last)) { model.showPage("/reviews/" + last.id) }
                            .buttonStyle(.link)
                            // Link-coloured, or it reads as plain grey text (the line's
                            // secondary style wins over the link style otherwise).
                            .foregroundStyle(Color.accentColor)
                            .help(tr("Open this review: its questions, what it read and what it spent"))
                    }
                }
                .font(.caption)
                .foregroundStyle(.secondary)
                if let last = target.lastReview, FailureLine.applies(to: last) {
                    FailureLine(review: last)
                }
            }
            Spacer(minLength: 8)
            if reviewing {
                HStack(spacing: 6) {
                    ProgressView().controlSize(.small)
                    Text(tr("Reviewing…")).font(.callout).foregroundStyle(.secondary)
                }
            } else {
                Button(tr("Review now")) {
                    if model.noTopicsYet { confirmReview = true } else { model.reviewNow(target.locator) }
                }
                .disabled(model.busy != nil)
                .help(reviewHelp)
            }
            if target.watch != nil {
                Button(tr("Options…")) { showOptions = true }
                    .disabled(model.busy != nil)
                    .help(tr("Which reviews it gets, and how often at most"))
            }
            Button(target.watch == nil ? tr("Watch") : tr("Stop watching")) {
                Task {
                    if target.watch == nil { await model.watch(target) } else { await model.unwatch(target) }
                }
            }
            .disabled(model.busy != nil)
        }
        .padding(.vertical, 3)
        .confirmationDialog(tr("Review it before any exam is passed?"), isPresented: $confirmReview) {
            Button(tr("Take the exams…")) {
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) { model.askToTakeExams() }
            }
            Button(tr("Review anyway")) { model.reviewNow(target.locator) }
            Button(tr("Cancel"), role: .cancel) {}
        } message: {
            Text(model.noTopicsNote)
        }
        .sheet(isPresented: $showOptions) {
            WatchOptionsSheet(target: target).environmentObject(model).environment(\.locale, model.lang.locale)
        }
    }

    private var reviewing: Bool { target.running || model.reviewsStarting.contains(target.locator) }

    private var reviewHelp: String {
        guard let cap = model.state?.spend?.limits.review else { return "" }
        return tr("Costs at most ${cap}, your limit per review.", ["cap": cap])
    }

    private var icon: String {
        let loc = target.locator
        if loc.hasPrefix("github:") { return "chevron.left.forwardslash.chevron.right" }
        if loc.hasPrefix("http://") || loc.hasPrefix("https://") { return "globe" }
        if filePath != nil { return "folder" }
        return "server.rack"  // an MCP server or an add-on's source
    }

    /// The folder's path, the repository's address or the page's address.
    private var place: String {
        if let url = webURL { return url.absoluteString.replacingOccurrences(of: "https://", with: "") }
        if let path = filePath { return (path as NSString).abbreviatingWithTildeInPath }
        return target.locator
    }

    private var revealHelp: String {
        filePath != nil ? tr("Show in Finder") : webURL != nil ? tr("Open in browser") : ""
    }

    private var filePath: String? {
        var loc = target.locator.components(separatedBy: "@").first ?? target.locator
        for prefix in ["file:", "git:"] where loc.hasPrefix(prefix) { loc.removeFirst(prefix.count) }
        return loc.hasPrefix("/") || loc.hasPrefix("~") ? (loc as NSString).expandingTildeInPath : nil
    }

    private var webURL: URL? {
        let loc = target.locator
        if loc.hasPrefix("github:") {
            let repo = loc.dropFirst("github:".count).split(separator: "@").first.map(String.init) ?? ""
            return URL(string: "https://github.com/" + repo)
        }
        if loc.hasPrefix("https://") || loc.hasPrefix("http://") { return URL(string: loc) }
        return nil
    }

    private func reveal() {
        if let path = filePath {
            NSWorkspace.shared.activateFileViewerSelecting([URL(fileURLWithPath: path)])
        } else if let url = webURL, ExternalLink.action(for: url) == .open {
            NSWorkspace.shared.open(url)
        }
    }

    private var watchLine: String {
        var parts: [String] = []
        if let watch = target.watch {
            switch (watch.changes, watch.weekly) {
            case (true, true): parts.append(tr("Watched: when it changes, and Saturdays"))
            case (true, false): parts.append(tr("Watched: when it changes"))
            case (false, true): parts.append(tr("Watched: Saturdays"))
            case (false, false): parts.append(tr("Watched"))
            }
            if watch.changes, let hours = watch.minHours, hours != 4 {
                parts.append(WatchOptionsSheet.hoursText(hours))
            }
        } else {
            parts.append(tr("Not watched"))
        }
        return parts.joined(separator: " · ")
    }

    private func lastReviewLine(_ last: AppState.LastReview) -> String {
        let ago = RunStatus.parseDate(last.at).map { AppModel.ago($0) } ?? last.at
        switch last.status {
        case "failed": return tr("last review {ago} failed", ["ago": ago])
        case "queued": return tr("a review is waiting to run")
        case "running": return tr("reviewing since {ago}", ["ago": ago])
        default:
            let line = last.questions == 1
                ? tr("last review {ago}: 1 question", ["ago": ago])
                : tr("last review {ago}: {count} questions", ["ago": ago, "count": String(last.questions)])
            // Problems it settled by itself are on the review's page, not under Questions.
            switch last.problems ?? 0 {
            case 0: return line
            case 1: return line + tr(", 1 problem found")
            case let n: return line + tr(", {count} problems found", ["count": String(n)])
            }
        }
    }
}

/// How many questions Review now shows, right beside the reviews it applies to, with what
/// each depth gives. Every depth looks just as hard and costs the same.
struct DepthPicker: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            LabeledContent(tr("Review now shows")) {
                Picker(tr("Review now shows"), selection: $model.reviewDepth) {
                    ForEach(ReviewDepth.allCases) { depth in
                        Text(depth.label).tag(depth)
                    }
                }
                .pickerStyle(.segmented)
                .labelsHidden()
                .fixedSize()
                .help(ReviewDepth.allCases.map { "\($0.label): \($0.explanation)" }.joined(separator: "\n"))
            }
            Text(model.reviewDepth.explanation + " " + tr("Every depth looks just as hard and costs the same; it only sets how many of the questions it found you see."))
                .font(.caption)
                .foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)
        }
        .padding(.vertical, 2)
    }
}

/// Why a row's last review failed, or what a finished one left undone ("Incomplete: it could
/// not read the target itself…"), in QuestionMe's words (the review's page, which the line
/// above opens, has the whole error, what it read and what it spent).
struct FailureLine: View {
    let review: AppState.LastReview

    static func applies(to review: AppState.LastReview) -> Bool {
        review.status == "failed"
            || (review.status == "done" && !(review.error ?? "").trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
    }

    var body: some View {
        HStack(alignment: .firstTextBaseline, spacing: 6) {
            Image(systemName: "exclamationmark.triangle.fill")
                .foregroundStyle(.orange)
                .imageScale(.small)
            Text(reason)
                .lineLimit(3)
                .fixedSize(horizontal: false, vertical: true)
                .textSelection(.enabled)
        }
        .font(.caption)
    }

    private var reason: String {
        let text = (review.error ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return tr("It did not say why. Its page shows what it did.") }
        let first = text.components(separatedBy: .newlines).first ?? text
        let shown = first.count > 300 ? String(first.prefix(300)) + "…" : first
        // A finished review's note already says what it is ("Incomplete: …").
        return review.status == "failed" ? tr("Why: {reason}", ["reason": shown]) : shown
    }
}

/// A watched row's options (`questionme watch --changes/--weekly/--min-hours`): which
/// reviews it gets, and at most how often its changes start one.
struct WatchOptionsSheet: View {
    @EnvironmentObject var model: AppModel
    @Environment(\.dismiss) private var dismiss
    let target: AppState.Target
    @State private var changes = true
    @State private var weekly = true
    @State private var hours: Double = 4
    @State private var saving = false

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text(tr("Watch options")).font(.title3.weight(.semibold))
            Text(verbatim: target.name).foregroundStyle(.secondary)
            Form {
                Toggle(isOn: $changes) {
                    Text(tr("A quick review when it changes"))
                }
                Picker(tr("How often"), selection: $hours) {
                    ForEach(choices, id: \.self) { h in Text(Self.hoursText(h)).tag(h) }
                }
                .disabled(!changes)
                Toggle(isOn: $weekly) {
                    Text(tr("In the deeper review on Saturdays"))
                }
            }
            .formStyle(.grouped)
            if !changes && !weekly {
                Text(tr("Turn on at least one, or use Stop watching."))
                    .font(.caption).foregroundStyle(.orange)
            }
            HStack {
                Spacer()
                if saving { ProgressView().controlSize(.small) }
                Button(tr("Cancel")) { dismiss() }
                    .keyboardShortcut(.cancelAction)
                Button(tr("Save")) {
                    Task {
                        saving = true
                        let saved = await model.setWatch(target, changes: changes, weekly: weekly, minHours: hours)
                        saving = false
                        if saved { dismiss() }
                    }
                }
                .keyboardShortcut(.defaultAction)
                .disabled(saving || (!changes && !weekly))
            }
        }
        .padding(24)
        .frame(width: 440)
        .onAppear {
            changes = target.watch?.changes ?? true
            weekly = target.watch?.weekly ?? true
            hours = target.watch?.minHours ?? 4
        }
    }

    /// The usual choices, plus this row's own value if it is another.
    private var choices: [Double] {
        WatchHours.choices.contains(hours) ? WatchHours.choices : (WatchHours.choices + [hours]).sorted()
    }

    static func hoursText(_ hours: Double) -> String {
        if hours == 168 { return tr("at most one review a week") }
        if hours >= 24, hours.truncatingRemainder(dividingBy: 24) == 0 {
            let days = Int(hours / 24)
            return days == 1 ? tr("at most one review a day") : tr("at most one review every {count} days", ["count": String(days)])
        }
        if hours == 1 { return tr("at most one review an hour") }
        return tr("at most one review every {count} hours", ["count": WatchHours.argument(hours)])
    }
}

/// Review something: pick a folder, or type a GitHub repository or a web address, say what
/// to focus on, and whether to keep watching it.
struct AddSheet: View {
    enum Kind: String, CaseIterable, Identifiable {
        case folder, github, web
        var id: String { rawValue }
    }

    @EnvironmentObject var model: AppModel
    @Environment(\.dismiss) private var dismiss
    @State private var kind: Kind = .folder
    @State private var folder: URL?
    @State private var address = ""
    @State private var intent = ""
    @State private var keepWatching = true
    @State private var reviewNow = true
    @State private var problem: String?
    @State private var working = false

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text(tr("Review something")).font(.title2.weight(.semibold))
            Text(tr("QuestionMe reads it, never changes it, and asks the questions you may have missed."))
                .foregroundStyle(.secondary)
            Picker("", selection: $kind) {
                Text(tr("A folder on this Mac")).tag(Kind.folder)
                Text(tr("A GitHub repository")).tag(Kind.github)
                Text(tr("A web page")).tag(Kind.web)
            }
            .pickerStyle(.segmented)
            .labelsHidden()
            Form {
                switch kind {
                case .folder:
                    HStack {
                        Text(folder.map { ($0.path as NSString).abbreviatingWithTildeInPath } ?? tr("No folder chosen"))
                            .foregroundStyle(folder == nil ? .secondary : .primary)
                            .lineLimit(1)
                            .truncationMode(.middle)
                        Spacer()
                        Button(tr("Choose…")) { chooseFolder() }
                    }
                case .github:
                    VStack(alignment: .leading, spacing: 4) {
                        TextField(tr("Repository"), text: $address, prompt: Text(verbatim: "owner/repo"))
                        HStack(spacing: 4) {
                            Text(tr("A private repository needs a GitHub token."))
                            Button(tr("Add one in Settings")) {
                                dismiss()
                                model.section = .settings
                                model.settingsPart = "keys"
                            }
                            .buttonStyle(.link)
                        }
                        .font(.caption)
                        .foregroundStyle(.secondary)
                    }
                case .web:
                    VStack(alignment: .leading, spacing: 4) {
                        TextField(tr("Address"), text: $address, prompt: Text(verbatim: "https://…"))
                        Text(tr("QuestionMe may then read any page on that site, never anything else."))
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                }
                TextField(
                    tr("What should it focus on? (optional)"), text: $intent,
                    prompt: Text(tr("such as: the new position sizing")), axis: .vertical
                )
                .lineLimit(1...3)
                Toggle(isOn: $keepWatching) {
                    Text(tr("Keep watching it"))
                    Text(watchNote)
                }
                Toggle(isOn: $reviewNow) {
                    Text(tr("Review it now"))
                    Text(reviewNote)
                }
                if reviewNow {
                    DepthPicker()
                }
            }
            .formStyle(.grouped)
            .textFieldStyle(.roundedBorder)  // a field looks like one, and an example in it like an example
            .frame(minHeight: 260)
            if reviewNow && model.noTopicsYet {
                NoTopicsNote(onExams: { dismiss() })
            }
            if let problem {
                Label(problem, systemImage: "exclamationmark.triangle")
                    .foregroundStyle(.orange)
                    .fixedSize(horizontal: false, vertical: true)
            }
            HStack {
                Spacer()
                if working { ProgressView().controlSize(.small) }
                Button(tr("Cancel")) { dismiss() }
                    .keyboardShortcut(.cancelAction)
                Button(reviewNow ? tr("Review") : tr("Add")) { Task { await add() } }
                    .keyboardShortcut(.defaultAction)
                    .disabled(target == nil || working || (!keepWatching && !reviewNow))
            }
        }
        .padding(24)
        .frame(width: 560)
    }

    private var watchNote: String {
        if model.state?.background?.installed == false {
            return tr("A quick review when it changes, and a deeper one on Saturdays, once background work is on (it is off now: Start it from the light).")
        }
        return tr("A quick review when it changes, and a deeper one on Saturdays.")
    }

    private var reviewNote: String {
        guard let cap = model.state?.spend?.limits.review else {
            return tr("Takes a few minutes; its questions appear under Questions.")
        }
        return tr("Costs at most ${cap} (your limit per review) and takes a few minutes; its questions appear under Questions.", ["cap": cap])
    }

    private var target: String? {
        switch kind {
        case .folder: return folder?.path
        case .github, .web:
            let text = address.trimmed
            return text.isEmpty ? nil : text
        }
    }

    private func chooseFolder() {
        let panel = NSOpenPanel()
        panel.canChooseDirectories = true
        panel.canChooseFiles = true
        panel.allowsMultipleSelection = false
        panel.prompt = tr("Choose")
        panel.message = tr("Choose a folder or a file for QuestionMe to read.")
        if panel.runModal() == .OK { folder = panel.url }
    }

    private func add() async {
        guard var target else { return }
        if kind == .web, !target.lowercased().hasPrefix("http") { target = "https://" + target }
        working = true
        problem = await model.add(target, intent: intent.trimmed.isEmpty ? nil : intent, watch: keepWatching, review: reviewNow)
        working = false
        if problem == nil { dismiss() }
    }
}
