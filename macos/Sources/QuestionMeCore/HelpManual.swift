import Foundation

/// The help manual, read from the Markdown in `HelpText` (the same files the local web page
/// shows at /help: src/questionme/help/). It reads the same small subset of Markdown as
/// src/questionme/help/__init__.py, with the same rules:
///
/// - `# Title` once, then the introduction;
/// - `## Section title {#id}` starts a section (ids are the same in both languages);
/// - `### Heading`, paragraphs, `- ` bullets and `1. ` items (a line indented two spaces
///   continues an item), fenced code, `| tables |` and `> notes`;
/// - inline `**bold**`, `` `code` `` and `[links](...)`, drawn by the app.
///
/// Lines of a paragraph are joined with a space, except next to Chinese, which takes none.
public struct HelpManual: Equatable, Sendable {
    public enum Block: Equatable, Sendable {
        case heading(String)
        case paragraph(String)
        case note(String)
        case bullets([String])
        case numbered([String])
        case code(String)
        /// The first row is the header.
        case table([[String]])
    }

    public struct Section: Identifiable, Equatable, Sendable {
        public let id: String
        public let title: String
        public let blocks: [Block]
        /// Its words without Markdown, for search.
        public let plain: String

        public init(id: String, title: String, blocks: [Block]) {
            self.id = id
            self.title = title
            self.blocks = blocks
            var words = [title]
            for block in blocks {
                switch block {
                case .heading(let t), .paragraph(let t), .note(let t), .code(let t): words.append(t)
                case .bullets(let items), .numbered(let items): words += items
                case .table(let rows): words += rows.map { $0.joined(separator: " ") }
                }
            }
            plain = HelpManual.plain(words.joined(separator: " "))
        }
    }

    public let title: String
    public let intro: [Block]
    public let sections: [Section]

    public init(title: String, intro: [Block], sections: [Section]) {
        self.title = title
        self.intro = intro
        self.sections = sections
    }

    public static let en = HelpManual.parse(HelpText.en)
    public static let zhCN = HelpManual.parse(HelpText.zhCN)

    /// The manual in one language.
    public static func of(_ lang: Lang) -> HelpManual { lang == .zhCN ? zhCN : en }

    /// The sections that mention `query` (case ignored); every section when it is empty.
    public func matching(_ query: String) -> [Section] {
        let q = query.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !q.isEmpty else { return sections }
        return sections.filter { $0.plain.range(of: q, options: [.caseInsensitive, .diacriticInsensitive]) != nil }
    }

    /// The manual with the sections an add-on's help adds after it (a section whose id the
    /// manual has already is left out).
    public func adding(_ markdown: String) -> HelpManual {
        let extra = HelpManual.parse(markdown).sections
        let known = Set(sections.map(\.id))
        let added = extra.filter { !known.contains($0.id) }
        return added.isEmpty ? self : HelpManual(title: title, intro: intro, sections: sections + added)
    }

    // MARK: - Reading the Markdown

    public static func parse(_ markdown: String) -> HelpManual {
        var title = ""
        var intro: [Block] = []
        var sections: [Section] = []
        var current: (id: String, title: String)?
        var blocks: [Block] = []

        func close() {
            if let current {
                sections.append(Section(id: current.id, title: current.title, blocks: blocks))
            } else {
                intro += blocks
            }
            blocks = []
        }

        let lines = markdown.replacingOccurrences(of: "\r\n", with: "\n").components(separatedBy: "\n")
        var i = 0
        while i < lines.count {
            let line = lines[i]
            let stripped = trim(line)
            if stripped.isEmpty {
                i += 1
            } else if line.hasPrefix("# "), title.isEmpty {
                title = trim(String(line.dropFirst(2)))
                i += 1
            } else if let header = sectionHeader(line) {
                close()
                current = header
                i += 1
            } else if line.hasPrefix("### ") {
                blocks.append(.heading(trim(String(line.dropFirst(4)))))
                i += 1
            } else if stripped.hasPrefix("```") {
                var body: [String] = []
                i += 1
                while i < lines.count, !trim(lines[i]).hasPrefix("```") {
                    body.append(lines[i])
                    i += 1
                }
                i += 1  // the closing fence
                blocks.append(.code(body.joined(separator: "\n")))
            } else if stripped.hasPrefix("|") {
                var rows: [[String]] = []
                while i < lines.count, trim(lines[i]).hasPrefix("|") {
                    let cells = tableCells(lines[i])
                    if !isRule(cells) { rows.append(cells) }
                    i += 1
                }
                blocks.append(.table(rows))
            } else if stripped.hasPrefix(">") {
                var body: [String] = []
                while i < lines.count, trim(lines[i]).hasPrefix(">") {
                    body.append(String(trim(lines[i]).dropFirst()))
                    i += 1
                }
                blocks.append(.note(joinLines(body)))
            } else if line.hasPrefix("- ") || isNumbered(line) {
                let numbered = !line.hasPrefix("- ")
                var items: [String] = []
                while i < lines.count {
                    let here = lines[i]
                    let starts = numbered ? isNumbered(here) : here.hasPrefix("- ")
                    if starts {
                        let rest = here.firstIndex(of: " ").map { String(here[here.index(after: $0)...]) } ?? ""
                        items.append(rest)
                        i += 1
                    } else if here.hasPrefix("  "), !trim(here).isEmpty, let last = items.last {
                        items[items.count - 1] = joinLines([last, here])
                        i += 1
                    } else {
                        break
                    }
                }
                let joined = items.map { joinLines([$0]) }
                blocks.append(numbered ? .numbered(joined) : .bullets(joined))
            } else {
                // A paragraph: this line, then the lines up to a blank one or another block.
                var body = [line]
                i += 1
                while i < lines.count {
                    let here = lines[i]
                    let s = trim(here)
                    if s.isEmpty || here.hasPrefix("#") || here.hasPrefix("- ") || here.hasPrefix("> ")
                        || s.hasPrefix("```") || s.hasPrefix("|") || isNumbered(here)
                    {
                        break
                    }
                    body.append(here)
                    i += 1
                }
                blocks.append(.paragraph(joinLines(body)))
            }
        }
        close()
        return HelpManual(title: title, intro: intro, sections: sections)
    }

    /// `## Title {#id}` -> (id, title).
    static func sectionHeader(_ line: String) -> (id: String, title: String)? {
        guard line.hasPrefix("## ") else { return nil }
        let body = trim(String(line.dropFirst(3)))
        guard body.hasSuffix("}"), let open = body.range(of: "{#", options: .backwards) else { return nil }
        let id = String(body[open.upperBound..<body.index(before: body.endIndex)])
        let name = trim(String(body[..<open.lowerBound]))
        // a-z, 0-9 and "-", as the Python reader's [a-z0-9-]+.
        let allowed = id.unicodeScalars.allSatisfy {
            (97...122).contains($0.value) || (48...57).contains($0.value) || $0.value == 45
        }
        guard !id.isEmpty, allowed, !name.isEmpty else { return nil }
        return (id, name)
    }

    static func isNumbered(_ line: String) -> Bool {
        let digits = line.prefix(while: { $0.isASCII && $0.isNumber })
        return !digits.isEmpty && line.dropFirst(digits.count).hasPrefix(". ")
    }

    static func tableCells(_ line: String) -> [String] {
        var inner = trim(line)
        if inner.hasPrefix("|") { inner.removeFirst() }
        if inner.hasSuffix("|") { inner.removeLast() }
        return inner.components(separatedBy: "|").map(trim)
    }

    static func isRule(_ cells: [String]) -> Bool {
        cells.allSatisfy { cell in cell.contains("-") && cell.allSatisfy { "-: ".contains($0) } }
    }

    static func trim(_ text: String) -> String {
        text.trimmingCharacters(in: .whitespaces)
    }

    /// Lines of one paragraph as one line: a space between them, none next to Chinese.
    public static func joinLines(_ lines: [String]) -> String {
        var out = ""
        for raw in lines {
            let line = trim(raw)
            guard let first = line.first else { continue }
            if let last = out.last, !isCJK(last), !isCJK(first) {
                out += " "
            }
            out += line
        }
        return out
    }

    static func isCJK(_ c: Character) -> Bool {
        guard let v = c.unicodeScalars.first?.value else { return false }
        return (0x2E80...0x9FFF).contains(v) || (0xFF00...0xFFEF).contains(v)
    }

    // MARK: - Inline text

    /// The words of some Markdown without its marks: a link's label, bold and code as text.
    public static func plain(_ markdown: String) -> String {
        var out = ""
        var rest = Substring(markdown)
        while let open = rest.firstIndex(of: "[") {
            out += rest[..<open]
            let after = rest[rest.index(after: open)...]
            if let close = after.firstIndex(of: "]"),
               after[close...].dropFirst().hasPrefix("("),
               let end = after[close...].firstIndex(of: ")")
            {
                out += after[..<close]
                rest = after[after.index(after: end)...]
            } else {
                out += "["
                rest = after
            }
        }
        out += rest
        return out.replacingOccurrences(of: "**", with: "").replacingOccurrences(of: "`", with: "")
    }

    /// The Markdown with each link into the app (`questionme-app://`) as its plain label:
    /// before setup the window has no Watching or Settings to go to, so those are not links.
    public static func withoutAppLinks(_ markdown: String) -> String {
        var out = ""
        var rest = Substring(markdown)
        while let open = rest.firstIndex(of: "[") {
            out += rest[..<open]
            let after = rest[rest.index(after: open)...]
            if let close = after.firstIndex(of: "]"),
               after[close...].dropFirst().hasPrefix("("),
               let end = after[close...].firstIndex(of: ")")
            {
                let target = after[after.index(close, offsetBy: 2)..<end]
                if target.lowercased().hasPrefix("questionme-app:") {
                    out += after[..<close]
                } else {
                    out += rest[open...end]
                }
                rest = after[after.index(after: end)...]
            } else {
                out += "["
                rest = after
            }
        }
        out += rest
        return out
    }

    /// The Markdown made safe for an inline Markdown reader: a single `*` outside code (as in
    /// E*TRADE) is escaped, so it never pairs with another one into italics. `**` stays bold.
    public static func inlineMarkdown(_ markdown: String) -> String {
        var out = ""
        let parts = markdown.components(separatedBy: "`")
        for (index, part) in parts.enumerated() {
            if index > 0 { out += "`" }
            guard index % 2 == 0 else {
                out += part
                continue
            }
            let chars = Array(part)
            for (j, c) in chars.enumerated() {
                if c == "*" {
                    let before = j > 0 && chars[j - 1] == "*"
                    let after = j + 1 < chars.count && chars[j + 1] == "*"
                    if !before && !after {
                        out += "\\*"
                        continue
                    }
                }
                out.append(c)
            }
        }
        return out
    }

    /// How wide each column of a table should be, relative to the others: from its longest
    /// cell (up to a point), with Chinese characters counted twice.
    public static func columnWeights(_ rows: [[String]]) -> [Double] {
        let count = rows.map(\.count).max() ?? 0
        return (0..<count).map { column in
            let longest = rows.map { row -> Int in
                guard column < row.count else { return 0 }
                return plain(row[column]).reduce(0) { $0 + (isCJK($1) ? 2 : 1) }
            }.max() ?? 0
            return Double(min(longest, 48) + 4)
        }
    }
}

/// Where a link in the manual leads: another section, a part of the app, or a web page.
public enum ManualLink: Equatable, Sendable {
    case section(String)
    case questions
    case watching
    /// The window to add something and review it.
    case review
    /// Settings, at one of its parts (a `SettingsPart` or a group id) or at the top.
    case settings(String?)
    case web(URL)

    public init?(_ url: URL) {
        let text = url.absoluteString
        if text.hasPrefix("#") {
            let id = String(text.dropFirst())
            guard !id.isEmpty else { return nil }
            self = .section(id)
            return
        }
        switch url.scheme?.lowercased() {
        case "questionme-app":
            switch url.host?.lowercased() {
            case "questions": self = .questions
            case "watching": self = .watching
            case "review": self = .review
            case "settings":
                let part = url.path.trimmingCharacters(in: CharacterSet(charactersIn: "/"))
                self = .settings(part.isEmpty ? nil : part)
            default: return nil
            }
        case "https", "http":
            self = .web(url)
        default:
            return nil
        }
    }
}
