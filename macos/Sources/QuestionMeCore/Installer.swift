import Foundation

/// Facts the build writes into the app's Info.plist.
public struct BundleFacts: Sendable, Equatable {
    /// The app's own version (`CFBundleShortVersionString`).
    public var appVersion: String
    /// The QuestionMe version this app installs and needs at least (`QMEngineVersion`).
    public var engineVersion: Version
    /// What to install: a release tag, or a commit for test builds (`QMInstallRef`).
    public var installRef: String
    /// The app's Resources folder, which holds install.sh.
    public var resources: URL

    public init(appVersion: String, engineVersion: Version, installRef: String, resources: URL) {
        self.appVersion = appVersion
        self.engineVersion = engineVersion
        self.installRef = installRef
        self.resources = resources
    }

    /// Reads them from `bundle`; nil when the app was not built by build-app.sh.
    public static func from(_ bundle: Bundle) -> BundleFacts? {
        let info = bundle.infoDictionary ?? [:]
        guard
            let app = info["CFBundleShortVersionString"] as? String,
            let engineText = info["QMEngineVersion"] as? String,
            let engine = Version(engineText),
            let ref = info["QMInstallRef"] as? String, !ref.isEmpty,
            let resources = bundle.resourceURL
        else { return nil }
        return BundleFacts(appVersion: app, engineVersion: engine, installRef: ref, resources: resources)
    }

    public var installScript: URL { resources.appendingPathComponent("install.sh") }
}

/// A step of install.sh, as the install screen names it.
public enum InstallStep: Equatable, Sendable {
    case usingUV, installingUV, installing, addOns, installed, failed
}

/// Whether QuestionMe (the command line) must be installed or updated first.
public enum InstallNeed: Equatable, Sendable {
    case none
    case missing
    case older(String)
    /// It is there but cannot give the app its report (a version from before the app).
    case unreadable
    /// It is newer than this app understands: the app must be updated, never QuestionMe
    /// moved back.
    case newerThanApp(String)
}

public enum Installer {
    /// What the app must do before it can show anything.
    public static func need(commandFound: Bool, state: AppState?, required: Version) -> InstallNeed {
        guard commandFound else { return .missing }
        guard let state else { return .unreadable }
        if state.schema < AppState.supportedSchema { return .unreadable }
        if state.schema > AppState.supportedSchema { return .newerThanApp(state.version ?? "?") }
        guard let text = state.version, let found = Version(text) else { return .unreadable }
        // A newer QuestionMe (updated in Terminal) is kept: the app never moves it back.
        return found < required ? .older(text) : .none
    }

    /// The version in `questionme --version` ("questionme 0.3.0 (installed from 0.3.0)").
    public static func version(fromBanner output: String) -> Version? {
        for line in output.split(separator: "\n") {
            let words = line.split(separator: " ")
            if words.count >= 2, words[0] == "questionme", let found = Version(String(words[1])) {
                return found
            }
        }
        return nil
    }

    /// The environment install.sh runs with: install only (the app does setup itself) and
    /// this app's own version, unless QUESTIONME_SOURCE or QUESTIONME_VERSION is set (tests).
    public static func environment(for facts: BundleFacts, base: [String: String]) -> [String: String] {
        var extra: [String: String] = ["QUESTIONME_NO_SETUP": "1"]
        if (base["QUESTIONME_SOURCE"] ?? "").isEmpty && (base["QUESTIONME_VERSION"] ?? "").isEmpty {
            extra["QUESTIONME_VERSION"] = facts.installRef
        }
        return extra
    }

    /// Runs the bundled install.sh, the same script as the one-line install in Terminal: it
    /// installs uv if needed, then QuestionMe, keeping add-ons installed from a folder.
    public static func install(
        _ facts: BundleFacts, runner: Runner, onLine: (@Sendable (String) -> Void)? = nil
    ) async -> CommandResult {
        await runner.run(
            URL(fileURLWithPath: "/bin/sh"),
            [facts.installScript.path],
            extraEnvironment: environment(for: facts, base: runner.environment),
            onLine: onLine
        )
    }

    /// What the install is doing, from the lines install.sh printed so far (its own lines
    /// start `questionme-install:`; uv's are left out): the app says it in its language
    /// instead of showing install.sh's English. Nil before its first step.
    public static func step(in lines: [String]) -> InstallStep? {
        for line in lines.reversed() {
            guard line.hasPrefix("questionme-install: ") else { continue }
            let what = line.dropFirst("questionme-install: ".count)
            if what.hasPrefix("error") { return .failed }
            if what.hasPrefix("installed:") { return .installed }
            if what.contains("add back") || what.hasPrefix("adding back") { return .addOns }
            if what.hasPrefix("installing uv") { return .installingUV }
            if what.hasPrefix("using uv") { return .usingUV }
            if what.hasPrefix("installing") || what.contains("from main") { return .installing }
            // Setup and PATH notes come after the install itself: look further back.
        }
        return nil
    }

    /// uv, for removing QuestionMe: on PATH or where its installer puts it.
    public static func findUV(in env: HostEnvironment) -> URL? {
        var candidates = (env.variables["PATH"] ?? "").split(separator: ":").map {
            URL(fileURLWithPath: String($0)).appendingPathComponent("uv")
        }
        candidates.append(env.home.appendingPathComponent(".local/bin/uv"))
        candidates.append(env.home.appendingPathComponent(".cargo/bin/uv"))
        return candidates.first { FileManager.default.isExecutableFile(atPath: $0.path) }
    }
}
