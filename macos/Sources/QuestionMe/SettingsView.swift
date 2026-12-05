import AppKit
import QuestionMeCore
import ServiceManagement
import SwiftUI

/// Settings: every setting QuestionMe has, on one page, with an index at the top. Each
/// change runs the same command a person would type, and the bar at the bottom says
/// whether it worked. The app's own parts (model, spending, background work, display,
/// this app, health, about) come first; the rest come from `questionme app-settings`.
struct SettingsPage: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        VStack(spacing: 0) {
            SettingsIndex(parts: parts)
                .padding(.horizontal, 16)
                .padding(.vertical, 10)
                .layoutProbe("settings-index")
            Divider()
            ScrollViewReader { proxy in
                Form {
                    ModelSection()
                    ForEach(groups(["connection"])) { CatalogGroupSection(group: $0) }
                    SpendingSection()
                    BackgroundSection()
                    ForEach(groups(["notifications", "digest", "jobs"])) { CatalogGroupSection(group: $0) }
                    DisplaySection()
                    ForEach(laterGroups) { CatalogGroupSection(group: $0) }
                    AppSection()
                    HealthSection()
                    AboutSection()
                }
                .formStyle(.grouped)
                .textFieldStyle(.roundedBorder)  // a field looks like one, and an example in it like an example
                .onChange(of: model.settingsPart) { part in jump(proxy, to: part) }
                .onAppear { jump(proxy, to: model.settingsPart) }
                // A link to a part from the list of settings (Trade reading, from Help or
                // Watching) can come before that list has loaded: go there once it has.
                .onChange(of: model.catalog == nil) { _ in
                    DispatchQueue.main.asyncAfter(deadline: .now() + 0.05) {
                        jump(proxy, to: model.settingsPart)
                    }
                }
            }
            ResultBar()
        }
        .task {
            guard !model.isDemo else { return }
            await model.refresh(full: true)
            await model.loadCatalog()
        }
    }

    private static let early: Set<String> = ["connection", "notifications", "digest", "jobs"]

    private func groups(_ ids: [String]) -> [SettingsCatalog.Group] {
        ids.compactMap { model.catalog?.group($0) }
    }

    private var laterGroups: [SettingsCatalog.Group] {
        (model.catalog?.groups ?? []).filter { !Self.early.contains($0.id) }
    }

    /// The index: every part, in page order.
    private var parts: [(id: String, title: String)] {
        var out: [(String, String)] = [("model", tr("Model and key"))]
        out += groups(["connection"]).map { ($0.id, $0.title) }
        out += [("spending", tr("Spending")), ("background", tr("Background work"))]
        out += groups(["notifications", "digest", "jobs"]).map { ($0.id, $0.title) }
        out.append(("display", tr("Display")))
        out += laterGroups.map { ($0.id, $0.title) }
        out += [("app", tr("This app")), ("health", tr("Health")), ("about", tr("About"))]
        return out
    }

    /// The parts the page always has; every other part comes from the list of settings.
    private static let ownParts: Set<String> = [
        "model", "spending", "background", "display", "app", "health", "about",
    ]

    private func jump(_ proxy: ScrollViewProxy, to part: String?) {
        guard let part else { return }
        // Not there yet: keep the wish until the list of settings has loaded.
        if !Self.ownParts.contains(part), model.catalog == nil, !model.isDemo { return }
        withAnimation { proxy.scrollTo(PartHeader.anchor(part), anchor: .top) }
        if part == AppModel.SettingsPart.health.rawValue, model.doctorOutput == nil, !model.isDemo {
            Task { await model.runDoctor() }
        }
        DispatchQueue.main.async { model.settingsPart = nil }
    }
}

/// Links to every part of the page, wrapped over as many lines as they need.
struct SettingsIndex: View {
    @EnvironmentObject var model: AppModel
    let parts: [(id: String, title: String)]

    var body: some View {
        FlowLayout(spacing: 4) {
            ForEach(parts, id: \.id) { part in
                Button(part.title) { model.settingsPart = part.id }
                    .buttonStyle(.link)
                    .font(.callout)
                    .padding(.horizontal, 6)
                    .padding(.vertical, 2)
                    .background(Capsule().fill(Color.primary.opacity(0.05)))
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

/// Views placed left to right, onto a new line when one is full.
struct FlowLayout: Layout {
    var spacing: CGFloat = 6

    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        let width = proposal.width ?? 640
        var x: CGFloat = 0, y: CGFloat = 0, row: CGFloat = 0
        for view in subviews {
            let size = view.sizeThatFits(.unspecified)
            if x > 0, x + size.width > width {
                x = 0
                y += row + spacing
                row = 0
            }
            x += size.width + spacing
            row = max(row, size.height)
        }
        return CGSize(width: width, height: y + row)
    }

    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        var x = bounds.minX, y = bounds.minY, row: CGFloat = 0
        for view in subviews {
            let size = view.sizeThatFits(.unspecified)
            if x > bounds.minX, x + size.width > bounds.maxX {
                x = bounds.minX
                y += row + spacing
                row = 0
            }
            view.place(at: CGPoint(x: x, y: y), proposal: ProposedViewSize(size))
            x += size.width + spacing
            row = max(row, size.height)
        }
    }
}

/// A section's title, which the index scrolls to.
struct PartHeader: View {
    let title: String
    let id: String

    init(_ title: String, _ id: String) {
        self.title = title
        self.id = id
    }

    var body: some View {
        Text(title).font(.title3.weight(.semibold)).id(Self.anchor(id))
    }

    /// The header's own id, which the index scrolls to. It must differ from every row's id
    /// in the form: the Thresholds group and its one setting are both named "thresholds",
    /// and two views with one id in a form crash it on macOS ("Index 0 out of bounds").
    static func anchor(_ id: String) -> String { "part:" + id }
}

/// What the last change printed, and whether it worked.
struct ResultBar: View {
    @EnvironmentObject var model: AppModel
    @State private var expanded = false

    var body: some View {
        if model.busy != nil || model.lastResult != nil {
            VStack(alignment: .leading, spacing: 6) {
                Divider()
                if let busy = model.busy {
                    HStack(spacing: 8) {
                        ProgressView().controlSize(.small)
                        Text(busy + "…").font(.callout)
                    }
                } else if let result = model.lastResult {
                    HStack {
                        Image(systemName: result.succeeded ? "checkmark.circle.fill" : "xmark.octagon.fill")
                            .foregroundStyle(result.succeeded ? .green : .red)
                        Text(result.succeeded
                             ? tr("{what}: done.", ["what": model.lastTitle])
                             : tr("{what}: it did not work. The details say why.", ["what": model.lastTitle]))
                            .font(.callout)
                            .lineLimit(2)
                        Spacer()
                        if !result.output.trimmed.isEmpty {
                            Button(expanded ? tr("Hide details") : tr("Details")) { expanded.toggle() }
                                .buttonStyle(.link)
                        }
                    }
                    if expanded || (!result.succeeded && result.output.count < 300) {
                        LogBox(lines: result.output.components(separatedBy: "\n"), height: expanded ? 140 : 54)
                    }
                }
            }
            .padding(.horizontal, 16)
            .padding(.bottom, 10)
        }
    }
}

// MARK: - Model and key

struct ModelSection: View {
    @EnvironmentObject var model: AppModel
    @StateObject private var draft = SetupDraft()
    @State private var loadedFrom: AppState.Model?
    @State private var confirmExams = false

    var body: some View {
        Section {
            if let current = model.details?.model {
                LabeledContent(tr("In use"), value: SetupDraft.Service.label(
                    provider: current.provider, baseURL: current.baseUrl, model: current.model
                ))
                if current.priceKnown == false {
                    Text(tr("QuestionMe has no price for this model, so it counts every call at the highest rate. Enter its prices below."))
                        .font(.caption).foregroundStyle(.orange)
                }
            }
            ModelForm(draft: draft)
            HStack {
                if let problem = draft.problem {
                    Text(problem).font(.caption).foregroundStyle(.orange)
                }
                Spacer()
                Button(tr("Save and test")) {
                    Task {
                        let request = draft.request(language: nil, first: false)
                        let result = await model.run(request.arguments, title: tr("Save the model"), input: request.stdin)
                        if result.succeeded { draft.key = "" }
                    }
                }
                .disabled(draft.problem != nil || model.busy != nil || !changed)
            }
            Text(tr("Saving sends one short test call, which costs a fraction of a cent. Exam results stay with each model, so switching back later needs no new exams."))
                .font(.caption).foregroundStyle(.secondary)
            HStack {
                VStack(alignment: .leading, spacing: 2) {
                    Text(tr("Exams for this model"))
                    Text(examsText).font(.caption).foregroundStyle(.secondary)
                }
                Spacer()
                if model.examsRunning {
                    Button(tr("Stop")) { Task { await model.stopExams() } }
                        .disabled(model.busy != nil)
                        .help(tr("Exams that finished keep their results; the rest can be taken later."))
                } else if (model.details?.exams?.questionsToTake ?? 0) > 0 {
                    Button(tr("Take them now")) { confirmExams = true }
                        .disabled(model.busy != nil)
                }
                Button(tr("Results")) {
                    Task { await model.run(CLI.examsStatus, title: tr("Exam results"), full: false) }
                }
            }
            .confirmationDialog(model.examsQuestion, isPresented: $confirmExams) {
                Button(tr("Take the exams")) { model.startExams() }
                Button(tr("Cancel"), role: .cancel) {}
            } message: {
                Text(tr("Each exam checks that your model gets one topic's math and logic right before it may question your work there. A one-time cost: each model takes them once, and a pass never expires. Your spend limits apply."))
            }
        } header: {
            PartHeader(tr("Model and key"), AppModel.SettingsPart.model.rawValue)
        }
        .onAppear { reload() }
        .onChange(of: model.details?.model) { _ in reload() }
    }

    /// Whether the form differs from what is saved (or a new key was typed).
    private var changed: Bool {
        guard let current = model.details?.model else { return true }
        return !draft.key.trimmed.isEmpty
            || draft.service.provider != current.provider
            || draft.model.trimmed != current.model
            || (draft.needsBaseURL && draft.baseURL.trimmed != (current.baseUrl ?? ""))
            || !draft.priceIn.trimmed.isEmpty
    }

    private func reload() {
        guard let details = model.details, details.model != loadedFrom || loadedFrom == nil else { return }
        loadedFrom = details.model
        draft.load(from: details)
    }

    private var examsText: String {
        guard let exams = model.details?.exams else { return tr("Checking…") }
        if model.examsRunning { return tr("Running in the background.") }
        if exams.questionsToTake == 0 { return tr("Every topic's exam is passed, so reviews cover every topic.") }
        let count = String(exams.questionsToTake)
        if let cost = exams.estimatedUsd {
            return tr("{count} questions still to take, about ${cost} once. Each exam checks that your model gets one topic's math and logic right; until it passes, reviews skip that topic rather than risk asking you wrong questions.", ["count": count, "cost": cost])
        }
        return tr("{count} questions still to take. Each exam checks that your model gets one topic's math and logic right; until it passes, reviews skip that topic rather than risk asking you wrong questions.", ["count": count])
    }

}

// MARK: - Spending

struct SpendingSection: View {
    @EnvironmentObject var model: AppModel
    @State private var values: [CLI.Limit: String] = [:]
    @State private var off: [CLI.Limit: Bool] = [:]
    @State private var loaded: AppState.Limits?

    var body: some View {
        Section {
            if let spend = model.state?.spend {
                LabeledContent(tr("Spent this month"), value: model.spendLine ?? "$" + spend.monthUsd)
                if let cap = spend.limits.monthly.flatMap(Double.init), cap > 0, let spent = Double(spend.monthUsd) {
                    ProgressView(value: min(spent, cap), total: cap)
                }
                if let kinds = spend.byKind {
                    ForEach(Self.kinds, id: \.key) { kind in
                        if let row = kinds[kind.key] {
                            LabeledContent(kind.title) {
                                Text(row.calls == 1
                                     ? tr("${usd} · 1 call", ["usd": row.usd])
                                     : tr("${usd} · {count} calls", ["usd": row.usd, "count": String(row.calls)]))
                                    .monospacedDigit()
                            }
                        }
                    }
                    if let note = examsNote(kinds) {
                        Text(note).font(.caption).foregroundStyle(.secondary)
                    }
                }
            }
            row(.monthly, tr("Each month, everything together"))
            row(.review, tr("Each review you start"))
            row(.call, tr("Each model call, at its worst case"))
            row(.scheduledReview, tr("Each scheduled review"))
            row(.reviewsPerDay, tr("Scheduled reviews per day"))
            HStack {
                if let problem { Text(problem).font(.caption).foregroundStyle(.orange) }
                Spacer()
                Button(tr("Save limits")) { Task { await save() } }
                    .disabled(changes.isEmpty || problem != nil || model.busy != nil)
            }
            Text(tr("QuestionMe checks these before every model call and stops before going over. A review that reaches its limit still writes its questions."))
                .font(.caption).foregroundStyle(.secondary)
            Link(tr("What a review and a month usually cost"), destination: Links.costs).font(.caption)
        } header: {
            PartHeader(tr("Spending"), AppModel.SettingsPart.spending.rawValue)
        }
        .onAppear { load() }
        .onChange(of: model.state?.spend?.limits) { _ in load() }
    }

    /// In the language shown now (so not stored).
    static var kinds: [(key: String, title: String)] {
        [
            ("exams", tr("Exams (once per model)")),
            ("reviews", tr("Reviews")),
            ("other", tr("Other (setup checks, digests)")),
        ]
    }

    private func examsNote(_ kinds: [String: AppState.KindSpend]) -> String? {
        guard let exams = kinds["exams"].flatMap({ Double($0.usd) }), exams > 0,
              let total = model.state.flatMap({ Double($0.spend?.monthUsd ?? "") }), total > 0,
              exams >= total / 2
        else { return nil }
        return tr("Most of this month went to exams. A model takes them once; after that, reviews are the main cost.")
    }

    @ViewBuilder private func row(_ limit: CLI.Limit, _ title: String) -> some View {
        HStack {
            Text(title)
            Spacer()
            if limit.canBeOff {
                Toggle(tr("No limit"), isOn: Binding(get: { off[limit] ?? false }, set: { off[limit] = $0 }))
                    .toggleStyle(.checkbox)
            }
            if !(off[limit] ?? false) {
                if !limit.isCount { Text(verbatim: "$").foregroundStyle(.secondary) }
                TextField("", text: Binding(get: { values[limit] ?? "" }, set: { values[limit] = $0 }))
                    .labelsHidden()
                    .frame(width: 80)
                    .multilineTextAlignment(.trailing)
            }
        }
    }

    private func current(_ limit: CLI.Limit, _ l: AppState.Limits) -> String? {
        switch limit {
        case .monthly: return l.monthly
        case .review: return l.review
        case .call: return l.call
        case .scheduledReview: return l.scheduledReview
        case .reviewsPerDay: return l.reviewsPerDay.map(String.init)
        }
    }

    private func load() {
        guard let limits = model.state?.spend?.limits, limits != loaded else { return }
        loaded = limits
        for limit in CLI.Limit.allCases {
            let value = current(limit, limits)
            values[limit] = value ?? ""
            off[limit] = limit.canBeOff && value == nil
        }
    }

    /// What would change: limit -> new value (nil: no limit).
    private var changes: [(CLI.Limit, String?)] {
        guard let loaded else { return [] }
        var out: [(CLI.Limit, String?)] = []
        for limit in CLI.Limit.allCases {
            let new: String? = (off[limit] ?? false) ? nil : (values[limit] ?? "").trimmed
            let old = current(limit, loaded)
            let same: Bool
            if let new, let old, !limit.isCount,
               let a = Decimal(string: new.replacingOccurrences(of: "$", with: "")), let b = Decimal(string: old)
            {
                same = a == b
            } else {
                same = new == old
            }
            if !same { out.append((limit, new)) }
        }
        return out
    }

    private var problem: String? {
        for (limit, value) in changes {
            guard let value else { continue }
            if limit.isCount ? Amount.count(value) == nil : Amount.dollars(value) == nil {
                return limit.isCount
                    ? tr("Scheduled reviews per day must be a whole number from 0 to 500.")
                    : tr("Limits are dollar amounts, such as 2.50.")
            }
        }
        return nil
    }

    private func save() async {
        for (limit, value) in changes {
            let clean = value.flatMap { limit.isCount ? Amount.count($0) : Amount.dollars($0) }
            let result = await model.run(CLI.setCap(limit, clean), title: tr("Save limits"), full: false)
            if !result.succeeded { break }
        }
        loaded = nil
        load()
    }
}

// MARK: - Background work

struct BackgroundSection: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        Section {
            HStack {
                StatusLight(light: model.status.light)
                VStack(alignment: .leading, spacing: 2) {
                    Text(schedulerText)
                    Text(tr("Watching, the morning digest and scheduled reviews run from it, on this Mac, every 5 minutes."))
                        .font(.caption).foregroundStyle(.secondary)
                }
                Spacer()
                if model.details?.scheduler?.installed ?? model.state?.background?.installed == true {
                    Button(tr("Turn off")) {
                        Task { await model.run(CLI.schedulerOff, title: tr("Turn off background work")) }
                    }
                } else {
                    Button(tr("Turn on")) { Task { await model.startBackground() } }
                }
            }
            .disabled(model.busy != nil)
            HStack {
                Text(model.pauseLine ?? tr("Not paused"))
                Spacer()
                if model.state?.isPaused == true {
                    Button(tr("Resume")) { Task { await model.resume() } }
                } else {
                    Button(tr("Pause 1 day")) { Task { await model.pause(days: 1) } }
                    Button(tr("Pause 1 week")) { Task { await model.pause(days: 7) } }
                    Button(tr("Until I resume")) { Task { await model.pause(days: nil) } }
                }
            }
            .disabled(model.busy != nil)
            Text(tr("While paused, nothing runs on a schedule, so nothing is spent in the background. Reviews you start still run."))
                .font(.caption).foregroundStyle(.secondary)
            HStack {
                VStack(alignment: .leading, spacing: 2) {
                    Text(verbatim: "Claude")
                    Text(claudeText).font(.caption).foregroundStyle(.secondary)
                }
                Spacer()
                if let claude = model.details?.claude, claude.anyInstalled, !claude.registeredEverywhere {
                    Button(tr("Add to Claude")) {
                        Task { await model.run(CLI.addToClaude, title: tr("Add QuestionMe to Claude")) }
                    }
                    .disabled(model.busy != nil)
                }
            }
            if model.details?.mingstreet?.offered == true, let ms = model.details?.mingstreet {
                HStack {
                    VStack(alignment: .leading, spacing: 2) {
                        Text(verbatim: "Mingstreet")
                        Text(ms.connected
                             ? (ms.signedIn == false ? tr("Connected, but it needs you to sign in again.") : tr("Connected."))
                             : tr("Not connected."))
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    Spacer()
                    if !ms.connected || ms.signedIn == false {
                        Button(ms.connected ? tr("Sign in") : tr("Connect and sign in")) {
                            Task { await model.signInToMingstreet() }
                        }
                        .disabled(model.busy != nil)
                    }
                }
                if !ms.connected || ms.signedIn == false {
                    Text(tr("Your browser opens to sign in; come back here when it says you are signed in."))
                        .font(.caption).foregroundStyle(.secondary)
                }
            }
        } header: {
            PartHeader(tr("Background work"), AppModel.SettingsPart.background.rawValue)
        }
    }

    private var schedulerText: String {
        guard let installed = model.details?.scheduler?.installed ?? model.state?.background?.installed else {
            return tr("Background work: checking…")
        }
        if !installed { return tr("Background work is off.") }
        if model.details?.scheduler?.loaded == false {
            return tr("Background work is installed but not running. Turn it off and on again.")
        }
        return tr("Background work is on.")
    }

    private var claudeText: String {
        guard let claude = model.details?.claude else { return tr("Checking…") }
        if !claude.anyInstalled { return tr("Claude Code and the Claude desktop app are not on this Mac.") }
        if claude.registeredEverywhere { return tr("QuestionMe is added to Claude.") }
        return tr("QuestionMe is not added to Claude yet.")
    }
}

// MARK: - Display

/// The look of the questions page: what the page's own Settings had, now here.
struct DisplaySection: View {
    @EnvironmentObject var model: AppModel
    @State private var customFont = ""
    @State private var wantsCustom = false

    var body: some View {
        Section {
            Picker(tr("Language"), selection: Binding(
                get: { model.lang },
                set: { new in Task { await model.setLanguage(new) } }
            )) {
                ForEach(Lang.allCases) { lang in Text(verbatim: lang.name).tag(lang) }
            }
            choice(tr("Questions are written in"), "question-language", display?.questionLanguage ?? "auto", [
                ("auto", tr("The same language")), ("en", "English"), ("zh-CN", "简体中文"),
            ])
            choice(tr("Theme"), "theme", display?.theme ?? "system", [
                ("system", tr("Match this Mac")), ("light", tr("Light")), ("dark", tr("Dark")),
            ])
            Picker(tr("Font"), selection: Binding(
                get: { wantsCustom ? "custom" : (display?.font ?? "system") },
                set: { new in
                    if new == "custom" {
                        wantsCustom = true
                        if let saved = display?.customFont, !saved.isEmpty {
                            Task { await model.setDisplay("font", "custom") }
                        }
                    } else {
                        wantsCustom = false
                        Task { await model.setDisplay("font", new) }
                    }
                }
            )) {
                Text(tr("System")).tag("system")
                Text(tr("Serif")).tag("serif")
                Text(tr("Rounded")).tag("rounded")
                Text(tr("Easy to read")).tag("legible")
                Text(tr("Monospaced")).tag("mono")
                Text(tr("Another font…")).tag("custom")
            }
            if wantsCustom || display?.font == "custom" {
                HStack {
                    TextField(tr("Font name"), text: $customFont, prompt: Text(verbatim: "Avenir Next"))
                        .onSubmit { Task { await saveCustomFont() } }
                    Button(tr("Use")) { Task { await saveCustomFont() } }
                        .disabled(customFont.trimmed.isEmpty || model.busy != nil)
                }
            }
            choice(tr("Text size"), "font-size", display?.fontSize.map(String.init) ?? "15",
                   (12...24).map { (String($0), tr("{n} px", ["n": String($0)])) })
            choice(tr("Line spacing"), "line-height", lineHeight, lineHeights)
            choice(tr("Spacing between cards"), "density", display?.density ?? "comfortable", [
                ("comfortable", tr("Comfortable")), ("compact", tr("Compact")),
            ])
            choice(tr("Page width"), "width", display?.width ?? "normal", [
                ("narrow", tr("Narrow")), ("normal", tr("Normal")), ("wide", tr("Wide")), ("full", tr("Full window")),
            ])
            Toggle(tr("High contrast"), isOn: Binding(
                get: { display?.highContrast ?? false },
                set: { on in Task { await model.setDisplay("high-contrast", on ? "on" : "off") } }
            ))
            Toggle(tr("Open “Already checked” and “Text version” by default"), isOn: Binding(
                get: { display?.expandDetails ?? false },
                set: { on in Task { await model.setDisplay("expand-details", on ? "on" : "off") } }
            ))
            choice(tr("“Where to look” links open in"), "editor", display?.editor ?? "vscode", [
                ("vscode", "VS Code"), ("cursor", "Cursor"), ("none", tr("Nothing (show the path)")),
            ])
        } header: {
            PartHeader(tr("Display"), AppModel.SettingsPart.display.rawValue)
        } footer: {
            Text(tr("For the questions page. Each change shows there at once."))
                .font(.caption).foregroundStyle(.secondary)
        }
        .onAppear { customFont = display?.customFont ?? "" }
        .disabled(model.busy != nil)
    }

    private var display: AppState.Display? { model.state?.display }

    private static let spacings: [Double] = [1.3, 1.5, 1.7, 1.9, 2.1]

    private var lineHeight: String {
        String(format: "%.1f", display?.lineHeight ?? 1.5)
    }

    private var lineHeights: [(String, String)] {
        var values = Self.spacings.map { String(format: "%.1f", $0) }
        if !values.contains(lineHeight) { values.append(lineHeight) }
        let names = [tr("Tight"), tr("Normal"), tr("Relaxed"), tr("Loose"), tr("Very loose")]
        return values.enumerated().map { i, v in (v, i < names.count ? "\(names[i]) (\(v))" : v) }
    }

    @ViewBuilder
    private func choice(_ title: String, _ name: String, _ value: String, _ options: [(String, String)]) -> some View {
        Picker(title, selection: Binding(
            get: { value },
            set: { new in if new != value { Task { await model.setDisplay(name, new) } } }
        )) {
            ForEach(options, id: \.0) { option in Text(verbatim: option.1).tag(option.0) }
        }
    }

    private func saveCustomFont() async {
        let name = customFont.trimmed
        guard !name.isEmpty else { return }
        await model.setDisplay("custom-font", name)
        await model.setDisplay("font", "custom")
        wantsCustom = false
    }
}

// MARK: - This app

struct AppSection: View {
    @AppStorage("showInMenuBar") private var showInMenuBar = true
    @State private var openAtLogin = SMAppService.mainApp.status == .enabled
    @State private var loginProblem: String?

    var body: some View {
        Section {
            Toggle(tr("Show QuestionMe in the menu bar"), isOn: $showInMenuBar)
            Toggle(tr("Open QuestionMe when I log in"), isOn: Binding(
                get: { openAtLogin },
                set: { on in setOpenAtLogin(on) }
            ))
            if let loginProblem {
                Text(loginProblem).font(.caption).foregroundStyle(.orange)
            }
        } header: {
            PartHeader(tr("This app"), "app")
        }
    }

    private func setOpenAtLogin(_ on: Bool) {
        do {
            if on { try SMAppService.mainApp.register() } else { try SMAppService.mainApp.unregister() }
            loginProblem = nil
        } catch {
            loginProblem = error.localizedDescription
        }
        openAtLogin = SMAppService.mainApp.status == .enabled
    }
}

// MARK: - Health

struct HealthSection: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        Section {
            HStack {
                Text(tr("The same checks as questionme doctor, and what background work ran lately."))
                    .foregroundStyle(.secondary)
                Spacer()
                Button(tr("Run the checks")) { Task { await model.showHealth(runs: false) } }
                Button(tr("Recent runs")) { Task { await model.showHealth(runs: true) } }
            }
            .disabled(model.busy != nil)
            if let output = model.doctorOutput {
                if !model.healthTitle.isEmpty {
                    Text(model.healthTitle).font(.caption.weight(.semibold))
                }
                LogBox(lines: output.components(separatedBy: "\n"), height: 260)
                Text(tr("A fix written as a command has a place on this page too: the model and key at the top, then spending, background work, and every other setting below."))
                    .font(.caption).foregroundStyle(.secondary)
                    .fixedSize(horizontal: false, vertical: true)
            }
        } header: {
            PartHeader(tr("Health"), AppModel.SettingsPart.health.rawValue)
        }
    }
}

// MARK: - About

struct AboutSection: View {
    @EnvironmentObject var model: AppModel
    @State private var confirmUninstall = false

    var body: some View {
        Section {
            HStack(spacing: 14) {
                AppIconView(size: 48)
                VStack(alignment: .leading, spacing: 2) {
                    Text(verbatim: "QuestionMe").font(.title3.weight(.semibold))
                    Text(tr("App {app} · QuestionMe {engine}", [
                        "app": model.facts?.appVersion ?? "?",
                        "engine": model.state?.version ?? "?",
                    ]))
                    .foregroundStyle(.secondary)
                }
            }
            if let dir = model.state?.dataDir {
                LabeledContent(tr("Your data")) {
                    Button(dir) { NSWorkspace.shared.activateFileViewerSelecting([URL(fileURLWithPath: dir)]) }
                        .buttonStyle(.link)
                        .lineLimit(1)
                        .truncationMode(.middle)
                }
            }
            HStack {
                Text(model.updateNote ?? tr("Check GitHub for a newer version of the app."))
                Spacer()
                if model.newerRelease != nil {
                    Button(tr("Download")) { NSWorkspace.shared.open(Links.download) }
                }
                Button(tr("Check now")) { Task { await model.checkForUpdates() } }
                    .disabled(model.busy != nil)
            }
            Text(tr("To update, open the new download and drag QuestionMe into Applications again. The app then updates the rest by itself."))
                .font(.caption).foregroundStyle(.secondary)
            HStack {
                if model.reinstallWouldDowngrade {
                    Text(tr("QuestionMe on this Mac is newer than this app, so it is not reinstalled from here: download the newest app instead."))
                } else {
                    Text(tr("Install QuestionMe again, keeping your settings and data."))
                }
                Spacer()
                if model.reinstallWouldDowngrade {
                    Button(tr("Download")) { NSWorkspace.shared.open(Links.download) }
                } else {
                    Button(tr("Reinstall")) { Task { await model.reinstall() } }
                        .disabled(model.busy != nil)
                }
            }
            HStack {
                Text(tr("Remove the background work, the Claude entries, QuestionMe and this app."))
                Spacer()
                Button(tr("Uninstall…")) { confirmUninstall = true }
                    .disabled(model.busy != nil)
            }
            .confirmationDialog(tr("Uninstall QuestionMe?"), isPresented: $confirmUninstall) {
                Button(tr("Uninstall"), role: .destructive) { Task { await model.uninstall() } }
                Button(tr("Cancel"), role: .cancel) {}
            } message: {
                Text(tr("Your data folder and the keys in your keychain stay, so you can come back. The docs say how to delete them too."))
            }
            HStack(spacing: 16) {
                Link(tr("Help for the Mac app"), destination: Links.macApp)
                Link(tr("QuestionMe on GitHub"), destination: Links.repo)
            }
            .font(.callout)
        } header: {
            PartHeader(tr("About"), AppModel.SettingsPart.about.rawValue)
        }
    }
}
