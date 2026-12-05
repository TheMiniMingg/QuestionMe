import AppKit
import QuestionMeCore
import SwiftUI

/// The menu bar item's menu: the light, what waits for you, and the few things you do most.
struct MenuBarMenu: View {
    @EnvironmentObject var model: AppModel
    @Environment(\.openWindow) private var openWindow

    var body: some View {
        Text(model.menuStatusLine)
        Text(model.waitingLine)
        if let spend = model.spendLine {
            Text(spend)
        }
        Divider()
        Button(tr("Open QuestionMe")) { show() }
            .keyboardShortcut("o")
        if model.state?.isConfigured == true {
            Button(tr("Review something…")) {
                show()
                model.showAdd = true
            }
            if let action = model.statusAction {
                Button(action.title) {
                    if action == .raiseLimit || action == .seeFailures { show() }
                    Task { await model.perform(action) }
                }
            }
            if model.state?.isPaused != true, model.state?.background?.installed == true {
                Menu(tr("Pause")) {
                    Button(tr("For 1 day")) { Task { await model.pause(days: 1) } }
                    Button(tr("For 1 week")) { Task { await model.pause(days: 7) } }
                    Button(tr("Until I resume")) { Task { await model.pause(days: nil) } }
                }
            }
        }
        Button(tr("Settings…")) {
            show()
            model.showSettings()
        }
        .keyboardShortcut(",")
        Divider()
        Button(tr("Quit QuestionMe")) { NSApp.terminate(nil) }
            .keyboardShortcut("q")
    }

    private func show() {
        NSApp.activate(ignoringOtherApps: true)
        openWindow(id: "main")
    }
}

extension AppModel {
    /// "🟢 Running · next check 7:30 PM": the light, in a menu that can only show text.
    var menuStatusLine: String {
        let dot: String
        switch status.light {
        case .green: dot = "🟢"
        case .yellow: dot = "🟡"
        case .red: dot = "🔴"
        case .gray: dot = "⚪️"
        }
        if case .running(let next?) = status.kind {
            return "\(dot) \(statusTitle) · " + tr("next check {when}", ["when": Self.when(next)])
        }
        return "\(dot) \(statusTitle)"
    }
}
