import AppKit
import QuestionMeCore
import SwiftUI
import UniformTypeIdentifiers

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

    /// The sidebar's places: your questions, what is watched, every setting, and the manual.
    enum Section: String, CaseIterable, Identifiable {
        case questions, watching, settings, help
        var id: String { rawValue }
    }

    /// Parts of the Settings page other places jump to. The other parts are named by their
    /// group in `questionme app-settings` (notifications, jobs, thresholds...).
    enum SettingsPart: String {
        case model, spending, background, display, health, about
        case notifications, jobs
    }

    @Published var phase: Phase = .starting
    @Published var section: Section = .questions {
        didSet {
            // Back on Questions after something changed meanwhile: show it now.
            if section == .questions, oldValue != .questions, pageStale { refreshPage() }
            if section != oldValue, !travelling {
                record(Place(section: section, page: section == .questions ? pagePath : nil))
            }
        }
    }

    /// A place back and forward lead to: a part of the window and, on Questions, the page
    /// shown there (its path, such as `/reviews`).
    struct Place: Equatable {
        var section: Section
        var page: String?
    }

    /// Where you have been, for the window's back and forward arrows.
    @Published private(set) var history = History(Place(section: .questions, page: nil))
    /// The page shown on Questions now (its path), as the page last said.
    private(set) var pagePath: String?
    /// Set while back or forward moves: that move is not a new place.
    private var travelling = false
    /// A page back or forward asked for, until it has loaded.
    private var pageAsked: String?

    var canGoBack: Bool { history.canGoBack }
    var canGoForward: Bool { history.canGoForward }

    func goBack() {
        if let place = history.back() { go(to: place) }
    }

    func goForward() {
        if let place = history.forward() { go(to: place) }
    }

    private func go(to place: Place) {
        travelling = true
        section = place.section
        travelling = false
        if place.section == .questions, let path = place.page, path != pagePath {
            pageAsked = path
            page.show(path)
        }
    }

    private func record(_ place: Place) {
        history.record(place)
    }

    /// The page on Questions loaded `path` (a link on it, a form, or back and forward).
    func pageNavigated(_ path: String) {
        pagePath = path
        let here = history.current
        if let asked = pageAsked {
            // Back or forward asked for a page: where it landed is that place.
            pageAsked = nil
            if here.section == .questions, asked != path {
                history.replaceCurrent(Place(section: .questions, page: path))
            }
            return
        }
        guard section == .questions, here.section == .questions else { return }
        if here.page == nil {
            history.replaceCurrent(Place(section: .questions, page: path))  // its first page
        } else if here.page != path {
            record(Place(section: .questions, page: path))
        }
    }

    /// Opens a page of the questions window (a review, say) on Questions.
    func showPage(_ path: String) {
        travelling = true
        section = .questions
        travelling = false
        record(Place(section: .questions, page: path))
        if path != pagePath {
            pageAsked = path
            page.show(path)
        }
    }
    /// Settings scrolls to this part (a `SettingsPart` or a group id) when it is set, then
    /// it is cleared.
    @Published var settingsPart: String?
    /// The window to add something and review it is open.
    @Published var showAdd = false
    /// How many questions a review you start shows (Review now, Review something): one
    /// choice for both, remembered between launches. Scheduled reviews keep their own.
    @Published var reviewDepth = ReviewDepth(stored: UserDefaults.standard.string(forKey: "reviewDepth")) {
        didSet { UserDefaults.standard.set(reviewDepth.rawValue, forKey: "reviewDepth") }
    }
    /// Asks, with what they cost, whether to take the exams now (a page's or the Watching
    /// page's "Take the exams…").
    @Published var askExams = false
    /// The language of the manual's tab in Help; nil follows the app's language.
    @Published var helpLang: Lang?
    /// Help scrolls to this section (its id) when it is set, then it is cleared.
    @Published var helpTarget: String?
    /// Help in a sheet, before the window has its sidebar (installing, setup, a failure).
    @Published var showHelpSheet = false
    /// Help sections installed add-ons add (`questionme app-help`), by language.
    @Published private(set) var helpAddons: [Lang: String] = [:]
    /// QuestionMe on this Mac is newer than this app (updated in Terminal): Reinstall would
    /// move it back, so the app offers the download instead.
    @Published var installedNewer: String?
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
            installedNewer = version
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
            // Its own words are in English (the report is for programs): say in the app's
            // language what happened first.
            phase = .failed(tr("QuestionMe could not read its settings or data. What it said:") + "\n\n" + error)
            return
        }
        phase = report.isConfigured ? .ready : .setup
        installedNewer = nil
        startTimer()
        // The full report too: whether any topic is on yet (the warning before a review
        // that could ask nothing), and the exams' cost.
        if report.isConfigured { Task { await refresh(full: true) } }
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
    private var activation: NSObjectProtocol?

    private func startTimer() {
        if activation == nil {
            // Back from another app (where you may have answered in Claude or Terminal).
            activation = NotificationCenter.default.addObserver(
                forName: NSApplication.didBecomeActiveNotification, object: nil, queue: .main
            ) { _ in
                Task { @MainActor in await AppModel.shared.refresh() }
            }
        }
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

    func refresh(full: Bool = false, pageJustLoaded: Bool = false) async {
        guard !isDemo, let report = await readState(full: full) else { return }
        lastRefresh = Date()
        let examsEnded = state?.examsRunning == true && report.examsRunning != true
        apply(report)
        if full { details = report }
        noticeChanges(report, pageJustLoaded: pageJustLoaded)
        // Exams just finished: their topics are on now, so read the full report again.
        if examsEnded && !full { Task { await refresh(full: true) } }
        // A review the report shows (at work, or finished since) is no longer "starting".
        if !reviewsStarting.isEmpty, let targets = report.targets {
            for target in targets where target.running || startedAfterClick(target) {
                reviewsStarting.remove(target.locator)
            }
        }
    }

    private var clicked: [String: Date] = [:]

    // MARK: - Keeping the questions page current

    /// What the page shows, in short: open questions, answers to confirm, and each
    /// target's last review. When it changes, the page is out of date.
    private var pageSignature: String?
    /// Something changed while the page was not in view: it reloads when shown.
    private(set) var pageStale = false

    static func signature(_ report: AppState) -> String {
        let reviews = (report.targets ?? []).map { t in
            "\(t.id):\(t.lastReview?.id ?? "-"):\(t.lastReview?.status ?? "-"):\(t.openQuestions)"
        }
        return ([String(report.openQuestions), String(report.waiting?.proposals ?? 0)] + reviews)
            .joined(separator: "|")
    }

    private func noticeChanges(_ report: AppState, pageJustLoaded: Bool) {
        let now = Self.signature(report)
        defer { pageSignature = now }
        // The page itself just changed it (you answered there): it shows it already.
        guard !pageJustLoaded, let before = pageSignature, before != now else { return }
        if section == .questions, NSApp?.isActive ?? true {
            refreshPage()
        } else {
            pageStale = true
        }
    }

    /// Reloads the page unless you are typing in it (`PageWebView` checks).
    func refreshPage() {
        pageStale = false
        page.freshToken += 1
    }

    /// You were typing on the page when it was due to reload: it waits until shown again.
    func pageBusy() { pageStale = true }

    /// The page finished loading after a click there (an answer, Accept...): the badge and
    /// the menu bar follow at once instead of at the next minute.
    func pageLoaded() {
        Task { await refresh(pageJustLoaded: true) }
    }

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

    /// Stops the exams at work (`questionme exams stop`); finished ones keep their results.
    func stopExams() async {
        examsLaunched = nil
        await run(CLI.examsStop, title: tr("Stop the exams"))
    }

    /// No topic is on for the review model yet, so a review could only ask about context
    /// it is missing (until the exams are taken, or published results cover the model).
    var noTopicsYet: Bool { (details?.exams?.noTopicsYet ?? false) && !examsRunning }

    /// Shows the question "Take the exams now, about $…?" (see `askExams`).
    func askToTakeExams() {
        guard (details?.exams?.questionsToTake ?? 0) > 0, !examsRunning else {
            showSettings(.model)
            return
        }
        askExams = true
    }

    var examsQuestion: String {
        let exams = details?.exams
        let count = String(exams?.questionsToTake ?? 0)
        if let cost = exams?.estimatedUsd {
            return tr("Take {count} exam questions now, about ${cost}?", ["count": count, "cost": cost])
        }
        return tr("Take {count} exam questions now?", ["count": count])
    }

    /// Why a review now would ask little, and what fixes it, with the cost.
    var noTopicsNote: String {
        if let cost = details?.exams?.estimatedUsd {
            return tr("Your model has not passed any topic's exam yet, so a review can only ask about context it is missing, not about the math and logic in your work. The exams, taken once for about ${cost}, check your model on each topic and turn on the ones it passes.", ["cost": cost])
        }
        return tr("Your model has not passed any topic's exam yet, so a review can only ask about context it is missing, not about the math and logic in your work. The exams, taken once, check your model on each topic and turn on the ones it passes.")
    }

    // MARK: - Reviews and what is watched

    /// Starts `questionme review <locator> --yes` in the background (it can take minutes),
    /// writing to logs/reviews.log. The light shows it at work once it has begun.
    func reviewNow(_ locator: String, intent: String? = nil) {
        guard let runner, let command, let dir = (details ?? state)?.dataDir else { return }
        let log = URL(fileURLWithPath: dir).appendingPathComponent("logs/reviews.log")
        do {
            try runner.launchDetached(command, CLI.review(locator, intent: intent, depth: reviewDepth), logFile: log)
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

    /// Scan: everything QuestionMe can see, to pick what to watch. No model call, nothing
    /// changed. Returns the report, or what went wrong in words.
    func scan(offline: Bool = false) async -> (ScanReport?, String?) {
        guard let runner, let command else { return (nil, tr("QuestionMe is not installed yet.")) }
        let result = await runner.run(command, CLI.scan(offline: offline))
        if let report = ScanReport.decode(result.output), report.schema == ScanReport.supportedSchema {
            return (report, nil)
        }
        let tail = result.tail()
        return (nil, tail.isEmpty ? tr("The scan did not finish.") : tail)
    }

    /// Watches what was ticked in Scan. Returns what went wrong, in words, or nil.
    func watchPicks(_ locators: [String]) async -> String? {
        guard !locators.isEmpty else { return nil }
        let result = await run(CLI.watchPicks(locators), title: tr("Watch"), full: false)
        guard let picks = ScanPicks.decode(result.output) else {
            return result.succeeded ? nil : (result.tail().isEmpty ? tr("QuestionMe could not watch them.") : result.tail())
        }
        let failed = picks.picked.filter { $0.error != nil }
        section = .watching
        if failed.isEmpty { return nil }
        return failed.map { tr("{item}: {why}", ["item": $0.locator, "why": $0.error ?? ""]) }.joined(separator: "\n")
    }

    func unwatch(_ target: AppState.Target) async {
        await run(CLI.unwatch(target.id), title: tr("Stop watching"), full: false)
    }

    func watch(_ target: AppState.Target) async {
        await run(CLI.watch(target.locator), title: tr("Watch it"), full: false)
    }

    /// A watched row's Options…: which reviews it gets, and how often at most.
    @discardableResult
    func setWatch(_ target: AppState.Target, changes: Bool, weekly: Bool, minHours: Double) async -> Bool {
        let result = await run(
            CLI.watch(target.locator, changes: changes, weekly: weekly, minHours: minHours),
            title: tr("Watch options"), full: false
        )
        return result.succeeded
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

    // MARK: - Help

    /// Opens the manual, at one of its sections if given: in the sidebar's Help once the
    /// window is set up, in a sheet before that.
    func showHelp(_ sectionID: String? = nil) {
        if phase == .ready {
            section = .help
        } else {
            showHelpSheet = true
        }
        helpTarget = sectionID
    }

    /// The manual in one language, with what add-ons add after it.
    func helpManual(_ lang: Lang) -> HelpManual {
        let base = HelpManual.of(lang)
        guard let extra = helpAddons[lang], !extra.isEmpty else { return base }
        return base.adding(extra)
    }

    /// Reads the help sections add-ons add (most installs have none).
    func loadHelpAddons() async {
        guard !isDemo, let runner, let command else { return }
        let result = await runner.run(command, CLI.appHelp)
        guard result.succeeded, let found = Self.json(in: result.output)?["addons"] as? [String: Any]
        else { return }
        var addons: [Lang: String] = [:]
        for (code, text) in found {
            if let lang = Lang(code: code), let text = text as? String, !text.isEmpty { addons[lang] = text }
        }
        if addons != helpAddons { helpAddons = addons }
    }

    /// A link in the manual: another section, a part of the window, or a web page.
    func openHelpLink(_ link: ManualLink) {
        switch link {
        case .section(let id):
            helpTarget = id
            return
        case .web(let url):
            NSWorkspace.shared.open(url)
            return
        default:
            break
        }
        // The window's parts are there once QuestionMe is set up; the sheet before that
        // leaves those links as they are.
        guard phase == .ready else { return }
        showHelpSheet = false
        switch link {
        case .questions: section = .questions
        case .watching: section = .watching
        case .review:
            section = .watching
            showAdd = true
        case .settings(let part):
            section = .settings
            settingsPart = part
        case .section, .web: break
        }
    }

    // MARK: - Export

    /// An Export link on the page (or the File menu): asks where to save the file, then runs
    /// `questionme export-questions` there. Read-only: no model, no cost. Shows the file in the Finder
    /// once it is written; the result bar says why when it is not.
    func export(_ request: ExportRequest) {
        guard phase == .ready, runner != nil else { return }
        let panel = NSSavePanel()
        panel.title = tr("Export questions")
        panel.message = request.questionIds.count == 1
            ? tr("Save this question as {format}.", ["format": request.formatName])
            : tr("Save these questions as {format}.", ["format": request.formatName])
        panel.prompt = tr("Export")
        panel.nameFieldStringValue = request.suggestedName()
        panel.canCreateDirectories = true
        panel.isExtensionHidden = false
        if let type = UTType(filenameExtension: request.fileExtension) {
            panel.allowedContentTypes = [type]
        }
        let downloads = FileManager.default.urls(for: .downloadsDirectory, in: .userDomainMask).first
        if let downloads { panel.directoryURL = downloads }
        guard panel.runModal() == .OK, let url = panel.url else { return }
        Task {
            let result = await run(
                CLI.export(request, to: url.path), title: tr("Export questions"), full: false)
            if result.succeeded { NSWorkspace.shared.activateFileViewerSelecting([url]) }
        }
    }

    /// Every open question, in the order the questions page shows them now.
    func exportOpenQuestions(_ format: String) {
        var sort: String?
        if let path = pagePath, let items = URLComponents(string: path)?.queryItems,
           let picked = items.first(where: { $0.name == "sort" })?.value,
           ExportRequest.sorts.contains(picked)
        {
            sort = picked
        }
        export(ExportRequest(format: format, sort: sort))
    }

    /// A `questionme-app://` link on the page.
    func open(_ link: AppLink) {
        switch link {
        case .review: showAdd = true
        case .watching: section = .watching
        case .settings: showSettings()
        case .exams: askToTakeExams()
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
        } else if !result.output.trimmed.isEmpty {
            // Shown under the button, success or not: a failed Sign in to Webull ends with
            // what went wrong and what to do (a 401: the key's environment, Paper on or off).
            actionNote[group] = result.tail(result.succeeded ? 8 : 4)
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
        if state?.isConfigured == true, let runner, let command {  // during setup, setup saves it
            busy = tr("Change the language")
            let result = await runner.run(command, CLI.setLanguage(new.rawValue))
            busy = nil
            guard result.succeeded else {
                lastTitle = tr("Change the language")
                lastResult = result
                return
            }
            // Every window switches now; the report (and the words it carries) follows.
            Task { await refresh(full: true) }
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

    /// Whether Reinstall would move a newer QuestionMe (updated in Terminal) back to this
    /// app's version: then the app offers its own download instead.
    var reinstallWouldDowngrade: Bool {
        if installedNewer != nil { return true }
        guard let facts, let text = state?.version, let installed = Version(text) else { return false }
        return facts.engineVersion < installed
    }

    func reinstall() async {
        guard let facts, let runner else { return }
        if reinstallWouldDowngrade {
            lastTitle = tr("Reinstall QuestionMe")
            lastResult = CommandResult(status: -1, output: tr(
                "QuestionMe {version} on this Mac is newer than this app, so reinstalling would move it back. Download the newest app instead.",
                ["version": installedNewer ?? state?.version ?? "?"]
            ))
            return
        }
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
        case start, restart, resume, raiseLimit, seeFailures, stopExams

        var title: String {
            switch self {
            case .start: return tr("Start")
            case .restart: return tr("Restart")
            case .resume: return tr("Resume")
            case .raiseLimit: return tr("Raise the limit")
            case .seeFailures: return tr("See what failed")
            case .stopExams: return tr("Stop the exams")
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
        case .exams: return state?.examsRunning == true ? .stopExams : nil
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
        case .stopExams: await stopExams()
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
