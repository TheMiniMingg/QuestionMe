import Foundation

/// What a finished command printed (standard output and error together) and its exit status.
public struct CommandResult: Sendable, Equatable {
    public var status: Int32
    public var output: String

    public init(status: Int32, output: String) {
        self.status = status
        self.output = output
    }

    public var succeeded: Bool { status == 0 }

    /// The last few lines, for an error message.
    public func tail(_ lines: Int = 12) -> String {
        output.split(separator: "\n", omittingEmptySubsequences: false)
            .suffix(lines).joined(separator: "\n")
            .trimmingCharacters(in: .whitespacesAndNewlines)
    }
}

/// Runs programs with the environment the app worked out (`HostEnvironment`).
public final class Runner: @unchecked Sendable {
    public let environment: [String: String]

    public init(environment: [String: String]) {
        self.environment = environment
    }

    /// Runs `executable` and waits for it. `input` is written to its standard input, then
    /// closed (a key for `--key-stdin`; it never goes into the arguments). `onLine` gets
    /// each line as it is printed, for progress.
    public func run(
        _ executable: URL,
        _ arguments: [String],
        input: String? = nil,
        extraEnvironment: [String: String] = [:],
        onLine: (@Sendable (String) -> Void)? = nil
    ) async -> CommandResult {
        let env = environment.merging(extraEnvironment) { _, new in new }
        return await withCheckedContinuation { continuation in
            DispatchQueue.global(qos: .userInitiated).async {
                continuation.resume(
                    returning: Runner.runBlocking(
                        executable, arguments, input: input, environment: env, onLine: onLine
                    )
                )
            }
        }
    }

    static func runBlocking(
        _ executable: URL,
        _ arguments: [String],
        input: String?,
        environment: [String: String],
        onLine: (@Sendable (String) -> Void)?
    ) -> CommandResult {
        let process = Process()
        process.executableURL = executable
        process.arguments = arguments
        process.environment = environment
        let output = Pipe()
        process.standardOutput = output
        process.standardError = output
        let stdin = Pipe()
        process.standardInput = input == nil ? FileHandle.nullDevice : stdin
        do {
            try process.run()
        } catch {
            return CommandResult(status: -1, output: "\(executable.path): \(error.localizedDescription)")
        }
        if let input {
            // The app ignores SIGPIPE (main.swift), so a program that exits without reading
            // makes this throw instead of ending the app.
            try? stdin.fileHandleForWriting.write(contentsOf: Data((input + "\n").utf8))
            try? stdin.fileHandleForWriting.close()
        }
        var collected = Data()
        var pending = Data()
        let reader = output.fileHandleForReading
        while true {
            let chunk = reader.availableData
            if chunk.isEmpty { break }
            collected.append(chunk)
            guard let onLine else { continue }
            pending.append(chunk)
            // Whole lines only: a newline byte never sits inside a UTF-8 character.
            while let newline = pending.firstIndex(of: 0x0A) {
                let line = pending[pending.startIndex..<newline]
                onLine(String(decoding: line, as: UTF8.self))
                pending.removeSubrange(pending.startIndex...newline)
            }
        }
        if let onLine, !pending.isEmpty {
            onLine(String(decoding: pending, as: UTF8.self))
        }
        process.waitUntilExit()
        return CommandResult(
            status: process.terminationStatus, output: String(decoding: collected, as: UTF8.self)
        )
    }

    /// Starts `executable` and returns at once; its output goes to `logFile` (appended).
    /// It keeps running if the app quits (exams take a while).
    public func launchDetached(_ executable: URL, _ arguments: [String], logFile: URL) throws {
        let fm = FileManager.default
        try fm.createDirectory(
            at: logFile.deletingLastPathComponent(), withIntermediateDirectories: true,
            attributes: [.posixPermissions: 0o700]
        )
        if !fm.fileExists(atPath: logFile.path) {
            fm.createFile(atPath: logFile.path, contents: nil, attributes: [.posixPermissions: 0o600])
        }
        let log = try FileHandle(forWritingTo: logFile)
        try log.seekToEnd()
        let process = Process()
        process.executableURL = executable
        process.arguments = arguments
        process.environment = environment
        process.standardInput = FileHandle.nullDevice
        process.standardOutput = log
        process.standardError = log
        try process.run()
        try? log.close()  // the child has its own copy
    }
}
