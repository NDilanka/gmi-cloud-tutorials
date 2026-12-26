"""Narrow Mermaid check for model output. Only a flowchart header, quoted boxes, and arrows, optionally with quoted arrow text, are accepted. Anything else is refused before the diagram is compared or saved. Nothing is rendered, fetched or run."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

HEADERS = ("flowchart TD", "flowchart LR")
MAX_LINES = 80
MAX_NODES = 25
MAX_EDGES = 40
MAX_NODE_TEXT = 40
MAX_EDGE_TEXT = 20
NODE = re.compile(r'^(N\d{1,2})\["([^"]*)"\]$')
EDGE = re.compile(r"^(N\d{1,2}) --> (N\d{1,2})$")
LABELED_EDGE = re.compile(r'^(N\d{1,2}) -- "([^"]*)" --> (N\d{1,2})$')
TEXT = re.compile(r"^[A-Za-z0-9 .,?!'&()/+-]+$")
# Statements that would bind clicks, styles, links or subgraphs. They are named in the refusal.
FORBIDDEN_STATEMENTS = frozenset({
    "click", "call", "href", "style", "classdef", "class", "linkstyle", "subgraph", "end", "direction", "init",
    "accTitle", "accDescr",
})


class MermaidError(ValueError):
    """A reply that must not be compared or saved. code says why."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    label: str | None


@dataclass
class Diagram:
    direction: str
    nodes: dict[str, str] = field(default_factory=dict)
    edges: list[Edge] = field(default_factory=list)


def strip_fence(text: str) -> str:
    """Removes one code fence around the whole reply, and nothing else."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").strip().split("\n")
    if lines and lines[0].strip().startswith("```"):
        lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
    return "\n".join(line.rstrip() for line in lines).strip("\n")


def check(text: str) -> Diagram:
    body = strip_fence(text)
    if not body:
        raise MermaidError("empty", "the reply has no Mermaid text")
    lines = body.split("\n")
    if len(lines) > MAX_LINES:
        raise MermaidError("too_long", f"{len(lines)} lines, the limit is {MAX_LINES}")
    header = lines[0].strip()
    if header not in HEADERS:
        raise MermaidError("bad_header", f"the first line must be flowchart TD or flowchart LR, got {header[:40]!r}")
    diagram = Diagram(direction=header.split()[1])
    for number, raw in enumerate(lines[1:], start=2):
        line = raw.strip()
        if not line:
            raise MermaidError("bad_syntax", f"line {number} is blank")
        word = line.split()[0].lower().rstrip(":")
        if line.startswith("%%") or word in {w.lower() for w in FORBIDDEN_STATEMENTS}:
            raise MermaidError("forbidden_content", f"line {number} starts with {word!r}")
        node = NODE.match(line)
        if node:
            _add_node(diagram, node.group(1), node.group(2), number)
            continue
        labeled = LABELED_EDGE.match(line)
        if labeled:
            _add_edge(diagram, labeled.group(1), labeled.group(3), labeled.group(2), number)
            continue
        plain = EDGE.match(line)
        if plain:
            _add_edge(diagram, plain.group(1), plain.group(2), None, number)
            continue
        raise MermaidError("bad_syntax", f"line {number} is not a box or an arrow: {line[:60]!r}")
    if not diagram.nodes:
        raise MermaidError("no_nodes", "the diagram has no boxes")
    return diagram


def _add_node(diagram: Diagram, node_id: str, text: str, number: int) -> None:
    text = text.strip()
    if node_id in diagram.nodes:
        raise MermaidError("duplicate_node", f"line {number} defines {node_id} again")
    if len(diagram.nodes) >= MAX_NODES:
        raise MermaidError("too_many", f"more than {MAX_NODES} boxes")
    if not text or len(text) > MAX_NODE_TEXT or not TEXT.match(text):
        raise MermaidError("bad_text", f"line {number} box text must be 1 to {MAX_NODE_TEXT} plain characters")
    diagram.nodes[node_id] = text


def _add_edge(diagram: Diagram, source: str, target: str, label: str | None, number: int) -> None:
    for node_id in (source, target):
        if node_id not in diagram.nodes:
            raise MermaidError("undefined_node", f"line {number} uses {node_id} before it is defined")
    if source == target:
        raise MermaidError("self_loop", f"line {number} points a box at itself")
    if label is not None:
        label = label.strip()
        if not label or len(label) > MAX_EDGE_TEXT or not TEXT.match(label):
            raise MermaidError("bad_text", f"line {number} arrow text must be 1 to {MAX_EDGE_TEXT} plain characters")
    if len(diagram.edges) >= MAX_EDGES:
        raise MermaidError("too_many", f"more than {MAX_EDGES} arrows")
    edge = Edge(source, target, label)
    if edge in diagram.edges:
        raise MermaidError("duplicate_edge", f"line {number} repeats an arrow")
    diagram.edges.append(edge)


def render(diagram: Diagram) -> str:
    """The saved form: one line per box or arrow, in the order the reply gave them."""
    lines = [f"flowchart {diagram.direction}"]
    for node_id, text in diagram.nodes.items():
        lines.append(f'  {node_id}["{text}"]')
    for edge in diagram.edges:
        if edge.label is None:
            lines.append(f"  {edge.source} --> {edge.target}")
        else:
            lines.append(f'  {edge.source} -- "{edge.label}" --> {edge.target}')
    return "\n".join(lines) + "\n"
