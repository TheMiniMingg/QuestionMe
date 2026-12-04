import AppKit
import QuestionMeCore
import SwiftUI

/// `QuestionMe --snapshots <folder>`: a PNG of each screen in both languages, drawn from
/// sample data (no command line needed). CI keeps them with the build, so a change to a
/// screen can be looked at before it ships.
@MainActor
enum Snapshots {
    static func run(to folder: URL) async {
        try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        for lang in Lang.allCases {
            L10n.lang = lang
            let model = AppModel(facts: BundleFacts.from(.main) ?? sampleFacts, demo: sample, lang: lang)
            let setup = AppModel(facts: BundleFacts.from(.main) ?? sampleFacts, demo: sampleNew, lang: lang)
            let draft = SetupDraft()
            draft.load(from: sampleNew)
            model.doctorOutput = lang == .zhCN ? sampleDoctorZH : sampleDoctorEN
            let screens: [(String, AnyView, CGSize)] = [
                ("setup-1-welcome", AnyView(SetupWizard(step: .welcome, draft: draft).environmentObject(setup)), wizardSize),
                ("setup-2-model", AnyView(SetupWizard(step: .model, draft: draft).environmentObject(setup)), wizardSize),
                ("setup-3-spending", AnyView(SetupWizard(step: .spending, draft: draft).environmentObject(setup)), wizardSize),
                ("setup-4-background", AnyView(SetupWizard(step: .background, draft: draft).environmentObject(setup)), wizardSize),
                ("installing", AnyView(InstallView().environmentObject(setup)), wizardSize),
                ("settings-general", AnyView(SettingsView(tab: .general).environmentObject(model)), settingsSize),
                ("settings-model", AnyView(SettingsView(tab: .model).environmentObject(model)), settingsSize),
                ("settings-costs", AnyView(SettingsView(tab: .costs).environmentObject(model)), settingsSize),
                ("settings-background", AnyView(SettingsView(tab: .background).environmentObject(model)), settingsSize),
                ("settings-health", AnyView(SettingsView(tab: .health).environmentObject(model)), settingsSize),
                ("settings-about", AnyView(SettingsView(tab: .about).environmentObject(model)), settingsSize),
                ("failure", AnyView(FailureView(message: tr(
                    "QuestionMe could not be installed. Check your internet connection, then try again."
                ) + "\n\ncurl: (6) Could not resolve host: astral.sh").environmentObject(model)), wizardSize),
                ("status-strip", AnyView(StatusStrip().environmentObject(model)), CGSize(width: 1000, height: 40)),
                ("menu", AnyView(MenuPreview().environmentObject(model)), CGSize(width: 300, height: 250)),
            ]
            let darkToo: Set<String> = ["setup-2-model", "settings-costs", "settings-background"]
            for (name, view, size) in screens {
                for dark in [false, true] where !dark || darkToo.contains(name) {
                    let file = folder.appendingPathComponent("\(lang.rawValue)-\(name)\(dark ? "-dark" : "").png")
                    await render(view, size: size, dark: dark, to: file)
                }
            }
        }
    }

    /// What `questionme doctor` prints on a Mac set up with a real model, shortened.
    static let sampleDoctorEN = """
    Health check:
      ✓ Version: 0.3.0 (installed from 0.3.0)
      ✓ Data folder: /Users/you/Library/Application Support/questionme (outside every git repository)
      ✓ Model: anthropic / claude-opus-5-5 (key in your keychain)
      ✓ Reviews: can run
      ! Exams: 12 of 29 domains passed; reviews skip the rest
          → questionme exams run
      ✓ Scheduler: running
      ✓ Claude: QuestionMe is added to Claude Code and the desktop app
      ✓ Waiting for you: 3 questions
    """
    static let sampleDoctorZH = """
    运行检查：
      ✓ 版本：0.3.0（安装来源：0.3.0）
      ✓ 数据文件夹：/Users/you/Library/Application Support/questionme（不在任何 git 仓库中）
      ✓ 模型：anthropic / claude-opus-5-5（密钥在你的钥匙串里）
      ✓ 评审：可以运行
      ! 能力测验：29 个领域中已通过 12 个；评审会跳过其余领域
          → questionme exams run
      ✓ 调度程序：正在运行
      ✓ Claude：QuestionMe 已添加到 Claude Code 和桌面应用
      ✓ 等你处理：3 个问题
    """

    static let wizardSize = CGSize(width: 900, height: 700)
    static let settingsSize = CGSize(width: 640, height: 600)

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
        try? await Task.sleep(nanoseconds: 600_000_000)
        host.layoutSubtreeIfNeeded()
        if let rep = host.bitmapImageRepForCachingDisplay(in: host.bounds) {
            host.cacheDisplay(in: host.bounds, to: rep)
            try? rep.representation(using: .png, properties: [:])?.write(to: file)
        }
        window.orderOut(nil)
    }

    static let sampleFacts = BundleFacts(
        appVersion: "0.3.0", engineVersion: Version("0.3.0")!, installRef: "0.3.0",
        resources: URL(fileURLWithPath: "/Applications/QuestionMe.app/Contents/Resources")
    )

    /// A Mac that has been set up: three questions waiting, a little spent.
    static var sample: AppState {
        AppState.decode("""
        {"schema": 1, "version": "0.3.0", "installed_from": "0.3.0",
         "data_dir": "/Users/you/Library/Application Support/questionme",
         "language": "\(L10n.lang.rawValue)", "configured": true,
         "model": {"provider": "anthropic", "model": "claude-opus-5-5", "base_url": null,
                   "price_known": true,
                   "key": {"needed": true, "stored": true, "source": "keychain", "env_var": null,
                           "in_keychain": true}},
         "waiting": {"open_questions": 3, "proposals": 0},
         "pause": {"paused": false, "until": null},
         "spend": {"month_usd": "12.40", "limits": \(limits)},
         "step_models": [], "providers": \(providers),
         "scheduler": {"installed": true, "loaded": true},
         "claude": {"code_installed": true, "code_registered": true, "desktop_installed": true,
                    "desktop_registered": false},
         "exams": {"questions_to_take": 0, "packs_to_take": 0, "estimated_usd": null},
         "mingstreet": {"offered": false, "connected": false, "signed_in": null}}
        """)!
    }

    /// A new Mac: nothing set up yet.
    static var sampleNew: AppState {
        AppState.decode("""
        {"schema": 1, "version": "0.3.0", "language": "en", "configured": false, "model": null,
         "waiting": {"open_questions": 0, "proposals": 0},
         "pause": {"paused": false, "until": null},
         "spend": {"month_usd": "0.00", "limits": \(limits)},
         "providers": \(providers),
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

/// The menu bar menu drawn as a picture (a real menu cannot be captured off screen).
struct MenuPreview: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(model.waitingLine).foregroundStyle(.secondary)
            if let spend = model.spendLine { Text(spend).foregroundStyle(.secondary) }
            Divider()
            Text(tr("Open QuestionMe"))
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
