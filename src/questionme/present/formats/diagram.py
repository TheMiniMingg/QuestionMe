"""Diagram of a flow or of system components, with the step or link in question marked.

A diagram has no data to look up: its structure is drawn by the model from cited
evidence. So it must cite evidence from this review, its labels are screened like the
question's own text (no instructions, no copied fetched text, no numbers that the evidence
does not show), and every view says it was drawn by the model.
"""

from __future__ import annotations

import html
import re
from typing import Any, Literal

from pydantic import Field

from questionme.i18n import N_, list_sep, tr
from questionme.present import style
from questionme.present.data import DataSources, PresentationError
from questionme.present.formats.base import (
    FormatHandler,
    RequestModel,
    Resolved,
    SpecModel,
    register,
)

MAX_NODES = 14
MAX_EDGES = 24
_ID = re.compile(r"^[A-Za-z0-9_\-]{1,30}$")

NodeKind = Literal["step", "data", "system", "decision", "person"]


class NodeRequest(RequestModel):
    id: str
    label: str = Field(min_length=1, max_length=60)
    kind: NodeKind = "step"


class EdgeRequest(RequestModel):
    source: str = Field(alias="from")
    target: str = Field(alias="to")
    label: str = Field(default="", max_length=40)


class DiagramRequest(RequestModel):
    nodes: list[NodeRequest] = Field(min_length=2, max_length=MAX_NODES)
    edges: list[EdgeRequest] = Field(default_factory=list, max_length=MAX_EDGES)
    highlight: list[str] = Field(min_length=1, max_length=6)
    """Node ids, or ``from->to`` for an edge."""
    evidence_ids: list[str] = Field(min_length=1)


class DiagramNode(SpecModel):
    id: str
    label: str
    kind: NodeKind
    layer: int
    slot: int
    marked: bool


class DiagramEdge(SpecModel):
    source: str
    target: str
    label: str
    marked: bool


class DiagramSpec(SpecModel):
    nodes: list[DiagramNode]
    edges: list[DiagramEdge]
    drawn_by: str = N_("model, from cited evidence")


def _layers(ids: list[str], edges: list[tuple[str, str]]) -> dict[str, int]:
    """Longest-path layering left to right; cycles are broken by input order."""
    order = {n: i for i, n in enumerate(ids)}
    forward = [(a, b) for a, b in edges if a != b and order[a] < order[b]]
    backward = [(b, a) for a, b in edges if a != b and order[a] > order[b]]
    layer = dict.fromkeys(ids, 0)
    for _ in range(len(ids)):
        changed = False
        for a, b in forward + [(x, y) for x, y in backward if order[x] < order[y]]:
            if layer[b] < layer[a] + 1:
                layer[b] = layer[a] + 1
                changed = True
        if not changed:
            break
    # Pull a node right, next to the nearest node it feeds (sources start late).
    succ: dict[str, list[str]] = {n: [] for n in ids}
    for a, b in forward:
        succ[a].append(b)
    for n in sorted(ids, key=lambda x: -layer[x]):
        if succ[n]:
            layer[n] = max(layer[n], min(layer[t] for t in succ[n]) - 1)
    return layer


class DiagramHandler(FormatHandler):
    name = "diagram"
    label = "Diagram"
    when = (
        "The question is about how parts connect: a data flow, a pipeline step, which "
        "component feeds which, where a decision or handoff happens."
    )
    request_help = (
        '{"nodes": [{"id": short id, "label": str, "kind": "step"|"data"|"system"|"decision"|'
        '"person"}] (2 to 14), "edges": [{"from": id, "to": id, "label": str}], "highlight": '
        '[node id or "from->to"] (1 to 6), "evidence_ids": [evidence ids it is drawn from]}. '
        "Labels are plain words from the evidence; no numbers it does not show."
    )
    request_model = DiagramRequest
    spec_model = DiagramSpec
    figsize = (9.0, 4.4)

    def resolve(self, request: Any, data: DataSources) -> Resolved:
        req: DiagramRequest = request
        known = {e.id for e in data.evidence}
        cited = [e for e in req.evidence_ids if e in known]
        if not cited:
            raise PresentationError("a diagram must cite evidence from this review")
        ids = [n.id for n in req.nodes]
        if len(set(ids)) != len(ids) or not all(_ID.match(i) for i in ids):
            raise PresentationError("node ids must be unique short ids")
        edges = []
        for e in req.edges:
            if e.source not in ids or e.target not in ids:
                raise PresentationError(f"edge {e.source}->{e.target} names an unknown node")
            edges.append((e.source, e.target))
        marks = set(req.highlight)
        edge_keys = {f"{a}->{b}" for a, b in edges}
        unknown = [m for m in marks if m not in ids and m not in edge_keys]
        if unknown:
            raise PresentationError(f"highlight names unknown node or edge {unknown[0]!r}")
        layer = _layers(ids, edges)
        slots: dict[int, int] = {}
        nodes: list[DiagramNode] = []
        for n in req.nodes:
            lyr = layer[n.id]
            slot = slots.get(lyr, 0)
            slots[lyr] = slot + 1
            nodes.append(
                DiagramNode(
                    id=n.id,
                    label=n.label,
                    kind=n.kind,
                    layer=lyr,
                    slot=slot,
                    marked=n.id in marks,
                )
            )
        spec = DiagramSpec(
            nodes=nodes,
            edges=[
                DiagramEdge(
                    source=e.source,
                    target=e.target,
                    label=e.label,
                    marked=f"{e.source}->{e.target}" in marks,
                )
                for e in req.edges
            ],
        )
        return Resolved(spec=spec, refs=[], evidence_ids=cited)

    def describe(self, spec: Any) -> str:
        s: DiagramSpec = spec
        label = {n.id: n.label for n in s.nodes}
        lines = [
            tr(
                "Diagram ({drawn_by}) of {count} parts:",
                drawn_by=tr(s.drawn_by),
                count=len(s.nodes),
            )
        ]
        for e in s.edges:
            arrow = f"{label[e.source]} -> {label[e.target]}" + (
                tr(" ({detail})", detail=e.label) if e.label else ""
            )
            lines.append(f"{'>> ' if e.marked else '   '}{arrow}")
        lonely = {n.id for n in s.nodes} - {e.source for e in s.edges} - {e.target for e in s.edges}
        for n in s.nodes:
            if n.id in lonely:
                lines.append(f"{'>> ' if n.marked else '   '}{n.label}")
        marked = [n.label for n in s.nodes if n.marked]
        if marked:
            lines.append(tr("Marked: {items}.", items=list_sep().join(marked)))
        return "\n".join(lines)

    def model_texts(self, spec: Any) -> list[str]:
        s: DiagramSpec = spec
        return [*(n.label for n in s.nodes), *(e.label for e in s.edges)]

    def size(self, spec: Any) -> tuple[float, float]:
        s: DiagramSpec = spec
        layers = max(n.layer for n in s.nodes) + 1
        depth = max(n.slot for n in s.nodes) + 1
        return (min(14.0, 1.0 + 2.4 * layers), min(9.0, 1.2 + 1.1 * depth))

    def _positions(self, s: DiagramSpec) -> dict[str, tuple[float, float]]:
        per_layer: dict[int, int] = {}
        for n in s.nodes:
            per_layer[n.layer] = per_layer.get(n.layer, 0) + 1
        return {n.id: (float(n.layer), (per_layer[n.layer] - 1) / 2 - n.slot) for n in s.nodes}

    def draw(self, spec: Any, fig: Any) -> None:
        s: DiagramSpec = spec
        ax = fig.add_subplot(111)
        ax.axis("off")
        pos = self._positions(s)
        shapes = {"decision": "round4,pad=0.4", "data": "round,pad=0.35"}
        for e in s.edges:
            (x0, y0), (x1, y1) = pos[e.source], pos[e.target]
            color = style.MARK if e.marked else style.TEXT_2
            ax.annotate(
                "",
                xy=(x1, y1),
                xytext=(x0, y0),
                arrowprops={
                    "arrowstyle": "-|>",
                    "color": color,
                    "linewidth": 2.2 if e.marked else 1.2,
                    "shrinkA": 34,
                    "shrinkB": 34,
                    "connectionstyle": "arc3,rad=0.0" if x1 > x0 else "arc3,rad=0.35",
                },
                zorder=1,
            )
            if e.label:
                ax.text(
                    x0 + (x1 - x0) * 0.5,
                    y0 + (y1 - y0) * 0.5 + 0.14,
                    style.short(e.label, 24),
                    ha="center",
                    fontsize=8,
                    color=style.TEXT if e.marked else style.TEXT_2,
                    fontweight="bold" if e.marked else "normal",
                )
        for n in s.nodes:
            x, y = pos[n.id]
            ax.text(
                x,
                y,
                style.short(n.label, 28).replace(" ", "\n", 1) if len(n.label) > 16 else n.label,
                ha="center",
                va="center",
                fontsize=9,
                color=style.TEXT,
                fontweight="bold" if n.marked else "normal",
                bbox={
                    "boxstyle": shapes.get(n.kind, "round,pad=0.5"),
                    "fc": style.MARK_FILL if n.marked else style.NEUTRAL_FILL,
                    "ec": style.MARK if n.marked else style.GRID,
                    "linewidth": 2 if n.marked else 1,
                },
                zorder=3,
            )
        xs = [p[0] for p in pos.values()]
        ys = [p[1] for p in pos.values()]
        ax.set_xlim(min(xs) - 0.6, max(xs) + 0.6)
        ax.set_ylim(min(ys) - 0.8, max(ys) + 0.8)
        ax.text(
            0.0,
            0.0,
            tr("Drawn by the {drawn_by}", drawn_by=tr(s.drawn_by)),
            transform=ax.transAxes,
            fontsize=7.5,
            color=style.TEXT_2,
        )

    def html(self, spec: Any) -> str | None:
        return None

    @staticmethod
    def escape(text: str) -> str:
        return html.escape(text)


register(DiagramHandler())
