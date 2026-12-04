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
    // --full
    public var stepModels: [StepModel]?
    public var providers: [Provider]?
    public var scheduler: Scheduler?
    public var claude: Claude?
    public var exams: Exams?
    public var mingstreet: Mingstreet?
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
    public var openQuestions: Int { waiting?.openQuestions ?? 0 }
    public var isPaused: Bool { pause?.paused == true }
}
