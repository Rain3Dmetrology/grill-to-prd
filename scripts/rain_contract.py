"""Shared rain-1 structural checks. Data only, no execution or compliance verdict."""
from graphlib import CycleError, TopologicalSorter
from hashlib import sha256
import json
from pathlib import Path
import re

SCHEMA = Path(__file__).resolve().parents[1] / "templates/rain-1.schema.json"


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate_field")
    return result


def shape(value, rule, path):
    """Interpret only the keywords of the pinned local schema."""
    if "const" in rule:
        if value != rule["const"]:
            raise ValueError(path + ":const")
    elif rule["type"] == "object":
        if not isinstance(value, dict):
            raise ValueError(path + ":object")
        if set(value) - rule["properties"].keys():
            raise ValueError(path + ":unknown_field")
        for key in rule["required"]:
            if key not in value:
                raise ValueError(path + "/" + key + ":missing")
            shape(value[key], rule["properties"][key], path + "/" + key)
    elif rule["type"] == "array":
        if not isinstance(value, list) or len(value) < rule["minItems"]:
            raise ValueError(path + ":array")
        for i, item in enumerate(value):
            shape(item, rule["items"], f"{path}/{i}")
    elif rule["type"] == "string":
        if not isinstance(value, str) or not re.search(rule["pattern"], value):
            raise ValueError(path + ":string")
    else:
        raise ValueError("unsupported_schema")


def parse(doc):
    if not isinstance(doc, dict) or doc.get("version") != "rain-1":
        raise ValueError("version:expected_rain_1")
    raw = SCHEMA.read_bytes()
    if sha256(raw).hexdigest() != "a1100b20fbb0d0fbfaeac01ec28959c8e239ac6339f75507528992ead6306c79":
        raise ValueError("schema_changed")
    rules = json.loads(raw)["oneOf"]
    shape(doc, rules[int(doc.get("mode") == "pipeline")], "root")
    nodes = doc.get("nodes", [])
    used = set()
    for group in ("gates", "nodes"):
        for i, row in enumerate(doc.get(group, [])):
            key = row["id"]
            if key in used or key.strip() != key or not key.isprintable():
                raise ValueError(f"root/{group}/{i}/id:duplicate_or_invalid")
            used.add(key)
    by_id = {node["id"]: node for node in nodes}
    edges = []
    for i, node in enumerate(nodes):
        field = f"root/nodes/{i}/needs"
        if len(set(node["needs"])) != len(node["needs"]):
            raise ValueError(field + ":duplicate")
        for src in node["needs"]:
            if src not in by_id:
                raise ValueError(field + ":missing_node")
            if by_id[src]["output"] != node["input"]:
                raise ValueError(f"root/nodes/{i}/input:type_mismatch")
            edges.append({"from":src, "to":node["id"], "type":"depends_on"})
    try:
        order = list(TopologicalSorter({n["id"]: n["needs"] for n in nodes}).static_order())
    except CycleError:
        raise ValueError("root/nodes:cycle") from None
    canonical = json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()
    return dict(mode=doc["mode"], order=order, gates=doc["gates"], edges=edges,
                contract_sha256=sha256(canonical).hexdigest(), executed=False)


def read(path):
    path = Path(path)
    try:
        raw = path.read_text(encoding="utf-8")
        if path.suffix.lower() == ".md":
            lines = raw.splitlines()
            fences = [(i, line.strip()) for i, line in enumerate(lines)
                      if line.lstrip().startswith(("~~~", chr(96)*3))]
            if [label for _, label in fences] != ["~~~json", "~~~"]:
                raise ValueError("expected_one_json_block")
            raw = "\n".join(lines[fences[0][0]+1:fences[1][0]])
        elif path.suffix.lower() != ".json":
            raise ValueError("unsupported_extension")
        result = parse(json.loads(raw, object_pairs_hook=unique))
        return dict(verdict="PASS", **result)
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as error:
        reason = type(error).__name__
    except ValueError as error:
        reason = str(error)
    return dict(verdict="FAIL", executed=False, error=reason)
