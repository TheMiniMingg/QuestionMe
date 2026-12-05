import AppKit
import QuestionMeCore

// A program the app runs may exit before reading what the app writes to it (a key on
// standard input). Without this, that would end the app instead of failing one write.
signal(SIGPIPE, SIG_IGN)

let arguments = CommandLine.arguments
if arguments.contains("--self-test") {
    // CI: install QuestionMe the way the app does, set it up with the mock model and run
    // every command the app uses, without a window (docs/mac-app.md, "Building it yourself").
    exit(SelfTest.run())
} else if let index = arguments.firstIndex(of: "--snapshots"), index + 1 < arguments.count {
    // CI: pictures of each screen in both languages, from sample data.
    let folder = URL(fileURLWithPath: arguments[index + 1])
    let app = NSApplication.shared
    app.setActivationPolicy(.accessory)
    Task { @MainActor in
        let ok = await Snapshots.run(to: folder)
        exit(ok ? 0 : 1)
    }
    app.run()
} else {
    QuestionMeApp.main()
}
