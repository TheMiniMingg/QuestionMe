import AppKit
import QuestionMeCore
import SwiftUI

/// `QuestionMe --window-pictures <folder>`: the real window (its toolbar, the sidebar, the
/// part beside it) at the smallest, the usual and a wide size, light and dark, for each of
/// Questions, Watching and Settings; and a check of each that fails CI when something is
/// out of reach:
/// - every scrolling part, scrolled to its top, shows its first line below the toolbar,
///   fits the window's width, and is no wider than itself (nothing pushed off the edge);
/// - the light and the Settings index sit below the toolbar, inside the window;
/// - the toolbar has no button that folds the sidebar away.
///
/// `--snapshots` draws the parts flat (a picture of a window leaves out its toolbar and its
/// materials); this draws the window as it is, so a layout only the real window has is seen.
@MainActor
enum WindowPictures {
    static let sizes: [CGSize] = [
        CGSize(width: 900, height: 600),  // the smallest the window gets
        CGSize(width: 1180, height: 820),  // the size it opens at
        CGSize(width: 1680, height: 1000),  // a wide screen
    ]

    static func run(to folder: URL) async -> Bool {
        try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        NSApp.activate(ignoringOtherApps: true)
        LayoutProbe.on = true
        let facts = BundleFacts.from(.main) ?? Snapshots.sampleFacts
        let live = await Snapshots.LiveCatalog.read(lang: .en)
        var problems: [String] = []
        L10n.lang = .en
        for dark in [false, true] {
            for size in sizes {
                for section in AppModel.Section.allCases {
                    let name = "real-\(section.rawValue)-\(Int(size.width))x\(Int(size.height))\(dark ? "-dark" : "")"
                    let model = AppModel(facts: facts, demo: Snapshots.state(.running), lang: .en, catalog: live.catalog)
                    model.thresholds = live.thresholds
                    model.section = section
                    let found = await draw(model, size: size, dark: dark, name: name, to: folder)
                    print("window pictures: \(name): " + (found.isEmpty ? "ok" : "PROBLEMS"))
                    for problem in found { print("  - \(problem)") }
                    problems += found.map { "\(name): \($0)" }
                }
            }
        }
        print("window pictures: \(problems.isEmpty ? "every window is in reach" : "\(problems.count) problem(s)")")
        return problems.isEmpty
    }

    /// One window, as the app makes it, drawn to `<name>.png`; returns what is wrong in it.
    /// `keepSize`: the window keeps `size` even on a smaller screen (CI's is 1024x768), as
    /// a picture at the size the app opens at needs. `ready`, after `settle`: waits for
    /// what the picture must show (a loaded page) and says whether it came.
    static func draw(
        _ model: AppModel, size: CGSize, dark: Bool, name: String, to folder: URL,
        settle: UInt64 = 1_500_000_000, keepSize: Bool = false,
        ready: ((NSWindow) async -> String?)? = nil
    ) async -> [String] {
        LayoutProbe.frames = [:]
        let window = PictureWindow(
            contentRect: NSRect(origin: .zero, size: size),
            styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView],
            backing: .buffered, defer: false
        )
        window.keepSize = keepSize
        window.isReleasedWhenClosed = false
        window.appearance = NSAppearance(named: dark ? .darkAqua : .aqua)
        window.toolbarStyle = .unified
        let host = NSHostingView(rootView: AnyView(
            MainView().environmentObject(model).frame(minWidth: 900, minHeight: 600)
        ))
        if #available(macOS 14.0, *) {
            // The toolbar and title, as in the app's own window.
            host.sceneBridgingOptions = .all
        }
        window.contentView = host
        window.setContentSize(size)
        if keepSize, let screen = NSScreen.main?.visibleFrame {
            // From the screen's top left: what does not fit runs off its right and bottom.
            window.setFrameTopLeftPoint(NSPoint(x: screen.minX, y: screen.maxY))
        } else {
            window.center()
        }
        window.makeKeyAndOrderFront(nil)
        defer { window.orderOut(nil) }
        try? await Task.sleep(nanoseconds: settle)
        var problems: [String] = []
        if let ready, let missing = await ready(window) { problems.append(missing) }
        host.layoutSubtreeIfNeeded()
        problems += check(window, host: host)
        capture(window, to: folder.appendingPathComponent(name + ".png"))
        return problems
    }

    static func check(_ window: NSWindow, host: NSView) -> [String] {
        var problems: [String] = []
        let width = window.contentView?.bounds.width ?? window.frame.width
        let height = window.contentView?.bounds.height ?? window.frame.height
        // In the window's coordinates (from its bottom left): the part no bar covers.
        let open = window.contentLayoutRect
        if let items = window.toolbar?.items,
           items.contains(where: { $0.itemIdentifier == .toggleSidebar })
        {
            problems.append("the toolbar has a button that folds the sidebar away")
        }
        for scroll in views(in: host).compactMap({ $0 as? NSScrollView }) {
            guard let document = scroll.documentView, !scroll.isHiddenOrHasHiddenAncestor,
                  scroll.bounds.height > 60, scroll.bounds.width > 60
            else { continue }
            let label = "\(type(of: document)) in a \(Int(scroll.bounds.width))x\(Int(scroll.bounds.height)) scroll"
            // Scrolled as far up as it goes.
            let clip = scroll.contentView
            let top = document.isFlipped ? -scroll.contentInsets.top
                : max(0, document.bounds.height - clip.bounds.height) + scroll.contentInsets.top
            clip.scroll(to: NSPoint(x: clip.bounds.origin.x, y: top))
            scroll.reflectScrolledClipView(clip)
            let firstLine = document.convert(NSPoint(x: 0, y: document.isFlipped ? 0 : document.bounds.maxY), to: nil).y
            if firstLine > open.maxY + 1 {
                problems.append("\(label): its first line stays \(Int(firstLine - open.maxY)) pt under the toolbar")
            }
            let frame = scroll.convert(scroll.bounds, to: nil)
            if frame.minX < -1 || frame.maxX > width + 1 {
                problems.append("\(label): it runs past the window's side (x \(Int(frame.minX))…\(Int(frame.maxX)) of \(Int(width)))")
            }
            if !scroll.hasHorizontalScroller, document.frame.width > clip.bounds.width + 1 {
                problems.append("\(label): \(Int(document.frame.width - clip.bounds.width)) pt of it are cut off on the right")
            }
        }
        // SwiftUI's own coordinates: from the window's top left.
        let barHeight = height - open.height
        for (probe, frame) in LayoutProbe.frames.sorted(by: { $0.key < $1.key }) {
            if frame.minY < barHeight - 1 {
                problems.append("\(probe): \(Int(barHeight - frame.minY)) pt of it are under the toolbar")
            }
            if frame.minX < -1 || frame.maxX > width + 1 {
                problems.append("\(probe): it runs past the window's side (x \(Int(frame.minX))…\(Int(frame.maxX)) of \(Int(width)))")
            }
        }
        if LayoutProbe.frames["status-card"] == nil {
            problems.append("the light (status card) is not shown")
        }
        return problems
    }

    static func views(in view: NSView) -> [NSView] {
        [view] + view.subviews.flatMap { views(in: $0) }
    }

    /// The window as the screen shows it (its toolbar's glass too) when the Mac lets this
    /// app take a picture of its own window; else the window drawn by itself.
    static func capture(_ window: NSWindow, to file: URL) {
        try? FileManager.default.removeItem(at: file)
        let shot = Process()
        shot.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture")
        shot.arguments = ["-x", "-o", "-l", String(window.windowNumber), file.path]
        do {
            try shot.run()
            shot.waitUntilExit()
        } catch {}
        let size = (try? FileManager.default.attributesOfItem(atPath: file.path)[.size] as? Int) ?? 0
        if shot.terminationStatus == 0, size > 20_000 {
            print("window pictures: \(file.lastPathComponent) (screen)")
            return
        }
        guard let frame = window.contentView?.superview ?? window.contentView,
              let rep = frame.bitmapImageRepForCachingDisplay(in: frame.bounds)
        else { return }
        frame.cacheDisplay(in: frame.bounds, to: rep)
        try? rep.representation(using: .png, properties: [:])?.write(to: file)
        print("window pictures: \(file.lastPathComponent) (drawn; screencapture said \(shot.terminationStatus))")
    }
}

/// A window for a picture: with `keepSize`, macOS does not shrink it to fit the screen.
final class PictureWindow: NSWindow {
    var keepSize = false

    override func constrainFrameRect(_ frameRect: NSRect, to screen: NSScreen?) -> NSRect {
        keepSize ? frameRect : super.constrainFrameRect(frameRect, to: screen)
    }
}

/// Where a few parts of the window end up, for `--window-pictures` to check. Records only
/// while that runs.
@MainActor
enum LayoutProbe {
    static var on = false
    static var frames: [String: CGRect] = [:]
}

extension View {
    /// Records this view's frame (from the window's top left) as `name` for
    /// `--window-pictures`.
    func layoutProbe(_ name: String) -> some View {
        background(
            GeometryReader { proxy in
                let frame = proxy.frame(in: .global)
                Color.clear
                    .onAppear { if LayoutProbe.on { LayoutProbe.frames[name] = frame } }
                    .onChange(of: frame) { new in if LayoutProbe.on { LayoutProbe.frames[name] = new } }
            }
        )
    }
}
