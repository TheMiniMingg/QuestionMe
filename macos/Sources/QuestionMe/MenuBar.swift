import AppKit
import QuestionMeCore
import SwiftUI

/// The menu bar item's menu: what waits for you, pause, and a way back to the window.
struct MenuBarMenu: View {
    @EnvironmentObject var model: AppModel
    @Environment(\.openWindow) private var openWindow

    var body: some View {
        Text(model.waitingLine)
        if let pause = model.pauseLine {
            Text(pause)
        }
        if let spend = model.spendLine {
            Text(spend)
        }
        Divider()
        Button(tr("Open QuestionMe")) { show("main") }
            .keyboardShortcut("o")
        if model.state?.isConfigured == true {
            if model.state?.isPaused == true {
                Button(tr("Resume")) { Task { await model.resume() } }
            } else {
                Menu(tr("Pause")) {
                    Button(tr("For 1 day")) { Task { await model.pause(days: 1) } }
                    Button(tr("For 1 week")) { Task { await model.pause(days: 7) } }
                    Button(tr("Until I resume")) { Task { await model.pause(days: nil) } }
                }
            }
        }
        Button(tr("Settings…")) { show("settings") }
            .keyboardShortcut(",")
        Divider()
        Button(tr("Quit QuestionMe")) { NSApp.terminate(nil) }
            .keyboardShortcut("q")
    }

    private func show(_ id: String) {
        NSApp.activate(ignoringOtherApps: true)
        openWindow(id: id)
    }
}
