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

        // Settings > Health.
        let doctor = await runner.run(command, CLI.doctor)
        try check(!doctor.output.isEmpty, "questionme doctor prints its checks")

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
