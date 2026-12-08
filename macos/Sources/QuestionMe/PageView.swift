import AppKit
import QuestionMeCore
import SwiftUI
import WebKit

/// Runs `questionme web --no-open` for the app's window: the same local page as
/// `questionme open`, on this Mac only, behind a one-time login link.
@MainActor
final class PageServer: ObservableObject {
    @Published private(set) var url: URL?
    @Published private(set) var problem: String?
    /// Bumped to reload the page (after a language or look change, for example).
    @Published var reloadToken = 0
    /// Bumped when what the page shows changed (new questions, an answer given in Claude):
    /// it reloads unless you are typing in it.
    @Published var freshToken = 0
    /// A page of it to show (its path, such as `/reviews/r1`), asked for by back, forward
    /// or a link in the app; `serial` tells two asks for the same page apart.
    @Published private(set) var asked: (path: String, serial: Int)?
    private var process: Process?

    /// Shows one page of it (back and forward, a review's details from Watching).
    func show(_ path: String) {
        asked = (path, (asked?.serial ?? 0) + 1)
    }

    var isRunning: Bool { process?.isRunning == true }

    /// For `--readme-pictures`: a page already running elsewhere (a sample one), opened at
    /// its login link and then at `path`, as when the app starts its own.
    func use(_ link: URL, showing path: String?) {
        url = link
        problem = nil
        if let path { show(path) }
    }

    func start(command: URL, environment: [String: String]) {
        if isRunning { return }
        url = nil
        problem = nil
        let process = Process()
        process.executableURL = command
        process.arguments = CLI.webPage
        process.environment = environment
        let pipe = Pipe()
        process.standardOutput = pipe
        process.standardError = pipe
        process.standardInput = FileHandle.nullDevice
        process.terminationHandler = { ended in
            Task { @MainActor in AppModel.shared.page.ended(ended) }
        }
        do {
            try process.run()
        } catch {
            problem = error.localizedDescription
            return
        }
        self.process = process
        let reader = pipe.fileHandleForReading
        // Read everything it prints until it ends: a full pipe would stop the page.
        DispatchQueue.global(qos: .userInitiated).async {
            var seen = ""
            var found = false
            while true {
                let chunk = reader.availableData
                if chunk.isEmpty { break }
                guard !found else { continue }
                seen += String(decoding: chunk, as: UTF8.self)
                if let link = WebPageLink.find(in: seen) {
                    found = true
                    Task { @MainActor in AppModel.shared.page.url = link }
                } else if seen.count > 20_000 {
                    seen = String(seen.suffix(2_000))
                }
            }
            if !found {
                let text = seen
                Task { @MainActor in
                    AppModel.shared.page.problem = text.trimmingCharacters(in: .whitespacesAndNewlines)
                }
            }
        }
    }

    fileprivate func ended(_ ended: Process) {
        guard ended === process else { return }
        process = nil
        url = nil
    }

    func stop() {
        process?.terminate()
        process = nil
        url = nil
    }
}

/// The page, in a web view. Links that leave the page (GitHub, an editor link to a line of
/// code) open in their own app instead. The page knows it is in the app (its browser name
/// ends in `QuestionMeApp/<version>`): it leaves out its own settings, which live in the
/// app's Settings, and its buttons for the app (`questionme-app://`) open parts of the app.
struct PageWebView: NSViewRepresentable {
    let url: URL
    let reloadToken: Int
    var freshToken = 0
    /// A page back, forward or a link in the app asked for (`PageServer.show`).
    var asked: (path: String, serial: Int)?
    let onFailure: () -> Void

    func makeCoordinator() -> Coordinator { Coordinator(self) }

    func makeNSView(context: Context) -> WKWebView {
        let configuration = WKWebViewConfiguration()
        // The login cookie lives only as long as the window: nothing is kept on disk.
        configuration.websiteDataStore = .nonPersistent()
        configuration.applicationNameForUserAgent =
            "QuestionMeApp/" + (AppModel.shared.facts?.appVersion ?? "0")
        let view = WKWebView(frame: .zero, configuration: configuration)
        view.navigationDelegate = context.coordinator
        view.uiDelegate = context.coordinator
        // Back and forward are the window's arrows (and ⌘[ ⌘]), which know every place
        // you have been, in this page and outside it.
        view.allowsBackForwardNavigationGestures = false
        context.coordinator.loaded = url
        context.coordinator.token = reloadToken
        context.coordinator.fresh = freshToken
        context.coordinator.asked = asked?.serial ?? 0
        // A page asked for before the page was up (a review opened from Watching): shown
        // once the login has gone through.
        context.coordinator.pending = asked?.path
        view.load(URLRequest(url: url))
        return view
    }

    func updateNSView(_ view: WKWebView, context: Context) {
        let coordinator = context.coordinator
        coordinator.parent = self
        if coordinator.loaded != url {
            // The page started again (on a new port): log in, then back to where you were.
            coordinator.loaded = url
            coordinator.loggedIn = false
            if let asked, coordinator.asked != asked.serial {
                coordinator.pending = asked.path
            } else if let last = coordinator.lastPath, last != "/" {
                coordinator.pending = last
            }
            coordinator.asked = asked?.serial ?? 0
            view.load(URLRequest(url: url))
        } else if let asked, coordinator.asked != asked.serial {
            coordinator.asked = asked.serial
            // Loading it fetches it fresh: a reload asked at the same moment would only
            // reload the page being left, and could cancel this one.
            coordinator.token = reloadToken
            coordinator.fresh = freshToken
            if !coordinator.loggedIn {
                coordinator.pending = asked.path  // after the login, which is under way
            } else if let target = URL(string: asked.path, relativeTo: url)?.absoluteURL,
               WebPageLink.isOwnPage(target, page: url)
            {
                view.load(URLRequest(url: target))
            }
        } else if coordinator.token != reloadToken {
            coordinator.token = reloadToken
            coordinator.fresh = freshToken
            view.reload()
        } else if coordinator.fresh != freshToken {
            coordinator.fresh = freshToken
            // Never under your hands: an answer being typed stays until you send it (the
            // page then reloads by itself).
            view.evaluateJavaScript(Self.typing) { [weak view] result, _ in
                let typing = (result as? Bool) == true
                DispatchQueue.main.async {
                    MainActor.assumeIsolated {
                        if typing {
                            AppModel.shared.pageBusy()
                        } else {
                            view?.reload()
                        }
                    }
                }
            }
        }
    }

    /// True while a text box on the page has focus and text in it.
    static let typing = """
        (function () { var e = document.activeElement;
          return !!(e && (e.tagName === 'INPUT' || e.tagName === 'TEXTAREA') && e.value); })()
        """

    @MainActor
    final class Coordinator: NSObject, WKNavigationDelegate, WKUIDelegate {
        var parent: PageWebView
        var loaded: URL?
        var token = 0
        var fresh = 0
        var asked = 0
        var loggedIn = false
        /// A page to show once logged in (asked for before, or the one you were on when
        /// the page started again).
        var pending: String?
        /// The last page of it shown.
        var lastPath: String?

        init(_ parent: PageWebView) { self.parent = parent }

        func webView(
            _ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction,
            decisionHandler: @escaping (WKNavigationActionPolicy) -> Void
        ) {
            guard let target = navigationAction.request.url else {
                decisionHandler(.cancel)
                return
            }
            if WebPageLink.isOwnPage(target, page: parent.url) {
                // Every setting is in the app: the page's own Settings opens the app's.
                if target.path == "/settings", navigationAction.request.httpMethod ?? "GET" == "GET",
                   loggedIn
                {
                    AppModel.shared.showSettings(.display)
                    decisionHandler(.cancel)
                    return
                }
                // An Export link: the app asks where to save it (a web view would show the
                // file instead of saving it).
                if target.path == "/export" {
                    if loggedIn, let request = ExportRequest(url: target) {
                        // After this answer: the save window waits for you.
                        DispatchQueue.main.async {
                            MainActor.assumeIsolated { AppModel.shared.export(request) }
                        }
                    }
                    decisionHandler(.cancel)
                    return
                }
                decisionHandler(.allow)
                return
            }
            if target.scheme == "about" {
                decisionHandler(.allow)
                return
            }
            Self.leave(to: target)
            decisionHandler(.cancel)
        }

        func webView(
            _ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
            for navigationAction: WKNavigationAction, windowFeatures: WKWindowFeatures
        ) -> WKWebView? {
            if let target = navigationAction.request.url { Self.leave(to: target) }
            return nil
        }

        /// A link off the page: see `ExternalLink` for what opens, what is only shown in
        /// the Finder, and what is ignored.
        static func leave(to target: URL) {
            switch ExternalLink.action(for: target) {
            case .open: NSWorkspace.shared.open(target)
            case .reveal: NSWorkspace.shared.activateFileViewerSelecting([target])
            case .app(let link): AppModel.shared.open(link)
            case .ignore: break
            }
        }

        func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
            guard let current = webView.url, WebPageLink.isOwnPage(current, page: parent.url) else {
                return
            }
            loggedIn = true
            AppModel.shared.pageLoaded()
            let path = WebPageLink.place(of: current)
            if let wanted = pending {
                pending = nil
                if wanted != path, let target = URL(string: wanted, relativeTo: parent.url)?.absoluteURL,
                   WebPageLink.isOwnPage(target, page: parent.url)
                {
                    webView.load(URLRequest(url: target))
                    return  // where it lands is told when that has loaded
                }
            }
            if let path {
                lastPath = path
                AppModel.shared.pageNavigated(path)
            }
        }

        func webView(
            _ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!,
            withError error: Error
        ) {
            // The page stopped (two hours unused, or it was ended): start it again.
            let code = (error as NSError).code
            if code == NSURLErrorCannotConnectToHost || code == NSURLErrorNetworkConnectionLost {
                parent.onFailure()
            }
        }
    }
}
