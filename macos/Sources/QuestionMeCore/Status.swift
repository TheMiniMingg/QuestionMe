import Foundation

/// The light at the top of the sidebar and in the menu bar: is QuestionMe running, and if
/// not, why. Worked out from the short report, so every window agrees.
public struct RunStatus: Equatable, Sendable {
    public enum Light: Equatable, Sendable { case green, yellow, red, gray }

    public enum Kind: Equatable, Sendable {
        /// No report yet.
        case unknown
        /// Background work is off: nothing runs unless you start it.
        case off
        /// The scheduler is installed but has not woken up for a while.
        case stopped(lastTick: Date?)
        /// Just installed: its first check is a few minutes away.
        case starting
        case paused(until: Date?)
        /// The monthly spend limit is reached, so nothing more runs this month.
        case capped
        /// Scheduled runs or reviews failed in the last day.
        case attention(failures: Int)
        /// Reviews at work now (their targets' names).
        case reviewing([String])
        case exams
        /// All well; the next check.
        case running(next: Date?)
    }

    public var kind: Kind

    public init(kind: Kind) { self.kind = kind }

    public var light: Light {
        switch kind {
        case .unknown: return .gray
        case .off, .stopped, .capped, .attention: return .red
        case .starting, .paused: return .yellow
        case .reviewing, .exams, .running: return .green
        }
    }

    /// Something is at work right now (a spinner beside the light).
    public var isBusy: Bool {
        switch kind {
        case .reviewing, .exams: return true
        default: return false
        }
    }

    public static func from(_ state: AppState?, examsRunning: Bool, now: Date = Date()) -> RunStatus {
        guard let state, let background = state.background else { return RunStatus(kind: .unknown) }
        let running = state.activity?.reviewsRunning ?? []
        if !running.isEmpty { return RunStatus(kind: .reviewing(running.map(\.target))) }
        if examsRunning { return RunStatus(kind: .exams) }
        if !background.installed { return RunStatus(kind: .off) }
        if state.isPaused { return RunStatus(kind: .paused(until: state.pause?.until.flatMap(parseDate))) }
        if let spend = state.spend, let cap = spend.limits.monthly.flatMap({ Decimal(string: $0) }),
           let spent = Decimal(string: spend.monthUsd), cap > 0, spent >= cap
        {
            return RunStatus(kind: .capped)
        }
        let lastTick = background.lastTick.flatMap(parseDate)
        if lastTick == nil {
            // Turned on a while ago and never checked anything: it is not starting, it is stuck.
            if let on = background.installedAt.flatMap(parseDate), now.timeIntervalSince(on) > 20 * 60 {
                return RunStatus(kind: .stopped(lastTick: nil))
            }
            return RunStatus(kind: .starting)
        }
        if background.late { return RunStatus(kind: .stopped(lastTick: lastTick)) }
        let failures = (state.activity?.failedRuns ?? 0) + (state.activity?.failedReviews ?? 0)
        if failures > 0 { return RunStatus(kind: .attention(failures: failures)) }
        return RunStatus(kind: .running(next: background.next.flatMap(parseDate)))
    }

    /// An ISO 8601 time as the report writes it (with or without fractions of a second).
    public static func parseDate(_ text: String) -> Date? {
        let f = ISO8601DateFormatter()
        f.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        if let d = f.date(from: text) { return d }
        f.formatOptions = [.withInternetDateTime]
        return f.date(from: text)
    }
}
