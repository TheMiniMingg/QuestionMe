import AppKit
import QuestionMeCore
import SwiftUI

/// The app: one window (setup the first time, then the light, your questions, what is
/// watched and every setting) and an item in the menu bar.
struct QuestionMeApp: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) private var delegate
    @StateObject private var model = AppModel.shared
    @AppStorage("showInMenuBar") private var showInMenuBar = true

    var body: some Scene {
        Window("QuestionMe", id: "main") {
            MainView()
                .environmentObject(model)
                .frame(minWidth: 900, minHeight: 600)
        }
        .defaultSize(width: 1180, height: 820)
        .commands { AppCommands(model: model) }

        MenuBarExtra(isInserted: $showInMenuBar) {
            MenuBarMenu()
                .environmentObject(model)
        } label: {
            MenuBarLabel(count: model.state?.openQuestions ?? 0, light: model.status.light, paused: model.state?.isPaused ?? false)
        }
        .menuBarExtraStyle(.menu)
    }
}

/// The menu bar icon: a bubble, with the count of waiting questions; paused or needing you
/// shows in the icon itself.
struct MenuBarLabel: View {
    let count: Int
    let light: RunStatus.Light
    let paused: Bool

    var body: some View {
        Image(systemName: symbol)
        if count > 0 {
            Text(verbatim: "\(count)")
        }
    }

    private var symbol: String {
        if paused { return "pause.circle" }
        if light == .red { return "exclamationmark.bubble" }
        return count > 0 ? "questionmark.bubble.fill" : "questionmark.bubble"
    }
}

struct AppCommands: Commands {
    @ObservedObject var model: AppModel
    @Environment(\.openWindow) private var openWindow

    var body: some Commands {
        CommandGroup(replacing: .newItem) {
            Button(tr("Review something…")) {
                show()
                model.showAdd = true
            }
            .keyboardShortcut("n")
            .disabled(model.phase != .ready)
            Divider()
            Menu(tr("Export Open Questions")) {
                Button(tr("As {format}…", ["format": "Markdown"])) {
                    show()
                    model.exportOpenQuestions("md")
                }
                .keyboardShortcut("e")
                ForEach(["pdf", "json", "html"], id: \.self) { format in
                    Button(tr("As {format}…", ["format": ExportRequest(format: format).formatName])) {
                        show()
                        model.exportOpenQuestions(format)
                    }
                }
            }
            .disabled(model.phase != .ready)
        }
        CommandGroup(replacing: .appSettings) {
            Button(tr("Settings…")) {
                show()
                model.showSettings()
            }
            .keyboardShortcut(",")
            .disabled(model.phase != .ready)
        }
        CommandGroup(after: .toolbar) {
            Button(tr("Go back")) { show(); model.goBack() }
                .keyboardShortcut("[")
                .disabled(model.phase != .ready || !model.canGoBack)
            Button(tr("Go forward")) { show(); model.goForward() }
                .keyboardShortcut("]")
                .disabled(model.phase != .ready || !model.canGoForward)
            Divider()
            Button(tr("Questions")) { show(); model.section = .questions }
                .keyboardShortcut("1")
            Button(tr("Watching")) { show(); model.section = .watching }
                .keyboardShortcut("2")
            Button(tr("Settings")) { show(); model.section = .settings }
                .keyboardShortcut("3")
            Button(tr("Help")) { show(); model.showHelp() }
                .keyboardShortcut("4")
            Divider()
            Button(tr("Reload the page")) { model.page.reloadToken += 1 }
                .keyboardShortcut("r")
        }
        CommandGroup(replacing: .help) {
            // The manual in the window (Help in the sidebar; a sheet before setup is done).
            Button(tr("QuestionMe help")) { show(); model.showHelp() }
                .keyboardShortcut("?")
            Button(tr("What QuestionMe costs")) { show(); model.showHelp("costs") }
            Button(tr("When something goes wrong")) { show(); model.showHelp("troubleshooting") }
            Divider()
            Button(tr("The Mac app's guide on GitHub")) { NSWorkspace.shared.open(Links.macApp) }
        }
    }

    private func show() {
        NSApp.activate(ignoringOtherApps: true)
        openWindow(id: "main")
    }
}

enum Links {
    static let repo = URL(string: "https://github.com/TheMiniMingg/QuestionMe")!
    static let readme = URL(string: "https://github.com/TheMiniMingg/QuestionMe#readme")!
    static let costs = URL(string: "https://github.com/TheMiniMingg/QuestionMe/blob/main/docs/costs.md")!
    static let macApp = URL(string: "https://github.com/TheMiniMingg/QuestionMe/blob/main/docs/mac-app.md")!
    static let releases = URL(string: "https://github.com/TheMiniMingg/QuestionMe/releases/latest")!
    static let download = URL(
        string: "https://github.com/TheMiniMingg/QuestionMe/releases/latest/download/QuestionMe.dmg"
    )!
}

@MainActor
final class AppDelegate: NSObject, NSApplicationDelegate {
    /// Closing the window keeps the app in the menu bar, like other menu bar apps.
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { false }

    /// Coming back to the app reads the report again, so a change made in Terminal (the
    /// language, a pause) shows at once.
    func applicationDidBecomeActive(_ notification: Notification) {
        Task { await AppModel.shared.refresh() }
    }

    func applicationWillTerminate(_ notification: Notification) {
        AppModel.shared.page.stop()
    }
}
