import AppKit
import QuestionMeCore
import SwiftUI

/// `QuestionMe --snapshots <folder>`: a PNG of each screen in both languages, drawn from
/// sample data. CI keeps them with the build, so a change to a screen can be looked at
/// before it ships.
///
/// The Settings page's long list of settings comes from `questionme app-settings`: when a
/// `questionme` is installed (CI runs the self-test first), its real list is drawn, in each
/// language; otherwise only the app's own parts of the page are.
@MainActor
enum Snapshots {
    /// Draws every screen, then checks that switching the language and back brings every
    /// word back. False when that check fails.
    static func run(to folder: URL) async -> Bool {
        try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        // The front app, so its windows (the sidebar, the prominent buttons) look as they do
        // when you use it, not as a window in the background.
        NSApp.activate(ignoringOtherApps: true)
        let facts = BundleFacts.from(.main) ?? sampleFacts
        var catalogs: [Lang: LiveCatalog] = [:]
        for lang in Lang.allCases { catalogs[lang] = await LiveCatalog.read(lang: lang) }
        for lang in Lang.allCases {
            L10n.lang = lang
            let live = catalogs[lang] ?? LiveCatalog()
            func window(_ kind: Sample, section: AppModel.Section = .watching) -> AppModel {
                let model = AppModel(facts: facts, demo: state(kind), lang: lang, catalog: live.catalog)
                model.thresholds = live.thresholds
                model.section = section
                model.doctorOutput = lang == .zhCN ? sampleDoctorZH : sampleDoctorEN
                model.healthTitle = tr("Checks")
                return model
            }
            let setup = AppModel(facts: facts, demo: sampleNew, lang: lang)
            let draft = SetupDraft()
            draft.load(from: sampleNew)
            let running = window(.running)
            // The install screen part way: the step in words, install.sh's lines under Details.
            let installing = AppModel(facts: facts, demo: sampleNew, lang: lang)
            installing.installLines = [
                "questionme-install: using uv at /Users/you/.local/bin/uv",
                "questionme-install: installing questionme 0.4.0",
                "Resolved 41 packages in 1.20s",
            ]
            let screens: [(String, AnyView, CGSize)] = [
                ("setup-1-welcome", AnyView(SetupWizard(step: .welcome, draft: draft).environmentObject(setup)), wizardSize),
                ("setup-2-model", AnyView(SetupWizard(step: .model, draft: draft).environmentObject(setup)), wizardSize),
                ("setup-3-spending", AnyView(SetupWizard(step: .spending, draft: draft).environmentObject(setup)), wizardSize),
                ("setup-4-background", AnyView(SetupWizard(step: .background, draft: draft).environmentObject(setup)), wizardSize),
                ("installing", AnyView(InstallView().environmentObject(installing)), wizardSize),
                ("failure", AnyView(FailureView(message: tr(
                    "QuestionMe could not be installed. Check your internet connection, then try again."
                ) + "\n\ncurl: (6) Could not resolve host: astral.sh").environmentObject(running)), wizardSize),
                ("window-watching", AnyView(AppWindow().environment(\.drawnFlat, true).environmentObject(running)), windowSize),
                ("window-new", AnyView(AppWindow().environment(\.drawnFlat, true).environmentObject(window(.off, section: .watching))), windowSize),
                ("window-settings", AnyView(AppWindow().environment(\.drawnFlat, true).environmentObject(window(.running, section: .settings))), windowSize),
                ("window-help", AnyView(AppWindow().environment(\.drawnFlat, true).environmentObject(window(.running, section: .help))), windowSize),
                ("help-search", AnyView(HelpPage(manual: HelpManual.of(lang), query: "Webull", go: { _ in })
                    .padding(28).frame(maxHeight: .infinity, alignment: .top)), CGSize(width: 860, height: 6000)),
                ("help-sheet", AnyView(HelpView(inSheet: true).environmentObject(setup)), CGSize(width: 860, height: 720)),
                ("settings-whole-page", AnyView(SettingsPage().environmentObject(window(.running, section: .settings))),
                 CGSize(width: 860, height: live.catalog == nil ? 3200 : 12000)),
                ("settings-thresholds", AnyView(Form { Section { ThresholdsEditor(changed: 0, open: true) } }
                    .formStyle(.grouped).textFieldStyle(.roundedBorder).environmentObject(window(.running, section: .settings))),
                 CGSize(width: 860, height: 900)),
                ("lights", AnyView(LightsPreview(models: Sample.allCases.map { window($0) })), CGSize(width: 840, height: 640)),
                ("add-sheet", AnyView(AddSheet().environmentObject(running)), CGSize(width: 560, height: 470)),
                ("add-sheet-new", AnyView(AddSheet().environmentObject(window(.off))), CGSize(width: 560, height: 560)),
                ("watch-options", AnyView(WatchOptionsSheet(target: sampleTarget).environmentObject(running)),
                 CGSize(width: 440, height: 360)),
                ("scan-sheet", AnyView(ScanSheet(preset: sampleScan, ticked: sampleScanTicked).environmentObject(running)),
                 CGSize(width: 680, height: 640)),
                ("menu", AnyView(MenuPreview().environmentObject(running)), CGSize(width: 340, height: 300)),
            ]
            // The whole manual in this language, drawn flat (no scrolling) in parts of a few
            // sections each, so no picture is too tall to draw.
            let manual = HelpManual.of(lang)
            let perPart = 4
            var helpParts: [(String, AnyView, CGSize)] = []
            for start in stride(from: 0, to: manual.sections.count, by: perPart) {
                let part = HelpManual(
                    title: start == 0 ? manual.title : "",
                    intro: start == 0 ? manual.intro : [],
                    sections: Array(manual.sections[start..<min(start + perPart, manual.sections.count)])
                )
                helpParts.append((
                    "help-manual-\(start / perPart + 1)",
                    AnyView(HelpPage(manual: part, query: "", go: { _ in })
                        .padding(28).frame(maxHeight: .infinity, alignment: .top)),
                    CGSize(width: 860, height: 9000)
                ))
            }
            let darkToo: Set<String> = ["setup-2-model", "window-watching", "window-settings", "window-help"]
            for (name, view, size) in screens + helpParts {
                for dark in [false, true] where !dark || darkToo.contains(name) {
                    let file = folder.appendingPathComponent("\(lang.rawValue)-\(name)\(dark ? "-dark" : "").png")
                    print("snapshots: drawing \(file.lastPathComponent)")
                    await render(view, size: size, dark: dark, to: file)
                }
            }
        }
        var ok = true
        for section in [AppModel.Section.watching, .settings, .help] {
            ok = await languageRoundTrip(section, facts: facts, catalogs: catalogs, to: folder) && ok
        }
        return ok
    }

    /// One part of the Settings page on its own, in English (CI, when a picture of the
    /// whole page fails: each part is drawn by its own process, so one that crashes names
    /// itself). A part is an app section (model, spending...), a group id, or `page`.
    static func part(_ name: String, to folder: URL) async -> Bool {
        L10n.lang = .en
        try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let live = await LiveCatalog.read(lang: .en)
        let model = AppModel(facts: BundleFacts.from(.main) ?? sampleFacts, demo: state(.running), lang: .en, catalog: live.catalog)
        model.thresholds = live.thresholds
        model.section = .settings
        model.doctorOutput = sampleDoctorEN
        model.healthTitle = tr("Checks")
        let section: AnyView
        switch name {
        case "model": section = AnyView(ModelSection())
        case "spending": section = AnyView(SpendingSection())
        case "background": section = AnyView(BackgroundSection())
        case "display": section = AnyView(DisplaySection())
        case "app": section = AnyView(AppSection())
        case "health": section = AnyView(HealthSection())
        case "about": section = AnyView(AboutSection())
        case "page": section = AnyView(EmptyView())
        case "thresholds-open": section = AnyView(Section { ThresholdsEditor(changed: 0, open: true) })
        case "thresholds-closed": section = AnyView(Section { ThresholdsEditor(changed: 0) })
        default:
            guard let group = live.catalog?.group(name) else {
                print("part \(name): not in the list of settings")
                return false
            }
            section = AnyView(CatalogGroupSection(group: group))
        }
        let view = name == "page"
            ? AnyView(SettingsPage().environmentObject(model))
            : AnyView(Form { section }.formStyle(.grouped).textFieldStyle(.roundedBorder).environmentObject(model))
        print("part \(name): drawing")
        await render(view, size: CGSize(width: 860, height: 1600), dark: false,
                     to: folder.appendingPathComponent("part-\(name).png"))
        print("part \(name): ok")
        return true
    }

    /// The same window, kept open, in English, then Chinese, then English again (as when you
    /// switch in Settings and back). The last picture must match the first, and the middle
    /// one must not: a word that stays in the other language fails the check.
    static func languageRoundTrip(
        _ section: AppModel.Section, facts: BundleFacts, catalogs: [Lang: LiveCatalog], to folder: URL
    ) async -> Bool {
        L10n.lang = .en
        let model = AppModel(facts: facts, demo: state(.running), lang: .en, catalog: catalogs[.en]?.catalog)
        model.thresholds = catalogs[.en]?.thresholds
        model.section = section
        let size = windowSize
        let window = NSWindow(
            contentRect: NSRect(origin: .zero, size: size), styleMask: [.titled],
            backing: .buffered, defer: false
        )
        let host = NSHostingView(rootView: AnyView(
            MainView().environment(\.drawnFlat, true).environmentObject(model)
                .frame(width: size.width, height: size.height)
        ))
        host.frame = NSRect(origin: .zero, size: size)
        window.contentView = host
        window.orderFrontRegardless()
        defer { window.orderOut(nil) }

        func capture(_ name: String) async -> NSBitmapImageRep? {
            try? await Task.sleep(nanoseconds: 1_000_000_000)
            host.layoutSubtreeIfNeeded()
            guard let rep = host.bitmapImageRepForCachingDisplay(in: host.bounds) else { return nil }
            host.cacheDisplay(in: host.bounds, to: rep)
            let file = folder.appendingPathComponent("roundtrip-\(section.rawValue)-\(name).png")
            try? rep.representation(using: .png, properties: [:])?.write(to: file)
            return rep
        }

        let first = await capture("1-en")
        model.catalog = catalogs[.zhCN]?.catalog
        model.lang = .zhCN
        let chinese = await capture("2-zh")
        model.catalog = catalogs[.en]?.catalog
        model.lang = .en
        let again = await capture("3-en")
        guard let first, let chinese, let again else {
            print("language round trip (\(section.rawValue)): FAIL, nothing was drawn")
            return false
        }
        let back = difference(first, again)
        let switched = difference(first, chinese)
        let ok = back < 0.002 && switched > 0.003
        print(String(
            format: "language round trip (%@): %@ (English again differs by %.3f%%, Chinese by %.2f%%)",
            section.rawValue, ok ? "ok" : "FAIL", back * 100, switched * 100
        ))
        return ok
    }

    /// The share of pixels that differ between two pictures of the same size (1 if the
    /// sizes differ).
    static func difference(_ a: NSBitmapImageRep, _ b: NSBitmapImageRep) -> Double {
        guard a.pixelsWide == b.pixelsWide, a.pixelsHigh == b.pixelsHigh,
              a.bitsPerPixel == b.bitsPerPixel, a.bytesPerRow == b.bytesPerRow,
              let pa = a.bitmapData, let pb = b.bitmapData
        else { return 1 }
        let step = max(1, a.bitsPerPixel / 8)
        var differ = 0
        for y in 0..<a.pixelsHigh {
            let row = y * a.bytesPerRow
            for x in 0..<a.pixelsWide {
                let i = row + x * step
                for c in 0..<min(step, 3) where abs(Int(pa[i + c]) - Int(pb[i + c])) > 16 {
                    differ += 1
                    break
                }
            }
        }
        return Double(differ) / Double(a.pixelsWide * a.pixelsHigh)
    }

    /// The real list of settings and thresholds, from an installed `questionme` in one
    /// language. Empty when there is none.
    struct LiveCatalog {
        var catalog: SettingsCatalog?
        var thresholds: [Threshold]?

        static func read(lang: Lang) async -> LiveCatalog {
            let host = HostEnvironment.current()
            guard let command = host.findCommand() else { return LiveCatalog() }
            let runner = Runner(environment: host.variables)
            let env = ["QUESTIONME_LANG": lang.rawValue]
            let settings = await runner.run(command, CLI.appSettings, extraEnvironment: env)
            let thresholds = await runner.run(command, CLI.thresholds, extraEnvironment: env)
            let found = LiveCatalog(
                catalog: SettingsCatalog.decode(settings.output),
                thresholds: Threshold.decodeList(thresholds.output)
            )
            print("snapshots: \(lang.rawValue) settings from \(command.path): "
                + "\(found.catalog?.groups.count ?? 0) groups, \(found.thresholds?.count ?? 0) thresholds")
            return found
        }
    }

    /// What `questionme doctor` prints on a Mac set up with a real model, shortened.
    static let sampleDoctorEN = """
    Health check:
      ✓ Version: 0.4.0 (installed from 0.4.0)
      ✓ Data folder: /Users/you/Library/Application Support/questionme (outside every git repository)
      ✓ Model: anthropic / claude-opus-5-5 (key in your keychain)
      ✓ Reviews: can run
      ✓ Exams: every domain is on (published results for this model)
      ✓ Scheduler: running
      ✓ Claude: QuestionMe is added to Claude Code and the desktop app
      ✓ Waiting for you: 3 questions
    """
    static let sampleDoctorZH = """
    运行检查：
      ✓ 版本：0.4.0（安装来源：0.4.0）
      ✓ 数据文件夹：/Users/you/Library/Application Support/questionme（不在任何 git 仓库中）
      ✓ 模型：anthropic / claude-opus-5-5（密钥在你的钥匙串里）
      ✓ 评审：可以运行
      ✓ 能力测验：所有领域都已开启（此模型有已发布的结果）
      ✓ 调度程序：正在运行
      ✓ Claude：QuestionMe 已添加到 Claude Code 和桌面应用
      ✓ 等你处理：3 个问题
    """

    static let wizardSize = CGSize(width: 900, height: 700)
    static let windowSize = CGSize(width: 1180, height: 820)

    static func render(_ view: AnyView, size: CGSize, dark: Bool, to file: URL) async {
        let window = NSWindow(
            contentRect: NSRect(origin: .zero, size: size), styleMask: [.titled],
            backing: .buffered, defer: false
        )
        window.appearance = NSAppearance(named: dark ? .darkAqua : .aqua)
        let host = NSHostingView(rootView: view.frame(width: size.width, height: size.height))
        host.frame = NSRect(origin: .zero, size: size)
        window.contentView = host
        window.orderFrontRegardless()
        window.makeKey()  // buttons drawn as in the window you use, not a background one
        // Let SwiftUI lay out and run its .task blocks (they do nothing in demo mode).
        try? await Task.sleep(nanoseconds: 800_000_000)
        host.layoutSubtreeIfNeeded()
        if let rep = host.bitmapImageRepForCachingDisplay(in: host.bounds) {
            host.cacheDisplay(in: host.bounds, to: rep)
            try? rep.representation(using: .png, properties: [:])?.write(to: file)
        }
        window.orderOut(nil)
    }

    static let sampleFacts = BundleFacts(
        appVersion: "0.4.0", engineVersion: Version("0.4.0")!, installRef: "0.4.0",
        resources: URL(fileURLWithPath: "/Applications/QuestionMe.app/Contents/Resources")
    )

    /// Each way the light can be.
    enum Sample: CaseIterable {
        case running, reviewing, exams, starting, paused, off, stopped, capped, attention
    }

    static func iso(_ seconds: TimeInterval) -> String {
        ISO8601DateFormatter().string(from: Date().addingTimeInterval(seconds))
    }

    /// A Mac that has been set up: three things looked at, three questions waiting, part of
    /// the month's money spent (most of it on exams), in the way `kind` asks.
    /// `openQuestions`: what the sidebar's Questions count shows (the README's pictures pass
    /// the number on their sample page, so the two agree).
    static func state(_ kind: Sample, openQuestions: Int = 3) -> AppState {
        let hour: TimeInterval = 3600
        let installed = kind != .off
        let lastTick = kind == .starting ? "null" : "\"\(iso(kind == .stopped ? -3 * hour : -4 * 60))\""
        let running = kind == .reviewing
            ? """
              [{"review_id": "r9", "target_id": "t1", "target": "pricing-model", "started": "\(iso(-90))"}]
              """
            : "[]"
        let failed = kind == .attention ? 2 : 0
        let paused = kind == .paused
            ? "{\"paused\": true, \"until\": \"\(iso(20 * hour))\"}"
            : "{\"paused\": false, \"until\": null}"
        let spent = kind == .capped ? "50.00" : "24.85"
        // A new user (background work still off): no exam passed, so the app warns before
        // a review that could only ask about missing context.
        let exams = kind == .off
            ? #"{"questions_to_take": 435, "packs_to_take": 31, "estimated_usd": "12.55", "topics_on": 0, "topics_total": 31}"#
            : #"{"questions_to_take": 0, "packs_to_take": 0, "estimated_usd": null, "topics_on": 31, "topics_total": 31}"#
        let byKind = kind == .capped
            ? """
              {"exams": {"usd": "21.30", "calls": 412}, "reviews": {"usd": "27.95", "calls": 160},
               "other": {"usd": "0.75", "calls": 9}}
              """
            : """
              {"exams": {"usd": "21.30", "calls": 412}, "reviews": {"usd": "3.30", "calls": 24},
               "other": {"usd": "0.25", "calls": 3}}
              """
        return AppState.decode("""
        {"schema": 1, "version": "0.4.0", "installed_from": "0.4.0",
         "data_dir": "/Users/you/Library/Application Support/questionme",
         "language": "\(L10n.lang.rawValue)", "configured": true,
         "model": {"provider": "anthropic", "model": "claude-opus-5-5", "base_url": null,
                   "price_known": true,
                   "key": {"needed": true, "stored": true, "source": "keychain", "env_var": null,
                           "in_keychain": true}},
         "waiting": {"open_questions": \(openQuestions), "proposals": 0},
         "pause": \(paused),
         "spend": {"month_usd": "\(spent)", "limits": \(limits), "by_kind": \(byKind)},
         "exams_running": \(kind == .exams),
         "background": {"installed": \(installed), "last_tick": \(lastTick),
                        "late": \(kind == .stopped), "next": "\(iso(2 * hour))",
                        "jobs": \(installed ? jobs : "[]")},
         "activity": {"reviews_running": \(running), "reviews_queued": 0,
                      "failed_runs": \(failed), "missed_runs": 0, "failed_reviews": 0},
         "targets": \(kind == .off ? "[]" : targets(reviewing: kind == .reviewing)),
         "display": \(display),
         "step_models": [], "providers": \(providers),
         "scheduler": {"installed": \(installed), "loaded": \(installed)},
         "claude": {"code_installed": true, "code_registered": true, "desktop_installed": true,
                    "desktop_registered": true},
         "exams": \(exams),
         "known_models": \(knownModels),
         "mingstreet": {"offered": false, "connected": false, "signed_in": null}}
        """)!
    }

    /// A watched folder, for the row's Options… sheet.
    /// A scan as `questionme scan --json` reports it (the public groups only).
    static var sampleScan: ScanReport {
        typealias Item = ScanReport.Item
        typealias Facts = ScanReport.Facts
        return ScanReport(groups: [
            .init(id: "folders", items: [
                Item(locator: "file:/Users/you/code", name: "code", kind: "folder", place: "~/code",
                     costLow: "0.39", costHigh: "1.00"),
                Item(locator: "file:/Users/you/code/strategy", name: "strategy", kind: "folder",
                     place: "~/code/strategy", state: "watched", facts: Facts(git: true),
                     lastReviewAt: "2026-12-05T09:30:00+00:00", lastReviewUsd: "0.62",
                     costLow: "0.48", costHigh: "0.88"),
                Item(locator: "file:/Users/you/code/backtests", name: "backtests", kind: "folder",
                     place: "~/code/backtests", state: "reviewed", facts: Facts(git: true),
                     lastReviewAt: "2026-12-03T14:00:00+00:00", lastReviewUsd: "0.71",
                     costLow: "0.71", costHigh: "0.71"),
                Item(locator: "file:/Users/you/code/notebooks", name: "notebooks", kind: "folder",
                     place: "~/code/notebooks", costLow: "0.39", costHigh: "1.00"),
            ], more: 0),
            .init(id: "github", items: [
                Item(locator: "github:you/risk-model", name: "you/risk-model", kind: "github",
                     place: "github.com/you/risk-model", costLow: "0.39", costHigh: "1.00"),
                Item(locator: "github:you/old-dashboard", name: "you/old-dashboard", kind: "github",
                     place: "github.com/you/old-dashboard", allowed: false, facts: Facts(isPrivate: true),
                     costLow: "0.39", costHigh: "1.00"),
            ]),
            .init(id: "web", items: [
                Item(locator: "https://example.com", name: "example.com", kind: "web", place: "example.com",
                     costLow: "0.39", costHigh: "1.00"),
            ]),
            .init(id: "trades", items: [
                Item(locator: "trades:webull", name: "webull", kind: "trades", watchable: false,
                     facts: Facts(broker: "webull_mcp", paper: true)),
            ]),
        ], costs: .init(reviewLow: "0.39", reviewHigh: "1.00", basis: "typical", historyCount: 2,
                        scheduledCap: "1.00", reviewCap: "2.00", monthlyCap: "50.00",
                        monthSpent: "3.40", weeklyPerMonth: "4.33"))
    }

    static let sampleScanTicked: Set<String> = ["file:/Users/you/code/backtests", "github:you/risk-model"]

    static var sampleTarget: AppState.Target {
        AppState.decode("""
            {"schema": 1, "targets": [{"id": "t1", "name": "pricing-model", "kind": "repo",
             "locator": "git:/Users/you/code/pricing-model",
             "watch": {"changes": true, "weekly": true, "min_hours": 12},
             "open_questions": 2, "running": false, "last_review": null}]}
            """)!.targets![0]
    }

    static var jobs: String {
        """
        [{"name": "morning_digest", "next": "\(iso(9 * 3600))", "active": true},
         {"name": "change_triggers", "next": "\(iso(240))", "active": true},
         {"name": "weekly_deep_review", "next": "\(iso(30 * 3600))", "active": true},
         {"name": "learning_report", "next": "\(iso(26 * 86_400))", "active": true},
         {"name": "trade_check", "next": "\(iso(5 * 3600))", "active": false}]
        """
    }

    static func targets(reviewing: Bool) -> String {
        """
        [{"id": "t1", "name": "pricing-model", "kind": "repo",
          "locator": "/Users/you/code/pricing-model",
          "watch": {"changes": true, "weekly": true}, "open_questions": 2, "running": \(reviewing),
          "last_review": {"id": "r8", "at": "\(iso(-5 * 3600))", "status": "done", "questions": 3}},
         {"id": "t2", "name": "acme/billing", "kind": "repo", "locator": "github:acme/billing",
          "watch": {"changes": true, "weekly": false}, "open_questions": 1, "running": false,
          "last_review": {"id": "r7", "at": "\(iso(-2 * 86_400))", "status": "done", "questions": 1}},
         {"id": "t3", "name": "docs.example.com/rates", "kind": "document",
          "locator": "https://docs.example.com/rates",
          "watch": null, "open_questions": 0, "running": false,
          "last_review": {"id": "r6", "at": "\(iso(-13 * 3600))", "status": "failed", "questions": 0,
                          "error": "ConnectorError: could not read https://docs.example.com/rates: the site answered 503 (try again later)"}}]
        """
    }

    static let display = """
        {"language": "en", "question-language": "auto", "theme": "system", "font": "system",
         "custom-font": null, "font-size": 15, "line-height": 1.5, "density": "comfortable",
         "width": "normal", "high-contrast": false, "expand-details": false, "editor": "vscode"}
        """

    static let knownModels = """
        {"anthropic": [
          {"id": "claude-fable-5-2", "price_in": "8", "price_out": "40", "exam_questions": 435, "exam_usd": "7.34"},
          {"id": "claude-opus-5-5", "price_in": "4", "price_out": "20", "exam_questions": 0, "exam_usd": "0.00"},
          {"id": "claude-sonnet-5-5", "price_in": "2", "price_out": "10", "exam_questions": 435, "exam_usd": "1.83"},
          {"id": "claude-haiku-5-5", "price_in": "0.80", "price_out": "4", "exam_questions": 435, "exam_usd": "0.73"}],
         "openai": [
          {"id": "gpt-6.2-sol", "price_in": "3", "price_out": "15", "exam_questions": 435, "exam_usd": "2.75"}]}
        """

    /// A new Mac: nothing set up yet.
    static var sampleNew: AppState {
        AppState.decode("""
        {"schema": 1, "version": "0.4.0", "language": "en", "configured": false, "model": null,
         "waiting": {"open_questions": 0, "proposals": 0},
         "pause": {"paused": false, "until": null},
         "spend": {"month_usd": "0.00", "limits": \(limits)},
         "providers": \(providers), "known_models": \(knownModels),
         "claude": {"code_installed": true, "code_registered": false, "desktop_installed": true,
                    "desktop_registered": false}}
        """)!
    }

    static let limits = """
        {"monthly": "50.00", "review": "2.00", "call": "2.00", "scheduled-review": "1.00",
         "reviews-per-day": 20}
        """

    static let providers = """
        [{"id": "anthropic", "default_model": "claude-opus-5-5", "needs_key": true,
          "key_optional": true, "needs_base_url": false},
         {"id": "openai", "default_model": "gpt-6.2-sol", "needs_key": true,
          "key_optional": false, "needs_base_url": false},
         {"id": "openai_compatible", "default_model": null, "needs_key": true,
          "key_optional": true, "needs_base_url": true}]
        """
}

/// Every way the light can look, side by side.
struct LightsPreview: View {
    let models: [AppModel]

    var body: some View {
        LazyVGrid(columns: Array(repeating: GridItem(.fixed(260), spacing: 16, alignment: .top), count: 3),
                  alignment: .leading, spacing: 16) {
            ForEach(Array(models.enumerated()), id: \.offset) { _, model in
                StatusCard().environmentObject(model)
            }
        }
        .padding(16)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .background(Color(nsColor: .windowBackgroundColor))
    }
}

/// The menu bar menu drawn as a picture (a real menu cannot be captured off screen).
struct MenuPreview: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(model.menuStatusLine)
            Text(model.waitingLine).foregroundStyle(.secondary)
            if let spend = model.spendLine { Text(spend).foregroundStyle(.secondary) }
            Divider()
            Text(tr("Open QuestionMe"))
            Text(tr("Review something…"))
            Text(tr("Pause") + "  ▸")
            Text(tr("Settings…"))
            Divider()
            Text(tr("Quit QuestionMe"))
        }
        .padding(12)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .background(Color(nsColor: .windowBackgroundColor))
    }
}
