import Foundation

/// Any JSON value: what a setting holds in `questionme app-settings`.
public enum JSONValue: Codable, Equatable, Hashable, Sendable {
    case null
    case bool(Bool)
    case number(Double)
    case string(String)
    case array([JSONValue])
    case object([String: JSONValue])

    public init(from decoder: Decoder) throws {
        let c = try decoder.singleValueContainer()
        if c.decodeNil() {
            self = .null
        } else if let b = try? c.decode(Bool.self) {
            self = .bool(b)
        } else if let n = try? c.decode(Double.self) {
            self = .number(n)
        } else if let s = try? c.decode(String.self) {
            self = .string(s)
        } else if let a = try? c.decode([JSONValue].self) {
            self = .array(a)
        } else {
            self = .object(try c.decode([String: JSONValue].self))
        }
    }

    public func encode(to encoder: Encoder) throws {
        var c = encoder.singleValueContainer()
        switch self {
        case .null: try c.encodeNil()
        case .bool(let b): try c.encode(b)
        case .number(let n):
            if n == n.rounded(), abs(n) < 1e15 { try c.encode(Int64(n)) } else { try c.encode(n) }
        case .string(let s): try c.encode(s)
        case .array(let a): try c.encode(a)
        case .object(let o): try c.encode(o)
        }
    }

    /// A scalar as a person types it: "2", "0.5", "08:45", "" for none.
    public var text: String {
        switch self {
        case .null: return ""
        case .bool(let b): return b ? "on" : "off"
        case .number(let n):
            if n == n.rounded(), abs(n) < 1e15 { return String(Int64(n)) }
            return String(n)
        case .string(let s): return s
        case .array, .object: return json
        }
    }

    public var bool: Bool? {
        switch self {
        case .bool(let b): return b
        case .string(let s): return ["on", "true", "yes", "1"].contains(s.lowercased())
        default: return nil
        }
    }

    /// A list of text (lines, folders, chosen values).
    public var strings: [String] {
        if case .array(let a) = self { return a.map(\.text) }
        return []
    }

    public var array: [JSONValue] {
        if case .array(let a) = self { return a }
        return []
    }

    public var object: [String: JSONValue] {
        if case .object(let o) = self { return o }
        return [:]
    }

    public var isNull: Bool { self == .null }

    /// Compact JSON, keys sorted (what `app-set` takes for lists, records and maps).
    public var json: String {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        guard let data = try? encoder.encode(self) else { return "null" }
        return String(decoding: data, as: UTF8.self)
    }

    public static func list(_ values: [String]) -> JSONValue { .array(values.map { .string($0) }) }
}

/// What `questionme app-settings` reports: every setting the app's own sections do not
/// cover, grouped, with labels already in the user's language (see app_settings.py).
public struct SettingsCatalog: Decodable, Equatable, Sendable {
    public static let supportedSchema = 1

    public var schema: Int
    public var error: String?
    public var groups: [Group]

    public struct Group: Decodable, Equatable, Sendable, Identifiable {
        public var id: String
        public var title: String
        public var help: String?
        public var items: [Item]
        public var actions: [Action]
    }

    public struct Item: Decodable, Equatable, Sendable, Identifiable {
        public var key: String
        public var kind: String
        public var label: String
        public var help: String?
        public var value: JSONValue?
        public var choices: [Choice]?
        /// A map's names, when only some are allowed.
        public var keys: [Choice]?
        /// A map's values, when only some are allowed.
        public var values: [Choice]?
        public var min: Double?
        public var max: Double?
        public var placeholder: String?
        public var optional: Bool?
        /// A record's fields.
        public var fields: [Item]?

        public var id: String { key }
        public var current: JSONValue { value ?? .null }

        public init(key: String, kind: String, label: String, value: JSONValue? = nil) {
            self.key = key
            self.kind = kind
            self.label = label
            self.value = value
        }

        /// The label of a choice, or the value itself.
        public func label(of value: String) -> String {
            (choices ?? keys ?? []).first { $0.value == value }?.label ?? value
        }

        /// What `app-set` takes for `new`: on/off, text, or JSON for lists and records.
        public static func argument(kind: String, _ new: JSONValue) -> String {
            switch kind {
            case "bool": return (new.bool ?? false) ? "on" : "off"
            case "lines", "paths", "pairs", "multi", "records", "map": return new.json
            default: return new.text
            }
        }
    }

    public struct Choice: Decodable, Equatable, Hashable, Sendable, Identifiable {
        public var value: String
        public var label: String
        public var id: String { value }

        public init(value: String, label: String) {
            self.value = value
            self.label = label
        }
    }

    public struct Action: Decodable, Equatable, Sendable, Identifiable {
        public var id: String
        public var label: String
        public var args: [String]
        public var help: String?
        public var confirm: String?
    }

    public static func decode(_ output: String) -> SettingsCatalog? {
        guard let start = output.firstIndex(of: "{"), let end = output.lastIndex(of: "}") else {
            return nil
        }
        return try? JSONDecoder().decode(SettingsCatalog.self, from: Data(output[start...end].utf8))
    }

    public func group(_ id: String) -> Group? { groups.first { $0.id == id } }
}

/// One row of `questionme thresholds list --json`.
public struct Threshold: Decodable, Equatable, Sendable, Identifiable {
    public var check: String
    public var key: String
    public var pack: String
    public var defaultValue: Double
    public var yours: Double?
    public var kind: String
    public var condition: String

    public var id: String { "\(check)/\(key)" }

    enum CodingKeys: String, CodingKey {
        case check, key, pack, yours, kind, condition
        case defaultValue = "default"
    }

    public static func decodeList(_ output: String) -> [Threshold]? {
        guard let start = output.firstIndex(of: "["), let end = output.lastIndex(of: "]") else {
            return nil
        }
        return try? JSONDecoder().decode([Threshold].self, from: Data(output[start...end].utf8))
    }

    /// "0.3", "30", "1.5".
    public static func shown(_ value: Double) -> String {
        if value == value.rounded(), abs(value) < 1e15 { return String(Int64(value)) }
        return String(value)
    }

    public func matches(_ search: String) -> Bool {
        let s = search.trimmed.lowercased()
        if s.isEmpty { return true }
        return [check, key, pack, condition].contains { $0.lowercased().contains(s) }
    }
}
