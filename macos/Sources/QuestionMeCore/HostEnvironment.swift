import Foundation

/// Where things are, and the environment the command line runs with.
///
/// An app opened from the Finder or the Dock starts with a bare PATH, so programs such as
/// `claude` or `brew` that Terminal finds would be missing. The app asks the login shell
/// for its PATH once, and adds the usual folders.
public struct HostEnvironment: Sendable {
    public var home: URL
    public var variables: [String: String]

    public init(home: URL, variables: [String: String]) {
        self.home = home
        self.variables = variables
    }

    /// The environment for this Mac: this app's own, plus the login shell's PATH.
    public static func current(loginShellPath: String? = HostEnvironment.loginShellPath()) -> HostEnvironment {
        let base = ProcessInfo.processInfo.environment
        let home = URL(fileURLWithPath: base["HOME"] ?? NSHomeDirectory(), isDirectory: true)
        return HostEnvironment(home: home, variables: makeVariables(base: base, home: home, loginShellPath: loginShellPath))
    }

    static func makeVariables(base: [String: String], home: URL, loginShellPath: String?) -> [String: String] {
        var env = base
        var path: [String] = []
        func add(_ entries: [String]) {
            for entry in entries where !entry.isEmpty && !path.contains(entry) { path.append(entry) }
        }
        if let xdg = base["XDG_BIN_HOME"] { add([xdg]) }
        add([home.appendingPathComponent(".local/bin").path])
        add((loginShellPath ?? "").split(separator: ":").map(String.init))
        add((base["PATH"] ?? "").split(separator: ":").map(String.init))
        add(["/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"])
        env["PATH"] = path.joined(separator: ":")
        // Plain text for the app to show: no colours, no pager, UTF-8 whatever the locale.
        env["NO_COLOR"] = "1"
        env["TERM"] = "dumb"
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUNBUFFERED"] = "1"
        env.removeValue(forKey: "FORCE_COLOR")
        return env
    }

    /// The PATH a login shell sets up, or nil when it cannot be read within `timeout`.
    public static func loginShellPath(timeout: TimeInterval = 4) -> String? {
        let shell = ProcessInfo.processInfo.environment["SHELL"].flatMap { $0.isEmpty ? nil : $0 } ?? "/bin/zsh"
        let process = Process()
        process.executableURL = URL(fileURLWithPath: shell)
        // Login and interactive, as Terminal starts it: tools such as nvm (where `claude`
        // often lives) set PATH in ~/.zshrc, which a login shell alone does not read.
        // Markers around the value, because profile scripts may print their own lines.
        process.arguments = ["-i", "-l", "-c", "printf '__QM_PATH__%s__QM_END__' \"$PATH\""]
        let pipe = Pipe()
        process.standardOutput = pipe
        process.standardError = FileHandle.nullDevice
        process.standardInput = FileHandle.nullDevice
        do { try process.run() } catch { return nil }
        let deadline = Date().addingTimeInterval(timeout)
        while process.isRunning && Date() < deadline { Thread.sleep(forTimeInterval: 0.05) }
        if process.isRunning {
            process.terminate()
            return nil
        }
        let text = String(decoding: pipe.fileHandleForReading.readDataToEndOfFile(), as: UTF8.self)
        return HostEnvironment.between(text, "__QM_PATH__", "__QM_END__")
    }

    static func between(_ text: String, _ start: String, _ end: String) -> String? {
        guard let a = text.range(of: start), let b = text.range(of: end, range: a.upperBound..<text.endIndex) else {
            return nil
        }
        return String(text[a.upperBound..<b.lowerBound])
    }

    // MARK: - Where QuestionMe is

    /// Where uv puts the `questionme` command (`uv tool dir --bin`): `$XDG_BIN_HOME`, else
    /// `~/.local/bin`. The app installs with uv's defaults, so it looks there first, then
    /// on PATH (a copy installed with pip or Homebrew), so it never installs a second one.
    public var commandCandidates: [URL] {
        var out: [URL] = []
        if let xdg = variables["XDG_BIN_HOME"], !xdg.isEmpty {
            out.append(URL(fileURLWithPath: xdg).appendingPathComponent("questionme"))
        }
        out.append(home.appendingPathComponent(".local/bin/questionme"))
        for dir in (variables["PATH"] ?? "").split(separator: ":") where dir.hasPrefix("/") {
            let candidate = URL(fileURLWithPath: String(dir)).appendingPathComponent("questionme")
            if !out.contains(candidate) { out.append(candidate) }
        }
        return out
    }

    public func findCommand() -> URL? {
        commandCandidates.first { FileManager.default.isExecutableFile(atPath: $0.path) }
    }
}
