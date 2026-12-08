import AppKit
import QuestionMeCore
import SwiftUI
import WebKit

/// `QuestionMe --readme-pictures <pages.json> <folder>`: the pictures of the window in the
/// README and docs/mac-app.md, taken from the real window (its toolbar with the back and
/// forward arrows, the sidebar) at the size it opens at, in English and Chinese:
/// `window-questions`, `window-watching`, `window-settings`, `window-help` and
/// `window-source-check` (`-zh` for Chinese).
///
/// Questions shows a sample page: `macos/scripts/sample_page.py` serves one per language
/// (the bundled examples' questions, as the README words them) and `pages.json` gives their
/// login links and the questions to open, `{"en": {"url": ..., "question": ..., "source":
/// ...}, "zh-CN": ...}`: `question` for `window-questions`, `source` (the source check's
/// question, listed first) for `window-source-check`.
/// The rest is the sample Mac `--snapshots` draws. Fails when a page is missing or a window
/// has a part out of reach (the same check as `--window-pictures`).
@MainActor
enum ReadmePictures {
    struct Page: Decodable {
        let url: String
        let question: String
        let source: String?
        /// How many open questions the page lists: the sidebar's count shows the same.
        let open: Int?
    }

    static let size = CGSize(width: 1180, height: 820)

    static func run(pages file: URL, to folder: URL) async -> Bool {
        guard let data = try? Data(contentsOf: file),
              let pages = try? JSONDecoder().decode([String: Page].self, from: data)
        else {
            print("readme pictures: cannot read \(file.path)")
            return false
        }
        try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        NSApp.activate(ignoringOtherApps: true)
        LayoutProbe.on = true
        // The page's view asks the app's own model for its version: made now, since making
        // it sets the language to the Mac's.
        _ = AppModel.shared
        let facts = BundleFacts.from(.main) ?? Snapshots.sampleFacts
        var ok = true
        for lang in Lang.allCases {
            L10n.lang = lang
            let live = await Snapshots.LiveCatalog.read(lang: lang)
            for section in AppModel.Section.allCases {
                let name = "window-\(section.rawValue)" + (lang == .en ? "" : "-zh")
                let shown = section == .questions ? pages[lang.rawValue]?.open : nil
                let model = AppModel(
                    facts: facts, demo: Snapshots.state(.running, openQuestions: shown ?? 3),
                    lang: lang, catalog: live.catalog
                )
                model.thresholds = live.thresholds
                model.section = section
                var ready: ((NSWindow) async -> String?)?
                if section == .questions {
                    guard let page = pages[lang.rawValue], let url = URL(string: page.url) else {
                        print("readme pictures: no sample page for \(lang.rawValue)")
                        ok = false
                        continue
                    }
                    model.page.use(url, showing: "/?q=\(page.question)")
                    ready = { window in await loaded(in: window, question: page.question) }
                }
                let found = await WindowPictures.draw(
                    model, size: size, dark: false, name: name, to: folder,
                    keepSize: true, ready: ready
                )
                print("readme pictures: \(name): " + (found.isEmpty ? "ok" : "PROBLEMS"))
                for problem in found { print("  - \(problem)") }
                ok = ok && found.isEmpty
            }
            // The source check's question, picked: what a read that failed looks like.
            if let page = pages[lang.rawValue], let source = page.source, let url = URL(string: page.url) {
                let name = "window-source-check" + (lang == .en ? "" : "-zh")
                let model = AppModel(
                    facts: facts, demo: Snapshots.state(.running, openQuestions: page.open ?? 3),
                    lang: lang, catalog: live.catalog
                )
                model.thresholds = live.thresholds
                model.section = .questions
                model.page.use(url, showing: "/?q=\(source)")
                let found = await WindowPictures.draw(
                    model, size: size, dark: false, name: name, to: folder,
                    keepSize: true, ready: { window in await loaded(in: window, question: source) }
                )
                print("readme pictures: \(name): " + (found.isEmpty ? "ok" : "PROBLEMS"))
                for problem in found { print("  - \(problem)") }
                ok = ok && found.isEmpty
            }
        }
        return ok
    }

    /// Waits (up to a minute) until the window's page shows `question`: logged in, at
    /// `/?q=<question>`, done loading and painted. Nil when it does; else what it saw.
    static func loaded(in window: NSWindow, question: String) async -> String? {
        var web: WKWebView?
        for _ in 0..<120 {
            web = window.contentView.flatMap {
                WindowPictures.views(in: $0).lazy.compactMap { $0 as? WKWebView }.first
            }
            if let web, !web.isLoading, let url = web.url,
               URLComponents(url: url, resolvingAgainstBaseURL: false)?
                   .queryItems?.contains(where: { $0.name == "q" && $0.value == question }) == true
            {
                let title = (try? await web.evaluateJavaScript("document.title")) as? String
                print("readme pictures: page \(url.path)?q=\(question) loaded (\(title ?? "no title"))")
                try? await Task.sleep(nanoseconds: 1_500_000_000)  // painted
                return nil
            }
            try? await Task.sleep(nanoseconds: 500_000_000)
        }
        guard let web else { return "no page in the window" }
        return "the question's page did not load: at \(web.url?.absoluteString ?? "nothing"), "
            + "loading \(web.isLoading), \(Int(web.estimatedProgress * 100))%"
    }
}
