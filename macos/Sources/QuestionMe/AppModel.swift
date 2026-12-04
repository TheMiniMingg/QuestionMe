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

    @Published var phase: Phase = .starting
    /// The short report (waiting questions, pause, spend), refreshed every minute.
    @Published var state: AppState?
    /// The full report, for Settings.
    @Published var details: AppState?
    @Published var lang: Lang = .en {
        didSet { L10n.lang = lang }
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

    let facts: BundleFacts?
    let isDemo: Bool
    let page = PageServer()
    private(set) var host: HostEnvironment?
    private(set) var runner: Runner?
    private(set) var command: URL?
    private var timer: Timer?
    private var launching = false

    init(facts: BundleFacts? = BundleFacts.from(.main), demo: AppState? = nil, lang: Lang? = nil) {
        self.facts = facts
        self.isDemo = demo != nil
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

    private func startTimer() {
        timer?.invalidate()
        timer = Timer.scheduledTimer(withTimeInterval: 60, repeats: true) { _ in
            Task { @MainActor in await AppModel.shared.refresh() }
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
        apply(report)
        if full { details = report }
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
        } catch {
            lastTitle = tr("Take the exams")
            lastResult = CommandResult(status: -1, output: error.localizedDescription)
        }
    }

    // MARK: - Settings actions

    func setLanguage(_ new: Lang) async {
        let old = lang
        lang = new
        guard state?.isConfigured == true else { return }  // setup saves it
        let result = await run(CLI.setLanguage(new.rawValue), title: tr("Change the language"))
        if !result.succeeded { lang = old }
        page.reloadToken += 1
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

    func runDoctor() async {
        guard let runner, let command else { return }
        busy = tr("Checking")
        doctorOutput = await runner.run(command, CLI.doctor).output
        busy = nil
    }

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

    /// Exams are running: started from this app, or found running (setup, a terminal, or
    /// this app before it was reopened).
    var examsRunning: Bool { examsStarted || state?.examsRunning == true }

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
        guard let until = pause.until.flatMap(Self.parseDate) else { return tr("Paused until you resume") }
        return tr("Paused until {time}", ["time": Self.shortDate(until)])
    }

    var spendLine: String? {
        guard let spend = state?.spend else { return nil }
        if let cap = spend.limits.monthly {
            return tr("${spent} of ${cap} spent this month", ["spent": spend.monthUsd, "cap": cap])
        }
        return tr("${spent} spent this month (no monthly limit)", ["spent": spend.monthUsd])
    }

    static func parseDate(_ text: String) -> Date? {
        let f = ISO8601DateFormatter()
        f.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        if let d = f.date(from: text) { return d }
        f.formatOptions = [.withInternetDateTime]
        return f.date(from: text)
    }

    static func shortDate(_ date: Date) -> String {
        let f = DateFormatter()
        f.locale = Locale(identifier: L10n.lang == .zhCN ? "zh_CN" : "en_US")
        f.dateStyle = .medium
        f.timeStyle = .short
        return f.string(from: date)
    }
}
