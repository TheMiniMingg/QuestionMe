import Foundation

/// An export the page asked for: its Export links (`/export?format=md&q=<id>`) are caught by
/// the app, which asks where to save the file and runs `questionme export-questions` (read-only, no
/// model, no cost). Only known values pass: anything else in the link is dropped, and a
/// link with an unknown format is no export at all.
public struct ExportRequest: Equatable, Sendable {
    public static let formats = ["md", "pdf", "json", "html"]
    public static let sorts: Set<String> = ["serious", "newest", "target", "topic"]
    public static let statuses: Set<String> = [
        "open", "all", "deferred", "addressed_no_action", "addressed_needs_work", "dismissed",
    ]

    public var format: String
    public var questionIds: [String] = []
    public var sort: String?
    public var status: String?
    public var review: String?

    public init(format: String, questionIds: [String] = [], sort: String? = nil,
                status: String? = nil, review: String? = nil) {
        self.format = format
        self.questionIds = questionIds
        self.sort = sort
        self.status = status
        self.review = review
    }

    /// The request in a link to the page's `/export`, or nil for any other link.
    public init?(url: URL) {
        guard url.path == "/export",
            let items = URLComponents(url: url, resolvingAgainstBaseURL: true)?.queryItems
        else { return nil }
        func first(_ name: String) -> String? { items.first { $0.name == name }?.value }
        guard let format = first("format"), Self.formats.contains(format) else { return nil }
        self.format = format
        questionIds = items.filter { $0.name == "q" }.compactMap(\.value).filter(Self.isId)
        if let s = first("sort"), Self.sorts.contains(s) { sort = s }
        if let s = first("status"), Self.statuses.contains(s) { status = s }
        if let r = first("review"), Self.isId(r) { review = r }
    }

    /// A record id as QuestionMe makes them (`qst_0123abcd...`).
    static func isId(_ text: String) -> Bool {
        text.range(of: #"^[a-z]{3}_[0-9a-f]{16,64}$"#, options: .regularExpression) != nil
    }

    public var fileExtension: String { format }

    /// What the save window suggests: the question's id for one question, else the date.
    public func suggestedName(now: Date = Date()) -> String {
        if questionIds.count == 1 { return "questionme-\(questionIds[0]).\(format)" }
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.dateFormat = "yyyy-MM-dd-HHmm"
        return "questionme-questions-\(formatter.string(from: now)).\(format)"
    }

    public var formatName: String {
        ["md": "Markdown", "pdf": "PDF", "json": "JSON", "html": "HTML"][format] ?? format
    }
}

extension CLI {
    /// `questionme export-questions ... --out <path>`: the file goes where you chose in the save
    /// window (the command still refuses a place git can see, unless git ignores it).
    public static func export(_ request: ExportRequest, to path: String) -> [String] {
        var args = ["export-questions", "--format", request.format, "--out", path]
        if let sort = request.sort { args += ["--sort", sort] }
        if let status = request.status { args += ["--status", status] }
        if let review = request.review { args += ["--review", review] }
        if !request.questionIds.isEmpty { args += ["--"] + request.questionIds }
        return args
    }
}
