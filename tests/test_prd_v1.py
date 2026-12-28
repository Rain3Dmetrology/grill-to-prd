"""Exercise both consumers, without running any PRD instructions."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ("prd_validate", "graph_derive")
SAMPLES = ("market-sample-memory-tools.json", "sample-visual-backbone.json")


def cli(tool, path, *options):
    return subprocess.run([sys.executable, "-B", str(ROOT / "scripts" / (tool + ".py")),
                           str(path), *options], cwd=ROOT, capture_output=True,
                          encoding="utf8", timeout=15)


class PrdV1Tests(unittest.TestCase):
    def test_views(self):
        for sample in SAMPLES:
            path = ROOT / "templates" / sample
            spec = json.loads(path.read_text("utf8"))
            results = []
            for tool in TOOLS:
                p = cli(tool, path, "--prd-1")
                self.assertEqual(p.returncode, 0, p.stderr)
                item = json.loads(p.stdout)
                self.assertEqual(item["status"], "draft")
                self.assertFalse(item["executed"])
                self.assertEqual(item["quality"], "not_scored")
                self.assertEqual(item["acceptance_ids"], [x["id"] for x in spec["acceptance"]])
                self.assertEqual(item["open_questions"], spec["open_questions"])
                results.append(item)
            self.assertEqual(set(results[1].pop("entity_paths")), set(results[1]["entities"]))
            self.assertTrue(results[1].pop("entities"))
            self.assertEqual(results[1].pop("flat"), spec["acceptance"])
            self.assertEqual(results[1].pop("graph"), spec.get("relations", []))
            self.assertEqual(*results)

    def test_legacy_scores(self):
        for sample, score, rc in zip(SAMPLES, (80, 65), (0, 1)):
            for flags in [[], ["--compliance-strict"]]:
                p = cli(TOOLS[0], ROOT / "templates" / sample, "--json", *flags)
                self.assertEqual(p.returncode, rc)
                item = json.loads(p.stdout)["results"][0]
                self.assertEqual((item["score"], item["threshold"]), (score, 80))
                self.assertEqual(item["verdict"], "FAIL" if rc else "PASS")

    def test_exact_flag(self):
        for tool in TOOLS:
            for option in ("--p", "--prd-"):
                self.assertEqual(cli(tool, ROOT / "templates" / SAMPLES[1], option).returncode, 2)

    def test_bad_flags(self):
        for tool, flags in [(TOOLS[0], ["--compliance-strict"]), (TOOLS[0], ["--threshold", "0"]),
                            (TOOLS[1], ["--format", "mermaid"]), (TOOLS[1], ["--rain-1"])]:
            self.assertEqual(cli(tool, ROOT/"templates"/SAMPLES[0], "--prd-1", *flags).returncode, 2)

    def test_explicit_dependency_cycle_and_ready(self):
        doc = json.loads((ROOT / "templates" / SAMPLES[0]).read_text("utf8"))
        doc.update(status="ready_for_plan", open_questions=[], user_confirmation={"consensus_confirmed": True},
                   extensions={"id": "ACC-1"})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "case.json"
            a, b = (row["id"] for row in doc["acceptance"][:2])
            doc["relations"] = [{"from": a, "to": b, "type": "depends_on"}]
            path.write_text(json.dumps(doc), encoding="utf8")
            result = json.loads(cli(TOOLS[1], path, "--prd-1", "--mode", "graph").stdout)
            self.assertEqual(result["graph"], doc["relations"])
            self.assertNotIn("flat", result)
            self.assertFalse(result["executed"])
            doc["relations"].append({"from": b, "to": a, "type": "depends_on"})
            path.write_text(json.dumps(doc), encoding="utf8")
            for tool in TOOLS:
                p = cli(tool, path, "--prd-1")
                self.assertEqual(p.returncode, 1)
                self.assertIn("cycle", json.loads(p.stdout)["error"])

    def test_harness_semantics(self):
        doc = json.loads((ROOT / "templates" / SAMPLES[0]).read_text("utf8"))
        doc.update(status="ready_for_plan", open_questions=[])
        doc.pop("user_confirmation", None)
        confirmed = {"consensus_confirmed": True}
        adr = dict(id="ADR-test", title="Choice", context="Context", decision="A",
                   alternatives=["B", "C"], status="accepted")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "case.json"
            invalid = [doc, dict(doc, user_confirmation={"consensus_confirmed": False})]
            doc = dict(doc, user_confirmation=confirmed, adrs=[adr])
            invalid.append(dict(doc, acceptance=[dict(doc["acceptance"][0],
                                                       kind="human_acceptance", gate="verification")]))
            for options in ([], ["B"], ["B", " B "], ["B", " "]):
                invalid.append(dict(doc, adrs=[dict(adr, alternatives=options)]))
            for tool in TOOLS:
                path.write_text(json.dumps(doc), encoding="utf8")
                p = cli(tool, path, "--prd-1")
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertIs(json.loads(p.stdout)["executed"], False)
                for i, value in enumerate(invalid):
                    with self.subTest(tool=tool, case=i):
                        path.write_text(json.dumps(value), encoding="utf8")
                        p = cli(tool, path, "--prd-1")
                        self.assertEqual(p.returncode, 1)
                        self.assertEqual(json.loads(p.stdout)["structure"], "FAIL")

    def test_entity_origin_and_local_states(self):
        doc = json.loads((ROOT / "templates" / SAMPLES[0]).read_text("utf8"))
        obj = dict(id="OBJ-A", name="Order", attributes=[], states=["new", "done"],
                   transitions=[{"from": "new", "to": "done"}])
        doc["data_objects"] = [obj, dict(obj, id="OBJ-B", states=["other"], transitions=[])]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "case.json"
            for key in ("from", "to"):
                with self.subTest(key=key):
                    invalid = dict(obj, transitions=[dict(obj["transitions"][0], **{key: "other"})])
                    path.write_text(json.dumps(dict(doc, data_objects=[invalid, doc["data_objects"][1]])),
                                    encoding="utf8")
                    for tool in TOOLS:
                        p = cli(tool, path, "--prd-1")
                        self.assertEqual(p.returncode, 1)
                        self.assertIn("data_objects[0].transitions[0]", json.loads(p.stdout)["error"])
            for group in ("functional", "non_functional"):
                reqs = {key: list(rows) for key, rows in doc["requirements"].items()}
                reqs[group].insert(0, {"id": "X", "statement": "Demo"})
                path.write_text(json.dumps(dict(doc, requirements=reqs)), encoding="utf8")
                p = cli(TOOLS[1], path, "--prd-1")
                self.assertEqual(p.returncode, 0, p.stdout)
                self.assertEqual(json.loads(p.stdout)["entity_paths"]["X"], f"$.requirements.{group}[0]")

    def test_core_entities(self):
        path = ROOT / "templates" / SAMPLES[0]
        spec = json.loads(path.read_text("utf8"))
        view = json.loads(cli(TOOLS[1], path, "--prd-1", "--mode", "flat").stdout)
        self.assertNotIn("graph", view)
        self.assertEqual(view["flat"], spec["acceptance"])
        for group in ("facts", "assumptions", "decisions", "open_questions", "acceptance"):
            for row in spec.get(group, []):
                self.assertEqual(view["entities"][row["id"]], row)
        for rows in spec["requirements"].values():
            for row in rows:
                self.assertEqual(view["entities"][row["id"]], row)

    def test_structure_and_references(self):
        doc = json.loads((ROOT / "templates" / SAMPLES[0]).read_text("utf8"))
        ac = doc["acceptance"][0]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "case.json"
            edge = dict(type="supports", **{"from": "ACC-1", "to": "ACC-2"})
            path.write_text(json.dumps(dict(doc, relations=[edge])), encoding="utf8")
            self.assertEqual(json.loads(cli(TOOLS[1], path, "--prd-1").stdout)["graph"], [edge])
            for change in [dict(gates=[]), dict(schema_version="1.1"), dict(acceptance=[]),
                           dict(acceptance=[ac, ac]), dict(acceptance=[dict(ac, required=1)]),
                           dict(acceptance=[dict(ac, expected_result=" ")]),
                           dict(relations=[dict(edge, to="missing")]),
                           dict(traceability_matrix=[dict(requirement_id="?", acceptance_ids=[])]),
                           dict(status="ready_for_plan", user_confirmation={"consensus_confirmed": True}, open_questions=[
                               dict(doc["open_questions"][0], blocking=True, status="deferred")])]:
                path.write_text(json.dumps(dict(doc, **change)), encoding="utf8")
                for tool in TOOLS:
                    p = cli(tool, path, "--prd-1")
                    self.assertEqual(p.returncode, 1, p.stderr)
                    self.assertEqual(json.loads(p.stdout)["structure"], "FAIL")
            for raw in ['{"id":1,"id":2}', 'NaN', '{']:
                path.write_text(raw, encoding="utf8")
                self.assertEqual(cli(TOOLS[0], path, "--prd-1").returncode, 1)


if __name__ == "__main__":
    unittest.main()
