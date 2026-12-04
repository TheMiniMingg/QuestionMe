"""Wave 2 packs: every claim rests on at least two independent sources (docs/audits/packs-wave2.md).

The user's rule for the knowledge packs: a claim needs two or more sources that agree and
that do not share an author (a chain of shared co-authors counts as one research group).
Knowledge bullets and checks that still rest on one source group are listed below with the
reason, so each gap is visible and a stale entry fails the test once the gap is closed.
"""

from __future__ import annotations

from questionme.packs.loader import (
    Pack,
    builtin_pack_dirs,
    independent_sources,
    load_packs,
    under_corroborated,
)

PACKS = {p.id: p for p in load_packs(builtin_pack_dirs())}
WAVE2 = sorted(p.id for p in PACKS.values() if p.wave == 2)


def _with_dependencies(pids: list[str]) -> list[Pack]:
    seen: dict[str, Pack] = {}
    stack = list(pids)
    while stack:
        pid = stack.pop()
        if pid in seen:
            continue
        seen[pid] = PACKS[pid]
        stack.extend(PACKS[pid].depends_on)
    return list(seen.values())


#: Knowledge bullets still resting on one source group: (pack, file, start of the bullet) -> why.
#: Each was softened to what the one group (or the arithmetic) supports; see the audit log.
SINGLE_GROUP_CLAIMS: dict[tuple[str, str, str], str] = {}

#: Checks whose cited sources form one group: check id -> why.
SINGLE_GROUP_CHECKS: dict[str, str] = {}


def _matches(entry: tuple[str, str, str], gap: tuple[str, str, str]) -> bool:
    return entry[0] == gap[0] and entry[1] == gap[1] and gap[2].startswith(entry[2])


def test_wave2_knowledge_claims_cite_two_independent_sources() -> None:
    wave2 = set(WAVE2)
    gaps = [g for g in under_corroborated(_with_dependencies(WAVE2)) if g[0] in wave2]
    unexplained = [g for g in gaps if not any(_matches(e, g) for e in SINGLE_GROUP_CLAIMS)]
    assert unexplained == [], "claims with fewer than two independent sources:\n" + "\n".join(
        f"{pid} {path}: {text[:90]}" for pid, path, text in unexplained
    )
    stale = [e for e in SINGLE_GROUP_CLAIMS if not any(_matches(e, g) for g in gaps)]
    assert stale == [], f"allow-list entries no longer needed (or reworded): {stale}"


def test_wave2_checks_cite_two_independent_sources() -> None:
    gaps = []
    for pid in WAVE2:
        pooled = {}
        for p in _with_dependencies([pid]):
            pooled.update(p.sources)
        for check in PACKS[pid].checks():
            if independent_sources(check.sources, pooled) < 2:
                gaps.append(check.id)
    assert sorted(set(gaps) - set(SINGLE_GROUP_CHECKS)) == []
    assert sorted(set(SINGLE_GROUP_CHECKS) - set(gaps)) == []


def test_every_allow_list_entry_gives_a_reason() -> None:
    for reason in [*SINGLE_GROUP_CLAIMS.values(), *SINGLE_GROUP_CHECKS.values()]:
        assert len(reason) > 20
