import AppKit
import QuestionMeCore
import SwiftUI

/// Everything the windows and the menu bar show, and every action they take. Actions run
/// the `questionme` command line; the app keeps no settings of its own besides two
/// preferences (menu bar, open at login).
@MainActor
final class AppModel: ObservableObject {
    static let shared = AppModel()

    enum Phase: Equatable {
        case starting
        case installing
        case setup
        case ready
        case failed(String)
    }

    /// The sidebar's three places: your questions, what is watched, and every setting.
    enum Section: String, CaseIterable, Identifiable {
        case questions, watching, settings
        var id: String { rawValue }
    }

    /// Parts of the Settings page other places jump to. The other parts are named by their
    /// group in `questionme app-settings` (notifications, jobs, thresholds...).
    enum SettingsPart: String {
        case model, spending, background, display, health, about
        case notifications, jobs
    }

    @Published var phase: Phase = .starting
    @Published var section: Section = .questions
    /// Settings scrolls to this part (a `SettingsPart` or a group id) when it is set, then
    /// it is cleared.
    @Published var settingsPart: String?
    /// The window to add something and review it is open.
    @Published var showAdd = false
    /// Targets (by locator) whose review this app started and the report does not show yet.
    @Published var reviewsStarting: Set<String> = []
    /// The short report (waiting questions, pause, spend), refreshed every minute.
    @Published var state: AppState?
    /// The full report, for Settings.
    @Published var details: AppState?
    /// The app's language. Changing it redraws every window in it (see `languageChanged`).
    @Published var lang: Lang = .en {
        didSet {
            L10n.lang = lang
            if lang != oldValue { languageChanged() }
        }
    }
    @Published var installLines: [String] = []
    @Published var setupLines: [String] = []
    /// What is running now, in a few words; nil when nothing is.
    @Published var busy: String?
    /// The last command run from Settings, shown under "Details".
    @Published var lastResult: CommandResult?
    @Published var lastTitle = ""
    @Published var doctorOutput: String?
    @Published var updateNote: String?
    @Published var newerRelease: String?
    @Published var examsStarted = false
    /// Every other setting (`questionme app-settings`), for the Settings page.
    @Published var catalog: SettingsCatalog?
    /// The threshold table, read when it is first shown.
    @Published var thresholds: [Threshold]?
    /// What an action said (a test notification...), shown under its group.
    @Published var actionNote: [String: String] = [:]
    /// What the Health part shows: the doctor's checks or the recent runs.
    @Published var healthTitle = ""

    let facts: BundleFacts?
    let isDemo: Bool
    let page = PageServer()
    private(set) var host: HostEnvironment?
    private(set) var runner: Runner?
    private(set) var command: URL?
    private var timer: Timer?
    private var launching = false

    init(
        facts: BundleFacts? = BundleFacts.from(.main), demo: AppState? = nil, lang: Lang? = nil,
        catalog: SettingsCatalog? = nil
    ) {
        self.facts = facts
        self.isDemo = demo != nil
        self.catalog = catalog
        self.lang = lang ?? Lang.system
        L10n.lang = self.lang
        if let demo {
            state = demo
            details = demo
            phase = demo.isConfigured ? .ready : .setup
        }
    }

    // MARK: - Starting up

    /// Finds or installs QuestionMe, reads its report and picks the first screen.
    func start(force: Bool = false) async {
        guard !isDemo, !launching else { return }
        if !force, phase == .ready || phase == .setup { return }  // a window opened again
        launching = true
        defer { launching = false }
        phase = .starting
        let host = await Task.detached { HostEnvironment.current() }.value
        self.host = host
        let runner = Runner(environment: host.variables)
        self.runner = runner
        guard let facts else {
            phase = .failed(tr("This copy of the app is incomplete. Download it again from the QuestionMe releases page."))
            return
        }
        command = host.findCommand()
        var report = command == nil ? nil : await readState()
        var need = Installer.need(commandFound: command != nil, state: report, required: facts.engineVersion)
        if need == .unreadable, let command,
           let found = Installer.version(fromBanner: await runner.run(command, CLI.version).output),
           facts.engineVersion < found
        {
            // A newer QuestionMe that did not answer: installing would move it back.
            need = .newerThanApp(found.description)
        }
        if case .newerThanApp(let version) = need {
            phase = .failed(tr(
                "QuestionMe {version} on this Mac is newer than this app. Download the newest app from the QuestionMe releases page.",
                ["version": version]
            ))
            return
        }
        if need != .none {
            phase = .installing
            installLines = []
            let result = await Installer.install(facts, runner: runner, onLine: lineCollector(\.installLines))
            command = host.findCommand()
            report = command == nil ? nil : await readState()
            let still = Installer.need(commandFound: command != nil, state: report, required: facts.engineVersion)
            if !result.succeeded || still != .none {
                phase = .failed(
                    tr("QuestionMe could not be installed. Check your internet connection, then try again.")
                        + "\n\n" + result.tail()
                )
                return
            }
        }
        guard let report else {
            phase = .failed(tr("QuestionMe did not answer. Try again, or reinstall it from Settings."))
            return
        }
        apply(report)
        if let error = report.error {
            phase = .failed(error)
            return
        }
        phase = report.isConfigured ? .ready : .setup
        startTimer()
        // Start the questions page now: its first start on a new Mac can take a while, and
        // during setup that happens while you type.
        if let command { page.start(command: command, environment: runner.environment) }
    }


    /// Appends each printed line to `lines`, in order, keeping the last 400.
    private func lineCollector(_ lines: ReferenceWritableKeyPath<AppModel, [String]>) -> @Sendable (String) -> Void {
        { [weak self] line in
            DispatchQueue.main.async {
                MainActor.assumeIsolated {
                    guard let self else { return }
                    self[keyPath: lines].append(line)
                    if self[keyPath: lines].count > 400 { self[keyPath: lines].removeFirst(100) }
                }
            }
        }
    }

    /// Whether the app runs from the downloaded disk image (or a copy macOS moved aside)
    /// instead of Applications. It works, but opening at login and updates need Applications.
    var runsOutsideApplications: Bool {
        let path = Bundle.main.bundlePath
        return path.hasPrefix("/Volumes/") || path.contains("/AppTranslocation/")
    }

    private var lastRefresh = Date.distantPast

    /// Reads the report every minute, and every 10 seconds while something is at work, so
    /// the light changes soon after a review starts or ends.
    private func startTimer() {
        timer?.invalidate()
        timer = Timer.scheduledTimer(withTimeInterval: 10, repeats: true) { _ in
            Task { @MainActor in
                let model = AppModel.shared
                let busy = model.status.isBusy || !model.reviewsStarting.isEmpty
                if busy || Date().timeIntervalSince(model.lastRefresh) >= 60 {
                    await model.refresh()
                }
            }
        }
    }

    private func apply(_ report: AppState) {
        state = report
        if report.isConfigured, let lang = Lang(code: report.language), lang != self.lang {
            self.lang = lang
        }
    }

    // MARK: - Running the command line

    func readState(full: Bool = false, online: Bool = false) async -> AppState? {
        guard let runner, let command else { return nil }
        let result = await runner.run(command, CLI.appState(full: full, online: online))
        return AppState.decode(result.output)
    }

    func refresh(full: Bool = false) async {
        guard !isDemo, let report = await readState(full: full) else { return }
        lastRefresh = Date()
        apply(report)
        if full { details = report }
        // A review the report shows (at work, or finished since) is no longer "starting".
        if !reviewsStarting.isEmpty, let targets = report.targets {
            for target in targets where target.running || startedAfterClick(target) {
                reviewsStarting.remove(target.locator)
            }
        }
    }

    private var clicked: [String: Date] = [:]

    private func startedAfterClick(_ target: AppState.Target) -> Bool {
        guard let when = clicked[target.locator], let last = target.lastReview,
            let at = RunStatus.parseDate(last.at)
        else { return false }
        return at >= when.addingTimeInterval(-5)
    }

    /// Runs `questionme <args>`, shows what it printed under "Details", and reads the
    /// report again so every window shows the change.
    @discardableResult
    func run(_ args: [String], title: String, input: String? = nil, full: Bool = true) async -> CommandResult {
        guard let runner, let command else {
            return CommandResult(status: -1, output: tr("QuestionMe is not installed yet."))
        }
        busy = title
        let result = await runner.run(command, args, input: input)
        busy = nil
        lastTitle = title
        lastResult = result
        await refresh(full: full)
        return result
    }

    // MARK: - Setup

    /// The setup window's last step: `questionme setup --yes ...`, then the exams if asked.
    func runSetup(_ request: SetupRequest, takeExams: Bool) async -> CommandResult {
        guard let runner, let command else {
            return CommandResult(status: -1, output: tr("QuestionMe is not installed yet."))
        }
        setupLines = []
        busy = tr("Setting up")
        let result = await runner.run(
            command, request.arguments, input: request.stdin, onLine: lineCollector(\.setupLines)
        )
        busy = nil
        await refresh(full: true)
        if result.succeeded, takeExams {
            startExams()
        }
        return result
    }

    func finishSetup() {
        phase = .ready
        startTimer()
    }

    /// `questionme exams run --yes`, in the background, writing to logs/exams.log.
    func startExams() {
        guard let runner, let command, let dir = (details ?? state)?.dataDir else { return }
        guard ((details ?? state)?.exams?.questionsToTake ?? 1) > 0 else { return }
        let log = URL(fileURLWithPath: dir).appendingPathComponent("logs/exams.log")
        do {
            try runner.launchDetached(command, CLI.examsRun, logFile: log)
            examsStarted = true
            examsLaunched = Date()
        } catch {
            lastTitle = tr("Take the exams")
            lastResult = CommandResult(status: -1, output: error.localizedDescription)
        }
    }

    // MARK: - Reviews and what is watched

    /// Starts `questionme review <locator> --yes` in the background (it can take minutes),
    /// writing to logs/reviews.log. The light shows it at work once it has begun.
    func reviewNow(_ locator: String, intent: String? = nil) {
        guard let runner, let command, let dir = (details ?? state)?.dataDir else { return }
        let log = URL(fileURLWithPath: dir).appendingPathComponent("logs/reviews.log")
        do {
            try runner.launchDetached(command, CLI.review(locator, intent: intent), logFile: log)
            reviewsStarting.insert(locator)
            clicked[locator] = Date()
            Task {
                try? await Task.sleep(nanoseconds: 3_000_000_000)
                await refresh()
            }
            // Gave up waiting: the review may have stopped at once (its log says why).
            Task {
                try? await Task.sleep(nanoseconds: 120_000_000_000)
                reviewsStarting.remove(locator)
            }
        } catch {
            lastTitle = tr("Review now")
            lastResult = CommandResult(status: -1, output: error.localizedDescription)
        }
    }

    /// Adds a folder, repository or page: lets QuestionMe read it, watches it if asked, and
    /// reviews it now if asked. Returns what went wrong, in words, or nil.
    func add(_ target: String, intent: String?, watch: Bool, review: Bool) async -> String? {
        let allowed = await run(CLI.allow(target), title: tr("Add"), full: false)
        guard allowed.succeeded, let locator = Self.locator(in: allowed.output) else {
            return allowed.output.isEmpty ? tr("QuestionMe could not add it.") : Self.error(in: allowed.output)
        }
        if watch {
            let watched = await run(CLI.watch(locator), title: tr("Watch it"), full: false)
            if !watched.succeeded { return watched.output }
        }
        if review { reviewNow(locator, intent: intent) }
        section = .watching
        return nil
    }

    func unwatch(_ target: AppState.Target) async {
        await run(CLI.unwatch(target.id), title: tr("Stop watching"), full: false)
    }

    func watch(_ target: AppState.Target) async {
        await run(CLI.watch(target.locator), title: tr("Watch it"), full: false)
    }

    /// The `locator` from `app-allow`'s JSON.
    static func locator(in output: String) -> String? {
        json(in: output)?["locator"] as? String
    }

    static func error(in output: String) -> String {
        (json(in: output)?["error"] as? String) ?? output
    }

    static func json(in output: String) -> [String: Any]? {
        guard let start = output.firstIndex(of: "{"), let end = output.lastIndex(of: "}") else { return nil }
        return (try? JSONSerialization.jsonObject(with: Data(output[start...end].utf8))) as? [String: Any]
    }

    /// Opens Settings at one of its parts.
    func showSettings(_ part: SettingsPart? = nil) {
        section = .settings
        settingsPart = part?.rawValue
    }

    /// A `questionme-app://` link on the page.
    func open(_ link: AppLink) {
        switch link {
        case .review: showAdd = true
        case .watching: section = .watching
        case .settings: showSettings()
        }
    }

    // MARK: - Every other setting

    func loadCatalog() async {
        guard !isDemo, let runner, let command else { return }
        let result = await runner.run(command, CLI.appSettings)
        if let found = SettingsCatalog.decode(result.output) { catalog = found }
    }

    /// Saves one setting from the catalog. True when it was saved; otherwise the result bar
    /// says why, in QuestionMe's words.
    @discardableResult
    func setSetting(_ item: SettingsCatalog.Item, _ new: JSONValue) async -> Bool {
        guard let runner, let command else { return false }
        busy = item.label
        let result = await runner.run(
            command, CLI.appSet(item.key, SettingsCatalog.Item.argument(kind: item.kind, new))
        )
        busy = nil
        lastTitle = item.label
        lastResult = result.succeeded
            ? CommandResult(status: 0, output: "")
            : CommandResult(status: result.status, output: Self.error(in: result.output))
        await loadCatalog()
        if item.key.hasPrefix("jobs.") { await refresh() }
        return result.succeeded
    }

    /// Saves an optional key from Settings > Keys and tokens on standard input (empty:
    /// removes the stored one). It is never an argument and never shown again.
    func setSecret(_ item: SettingsCatalog.Item, _ value: String) async {
        guard let runner, let command else { return }
        let name = String(item.key.dropFirst("secret.".count))
        busy = item.label
        let result = await runner.run(command, CLI.appSecret(name), input: value)
        busy = nil
        lastTitle = item.label
        lastResult = result.succeeded
            ? CommandResult(status: 0, output: "")
            : CommandResult(status: result.status, output: Self.error(in: result.output))
        await loadCatalog()
    }

    /// A button under a group (Back up now, Send a test notification...).
    func runAction(_ action: SettingsCatalog.Action, group: String) async {
        let result = await run(action.args, title: action.label, full: false)
        if action.id == "notify-test" {
            actionNote[group] = Self.notifyNote(result.output)
        } else if result.succeeded, !result.output.trimmed.isEmpty {
            actionNote[group] = result.tail(8)
        }
        await loadCatalog()
    }

    /// What the test notification did, in words.
    static func notifyNote(_ output: String) -> String {
        let answer = json(in: output) ?? [:]
        if answer["sent"] as? Bool == true {
            if answer["via"] as? String == "terminal-notifier" {
                return tr("Sent. If nothing appeared, allow notifications for terminal-notifier in System Settings > Notifications.")
            }
            return tr("Sent. If nothing appeared, open System Settings > Notifications and allow Script Editor: macOS lists QuestionMe's notifications under it.")
        }
        if answer["why"] as? String == "off" {
            return tr("Desktop notifications are off. Turn them on above, then try again.")
        }
        if let error = answer["error"] as? String {
            return tr("It did not work: {error}", ["error": error])
        }
        return tr("This computer has no way to show notifications.")
    }

    func loadThresholds() async {
        guard !isDemo, let runner, let command else { return }
        let result = await runner.run(command, CLI.thresholds)
        thresholds = Threshold.decodeList(result.output) ?? thresholds
    }

    /// Your own value for one threshold; empty goes back to the pack's.
    func setThreshold(_ threshold: Threshold, _ text: String) async {
        let value = text.trimmed
        let args = value.isEmpty
            ? CLI.resetThreshold(threshold.check, threshold.key)
            : CLI.setThreshold(threshold.check, threshold.key, value)
        await run(args, title: "\(threshold.check) \(threshold.key)", full: false)
        await loadThresholds()
        await loadCatalog()
    }

    /// The doctor's checks, or (when something failed) the recent runs.
    func showHealth(runs: Bool) async {
        guard let runner, let command else { return }
        busy = tr("Checking")
        healthTitle = runs ? tr("Recent runs") : tr("Checks")
        doctorOutput = await runner.run(command, runs ? CLI.scheduleStatus : CLI.doctor).output
        busy = nil
    }

    // MARK: - Settings actions

    /// One look setting of the questions page; the page reloads to show it.
    func setDisplay(_ name: String, _ value: String) async {
        let result = await run(CLI.setDisplay(name, value), title: tr("Change the look"), full: false)
        if result.succeeded { page.reloadToken += 1 }
    }

    func startBackground() async {
        await run(CLI.schedulerOn, title: tr("Turn on background work"))
    }

    /// Saves the language first, so the page and the list of settings are read in it, then
    /// switches every window (`languageChanged`).
    func setLanguage(_ new: Lang) async {
        guard new != lang else { return }
        if state?.isConfigured == true {  // during setup, setup saves it
            let result = await run(CLI.setLanguage(new.rawValue), title: tr("Change the language"))
            guard result.succeeded else { return }
        }
        lang = new
        lastTitle = tr("Change the language")
        lastResult = CommandResult(status: 0, output: "")
        // Settings is drawn again in the new language: stay where the language was changed.
        if section == .settings { settingsPart = SettingsPart.display.rawValue }
    }

    /// Everything shown in words that came from the old language goes: the windows are
    /// drawn again (`.id(model.lang)`), the page reloads, the list of settings is read again
    /// in the new language, and a command's old output is cleared.
    private func languageChanged() {
        doctorOutput = nil
        healthTitle = ""
        actionNote = [:]
        lastResult = nil
        updateNote = nil
        page.reloadToken += 1
        guard !isDemo else { return }
        Task { await loadCatalog() }
    }

    func pause(days: Int?) async {
        await run(CLI.pause(days: days), title: tr("Pause"))
    }

    func resume() async {
        await run(CLI.resume, title: tr("Resume"))
    }

    /// Private add-on only: connects Mingstreet if needed, then signs in in the browser.
    func signInToMingstreet() async {
        if details?.mingstreet?.connected != true {
            let connected = await run(CLI.connectMingstreet, title: tr("Connect Mingstreet"))
            guard connected.succeeded, details?.mingstreet?.connected == true else { return }
        }
        await run(CLI.mingstreetSignIn, title: tr("Sign in to Mingstreet"))
    }

    func runDoctor() async { await showHealth(runs: false) }

    func checkForUpdates() async {
        updateNote = nil
        newerRelease = nil
        busy = tr("Checking for updates")
        let report = await readState(online: true)
        busy = nil
        guard let latest = report?.latestRelease, let newest = Version(latest) else {
            updateNote = tr("Could not reach GitHub to check. Try again later.")
            return
        }
        if let mine = facts.flatMap({ Version($0.appVersion) }), mine < newest {
            newerRelease = latest
            updateNote = tr("Version {version} is out.", ["version": latest])
        } else {
            updateNote = tr("You have the newest version.")
        }
    }

    func reinstall() async {
        guard let facts, let runner else { return }
        busy = tr("Reinstalling QuestionMe")
        installLines = []
        let result = await Installer.install(facts, runner: runner, onLine: lineCollector(\.installLines))
        busy = nil
        lastTitle = tr("Reinstall QuestionMe")
        lastResult = result
        if let host { command = host.findCommand() }
        await refresh(full: true)
    }

    /// Removes what setup added (scheduler, Claude entries), then the command, then the app.
    /// The data folder and keychain items stay, as `questionme uninstall` says.
    func uninstall() async {
        let removed = await run(CLI.uninstall, title: tr("Uninstall QuestionMe"), full: false)
        guard removed.succeeded else { return }
        page.stop()
        if let host, let runner, let uv = Installer.findUV(in: host) {
            _ = await runner.run(uv, ["tool", "uninstall", "questionme"])
        }
        NSWorkspace.shared.recycle([Bundle.main.bundleURL]) { _, _ in
            Task { @MainActor in NSApp.terminate(nil) }
        }
    }

    // MARK: - Shown everywhere

    /// When this app last started the exams. Until the report shows the run (it holds a
    /// lock while it runs), it counts as running for a minute.
    private var examsLaunched: Date?

    /// Exams are running: the report says so (started here, in setup, in a terminal, or by
    /// this app before it was reopened), or this app started them a moment ago. Once they
    /// end, the light goes back to what it was.
    var examsRunning: Bool {
        if state?.examsRunning == true { return true }
        guard let at = examsLaunched else { return false }
        return Date().timeIntervalSince(at) < 60
    }

    /// The light: running, paused, off, or what needs you.
    var status: RunStatus { RunStatus.from(state, examsRunning: examsRunning) }

    /// The light's title: running, off, paused...
    var statusTitle: String {
        switch status.kind {
        case .unknown: return tr("Checking…")
        case .off: return tr("Not running")
        case .stopped: return tr("Stopped")
        case .starting: return tr("Starting")
        case .paused: return tr("Paused")
        case .capped: return tr("Monthly limit reached")
        case .attention: return tr("Running, but something failed")
        case .reviewing(let names):
            return names.count == 1
                ? tr("Reviewing {name}", ["name": names[0]])
                : tr("Reviewing {count} things", ["count": String(names.count)])
        case .exams: return tr("Taking its exams")
        case .running: return tr("Running")
        }
    }

    /// One or two sentences under the title: what it means and what happens next.
    var statusDetail: String {
        switch status.kind {
        case .unknown: return ""
        case .off:
            return tr("Background work is off, so nothing is checked on its own. Reviews you start still run.")
        case .stopped(let lastTick):
            guard let lastTick else { return tr("Background work was turned on a while ago but has not checked anything since. Restart it.") }
            return tr("Its last check was {ago}, so it has stopped.", ["ago": Self.ago(lastTick)])
        case .starting: return tr("Background work is on. Its first check is a few minutes away.")
        case .paused(let until):
            guard let until else { return tr("Nothing runs on a schedule until you resume.") }
            return tr("Nothing runs on a schedule until {time}.", ["time": Self.when(until)])
        case .capped:
            return tr("This month's spend reached its limit, so nothing more runs until next month or a higher limit.")
        case .attention(let failures):
            return failures == 1
                ? tr("1 run failed in the last day.")
                : tr("{count} runs failed in the last day.", ["count": String(failures)])
        case .reviewing: return tr("Its questions appear under Questions when it ends.")
        case .exams: return tr("Your model is answering its exam questions. Each topic turns on once its exam passes.")
        case .running(let next):
            guard let next else { return tr("Watching for changes.") }
            return tr("Next check: {when}.", ["when": Self.when(next)])
        }
    }

    /// Where and with what it runs: "On this Mac, with claude-opus-5-5".
    var runsOnLine: String? {
        guard let model = state?.model?.model else { return nil }
        return tr("On this Mac, with {model}", ["model": model])
    }

    /// The light's button, if it has one.
    enum StatusAction {
        case start, restart, resume, raiseLimit, seeFailures

        var title: String {
            switch self {
            case .start: return tr("Start")
            case .restart: return tr("Restart")
            case .resume: return tr("Resume")
            case .raiseLimit: return tr("Raise the limit")
            case .seeFailures: return tr("See what failed")
            }
        }
    }

    var statusAction: StatusAction? {
        guard state?.isConfigured == true else { return nil }
        switch status.kind {
        case .off: return .start
        case .stopped: return .restart
        case .paused: return .resume
        case .capped: return .raiseLimit
        case .attention: return .seeFailures
        default: return nil
        }
    }

    func perform(_ action: StatusAction) async {
        switch action {
        case .start, .restart: await startBackground()
        case .resume: await resume()
        case .raiseLimit: showSettings(.spending)
        case .seeFailures:
            showSettings(.health)
            await showHealth(runs: true)
        }
    }

    var waitingLine: String {
        let n = state?.openQuestions ?? 0
        let proposals = state?.waiting?.proposals ?? 0
        var line = n == 0
            ? tr("No questions waiting")
            : n == 1 ? tr("1 question waiting") : tr("{count} questions waiting", ["count": String(n)])
        if proposals > 0 {
            line += " · " + tr("{count} answers from Claude to confirm", ["count": String(proposals)])
        }
        return line
    }

    var pauseLine: String? {
        guard let pause = state?.pause, pause.paused else { return nil }
        guard let until = pause.until.flatMap(RunStatus.parseDate) else { return tr("Paused until you resume") }
        return tr("Paused until {time}", ["time": Self.shortDate(until)])
    }

    var spendLine: String? {
        guard let spend = state?.spend else { return nil }
        if let cap = spend.limits.monthly {
            return tr("${spent} of ${cap} spent this month", ["spent": spend.monthUsd, "cap": cap])
        }
        return tr("${spent} spent this month (no monthly limit)", ["spent": spend.monthUsd])
    }

    static func shortDate(_ date: Date) -> String {
        let f = DateFormatter()
        f.locale = Locale(identifier: L10n.lang == .zhCN ? "zh_CN" : "en_US")
        f.dateStyle = .medium
        f.timeStyle = .short
        return f.string(from: date)
    }

    /// A time today as "7:30 PM", another day as "Sat 9:00 AM" (in this Mac's time zone).
    static func when(_ date: Date, now: Date = Date()) -> String {
        let f = DateFormatter()
        f.locale = Locale(identifier: L10n.lang == .zhCN ? "zh_CN" : "en_US")
        if Calendar.current.isDate(date, inSameDayAs: now) {
            f.dateStyle = .none
            f.timeStyle = .short
        } else if date.timeIntervalSince(now) < 6 * 86_400, date > now {
            f.setLocalizedDateFormatFromTemplate("EEE jmm")
        } else {
            f.setLocalizedDateFormatFromTemplate("MMMd jmm")
        }
        return f.string(from: date)
    }

    /// "5 min ago", "3 h ago", "2 days ago".
    static func ago(_ date: Date, now: Date = Date()) -> String {
        let minutes = Int(now.timeIntervalSince(date) / 60)
        if minutes < 1 { return tr("just now") }
        if minutes < 90 { return tr("{n} min ago", ["n": String(minutes)]) }
        let hours = minutes / 60
        if hours < 48 { return tr("{n} h ago", ["n": String(hours)]) }
        return tr("{n} days ago", ["n": String(hours / 24)])
    }
}
