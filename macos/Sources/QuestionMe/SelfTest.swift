import Foundation
import QuestionMeCore

/// `QuestionMe --self-test`: what the app does, without a window, for CI.
///
/// It installs QuestionMe with the bundled install.sh (from QUESTIONME_SOURCE when set),
/// sets it up with the mock model exactly as the setup window would, then runs every
/// command the windows use and checks the report after each. Set QUESTIONME_DATA_DIR to a
/// scratch folder: it changes settings there.
enum SelfTest {
    static func run() -> Int32 {
        setvbuf(stdout, nil, _IOLBF, 0)  // each line as it happens, so CI logs show timing
        final class Box: @unchecked Sendable { var code: Int32 = 1 }
        let box = Box()
        let done = DispatchSemaphore(value: 0)
        Task.detached {
            box.code = await body()
            done.signal()
        }
        done.wait()
        return box.code
    }

    struct Failure: Error, CustomStringConvertible {
        let description: String
    }

    static func check(_ ok: Bool, _ what: String, _ detail: @autoclosure () -> String = "") throws {
        if ok {
            print("ok   \(what)")
        } else {
            throw Failure(description: "\(what)\n\(detail())")
        }
    }

    static func body() async -> Int32 {
        do {
            try await steps()
            print("self-test: all passed")
            return 0
        } catch {
            print("FAIL \(error)")
            return 1
        }
    }

    static func steps() async throws {
        guard let facts = BundleFacts.from(.main) else {
            throw Failure(description: "Info.plist lacks QMEngineVersion or QMInstallRef")
        }
        try check(FileManager.default.fileExists(atPath: facts.installScript.path), "install.sh is in the app")
        let host = HostEnvironment.current()
        let runner = Runner(environment: host.variables)

        let installed = await Installer.install(facts, runner: runner) { print("  install: \($0)") }
        try check(installed.succeeded, "install.sh installs QuestionMe", installed.tail())
        guard let command = host.findCommand() else {
            throw Failure(description: "no questionme in \(host.commandCandidates.map(\.path))")
        }

        func state(full: Bool = false) async throws -> AppState {
            let result = await runner.run(command, CLI.appState(full: full))
            guard let report = AppState.decode(result.output) else {
                throw Failure(description: "app-state gave no report:\n\(result.output)")
            }
            return report
        }

        func run(_ args: [String], input: String? = nil) async throws -> CommandResult {
            let result = await runner.run(command, args, input: input)
            try check(result.succeeded, "questionme \(args.joined(separator: " "))", result.tail(30))
            return result
        }

        var report = try await state()
        try check(
            Installer.need(commandFound: true, state: report, required: facts.engineVersion) == .none,
            "the installed version is the one this app needs (\(facts.engineVersion))",
            "found \(report.version ?? "?")"
        )
        try check(report.schema == AppState.supportedSchema, "report schema \(report.schema)")
        try check(!report.isConfigured, "a new data folder is not set up yet")
        let banner = await runner.run(command, CLI.version).output
        try check(
            Installer.version(fromBanner: banner) == Version(report.version ?? ""),
            "questionme --version names the same version as the report", banner
        )

        // The setup window's request, with the mock model (no key, no network).
        let request = SetupRequest(
            provider: "mock", model: "mock", language: "zh-CN", reviewCap: "1.50", monthlyCap: "20",
            claude: false, schedule: false, mingstreet: false, check: true
        )
        let setup = try await run(request.arguments)
        // The public app never mentions Mingstreet (it comes with the private add-on).
        try check(!setup.output.contains("Mingstreet"), "setup says nothing about Mingstreet", setup.output)
        report = try await state(full: true)
        try check(report.mingstreet?.offered == false, "Mingstreet is not offered without the add-on")
        try check(report.isConfigured, "setup saved the model")
        try check(report.model?.provider == "mock", "the model is the mock one")
        try check(report.language == "zh-CN", "the language is Chinese")
        try check(report.spend?.limits.review == "1.50", "the review limit is $1.50")
        try check(report.spend?.limits.monthly == "20.00", "the monthly limit is $20")
        try check(report.providers?.count == 3, "the full report lists the providers")

        // Settings > Model and key: another model, then back, the way "Save and test" does it.
        for name in ["mock-other", "mock"] {
            let switched = SetupRequest(
                provider: "mock", model: name, claude: false, schedule: false, mingstreet: false, check: true
            )
            _ = try await run(switched.arguments)
            report = try await state(full: true)
            try check(report.model?.model == name, "the model is now \(name)")
            try check(report.language == "zh-CN", "switching the model keeps the language")
            try check(report.spend?.limits.review == "1.50", "switching the model keeps the limits")
        }

        // Settings > Costs.
        _ = try await run(CLI.setCap(.monthly, nil))
        _ = try await run(CLI.setCap(.reviewsPerDay, "3"))
        report = try await state()
        try check(report.spend?.limits.monthly == nil, "no monthly limit")
        try check(report.spend?.limits.reviewsPerDay == 3, "three scheduled reviews a day")

        // Settings > General, then back.
        _ = try await run(CLI.setLanguage("en"))
        report = try await state()
        try check(report.language == "en", "the language is English again")

        // The menu bar's pause and resume.
        _ = try await run(CLI.pause(days: 1))
        report = try await state()
        try check(report.isPaused, "paused for a day")
        _ = try await run(CLI.resume)
        report = try await state()
        try check(!report.isPaused, "resumed")

        // Settings > Model: a new key goes in on standard input, never as an argument.
        let save = SetupRequest(
            provider: "mock", model: "mock", key: "not-a-real-key", claude: false, schedule: false,
            mingstreet: false, check: true
        )
        try check(!save.arguments.contains("not-a-real-key"), "the key is not in the arguments")

        // The private add-on's Sign in button: the command is there, and refuses politely
        // while Mingstreet is not connected.
        let signIn = await runner.run(command, CLI.mingstreetSignIn)
        try check(signIn.status == 2, "app-sign-in waits for Mingstreet to be connected", signIn.output)

        // Settings > Health, and the light's "See what failed".
        let doctor = await runner.run(command, CLI.doctor)
        try check(!doctor.output.isEmpty, "questionme doctor prints its checks")
        _ = try await run(CLI.scheduleStatus)

        // The full report: the model dropdown's known models with prices, and the light.
        report = try await state(full: true)
        try check(!(report.knownModels?["anthropic"] ?? []).isEmpty, "the report lists known Anthropic models with prices")
        try check(report.background != nil, "the report says whether background work runs")
        try check(RunStatus.from(report, examsRunning: false).light == .red, "the light is red while background work is off")
        // The light's Start, then Turn off in Settings.
        _ = try await run(CLI.schedulerOn)
        report = try await state()
        try check(report.background?.installed == true, "Start turns background work on")
        let on = RunStatus.from(report, examsRunning: false)
        try check(on.light != .red, "the light is not red once background work is on", "\(on.kind)")
        _ = try await run(CLI.schedulerOff)
        report = try await state(full: true)
        try check(report.background?.installed == false, "Turn off turns it off")
        try check(RunStatus.from(report, examsRunning: false).light == .red, "the light is red again")
        try check(report.spend?.byKind?["exams"] != nil, "the report says what the month's money went to")
        try check(report.display?.fontSize != nil, "the report has the page's look")

        try await checkWatching(command: command, runner: runner, run: run, state: { try await state() })
        try await checkSettings(command: command, runner: runner, run: run)

        // The light's Stop the exams, with none running: it says so and changes nothing.
        let stopped = try await run(CLI.examsStop)
        try check(stopped.output.contains("No exams are running"), "Stop the exams with none running", stopped.output)
        // The mock model takes no exams: no warning that a review could ask nothing.
        try check(report.exams?.noTopicsYet != true, "no exam warning for the mock model", "\(String(describing: report.exams))")

        // The exams start in the background, writing to a log.
        let log = FileManager.default.temporaryDirectory.appendingPathComponent("qm-selftest-\(getpid()).log")
        try runner.launchDetached(command, ["--version"], logFile: log)
        var logged = ""
        for _ in 0..<50 {
            logged = (try? String(contentsOf: log, encoding: .utf8)) ?? ""
            if logged.contains("questionme") { break }
            try await Task.sleep(nanoseconds: 200_000_000)
        }
        try check(logged.contains("questionme"), "a background command writes its log", logged)

        // The questions window: the page starts and its login link opens it.
        try await checkPage(command: command, runner: runner)
    }

    static func object(in output: String) -> [String: Any] {
        guard let start = output.firstIndex(of: "{"), let end = output.lastIndex(of: "}") else { return [:] }
        return ((try? JSONSerialization.jsonObject(with: Data(output[start...end].utf8))) as? [String: Any]) ?? [:]
    }

    /// Watching: add a folder the way "Review something…" does, watch it, review it with the
    /// mock model, then stop watching.
    static func checkWatching(
        command: URL, runner: Runner,
        run: ([String], String?) async throws -> CommandResult,
        state: () async throws -> AppState
    ) async throws {
        let folder = FileManager.default.temporaryDirectory
            .appendingPathComponent("qm-selftest-project-\(getpid())")
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        try "TAX = 1.07\n\ndef price(x):\n    return x * TAX\n"
            .write(to: folder.appendingPathComponent("pricing.py"), atomically: true, encoding: .utf8)
        let allowed = try await run(CLI.allow(folder.path), nil)
        guard let locator = object(in: allowed.output)["locator"] as? String else {
            throw Failure(description: "app-allow gave no locator:\n\(allowed.output)")
        }
        _ = try await run(CLI.watch(locator), nil)
        var report = try await state()
        var target = report.targets?.first { $0.locator == locator }
        try check(target?.watch?.changes == true, "the folder is watched", "\(report.targets ?? [])")
        try check(report.watchedCount == 1, "the sidebar counts one watched thing")
        // The row's Options…: Saturdays only, then back, with at most one review in 12 hours.
        _ = try await run(CLI.watch(locator, changes: false, weekly: true, minHours: 12), nil)
        report = try await state()
        target = report.targets?.first { $0.locator == locator }
        try check(target?.watch?.changes == false && target?.watch?.weekly == true, "Options… keeps it for Saturdays only")
        try check(target?.watch?.minHours == 12, "Options… saves at most one review in 12 hours")
        _ = try await run(CLI.watch(locator, changes: true, weekly: true, minHours: 4), nil)
        _ = try await run(CLI.review(locator, intent: "check the tax rate"), nil)
        report = try await state()
        target = report.targets?.first { $0.locator == locator }
        try check(target?.lastReview?.status == "done", "the review shows under Watching", "\(String(describing: target))")
        guard let id = target?.id else { throw Failure(description: "no target") }
        _ = try await run(CLI.unwatch(id), nil)
        report = try await state()
        try check(report.watchedCount == 0, "stopped watching it")
        try check(report.targets?.contains { $0.locator == locator } == true, "a reviewed folder stays listed")
        // Scan… lists it as reviewed before (not watched), and its Watch watches it again.
        let scanned = try await run(CLI.scan(offline: true), nil)
        guard let scan = ScanReport.decode(scanned.output) else {
            throw Failure(description: "scan gave no report:\n\(scanned.output)")
        }
        let row = scan.groups.flatMap(\.items).first { $0.locator == locator }
        try check(row?.state == "reviewed" && row?.pickable == true, "Scan… lists the folder as reviewed before", scanned.output)
        try check(scan.groups.flatMap(\.items).filter { $0.locator == locator }.count == 1, "Scan… lists it once")
        try check(!scanned.output.lowercased().contains("mingstreet"), "Scan… says nothing about Mingstreet", scanned.output)
        let picks = try await run(CLI.watchPicks([locator]), nil)
        let picked = ScanPicks.decode(picks.output)?.picked.first
        try check(picked != nil && picked?.error == nil, "Watch in Scan… watches it", picks.output)
        report = try await state()
        try check(report.watchedCount == 1, "Scan… watched it")
        _ = try await run(CLI.unwatch(id), nil)
    }

    /// Settings: the list of every setting, changing one, a threshold, and the test
    /// notification following the switch.
    static func checkSettings(
        command: URL, runner: Runner, run: ([String], String?) async throws -> CommandResult
    ) async throws {
        func catalog() async throws -> SettingsCatalog {
            let listed = try await run(CLI.appSettings, nil)
            guard let found = SettingsCatalog.decode(listed.output) else {
                throw Failure(description: "app-settings gave no list:\n\(listed.output.prefix(2000))")
            }
            return found
        }
        var found = try await catalog()
        for group in ["notifications", "digest", "jobs", "reviews", "packs", "thresholds", "sources", "backups", "trades"] {
            try check(found.group(group) != nil, "Settings has \(group)")
        }
        let words = found.groups.flatMap { [$0.title] + $0.items.map(\.label) }.joined(separator: " ").lowercased()
        try check(!words.contains("mingstreet") && !words.contains("top pick"), "Settings never names Mingstreet")

        _ = try await run(CLI.appSet("notifications.desktop", "off"), nil)
        found = try await catalog()
        let desktop = found.group("notifications")?.items.first { $0.key == "notifications.desktop" }
        try check(desktop?.current == .bool(false), "notifications are off")
        let silent = try await run(["app-notify-test"], nil)
        try check(object(in: silent.output)["sent"] as? Bool == false, "no notification while they are off", silent.output)
        _ = try await run(CLI.appSet("notifications.desktop", "on"), nil)
        _ = try await run(CLI.appSet("notifications.quiet_start", "23:00"), nil)
        found = try await catalog()
        let quiet = found.group("notifications")?.items.first { $0.key == "notifications.quiet_start" }
        try check(quiet?.current == .string("23:00"), "quiet hours start at 23:00")
        let sent = try await run(["app-notify-test"], nil)
        try check(object(in: sent.output)["sent"] as? Bool == true, "a test notification is sent while they are on", sent.output)

        // A negative number is a value, not an option (`app-set -- key -30`).
        _ = try await run(CLI.appSet("postmortem.log_problem_loss_pct", "-30"), nil)
        found = try await catalog()
        let loss = found.groups.flatMap(\.items).first { $0.key == "postmortem.log_problem_loss_pct" }
        try check(loss?.current == .number(-30), "a negative value is saved", "\(String(describing: loss?.current))")

        let refused = await runner.run(command, CLI.appSet("digest.max_questions", "99"))
        try check(refused.status == 2 && object(in: refused.output)["error"] != nil, "a value out of range is refused", refused.output)
        _ = try await run(CLI.appSet("jobs.learning_report", "off"), nil)
        found = try await catalog()
        let job = found.group("jobs")?.items.first { $0.key == "jobs.learning_report" }
        try check(job?.current == .bool(false), "a job can be turned off")

        func thresholds() async throws -> [Threshold] {
            let listed = try await run(CLI.thresholds, nil)
            guard let rows = Threshold.decodeList(listed.output), !rows.isEmpty else {
                throw Failure(description: "no thresholds:\n\(listed.output.prefix(2000))")
            }
            return rows
        }
        let rows = try await thresholds()
        try check(rows.count > 100, "\(rows.count) thresholds listed")
        let row = rows[0]
        let mine = Threshold.shown(row.defaultValue + 1)
        _ = try await run(CLI.setThreshold(row.check, row.key, mine), nil)
        try check(
            try await thresholds().first { $0.id == row.id }?.yours == row.defaultValue + 1,
            "your own value for \(row.id) is saved"
        )
        _ = try await run(CLI.resetThreshold(row.check, row.key), nil)
        try check(try await thresholds().first { $0.id == row.id }?.yours == nil, "and reset to the pack's")

        _ = try await run(CLI.setDisplay("font-size", "17"), nil)
    }

    static func checkPage(command: URL, runner: Runner) async throws {
        let process = Process()
        process.executableURL = command
        process.arguments = ["web", "--no-open", "--idle-exit", "120"]
        process.environment = runner.environment
        let pipe = Pipe()
        process.standardOutput = pipe
        process.standardError = pipe
        try process.run()
        defer { process.terminate() }
        var seen = ""
        var link: URL?
        let reader = pipe.fileHandleForReading
        let started = Date()
        // Generous: the first start on a new Mac also has macOS check every new library.
        // The app shows "Opening your questions" meanwhile, and starts the page early.
        while link == nil && Date().timeIntervalSince(started) < 180 {
            let chunk = reader.availableData
            if chunk.isEmpty { break }
            seen += String(decoding: chunk, as: UTF8.self)
            link = WebPageLink.find(in: seen)
        }
        guard let link else { throw Failure(description: "no login link in:\n\(seen)") }
        let seconds = String(format: "%.1f", Date().timeIntervalSince(started))
        try check(true, "the page printed its login link after \(seconds) s")
        let session = URLSession(configuration: .ephemeral)
        let (data, response) = try await session.data(from: link)
        let status = (response as? HTTPURLResponse)?.statusCode ?? 0
        let page = String(decoding: data, as: UTF8.self)
        try check(status == 200 && page.contains("<html"), "the login link opens the questions page", "status \(status)")
        try check(
            WebPageLink.isOwnPage(response.url ?? link, page: link),
            "the page stays on this Mac's own address"
        )
    }
}
