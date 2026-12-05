import AppKit
import QuestionMeCore
import SwiftUI

/// The choices in the setup window and in Settings > Model, before they are saved.
@MainActor
final class SetupDraft: ObservableObject {
    /// Services the form knows. All but Anthropic and OpenAI use QuestionMe's
    /// `openai_compatible` provider with the service's own address.
    enum Service: String, CaseIterable, Identifiable {
        case anthropic, openai, deepseek, openrouter, gemini, ollama, lmstudio, other

        var id: String { rawValue }

        var provider: String {
            switch self {
            case .anthropic: return "anthropic"
            case .openai: return "openai"
            default: return "openai_compatible"
            }
        }

        var name: String {
            switch self {
            case .anthropic: return tr("Anthropic (Claude)")
            case .openai: return tr("OpenAI")
            case .deepseek: return "DeepSeek"
            case .openrouter: return "OpenRouter"
            case .gemini: return "Google Gemini"
            case .ollama: return tr("Ollama, on this Mac")
            case .lmstudio: return tr("LM Studio, on this Mac")
            case .other: return tr("Another OpenAI-compatible service")
            }
        }

        var baseURL: String? {
            switch self {
            case .deepseek: return "https://api.deepseek.com"
            case .openrouter: return "https://openrouter.ai/api/v1"
            case .gemini: return "https://generativelanguage.googleapis.com/v1beta/openai/"
            case .ollama: return "http://localhost:11434/v1"
            case .lmstudio: return "http://localhost:1234/v1"
            default: return nil
            }
        }

        /// Where to get a key.
        var keyPage: URL? {
            switch self {
            case .anthropic: return URL(string: "https://console.anthropic.com/settings/keys")
            case .openai: return URL(string: "https://platform.openai.com/api-keys")
            case .deepseek: return URL(string: "https://platform.deepseek.com/api_keys")
            case .openrouter: return URL(string: "https://openrouter.ai/keys")
            case .gemini: return URL(string: "https://aistudio.google.com/apikey")
            default: return nil
            }
        }

        var isLocal: Bool { self == .ollama || self == .lmstudio }

        /// How Settings names the model in use: the service's name, or the address's host
        /// for a service the form does not know ("DeepSeek · deepseek-flash").
        static func label(provider: String, baseURL: String?, model: String) -> String {
            let service = matching(provider: provider, baseURL: baseURL)
            let host = baseURL.flatMap { URL(string: $0)?.host }
            let name = service == .other ? (host ?? provider) : service.name
            return "\(name) · \(model)"
        }

        /// A model to start from, where QuestionMe or the service has an obvious one.
        /// DeepSeek's price is not built into QuestionMe, so it comes with it: dollars per
        /// million tokens at peak hours, read from api-docs.deepseek.com on 2026-12-04.
        var suggestion: (model: String, priceIn: String, priceOut: String)? {
            self == .deepseek ? ("deepseek-flash", "0.30", "1.20") : nil
        }

        static func matching(provider: String, baseURL: String?) -> Service {
            if provider == "anthropic" { return .anthropic }
            if provider == "openai" { return .openai }
            let url = (baseURL ?? "").lowercased()
            return Service.allCases.first { s in
                guard let known = s.baseURL?.lowercased() else { return false }
                return url.hasPrefix(known.trimmingCharacters(in: CharacterSet(charactersIn: "/")))
            } ?? .other
        }
    }

    /// The model's id is typed rather than picked from the known models.
    static let otherModel = "\u{1}other"

    @Published var service: Service = .anthropic
    @Published var model = ""
    /// "Another model…" is picked: the model is typed.
    @Published var customModel = false
    @Published var baseURL = ""
    @Published var priceIn = ""
    @Published var priceOut = ""
    @Published var key = ""
    @Published var monthly = "50"
    @Published var perReview = "2.00"
    @Published var schedule = true
    @Published var claude = true
    /// Exams start only when you turn this on: they cost money, once per model.
    @Published var exams = false
    /// Whether a key is already stored for the provider shown (then the field may stay empty).
    @Published var keyStored = false
    /// The environment variable the key comes from, when it does (it wins over the keychain).
    @Published var keyFromEnv: String?
    /// Whether Mingstreet may come up in setup: it is connected already, or the private
    /// add-on is installed. Otherwise setup is told to leave it out.
    var mingstreetOffered = false

    /// Fills the form from the full report: what is set now, or the defaults.
    func load(from state: AppState?) {
        if let current = state?.model {
            service = Service.matching(provider: current.provider, baseURL: current.baseUrl)
            model = current.model
            baseURL = current.baseUrl ?? ""
            keyStored = current.key?.stored ?? false
            keyFromEnv = current.key?.source == "env" ? current.key?.envVar : nil
            let known = state?.knownModels?[service.provider] ?? []
            customModel = !known.isEmpty && !known.contains { $0.id == current.model }
        } else {
            choose(.anthropic, state: state)
        }
        if let limits = state?.spend?.limits {
            monthly = limits.monthly ?? ""
            perReview = limits.review ?? "2.00"
        }
        if let claude = state?.claude {
            self.claude = claude.anyInstalled
        }
        mingstreetOffered = state?.mingstreet?.offered == true
    }

    /// Picks a service and fills in its address and a starting model.
    func choose(_ new: Service, state: AppState?) {
        service = new
        customModel = false
        baseURL = new.baseURL ?? ""
        priceIn = ""
        priceOut = ""
        let defaults = state?.providers?.first { $0.id == new.provider }?.defaultModel
        if let suggestion = new.suggestion {
            model = suggestion.model
            priceIn = suggestion.priceIn
            priceOut = suggestion.priceOut
        } else {
            model = defaults ?? ""
        }
        let same = state?.model?.provider == new.provider
        keyStored = same && (state?.model?.key?.stored ?? false)
        keyFromEnv = same && state?.model?.key?.source == "env" ? state?.model?.key?.envVar : nil
    }

    var needsBaseURL: Bool { service.provider == "openai_compatible" }

    /// Whether this provider can work without a key: a local server, or Anthropic signed in
    /// with its own `ant` tool.
    var keyOptional: Bool { service.isLocal || service == .anthropic || service == .other }

    /// What stops the form from being saved, in words; nil when it can be.
    var problem: String? {
        if model.trimmed.isEmpty { return tr("Enter the model to use.") }
        if needsBaseURL {
            let url = baseURL.trimmed.lowercased()
            if url.isEmpty { return tr("Enter the service's address.") }
            if !(url.hasPrefix("https://") || url.hasPrefix("http://localhost") || url.hasPrefix("http://127.0.0.1")) {
                return tr("The address must start with https:// (or http://localhost for this Mac).")
            }
        }
        if key.trimmed.isEmpty && !keyStored && !keyOptional {
            return tr("Paste your API key.")
        }
        let hasIn = !priceIn.trimmed.isEmpty, hasOut = !priceOut.trimmed.isEmpty
        if hasIn != hasOut { return tr("Enter both prices, or neither.") }
        if hasIn && (Amount.dollars(priceIn) == nil || Amount.dollars(priceOut) == nil) {
            return tr("Prices are dollars per million tokens, such as 0.30.")
        }
        return nil
    }

    /// A warning that does not stop saving.
    var warning: String? {
        if needsBaseURL && !service.isLocal && priceIn.trimmed.isEmpty {
            return tr("Without its prices, QuestionMe counts every call at the highest rate, and most review steps would go over the per-call limit. Find them on the service's pricing page.")
        }
        if service == .ollama {
            return tr("Ollama gives models a small context by default. In the Ollama app's settings, set the context length to at least 64000.")
        }
        return nil
    }

    var spendProblem: String? {
        if !monthly.trimmed.isEmpty && Amount.dollars(monthly) == nil {
            return tr("The monthly limit must be a dollar amount, such as 50.")
        }
        if Amount.dollars(perReview) == nil {
            return tr("The limit per review must be a dollar amount, such as 2.")
        }
        return nil
    }

    func request(language: String?, first: Bool) -> SetupRequest {
        SetupRequest(
            provider: service.provider,
            model: model.trimmed,
            baseURL: needsBaseURL ? baseURL.trimmed : nil,
            priceIn: priceIn.trimmed.isEmpty ? nil : Amount.dollars(priceIn),
            priceOut: priceOut.trimmed.isEmpty ? nil : Amount.dollars(priceOut),
            key: key.trimmed.isEmpty ? nil : key.trimmed,
            language: language,
            reviewCap: first ? Amount.dollars(perReview) : nil,
            monthlyCap: first && !monthly.trimmed.isEmpty ? Amount.dollars(monthly) : nil,
            claude: first ? claude : false,
            schedule: first ? schedule : false,
            // The first time, with the private add-on, setup decides; otherwise, and on every
            // later save from Settings, it is left out.
            mingstreet: first && mingstreetOffered ? nil : false,
            check: true
        )
    }
}

/// Model, address, prices and key: in the setup window and in Settings > Model.
struct ModelForm: View {
    @EnvironmentObject var model: AppModel
    @ObservedObject var draft: SetupDraft

    var body: some View {
        Picker(tr("Model provider"), selection: Binding(
            get: { draft.service },
            set: { draft.choose($0, state: model.details) }
        )) {
            ForEach(SetupDraft.Service.allCases) { service in
                Text(verbatim: service.name).tag(service)
            }
        }
        if draft.needsBaseURL {
            TextField(tr("Address"), text: $draft.baseURL, prompt: Text(verbatim: "https://…"))
        }
        if known.isEmpty {
            TextField(tr("Model"), text: $draft.model, prompt: Text(tr("such as claude-opus-5-5")))
        } else {
            Picker(tr("Model"), selection: Binding(
                get: { draft.customModel || !known.contains { $0.id == draft.model } ? SetupDraft.otherModel : draft.model },
                set: { new in
                    if new == SetupDraft.otherModel {
                        draft.customModel = true
                    } else {
                        draft.customModel = false
                        draft.model = new
                    }
                }
            )) {
                ForEach(known) { m in
                    Text(verbatim: "\(m.id)   ·   $\(m.priceIn) / $\(m.priceOut)").tag(m.id)
                }
                Divider()
                Text(tr("Another model…")).tag(SetupDraft.otherModel)
            }
            if draft.customModel || !known.contains(where: { $0.id == draft.model }) {
                TextField(tr("Model name"), text: $draft.model, prompt: Text(tr("such as claude-opus-5-5")))
            }
            if let chosen = known.first(where: { $0.id == draft.model }) {
                Text(note(chosen))
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .fixedSize(horizontal: false, vertical: true)
            }
        }
        if draft.needsBaseURL && !draft.service.isLocal {
            HStack {
                TextField(tr("Price in"), text: $draft.priceIn, prompt: Text(verbatim: "0.30"))
                TextField(tr("Price out"), text: $draft.priceOut, prompt: Text(verbatim: "1.20"))
            }
            Text(tr("Dollars per million tokens read (in) and written (out), from the service's pricing page."))
                .font(.caption).foregroundStyle(.secondary)
        }
        SecureField(
            tr("API key"), text: $draft.key,
            prompt: Text(keyPrompt)
        )
        HStack(spacing: 12) {
            if let page = draft.service.keyPage {
                Link(tr("Get a key"), destination: page).font(.caption)
            }
            Text(keyNote).font(.caption).foregroundStyle(.secondary)
        }
        if let warning = draft.warning {
            Label(warning, systemImage: "exclamationmark.triangle")
                .font(.caption).foregroundStyle(.orange)
        }
    }

    private var keyPrompt: String {
        if let name = draft.keyFromEnv {
            return tr("From the environment variable {name}, which is used first", ["name": name])
        }
        return draft.keyStored ? tr("Stored in your keychain; leave empty to keep it") : tr("Paste your key")
    }

    /// Models QuestionMe has prices for, for the service picked (Anthropic and OpenAI).
    private var known: [AppState.KnownModel] {
        draft.needsBaseURL ? [] : (model.details?.knownModels?[draft.service.provider] ?? [])
    }

    /// Its price, and whether it still has exams to take (and what they cost).
    private func note(_ m: AppState.KnownModel) -> String {
        var text = tr("${in} per million tokens read, ${out} written.", ["in": m.priceIn, "out": m.priceOut])
        if let questions = m.examQuestions {
            if questions == 0 {
                text += " " + tr("Its exams are passed, so reviews cover every topic.")
            } else if let usd = m.examUsd {
                text += " " + tr("Exams left: {count} questions, about ${cost}, once, only if you start them. Until then, reviews skip those topics. Other models keep their results.", ["count": String(questions), "cost": usd])
            } else {
                text += " " + tr("Exams left: {count} questions, once, only if you start them.", ["count": String(questions)])
            }
        }
        return text
    }

    private var keyNote: String {
        if draft.service.isLocal { return tr("A server on this Mac usually needs no key.") }
        if draft.service == .anthropic && !draft.keyStored {
            return tr("Leave it empty only if you signed in with Anthropic's ant tool.")
        }
        return tr("The key goes into your Mac's keychain, never into a file.")
    }
}

/// The first-run window: language, model and key, spend limits, background work.
struct SetupWizard: View {
    enum Step: Int, CaseIterable { case welcome, model, spending, background, running }

    @EnvironmentObject var model: AppModel
    @StateObject private var draft = SetupDraft()
    @State var step: Step = .welcome
    @State private var result: CommandResult?
    @State private var loaded = false

    init(step: Step = .welcome, draft: SetupDraft? = nil) {
        _step = State(initialValue: step)
        if let draft { _draft = StateObject(wrappedValue: draft) }
    }

    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: 14) {
                AppIconView(size: 44)
                VStack(alignment: .leading, spacing: 2) {
                    Text(tr("Set up QuestionMe")).font(.title2.weight(.semibold))
                    Text(tr("Step {n} of {total}", ["n": String(step.rawValue + 1), "total": "5"]))
                        .font(.callout).foregroundStyle(.secondary)
                }
                Spacer()
                Button { model.showHelp("setup") } label: {
                    Label(tr("Help"), systemImage: "questionmark.circle")
                }
                .help(tr("How to set up QuestionMe: the model, its key, spending and more"))
            }
            .padding(.horizontal, 28).padding(.top, 24).padding(.bottom, 12)
            Divider()
            ScrollView {
                VStack(alignment: .leading, spacing: 16) { page }
                    .frame(maxWidth: 600, alignment: .leading)
                    .padding(28)
                    .frame(maxWidth: .infinity)
            }
            Divider()
            footer.padding(.horizontal, 28).padding(.vertical, 14)
        }
        .task {
            guard !loaded else { return }
            loaded = true
            if !model.isDemo { await model.refresh(full: true) }
            draft.load(from: model.details)
        }
    }

    @ViewBuilder private var page: some View {
        switch step {
        case .welcome: welcome
        case .model: modelStep
        case .spending: spending
        case .background: background
        case .running: running
        }
    }

    private var welcome: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text(tr("QuestionMe asks the questions you haven't thought of: the edge cases, hidden assumptions and failure modes in your code, data and decisions."))
                .font(.title3)
            Text(tr("It runs on this Mac with the AI model you choose, using your own API key. You decide how much it may spend."))
                .foregroundStyle(.secondary)
            Picker(tr("Language"), selection: Binding(
                get: { model.lang },
                set: { new in Task { await model.setLanguage(new) } }
            )) {
                ForEach(Lang.allCases) { lang in Text(verbatim: lang.name).tag(lang) }
            }
            .pickerStyle(.radioGroup)
            if model.runsOutsideApplications {
                Label(
                    tr("QuestionMe is running from the download. Quit it, drag it into Applications, and open it from there, so it can open at login and update."),
                    systemImage: "exclamationmark.triangle"
                )
                .foregroundStyle(.orange)
            }
        }
    }

    private var modelStep: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text(tr("Which AI model should ask the questions?")).font(.title3.weight(.semibold))
            Text(tr("QuestionMe calls the model with your key and pays the provider per call. A stronger model asks better questions; Settings shows what you spend."))
                .foregroundStyle(.secondary)
            Form { ModelForm(draft: draft) }
                .formStyle(.grouped)
                .textFieldStyle(.roundedBorder)  // a field looks like one, and an example in it like an example
                .frame(minHeight: 300)
        }
    }

    private var spending: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text(tr("How much may it spend?")).font(.title3.weight(.semibold))
            Text(tr("QuestionMe checks these limits before every model call and stops before going over. You can change them any time in Settings."))
                .foregroundStyle(.secondary)
            Form {
                TextField(tr("Each month, everything together ($)"), text: $draft.monthly, prompt: Text(verbatim: "50"))
                TextField(tr("Each review you start ($)"), text: $draft.perReview, prompt: Text(verbatim: "2.00"))
                Text(tr("Leave the monthly limit empty for no monthly limit."))
                    .font(.caption).foregroundStyle(.secondary)
            }
            .formStyle(.grouped)
            .textFieldStyle(.roundedBorder)  // a field looks like one, and an example in it like an example
            Link(tr("What a review and a month usually cost"), destination: Links.costs).font(.callout)
        }
    }

    private var background: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text(tr("What may it do on its own?")).font(.title3.weight(.semibold))
            Form {
                Toggle(isOn: $draft.schedule) {
                    Text(tr("Work in the background"))
                    Text(tr("Checks what you asked it to watch every few minutes and leaves a morning digest. Pause it any time from the menu bar."))
                }
                if model.details?.claude?.anyInstalled ?? true {
                    Toggle(isOn: $draft.claude) {
                        Text(tr("Add QuestionMe to Claude"))
                        Text(tr("So you can ask for reviews and answer questions in Claude Code and the Claude desktop app."))
                    }
                }
                // Not offered when the chosen model's results already cover every topic.
                if examsLeft?.questions != 0 {
                    Toggle(isOn: $draft.exams) {
                        Text(tr("Take the exams after setup"))
                        Text(examsOffer)
                    }
                }
            }
            .formStyle(.grouped)
            .textFieldStyle(.roundedBorder)  // a field looks like one, and an example in it like an example
        }
    }

    /// The chosen model's exam questions still to take and about what they cost, when it is
    /// a model QuestionMe knows (nil: another model).
    private var examsLeft: (questions: Int, usd: String?)? {
        guard !draft.customModel,
              let known = model.details?.knownModels?[draft.service.provider]?.first(where: { $0.id == draft.model }),
              let questions = known.examQuestions
        else { return nil }
        return (questions, known.examUsd)
    }

    private var examsOffer: String {
        if let left = examsLeft, let usd = left.usd {
            return tr("Off unless you turn it on. Your model answers {count} short questions once, about ${cost} at its prices. Each exam checks that it gets one topic's math and logic right before it may question your work there. Until a topic's exam passes, reviews skip it rather than risk asking you wrong questions.", ["count": String(left.questions), "cost": usd])
        }
        return tr("Off unless you turn it on. Your model answers a few hundred short questions once, one model call each. Each exam checks that it gets one topic's math and logic right before it may question your work there. Until a topic's exam passes, reviews skip it rather than risk asking you wrong questions. Your spend limits apply.")
    }

    private var running: some View {
        VStack(alignment: .leading, spacing: 14) {
            if let result {
                if result.succeeded {
                    Label(tr("QuestionMe is ready."), systemImage: "checkmark.circle.fill")
                        .font(.title3.weight(.semibold)).foregroundStyle(.green)
                    if model.examsStarted, let exams = model.details?.exams {
                        Text(examsLine(exams))
                    } else if draft.exams, model.details?.exams?.questionsToTake == 0 {
                        Text(tr("The exams are already passed for this model."))
                            .foregroundStyle(.secondary)
                    }
                    Text(tr("QuestionMe lives in your menu bar too: it shows how many questions wait for you, and lets you pause it."))
                        .foregroundStyle(.secondary)
                } else {
                    Label(tr("Setup did not finish."), systemImage: "xmark.octagon.fill")
                        .font(.title3.weight(.semibold)).foregroundStyle(.red)
                    Text(tr("Go back, fix what the details say (usually the key), and try again."))
                    if result.output.contains("--replace-key") || result.output.contains("401") {
                        Text(tr("The provider did not accept the key. Paste it again, with no spaces."))
                            .foregroundStyle(.orange)
                    }
                }
            } else {
                HStack(spacing: 10) {
                    ProgressView().controlSize(.small)
                    Text(tr("Setting up and sending one short test call…"))
                }
            }
            DisclosureGroup(tr("Details")) {
                LogBox(lines: model.setupLines, height: 220)
            }
        }
    }

    private func examsLine(_ exams: AppState.Exams) -> String {
        if let cost = exams.estimatedUsd {
            return tr("The exams are running in the background: {count} questions, about ${cost} in all.",
                      ["count": String(exams.questionsToTake), "cost": cost])
        }
        return tr("The exams are running in the background: {count} questions.",
                  ["count": String(exams.questionsToTake)])
    }

    @ViewBuilder private var footer: some View {
        HStack {
            if step != .welcome && !(step == .running && (result == nil || result?.succeeded == true)) {
                Button(tr("Back")) {
                    if step == .running { result = nil; step = .model } else { step = Step(rawValue: step.rawValue - 1) ?? .welcome }
                }
            }
            Spacer()
            if let note = blocker {
                Text(note).font(.callout).foregroundStyle(.orange).lineLimit(2)
            }
            switch step {
            case .welcome, .model, .spending:
                Button(tr("Continue")) { step = Step(rawValue: step.rawValue + 1) ?? .background }
                    .keyboardShortcut(.defaultAction)
                    .disabled(blocker != nil)
            case .background:
                Button(tr("Set up")) { Task { await finish() } }
                    .keyboardShortcut(.defaultAction)
            case .running:
                if result?.succeeded == true {
                    Button(tr("Show my questions")) { model.finishSetup() }
                        .keyboardShortcut(.defaultAction)
                }
            }
        }
    }

    private var blocker: String? {
        switch step {
        case .model: return draft.problem
        case .spending: return draft.spendProblem
        default: return nil
        }
    }

    private func finish() async {
        step = .running
        result = nil
        result = await model.runSetup(
            draft.request(language: model.lang.rawValue, first: true), takeExams: draft.exams
        )
        if result?.succeeded == true { draft.key = "" }
    }
}
