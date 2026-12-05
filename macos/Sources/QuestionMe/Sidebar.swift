import AppKit
import QuestionMeCore
import SwiftUI

/// The one window once QuestionMe is set up: a sidebar that is always there (the light,
/// then Questions, Watching, Settings and Help), the part you picked beside it, and back and
/// forward arrows in the toolbar.
///
/// The sidebar is a plain column, not a split view's: a split view's sidebar can be folded
/// away (macOS 26 shows its button even when asked not to), and once folded it left the
/// pages pushed right and up, under the toolbar, with no way back.
struct AppWindow: View {
    @EnvironmentObject var model: AppModel
    @Environment(\.drawnFlat) private var drawnFlat

    static let sidebarWidth: CGFloat = 250

    var body: some View {
        layout
            .sheet(isPresented: $model.showAdd) {
                AddSheet().environmentObject(model).environment(\.locale, model.lang.locale)
            }
            .confirmationDialog(model.examsQuestion, isPresented: $model.askExams) {
                Button(tr("Take the exams")) { model.startExams() }
                Button(tr("Cancel"), role: .cancel) {}
            } message: {
                Text(tr("Each exam checks that your model gets one topic's math and logic right before it may question your work there. A one-time cost: each model takes them once, and a pass never expires. Your spend limits apply."))
            }
    }

    @ViewBuilder private var layout: some View {
        if drawnFlat {
            // Pictures (`--snapshots`): a picture of the window leaves out its toolbar, so
            // the same arrows, title and buttons are drawn in a bar above the part.
            HStack(spacing: 0) {
                sidebar
                Divider()
                VStack(spacing: 0) {
                    HStack(spacing: 12) {
                        NavigationArrows()
                        Text(title).font(.headline)
                        Spacer()
                        HStack(spacing: 8) { actions }
                            .labelStyle(.iconOnly)
                            .buttonStyle(.borderless)
                    }
                    .padding(.horizontal, 14)
                    .padding(.vertical, 9)
                    Divider()
                    detail
                }
            }
        } else {
            HStack(spacing: 0) {
                sidebar
                Divider()
                detail
            }
            // What scrolls under the toolbar is hidden by it, not seen through it.
            .modifier(HardTopEdge())
            .navigationTitle(title)
            .toolbar {
                ToolbarItemGroup(placement: .navigation) { NavigationArrows() }
                ToolbarItemGroup(placement: .primaryAction) { actions }
            }
        }
    }

    private var sidebar: some View {
        Sidebar()
            // A new language draws it again from scratch, so no word stays behind.
            .id(model.lang)
            .frame(width: Self.sidebarWidth)
            .frame(maxHeight: .infinity)
            .background(SidebarBackground(flat: drawnFlat))
            .layoutProbe("sidebar")
    }

    private var detail: some View {
        ZStack {
            // The page stays loaded while another part is shown, so going back is instant.
            // It reloads itself in a new language (`reloadToken`).
            QuestionsPage(page: model.page)
                .opacity(model.section == .questions ? 1 : 0)
                .allowsHitTesting(model.section == .questions)
                .accessibilityHidden(model.section != .questions)
            if model.section == .watching {
                WatchingView().background(Color(nsColor: .windowBackgroundColor))
                    .id(model.lang)
            }
            if model.section == .settings {
                SettingsPage().background(Color(nsColor: .windowBackgroundColor))
                    .id(model.lang)
            }
            if model.section == .help {
                HelpView().background(Color(nsColor: .windowBackgroundColor))
                    .id(model.lang)
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .layoutProbe("detail")
    }

    private var title: String {
        switch model.section {
        case .questions: return tr("Questions")
        case .watching: return tr("Watching")
        case .settings: return tr("Settings")
        case .help: return tr("Help")
        }
    }

    @ViewBuilder private var actions: some View {
        switch model.section {
        case .questions:
            Button { model.page.reloadToken += 1 } label: {
                Label(tr("Reload"), systemImage: "arrow.clockwise")
            }
            .help(tr("Reload the page"))
            Button {
                if let url = model.page.url { NSWorkspace.shared.open(url) }
            } label: {
                Label(tr("Open in browser"), systemImage: "safari")
            }
            .help(tr("Open this page in your web browser"))
            .disabled(model.page.url == nil)
        case .watching:
            Button { model.showAdd = true } label: {
                Label(tr("Review something…"), systemImage: "plus")
            }
            .help(tr("Add a folder, a GitHub repository or a web page, and review it"))
        case .settings, .help:
            EmptyView()
        }
    }
}

/// Back and forward, as in a browser: through the parts of the window and the pages of
/// Questions you have been to (also ⌘[ and ⌘]).
struct NavigationArrows: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        ControlGroup {
            Button { model.goBack() } label: {
                Label(tr("Go back"), systemImage: "chevron.left")
            }
            .help(tr("Go back"))
            .disabled(!model.canGoBack)
            Button { model.goForward() } label: {
                Label(tr("Go forward"), systemImage: "chevron.right")
            }
            .help(tr("Go forward"))
            .disabled(!model.canGoForward)
        }
        .controlGroupStyle(.navigation)
    }
}

/// On macOS 26 a toolbar is glass and what scrolls under it shows through, faded: with
/// text under text that read as a broken page. A hard edge keeps the bar solid.
struct HardTopEdge: ViewModifier {
    func body(content: Content) -> some View {
        if #available(macOS 26.0, *) {
            content.scrollEdgeEffectStyle(.hard, for: .top)
        } else {
            content
        }
    }
}

/// The sidebar's background: the system's sidebar material in the window, a plain colour
/// in pictures (which leave a material blank).
struct SidebarBackground: View {
    let flat: Bool

    var body: some View {
        if flat {
            Color(nsColor: .underPageBackgroundColor)
        } else {
            SidebarMaterial()
        }
    }
}

struct SidebarMaterial: NSViewRepresentable {
    func makeNSView(context: Context) -> NSVisualEffectView {
        let view = NSVisualEffectView()
        view.material = .sidebar
        view.blendingMode = .behindWindow
        view.state = .followsWindowActiveState
        return view
    }

    func updateNSView(_ view: NSVisualEffectView, context: Context) {}
}

/// Pictures of the window (`--snapshots`) lay the sidebar beside the rest instead of in a
/// split view, whose glass sidebar a picture leaves blank.
private struct DrawnFlatKey: EnvironmentKey {
    static let defaultValue = false
}

extension EnvironmentValues {
    var drawnFlat: Bool {
        get { self[DrawnFlatKey.self] }
        set { self[DrawnFlatKey.self] = newValue }
    }
}

struct Sidebar: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        VStack(spacing: 0) {
            StatusCard()
                .padding(.horizontal, 10)
                .padding(.top, 10)
                .padding(.bottom, 4)
            List(selection: Binding<AppModel.Section?>(
                get: { model.section },
                set: { if let section = $0 { model.section = section } }
            )) {
                Label(tr("Questions"), systemImage: "questionmark.bubble")
                    .badge(model.state?.openQuestions ?? 0)
                    .tag(AppModel.Section.questions)
                Label(tr("Watching"), systemImage: "eye")
                    .badge(model.state?.watchedCount ?? 0)
                    .tag(AppModel.Section.watching)
                Label(tr("Settings"), systemImage: "gearshape")
                    .tag(AppModel.Section.settings)
                Label(tr("Help"), systemImage: "book")
                    .tag(AppModel.Section.help)
            }
            .listStyle(.sidebar)
            SpendFooter()
                .padding(10)
        }
    }
}

/// The light: green while QuestionMe runs, yellow while it starts or is paused, red when it
/// is off or needs you, with what it means and one button to fix it.
struct StatusCard: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack(spacing: 8) {
                StatusLight(light: model.status.light)
                Text(model.statusTitle)
                    .font(.headline)
                    .lineLimit(2)
                    .fixedSize(horizontal: false, vertical: true)
                Spacer(minLength: 0)
                if model.status.isBusy || !model.reviewsStarting.isEmpty {
                    ProgressView().controlSize(.small)
                }
            }
            if !model.statusDetail.isEmpty {
                Text(model.statusDetail)
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .fixedSize(horizontal: false, vertical: true)
            }
            if let line = model.runsOnLine {
                Label(line, systemImage: "desktopcomputer")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .lineLimit(2)
                    .fixedSize(horizontal: false, vertical: true)
            }
            if let action = model.statusAction {
                Button(action.title) { Task { await model.perform(action) } }
                    .controlSize(.small)
                    .buttonStyle(.borderedProminent)
                    .disabled(model.busy != nil)
                    .padding(.top, 2)
            }
        }
        .padding(10)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(
            RoundedRectangle(cornerRadius: 10).fill(Color.primary.opacity(0.06))
        )
        .accessibilityElement(children: .combine)
        .layoutProbe("status-card")
    }
}

struct StatusLight: View {
    let light: RunStatus.Light
    var size: CGFloat = 11

    var body: some View {
        Circle()
            .fill(color)
            .frame(width: size, height: size)
            .shadow(color: color.opacity(0.7), radius: light == .gray ? 0 : 3)
            .accessibilityLabel(Text(name))
    }

    var color: Color {
        switch light {
        case .green: return .green
        case .yellow: return .yellow
        case .red: return .red
        case .gray: return .gray
        }
    }

    var name: String {
        switch light {
        case .green: return tr("Green")
        case .yellow: return tr("Yellow")
        case .red: return tr("Red")
        case .gray: return tr("Gray")
        }
    }
}

/// This month's spend under the list; a click opens Spending in Settings.
struct SpendFooter: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        if let spend = model.state?.spend {
            Button { model.showSettings(.spending) } label: {
                VStack(alignment: .leading, spacing: 4) {
                    Text(model.spendLine ?? "")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                        .fixedSize(horizontal: false, vertical: true)
                    if let cap = spend.limits.monthly.flatMap(Double.init), cap > 0,
                       let spent = Double(spend.monthUsd)
                    {
                        ProgressView(value: min(spent, cap), total: cap)
                            .tint(spent >= cap ? .red : spent >= cap * 0.8 ? .orange : .accentColor)
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .help(tr("What the money went to, and the limits"))
        }
    }
}
