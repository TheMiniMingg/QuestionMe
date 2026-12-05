import AppKit
import QuestionMeCore
import SwiftUI

/// Help: the manual (the whole workflow, what each part and command does, setting up,
/// costs, what to do when something goes wrong), with a tab for English and one for
/// Simplified Chinese, its contents and a search. The text is compiled in (`HelpText`), so
/// it works with no network and no page server; add-ons add their own sections after it.
struct HelpView: View {
    @EnvironmentObject var model: AppModel
    @Environment(\.dismiss) private var dismiss
    /// In a sheet (before setup is done): with a Done button.
    var inSheet = false
    @State private var query = ""

    private var lang: Lang { model.helpLang ?? model.lang }
    private var manual: HelpManual { model.helpManual(lang) }

    var body: some View {
        VStack(spacing: 0) {
            bar
                .padding(.horizontal, 16)
                .padding(.vertical, 10)
                .layoutProbe("help-bar")
            Divider()
            ScrollViewReader { proxy in
                ScrollView {
                    HelpPage(manual: manual, query: query) { model.helpTarget = $0 }
                        .environment(\.locale, lang.locale)
                        .environment(\.helpAppLinks, model.phase == .ready)
                        .padding(.horizontal, 28)
                        .padding(.vertical, 22)
                        .frame(maxWidth: 820, alignment: .leading)
                        .frame(maxWidth: .infinity, alignment: .leading)
                }
                .environment(\.openURL, OpenURLAction { url in
                    if let link = ManualLink(url) {
                        model.openHelpLink(link)
                    } else if url.scheme == "https" || url.scheme == "http" {
                        NSWorkspace.shared.open(url)
                    }
                    return .handled
                })
                .onChange(of: model.helpTarget) { id in jump(proxy, to: id) }
                .onChange(of: query) { _ in proxy.scrollTo(HelpPage.top, anchor: .top) }
                .onAppear { jump(proxy, to: model.helpTarget) }
            }
        }
        .task {
            guard !model.isDemo else { return }
            await model.loadHelpAddons()
        }
    }

    private var bar: some View {
        HStack(spacing: 12) {
            Picker(tr("Language of the manual"), selection: Binding(
                get: { lang },
                set: { model.helpLang = $0 }
            )) {
                ForEach(Lang.allCases) { lang in Text(verbatim: lang.name).tag(lang) }
            }
            .pickerStyle(.segmented)
            .labelsHidden()
            .fixedSize()
            .help(tr("Language of the manual"))
            Menu(tr("Contents")) {
                ForEach(manual.matching(query)) { section in
                    Button(section.title) { model.helpTarget = section.id }
                }
            }
            .fixedSize()
            Spacer(minLength: 8)
            HStack(spacing: 4) {
                Image(systemName: "magnifyingglass").foregroundStyle(.secondary)
                TextField(tr("Search the manual"), text: $query)
                    .textFieldStyle(.roundedBorder)
            }
            .frame(maxWidth: 240)
            if inSheet {
                Button(tr("Done")) { dismiss() }
                    .keyboardShortcut(.defaultAction)
            }
        }
    }

    private func jump(_ proxy: ScrollViewProxy, to id: String?) {
        guard let id else { return }
        if !query.isEmpty, !manual.matching(query).contains(where: { $0.id == id }) {
            query = ""  // the section is hidden by the search: show everything first
        }
        // A moment later, once a cleared search has drawn every section again.
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.05) {
            withAnimation { proxy.scrollTo(HelpPage.anchor(id), anchor: .top) }
            model.helpTarget = nil
        }
    }
}

/// The manual's text: its title, introduction and contents (or what a search found), then
/// each section.
struct HelpPage: View {
    let manual: HelpManual
    let query: String
    let go: (String) -> Void

    static let top = "help-top"

    /// A section's id in the scroll view (its own id could clash with another view's).
    static func anchor(_ id: String) -> String { "help:" + id }

    private var trimmed: String { query.trimmingCharacters(in: .whitespacesAndNewlines) }
    private var shown: [HelpManual.Section] { manual.matching(query) }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Color.clear.frame(height: 0).id(Self.top)
            if trimmed.isEmpty {
                Text(verbatim: manual.title)
                    .font(.largeTitle.weight(.semibold))
                    .padding(.bottom, 10)
                HelpBlocks(blocks: manual.intro)
                HelpContents(sections: manual.sections, go: go)
                    .padding(.top, 16)
            } else {
                Text(shown.isEmpty
                     ? tr("No section mentions “{text}”.", ["text": trimmed])
                     : tr("Sections that mention “{text}”: {count}.", ["text": trimmed, "count": String(shown.count)]))
                    .font(.callout)
                    .foregroundStyle(.secondary)
            }
            ForEach(shown) { section in
                VStack(alignment: .leading, spacing: 10) {
                    Text(verbatim: section.title)
                        .font(.title2.weight(.semibold))
                    Divider()
                    HelpBlocks(blocks: section.blocks)
                }
                .padding(.top, 30)
                .id(Self.anchor(section.id))
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

/// The list of sections, as links in two columns.
struct HelpContents: View {
    let sections: [HelpManual.Section]
    let go: (String) -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(tr("Contents")).font(.headline)
            FlowLayout(spacing: 4) {
                ForEach(sections) { section in
                    Button(section.title) { go(section.id) }
                        .buttonStyle(.link)
                        .font(.callout)
                        .padding(.horizontal, 6)
                        .padding(.vertical, 2)
                        .background(Capsule().fill(Color.primary.opacity(0.05)))
                }
            }
        }
        .padding(12)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(RoundedRectangle(cornerRadius: 10).fill(Color.primary.opacity(0.04)))
    }
}

struct HelpBlocks: View {
    let blocks: [HelpManual.Block]

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            ForEach(Array(blocks.enumerated()), id: \.offset) { _, block in
                HelpBlockView(block: block)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

struct HelpBlockView: View {
    let block: HelpManual.Block
    @Environment(\.helpAppLinks) private var appLinks

    var body: some View {
        switch block {
        case .heading(let text):
            Text(HelpInline.text(text, appLinks: appLinks))
                .font(.title3.weight(.semibold))
                .padding(.top, 8)
        case .paragraph(let text):
            Text(HelpInline.text(text, appLinks: appLinks))
                .fixedSize(horizontal: false, vertical: true)
                .modifier(Selectable(markdown: text))
        case .note(let text):
            Text(HelpInline.text(text, appLinks: appLinks))
                .fixedSize(horizontal: false, vertical: true)
                .modifier(Selectable(markdown: text))
                .padding(10)
                .frame(maxWidth: .infinity, alignment: .leading)
                .background(RoundedRectangle(cornerRadius: 8).fill(Color.accentColor.opacity(0.10)))
        case .bullets(let items):
            HelpList(items: items, numbered: false)
        case .numbered(let items):
            HelpList(items: items, numbered: true)
        case .code(let code):
            Text(verbatim: code)
                .font(.system(.callout, design: .monospaced))
                .fixedSize(horizontal: false, vertical: true)
                .textSelection(.enabled)
                .padding(10)
                .frame(maxWidth: .infinity, alignment: .leading)
                .background(RoundedRectangle(cornerRadius: 6).fill(Color.primary.opacity(0.06)))
        case .table(let rows):
            HelpTable(rows: rows)
        }
    }
}

struct HelpList: View {
    let items: [String]
    let numbered: Bool
    @Environment(\.helpAppLinks) private var appLinks

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            ForEach(Array(items.enumerated()), id: \.offset) { index, item in
                HStack(alignment: .firstTextBaseline, spacing: 8) {
                    Text(verbatim: numbered ? "\(index + 1)." : "•")
                        .monospacedDigit()
                        .foregroundStyle(.secondary)
                        .frame(minWidth: numbered ? 18 : 10, alignment: .trailing)
                    Text(HelpInline.text(item, appLinks: appLinks))
                        .fixedSize(horizontal: false, vertical: true)
                        .modifier(Selectable(markdown: item))
                        .frame(maxWidth: .infinity, alignment: .leading)
                }
            }
        }
        .padding(.leading, 4)
    }
}

/// A table: rows of cells in columns as wide as their text needs, relative to each other,
/// so long text wraps inside its column at any window width.
struct HelpTable: View {
    let rows: [[String]]
    @Environment(\.helpAppLinks) private var appLinks

    var body: some View {
        let weights = HelpManual.columnWeights(rows).map { CGFloat($0) }
        VStack(alignment: .leading, spacing: 0) {
            ForEach(Array(rows.enumerated()), id: \.offset) { index, row in
                if index > 0 { Divider() }
                HelpRowLayout(weights: weights) {
                    ForEach(Array(row.enumerated()), id: \.offset) { _, cell in
                        Text(HelpInline.text(cell, appLinks: appLinks))
                            .font(index == 0 ? .callout.weight(.semibold) : .callout)
                            .fixedSize(horizontal: false, vertical: true)
                            .modifier(Selectable(markdown: cell))
                    }
                }
                .padding(.vertical, 6)
                .padding(.horizontal, 10)
                .background(index == 0 ? Color.primary.opacity(0.05) : Color.clear)
            }
        }
        .overlay(RoundedRectangle(cornerRadius: 8).stroke(Color.secondary.opacity(0.25)))
        .clipShape(RoundedRectangle(cornerRadius: 8))
    }
}

/// One row of a table: each cell gets its column's share of the width.
struct HelpRowLayout: Layout {
    let weights: [CGFloat]
    var spacing: CGFloat = 12

    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        let width = proposal.width ?? 640
        let widths = columnWidths(width, count: subviews.count)
        var height: CGFloat = 0
        for (index, view) in subviews.enumerated() {
            height = max(height, view.sizeThatFits(ProposedViewSize(width: widths[index], height: nil)).height)
        }
        return CGSize(width: width, height: height)
    }

    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        let widths = columnWidths(bounds.width, count: subviews.count)
        var x = bounds.minX
        for (index, view) in subviews.enumerated() {
            view.place(
                at: CGPoint(x: x, y: bounds.minY), anchor: .topLeading,
                proposal: ProposedViewSize(width: widths[index], height: nil)
            )
            x += widths[index] + spacing
        }
    }

    private func columnWidths(_ total: CGFloat, count: Int) -> [CGFloat] {
        guard count > 0 else { return [] }
        let usable = max(0, total - spacing * CGFloat(count - 1))
        let shares = (0..<count).map { $0 < weights.count ? max(weights[$0], 1) : 1 }
        let sum = shares.reduce(0, +)
        return shares.map { usable * $0 / sum }
    }
}

/// Text you can select and copy (a command, say), unless it has a link: selectable text
/// can swallow the click a link needs.
struct Selectable: ViewModifier {
    let markdown: String

    @ViewBuilder func body(content: Content) -> some View {
        if markdown.contains("](") {
            content
        } else {
            content.textSelection(.enabled)
        }
    }
}

/// Whether links into the window (Watching, Settings) are links: not before setup, when the
/// window has none of those parts yet.
private struct HelpAppLinksKey: EnvironmentKey {
    static let defaultValue = true
}

extension EnvironmentValues {
    var helpAppLinks: Bool {
        get { self[HelpAppLinksKey.self] }
        set { self[HelpAppLinksKey.self] = newValue }
    }
}

/// A line of the manual as styled text: bold, code and links (which the Help view follows).
enum HelpInline {
    static func text(_ markdown: String, appLinks: Bool = true) -> AttributedString {
        let source = appLinks ? markdown : HelpManual.withoutAppLinks(markdown)
        let safe = HelpManual.inlineMarkdown(source)
        let options = AttributedString.MarkdownParsingOptions(
            interpretedSyntax: .inlineOnlyPreservingWhitespace
        )
        if let styled = try? AttributedString(markdown: safe, options: options) { return styled }
        return AttributedString(HelpManual.plain(markdown))
    }
}
