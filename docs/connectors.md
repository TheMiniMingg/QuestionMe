# Connectors

Connectors are how QuestionMe reads the things it reviews. Every one is read-only, reads only
what the user allowed, and returns content as cited, dated, untrusted data. Code lives in
`src/questionme/connectors/`; the contract is `connectors/base.py` (see `docs/contracts.md`).

## What each connector reads

| Connector | Locator | Reads | Allowlist |
| --- | --- | --- | --- |
| `files` | `file:/abs/path` | Files and folder listings | `files_roots` |
| `git` | `git:/abs/repo[@REV[:path] \| @A..B]` | Recent commits, one commit, a file at a revision, a diff | `git_repos` |
| `github` | `github:owner/repo[@REF[:path] \| @A..B \| /pull/N]` | Repo, commit, file, comparison, pull request | `github_repos` |
| `web` | `https://host/path` | Visible text of a page | `web_domains` (`example.com`, or `*.example.com` for subdomains) |
| `mcp:<server>` | `mcp:<server>/<tool>?arg=value` | Results of allowlisted MCP tools | `mcp_servers[].allowed_tools` |

`ConnectorSettings` (in `connectors/registry.py`) holds these allowlists. It stores the
*names* of secrets (an environment variable or keychain item), never the secrets themselves.
`build_registry(settings)` makes exactly the connectors the settings allow, and
`ConnectorRegistry.hosts_contacted()` lists every outside host any of them may reach, for the
"what leaves your machine" view.

## Read-only, enforced in code

- No connector has a method that writes. `ConnectorRegistry` refuses any connector with a
  write-like method name, and tests check every implementation.
- **Files**: paths are resolved (symlinks included) and must stay under an allowed root.
  Secret-looking files (`.env`, private keys, `.netrc`, credentials files...) and git
  internals are never read, even inside an allowed folder (folder names are matched
  without regard to case, as macOS file systems do). One rule (`files.is_secret_path`: a
  secret-looking name, or a `.git`, `.ssh`, `.gnupg`, `.aws`, `.docker` or `.kube` folder,
  anywhere in the path) applies to files, git and GitHub alike: such files are never read,
  listed, or shown in a diff or pull request, where only their names appear.
- **Git**: only plumbing reads run (`log`, `rev-parse`, `cat-file`, `ls-tree`, `diff`).
  Every call switches off what a repository's own config could make git run (fsmonitor,
  hooks, pager, external diff, textconv) and forbids network transports. Revisions that
  start with `-` or contain `..` are refused, so a locator cannot smuggle in an option.
  Paths in `git:` locators are relative to the repository root. When the allowed folder is
  a subfolder of a repository, every read (files, listings, logs, commits, diffs) is kept
  inside that subfolder, so allowing `~/dotfiles/notes` never opens the rest of `~/dotfiles`.
- **GitHub**: the HTTP layer has only GET. Use a fine-grained token with read-only Contents
  and Pull requests permissions. A classic token is accepted only if every scope it has is a
  known read-only one (`read:org`, `read:user`, `user:email` and the other `read:*` scopes);
  any other scope (`repo`, `user`, `project`, `gist`, `write:*`...) is refused unless
  `github_allow_write_scoped_token` is set.
- **Web**: HTTPS only, no IP-address URLs, no credentials in URLs; redirects are followed
  by hand and every hop must be allowlisted. Scripts, styles, comments, templates and
  elements hidden with `hidden`, `aria-hidden` or inline `display:none` are dropped, so
  text a person cannot see never reaches a model. A hidden element ends where a browser ends
  it, including elements whose end tag is optional (`<p hidden>x<p>Real` hides only `x`).
- **MCP**: a tool must be allowlisted; tool names that look like writes (`place_`,
  `submit_`, `create_`, `delete_`...) are refused even if allowlisted; tools the server marks
  `destructiveHint: true` or `readOnlyHint: false` are refused. The client offers the server
  no sampling, roots or elicitation, so a server cannot query QuestionMe's model, see the
  user's files or prompt the user. HTTP servers must use HTTPS (plain HTTP only on
  localhost); stdio servers get only `PATH`, `HOME`, `LANG`, the variables named in
  `env_passthrough`, fixed values in `env`, and secrets named in `env_secrets` (read from
  the keychain or environment and passed to that process only). `cwd` sets the folder the
  server starts in.

## Untrusted text

Every `FetchedItem` has `source.untrusted = True`, a `retrieved_at` time, the source's own
`as_of` when it states one, and a `content_hash` of the content exactly as fetched (big
content is cut, and marked `truncated`, but hashed whole, so the hash does not depend on
where it was cut; a web body is downloaded and hashed up to 50 MB at most, so a longer page's hash covers
its first 50 MB only, and a non-text
one is refused from its headers before any of it is read). Comparisons and pull requests that the GitHub API shortens are marked
`truncated` too. A repository overview (`git:/repo`, `github:owner/repo`) keeps its own
locator, separate from any one commit's. `connectors/untrusted.py` gives
downstream code three tools:

- `sanitize_text` removes hidden characters (bidirectional overrides, zero-width
  characters, Unicode tag characters, other control characters). Connectors apply it to all
  text they return.
- `scan_for_instructions` reports spans that read like instructions to an AI or a tool
  ("ignore previous instructions", "call the tool", "mark this resolved", `curl ... | sh`).
  A hit never changes trust; it is a signal worth reporting, because a source with a planted
  instruction is itself an integrity problem.
- `quote_untrusted` wraps text in an `<untrusted_data>` fence with a random id that the text
  cannot close, plus its source and dates. Prompts pair it with `UNTRUSTED_PREAMBLE`.

Fixtures with planted instructions live in `tests/fixtures/fake/injection/`; the tests check
they are kept as data, spotted, and never acted on (no extra tool call, no write).

## Typed targets

`to_locator(text)` (in `connectors/locators.py`) turns what a person types into a locator
the connectors read: `owner/repo` and GitHub links (repository, pull request, commit,
comparison, file) become `github:` locators, a folder holding `.git` becomes `git:`, other
existing files and folders become `file:`, and connector forms pass through unchanged. Call
it before storing a target, so the target's locator is one a connector can read. It only
maps forms; the allowlists still decide what is read.

## Snapshots

`snapshot_target(store, registry, target, locators)` reads the locators, saves a dated
`Snapshot` record through the store (one item per source: locator, hash and citation, with
`parent_id` pointing at the previous snapshot of the same target) and keeps each item's
content in a blob folder (`<data folder>/blobs/sha256/..`, files readable only by the
user), keyed by content hash and locator: the same bytes at two locators are kept apart, and
`BlobStore.get(snapshot_item)` returns the content with that snapshot's own citation. Both live in the data folder, never inside a git working tree. Sources
that fail are listed in the snapshot's summary, so a review knows what it could not see.
Reviews keep copies the same way: every item a review reads goes to `blobs/` under the
locator it asked for (after secrets are removed), and the review's log records its hash, so
`questionme replay <review id>` can serve exactly those reads again.
`SnapshotResult.changed` lists sources whose content changed since the last snapshot;
volatile response fields (such as Mingstreet's `generated_at`) are left out of the hash so
only real changes count.

## Mingstreet

`connectors/mingstreet.py` holds only public facts about the Mingstreet MCP server: the read
tools allowed by default (Sports tools, `get_trade_instructions` and anything that builds or
saves are left out), how its response envelope is read (`as_of` is the data's date, a
`TRIMMED` warning marks an item truncated, `generated_at` is volatile) and a starting read
plan per target kind:

| Target | Locator | Read first |
| --- | --- | --- |
| A page or desk, such as the bottom tracker | `mingstreet:feature/bottom-tracker` | `get_feature`, data health |
| A strategy engine | `mingstreet:engine/<id>` | engines comparison, that engine's own entry, data health |
| A Top Pick | `mingstreet:top_pick/<SYMBOL>` | the pick, the stock, the track record, event risk, data health |
| A stock | `mingstreet:stock/<SYMBOL>` | the stock, data health |
| A name in your open book | `mingstreet:position/<SYMBOL>` | its events ahead, its book exposure, its earnings setup, the event desk's card for it (the book's dollars per scenario, the desk's past calls), the stock, data health |

Use `resolve_read_plan(locator, registry.fetch)` for every target and pass its
`locators`, `prefetched` and `note` to `snapshot_target`. Mingstreet addresses an engine's
entry by position (`engines.<i>`), so for an engine it reads the comparison first, reads the
entry at the matching position, checks that entry's id, and hands back both reads so the
snapshot stores those same copies. If the server is down, the list comes back cut or oddly
shaped, or the entry's id no longer matches, it falls back to the base reads with a note (the
snapshot then records it); a refused read, or an id a complete list does not contain, is
raised. `read_plan` alone refuses engine targets. The plan is where a review starts, not a ceiling. Connection details (URL or a local bridge
command, and the name of the secret holding the token) go in the user's settings or the
private companion repository, never here. Public tests use a fake server with the same
envelope (`tests/fake_mingstreet.py`); real Mingstreet calls belong only in the private
repository's tests or manual runs.
