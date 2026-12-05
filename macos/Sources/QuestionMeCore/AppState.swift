import Foundation

/// What `questionme app-state [--full] [--online]` reports (see app_state.py). Every field
/// is optional so an older or newer command line still decodes; `schema` says whether the
/// meaning of a field changed.
public struct AppState: Decodable, Equatable, Sendable {
    /// The report version this app understands.
    public static let supportedSchema = 1

    public var schema: Int
    public var error: String?
    public var version: String?
    public var installedFrom: String?
    public var dataDir: String?
    public var language: String?
    public var systemLanguage: String?
    public var configured: Bool?
    public var model: Model?
    public var waiting: Waiting?
    public var pause: PauseState?
    public var spend: Spend?
    /// An exam run holds its lock now (started by the app, setup or a terminal).
    public var examsRunning: Bool?
    /// The scheduler: installed, ticking, and what it runs next.
    public var background: Background?
    /// Reviews at work now, and what went wrong in the last day.
    public var activity: Activity?
    /// What QuestionMe looks at: watched targets first, then recently reviewed ones.
    public var targets: [Target]?
    /// The look of the questions page (`questionme settings`).
    public var display: Display?
    // --full
    public var stepModels: [StepModel]?
    public var providers: [Provider]?
    public var scheduler: Scheduler?
    public var claude: Claude?
    public var exams: Exams?
    public var mingstreet: Mingstreet?
    /// provider -> models QuestionMe has prices for, newest first.
    public var knownModels: [String: [KnownModel]]?
    // --online
    public var latestRelease: String?

    public struct Model: Decodable, Equatable, Sendable {
        public var provider: String
        public var model: String
        public var baseUrl: String?
        public var priceKnown: Bool?
        public var key: Key?
    }

    public struct Key: Decodable, Equatable, Sendable {
        public var needed: Bool
        public var stored: Bool
        public var source: String?
        public var envVar: String?
        public var inKeychain: Bool?
    }

    public struct StepModel: Decodable, Equatable, Sendable {
        public var purpose: String
        public var provider: String
        public var model: String
    }

    public struct Waiting: Decodable, Equatable, Sendable {
        public var openQuestions: Int
        public var proposals: Int
    }

    public struct PauseState: Decodable, Equatable, Sendable {
        public var paused: Bool
        public var until: String?
    }

    public struct Spend: Decodable, Equatable, Sendable {
        public var monthUsd: String
        public var limits: Limits
        /// "exams", "reviews" and "other": what this month's spend went to.
        public var byKind: [String: KindSpend]?
    }

    public struct KindSpend: Decodable, Equatable, Sendable {
        public var usd: String
        public var calls: Int
    }

    public struct Background: Decodable, Equatable, Sendable {
        public var installed: Bool
        /// When background work was turned on (older QuestionMe: nil).
        public var installedAt: String?
        /// When the scheduler last woke up (every 5 minutes while it runs).
        public var lastTick: String?
        /// It has not woken up for 20 minutes, or never.
        public var late: Bool
        /// The next run of a job that would do something.
        public var next: String?
        public var jobs: [Job]?
    }

    public struct Job: Decodable, Equatable, Sendable, Identifiable {
        public var name: String
        public var next: String?
        /// A run would do something (its source is connected, trade reading is on...).
        public var active: Bool
        public var id: String { name }
    }

    public struct Activity: Decodable, Equatable, Sendable {
        public var reviewsRunning: [RunningReview]
        public var reviewsQueued: Int
        public var failedRuns: Int
        public var missedRuns: Int
        public var failedReviews: Int
    }

    public struct RunningReview: Decodable, Equatable, Sendable {
        public var reviewId: String
        public var targetId: String
        public var target: String
        public var started: String?
    }

    public struct Target: Decodable, Equatable, Sendable, Identifiable {
        public var id: String
        public var name: String
        public var kind: String
        public var locator: String
        public var watch: Watch?
        public var openQuestions: Int
        public var running: Bool
        public var lastReview: LastReview?
    }

    public struct Watch: Decodable, Equatable, Sendable {
        public var changes: Bool
        public var weekly: Bool
        /// Least hours between two reviews its changes start (0.25 to 168; 4 unless changed).
        public var minHours: Double?
    }

    public struct LastReview: Decodable, Equatable, Sendable {
        public var id: String
        public var at: String
        public var status: String
        public var questions: Int
        /// Why it failed, in QuestionMe's words (failed reviews only; may be English).
        public var error: String?
        /// Problems its own tools confirmed: findings, which it does not ask about.
        public var problems: Int?
    }

    /// `questionme settings` names, as `settings set` takes them.
    public struct Display: Decodable, Equatable, Sendable {
        public var language: String?
        public var questionLanguage: String?
        public var theme: String?
        public var font: String?
        public var customFont: String?
        public var fontSize: Int?
        public var lineHeight: Double?
        public var density: String?
        public var width: String?
        public var highContrast: Bool?
        public var expandDetails: Bool?
        public var editor: String?

        enum CodingKeys: String, CodingKey {
            case language, theme, font, density, width, editor
            case questionLanguage = "question-language"
            case customFont = "custom-font"
            case fontSize = "font-size"
            case lineHeight = "line-height"
            case highContrast = "high-contrast"
            case expandDetails = "expand-details"
        }

        public init() {}
    }

    public struct KnownModel: Decodable, Equatable, Sendable, Identifiable {
        public var id: String
        /// Dollars per million tokens read and written ("2", "0.30").
        public var priceIn: String
        public var priceOut: String
        /// Exam questions it still has to take (0: every topic is on; nil: unknown).
        public var examQuestions: Int?
        public var examUsd: String?
    }

    /// Dollar amounts are strings ("2.00"), so no rounding happens on the way.
    public struct Limits: Decodable, Equatable, Sendable {
        public var monthly: String?
        public var review: String?
        public var call: String?
        public var scheduledReview: String?
        public var reviewsPerDay: Int?

        enum CodingKeys: String, CodingKey {
            case monthly, review, call
            case scheduledReview = "scheduled-review"
            case reviewsPerDay = "reviews-per-day"
        }
    }

    public struct Provider: Decodable, Equatable, Sendable, Identifiable {
        public var id: String
        public var defaultModel: String?
        public var needsKey: Bool
        public var keyOptional: Bool
        public var needsBaseUrl: Bool
    }

    public struct Scheduler: Decodable, Equatable, Sendable {
        public var installed: Bool
        public var loaded: Bool?
    }

    public struct Claude: Decodable, Equatable, Sendable {
        public var codeInstalled: Bool
        public var codeRegistered: Bool
        public var desktopInstalled: Bool
        public var desktopRegistered: Bool

        public var anyInstalled: Bool { codeInstalled || desktopInstalled }
        public var registeredEverywhere: Bool {
            (!codeInstalled || codeRegistered) && (!desktopInstalled || desktopRegistered)
        }
    }

    public struct Exams: Decodable, Equatable, Sendable {
        public var questionsToTake: Int
        public var packsToTake: Int
        public var estimatedUsd: String?
        /// Topics a review may question now (every review model passed the exam); nil
        /// when no real model is set (the mock takes no exams).
        public var topicsOn: Int?
        public var topicsTotal: Int?

        /// No topic is on yet, so a review could only ask about missing context.
        public var noTopicsYet: Bool { topicsOn == 0 && (topicsTotal ?? 0) > 0 }
    }

    public struct Mingstreet: Decodable, Equatable, Sendable {
        public var offered: Bool?
        public var connected: Bool
        public var signedIn: Bool?
    }

    public init(schema: Int = AppState.supportedSchema) { self.schema = schema }

    /// Decodes the command's output. `nil` when it is not the report (an older command
    /// line without `app-state` prints its usage error instead).
    public static func decode(_ output: String) -> AppState? {
        // Only the JSON object: a warning printed before it must not spoil it.
        guard let start = output.firstIndex(of: "{"), let end = output.lastIndex(of: "}") else {
            return nil
        }
        let data = Data(output[start...end].utf8)
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        return try? decoder.decode(AppState.self, from: data)
    }

    public var isConfigured: Bool { configured == true }
    public var watchedCount: Int { (targets ?? []).filter { $0.watch != nil }.count }
    public var openQuestions: Int { waiting?.openQuestions ?? 0 }
    public var isPaused: Bool { pause?.paused == true }
}
