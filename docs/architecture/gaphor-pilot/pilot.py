#!/usr/bin/env python3
"""Bounded Gaphor information pilot; Python standard library only.

The .gaphor model owns pilot architecture after bootstrapping. This utility reads
native XML for queries and previews. It is NOT a Gaphor runtime or native exporter.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import textwrap
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
MODEL = HERE / "rover-perception.gaphor"
NS = {"m": "https://gaphor.org/model", "Core": "https://gaphor.org/modelinglanguage/Core",
      "UML": "https://gaphor.org/modelinglanguage/UML", "SysML": "https://gaphor.org/modelinglanguage/SysML"}
NAMESPACE = uuid.UUID("e2ef25c8-ffad-4a89-809d-4800e0148d04")
for prefix, uri in NS.items():
    ET.register_namespace("" if prefix == "m" else prefix, uri)


def uid(key):
    return str(uuid.uuid5(NAMESPACE, key))


def q(tag, ns="m"):
    return f"{{{NS[ns]}}}{tag}"


def value(el, name, val):
    ET.SubElement(ET.SubElement(el, q(name)), q("val")).text = str(val)


def refs(el, name, ids, many=False):
    if not ids:
        return
    node = ET.SubElement(el, q(name))
    if many:
        node = ET.SubElement(node, q("reflist"))
    for ident in ids:
        ET.SubElement(node, q("ref"), {"refid": ident})


def val(el, name):
    return el.findtext(f"m:{name}/m:val", default="", namespaces=NS)


def refids(el, name):
    return [e.attrib["refid"] for e in el.findall(f"m:{name}//m:ref", NS)]


def eid(el):
    # XML default namespaces do not apply to attributes. Accept either spelling
    # so native saves using an explicit model prefix also remain readable.
    return el.get("id", el.get(q("id")))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bootstrap():
    if MODEL.exists():
        raise SystemExit("Model exists; refusing to overwrite architecture edits.")
    seed = json.loads((HERE / "bootstrap.json").read_text())
    root = ET.Element(q("gaphor"), {q("version"): "4", q("gaphor-version"): "3.4.0"})
    model = ET.SubElement(root, q("model"))
    elements = {}

    def element(key, cls, ns="UML"):
        el = ET.SubElement(model, q(cls, ns), {q("id"): uid(key)})
        elements[key] = el
        return el

    element("stylesheet", "StyleSheet", "Core")
    package = element("pilot-package", "Package")
    value(package, "name", "Rover architecture and portable perception pilot")
    value(package, "note", json.dumps(seed["scope"], indent=2))
    for n in seed["nodes"]:
        cls = "Requirement" if n["kind"] == "requirement" else "Block"
        el = element(n["id"], cls, "SysML")
        value(el, "name", n["name"])
        value(el, "note", json.dumps(n, ensure_ascii=False, indent=2))
        refs(el, "package", [uid("pilot-package")])
        if cls == "Requirement":
            value(el, "externalId", n["id"])
            value(el, "text", n["description"])
    for e in seed["edges"]:
        el = element(e["id"], "Dependency")
        value(el, "name", e["label"])
        value(el, "note", json.dumps(e, ensure_ascii=False, indent=2))
        refs(el, "client", [uid(e["from"])], many=True)
        refs(el, "supplier", [uid(e["to"])], many=True)
        refs(el, "owningPackage", [uid("pilot-package")])

    presentations = {}
    for d in seed["views"]:
        diagram = element(d["id"], "BlockDefinitionDiagram", "SysML")
        value(diagram, "name", d["title"])
        value(diagram, "note", json.dumps({"id": d["id"], "description": d["description"]}))
        refs(diagram, "element", [uid("pilot-package")])
        items = {}
        for key, box in d["boxes"].items():
            n = next(n for n in seed["nodes"] if n["id"] == key)
            itemkey = f"{d['id']}:{key}"
            item = element(itemkey, "RequirementItem" if n["kind"] == "requirement" else "BlockItem", "SysML")
            x, y, w, h = box
            value(item, "matrix", (1.0, 0.0, 0.0, 1.0, float(x), float(y)))
            value(item, "top-left", (0.0, 0.0))
            value(item, "width", w)
            value(item, "height", h)
            refs(item, "diagram", [uid(d["id"])])
            refs(item, "subject", [uid(key)])
            items[key] = itemkey
            presentations.setdefault(key, []).append(uid(itemkey))
        for edge_id in d.get("edges", []):
            e = next(e for e in seed["edges"] if e["id"] == edge_id)
            a, b = d["boxes"][e["from"]], d["boxes"][e["to"]]
            # Gaphor dependency head is supplier (to), tail is client (from).
            bx, by = b[0] + b[2] / 2, b[1] + b[3] / 2
            ax, ay = a[0] + a[2] / 2, a[1] + a[3] / 2
            itemkey = f"{d['id']}:{edge_id}"
            item = element(itemkey, "DependencyItem")
            value(item, "matrix", (1.0, 0.0, 0.0, 1.0, 0.0, 0.0))
            value(item, "points", [(bx, by), (ax, ay)])
            value(item, "orthogonal", 0)
            value(item, "horizontal", 0)
            refs(item, "subject", [uid(edge_id)])
            refs(item, "diagram", [uid(d["id"])])
            refs(item, "head-connection", [uid(items[e["to"]])])
            refs(item, "tail-connection", [uid(items[e["from"]])])
            presentations.setdefault(edge_id, []).append(uid(itemkey))
        refs(diagram, "ownedPresentation", [e.attrib[q("id")] for k, e in elements.items() if k.startswith(d["id"] + ":")], many=True)
    for key, ids in presentations.items():
        refs(elements[key], "presentation", ids, many=True)
    refs(package, "packagedElement", [uid(n["id"]) for n in seed["nodes"]] + [uid(e["id"]) for e in seed["edges"]], many=True)
    refs(package, "ownedDiagram", [uid(d["id"]) for d in seed["views"]], many=True)
    ET.indent(root)
    ET.ElementTree(root).write(MODEL, encoding="utf-8", xml_declaration=True)
    return read_model()


def read_model(path=MODEL):
    root = ET.parse(path).getroot()
    nodes, edges, views = {}, [], []
    by_id = {eid(e): e for e in root.find("m:model", NS)}
    for ident, el in by_id.items():
        note = val(el, "note")
        if not note:
            continue
        data = json.loads(note)
        if "from" in data:
            data["from_native"] = refids(el, "client")[0]
            data["to_native"] = refids(el, "supplier")[0]
            data["label"] = val(el, "name")
            edges.append(data)
        elif "kind" in data and "id" in data:
            data["name"] = val(el, "name")  # Native model edits take precedence.
            if el.tag == q("Requirement", "SysML"):
                data["description"] = val(el, "text")
            data["native_id"] = ident
            nodes[data["id"]] = data
        elif "description" in data and "id" in data:
            data["name"] = val(el, "name")
            data["native_id"] = ident
            data["items"] = [by_id[x] for x in refids(el, "ownedPresentation")]
            views.append(data)
    lookup = {n["native_id"]: key for key, n in nodes.items()}
    for e in edges:
        e["from"], e["to"] = lookup[e["from_native"]], lookup[e["to_native"]]
    return root, nodes, edges, views


def query(data, ident=None):
    _, nodes, edges, _ = data
    if ident is None:
        return [n for n in nodes.values() if n["kind"] == "requirement" and n.get("verification") != "passed"]
    if ident not in nodes:
        raise SystemExit(f"Unknown project ID: {ident}")
    incoming = [e for e in edges if e["to"] == ident]
    outgoing = [e for e in edges if e["from"] == ident]
    impacted, frontier = set(), [ident]
    while frontier:
        item = frontier.pop()
        for e in edges:
            if e["to"] == item and e.get("impact", False) and e["from"] not in impacted and e["from"] != ident:
                impacted.add(e["from"])
                frontier.append(e["from"])
    return {"component": nodes[ident], "incoming": incoming, "outgoing": outgoing,
            "potential_review_scope": [{"id": x, "name": nodes[x]["name"]} for x in sorted(impacted)],
            "limitation": "Recorded dependencies identify review candidates, not automatic engineering changes."}


def render(data):
    """Small SVG previews from native model references, not native Gaphor exports."""
    import ast
    _, nodes, _, views = data
    names = {n["native_id"]: n for n in nodes.values()}
    out = HERE / "previews"
    out.mkdir(exist_ok=True)
    for d in views:
        boxes = {}
        for el in d["items"]:
            subjects = refids(el, "subject")
            if not subjects or subjects[0] not in names:
                continue
            matrix = ast.literal_eval(val(el, "matrix"))
            boxes[subjects[0]] = (matrix[4], matrix[5], float(val(el, "width")), float(val(el, "height")))
        width = max(x + w for x, y, w, h in boxes.values()) + 60
        height = max(y + h for x, y, w, h in boxes.values()) + 80
        svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
               '<defs><marker id="arrow" markerWidth="9" markerHeight="9" refX="8" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8" fill="none" stroke="#607189"/></marker></defs>',
               '<rect width="100%" height="100%" fill="#f5f7fb"/>',
               f'<text x="30" y="34" font-family="sans-serif" font-size="23" fill="#14243b">{escape(d["name"])}</text>',
               '<text x="30" y="58" font-family="sans-serif" font-size="13" fill="#52627a">Architecture pilot · proposed relationships · not physical validation · preview from native XML</text>']
        for el in d["items"]:
            if not el.tag.endswith("DependencyItem"):
                continue
            pts = ast.literal_eval(val(el, "points"))
            (bx, by), (ax, ay) = pts
            # Ends meet box boundaries rather than hiding under the cards.
            def boundary(cx, cy, tx, ty, box):
                dx, dy = tx - cx, ty - cy
                scale = min(box[2] / 2 / abs(dx) if dx else float("inf"), box[3] / 2 / abs(dy) if dy else float("inf"))
                return cx + dx * scale, cy + dy * scale
            sub = refids(el, "subject")[0]
            rel = next(e for e in data[2] if uid(e["id"]) == sub)
            a, b = boxes[nodes[rel["from"]]["native_id"]], boxes[nodes[rel["to"]]["native_id"]]
            ax, ay = boundary(ax, ay, bx, by, a)
            bx, by = boundary(bx, by, ax, ay, b)
            svg.append(f'<path d="M{ax},{ay} L{bx},{by}" fill="none" stroke="#7a8aa0" stroke-width="1.5" marker-end="url(#arrow)"/>')
        for ident, (x, y, w, h) in boxes.items():
            n = names[ident]
            color = "#b35821" if n.get("status") in ("unresolved", "proposed", "planned") else "#176b64"
            svg += [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="white" stroke="#cad3df"/>',
                    f'<rect x="{x}" y="{y}" width="5" height="{h}" rx="2" fill="{color}"/>']
            lines = [n["id"], *textwrap.wrap(n["name"], max(18, int(w / 8))), n.get("status", "recorded")]
            for i, line in enumerate(lines):
                svg.append(f'<text x="{x+14}" y="{y+23+i*20}" font-family="sans-serif" font-size="{11 if i==0 else 14}" fill="{color if i in (0,len(lines)-1) else "#14243b"}">{escape(line)}</text>')
        svg.append('</svg>')
        (out / f'{d["id"]}.svg').write_text("\n".join(svg))


def check(data):
    root, nodes, edges, views = data
    checks = []
    def require(name, result):
        if not result:
            raise AssertionError(name)
        checks.append({"check": name, "result": "pass"})
    elements = list(root.find("m:model", NS))
    ids = [eid(e) for e in elements]
    require("unique native identities", len(ids) == len(set(ids)))
    require("all native references resolve", all(r.attrib["refid"] in ids for r in root.iter(q("ref"))))
    node_records = [json.loads(val(e, "note")) for e in elements if val(e, "note")]
    node_records = [n for n in node_records if "kind" in n and "from" not in n]
    require("unique project identities", len(nodes) == len(node_records))
    require("bounded pilot", len(nodes) <= 80 and len(views) <= 8)
    require("all recorded architecture nodes appear in a view", all(any(n["native_id"] in refids(item, "subject") for d in views for item in d["items"]) for n in nodes.values()))
    baseline = json.loads((HERE / "bootstrap.json").read_text())
    require("four existing systems and seven subsystems preserved", all(n["id"] in nodes for n in baseline["nodes"] if n["kind"] in ("system", "subsystem", "product")) and len([n for n in nodes.values() if n["kind"] == "system"]) == 4 and len([n for n in nodes.values() if n["kind"] == "subsystem"]) == 7)
    require("source IDs and local references resolve", all(s in nodes or (HERE / s).is_file() or (REPO / s).is_file() for n in nodes.values() for s in n.get("sources", [])))
    require("pilot requirements remain unverified", all(n.get("verification") == "pending" for n in nodes.values() if n["kind"] == "requirement"))
    require("Pi selection fixed", nodes["PER-COMP-PI"]["selection"] == "user-selected Raspberry Pi Zero 2 W")
    require("unlimited power and external hotspot scoped", nodes["PER-EXT-POWER"]["scope"] == "external test fixture" and nodes["PER-EXT-HOTSPOT"]["scope"] == "external test fixture")
    uses = sum(refids(e, "subject") == [nodes["PER-COMP-PI"]["native_id"]] for d in views for e in d["items"])
    require("Pi reused across at least three views", uses >= 3)
    for source in baseline["scope"]["local_inputs"]:
        require("unchanged authority: " + source["path"], digest(REPO / source["path"]) == source["sha256"])
    # Test identity-preserving rename and XML serialization, without claiming GUI behavior.
    renamed = copy.deepcopy(root)
    target = next(e for e in renamed.find("m:model", NS) if eid(e) == nodes["PER-COMP-PI"]["native_id"])
    target.find("m:name/m:val", NS).text = "Rename probe"
    reparsed = ET.fromstring(ET.tostring(renamed))
    matches = [e for e in reparsed.find("m:model", NS) if eid(e) == eid(target)]
    require("XML round-trip retains renamed shared identity", len(matches) == 1 and val(matches[0], "name") == "Rename probe")
    impact = {n["id"] for n in query(data, "PER-COMP-CAMERA")["potential_review_scope"]}
    require("camera review query reaches carrier and capture requirement", {"PER-MOD-CAMERA", "PER-REQ-CAPTURE"}.issubset(impact))
    return {"scope": "stdlib native-XML and information integrity checks; not Gaphor application validation", "checks": checks,
            "semantic_nodes": len(nodes), "relationships": len(edges), "views": len(views),
            "gaphor_application_open_save_export": "pending: resource admission denied",
            "hardware_perception_validation": "not executed"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["bootstrap", "check", "preview", "query", "unverified"])
    parser.add_argument("id", nargs="?")
    args = parser.parse_args()
    data = bootstrap() if args.command == "bootstrap" else read_model()
    if args.command == "query":
        result = query(data, args.id)
    elif args.command == "unverified":
        result = query(data)
    else:
        result = check(data)
        if args.command in ("bootstrap", "preview"):
            render(data)
        (HERE / "verification.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
