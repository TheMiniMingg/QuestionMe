import AppKit
import QuestionMeCore
import SwiftUI

/// What QuestionMe looks at: your folders, repositories and pages (watched ones first),
/// each with Review now; and what background work runs on its own, with when.
struct WatchingView: View {
    @EnvironmentObject var model: AppModel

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
                    Button(tr("Review something…")) { model.showAdd = true }
                        .buttonStyle(.borderedProminent)
                        .controlSize(.large)
                }
                .padding(.vertical, 4)
            }
            Section {
                if targets.isEmpty {
                    Text(tr("Nothing yet. Add a folder, a GitHub repository or a web page above."))
                        .foregroundStyle(.secondary)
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

struct TargetRow: View {
    @EnvironmentObject var model: AppModel
    let target: AppState.Target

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
                Text(statusLine)
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .fixedSize(horizontal: false, vertical: true)
            }
            Spacer(minLength: 8)
            if reviewing {
                HStack(spacing: 6) {
                    ProgressView().controlSize(.small)
                    Text(tr("Reviewing…")).font(.callout).foregroundStyle(.secondary)
                }
            } else {
                Button(tr("Review now")) { model.reviewNow(target.locator) }
                    .disabled(model.busy != nil)
                    .help(reviewHelp)
            }
            Button(target.watch == nil ? tr("Watch") : tr("Stop watching")) {
                Task {
                    if target.watch == nil { await model.watch(target) } else { await model.unwatch(target) }
                }
            }
            .disabled(model.busy != nil)
        }
        .padding(.vertical, 3)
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

    private var statusLine: String {
        var parts: [String] = []
        if let watch = target.watch {
            switch (watch.changes, watch.weekly) {
            case (true, true): parts.append(tr("Watched: when it changes, and Saturdays"))
            case (true, false): parts.append(tr("Watched: when it changes"))
            case (false, true): parts.append(tr("Watched: Saturdays"))
            case (false, false): parts.append(tr("Watched"))
            }
        } else {
            parts.append(tr("Not watched"))
        }
        if let last = target.lastReview {
            let ago = RunStatus.parseDate(last.at).map { AppModel.ago($0) } ?? last.at
            switch last.status {
            case "failed": parts.append(tr("last review {ago} failed", ["ago": ago]))
            case "queued": parts.append(tr("a review is waiting to run"))
            case "running": parts.append(tr("reviewing since {ago}", ["ago": ago]))
            default:
                parts.append(last.questions == 1
                    ? tr("last review {ago}: 1 question", ["ago": ago])
                    : tr("last review {ago}: {count} questions", ["ago": ago, "count": String(last.questions)]))
            }
        }
        return parts.joined(separator: " · ")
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
                    TextField(tr("Repository"), text: $address, prompt: Text(verbatim: "owner/repo"))
                case .web:
                    TextField(tr("Address"), text: $address, prompt: Text(verbatim: "https://…"))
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
            }
            .formStyle(.grouped)
            .textFieldStyle(.roundedBorder)  // a field looks like one, and an example in it like an example
            .frame(minHeight: 260)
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
