import Foundation

/// The app's languages: the same two as QuestionMe, kept in step with its language setting.
public enum Lang: String, CaseIterable, Sendable, Identifiable {
    case en = "en"
    case zhCN = "zh-CN"

    public var id: String { rawValue }

    /// The name shown in the language picker, in its own language.
    public var name: String { self == .en ? "English" : "简体中文" }

    /// For dates, numbers and the system's own words in controls.
    public var locale: Locale { Locale(identifier: self == .zhCN ? "zh_CN" : "en_US") }

    public init?(code: String?) {
        guard let code else { return nil }
        let c = code.replacingOccurrences(of: "_", with: "-").lowercased()
        if c == "en" || c.hasPrefix("en-") {
            self = .en
        } else if c == "zh" || c == "zh-cn" || c.hasPrefix("zh-hans") || c == "zh-sg" {
            self = .zhCN
        } else {
            return nil
        }
    }

    /// The Mac's own first language, if it is one of these two.
    public static var system: Lang {
        for code in Locale.preferredLanguages {
            if let lang = Lang(code: code) { return lang }
        }
        return .en
    }
}

/// The app's words. Keys are the English text; `tr` looks up the Chinese one when the
/// language is Chinese. `{name}` marks a value filled in by `tr(_:_:)`.
///
/// tests/macos/test_app_strings.py checks that every `tr("...")` in the app has a Chinese
/// entry, that no entry is unused, and that each keeps its `{placeholders}`.
public enum L10n {
    public static var lang: Lang = .en

    public static func tr(_ key: String, _ args: [String: String] = [:]) -> String {
        var text = lang == .zhCN ? (ZH[key] ?? key) : key
        for (name, value) in args {
            text = text.replacingOccurrences(of: "{\(name)}", with: value)
        }
        return text
    }
}

/// Shorthand for `L10n.tr`.
public func tr(_ key: String, _ args: [String: String] = [:]) -> String {
    L10n.tr(key, args)
}
