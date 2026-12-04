import AppKit
import QuestionMeCore
import SwiftUI

/// The main window: installing, then setup the first time, then your questions.
struct MainView: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        Group {
            switch model.phase {
            case .starting:
                Centered {
                    ProgressView()
                    Text(tr("Starting QuestionMe…")).foregroundStyle(.secondary)
                }
            case .installing:
                InstallView()
            case .setup:
                SetupWizard()
            case .ready:
                QuestionsView()
            case .failed(let message):
                FailureView(message: message)
            }
        }
        .task { await model.start() }
    }
}

/// Content centred in the window, at a readable width.
struct Centered<Content: View>: View {
    var width: CGFloat = 520
    @ViewBuilder var content: Content

    var body: some View {
        VStack(spacing: 14) { content }
            .frame(maxWidth: width)
            .padding(32)
            .frame(maxWidth: .infinity, maxHeight: .infinity)
    }
}

struct AppIconView: View {
    var size: CGFloat = 72

    var body: some View {
        Image(nsImage: NSApp?.applicationIconImage ?? NSImage())
            .resizable()
            .frame(width: size, height: size)
    }
}

/// Lines a command printed, in a scrolling box that follows the newest line.
struct LogBox: View {
    let lines: [String]
    var height: CGFloat = 180

    var body: some View {
        ScrollViewReader { proxy in
            ScrollView {
                VStack(alignment: .leading, spacing: 2) {
                    ForEach(Array(lines.enumerated()), id: \.offset) { index, line in
                        Text(verbatim: line.isEmpty ? " " : line)
                            .font(.system(.caption, design: .monospaced))
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .id(index)
                    }
                }
                .padding(8)
                .textSelection(.enabled)
            }
            .frame(height: height)
            .background(Color(nsColor: .textBackgroundColor))
            .clipShape(RoundedRectangle(cornerRadius: 6))
            .overlay(RoundedRectangle(cornerRadius: 6).stroke(Color.secondary.opacity(0.25)))
            .onChange(of: lines.count) { count in
                if count > 0 { proxy.scrollTo(count - 1, anchor: .bottom) }
            }
        }
    }
}

struct InstallView: View {
    @EnvironmentObject var model: AppModel
    @State private var showDetails = false

    var body: some View {
        Centered {
            AppIconView()
            Text(tr("Installing QuestionMe")).font(.title2.weight(.semibold))
            Text(tr("This takes a minute or two the first time: it downloads QuestionMe and the Python it runs on. Nothing needs your password."))
                .multilineTextAlignment(.center)
                .foregroundStyle(.secondary)
            ProgressView().padding(.vertical, 4)
            if let last = model.installLines.last(where: { !$0.trimmed.isEmpty }) {
                Text(verbatim: last).font(.caption).foregroundStyle(.secondary).lineLimit(1)
            }
            DisclosureGroup(tr("Details"), isExpanded: $showDetails) {
                LogBox(lines: model.installLines)
            }
        }
    }
}

struct FailureView: View {
    @EnvironmentObject var model: AppModel
    @Environment(\.openWindow) private var openWindow
    let message: String

    var body: some View {
        Centered(width: 580) {
            Image(systemName: "exclamationmark.triangle.fill")
                .font(.system(size: 40))
                .foregroundStyle(.orange)
            Text(tr("Something needs fixing")).font(.title2.weight(.semibold))
            ScrollView {
                Text(verbatim: message)
                    .font(.callout)
                    .textSelection(.enabled)
                    .frame(maxWidth: .infinity, alignment: .leading)
            }
            .frame(maxHeight: 220)
            HStack {
                Button(tr("Try again")) { Task { await model.start(force: true) } }
                    .keyboardShortcut(.defaultAction)
                Button(tr("Open Settings")) { openWindow(id: "settings") }
                Button(tr("Help")) { NSWorkspace.shared.open(Links.macApp) }
            }
        }
    }
}

/// Your questions: the QuestionMe page, with a status line above it.
struct QuestionsView: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        QuestionsPage(page: model.page)
    }
}

struct QuestionsPage: View {
    @EnvironmentObject var model: AppModel
    @ObservedObject var page: PageServer
    @Environment(\.openWindow) private var openWindow

    var body: some View {
        VStack(spacing: 0) {
            StatusStrip()
            Divider()
            if let url = page.url {
                PageWebView(url: url, reloadToken: page.reloadToken, pendingPath: $page.pendingPath) {
                    restart()
                }
            } else if let problem = page.problem {
                Centered {
                    Text(tr("The questions page did not start.")).font(.headline)
                    Text(verbatim: problem).font(.caption).textSelection(.enabled)
                    Button(tr("Try again")) { restart() }
                }
            } else {
                Centered {
                    ProgressView()
                    Text(tr("Opening your questions…")).foregroundStyle(.secondary)
                }
            }
        }
        .task(id: page.url == nil) { startIfNeeded() }
        .toolbar {
            ToolbarItemGroup {
                Button { page.reloadToken += 1 } label: {
                    Label(tr("Reload"), systemImage: "arrow.clockwise")
                }
                .help(tr("Reload the page"))
                Button {
                    if let url = page.url { NSWorkspace.shared.open(url) }
                } label: {
                    Label(tr("Open in browser"), systemImage: "safari")
                }
                .help(tr("Open this page in your web browser"))
                .disabled(page.url == nil)
                Button { openWindow(id: "settings") } label: {
                    Label(tr("Settings"), systemImage: "gearshape")
                }
                .help(tr("Model, key, language, spend limits and more"))
            }
        }
    }

    private func startIfNeeded() {
        guard !model.isDemo, page.url == nil, page.problem == nil,
            let command = model.command, let runner = model.runner
        else { return }
        page.start(command: command, environment: runner.environment)
    }

    private func restart() {
        page.stop()
        guard let command = model.command, let runner = model.runner else { return }
        page.start(command: command, environment: runner.environment)
    }
}

/// One line above the page: what is waiting, the pause, and this month's spend.
struct StatusStrip: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        HStack(spacing: 14) {
            Label(model.waitingLine, systemImage: "questionmark.bubble")
            if let pause = model.pauseLine {
                Label(pause, systemImage: "pause.circle").foregroundStyle(.orange)
            }
            Spacer()
            if model.examsStarted {
                Label(tr("Exams running in the background"), systemImage: "graduationcap")
                    .foregroundStyle(.secondary)
            }
            if let spend = model.spendLine {
                Label(spend, systemImage: "dollarsign.circle").foregroundStyle(.secondary)
            }
        }
        .font(.callout)
        .lineLimit(1)
        .padding(.horizontal, 14)
        .padding(.vertical, 7)
    }
}
