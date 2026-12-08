import Foundation
import XCTest

@testable import QuestionMeCore

final class VersionTests: XCTestCase {
    func testParsesReleaseNumbersAndTags() {
        XCTAssertEqual(Version("0.3.0")?.parts, [0, 3, 0])
        XCTAssertEqual(Version("v0.1.2")?.parts, [0, 1, 2])
        XCTAssertEqual(Version("0.3.0.dev1")?.parts, [0, 3, 0])
        XCTAssertNil(Version("main"))
        XCTAssertNil(Version(""))
        XCTAssertNil(Version("1..2"))
    }

    func testComparesPartByPart() {
        XCTAssertLessThan(Version("0.2.0")!, Version("0.3.0")!)
        XCTAssertLessThan(Version("0.9.9")!, Version("0.10.0")!)
        XCTAssertEqual(Version("0.3")!, Version("0.3.0")!)
        XCTAssertFalse(Version("0.3.1")! < Version("0.3.0")!)
    }
}

final class AppStateTests: XCTestCase {
    static let report = """
        warning: something printed before the JSON
        {"schema": 1, "version": "0.3.0", "installed_from": "0.3.0", "data_dir": "/tmp/qm",
         "language": "zh-CN", "system_language": null, "configured": true,
         "model": {"provider": "anthropic", "model": "claude-opus-5-5", "base_url": null,
                   "price_known": true,
                   "key": {"needed": true, "stored": true, "source": "keychain", "env_var": null,
                           "in_keychain": true}},
         "waiting": {"open_questions": 3, "proposals": 1},
         "pause": {"paused": true, "until": "2026-12-05T21:00:00+00:00"},
         "spend": {"month_usd": "1.25", "limits": {"monthly": null, "review": "2.00",
                   "call": "2.00", "scheduled-review": "1.00", "reviews-per-day": 20}},
         "step_models": [{"purpose": "review:investigate", "provider": "openai_compatible",
                          "model": "deepseek-flash"}],
         "providers": [{"id": "anthropic", "default_model": "claude-opus-5-5", "needs_key": true,
                        "key_optional": true, "needs_base_url": false}],
         "scheduler": {"installed": true, "loaded": null},
         "claude": {"code_installed": true, "code_registered": true, "desktop_installed": false,
                    "desktop_registered": false},
         "exams": {"questions_to_take": 435, "packs_to_take": 30, "estimated_usd": "3.67",
                   "topics_on": 0, "topics_total": 31},
         "mingstreet": {"offered": false, "connected": false, "signed_in": null},
         "a_field_from_a_newer_version": [1, 2, 3]}
        """

    func testDecodesTheFullReport() throws {
        let state = try XCTUnwrap(AppState.decode(Self.report))
        XCTAssertTrue(state.isConfigured)
        XCTAssertEqual(state.language, "zh-CN")
        XCTAssertEqual(state.openQuestions, 3)
        XCTAssertTrue(state.isPaused)
        XCTAssertEqual(state.model?.key?.source, "keychain")
        XCTAssertNil(state.spend?.limits.monthly)
        XCTAssertEqual(state.spend?.limits.scheduledReview, "1.00")
        XCTAssertEqual(state.spend?.limits.reviewsPerDay, 20)
        XCTAssertEqual(state.stepModels?.first?.purpose, "review:investigate")
        XCTAssertEqual(state.exams?.questionsToTake, 435)
        XCTAssertEqual(state.exams?.estimatedUsd, "3.67")
        XCTAssertEqual(state.exams?.noTopicsYet, true)  // a review could only ask about context
        XCTAssertEqual(state.claude?.registeredEverywhere, true)
        XCTAssertEqual(state.mingstreet?.offered, false)
    }

    func testAnErrorReportStillDecodes() throws {
        let state = try XCTUnwrap(AppState.decode(#"{"schema": 1, "version": "0.3.0", "error": "bad settings"}"#))
        XCTAssertEqual(state.error, "bad settings")
        XCTAssertFalse(state.isConfigured)
    }

    func testAnOlderCommandLinesUsageErrorIsNoReport() {
        XCTAssertNil(AppState.decode("Usage: questionme [OPTIONS] COMMAND\nError: No such command 'app-state'."))
    }
}

final class InstallerTests: XCTestCase {
    let needed = Version("0.3.0")!

    func state(_ version: String?, schema: Int = 1) -> AppState {
        var s = AppState(schema: schema)
        s.version = version
        return s
    }

    func testInstallsWhenMissingUnreadableOrOlder() {
        XCTAssertEqual(Installer.need(commandFound: false, state: nil, required: needed), .missing)
        XCTAssertEqual(Installer.need(commandFound: true, state: nil, required: needed), .unreadable)
        XCTAssertEqual(Installer.need(commandFound: true, state: state("0.2.0"), required: needed), .older("0.2.0"))
        XCTAssertEqual(Installer.need(commandFound: true, state: state(nil), required: needed), .unreadable)
        XCTAssertEqual(Installer.need(commandFound: true, state: state("0.3.0", schema: 0), required: needed), .unreadable)
    }

    func testNeverMovesANewerQuestionMeBack() {
        XCTAssertEqual(Installer.need(commandFound: true, state: state("0.3.0"), required: needed), .none)
        XCTAssertEqual(Installer.need(commandFound: true, state: state("0.4.1"), required: needed), .none)
        // A report the app cannot read yet: the app needs updating, not QuestionMe.
        XCTAssertEqual(
            Installer.need(commandFound: true, state: state("0.9.0", schema: 2), required: needed),
            .newerThanApp("0.9.0")
        )
    }

    func testNamesTheInstallStepFromInstallShLinesOnly() {
        XCTAssertNil(Installer.step(in: ["Resolved 40 packages"]))
        XCTAssertEqual(Installer.step(in: ["questionme-install: using uv at /x/uv", "Downloading cpython"]), .usingUV)
        XCTAssertEqual(Installer.step(in: ["questionme-install: installing uv, the Python tool"]), .installingUV)
        XCTAssertEqual(Installer.step(in: ["questionme-install: installing questionme 0.4.0", "Built questionme"]), .installing)
        XCTAssertEqual(Installer.step(in: ["questionme-install: adding back /x"]), .addOns)
        XCTAssertEqual(Installer.step(in: ["questionme-install: installed: questionme 0.4.0"]), .installed)
        XCTAssertEqual(Installer.step(in: ["questionme-install: error: no network"]), .failed)
        // The setup and PATH notes after the install never take it back to "Installing".
        XCTAssertEqual(Installer.step(in: [
            "questionme-install: installing questionme 0.4.0",
            "questionme-install: installed: questionme 0.4.0",
            "questionme-install: skipping setup. Run `questionme setup` when you are ready.",
            "questionme-install: open a new terminal to use `questionme` (it is in /x).",
        ]), .installed)
        XCTAssertEqual(Installer.step(in: ["questionme-install: could not look up the latest release, so installing from main"]), .installing)
    }

    func testReadsTheVersionFromTheBanner() {
        XCTAssertEqual(Installer.version(fromBanner: "questionme 0.3.0 (installed from 0.3.0)\n"), Version("0.3.0"))
        XCTAssertEqual(Installer.version(fromBanner: "warning: x\nquestionme 1.2.10 (installed from main)"), Version("1.2.10"))
        XCTAssertNil(Installer.version(fromBanner: "Usage: questionme [OPTIONS]\nNo such command 'app-state'."))
    }

    func testInstallsTheAppsOwnVersionUnlessTestsSayOtherwise() {
        let facts = BundleFacts(appVersion: "0.3.0", engineVersion: needed, installRef: "0.3.0", resources: URL(fileURLWithPath: "/x"))
        XCTAssertEqual(
            Installer.environment(for: facts, base: [:]),
            ["QUESTIONME_NO_SETUP": "1", "QUESTIONME_VERSION": "0.3.0"]
        )
        XCTAssertEqual(
            Installer.environment(for: facts, base: ["QUESTIONME_SOURCE": "/src"]),
            ["QUESTIONME_NO_SETUP": "1"]
        )
    }
}

final class CommandsTests: XCTestCase {
    func testSetupNeverPutsTheKeyInTheArguments() {
        let request = SetupRequest(
            provider: "openai_compatible", model: "deepseek-flash", baseURL: " https://api.deepseek.com ",
            priceIn: "0.30", priceOut: "1.20", key: "  sk-secret  ", language: "zh-CN",
            reviewCap: "2.00", monthlyCap: "50", claude: true, schedule: false
        )
        XCTAssertEqual(request.arguments, [
            "setup", "--yes", "--provider", "openai_compatible", "--model", "deepseek-flash",
            "--base-url", "https://api.deepseek.com", "--price-in", "0.30", "--price-out", "1.20",
            "--key-stdin", "--language", "zh-CN", "--review-cap", "2.00", "--monthly-cap", "50",
            "--claude", "--no-schedule", "--check", "--no-exams",
        ])
        XCTAssertEqual(request.stdin, "sk-secret")
        XCTAssertFalse(request.arguments.contains { $0.contains("sk-secret") })
    }

    func testAnEmptyKeyKeepsTheStoredOne() {
        let request = SetupRequest(provider: "anthropic", model: "claude-opus-5-5", key: "   ", mingstreet: false)
        XCTAssertNil(request.stdin)
        XCTAssertFalse(request.arguments.contains("--key-stdin"))
        XCTAssertTrue(request.arguments.contains("--no-mingstreet"))
        XCTAssertFalse(request.arguments.contains("--claude"))
    }

    func testLimitsAndPause() {
        XCTAssertEqual(CLI.setCap(.monthly, nil), ["caps", "set", "monthly", "none"])
        XCTAssertEqual(CLI.setCap(.scheduledReview, "0.50"), ["caps", "set", "scheduled-review", "0.50"])
        XCTAssertEqual(CLI.pause(days: 7), ["pause", "--days", "7"])
        XCTAssertEqual(CLI.pause(days: nil), ["pause"])
        XCTAssertEqual(CLI.appState(full: true, online: true), ["app-state", "--full", "--online"])
    }

    func testAmounts() {
        XCTAssertEqual(Amount.dollars("$2.50"), "2.50")
        XCTAssertEqual(Amount.dollars(" 50 "), "50")
        XCTAssertNil(Amount.dollars("-1"))
        XCTAssertNil(Amount.dollars("1e9"))
        XCTAssertNil(Amount.dollars("100001"))
        XCTAssertNil(Amount.dollars("2,50"))
        XCTAssertEqual(Amount.count("3"), "3")
        XCTAssertNil(Amount.count("501"))
    }

    func testFindsThePagesLoginLink() {
        let printed = "QuestionMe web page, on this computer only.\n\n  http://127.0.0.1:52811/login?t=Ab_c-9\n\nPress Ctrl+C"
        let link = WebPageLink.find(in: printed)
        XCTAssertEqual(link?.absoluteString, "http://127.0.0.1:52811/login?t=Ab_c-9")
        XCTAssertTrue(WebPageLink.isOwnPage(URL(string: "http://127.0.0.1:52811/reviews")!, page: link!))
        XCTAssertFalse(WebPageLink.isOwnPage(URL(string: "http://127.0.0.1:9999/")!, page: link!))
        XCTAssertFalse(WebPageLink.isOwnPage(URL(string: "https://github.com/")!, page: link!))
        XCTAssertNil(WebPageLink.find(in: "no link here"))
    }

    func testBackAndForwardRememberThePageButNeverTheLoginLink() {
        XCTAssertEqual(WebPageLink.place(of: URL(string: "http://127.0.0.1:52811/reviews/rev_1")!), "/reviews/rev_1")
        XCTAssertEqual(WebPageLink.place(of: URL(string: "http://127.0.0.1:52811/?q=q_1")!), "/?q=q_1")
        XCTAssertEqual(WebPageLink.place(of: URL(string: "http://127.0.0.1:52811")!), "/")
        XCTAssertNil(WebPageLink.place(of: URL(string: "http://127.0.0.1:52811/login?t=Ab_c-9")!))
    }
}

final class HistoryTests: XCTestCase {
    func testGoesBackAndForwardLikeABrowser() {
        var history = History("questions")
        XCTAssertFalse(history.canGoBack)
        history.record("settings")
        history.record("settings")  // where you are already: not a new place
        history.record("watching")
        XCTAssertEqual(history.places, ["questions", "settings", "watching"])
        XCTAssertEqual(history.back(), "settings")
        XCTAssertEqual(history.back(), "questions")
        XCTAssertNil(history.back())
        XCTAssertTrue(history.canGoForward)
        XCTAssertEqual(history.forward(), "settings")
        // Somewhere new drops what was ahead.
        history.record("questions")
        XCTAssertEqual(history.places, ["questions", "settings", "questions"])
        XCTAssertFalse(history.canGoForward)
        history.replaceCurrent("watching")
        XCTAssertEqual(history.current, "watching")
    }

    func testKeepsOnlyTheNewestPlaces() {
        var history = History(0, limit: 3)
        for n in 1...5 { history.record(n) }
        XCTAssertEqual(history.places, [3, 4, 5])
        XCTAssertEqual(history.back(), 4)
        XCTAssertEqual(history.back(), 3)
        XCTAssertNil(history.back())
    }
}

final class RunnerTests: XCTestCase {
    func testRunsAndStreamsLinesAndFeedsStandardInput() async {
        final class Lines: @unchecked Sendable {
            var all: [String] = []
            let lock = NSLock()
            func add(_ line: String) { lock.lock(); all.append(line); lock.unlock() }
        }
        let lines = Lines()
        let runner = Runner(environment: ProcessInfo.processInfo.environment)
        let result = await runner.run(
            URL(fileURLWithPath: "/bin/sh"), ["-c", "read key; echo \"got $key\"; echo 两行; exit 3"],
            input: "secret"
        ) { lines.add($0) }
        XCTAssertEqual(result.status, 3)
        XCTAssertEqual(lines.all, ["got secret", "两行"])
        XCTAssertEqual(result.output, "got secret\n两行\n")
    }

    func testAProgramThatIsMissingIsAFailureNotACrash() async {
        let runner = Runner(environment: [:])
        let result = await runner.run(URL(fileURLWithPath: "/nonexistent/questionme"), [])
        XCTAssertFalse(result.succeeded)
    }
}

final class EnvironmentTests: XCTestCase {
    func testPathStartsWithUvsFolderAndKeepsTheLoginShells() {
        let home = URL(fileURLWithPath: "/Users/you")
        let env = HostEnvironment.makeVariables(
            base: ["PATH": "/usr/bin:/bin", "FORCE_COLOR": "1"], home: home,
            loginShellPath: "/opt/homebrew/bin:/Users/you/.npm/bin:/usr/bin"
        )
        let path = env["PATH"]!.split(separator: ":").map(String.init)
        XCTAssertEqual(path.first, "/Users/you/.local/bin")
        XCTAssertTrue(path.contains("/Users/you/.npm/bin"))
        XCTAssertEqual(path.filter { $0 == "/usr/bin" }.count, 1)
        XCTAssertNil(env["FORCE_COLOR"])
        XCTAssertEqual(env["NO_COLOR"], "1")
    }

    func testFindsQuestionMeOnPathAfterUvsFolder() {
        let env = HostEnvironment(
            home: URL(fileURLWithPath: "/Users/you"),
            variables: ["PATH": "/Users/you/.local/bin:/opt/homebrew/bin:relative/bin:/usr/bin"]
        )
        XCTAssertEqual(env.commandCandidates.map(\.path), [
            "/Users/you/.local/bin/questionme",
            "/opt/homebrew/bin/questionme",
            "/usr/bin/questionme",
        ])
    }

    func testFindsTheMarkedPath() {
        XCTAssertEqual(HostEnvironment.between("motd\n__QM_PATH__/a:/b__QM_END__", "__QM_PATH__", "__QM_END__"), "/a:/b")
        XCTAssertNil(HostEnvironment.between("nothing", "__QM_PATH__", "__QM_END__"))
    }
}

final class LanguageTests: XCTestCase {
    func testLanguageCodes() {
        XCTAssertEqual(Lang(code: "zh-CN"), .zhCN)
        XCTAssertEqual(Lang(code: "zh-Hans-CN"), .zhCN)
        XCTAssertEqual(Lang(code: "en-US"), .en)
        XCTAssertNil(Lang(code: "zh-Hant-TW"))
        XCTAssertNil(Lang(code: "fr"))
    }

    func testTranslatesAndFillsPlaceholders() {
        L10n.lang = .zhCN
        defer { L10n.lang = .en }
        XCTAssertEqual(tr("{count} questions waiting", ["count": "3"]), "3 个问题待处理")
        L10n.lang = .en
        XCTAssertEqual(tr("{count} questions waiting", ["count": "3"]), "3 questions waiting")
    }

    /// English, Chinese, English again: every word the app has comes back in English, and
    /// every one has Chinese in between.
    func testEveryWordSwitchesBothWays() {
        defer { L10n.lang = .en }
        let han = try! NSRegularExpression(pattern: "[\\u4e00-\\u9fff]")
        func chinese(_ text: String) -> Bool {
            han.firstMatch(in: text, range: NSRange(text.startIndex..., in: text)) != nil
        }
        for (key, zh) in ZH {
            L10n.lang = .en
            let first = tr(key)
            L10n.lang = .zhCN
            let middle = tr(key)
            L10n.lang = .en
            let again = tr(key)
            XCTAssertEqual(first, again, key)
            XCTAssertEqual(again, key, key)
            XCTAssertEqual(middle, zh, key)
            XCTAssertFalse(chinese(again) && !chinese(key), key)
        }
    }

    func testLocaleFollowsTheLanguage() {
        XCTAssertEqual(Lang.zhCN.locale.identifier, "zh_CN")
        XCTAssertEqual(Lang.en.locale.identifier, "en_US")
    }
}

final class ExternalLinkTests: XCTestCase {
    func testWebPagesMailAndEditorsOpen() {
        for link in ["https://github.com/a/b/blob/c/x.py#L3", "http://example.com", "mailto:a@b.c",
                     "vscode://file/Users/me/repo/x.py:12", "cursor://file/Users/me/repo/x.py:12"] {
            XCTAssertEqual(ExternalLink.action(for: URL(string: link)!), .open, link)
        }
    }

    func testLocalFilesAreShownNotOpened() {
        XCTAssertEqual(ExternalLink.action(for: URL(string: "file:///Users/me/repo/run.command")!), .reveal)
    }

    func testEverythingElseIsIgnored() {
        for link in ["smb://server/share", "javascript:alert(1)", "x-apple.systempreferences:", "ssh://host"] {
            XCTAssertEqual(ExternalLink.action(for: URL(string: link)!), .ignore, link)
        }
    }
}

final class AppLinkTests: XCTestCase {
    func testThePagesButtonsOpenPartsOfTheApp() {
        XCTAssertEqual(ExternalLink.action(for: URL(string: "questionme-app://review")!), .app(.review))
        XCTAssertEqual(ExternalLink.action(for: URL(string: "questionme-app://watching")!), .app(.watching))
        XCTAssertEqual(ExternalLink.action(for: URL(string: "QuestionMe-App://Settings")!), .app(.settings))
        XCTAssertEqual(ExternalLink.action(for: URL(string: "questionme-app://exams")!), .app(.exams))
        XCTAssertEqual(ExternalLink.action(for: URL(string: "questionme-app://uninstall")!), .ignore)
    }
}

final class WatchingTests: XCTestCase {
    static let report = """
        {"schema": 1, "configured": true,
         "spend": {"month_usd": "24.85", "limits": {"monthly": "50.00"},
                   "by_kind": {"exams": {"usd": "21.30", "calls": 412},
                               "reviews": {"usd": "3.30", "calls": 24}}},
         "background": {"installed": true, "last_tick": "2026-12-05T00:55:00+00:00",
                        "late": false, "next": "2026-12-05T01:15:00+00:00",
                        "jobs": [{"name": "morning_digest", "next": "2026-12-07T08:45:00-05:00",
                                  "active": true},
                                 {"name": "trade_check", "next": null, "active": false}]},
         "activity": {"reviews_running": [], "reviews_queued": 0, "failed_runs": 0,
                      "missed_runs": 0, "failed_reviews": 0},
         "targets": [{"id": "tgt_1", "name": "proj", "kind": "document",
                      "locator": "file:/Users/me/proj",
                      "watch": {"changes": true, "weekly": true, "min_hours": 12},
                      "open_questions": 2, "running": false,
                      "last_review": {"id": "rev_1", "at": "2026-12-05T01:03:22.035603+00:00",
                                      "status": "done", "questions": 3}},
                     {"id": "tgt_2", "name": "acme/billing", "kind": "repo",
                      "locator": "github:acme/billing", "watch": null, "open_questions": 0,
                      "running": false, "last_review": null}],
         "display": {"font-size": 15, "line-height": 1.5, "high-contrast": false,
                     "theme": "system"},
         "known_models": {"anthropic": [{"id": "claude-sonnet-5-5", "price_in": "2",
                                         "price_out": "10", "exam_questions": 435,
                                         "exam_usd": "1.83"}]},
         "exams_running": false}
        """

    func testDecodesWhatIsWatchedAndWhatRuns() throws {
        let state = try XCTUnwrap(AppState.decode(Self.report))
        XCTAssertEqual(state.watchedCount, 1)
        XCTAssertEqual(state.targets?.first?.lastReview?.status, "done")
        XCTAssertEqual(state.background?.jobs?.filter(\.active).map(\.name), ["morning_digest"])
        XCTAssertEqual(state.spend?.byKind?["exams"]?.usd, "21.30")
        XCTAssertEqual(state.display?.fontSize, 15)
        XCTAssertEqual(state.display?.highContrast, false)
        XCTAssertEqual(state.knownModels?["anthropic"]?.first?.examUsd, "1.83")
        XCTAssertEqual(state.examsRunning, false)
        XCTAssertEqual(state.targets?.first?.watch?.minHours, 12)
        // A time with fractions of a second.
        XCTAssertNotNil(RunStatus.parseDate(state.targets?.first?.lastReview?.at ?? ""))
    }

    func testCommandsForWatching() {
        XCTAssertEqual(CLI.allow("/Users/me/proj"), ["app-allow", "/Users/me/proj"])
        XCTAssertEqual(CLI.review("file:/x", intent: "  "), ["review", "file:/x", "--yes"])
        XCTAssertEqual(CLI.review("file:/x", intent: "the tax rate"),
                       ["review", "file:/x", "--yes", "--intent", "the tax rate"])
        // The usual depth is the CLI's own default, so it is not passed.
        XCTAssertEqual(CLI.review("file:/x", depth: .standard), ["review", "file:/x", "--yes"])
        XCTAssertEqual(CLI.review("file:/x", intent: "rates", depth: .deep),
                       ["review", "file:/x", "--yes", "--depth", "deep", "--intent", "rates"])
        XCTAssertEqual(CLI.review("file:/x", depth: .quick), ["review", "file:/x", "--yes", "--depth", "quick"])
        XCTAssertEqual(ReviewDepth(stored: "deep"), .deep)
        XCTAssertEqual(ReviewDepth(stored: "bottomless"), .standard)
        XCTAssertEqual(ReviewDepth(stored: nil), .standard)
        XCTAssertEqual(CLI.watch("file:/x"), ["watch", "file:/x"])
        XCTAssertEqual(
            CLI.watch("file:/x", changes: false, weekly: true, minHours: 12),
            ["watch", "file:/x", "--no-changes", "--weekly", "--min-hours", "12"]
        )
        XCTAssertEqual(CLI.watch("file:/x", changes: true, weekly: false, minHours: 0.5).suffix(3),
                       ["--no-weekly", "--min-hours", "0.5"])
        XCTAssertEqual(WatchHours.argument(1000), "168")
        XCTAssertEqual(CLI.unwatch("tgt_1"), ["unwatch", "tgt_1"])
        XCTAssertEqual(CLI.examsStop, ["exams", "stop"])
    }
}

final class LightTests: XCTestCase {
    let now = RunStatus.parseDate("2026-12-05T01:00:00+00:00")!

    func state(_ patch: String) -> AppState {
        AppState.decode("""
            {"schema": 1, "configured": true,
             "spend": {"month_usd": "10.00", "limits": {"monthly": "50.00"}},
             "pause": {"paused": false, "until": null},
             \(patch)}
            """)!
    }

    let ticking = #""background": {"installed": true, "last_tick": "2026-12-05T00:57:00+00:00", "late": false, "next": "2026-12-05T01:15:00+00:00"}"#
    let quiet = #""activity": {"reviews_running": [], "reviews_queued": 0, "failed_runs": 0, "missed_runs": 0, "failed_reviews": 0}"#

    func testGreenWhileRunning() {
        let status = RunStatus.from(state("\(ticking), \(quiet)"), examsRunning: false, now: now)
        XCTAssertEqual(status.kind, .running(next: RunStatus.parseDate("2026-12-05T01:15:00+00:00")))
        XCTAssertEqual(status.light, .green)
        XCTAssertFalse(status.isBusy)
    }

    func testRedWhenOff() {
        let off = #""background": {"installed": false, "last_tick": null, "late": true, "next": null}"#
        XCTAssertEqual(RunStatus.from(state("\(off), \(quiet)"), examsRunning: false).kind, .off)
        XCTAssertEqual(RunStatus.from(state("\(off), \(quiet)"), examsRunning: false).light, .red)
    }

    func testRedWhenItStoppedTicking() {
        let late = #""background": {"installed": true, "last_tick": "2026-12-04T20:00:00+00:00", "late": true, "next": null}"#
        let status = RunStatus.from(state("\(late), \(quiet)"), examsRunning: false)
        XCTAssertEqual(status.light, .red)
        if case .stopped(let last) = status.kind { XCTAssertNotNil(last) } else { XCTFail("\(status.kind)") }
    }

    func testYellowWhileStartingOrPaused() {
        let fresh = #""background": {"installed": true, "installed_at": "2026-12-05T00:55:00+00:00", "last_tick": null, "late": true, "next": null}"#
        XCTAssertEqual(RunStatus.from(state("\(fresh), \(quiet)"), examsRunning: false, now: now).kind, .starting)
        let paused = AppState.decode("""
            {"schema": 1, "pause": {"paused": true, "until": null}, \(ticking), \(quiet)}
            """)!
        XCTAssertEqual(RunStatus.from(paused, examsRunning: false).kind, .paused(until: nil))
        XCTAssertEqual(RunStatus.from(paused, examsRunning: false).light, .yellow)
    }

    func testRedWhenItWasTurnedOnLongAgoAndNeverChecked() {
        let stuck = #""background": {"installed": true, "installed_at": "2026-12-04T22:00:00+00:00", "last_tick": null, "late": true, "next": null}"#
        let status = RunStatus.from(state("\(stuck), \(quiet)"), examsRunning: false, now: now)
        XCTAssertEqual(status.kind, .stopped(lastTick: nil))
        XCTAssertEqual(status.light, .red)
        // An older QuestionMe does not say when it was turned on: still "starting".
        let older = #""background": {"installed": true, "last_tick": null, "late": true, "next": null}"#
        XCTAssertEqual(RunStatus.from(state("\(older), \(quiet)"), examsRunning: false, now: now).kind, .starting)
    }

    func testRedAtTheMonthlyLimitAndAfterFailures() {
        let capped = AppState.decode("""
            {"schema": 1, "spend": {"month_usd": "50.00", "limits": {"monthly": "50.00"}}, \(ticking), \(quiet)}
            """)!
        XCTAssertEqual(RunStatus.from(capped, examsRunning: false).kind, .capped)
        let failed = #""activity": {"reviews_running": [], "reviews_queued": 0, "failed_runs": 1, "missed_runs": 0, "failed_reviews": 1}"#
        XCTAssertEqual(RunStatus.from(state("\(ticking), \(failed)"), examsRunning: false).kind, .attention(failures: 2))
    }

    func testGreenAndBusyWhileReviewingOrTakingExams() {
        let reviewing = #""activity": {"reviews_running": [{"review_id": "r", "target_id": "t", "target": "proj", "started": null}], "reviews_queued": 0, "failed_runs": 0, "missed_runs": 0, "failed_reviews": 0}"#
        // Even while background work is off: a review you started runs.
        let off = #""background": {"installed": false, "last_tick": null, "late": true, "next": null}"#
        let status = RunStatus.from(state("\(off), \(reviewing)"), examsRunning: false)
        XCTAssertEqual(status.kind, .reviewing(["proj"]))
        XCTAssertTrue(status.isBusy)
        XCTAssertEqual(RunStatus.from(state("\(ticking), \(quiet)"), examsRunning: true).kind, .exams)
    }

    func testGrayBeforeTheFirstReport() {
        XCTAssertEqual(RunStatus.from(nil, examsRunning: false).light, .gray)
        XCTAssertEqual(RunStatus.from(AppState.decode(#"{"schema": 1}"#), examsRunning: false).light, .gray)
    }
}

final class SettingsCatalogTests: XCTestCase {
    static let catalog = """
        {"schema": 1, "groups": [
          {"id": "notifications", "title": "Notifications", "help": null,
           "items": [{"key": "notifications.desktop", "kind": "bool", "label": "Desktop notifications",
                      "value": true},
                     {"key": "notifications.quiet_start", "kind": "time", "label": "Quiet from",
                      "value": "22:00", "optional": true}],
           "actions": [{"id": "notify-test", "label": "Send a test notification",
                        "args": ["app-notify-test"]}]},
          {"id": "sources", "title": "Sources", "items": [
             {"key": "connectors.mcp_servers", "kind": "records", "label": "MCP servers",
              "value": [{"name": "files", "transport": "stdio", "env": ["A=1"]}],
              "fields": [{"key": "name", "kind": "text", "label": "Name"},
                         {"key": "transport", "kind": "choice", "label": "Transport",
                          "choices": [{"value": "stdio", "label": "Program"},
                                      {"value": "http", "label": "Web address"}]}]},
             {"key": "packs.off", "kind": "multi", "label": "Packs off", "value": ["fx"]},
             {"key": "digest.max_questions", "kind": "int", "label": "At most", "value": 5,
              "min": 1, "max": 10}],
           "actions": []}]}
        """

    func testDecodesGroupsItemsAndActions() throws {
        let catalog = try XCTUnwrap(SettingsCatalog.decode(Self.catalog))
        let notifications = try XCTUnwrap(catalog.group("notifications"))
        XCTAssertEqual(notifications.items.first?.current, .bool(true))
        XCTAssertEqual(notifications.actions.first?.args, ["app-notify-test"])
        let servers = try XCTUnwrap(catalog.group("sources")?.items.first)
        XCTAssertEqual(servers.fields?.count, 2)
        XCTAssertEqual(servers.fields?[1].label(of: "http"), "Web address")
        XCTAssertEqual(servers.current.array.first?.object["env"]?.strings, ["A=1"])
        let most = try XCTUnwrap(catalog.group("sources")?.items.last)
        XCTAssertEqual(most.min, 1)
        XCTAssertEqual(most.current.text, "5")
    }

    func testWhatAppSetIsGiven() {
        typealias Item = SettingsCatalog.Item
        XCTAssertEqual(Item.argument(kind: "bool", .bool(false)), "off")
        XCTAssertEqual(Item.argument(kind: "bool", .bool(true)), "on")
        XCTAssertEqual(Item.argument(kind: "time", .string("23:00")), "23:00")
        XCTAssertEqual(Item.argument(kind: "time", .null), "")
        XCTAssertEqual(Item.argument(kind: "int", .number(3)), "3")
        XCTAssertEqual(Item.argument(kind: "number", .number(0.5)), "0.5")
        XCTAssertEqual(Item.argument(kind: "multi", .list(["fx", "rates"])), #"["fx","rates"]"#)
        XCTAssertEqual(Item.argument(kind: "paths", .list(["/Users/me/a b"])), #"["/Users/me/a b"]"#)
        XCTAssertEqual(
            Item.argument(kind: "records", .array([.object(["name": .string("x"), "timeout_seconds": .number(30)])])),
            #"[{"name":"x","timeout_seconds":30}]"#
        )
        XCTAssertEqual(Item.argument(kind: "map", .object(["review": .string("anthropic/claude-sonnet-5-5")])),
                       #"{"review":"anthropic/claude-sonnet-5-5"}"#)
    }

    func testCommandsForSettings() {
        XCTAssertEqual(CLI.appSet("notifications.desktop", "off"), ["app-set", "--", "notifications.desktop", "off"])
        XCTAssertEqual(CLI.appSet("postmortem.log_problem_loss_pct", "-30").suffix(2), ["postmortem.log_problem_loss_pct", "-30"])
        XCTAssertEqual(CLI.setThreshold("FIN-CR-007", "required_conditions", "4"),
                       ["thresholds", "set", "FIN-CR-007", "required_conditions", "4"])
        XCTAssertEqual(CLI.resetThreshold("FIN-CR-007", "required_conditions"),
                       ["thresholds", "reset", "FIN-CR-007", "required_conditions"])
    }

    func testThresholds() throws {
        let rows = try XCTUnwrap(Threshold.decodeList("""
            [{"check": "FIN-CR-007", "key": "required_conditions", "pack": "core_reasoning",
              "default": 3.0, "yours": null, "kind": "judgement call",
              "condition": "required_conditions >= 3"},
             {"check": "FIN-RK-002", "key": "max_drawdown", "pack": "risk", "default": 0.25,
              "yours": 0.2, "kind": "design choice", "condition": "max_drawdown > 0.25"}]
            """))
        XCTAssertEqual(rows.count, 2)
        XCTAssertEqual(rows[0].id, "FIN-CR-007/required_conditions")
        XCTAssertEqual(Threshold.shown(rows[0].defaultValue), "3")
        XCTAssertEqual(Threshold.shown(rows[1].defaultValue), "0.25")
        XCTAssertEqual(rows[1].yours, 0.2)
        XCTAssertTrue(rows[1].matches("drawdown"))
        XCTAssertTrue(rows[1].matches("risk"))
        XCTAssertFalse(rows[1].matches("volatility"))
    }
}

final class HelpManualTests: XCTestCase {
    /// The same lines as macos/scripts/gen_help.py's `shape`: kind and text length (in code
    /// points) of each block, per section.
    static func shape(_ manual: HelpManual) -> [String] {
        func block(_ b: HelpManual.Block) -> String {
            func n(_ text: String) -> String { String(text.unicodeScalars.count) }
            switch b {
            case .heading(let t): return "heading:" + n(t)
            case .paragraph(let t): return "paragraph:" + n(t)
            case .note(let t): return "note:" + n(t)
            case .code(let t): return "code:" + n(t)
            case .bullets(let items): return "bullets:" + items.map(n).joined(separator: "+")
            case .numbered(let items): return "numbered:" + items.map(n).joined(separator: "+")
            case .table(let rows):
                return "table:" + rows.map { $0.map(n).joined(separator: "+") }.joined(separator: "/")
            }
        }
        return ["intro " + manual.intro.map(block).joined(separator: " ")]
            + manual.sections.map { $0.id + " " + $0.blocks.map(block).joined(separator: " ") }
    }

    func testReadsTheManualExactlyAsThePythonReaderDoes() {
        XCTAssertEqual(Self.shape(.en), HelpText.enShape)
        XCTAssertEqual(Self.shape(.zhCN), HelpText.zhCNShape)
    }

    func testBothLanguagesHaveTheSameSections() {
        XCTAssertFalse(HelpManual.en.title.isEmpty)
        XCTAssertGreaterThanOrEqual(HelpManual.en.sections.count, 15)
        XCTAssertEqual(HelpManual.en.sections.map(\.id), HelpManual.zhCN.sections.map(\.id))
        XCTAssertEqual(HelpManual.of(.zhCN), HelpManual.zhCN)
    }

    func testSearchKeepsTheSectionsThatMentionIt() {
        let found = HelpManual.en.matching("webull").map(\.id)
        XCTAssertTrue(found.contains("trades"))
        XCTAssertFalse(found.contains("glossary"))
        XCTAssertEqual(HelpManual.en.matching("  ").count, HelpManual.en.sections.count)
        XCTAssertTrue(HelpManual.zhCN.matching("模拟交易").map(\.id).contains("trades"))
    }

    func testLinksLeadToASectionThePartOfTheAppOrTheWeb() {
        XCTAssertEqual(ManualLink(URL(string: "#costs")!), .section("costs"))
        XCTAssertEqual(ManualLink(URL(string: "questionme-app://watching")!), .watching)
        XCTAssertEqual(ManualLink(URL(string: "questionme-app://settings")!), .settings(nil))
        XCTAssertEqual(ManualLink(URL(string: "questionme-app://settings/trades")!), .settings("trades"))
        let web = URL(string: "https://example.com/a")!
        XCTAssertEqual(ManualLink(web), .web(web))
        XCTAssertNil(ManualLink(URL(string: "file:///etc/passwd")!))
        XCTAssertNil(ManualLink(URL(string: "questionme-app://elsewhere")!))
    }

    /// The app draws a line with Foundation's Markdown reader: a section link stays "#id", and
    /// a lone star (E*TRADE) never turns into italics.
    func testInlineMarkdownKeepsLinksAndLoneStars() throws {
        let options = AttributedString.MarkdownParsingOptions(interpretedSyntax: .inlineOnlyPreservingWhitespace)
        let line = HelpManual.inlineMarkdown("See [Costs](#costs), E*TRADE and **Watch** `a*b`")
        XCTAssertEqual(line, "See [Costs](#costs), E\\*TRADE and **Watch** `a*b`")
        let styled = try AttributedString(markdown: line, options: options)
        XCTAssertEqual(String(styled.characters), "See Costs, E*TRADE and Watch a*b")
        let links = styled.runs.compactMap { $0.link }
        XCTAssertEqual(links.map(\.absoluteString), ["#costs"])
        XCTAssertEqual(links.first.flatMap { ManualLink($0) }, .section("costs"))
    }

    func testBeforeSetupLinksIntoTheWindowArePlainLabels() {
        XCTAssertEqual(
            HelpManual.withoutAppLinks("Open [Settings › Spending](questionme-app://settings/spending), see [Costs](#costs) or [x](https://a.b) [y]"),
            "Open Settings › Spending, see [Costs](#costs) or [x](https://a.b) [y]"
        )
    }

    func testLinesJoinWithASpaceExceptNextToChinese() {
        XCTAssertEqual(HelpManual.joinLines(["one ", "  two"]), "one two")
        XCTAssertEqual(HelpManual.joinLines(["中文", "继续"]), "中文继续")
        XCTAssertEqual(HelpManual.joinLines(["用", "`questionme`"]), "用`questionme`")
    }

    func testAnAddOnAddsSectionsAfterTheManual() {
        let more = HelpManual.en.adding("## Extra {#extra}\n\nMore.\n\n## Again {#costs}\n\nNo.")
        XCTAssertEqual(more.sections.last?.id, "extra")
        XCTAssertEqual(more.sections.count, HelpManual.en.sections.count + 1)
        XCTAssertEqual(HelpManual.en.adding(""), HelpManual.en)
    }

    func testATableReadsItsRowsAndSkipsTheRule() {
        let m = HelpManual.parse("# T\n\n## S {#s}\n\n| A | B |\n| --- | :-: |\n| 1 | two |\n")
        XCTAssertEqual(m.sections.first?.blocks, [.table([["A", "B"], ["1", "two"]])])
        let weights = HelpManual.columnWeights([["A", "B"], ["1", "中文中文"]])
        XCTAssertEqual(weights, [5, 12])
    }
}

final class ScanTests: XCTestCase {
    /// Trimmed from `questionme scan --json`, with a warning printed before it.
    static let report = """
        note: printed before the JSON
        {"costs": {"basis": "typical", "history_count": 0, "month_spent": "0.00",
                   "monthly_cap": "50.00", "review_cap": "2.00", "review_high": "1.00",
                   "review_low": "0.39", "scheduled_cap": "1.00", "weekly_per_month": "4.33"},
         "groups": [
          {"error": null, "id": "folders", "more": 2, "items": [
            {"allowed": true, "cost_high": "1.00", "cost_low": "0.39", "facts": {},
             "kind": "folder", "last_review_at": null, "last_review_usd": null,
             "locator": "file:/Users/me/code", "name": "code", "state": "new",
             "target_id": null, "watchable": true, "where": "~/code"},
            {"allowed": true, "cost_high": "0.90", "cost_low": "0.40", "facts": {"git": true},
             "kind": "folder", "last_review_at": "2026-12-05T09:30:00.123456+00:00",
             "last_review_usd": "0.40", "locator": "file:/Users/me/code/engine",
             "name": "engine", "state": "reviewed", "target_id": "tgt_1", "watchable": true,
             "where": "~/code/engine"}]},
          {"error": "GitHub said 401", "id": "github", "more": 0, "items": [
            {"allowed": false, "cost_high": "1.00", "cost_low": "0.39",
             "facts": {"private": true}, "kind": "github", "last_review_at": null,
             "last_review_usd": null, "locator": "github:fake-owner/other",
             "name": "fake-owner/other", "state": "new", "target_id": null,
             "watchable": true, "where": "github.com/fake-owner/other"},
            {"allowed": true, "cost_high": "1.00", "cost_low": "0.39", "facts": {},
             "kind": "github", "last_review_at": null, "last_review_usd": null,
             "locator": "github:fake-owner/fake-repo", "name": "fake-owner/fake-repo",
             "state": "watched", "target_id": "tgt_2", "watchable": true,
             "where": "github.com/fake-owner/fake-repo"}]},
          {"error": null, "id": "trades", "more": 0, "items": [
            {"allowed": true, "cost_high": null, "cost_low": null,
             "facts": {"broker": "webull_mcp", "paper": true}, "kind": "trades",
             "last_review_at": null, "last_review_usd": null, "locator": "trades:webull",
             "name": "webull", "state": "new", "target_id": null, "watchable": false,
             "where": null}]}],
         "offline": false, "scanned_at": "2026-12-05T12:00:00+00:00", "schema": 1}
        """

    override func tearDown() {
        L10n.lang = .en
    }

    func testDecodesTheReport() throws {
        let report = try XCTUnwrap(ScanReport.decode(Self.report))
        XCTAssertEqual(report.schema, ScanReport.supportedSchema)
        XCTAssertEqual(report.groups.map(\.id), ["folders", "github", "trades"])
        XCTAssertEqual(report.groups[0].more, 2)
        XCTAssertEqual(report.groups[1].error, "GitHub said 401")
        let engine = report.groups[0].items[1]
        XCTAssertEqual(engine.place, "~/code/engine")
        XCTAssertEqual(engine.facts?.git, true)
        XCTAssertEqual(engine.targetId, "tgt_1")
        XCTAssertEqual(report.groups[1].items[0].facts?.isPrivate, true)
        XCTAssertEqual(report.costs?.weeklyPerMonth, "4.33")
        // Watched rows and trade sources cannot be ticked.
        XCTAssertEqual(report.pickable.map(\.locator),
                       ["file:/Users/me/code", "file:/Users/me/code/engine", "github:fake-owner/other"])
        XCTAssertNil(ScanReport.decode("Usage: questionme [OPTIONS] COMMAND\nNo such command 'scan'."))
    }

    func testWordsEachRow() throws {
        let report = try XCTUnwrap(ScanReport.decode(Self.report))
        let now = RunStatus.parseDate("2026-12-05T12:00:00+00:00")!
        let rows = report.groups.flatMap(\.items)
        XCTAssertEqual(ScanReport.detail(rows[0], now: now), "~/code · new")
        XCTAssertEqual(ScanReport.detail(rows[1], now: now), "~/code/engine · git repository · reviewed 2 h ago")
        XCTAssertEqual(ScanReport.detail(rows[2], now: now),
                       "github.com/fake-owner/other · private · new · not allowed yet: watching it lets QuestionMe read it")
        XCTAssertEqual(ScanReport.detail(rows[3], now: now), "github.com/fake-owner/fake-repo · watched")
        XCTAssertEqual(ScanReport.detail(rows[4], now: now), "Webull (paper)")
        XCTAssertEqual(ScanReport.cost(rows[0]), "about $0.39 to $1.00 a review")
        XCTAssertEqual(ScanReport.cost(rows[1]), "about $0.40 to $0.90 a review (its last review cost $0.40)")
        XCTAssertNil(ScanReport.cost(rows[4]))
        XCTAssertEqual(ScanReport.money("1.00", "1.00"), "$1.00")
        XCTAssertNotNil(ScanReport.footer(report.groups[2]))
        XCTAssertNil(ScanReport.footer(report.groups[0]))
        XCTAssertEqual(report.costsNote,
                       "Costs are estimates from a review's typical use at your model's price. "
                       + "Each watched review stops at $1.00, your limit for scheduled reviews. "
                       + "This month: $0.00 of your $50.00 limit.")
        L10n.lang = .zhCN
        XCTAssertEqual(ScanReport.title("folders"), "文件夹")
        XCTAssertTrue(ScanReport.detail(rows[2], now: now).contains("尚未允许读取"))
        XCTAssertEqual(ScanReport.detail(rows[4], now: now), "Webull（模拟交易）")
    }

    func testAddsUpAMonthOfSaturdayReviews() throws {
        let report = try XCTUnwrap(ScanReport.decode(Self.report))
        let picked = Array(report.pickable.prefix(2))
        // (0.39 + 0.40) x 4.33 = 3.4207 -> $3.43; (1.00 + 0.90) x 4.33 = 8.227 -> $8.23.
        XCTAssertEqual(report.pickedNote(picked),
                       "2 picked: about $3.43 to $8.23 a month for their Saturday reviews, plus a quick review when one changes.")
        XCTAssertEqual(report.pickedNote([picked[0]]),
                       "1 picked: about $1.69 to $4.33 a month for its Saturday reviews, plus a quick review when it changes.")
        XCTAssertEqual(ScanReport.cents(Decimal(string: "0.001")!), "0.01")
        XCTAssertEqual(ScanReport.cents(Decimal(0)), "0.00")
    }

    func testWarnsWhenALimitWouldStopTheSaturdayReviews() throws {
        var report = try XCTUnwrap(ScanReport.decode(Self.report))
        let picked = Array(report.pickable.prefix(2))
        XCTAssertEqual(report.warnings(picked), [])
        report.costs?.reviewsPerDay = 2
        report.costs?.watchedWeekly = 1
        report.costs?.monthlyCap = "5.00"
        report.costs?.monthSpent = "2.00"
        let words = report.warnings(picked)
        XCTAssertEqual(words.count, 2)
        XCTAssertTrue(words[0].hasPrefix("That makes 3 Saturday reviews, over your limit of 2"), words[0])
        XCTAssertTrue(words[1].hasPrefix("Up to $8.23 a month is more than is left of your $5.00"), words[1])
        XCTAssertTrue(report.pickedNote(picked).hasSuffix(words[1]))
    }

    func testDecodesWhatWasPicked() throws {
        let out = """
            {"picked": [{"locator": "github:fake-owner/other", "target_id": "tgt_3",
                         "name": "fake-owner/other", "allowed_now": true, "already": false,
                         "error": null},
                        {"locator": "trades:webull", "target_id": null, "name": null,
                         "allowed_now": false, "already": false,
                         "error": "QuestionMe cannot watch this kind"}]}
            """
        let picks = try XCTUnwrap(ScanPicks.decode(out))
        XCTAssertEqual(picks.picked.count, 2)
        XCTAssertEqual(picks.picked[0].allowedNow, true)
        XCTAssertEqual(picks.picked[1].error, "QuestionMe cannot watch this kind")
    }

    func testCommandsForScan() {
        XCTAssertEqual(CLI.scan(), ["scan", "--json"])
        XCTAssertEqual(CLI.scan(offline: true), ["scan", "--json", "--offline"])
        XCTAssertEqual(CLI.watchPicks(["file:/x", "github:a/b"]),
                       ["scan", "--json", "--watch", "file:/x", "--watch", "github:a/b"])
    }
}

final class ExportRequestTests: XCTestCase {
    let id = "qst_01a2546b0944635b8c32fb031f98189f"

    func testReadsTheQuestionLinkOnThePage() throws {
        let url = try XCTUnwrap(URL(string: "http://127.0.0.1:5555/export?format=pdf&q=\(id)"))
        let request = try XCTUnwrap(ExportRequest(url: url))
        XCTAssertEqual(request, ExportRequest(format: "pdf", questionIds: [id]))
        XCTAssertEqual(request.suggestedName(), "questionme-\(id).pdf")
        XCTAssertEqual(
            CLI.export(request, to: "/Users/me/Downloads/q.pdf"),
            ["export-questions", "--format", "pdf", "--out", "/Users/me/Downloads/q.pdf", "--", id])
    }

    func testReadsTheListAndReviewLinks() throws {
        let all = try XCTUnwrap(
            ExportRequest(url: XCTUnwrap(URL(string: "http://127.0.0.1:5555/export?format=md&sort=topic"))))
        XCTAssertEqual(all, ExportRequest(format: "md", sort: "topic"))
        XCTAssertTrue(all.suggestedName().hasPrefix("questionme-questions-"))
        XCTAssertEqual(CLI.export(all, to: "/tmp/x.md"), ["export-questions", "--format", "md", "--out", "/tmp/x.md", "--sort", "topic"])
        let review = "rev_01a2546b0941e176a285863564b7e212"
        let one = try XCTUnwrap(ExportRequest(url: XCTUnwrap(URL(
            string: "http://127.0.0.1:5555/export?format=json&review=\(review)&status=all"))))
        XCTAssertEqual(one, ExportRequest(format: "json", status: "all", review: review))
    }

    func testDropsAnythingItDoesNotKnow() throws {
        func request(_ query: String) -> ExportRequest? {
            URL(string: "http://127.0.0.1:5555/export?\(query)").flatMap(ExportRequest.init(url:))
        }
        XCTAssertNil(request("format=exe"))
        XCTAssertNil(request("q=\(id)"))
        XCTAssertNil(URL(string: "http://127.0.0.1:5555/reviews?format=md").flatMap(ExportRequest.init(url:)))
        let odd = try XCTUnwrap(request("format=md&q=--allow-git&q=\(id)&sort=;rm&status=x&review=../x"))
        XCTAssertEqual(odd, ExportRequest(format: "md", questionIds: [id]))
    }
}
