/// How many questions a review you start shows (`questionme review --depth`). Every depth
/// looks just as hard and costs the same: depth only sets how many of the questions it
/// found you see, and deep groups them by topic.
public enum ReviewDepth: String, CaseIterable, Identifiable, Sendable {
    case quick
    case standard
    case deep

    public var id: String { rawValue }

    /// What QuestionMe uses when nothing was picked: the CLI's own default.
    public static let usual = ReviewDepth.standard

    public var label: String {
        switch self {
        case .quick: return tr("Quick")
        case .standard: return tr("Standard")
        case .deep: return tr("Deep")
        }
    }

    /// One line on what you get.
    public var explanation: String {
        switch self {
        case .quick: return tr("Up to 5 questions: only the most important.")
        case .standard: return tr("Up to 8 questions.")
        case .deep: return tr("Up to 30 questions, grouped by topic.")
        }
    }

    /// What it is stored as, read back: anything else is the usual depth.
    public init(stored: String?) {
        self = stored.flatMap(ReviewDepth.init(rawValue:)) ?? .usual
    }
}
