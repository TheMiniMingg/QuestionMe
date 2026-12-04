import AppKit
import QuestionMeCore
import ServiceManagement
import SwiftUI

/// Settings: every choice from setup, changeable here. Each change runs the same command
/// a person would type, and "Details" shows what it printed.
struct SettingsView: View {
    enum Tab: String, CaseIterable { case general, model, costs, background, health, about }

    @EnvironmentObject var model: AppModel
    @State var tab: Tab

    init(tab: Tab = .general) {
        _tab = State(initialValue: tab)
    }

    var body: some View {
        VStack(spacing: 0) {
            TabView(selection: $tab) {
                GeneralTab().tabItem { Label(tr("General"), systemImage: "gearshape") }.tag(Tab.general)
                ModelTab().tabItem { Label(tr("Model"), systemImage: "cpu") }.tag(Tab.model)
                CostsTab().tabItem { Label(tr("Costs"), systemImage: "dollarsign.circle") }.tag(Tab.costs)
                BackgroundTab().tabItem { Label(tr("Background"), systemImage: "clock.arrow.circlepath") }
                    .tag(Tab.background)
                HealthTab().tabItem { Label(tr("Health"), systemImage: "stethoscope") }.tag(Tab.health)
                AboutTab().tabItem { Label(tr("About"), systemImage: "info.circle") }.tag(Tab.about)
            }
            ResultBar()
        }
        .frame(width: 640, height: 600)
        // The window's title follows a language change (the scene's own title is fixed).
        .navigationTitle(tr("QuestionMe Settings"))
        .task {
            if !model.isDemo { await model.refresh(full: true) }
        }
    }
}

/// What the last change printed, and whether it worked.
struct ResultBar: View {
    @EnvironmentObject var model: AppModel
    @State private var expanded = false

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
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
                    Spacer()
                    Button(expanded ? tr("Hide details") : tr("Details")) { expanded.toggle() }
                        .buttonStyle(.link)
                }
                if expanded {
                    LogBox(lines: result.output.components(separatedBy: "\n"), height: 140)
                }
            }
        }
        .padding(.horizontal, 16)
        .padding(.vertical, model.busy == nil && model.lastResult == nil ? 0 : 10)
    }
}

// MARK: - General

struct GeneralTab: View {
    @EnvironmentObject var model: AppModel
    @Environment(\.openWindow) private var openWindow
    @AppStorage("showInMenuBar") private var showInMenuBar = true
    @State private var openAtLogin = SMAppService.mainApp.status == .enabled
    @State private var loginProblem: String?

    var body: some View {
        Form {
            Section {
                Picker(tr("Language"), selection: Binding(
                    get: { model.lang },
                    set: { new in Task { await model.setLanguage(new) } }
                )) {
                    ForEach(Lang.allCases) { lang in Text(verbatim: lang.name).tag(lang) }
                }
                Text(tr("For this app, the questions page, the menu bar and the command line."))
                    .font(.caption).foregroundStyle(.secondary)
            }
            Section(tr("Text and theme")) {
                HStack {
                    Text(tr("Font, text size, spacing, light or dark: on the questions page's Settings."))
                    Spacer()
                    Button(tr("Open")) {
                        model.page.show(path: "/settings")
                        openWindow(id: "main")
                    }
                }
            }
            Section(tr("This app")) {
                Toggle(tr("Show QuestionMe in the menu bar"), isOn: $showInMenuBar)
                Toggle(tr("Open QuestionMe when I log in"), isOn: Binding(
                    get: { openAtLogin },
                    set: { on in setOpenAtLogin(on) }
                ))
                if let loginProblem {
                    Text(loginProblem).font(.caption).foregroundStyle(.orange)
                }
            }
        }
        .formStyle(.grouped)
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

// MARK: - Model

struct ModelTab: View {
    @EnvironmentObject var model: AppModel
    @StateObject private var draft = SetupDraft()
    @State private var loadedFrom: AppState.Model?

    var body: some View {
        Form {
            if let current = model.details?.model {
                Section(tr("Now")) {
                    LabeledContent(tr("Model"), value: SetupDraft.Service.label(
                        provider: current.provider, baseURL: current.baseUrl, model: current.model
                    ))
                    LabeledContent(tr("API key"), value: keyText(current.key))
                    if current.priceKnown == false {
                        Text(tr("QuestionMe has no price for this model, so it counts every call at the highest rate. Enter its prices below."))
                            .font(.caption).foregroundStyle(.orange)
                    }
                }
            }
            Section(tr("Change")) {
                ModelForm(draft: draft)
                HStack {
                    if let problem = draft.problem {
                        Text(problem).font(.caption).foregroundStyle(.orange)
                    }
                    Spacer()
                    Button(tr("Save and test")) {
                        Task {
                            let result = await model.run(
                                draft.request(language: nil, first: false).arguments,
                                title: tr("Save the model"),
                                input: draft.request(language: nil, first: false).stdin
                            )
                            if result.succeeded { draft.key = "" }
                        }
                    }
                    .disabled(draft.problem != nil || model.busy != nil)
                }
                Text(tr("Saving sends one short test call, which costs a fraction of a cent."))
                    .font(.caption).foregroundStyle(.secondary)
            }
            if let steps = model.details?.stepModels, !steps.isEmpty {
                Section(tr("Steps with their own model")) {
                    ForEach(steps, id: \.purpose) { step in
                        LabeledContent(step.purpose, value: "\(step.provider) / \(step.model)")
                    }
                    Text(tr("Set with the questionme models command; see the costs guide."))
                        .font(.caption).foregroundStyle(.secondary)
                }
            }
        }
        .formStyle(.grouped)
        .onAppear { reload() }
        .onChange(of: model.details?.model) { _ in reload() }
    }

    private func reload() {
        guard let details = model.details, details.model != loadedFrom || loadedFrom == nil else { return }
        loadedFrom = details.model
        draft.load(from: details)
    }

    private func keyText(_ key: AppState.Key?) -> String {
        guard let key, key.needed else { return tr("not needed") }
        guard key.stored else { return tr("not stored") }
        if key.source == "env" {
            return tr("from the environment variable {name}", ["name": key.envVar ?? ""])
        }
        return tr("in your keychain")
    }
}

// MARK: - Costs

struct CostsTab: View {
    @EnvironmentObject var model: AppModel
    @State private var values: [CLI.Limit: String] = [:]
    @State private var off: [CLI.Limit: Bool] = [:]
    @State private var loaded: AppState.Limits?

    var body: some View {
        Form {
            if let spend = model.state?.spend {
                Section(tr("This month")) {
                    LabeledContent(tr("Spent so far"), value: "$" + spend.monthUsd)
                    if let cap = spend.limits.monthly, let total = Double(cap), total > 0,
                       let spent = Double(spend.monthUsd)
                    {
                        ProgressView(value: min(spent, total), total: total)
                        Text(tr("{share} of the monthly limit", ["share": percent(spent / total)]))
                            .font(.caption).foregroundStyle(.secondary)
                    }
                }
            }
            Section(tr("Limits")) {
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
            }
            Section {
                Text(tr("QuestionMe checks these before every model call and stops before going over. A review that reaches its limit still writes its questions."))
                    .font(.caption).foregroundStyle(.secondary)
                Link(tr("What a review and a month usually cost"), destination: Links.costs).font(.caption)
            }
        }
        .formStyle(.grouped)
        .onAppear { load() }
        .onChange(of: model.state?.spend?.limits) { _ in load() }
    }

    @ViewBuilder private func row(_ limit: CLI.Limit, _ title: String) -> some View {
        HStack {
            Text(title)
            Spacer()
            if limit.canBeOff {
                Toggle(tr("No limit"), isOn: Binding(
                    get: { off[limit] ?? false }, set: { off[limit] = $0 }
                ))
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
            if let new, let old, !limit.isCount, let a = Decimal(string: new.replacingOccurrences(of: "$", with: "")),
               let b = Decimal(string: old)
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

    private func percent(_ share: Double) -> String {
        let f = NumberFormatter()
        f.numberStyle = .percent
        f.maximumFractionDigits = 0
        return f.string(from: NSNumber(value: share)) ?? ""
    }
}

// MARK: - Background

struct BackgroundTab: View {
    @EnvironmentObject var model: AppModel
    @State private var examsOutput: String?
    @State private var confirmExams = false

    var body: some View {
        Form {
            Section(tr("Background work")) {
                HStack {
                    VStack(alignment: .leading, spacing: 2) {
                        Text(schedulerText)
                        Text(tr("Watches, the morning digest and scheduled reviews run from it."))
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    Spacer()
                    if model.details?.scheduler?.installed == true {
                        Button(tr("Turn off")) {
                            Task { await model.run(CLI.schedulerOff, title: tr("Turn off background work")) }
                        }
                    } else {
                        Button(tr("Turn on")) {
                            Task { await model.run(CLI.schedulerOn, title: tr("Turn on background work")) }
                        }
                    }
                }
                HStack {
                    Text(model.pauseLine ?? tr("Not paused"))
                    Spacer()
                    if model.state?.isPaused == true {
                        Button(tr("Resume")) { Task { await model.resume() } }
                    } else {
                        Menu(tr("Pause")) {
                            Button(tr("For 1 day")) { Task { await model.pause(days: 1) } }
                            Button(tr("For 1 week")) { Task { await model.pause(days: 7) } }
                            Button(tr("Until I resume")) { Task { await model.pause(days: nil) } }
                        }
                        .fixedSize()
                    }
                }
                Text(tr("While paused, nothing runs on a schedule, so nothing is spent in the background. Reviews you start still run."))
                    .font(.caption).foregroundStyle(.secondary)
            }
            Section(tr("Claude")) {
                HStack {
                    Text(claudeText)
                    Spacer()
                    if let claude = model.details?.claude, claude.anyInstalled, !claude.registeredEverywhere {
                        Button(tr("Add to Claude")) {
                            Task { await model.run(CLI.addToClaude, title: tr("Add QuestionMe to Claude")) }
                        }
                    }
                }
            }
            Section(tr("Exams")) {
                HStack {
                    Text(examsText)
                    Spacer()
                    if (model.details?.exams?.questionsToTake ?? 0) > 0 {
                        Button(tr("Take them now")) { confirmExams = true }
                            .disabled(model.examsRunning)
                    }
                }
                Text(tr("Before a review covers a topic, your model passes a short exam on it, once per model. Until then, reviews skip that topic."))
                    .font(.caption).foregroundStyle(.secondary)
                Button(tr("Show exam results")) {
                    Task { await model.run(CLI.examsStatus, title: tr("Exam results"), full: false) }
                }
            }
            if model.details?.mingstreet?.offered == true, let ms = model.details?.mingstreet {
                Section(String("Mingstreet")) {
                    HStack {
                        Text(ms.connected
                             ? (ms.signedIn == false ? tr("Connected, but it needs you to sign in again.") : tr("Connected."))
                             : tr("Not connected."))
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
            }
        }
        .formStyle(.grouped)
        .confirmationDialog(examsQuestion, isPresented: $confirmExams) {
            Button(tr("Take the exams")) { model.startExams() }
            Button(tr("Cancel"), role: .cancel) {}
        }
    }

    private var schedulerText: String {
        guard let scheduler = model.details?.scheduler else { return tr("Background work: checking…") }
        if !scheduler.installed { return tr("Background work is off.") }
        if scheduler.loaded == false { return tr("Background work is installed but not running. Turn it off and on again.") }
        return tr("Background work is on.")
    }

    private var claudeText: String {
        guard let claude = model.details?.claude else { return tr("Checking…") }
        if !claude.anyInstalled { return tr("Claude Code and the Claude desktop app are not on this Mac.") }
        if claude.registeredEverywhere { return tr("QuestionMe is added to Claude.") }
        return tr("QuestionMe is not added to Claude yet.")
    }

    private var examsText: String {
        guard let exams = model.details?.exams else { return tr("Checking…") }
        if model.examsRunning { return tr("Running in the background.") }
        if exams.questionsToTake == 0 { return tr("Every topic's exam is passed.") }
        if let cost = exams.estimatedUsd {
            return tr("{count} questions still to take, about ${cost}.", ["count": String(exams.questionsToTake), "cost": cost])
        }
        return tr("{count} questions still to take.", ["count": String(exams.questionsToTake)])
    }

    private var examsQuestion: String {
        let exams = model.details?.exams
        let count = String(exams?.questionsToTake ?? 0)
        if let cost = exams?.estimatedUsd {
            return tr("Take {count} exam questions now, about ${cost}?", ["count": count, "cost": cost])
        }
        return tr("Take {count} exam questions now?", ["count": count])
    }
}

// MARK: - Health

struct HealthTab: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack {
                Text(tr("The same checks as questionme doctor, with a fix for each problem."))
                    .foregroundStyle(.secondary)
                Spacer()
                Button(tr("Check again")) { Task { await model.runDoctor() } }
                    .disabled(model.busy != nil)
            }
            LogBox(lines: (model.doctorOutput ?? "").components(separatedBy: "\n"), height: 390)
            Text(tr("Each fix is written as a command for Terminal. Most have a button in these settings instead: the model and key under Model, the limits under Costs, background work, Claude and the exams under Background."))
                .font(.caption).foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)
        }
        .padding(20)
        .task {
            if model.doctorOutput == nil && !model.isDemo { await model.runDoctor() }
        }
    }
}

// MARK: - About

struct AboutTab: View {
    @EnvironmentObject var model: AppModel
    @State private var confirmUninstall = false

    var body: some View {
        Form {
            Section {
                HStack(spacing: 14) {
                    AppIconView(size: 56)
                    VStack(alignment: .leading, spacing: 2) {
                        Text(verbatim: "QuestionMe").font(.title2.weight(.semibold))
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
                    }
                }
            }
            Section(tr("Updates")) {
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
            }
            Section(tr("Repair or remove")) {
                HStack {
                    Text(tr("Install QuestionMe again, keeping your settings and data."))
                    Spacer()
                    Button(tr("Reinstall")) { Task { await model.reinstall() } }
                        .disabled(model.busy != nil)
                }
                HStack {
                    Text(tr("Remove the background work, the Claude entries, QuestionMe and this app."))
                    Spacer()
                    Button(tr("Uninstall…")) { confirmUninstall = true }
                        .disabled(model.busy != nil)
                }
            }
            Section {
                Link(tr("Help for the Mac app"), destination: Links.macApp)
                Link(tr("QuestionMe on GitHub"), destination: Links.repo)
            }
        }
        .formStyle(.grouped)
        .confirmationDialog(tr("Uninstall QuestionMe?"), isPresented: $confirmUninstall) {
            Button(tr("Uninstall"), role: .destructive) { Task { await model.uninstall() } }
            Button(tr("Cancel"), role: .cancel) {}
        } message: {
            Text(tr("Your data folder and the keys in your keychain stay, so you can come back. The docs say how to delete them too."))
        }
    }
}
