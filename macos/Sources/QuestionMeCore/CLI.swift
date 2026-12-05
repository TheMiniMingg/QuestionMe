import Foundation

/// The command lines the app runs. The app changes nothing itself: every change goes through
/// the same `questionme` command a person would type, so the rules live in one place.
public enum CLI {
    public static func appState(full: Bool = false, online: Bool = false) -> [String] {
        var args = ["app-state"]
        if full { args.append("--full") }
        if online { args.append("--online") }
        return args
    }

    public static func setLanguage(_ code: String) -> [String] { ["settings", "set", "language", code] }

    /// `questionme caps set <name> <value>`; `value` nil turns a limit off (`none`).
    public static func setCap(_ name: Limit, _ value: String?) -> [String] {
        ["caps", "set", name.rawValue, value ?? "none"]
    }

    public static func pause(days: Int?) -> [String] {
        days.map { ["pause", "--days", String($0)] } ?? ["pause"]
    }

    public static let resume = ["resume"]

    /// `questionme settings set <name> <value>`: one look setting of the questions page.
    public static func setDisplay(_ name: String, _ value: String) -> [String] {
        ["settings", "set", name, value]
    }

    /// Lets QuestionMe read a folder, GitHub repository or website you picked (prints JSON
    /// with the locator reviews use). Choosing it in the app is your permission.
    public static func allow(_ target: String) -> [String] { ["app-allow", target] }

    /// Watch a target: a quick review when it changes, a deep one every Saturday.
    public static func watch(_ locator: String) -> [String] { ["watch", locator] }

    /// Watch a target with its own options (the row's Options…): which reviews it gets,
    /// and the least hours between two reviews its changes start.
    public static func watch(_ locator: String, changes: Bool, weekly: Bool, minHours: Double) -> [String] {
        [
            "watch", locator,
            changes ? "--changes" : "--no-changes",
            weekly ? "--weekly" : "--no-weekly",
            "--min-hours", WatchHours.argument(minHours),
        ]
    }

    public static func unwatch(_ targetId: String) -> [String] { ["unwatch", targetId] }

    /// Everything QuestionMe can see, as JSON: no model call, nothing changed.
    /// `offline` asks no website or service (only what is on this Mac).
    public static func scan(offline: Bool = false) -> [String] {
        offline ? ["scan", "--json", "--offline"] : ["scan", "--json"]
    }

    /// Watches the items picked from a scan (lets QuestionMe read each first if it could
    /// not), as JSON. Choosing them in the app is your permission, as Add is.
    public static func watchPicks(_ locators: [String]) -> [String] {
        ["scan", "--json"] + locators.flatMap { ["--watch", $0] }
    }

    /// A review you start, with no preview (the app said what it costs before you clicked).
    public static func review(_ locator: String, intent: String? = nil, depth: ReviewDepth = .usual) -> [String] {
        var args = ["review", locator, "--yes"]
        if depth != .usual { args += ["--depth", depth.rawValue] }
        if let intent = intent?.trimmed, !intent.isEmpty { args += ["--intent", intent] }
        return args
    }

    /// Every setting the app has no section of its own for (see `SettingsCatalog`).
    public static let appSettings = ["app-settings"]
    /// The help sections installed add-ons add, in each language (JSON).
    public static let appHelp = ["app-help"]

    /// Changes one of them: `value` is on/off, text, or JSON for lists and records.
    /// `--` first: a value such as -30 is a value, not an option.
    public static func appSet(_ key: String, _ value: String) -> [String] { ["app-set", "--", key, value] }

    /// Stores an optional key (a data source's, a GitHub token...) given on standard input
    /// in the keychain; empty input removes it. Never the model's key (that is `setup`).
    public static func appSecret(_ name: String) -> [String] { ["app-secret", name] }

    public static let thresholds = ["thresholds", "list", "--json"]

    public static func setThreshold(_ check: String, _ key: String, _ value: String) -> [String] {
        ["thresholds", "set", check, key, value]
    }

    public static func resetThreshold(_ check: String, _ key: String) -> [String] {
        ["thresholds", "reset", check, key]
    }

    /// Background work's health line, each job's last and next run, and recent failures.
    public static let scheduleStatus = ["schedule", "status"]

    /// `questionme --version`: "questionme 0.3.0 (installed from 0.3.0)".
    public static let version = ["--version"]
    public static let doctor = ["doctor"]
    public static let examsStatus = ["exams"]
    public static let examsRun = ["exams", "run", "--yes"]
    /// Stops the exams at work; the ones that finished keep their results.
    public static let examsStop = ["exams", "stop"]
    public static let schedulerOn = ["schedule", "install"]
    public static let schedulerOff = ["schedule", "uninstall"]
    public static let uninstall = ["uninstall", "--yes"]
    /// The page, served for this app until it quits; it stops by itself after two hours
    /// without a request, so a page left behind by a crash does not run for ever.
    public static let webPage = ["web", "--no-open", "--idle-exit", "7200"]

    /// Adds QuestionMe to Claude Code and the Claude desktop app, changing nothing else.
    public static let addToClaude = [
        "setup", "--yes", "--no-check", "--claude", "--no-schedule", "--no-exams", "--no-mingstreet",
    ]

    /// Connects Mingstreet (its address comes from Claude Code), changing nothing else. Only
    /// shown where Mingstreet is offered (the private add-on).
    public static let connectMingstreet = [
        "setup", "--yes", "--no-check", "--no-claude", "--no-schedule", "--no-exams", "--mingstreet",
    ]
    /// Signs in to Mingstreet in the browser (it waits up to five minutes for you).
    public static let mingstreetSignIn = ["app-sign-in"]

    /// The spend limits `questionme caps set` knows.
    public enum Limit: String, CaseIterable, Sendable {
        case monthly
        case review
        case call
        case scheduledReview = "scheduled-review"
        case reviewsPerDay = "reviews-per-day"

        /// Whether `none` (no limit) is allowed.
        public var canBeOff: Bool { self == .monthly || self == .call }
        public var isCount: Bool { self == .reviewsPerDay }
    }
}

/// What the setup window (and the Model settings) send to `questionme setup --yes`.
public struct SetupRequest: Equatable, Sendable {
    public var provider: String
    public var model: String
    public var baseURL: String?
    public var priceIn: String?
    public var priceOut: String?
    /// A new key, piped in with `--key-stdin`; nil keeps the stored one.
    public var key: String?
    public var language: String?
    public var reviewCap: String?
    public var monthlyCap: String?
    /// nil leaves Claude, the scheduler and Mingstreet as setup's defaults decide.
    public var claude: Bool?
    public var schedule: Bool?
    public var mingstreet: Bool?
    /// Send one short test call (it costs a fraction of a cent).
    public var check: Bool

    public init(
        provider: String, model: String, baseURL: String? = nil, priceIn: String? = nil,
        priceOut: String? = nil, key: String? = nil, language: String? = nil,
        reviewCap: String? = nil, monthlyCap: String? = nil, claude: Bool? = nil,
        schedule: Bool? = nil, mingstreet: Bool? = nil, check: Bool = true
    ) {
        self.provider = provider
        self.model = model
        self.baseURL = baseURL
        self.priceIn = priceIn
        self.priceOut = priceOut
        self.key = key
        self.language = language
        self.reviewCap = reviewCap
        self.monthlyCap = monthlyCap
        self.claude = claude
        self.schedule = schedule
        self.mingstreet = mingstreet
        self.check = check
    }

    /// The arguments; the key is never among them (`stdin` carries it).
    public var arguments: [String] {
        var args = ["setup", "--yes", "--provider", provider, "--model", model]
        if let baseURL = baseURL?.trimmed, !baseURL.isEmpty { args += ["--base-url", baseURL] }
        if let priceIn = priceIn?.trimmed, let priceOut = priceOut?.trimmed,
            !priceIn.isEmpty, !priceOut.isEmpty
        {
            args += ["--price-in", priceIn, "--price-out", priceOut]
        }
        if stdin != nil { args.append("--key-stdin") }
        if let language { args += ["--language", language] }
        if let reviewCap = reviewCap?.trimmed, !reviewCap.isEmpty { args += ["--review-cap", reviewCap] }
        if let monthlyCap = monthlyCap?.trimmed, !monthlyCap.isEmpty { args += ["--monthly-cap", monthlyCap] }
        if let claude { args.append(claude ? "--claude" : "--no-claude") }
        if let schedule { args.append(schedule ? "--schedule" : "--no-schedule") }
        if let mingstreet { args.append(mingstreet ? "--mingstreet" : "--no-mingstreet") }
        args.append(check ? "--check" : "--no-check")
        // The app starts the exams itself afterwards, when asked, so it can show their cost.
        args.append("--no-exams")
        return args
    }

    /// What goes to standard input: the new key, if one was typed.
    public var stdin: String? {
        guard let key = key?.trimmed, !key.isEmpty else { return nil }
        return key
    }
}

public enum WebPageLink {
    /// The login link `questionme web` prints (`http://127.0.0.1:<port>/login?t=<token>`).
    public static func find(in text: String) -> URL? {
        let pattern = #"http://(127\.0\.0\.1|localhost):[0-9]{1,5}/login\?t=[A-Za-z0-9_\-]+"#
        guard let range = text.range(of: pattern, options: .regularExpression) else { return nil }
        return URL(string: String(text[range]))
    }

    /// Whether `url` is the app's own page (same host and port as `page`).
    public static func isOwnPage(_ url: URL, page: URL) -> Bool {
        guard let host = url.host, ["127.0.0.1", "localhost"].contains(host) else { return false }
        return url.scheme == "http" && url.port == page.port
    }

    /// A page of it as back and forward remember it: its path and query (`/reviews/r1`,
    /// `/?q=q1`), never the login link (its token is used once) and never the port (a
    /// page started again gets a new one).
    public static func place(of url: URL) -> String? {
        guard let components = URLComponents(url: url, resolvingAgainstBaseURL: true) else { return nil }
        let path = components.percentEncodedPath.isEmpty ? "/" : components.percentEncodedPath
        guard path.hasPrefix("/"), !path.hasPrefix("//"), path != "/login" else { return nil }
        if let query = components.percentEncodedQuery, !query.isEmpty { return path + "?" + query }
        return path
    }
}

/// What the questions window does with a link that leaves the page. A browser would not
/// follow `file:` links from the page, nor open other apps' links without asking; the app
/// is no looser: web pages, mail and the editors the page links to (`questionme settings`,
/// editor) open in their own app, a local file is shown in the Finder (never opened: it may
/// be a script from a repository under review), and anything else is ignored.
public enum ExternalLink: Equatable, Sendable {
    case open
    case reveal
    case ignore
    /// A button on the page asking this app to act (`questionme-app://review`): it only
    /// opens a part of the app, never starts anything by itself.
    case app(AppLink)

    public static let openSchemes: Set<String> = ["https", "http", "mailto", "vscode", "cursor"]
    public static let appScheme = "questionme-app"

    public static func action(for url: URL) -> ExternalLink {
        guard let scheme = url.scheme?.lowercased() else { return .ignore }
        if scheme == appScheme {
            return AppLink(rawValue: (url.host ?? "").lowercased()).map { .app($0) } ?? .ignore
        }
        if scheme == "file" { return url.path.isEmpty ? .ignore : .reveal }
        return openSchemes.contains(scheme) ? .open : .ignore
    }
}

/// What a `questionme-app://` link on the page opens.
public enum AppLink: String, Equatable, Sendable {
    /// The window to add something and review it.
    case review
    /// What QuestionMe watches.
    case watching
    /// Settings.
    case settings
    /// The exams: asks, with their cost, before taking them.
    case exams
}

/// The choices for "at most one review every …" on a watched row.
public enum WatchHours {
    public static let choices: [Double] = [1, 2, 4, 8, 12, 24, 48, 168]

    /// "4", "0.5": what `--min-hours` takes.
    public static func argument(_ hours: Double) -> String {
        let clamped = min(max(hours, 0.25), 168)
        return clamped == clamped.rounded() ? String(Int(clamped)) : String(clamped)
    }
}

/// Checks for amounts typed in the app, the same rules `questionme caps` uses.
public enum Amount {
    /// "2", "2.50", "$2.50" -> "2.50"; nil when it is not a dollar amount from 0 to 100,000.
    public static func dollars(_ text: String) -> String? {
        var t = text.trimmed
        if t.hasPrefix("$") { t.removeFirst() }
        guard !t.isEmpty, t.allSatisfy({ $0.isASCII && ($0.isNumber || $0 == ".") }),
            t.filter({ $0 == "." }).count <= 1, let value = Decimal(string: t, locale: Locale(identifier: "en_US_POSIX")),
            value >= 0, value <= 100_000
        else { return nil }
        return t
    }

    /// A whole number from 0 to 500 (scheduled reviews per day).
    public static func count(_ text: String) -> String? {
        guard let n = Int(text.trimmed), (0...500).contains(n) else { return nil }
        return String(n)
    }
}

extension String {
    public var trimmed: String { trimmingCharacters(in: .whitespacesAndNewlines) }
}
