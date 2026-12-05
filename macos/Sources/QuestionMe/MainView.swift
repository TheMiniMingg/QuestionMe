import AppKit
import QuestionMeCore
import SwiftUI

/// The window: installing, then setup the first time, then the app (`AppWindow`).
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
                AppWindow()
            case .failed(let message):
                FailureView(message: message)
            }
        }
        .environment(\.locale, model.lang.locale)
        .task { await model.start() }
        // Help before the window has its sidebar (installing, setup, a failure).
        .sheet(isPresented: $model.showHelpSheet) {
            HelpView(inSheet: true)
                .environmentObject(model)
                .environment(\.locale, model.lang.locale)
                .frame(minWidth: 760, idealWidth: 860, minHeight: 560, idealHeight: 720)
        }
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
            if let step = Installer.step(in: model.installLines) {
                Text(Self.words(step)).font(.caption).foregroundStyle(.secondary).lineLimit(1)
            }
            DisclosureGroup(tr("Details"), isExpanded: $showDetails) {
                LogBox(lines: model.installLines)
            }
        }
    }

    /// The step in the app's language (install.sh prints English; its lines stay under
    /// Details).
    static func words(_ step: InstallStep) -> String {
        switch step {
        case .usingUV: return tr("Using uv, already on this Mac…")
        case .installingUV: return tr("Installing uv, the tool QuestionMe installs with…")
        case .installing: return tr("Installing QuestionMe…")
        case .addOns: return tr("Adding back your add-ons…")
        case .installed: return tr("Installed.")
        case .failed: return tr("Something went wrong. The details say what.")
        }
    }
}

struct FailureView: View {
    @EnvironmentObject var model: AppModel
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
                if model.installedNewer != nil {
                    // Reinstalling would move the newer QuestionMe back: the app is what
                    // needs updating.
                    Button(tr("Download the newest app")) { NSWorkspace.shared.open(Links.download) }
                        .keyboardShortcut(.defaultAction)
                    Button(tr("Try again")) { Task { await model.start(force: true) } }
                } else {
                    Button(tr("Try again")) { Task { await model.start(force: true) } }
                        .keyboardShortcut(.defaultAction)
                    Button(tr("Reinstall QuestionMe")) {
                        Task {
                            await model.reinstall()
                            await model.start(force: true)
                        }
                    }
                    .disabled(model.busy != nil || model.facts == nil)
                }
                Button(tr("Help")) { model.showHelp("troubleshooting") }
            }
            if let busy = model.busy {
                HStack(spacing: 8) {
                    ProgressView().controlSize(.small)
                    Text(busy + "…").foregroundStyle(.secondary)
                }
            }
        }
    }
}

/// Your questions: the QuestionMe page (the same page as `questionme open`).
struct QuestionsPage: View {
    @EnvironmentObject var model: AppModel
    @ObservedObject var page: PageServer

    var body: some View {
        Group {
            if let url = page.url {
                PageWebView(
                    url: url, reloadToken: page.reloadToken, freshToken: page.freshToken,
                    asked: page.asked
                ) { restart() }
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
