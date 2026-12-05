import Foundation

/// What `questionme scan --json` reports: everything QuestionMe can see, grouped, each item
/// with whether it is watched already and about what one of its reviews costs (see
/// src/questionme/schedule/scan.py). Data only, in English; the app words it itself.
///
/// Scanning makes no model call and changes nothing. Nothing is watched until you pick it
/// (`questionme scan --watch <locator>` for each).
public struct ScanReport: Decodable, Equatable, Sendable {
    public static let supportedSchema = 1

    public var schema: Int
    public var scannedAt: String?
    public var offline: Bool?
    public var groups: [Group]
    public var costs: Costs?

    public struct Group: Decodable, Equatable, Sendable, Identifiable {
        public var id: String
        public var items: [Item]
        /// Why its list could not be read (English, as the source said it).
        public var error: String?
        /// Items left out over the group's cap.
        public var more: Int?

        public init(id: String, items: [Item], error: String? = nil, more: Int? = nil) {
            self.id = id
            self.items = items
            self.error = error
            self.more = more
        }
    }

    public struct Item: Decodable, Equatable, Sendable, Identifiable {
        public var locator: String
        public var name: String
        /// folder, file, git, github, web, tools, pick, position, engine or trades.
        public var kind: String
        /// The folder's path or the page's address, as a person reads it.
        public var place: String?
        /// QuestionMe may read it now; watching one that it may not lets it.
        public var allowed: Bool
        /// False for rows shown for information only (trade sources).
        public var watchable: Bool
        /// watched, reviewed or new.
        public var state: String
        public var targetId: String?
        public var facts: Facts?
        public var lastReviewAt: String?
        public var lastReviewUsd: String?
        public var costLow: String?
        public var costHigh: String?

        public var id: String { locator }
        /// It can be ticked: it could be watched and is not yet.
        public var pickable: Bool { watchable && state != "watched" }

        enum CodingKeys: String, CodingKey {
            case locator, name, kind, allowed, watchable, state, targetId, facts
            case lastReviewAt, lastReviewUsd, costLow, costHigh
            case place = "where"
        }

        public init(
            locator: String, name: String, kind: String, place: String? = nil, allowed: Bool = true,
            watchable: Bool = true, state: String = "new", facts: Facts? = nil,
            lastReviewAt: String? = nil, lastReviewUsd: String? = nil,
            costLow: String? = nil, costHigh: String? = nil
        ) {
            self.locator = locator
            self.name = name
            self.kind = kind
            self.place = place
            self.allowed = allowed
            self.watchable = watchable
            self.state = state
            self.facts = facts
            self.lastReviewAt = lastReviewAt
            self.lastReviewUsd = lastReviewUsd
            self.costLow = costLow
            self.costHigh = costHigh
        }
    }

    /// A few facts for a row's line; each kind has its own.
    public struct Facts: Decodable, Equatable, Sendable {
        public var git: Bool?
        public var isPrivate: Bool?
        public var side: String?
        public var trades: Int?
        public var engines: [String]?
        public var openTrades: Int?
        public var off: Bool?
        public var broker: String?
        public var paper: Bool?
        public var tools: Int?

        enum CodingKeys: String, CodingKey {
            case git, side, trades, engines, off, broker, paper, tools
            case isPrivate = "private"
            case openTrades = "open"
        }

        public init(
            git: Bool? = nil, isPrivate: Bool? = nil, side: String? = nil, trades: Int? = nil,
            engines: [String]? = nil, openTrades: Int? = nil, off: Bool? = nil,
            broker: String? = nil, paper: Bool? = nil, tools: Int? = nil
        ) {
            self.git = git
            self.isPrivate = isPrivate
            self.side = side
            self.trades = trades
            self.engines = engines
            self.openTrades = openTrades
            self.off = off
            self.broker = broker
            self.paper = paper
            self.tools = tools
        }
    }

    public struct Costs: Decodable, Equatable, Sendable {
        public var reviewLow: String?
        public var reviewHigh: String?
        /// history, typical or guess.
        public var basis: String?
        public var historyCount: Int?
        public var scheduledCap: String?
        public var reviewCap: String?
        public var monthlyCap: String?
        public var monthSpent: String?
        public var weeklyPerMonth: String?
        /// The limit on scheduled reviews a day: more Saturday reviews than this are skipped.
        public var reviewsPerDay: Int?
        /// Targets in the Saturday review now.
        public var watchedWeekly: Int?

        public init(
            reviewLow: String? = nil, reviewHigh: String? = nil, basis: String? = nil,
            historyCount: Int? = nil, scheduledCap: String? = nil, reviewCap: String? = nil,
            monthlyCap: String? = nil, monthSpent: String? = nil, weeklyPerMonth: String? = nil,
            reviewsPerDay: Int? = nil, watchedWeekly: Int? = nil
        ) {
            self.reviewLow = reviewLow
            self.reviewHigh = reviewHigh
            self.basis = basis
            self.historyCount = historyCount
            self.scheduledCap = scheduledCap
            self.reviewCap = reviewCap
            self.monthlyCap = monthlyCap
            self.monthSpent = monthSpent
            self.weeklyPerMonth = weeklyPerMonth
            self.reviewsPerDay = reviewsPerDay
            self.watchedWeekly = watchedWeekly
        }
    }

    public init(groups: [Group], costs: Costs? = nil, schema: Int = ScanReport.supportedSchema) {
        self.schema = schema
        self.groups = groups
        self.costs = costs
    }

    /// Rows that can be ticked, in the order shown.
    public var pickable: [Item] { groups.flatMap(\.items).filter(\.pickable) }

    /// Decodes the command's output; nil when it is not the report (an older command line
    /// has no `scan`, and prints its usage error instead).
    public static func decode(_ output: String) -> ScanReport? {
        guard let data = jsonObject(in: output) else { return nil }
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        return try? decoder.decode(ScanReport.self, from: data)
    }

    static func jsonObject(in output: String) -> Data? {
        // Only the JSON object: a warning printed before it must not spoil it.
        guard let start = output.firstIndex(of: "{"), let end = output.lastIndex(of: "}") else {
            return nil
        }
        return Data(output[start...end].utf8)
    }

    // MARK: - Words

    /// A group's heading.
    public static func title(_ group: String) -> String {
        switch group {
        case "folders": return tr("Folders")
        case "git": return tr("Git repositories on this Mac")
        case "github": return tr("GitHub repositories")
        case "web": return tr("Websites")
        case "tools": return tr("Connected tool servers")
        // The add-on's groups: a scan lists them only where the add-on is installed.
        case "picks": return tr("Mingstreet Top Picks")
        case "positions": return tr("Mingstreet open positions")
        case "engines": return tr("Mingstreet strategy engines")
        case "trades": return tr("Trades")
        default:
            let words = group.replacingOccurrences(of: "_", with: " ")
            return words.prefix(1).uppercased() + words.dropFirst()
        }
    }

    /// A note under a group, when it has one to say.
    public static func footer(_ group: Group) -> String? {
        if group.id == "trades" {
            return tr("Every new trade is already checked against your plans after 12:45 and 16:45 ET, with no model, so there is nothing to pick here.")
        }
        return nil
    }

    static let brokers = ["webull_mcp": "Webull", "alpaca_api": "Alpaca", "ibkr_flex": "Interactive Brokers"]

    /// What the row is and its state: "~/code/engine · git repository · new".
    public static func detail(_ item: Item, now: Date = Date()) -> String {
        var parts: [String] = []
        let f = item.facts ?? Facts()
        if ["folder", "file", "git", "web", "github"].contains(item.kind), let place = item.place {
            parts.append(place)
        }
        if f.git == true { parts.append(tr("git repository")) }
        if item.kind == "github", f.isPrivate == true { parts.append(tr("private")) }
        if item.kind == "tools" {
            let count = f.tools ?? 0
            parts.append(count == 1
                ? tr("connected tool server, 1 tool allowed")
                : tr("connected tool server, {count} tools allowed", ["count": String(count)]))
        }
        if item.kind == "pick" { parts.append(tr("in Top Picks now")) }
        if ["pick", "position", "engine"].contains(item.kind), item.state != "watched" {
            parts.append(tr("watched for the Saturday review only: its numbers change every build"))
        }
        if item.kind == "position", let trades = f.trades, trades > 0 {
            var line = trades == 1 ? tr("1 open trade") : tr("{count} open trades", ["count": String(trades)])
            if let engines = f.engines, !engines.isEmpty {
                line += tr(" ({detail})", ["detail": engines.joined(separator: tr(", "))])
            }
            parts.append(line)
        }
        if item.kind == "engine" {
            if f.off == true {
                parts.append(tr("paused or switched off"))
            } else if let open = f.openTrades {
                parts.append(open == 1 ? tr("1 open trade") : tr("{count} open trades", ["count": String(open)]))
            }
        }
        if item.kind == "trades" {
            var broker = brokers[f.broker ?? ""] ?? tr("export files")
            if let paper = f.paper {
                broker += tr(" ({detail})", ["detail": paper ? tr("paper") : tr("live")])
            }
            parts.append(broker)
            return parts.joined(separator: " · ")
        }
        switch item.state {
        case "new" where !item.watchable: break  // shown for information only
        case "watched": parts.append(tr("watched"))
        case "reviewed":
            if let at = item.lastReviewAt.flatMap(RunStatus.parseDate) {
                parts.append(tr("reviewed {ago}", ["ago": ago(at, now: now)]))
            } else {
                parts.append(tr("reviewed before"))
            }
        default: parts.append(tr("new"))
        }
        if !item.allowed { parts.append(tr("not allowed yet: watching it lets QuestionMe read it")) }
        return parts.joined(separator: " · ")
    }

    /// "about $0.40 to $1.00 a review (its last review cost $1.74)", or nil.
    public static func cost(_ item: Item) -> String? {
        guard item.watchable, let range = money(item.costLow, item.costHigh) else { return nil }
        var line = tr("about {cost} a review", ["cost": range])
        if let last = item.lastReviewUsd {
            line += tr(" ({detail})", ["detail": tr("its last review cost ${usd}", ["usd": last])])
        }
        return line
    }

    /// "$0.40 to $1.00", or "$1.00" when both ends are the same.
    public static func money(_ low: String?, _ high: String?) -> String? {
        guard let low, let high else { return nil }
        return low == high ? "$" + low : tr("${low} to ${high}", ["low": low, "high": high])
    }

    /// About what the Saturday reviews of `items` cost in a month, low and high, in dollars.
    public static func monthRange(_ items: [Item], weeklyPerMonth: String?) -> (low: Decimal, high: Decimal) {
        let weeks = weeklyPerMonth.flatMap { Decimal(string: $0) } ?? Decimal(string: "4.33")!
        var low = Decimal(0)
        var high = Decimal(0)
        for item in items {
            guard let l = item.costLow.flatMap({ Decimal(string: $0) }),
                  let h = item.costHigh.flatMap({ Decimal(string: $0) }) else { continue }
            low += l * weeks
            high += h * weeks
        }
        return (low, high)
    }

    /// "2 picked: about $6.93 to $8.67 a month for their Saturday reviews, plus a quick
    /// review when one changes."
    public func pickedNote(_ items: [Item], warn: Bool = true) -> String {
        let (low, high) = Self.monthRange(items, weeklyPerMonth: costs?.weeklyPerMonth)
        let range = Self.money(Self.cents(low), Self.cents(high)) ?? ""
        let note = items.count == 1
            ? tr("1 picked: about {cost} a month for its Saturday reviews, plus a quick review when it changes.", ["cost": range])
            : tr("{count} picked: about {cost} a month for their Saturday reviews, plus a quick review when one changes.", ["count": String(items.count), "cost": range])
        return ([note] + (warn ? warnings(items) : [])).joined(separator: " ")
    }

    /// What a limit would stop once `items` are watched too: more Saturday reviews than the
    /// scheduled reviews allowed in a day, or a month of them over the monthly limit.
    public func warnings(_ items: [Item]) -> [String] {
        guard let costs else { return [] }
        var out: [String] = []
        let new = items.filter { $0.state != "watched" }
        let total = (costs.watchedWeekly ?? 0) + new.count
        if let limit = costs.reviewsPerDay, total > limit {
            out.append(tr("That makes {total} Saturday reviews, over your limit of {limit} scheduled reviews a day, so some would be skipped. Change it in Settings › Spending.",
                          ["total": String(total), "limit": String(limit)]))
        }
        let high = Self.monthRange(new, weeklyPerMonth: costs.weeklyPerMonth).high
        if let cap = costs.monthlyCap.flatMap({ Decimal(string: $0) }) {
            let spent = costs.monthSpent.flatMap { Decimal(string: $0) } ?? 0
            if high > cap - spent {
                out.append(tr("Up to {cost} a month is more than is left of your ${cap} monthly limit, which stops every review when it is reached.",
                              ["cost": "$" + Self.cents(high), "cap": costs.monthlyCap ?? ""]))
            }
        }
        return out
    }

    /// Where the costs come from and what holds them.
    public var costsNote: String {
        guard let costs else { return "" }
        if costs.basis == "none" {
            return tr("No model is set up yet, so what a review costs is not known.")
        }
        let basis: String
        switch costs.basis {
        case "history": basis = tr("your last {count} reviews", ["count": String(costs.historyCount ?? 0)])
        case "guess": basis = tr("a review's typical use at a guessed price for an unknown model")
        default: basis = tr("a review's typical use at your model's price")
        }
        var out = tr("Costs are estimates from {basis}.", ["basis": basis])
        if let cap = costs.scheduledCap {
            out += " " + tr("Each watched review stops at ${cap}, your limit for scheduled reviews.", ["cap": cap])
        }
        if let cap = costs.monthlyCap, let spent = costs.monthSpent {
            out += " " + tr("This month: ${spent} of your ${cap} limit.", ["spent": spent, "cap": cap])
        }
        return out
    }

    /// Two decimals, rounded up to the cent, as the command line writes money.
    static func cents(_ value: Decimal) -> String {
        var v = value
        var rounded = Decimal()
        NSDecimalRound(&rounded, &v, 2, .up)
        let f = NumberFormatter()
        f.locale = Locale(identifier: "en_US_POSIX")
        f.minimumFractionDigits = 2
        f.maximumFractionDigits = 2
        f.numberStyle = .decimal
        f.usesGroupingSeparator = false
        return f.string(from: rounded as NSDecimalNumber) ?? "\(rounded)"
    }

    static func ago(_ date: Date, now: Date) -> String {
        let minutes = Int(now.timeIntervalSince(date) / 60)
        if minutes < 1 { return tr("just now") }
        if minutes < 90 { return tr("{n} min ago", ["n": String(minutes)]) }
        let hours = minutes / 60
        if hours < 48 { return tr("{n} h ago", ["n": String(hours)]) }
        return tr("{n} days ago", ["n": String(hours / 24)])
    }
}

/// What `questionme scan --json --watch ...` reports for each item picked.
public struct ScanPicks: Decodable, Equatable, Sendable {
    public var picked: [Picked]

    public struct Picked: Decodable, Equatable, Sendable {
        public var locator: String
        public var targetId: String?
        public var name: String?
        public var allowedNow: Bool?
        public var already: Bool?
        /// Why it could not be watched (English, as QuestionMe said it).
        public var error: String?
    }

    public static func decode(_ output: String) -> ScanPicks? {
        guard let data = ScanReport.jsonObject(in: output) else { return nil }
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        return try? decoder.decode(ScanPicks.self, from: data)
    }
}
