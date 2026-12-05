import AppKit
import QuestionMeCore
import SwiftUI

/// One group from `questionme app-settings` (Notifications, Backups...), drawn from its
/// items: a switch, a choice, a field, a list, a record table or the thresholds table.
struct CatalogGroupSection: View {
    @EnvironmentObject var model: AppModel
    let group: SettingsCatalog.Group
    @State private var confirming: SettingsCatalog.Action?

    var body: some View {
        Section {
            ForEach(group.items) { item in
                CatalogRow(item: item)
            }
            if !group.actions.isEmpty {
                FlowLayout(spacing: 8) {
                    ForEach(group.actions) { action in
                        Button(action.label) {
                            if action.confirm != nil {
                                confirming = action
                            } else {
                                Task { await model.runAction(action, group: group.id) }
                            }
                        }
                        .help(action.help ?? "")
                    }
                }
                .disabled(model.busy != nil)
                .confirmationDialog(
                    confirming?.confirm ?? "",
                    isPresented: Binding(get: { confirming != nil }, set: { if !$0 { confirming = nil } })
                ) {
                    if let action = confirming {
                        Button(action.label, role: .destructive) {
                            Task { await model.runAction(action, group: group.id) }
                        }
                    }
                    Button(tr("Cancel"), role: .cancel) {}
                }
            }
            if let note = model.actionNote[group.id] {
                Text(verbatim: note)
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .textSelection(.enabled)
                    .fixedSize(horizontal: false, vertical: true)
            }
        } header: {
            PartHeader(group.title, group.id)
        } footer: {
            if let help = group.help, !help.isEmpty {
                Text(help).font(.caption).foregroundStyle(.secondary)
            }
        }
    }
}

/// One setting. Every change is saved at once (a field: when you press Return or Save).
struct CatalogRow: View {
    @EnvironmentObject var model: AppModel
    let item: SettingsCatalog.Item

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            control
            if let help = item.help, !help.isEmpty, item.kind != "bool" {
                Text(help).font(.caption).foregroundStyle(.secondary)
                    .fixedSize(horizontal: false, vertical: true)
            }
        }
        .disabled(model.busy != nil)
    }

    @ViewBuilder private var control: some View {
        switch item.kind {
        case "bool":
            Toggle(isOn: Binding(
                get: { item.current.bool ?? false },
                set: { on in save(.bool(on)) }
            )) {
                Text(item.label)
                if let help = item.help, !help.isEmpty { Text(help) }
            }
        case "choice":
            Picker(item.label, selection: Binding(
                get: { item.current.text },
                set: { new in save(.string(new)) }
            )) {
                ForEach(item.choices ?? []) { choice in Text(verbatim: choice.label).tag(choice.value) }
            }
        case "lines", "paths":
            ListEditor(
                title: item.label, values: item.current.strings, placeholder: item.placeholder,
                folders: item.kind == "paths"
            ) { save(JSONValue.list($0)) }
        case "multi":
            MultiChoice(title: item.label, choices: item.choices ?? [], chosen: item.current.strings) {
                save(JSONValue.list($0))
            }
        case "records":
            RecordsEditor(item: item) { save(.array($0)) }
        case "map":
            MapEditor(item: item) { save(.object($0)) }
        case "thresholds":
            ThresholdsEditor(changed: Int(item.current.text) ?? 0)
        case "secret":
            SecretRow(item: item)
        default:
            FieldRow(item: item) { save($0) }
        }
    }

    private func save(_ new: JSONValue) {
        Task { await model.setSetting(item, new) }
    }
}

/// An optional key: whether one is stored and where, a field to paste a new one, and
/// Remove. A saved key is never shown again; it goes to QuestionMe on standard input.
struct SecretRow: View {
    @EnvironmentObject var model: AppModel
    let item: SettingsCatalog.Item
    @State private var text = ""

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack {
                Text(verbatim: item.label)
                Spacer()
                Text(status).font(.caption).foregroundStyle(.secondary)
            }
            HStack {
                SecureField(item.label, text: $text, prompt: Text(stored ? tr("Paste a new one to replace it") : tr("Paste the key")))
                    .labelsHidden()
                    .onSubmit { save() }
                Button(tr("Save")) { save() }
                    .disabled(text.trimmed.isEmpty)
                if source == "keychain" {
                    Button(tr("Remove")) { Task { await model.setSecret(item, "") } }
                }
            }
        }
    }

    private var state: [String: JSONValue] { item.current.object }
    private var stored: Bool { state["stored"]?.bool ?? false }
    private var source: String { state["source"]?.text ?? "" }

    private var status: String {
        guard stored else { return tr("not stored") }
        if source == "env" {
            return tr("from the environment variable {name}", ["name": state["env_var"]?.text ?? ""])
        }
        return tr("in your keychain")
    }

    private func save() {
        let key = text.trimmed
        guard !key.isEmpty else { return }
        text = ""
        Task { await model.setSecret(item, key) }
    }
}

/// A text, number, time or folder setting: typed, then saved with Return or Save.
struct FieldRow: View {
    let item: SettingsCatalog.Item
    let save: (JSONValue) -> Void
    @State private var text = ""
    @State private var loaded: JSONValue?

    var body: some View {
        HStack {
            Text(item.label)
            Spacer()
            TextField(item.label, text: $text, prompt: Text(verbatim: item.placeholder ?? ""))
                .labelsHidden()
                .frame(maxWidth: width)
                .multilineTextAlignment(numeric ? .trailing : .leading)
                .onSubmit { commit() }
            if item.kind == "path" {
                Button(tr("Choose…")) {
                    if let url = Pick.folder(files: false) {
                        text = url.path
                        commit()
                    }
                }
            }
            if dirty {
                Button(tr("Save")) { commit() }
            }
        }
        .onAppear { sync() }
        .onChange(of: item.current) { _ in sync() }
    }

    private var numeric: Bool { ["int", "number", "time"].contains(item.kind) }
    private var width: CGFloat { numeric ? 90 : 320 }
    private var dirty: Bool { text.trimmed != item.current.text }

    private func sync() {
        guard loaded != item.current else { return }
        loaded = item.current
        text = item.current.text
    }

    private func commit() {
        guard dirty else { return }
        save(.string(text.trimmed))
    }
}

/// A list of text (patterns, repositories, folders): each with a remove button, and a field
/// to add one (with Choose… for folders).
struct ListEditor: View {
    let title: String
    let values: [String]
    var placeholder: String?
    var folders = false
    let save: ([String]) -> Void
    @State private var adding = ""

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(title)
            ForEach(Array(values.enumerated()), id: \.offset) { index, value in
                HStack {
                    Text(verbatim: value)
                        .font(.callout.monospaced())
                        .lineLimit(1)
                        .truncationMode(.middle)
                    Spacer()
                    Button {
                        var new = values
                        new.remove(at: index)
                        save(new)
                    } label: {
                        Image(systemName: "minus.circle")
                    }
                    .buttonStyle(.borderless)
                    .help(tr("Remove"))
                }
                .padding(.leading, 12)
            }
            HStack {
                TextField(title, text: $adding, prompt: Text(verbatim: placeholder ?? ""))
                    .labelsHidden()
                    .onSubmit { add() }
                if folders {
                    Button(tr("Choose…")) {
                        if let url = Pick.folder(files: true) { save(values + [url.path]) }
                    }
                }
                Button(tr("Add")) { add() }
                    .disabled(adding.trimmed.isEmpty)
            }
            .padding(.leading, 12)
        }
    }

    private func add() {
        let new = adding.trimmed
        guard !new.isEmpty else { return }
        adding = ""
        save(values + [new])
    }
}

/// Some of a list of choices (topics, packs, data sources): a checkbox each. A long list
/// folds open under its title; a value that is no longer a choice still shows, to remove.
struct MultiChoice: View {
    let title: String
    let choices: [SettingsCatalog.Choice]
    let chosen: [String]
    let save: ([String]) -> Void
    @State private var open = false

    var body: some View {
        if choices.count > 10 {
            DisclosureGroup(isExpanded: $open) {
                grid
            } label: {
                HStack {
                    Text(title)
                    Spacer()
                    Text(chosen.isEmpty ? tr("none") : tr("{count} chosen", ["count": String(chosen.count)]))
                        .foregroundStyle(.secondary)
                }
            }
        } else {
            VStack(alignment: .leading, spacing: 4) {
                Text(title)
                grid
            }
        }
    }

    private var all: [SettingsCatalog.Choice] {
        let known = Set(choices.map(\.value))
        let extra = chosen.filter { !known.contains($0) }.map { SettingsCatalog.Choice(value: $0, label: $0) }
        return choices + extra
    }

    private var grid: some View {
        LazyVGrid(columns: [GridItem(.flexible(), alignment: .leading), GridItem(.flexible(), alignment: .leading)], spacing: 4) {
            ForEach(all) { choice in
                Toggle(isOn: Binding(
                    get: { chosen.contains(choice.value) },
                    set: { on in
                        save(on ? chosen + [choice.value] : chosen.filter { $0 != choice.value })
                    }
                )) {
                    Text(verbatim: choice.label).lineLimit(2)
                }
                .toggleStyle(.checkbox)
            }
        }
        .padding(.leading, 12)
    }
}

/// Names and values (which models may see a source, a model per step): a row each, and
/// a row to add one.
struct MapEditor: View {
    let item: SettingsCatalog.Item
    let save: ([String: JSONValue]) -> Void
    @State private var newKey = ""
    @State private var newValue = ""

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(item.label)
            ForEach(entries, id: \.key) { entry in
                HStack {
                    Text(verbatim: keyLabel(entry.key)).lineLimit(1)
                    Spacer()
                    if let values = item.values {
                        Picker("", selection: Binding(
                            get: { entry.value },
                            set: { new in save(with(entry.key, .string(new))) }
                        )) {
                            ForEach(values) { v in Text(verbatim: v.label).tag(v.value) }
                        }
                        .labelsHidden()
                        .frame(maxWidth: 240)
                    } else {
                        Text(verbatim: entry.value).font(.callout.monospaced()).foregroundStyle(.secondary)
                    }
                    Button {
                        var all = item.current.object
                        all.removeValue(forKey: entry.key)
                        save(all)
                    } label: {
                        Image(systemName: "minus.circle")
                    }
                    .buttonStyle(.borderless)
                    .help(tr("Remove"))
                }
                .padding(.leading, 12)
            }
            HStack {
                if let keys = item.keys {
                    Picker("", selection: $newKey) {
                        Text(tr("Choose…")).tag("")
                        ForEach(keys.filter { item.current.object[$0.value] == nil }) { k in
                            Text(verbatim: k.label).tag(k.value)
                        }
                    }
                    .labelsHidden()
                } else {
                    TextField(tr("Name"), text: $newKey, prompt: Text(verbatim: item.placeholder ?? ""))
                        .labelsHidden()
                }
                if let values = item.values {
                    Picker("", selection: $newValue) {
                        ForEach(values) { v in Text(verbatim: v.label).tag(v.value) }
                    }
                    .labelsHidden()
                    .frame(maxWidth: 220)
                    .onAppear { if newValue.isEmpty { newValue = values.first?.value ?? "" } }
                } else {
                    TextField(tr("Value"), text: $newValue, prompt: Text(verbatim: item.keys == nil ? "" : (item.placeholder ?? "")))
                        .labelsHidden()
                }
                Button(tr("Add")) {
                    save(with(newKey.trimmed, .string(newValue.trimmed)))
                    newKey = ""
                    if item.values == nil { newValue = "" }
                }
                .disabled(newKey.trimmed.isEmpty || newValue.trimmed.isEmpty)
            }
            .padding(.leading, 12)
        }
    }

    private var entries: [(key: String, value: String)] {
        item.current.object.map { ($0.key, $0.value.text) }.sorted { $0.key < $1.key }
    }

    private func keyLabel(_ key: String) -> String {
        item.keys?.first { $0.value == key }?.label ?? key
    }

    private func with(_ key: String, _ value: JSONValue) -> [String: JSONValue] {
        var all = item.current.object
        all[key] = value
        return all
    }
}

/// A list of records (MCP servers, trade sources, priorities): one line each, with Edit
/// and Remove, and Add. A record opens in a sheet with a field for each of its fields.
struct RecordsEditor: View {
    let item: SettingsCatalog.Item
    let save: ([JSONValue]) -> Void
    @State private var editing: Editing?

    struct Editing: Identifiable {
        let id = UUID()
        let index: Int?
        let record: [String: JSONValue]
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack {
                Text(item.label)
                Spacer()
                Button(tr("Add…")) { editing = Editing(index: nil, record: [:]) }
            }
            ForEach(Array(records.enumerated()), id: \.offset) { index, record in
                HStack {
                    Text(verbatim: summary(record)).lineLimit(1).truncationMode(.middle)
                    Spacer()
                    Button(tr("Edit…")) { editing = Editing(index: index, record: record) }
                    Button {
                        var all = records
                        all.remove(at: index)
                        save(all.map { .object($0) })
                    } label: {
                        Image(systemName: "minus.circle")
                    }
                    .buttonStyle(.borderless)
                    .help(tr("Remove"))
                }
                .padding(.leading, 12)
            }
        }
        .sheet(item: $editing) { edit in
            RecordSheet(title: item.label, fields: item.fields ?? [], record: edit.record) { new in
                var all = records
                if let index = edit.index { all[index] = new } else { all.append(new) }
                save(all.map { .object($0) })
            }
        }
    }

    private var records: [[String: JSONValue]] { item.current.array.map(\.object) }

    private func summary(_ record: [String: JSONValue]) -> String {
        let fields = item.fields ?? []
        var parts: [String] = []
        for field in fields.prefix(3) {
            guard let value = record[field.key], !value.isNull else { continue }
            switch field.kind {
            case "bool": if value.bool == false { parts.append(tr("off")) }
            case "choice": parts.append(field.label(of: value.text))
            case "multi", "lines", "pairs": if !value.strings.isEmpty { parts.append(value.strings.joined(separator: ", ")) }
            default: if !value.text.isEmpty { parts.append(value.text) }
            }
        }
        return parts.joined(separator: " · ")
    }
}

/// One record's fields. Fields the app does not show (when it was agreed to...) are kept.
struct RecordSheet: View {
    let title: String
    let fields: [SettingsCatalog.Item]
    let save: ([String: JSONValue]) -> Void
    @Environment(\.dismiss) private var dismiss
    @State private var record: [String: JSONValue]
    /// What is typed in each text field, kept as typed ("0.", a new empty line) until Save.
    @State private var texts: [String: String]

    init(title: String, fields: [SettingsCatalog.Item], record: [String: JSONValue], save: @escaping ([String: JSONValue]) -> Void) {
        self.title = title
        self.fields = fields
        self.save = save
        var start = record
        var texts: [String: String] = [:]
        for field in fields {
            switch field.kind {
            case "bool":
                // On, unless the field says what a new record starts with (Webull's
                // paper trading keys start off: live, as `trades enable` does).
                if start[field.key] == nil { start[field.key] = field.value ?? .bool(true) }
            case "choice":
                if start[field.key] == nil {
                    start[field.key] = field.choices?.first.map { .string($0.value) } ?? .null
                }
            case "multi":
                if start[field.key] == nil { start[field.key] = .array([]) }
            case "lines", "pairs", "paths":
                texts[field.key] = (start[field.key]?.strings ?? []).joined(separator: "\n")
            default:
                texts[field.key] = start[field.key]?.text ?? ""
            }
        }
        _record = State(initialValue: start)
        _texts = State(initialValue: texts)
    }

    /// The record with every typed field turned into its value.
    private var finished: [String: JSONValue] {
        var out = record
        for field in fields {
            guard let text = texts[field.key] else { continue }
            switch field.kind {
            case "lines", "pairs", "paths":
                out[field.key] = JSONValue.list(
                    text.components(separatedBy: "\n").map(\.trimmed).filter { !$0.isEmpty }
                )
            default:
                out[field.key] = typed(field, text)
            }
        }
        return out
    }

    private func text(_ key: String) -> Binding<String> {
        Binding(get: { texts[key] ?? "" }, set: { texts[key] = $0 })
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text(title).font(.title3.weight(.semibold))
            Form {
                ForEach(fields) { field in fieldView(field) }
            }
            .formStyle(.grouped)
            .textFieldStyle(.roundedBorder)  // a field looks like one, and an example in it like an example
            .frame(minHeight: 320)
            HStack {
                Spacer()
                Button(tr("Cancel")) { dismiss() }
                    .keyboardShortcut(.cancelAction)
                Button(tr("Save")) {
                    save(finished)
                    dismiss()
                }
                .keyboardShortcut(.defaultAction)
            }
        }
        .padding(20)
        .frame(width: 560, height: 560)
    }

    @ViewBuilder private func fieldView(_ field: SettingsCatalog.Item) -> some View {
        switch field.kind {
        case "bool":
            Toggle(field.label, isOn: Binding(
                get: { record[field.key]?.bool ?? false },
                set: { record[field.key] = .bool($0) }
            ))
        case "choice":
            Picker(field.label, selection: Binding(
                get: { record[field.key]?.text ?? "" },
                set: { record[field.key] = .string($0) }
            )) {
                ForEach(field.choices ?? []) { c in Text(verbatim: c.label).tag(c.value) }
            }
        case "multi":
            MultiChoice(title: field.label, choices: field.choices ?? [], chosen: record[field.key]?.strings ?? []) {
                record[field.key] = JSONValue.list($0)
            }
        case "lines", "pairs", "paths":
            VStack(alignment: .leading, spacing: 2) {
                Text(field.label)
                TextEditor(text: text(field.key))
                    .font(.callout.monospaced())
                    .frame(height: 54)
                Text(field.kind == "pairs" ? tr("One name=value per line.") : tr("One per line."))
                    .font(.caption).foregroundStyle(.secondary)
            }
        default:
            HStack {
                TextField(field.label, text: text(field.key), prompt: Text(verbatim: field.placeholder ?? ""))
                if field.kind == "path" {
                    Button(tr("Choose…")) {
                        if let url = Pick.folder(files: true) { texts[field.key] = url.path }
                    }
                }
            }
        }
    }

    /// Numbers stay numbers; an empty optional field is "none".
    private func typed(_ field: SettingsCatalog.Item, _ text: String) -> JSONValue {
        let t = text.trimmed
        if t.isEmpty { return .null }
        if field.kind == "int" || field.kind == "number", let n = Double(t) { return .number(n) }
        return .string(text)
    }
}

/// Every threshold: search, type your own value, or go back to the pack's. The list shows
/// 60 rows at a time, with a button for the next 60, so every threshold can be reached
/// without laying out all 242 text fields at once (and with plain stacks: a lazy one inside
/// a form row is not dependable on macOS).
struct ThresholdsEditor: View {
    @EnvironmentObject var model: AppModel
    let changed: Int
    @State private var open = false
    @State private var search = ""
    @State private var onlyChanged = false
    @State private var limit = ThresholdsEditor.page

    static let page = 60

    init(changed: Int, open: Bool = false) {
        self.changed = changed
        _open = State(initialValue: open)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Button { open.toggle() } label: {
                HStack {
                    Image(systemName: open ? "chevron.down" : "chevron.right")
                        .font(.caption.weight(.semibold))
                        .foregroundStyle(.secondary)
                        .frame(width: 12)
                    Text(tr("Thresholds"))
                    Spacer()
                    Text(changed == 0 ? tr("all as the packs set them") : tr("{count} changed by you", ["count": String(changed)]))
                        .foregroundStyle(.secondary)
                }
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            if open {
                VStack(alignment: .leading, spacing: 6) {
                    HStack {
                        TextField(tr("Search by check, pack or name"), text: $search)
                        Toggle(tr("Only mine"), isOn: $onlyChanged).toggleStyle(.checkbox)
                    }
                    if let rows = model.thresholds {
                        let shown = rows.filter { $0.matches(search) && (!onlyChanged || $0.yours != nil) }
                        Text(tr("{shown} of {count}", ["shown": String(shown.count), "count": String(rows.count)]))
                            .font(.caption).foregroundStyle(.secondary)
                        VStack(alignment: .leading, spacing: 6) {
                            ForEach(shown.prefix(limit)) { row in ThresholdRow(row: row) }
                        }
                        if shown.count > limit {
                            Button(tr("Show {count} more", ["count": String(min(Self.page, shown.count - limit))])) {
                                limit += Self.page
                            }
                            .buttonStyle(.link)
                        }
                    } else {
                        ProgressView().controlSize(.small)
                    }
                }
                .padding(.leading, 20)
                .onChange(of: search) { _ in limit = Self.page }
                .onChange(of: onlyChanged) { _ in limit = Self.page }
                .task { if model.thresholds == nil { await model.loadThresholds() } }
            }
        }
    }
}

struct ThresholdRow: View {
    @EnvironmentObject var model: AppModel
    let row: Threshold
    @State private var text = ""

    var body: some View {
        HStack(alignment: .firstTextBaseline) {
            VStack(alignment: .leading, spacing: 1) {
                Text(verbatim: "\(row.check) · \(row.key)").font(.callout.monospaced())
                Text(verbatim: row.condition).font(.caption).foregroundStyle(.secondary)
            }
            Spacer()
            TextField("", text: $text, prompt: Text(verbatim: Threshold.shown(row.defaultValue)))
                .labelsHidden()
                .frame(width: 80)
                .multilineTextAlignment(.trailing)
                .onSubmit { Task { await model.setThreshold(row, text) } }
            if row.yours != nil {
                Button(tr("Pack's value")) { Task { await model.setThreshold(row, "") } }
                    .help(tr("Go back to {value}", ["value": Threshold.shown(row.defaultValue)]))
            }
        }
        .onAppear { text = row.yours.map(Threshold.shown) ?? "" }
        .onChange(of: row.yours) { new in text = new.map(Threshold.shown) ?? "" }
        .disabled(model.busy != nil)
    }
}

/// The open panel, for a folder (or a file too).
enum Pick {
    @MainActor
    static func folder(files: Bool) -> URL? {
        let panel = NSOpenPanel()
        panel.canChooseDirectories = true
        panel.canChooseFiles = files
        panel.allowsMultipleSelection = false
        panel.prompt = tr("Choose")
        return panel.runModal() == .OK ? panel.url : nil
    }
}
