import Foundation

/// A release number such as `0.3.0` (or the tag `v0.3.0`), compared part by part.
/// Anything after the numbers (`0.3.0.dev1`, `0.3.0-beta`) is ignored.
public struct Version: Comparable, CustomStringConvertible, Sendable {
    public let parts: [Int]

    public init?(_ text: String) {
        var t = Substring(text.trimmingCharacters(in: .whitespacesAndNewlines))
        if t.hasPrefix("v") || t.hasPrefix("V") { t = t.dropFirst() }
        var numeric = t.prefix { $0.isASCII && ($0.isNumber || $0 == ".") }
        // `0.3.0.dev1` stops at the dot before `dev`; that dot belongs to the suffix.
        if numeric.hasSuffix("."), numeric.count < t.count { numeric = numeric.dropLast() }
        let pieces = numeric.split(separator: ".", omittingEmptySubsequences: false)
        guard !pieces.isEmpty, pieces.allSatisfy({ !$0.isEmpty }) else { return nil }
        let numbers = pieces.compactMap { Int($0) }
        guard numbers.count == pieces.count else { return nil }
        parts = numbers
    }

    public static func < (a: Version, b: Version) -> Bool {
        for i in 0..<max(a.parts.count, b.parts.count) {
            let x = i < a.parts.count ? a.parts[i] : 0
            let y = i < b.parts.count ? b.parts[i] : 0
            if x != y { return x < y }
        }
        return false
    }

    public static func == (a: Version, b: Version) -> Bool { !(a < b) && !(b < a) }

    public var description: String { parts.map(String.init).joined(separator: ".") }
}
