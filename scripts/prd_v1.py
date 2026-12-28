"""Read-only projection of PRD schema 1.0. No scoring or execution."""
from graphlib import CycleError, TopologicalSorter
import hashlib
import json
from pathlib import Path

SCHEMA = Path(__file__).resolve().parents[1] / "templates" / "prd-schema.json"
SHA256 = "d91c17bc634614324600edfd1257218f357e0db38d612543fc975aef60671429"
TYPES = {"object": dict, "array": list, "boolean": bool, "string": str}


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def invalid_number(_):
    raise ValueError("non-finite number")


def validate(value, rule, path, ids):
    # Only the keywords and types present in this pinned schema are supported.
    if type(value) is not TYPES[rule["type"]]:
        raise ValueError(path + ": type")
    if isinstance(value, dict):
        fields = rule.get("properties", {})
        for key in rule.get("required", []):
            if key not in value:
                raise ValueError(path + "." + key + ": missing")
        if rule.get("additionalProperties") is False and value.keys() - fields.keys():
            raise ValueError(path + ": unexpected property")
        for key in fields:
            if key in value:
                validate(value[key], fields[key], path + "." + key, ids)
        if "id" in fields and "id" in value:
            ident = value["id"]
            if not ident or ident != ident.strip() or ident in ids:
                raise ValueError(path + ".id: duplicate or blank")
            ids.add(ident)
    elif isinstance(value, list):
        if len(value) < rule.get("minItems", 0):
            raise ValueError(path + ": too few items")
        for i, entry in enumerate(value):
            validate(entry, rule["items"], f"{path}[{i}]", ids)
    elif isinstance(value, str):
        if (len(value.strip()) < rule.get("minLength", 0)
                or value != rule.get("const", value)
                or ("enum" in rule and value not in rule["enum"])):
            raise ValueError(path + ": invalid string")


def project(doc):
    schema = SCHEMA.read_bytes()
    if hashlib.sha256(schema).hexdigest() != SHA256:
        raise ValueError("schema revision requires review")
    ids = set()
    validate(doc, json.loads(schema), "$", ids)
    acceptance = [row["id"] for row in doc["acceptance"]]
    requirements = {item["id"] for group in doc["requirements"].values() for item in group}
    for i, link in enumerate(doc.get("traceability_matrix", [])):
        refs = link["acceptance_ids"]
        if (link["requirement_id"] not in requirements or not refs
                or len(set(refs)) != len(refs) or not set(refs) <= set(acceptance)):
            raise ValueError(f"$.traceability_matrix[{i}]: invalid reference")
    dependencies = TopologicalSorter()
    for i, edge in enumerate(doc.get("relations", [])):
        if not {edge["from"], edge["to"]} <= ids:
            raise ValueError(f"$.relations[{i}]: unknown endpoint")
        if edge["type"] == "depends_on":
            dependencies.add(edge["from"], edge["to"])
    try:
        dependencies.prepare()
    except CycleError:
        raise ValueError("$.relations: dependency cycle") from None
    if doc["status"] == "ready_for_plan" and any(
            q["blocking"] and q["status"] != "answered" for q in doc["open_questions"]):
        raise ValueError("$.open_questions: unresolved blocker")
    canonical = json.dumps(doc, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return dict(structure="PASS", schema_version="1.0", executed=False, quality="not_scored",
                status=doc["status"], open_questions=doc["open_questions"],
                acceptance_ids=acceptance, contract_sha256=hashlib.sha256(canonical.encode()).hexdigest())


def run(path, mode=None):
    try:
        doc = json.loads(Path(path).read_text("utf-8-sig"), object_pairs_hook=unique,
                         parse_constant=invalid_number)
        result = project(doc)
        if mode in ("flat", "both"):
            result["flat"] = doc["acceptance"]
        if mode in ("graph", "both"):
            result["graph"] = doc.get("relations", [])
    except (OSError, ValueError, RecursionError) as exc:
        error = str(exc) if type(exc) is ValueError else type(exc).__name__
        print(json.dumps(dict(structure="FAIL", executed=False, error=error)))
        return 1
    print(json.dumps(result))
    return 0
