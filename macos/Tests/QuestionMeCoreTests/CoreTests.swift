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
         "exams": {"questions_to_take": 435, "packs_to_take": 30, "estimated_usd": "3.67"},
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
