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
    setvbuf(stdout, nil, _IOLBF, 0)  // each line shows even if a drawing crashes
    let folder = URL(fileURLWithPath: arguments[index + 1])
    let app = NSApplication.shared
    app.setActivationPolicy(.accessory)
    Task { @MainActor in
        let ok = await Snapshots.run(to: folder)
        exit(ok ? 0 : 1)
    }
    app.run()
} else if let index = arguments.firstIndex(of: "--window-pictures"), index + 1 < arguments.count {
    // CI: the real window at several sizes, checked for parts out of reach (WindowPictures).
    setvbuf(stdout, nil, _IOLBF, 0)
    let folder = URL(fileURLWithPath: arguments[index + 1])
    let app = NSApplication.shared
    app.setActivationPolicy(.regular)  // a real window, in front, as you see it
    Task { @MainActor in
        let ok = await WindowPictures.run(to: folder)
        exit(ok ? 0 : 1)
    }
    app.run()
} else if let index = arguments.firstIndex(of: "--readme-pictures"), index + 2 < arguments.count {
    // CI: the README's pictures of the window, with a sample questions page (ReadmePictures).
    setvbuf(stdout, nil, _IOLBF, 0)
    let pages = URL(fileURLWithPath: arguments[index + 1])
    let folder = URL(fileURLWithPath: arguments[index + 2])
    let app = NSApplication.shared
    app.setActivationPolicy(.regular)
    Task { @MainActor in
        let ok = await ReadmePictures.run(pages: pages, to: folder)
        exit(ok ? 0 : 1)
    }
    app.run()
} else if let index = arguments.firstIndex(of: "--snapshot-part"), index + 2 < arguments.count {
    // CI: one part of the Settings page, by its own process (see Snapshots.part).
    setvbuf(stdout, nil, _IOLBF, 0)
    let name = arguments[index + 1]
    let folder = URL(fileURLWithPath: arguments[index + 2])
    let app = NSApplication.shared
    app.setActivationPolicy(.accessory)
    Task { @MainActor in
        let ok = await Snapshots.part(name, to: folder)
        exit(ok ? 0 : 1)
    }
    app.run()
} else {
    QuestionMeApp.main()
}
