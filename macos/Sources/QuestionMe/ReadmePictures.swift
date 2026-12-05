import AppKit
import QuestionMeCore
import SwiftUI

/// `QuestionMe --readme-pictures <pages.json> <folder>`: the pictures of the window in the
/// README and docs/mac-app.md, taken from the real window (its toolbar with the back and
/// forward arrows, the sidebar) at the size it opens at, in English and Chinese:
/// `window-questions`, `window-watching` and `window-settings` (`-zh` for Chinese).
///
/// Questions shows a sample page: `macos/scripts/sample_page.py` serves one per language
/// (the bundled examples' questions, as the README words them) and `pages.json` gives their
/// login links and the question to open, `{"en": {"url": ..., "question": ...}, "zh-CN": ...}`.
/// The rest is the sample Mac `--snapshots` draws. Fails when a page is missing or a window
/// has a part out of reach (the same check as `--window-pictures`).
@MainActor
enum ReadmePictures {
    struct Page: Decodable {
        let url: String
        let question: String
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
                let model = AppModel(facts: facts, demo: Snapshots.state(.running), lang: lang, catalog: live.catalog)
                model.thresholds = live.thresholds
                model.section = section
                var settle: UInt64 = 1_500_000_000
                if section == .questions {
                    guard let page = pages[lang.rawValue], let url = URL(string: page.url) else {
                        print("readme pictures: no sample page for \(lang.rawValue)")
                        ok = false
                        continue
                    }
                    model.page.use(url, showing: "/?q=\(page.question)")
                    settle = 6_000_000_000  // the login, then the question's page
                }
                let found = await WindowPictures.draw(
                    model, size: size, dark: false, name: name, to: folder, settle: settle
                )
                print("readme pictures: \(name): " + (found.isEmpty ? "ok" : "PROBLEMS"))
                for problem in found { print("  - \(problem)") }
                ok = ok && found.isEmpty
            }
        }
        return ok
    }
}
