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


def validate(value, rule, path, entities, entity_paths):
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
                validate(value[key], fields[key], path + "." + key, entities, entity_paths)
        if "id" in fields and "id" in value:
            ident = value["id"]
            if not ident or ident != ident.strip() or ident in entities:
                raise ValueError(path + ".id: duplicate or blank")
            entities[ident] = value
            entity_paths[ident] = path
    elif isinstance(value, list):
        if len(value) < rule.get("minItems", 0):
            raise ValueError(path + ": too few items")
        for i, entry in enumerate(value):
            validate(entry, rule["items"], f"{path}[{i}]", entities, entity_paths)
    elif isinstance(value, str):
        if (len(value.strip()) < rule.get("minLength", 0)
                or value != rule.get("const", value)
                or ("enum" in rule and value not in rule["enum"])):
            raise ValueError(path + ": invalid string")


def check_handoff(doc):
    """Validate declared blockers only. A PRD cannot grant execution authority."""
    locks = {}
    conflicts = set()
    for edge in doc.get("relations", []):
        if edge["type"] == "locked_by":
            locks.setdefault(edge["from"], []).append(edge["to"])
        elif edge["type"] == "contradicts":
            conflicts.update((edge["from"], edge["to"]))

    accepted = {}
    for item in doc.get("decisions", []):
        if item["status"] == "accepted":
            accepted.setdefault(item["question"].strip(), []).append(item)

    for i, q in enumerate(doc["open_questions"]):
        if not q["blocking"]:
            continue
        path = f"$.open_questions[{i}]"
        matches = accepted.get(q["question"].strip(), [])
        if len(matches) != 1 or locks.get(q["id"]) != [matches[0]["id"]]:
            raise ValueError(path + ": expected one matching accepted decision via locked_by")
        item = matches[0]
        if q["id"] in conflicts or item["id"] in conflicts:
            raise ValueError(path + ": explicit contradiction")
        if q["owner"] == "external":
            raise ValueError(path + ": external decision ownership unsupported in schema 1.0")
        if item["decision_owner"] != q["owner"] or item.get("user_confirmed") is not True:
            raise ValueError(path + ": matching owner and user confirmation required")
        chosen = item.get("chosen_option", "").strip()
        options = {value.strip() for value in item.get("options", [])}
        if not chosen or (options and chosen not in options):
            raise ValueError(path + ": missing or invalid chosen option")
        if not item.get("rationale", "").strip():
            raise ValueError(path + ": missing rationale")


def project(doc, mode=None):
    schema = SCHEMA.read_bytes()
    if hashlib.sha256(schema).hexdigest() != SHA256:
        raise ValueError("schema revision requires review")
    entities = {}
    entity_paths = {}
    validate(doc, json.loads(schema), "$", entities, entity_paths)
    for i, item in enumerate(doc["acceptance"]):
        if item["kind"] == "human_acceptance" and item["gate"] != "closure":
            raise ValueError(f"$.acceptance[{i}].gate: human acceptance requires closure")
    for i, adr in enumerate(doc.get("adrs", [])):
        options = {text.strip() for text in adr["alternatives"] if text.strip()}
        if adr["status"] == "accepted" and len(options) < 2:
            raise ValueError(f"$.adrs[{i}].alternatives: expected two distinct options")
    if (doc["status"] == "ready_for_plan"
            and doc.get("user_confirmation", {}).get("consensus_confirmed") is not True):
        raise ValueError("$.user_confirmation.consensus_confirmed: confirmation required")
    for i, obj in enumerate(doc.get("data_objects", [])):
        states = set(obj["states"])
        if len(states) != len(obj["states"]) or any(not s.strip() for s in states):
            raise ValueError(f"$.data_objects[{i}].states: duplicate or blank state")
        for j, transition in enumerate(obj["transitions"]):
            for key in ("from", "to"):
                if transition[key] not in states:
                    raise ValueError(f"$.data_objects[{i}].transitions[{j}].{key}: unknown state")
    acceptance = [row["id"] for row in doc["acceptance"]]
    requirements = {item["id"] for group in doc["requirements"].values() for item in group}
    for i, link in enumerate(doc.get("traceability_matrix", [])):
        refs = link["acceptance_ids"]
        if (link["requirement_id"] not in requirements or not refs
                or len(set(refs)) != len(refs) or not set(refs) <= set(acceptance)):
            raise ValueError(f"$.traceability_matrix[{i}]: invalid reference")
    dependencies = TopologicalSorter()
    for i, edge in enumerate(doc.get("relations", [])):
        if not {edge["from"], edge["to"]} <= entities.keys():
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
    if doc["status"] == "ready_for_plan":
        check_handoff(doc)
    canonical = json.dumps(doc, sort_keys=True, separators=(",", ":"), allow_nan=False)
    result = dict(structure="PASS", schema_version="1.0", executed=False, quality="not_scored",
                status=doc["status"], open_questions=doc["open_questions"],
                acceptance_ids=acceptance, contract_sha256=hashlib.sha256(canonical.encode()).hexdigest())
    if mode in ("flat", "both"):
        result.update(flat=doc["acceptance"], entities=entities, entity_paths=entity_paths)
    if mode in ("graph", "both"):
        result["graph"] = doc.get("relations", [])
    return result


def run(path, mode=None):
    try:
        doc = json.loads(Path(path).read_text("utf-8-sig"), object_pairs_hook=unique,
                         parse_constant=invalid_number)
        result = project(doc, mode)
    except (OSError, ValueError, RecursionError) as exc:
        error = str(exc) if type(exc) is ValueError else type(exc).__name__
        print(json.dumps(dict(structure="FAIL", executed=False, error=error)))
        return 1
    print(json.dumps(result))
    return 0
