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
    static func run(to folder: URL) async {
        try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let facts = BundleFacts.from(.main) ?? sampleFacts
        for lang in Lang.allCases {
            L10n.lang = lang
            let live = await LiveCatalog.read(lang: lang)
            func window(_ kind: Sample, section: AppModel.Section = .watching) -> AppModel {
                let model = AppModel(facts: facts, demo: state(kind), lang: lang, catalog: live.catalog)
                model.thresholds = live.thresholds
                model.section = section
                model.examsStarted = kind == .exams
                model.doctorOutput = lang == .zhCN ? sampleDoctorZH : sampleDoctorEN
                model.healthTitle = tr("Checks")
                return model
            }
            let setup = AppModel(facts: facts, demo: sampleNew, lang: lang)
            let draft = SetupDraft()
            draft.load(from: sampleNew)
            let running = window(.running)
            let screens: [(String, AnyView, CGSize)] = [
                ("setup-1-welcome", AnyView(SetupWizard(step: .welcome, draft: draft).environmentObject(setup)), wizardSize),
                ("setup-2-model", AnyView(SetupWizard(step: .model, draft: draft).environmentObject(setup)), wizardSize),
                ("setup-3-spending", AnyView(SetupWizard(step: .spending, draft: draft).environmentObject(setup)), wizardSize),
                ("setup-4-background", AnyView(SetupWizard(step: .background, draft: draft).environmentObject(setup)), wizardSize),
                ("installing", AnyView(InstallView().environmentObject(setup)), wizardSize),
                ("failure", AnyView(FailureView(message: tr(
                    "QuestionMe could not be installed. Check your internet connection, then try again."
                ) + "\n\ncurl: (6) Could not resolve host: astral.sh").environmentObject(running)), wizardSize),
                ("window-watching", AnyView(AppWindow().environmentObject(running)), windowSize),
                ("window-new", AnyView(AppWindow().environmentObject(window(.off, section: .watching))), windowSize),
                ("window-settings", AnyView(AppWindow().environmentObject(window(.running, section: .settings))), windowSize),
                ("settings-whole-page", AnyView(SettingsPage().environmentObject(window(.running, section: .settings))),
                 CGSize(width: 860, height: live.catalog == nil ? 3200 : 12000)),
                ("lights", AnyView(LightsPreview(models: Sample.allCases.map { window($0) })), CGSize(width: 840, height: 640)),
                ("add-sheet", AnyView(AddSheet().environmentObject(running)), CGSize(width: 560, height: 470)),
                ("menu", AnyView(MenuPreview().environmentObject(running)), CGSize(width: 340, height: 300)),
            ]
            let darkToo: Set<String> = ["setup-2-model", "window-watching", "window-settings"]
            for (name, view, size) in screens {
                for dark in [false, true] where !dark || darkToo.contains(name) {
                    let file = folder.appendingPathComponent("\(lang.rawValue)-\(name)\(dark ? "-dark" : "").png")
                    await render(view, size: size, dark: dark, to: file)
                }
            }
        }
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
    static func state(_ kind: Sample) -> AppState {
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
         "waiting": {"open_questions": 3, "proposals": 0},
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
         "exams": {"questions_to_take": 0, "packs_to_take": 0, "estimated_usd": null},
         "known_models": \(knownModels),
         "mingstreet": {"offered": false, "connected": false, "signed_in": null}}
        """)!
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
          "last_review": {"id": "r6", "at": "\(iso(-6 * 86_400))", "status": "done", "questions": 0}}]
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
