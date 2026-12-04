import AppKit
import QuestionMeCore
import SwiftUI

/// The app: a main window (setup the first time, then your questions), a Settings window,
/// and an item in the menu bar.
struct QuestionMeApp: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) private var delegate
    @StateObject private var model = AppModel.shared
    @AppStorage("showInMenuBar") private var showInMenuBar = true

    var body: some Scene {
        Window("QuestionMe", id: "main") {
            MainView()
                .environmentObject(model)
                .frame(minWidth: 760, minHeight: 560)
        }
        .defaultSize(width: 1120, height: 800)
        .commands { AppCommands(model: model) }

        Window(tr("QuestionMe Settings"), id: "settings") {
            SettingsView()
                .environmentObject(model)
        }
        .windowResizability(.contentSize)

        MenuBarExtra(isInserted: $showInMenuBar) {
            MenuBarMenu()
                .environmentObject(model)
        } label: {
            MenuBarLabel(count: model.state?.openQuestions ?? 0, paused: model.state?.isPaused ?? false)
        }
        .menuBarExtraStyle(.menu)
    }
}

struct MenuBarLabel: View {
    let count: Int
    let paused: Bool

    var body: some View {
        Image(systemName: paused ? "pause.circle" : count > 0 ? "questionmark.bubble.fill" : "questionmark.bubble")
        if count > 0 {
            Text(verbatim: "\(count)")
        }
    }
}

struct AppCommands: Commands {
    @ObservedObject var model: AppModel
    @Environment(\.openWindow) private var openWindow

    var body: some Commands {
        CommandGroup(replacing: .newItem) {}
        CommandGroup(replacing: .appSettings) {
            Button(tr("Settings…")) {
                NSApp.activate(ignoringOtherApps: true)
                openWindow(id: "settings")
            }
            .keyboardShortcut(",")
        }
        CommandGroup(after: .toolbar) {
            Button(tr("Reload the page")) { model.page.reloadToken += 1 }
                .keyboardShortcut("r")
        }
        CommandGroup(replacing: .help) {
            Button(tr("QuestionMe help")) { NSWorkspace.shared.open(Links.macApp) }
            Button(tr("What QuestionMe costs")) { NSWorkspace.shared.open(Links.costs) }
        }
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

    func applicationWillTerminate(_ notification: Notification) {
        AppModel.shared.page.stop()
    }
}
