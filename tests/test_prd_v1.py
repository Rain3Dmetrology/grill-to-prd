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
    def test_skill_entry_commands(self):
        guide = (ROOT / "SKILL.md").read_text(encoding="utf8")
        self.assertNotIn("python prd_validate.py", guide)
        self.assertNotIn("`prd_validate.py ", guide)
        cases = [
            ("templates/market-sample-memory-tools.json --threshold 80", 0, None),
            ("templates/sample-visual-backbone.json --prd-1", 0, "structure"),
            ("templates/sample-visual-backbone.json --review-1 --compliance-strict", 1, "verdict"),
            ("templates/rain-1-small.json --rain-1", 0, None),
        ]
        for args, expected, field in cases:
            with self.subTest(args=args):
                # Execute only these fixed fixtures, never arbitrary documentation.
                self.assertIn(f"`python scripts/prd_validate.py {args}`", guide)
                result = subprocess.run(
                    [sys.executable, "-B", "scripts/prd_validate.py", *args.split()],
                    cwd=ROOT, capture_output=True, encoding="utf8", timeout=15,
                )
                self.assertEqual(result.returncode, expected, result.stderr)
                if field:
                    row = json.loads(result.stdout)
                    self.assertIs(row["executed"], False)
                    self.assertEqual(row[field], "FAIL" if expected else "PASS")

    def test_review_contract(self):
        source = ROOT / "templates" / SAMPLES[1]
        spec = json.loads(source.read_text("utf8"))
        spec["goal"]["out_of_scope"].append("production deployment")
        refs = [x["id"] for x in spec["acceptance"]]
        spec["user_stories"] = [dict(id="US-1", as_a="operator", i_want="compare runs",
                                    so_that="latency P95 < 200ms", acceptance_criteria=refs)]
        gates = [dict(id=f"G{i}", mount_point=ref, acceptance_command=f"check {ref}")
                 for i, ref in enumerate(refs, 1)]
        spec["extensions"]["review"] = dict(gates=gates, trusted_domains=["example.org"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "spec.json"

            def review(doc, expected):
                path.write_text(json.dumps(doc), encoding="utf8")
                p = cli("prd_validate", path, "--review-1", "--compliance-strict")
                self.assertEqual(p.returncode, expected, p.stderr)
                self.assertEqual(json.loads(path.read_bytes()), doc)
                self.assertNotIn("\\u", p.stdout)
                row = json.loads(p.stdout)
                self.assertIs(row["executed"], False)
                self.assertEqual(row["verdict"], "FAIL" if expected else "PASS")
                return row

            result = review(spec, 0)
            graph = json.loads(cli("graph_derive", path, "--prd-1").stdout)
            self.assertEqual(result["contract_sha256"], graph["contract_sha256"])
            self.assertEqual(result["score"], 100)
            self.assertEqual(result["status"], "draft")
            self.assertEqual(result["findings"], [])
            self.assertEqual(result["threshold"], 80)
            denied = dict(spec, title="调用 unlisted.example.net")
            hard = review(denied, 1)
            self.assertTrue(any(f[2] == "HARD-FAIL" for f in hard["findings"]))
            review(dict(spec, user_stories=[]), 1)
            for title in (
                    "使用 https://other.org", "使用 HTTP://other.org/path", "使用 other.biz",
                    "Use evil.example", "Integrate with evil.example",
                    "使用 [evil.example](https://evil.example)", '使用 "evil.example"',
                    "调用 `evil.example`", "使用 evil.xn--p1ai", "使用 203.0.113.5",
                    "调用 2001:db8::1 获取结果", "部署到 https://asp.net/download",
                    "使用“evil.com”服务", "调用（evil.com）服务",
                    "访问 http://192.168.1.20/status", "访问 http://intranet/status",
                    "访问 http://buildserver:8080/health",
                    "部署到 https://example.sh/path", "部署到 https://example.zip/path",
                    "host: example.sh", "host: intranet", "curl intranet",
                    "访问 https://evil.example:443。",
                    "访问（https://evil.example:443）"):
                with self.subTest(title=title):
                    review(dict(spec, title=title), 1)
            for title in ("打开 model.ai 查看输出", "使用 ASP.NET Core 构建服务",
                          "目标版本 1.2.3.4", "http://127.0.0.1:3425/health",
                          "http://[::1]:3425/health", "使用 Node.js 构建服务",
                          "使用 config.json 配置文件", "调用 client.fetch() 获取数据",
                          "使用 model.fit() 训练模型", "使用 12:30:45 执行定时任务",
                          "使用 model.ai 文件", "使用 project.pro 文件",
                          "使用 Foo.app 运行", "url: none", "server: disabled",
                          "host: true", "domain: computer-vision"):
                with self.subTest(accepted=title):
                    review(dict(spec, title=title), 0)
            for allowed, title in ((["203.0.113.5"], "使用 203.0.113.5"),
                                   (["192.168.1.0/24"], "访问 http://192.168.1.20/status"),
                                   (["example.org"], "访问 https://example.org。"),
                                   (["example.org"], "访问（https://example.org）"),
                                   (["intranet"], "host: intranet"),
                                   (["intranet"], "访问 http://intranet/status")):
                with self.subTest(allowed=allowed):
                    review(dict(spec, title=title, extensions=dict(review=dict(
                        gates=gates, trusted_domains=allowed))), 0)
            for network in ({"host": "evil.example"}, {"endpoint": "203.0.113.5"},
                            {"host": "intranet"}, {"domain": "evil.example"},
                            {"host": "[2001:db8::1]:8080"},
                            {"host": ["[2001:db8::1]:8080"]},
                            {"host": "[::ffff:203.0.113.5]:8080"},
                            {"url": "[2001:db8::1]:8080 evil.example"},
                            {"host": "example.org evil.example"},
                            {"host": "example.org,evil.example"},
                            {"host": "example.org;evil.example"},
                            {"host": "example.org | evil.example"}):
                with self.subTest(network=network):
                    review(dict(spec, extensions=dict(
                        review=dict(gates=gates, trusted_domains=["example.org"]),
                        network=network)), 1)
            review(dict(spec, title="domain: evil.example"), 1)
            for accepted in (
                    {"server": {"name": "primary", "port": 8080}},
                    {"address": {"city": "Shanghai"}},
                    {"address": "Main Street"},
                    {"domain": "computer-vision"},
                    {"host": "intranet"},
                    {"host": "[::1]:8080"}):
                with self.subTest(accepted=accepted):
                    review(dict(spec, extensions=dict(
                        review=dict(gates=gates, trusted_domains=["intranet"]),
                        **accepted)), 0)
            for host in ("[2001:db8::1]:8080", ["[2001:db8::1]:8080"],
                         "[::ffff:203.0.113.5]:8080"):
                with self.subTest(allowed_ipv6=host):
                    review(dict(spec, extensions=dict(
                        review=dict(gates=gates, trusted_domains=[
                            "2001:db8::1", "::ffff:203.0.113.5"]),
                        host=host)), 0)
            for goal in (dict(in_scope=[" "]), dict(out_of_scope=["a", " a ", "b"])):
                with self.subTest(goal=goal):
                    review(dict(spec, goal=dict(spec["goal"], **goal)), 1)
            review(dict(spec, goal=dict(spec["goal"], in_scope=["same"],
                                           out_of_scope=[" same ", "b", "c"])), 1)
            single = [dict(gates[0], acceptance_command="使用 other.org"), *gates[1:]]
            with self.subTest(case="single penalty"):
                review(dict(spec, extensions=dict(review=dict(
                    gates=single, trusted_domains=["example.org"]))), 1)
                row = json.loads(cli("prd_validate", path, "--review-1").stdout)
                self.assertEqual(row["score"], 88)
                self.assertEqual(row["verdict"], "PASS")
            review(dict(spec, extensions=dict(review=dict(
                gates=gates, trusted_domains=["child.example.org"])),
                title="接入 example.org"), 1)
            for change in (dict(id="G2"), dict(mount_point="missing"),
                           dict(acceptance_command=" "), dict(mount_point=refs[1])):
                bad = [dict(gates[0], **change), *gates[1:]]
                review(dict(spec, extensions=dict(review=dict(gates=bad))), 1)
            for bad in (None, {}, dict(gates=gates[:2]), dict(gates=gates, trusted_domains=[{}]),
                        dict(gates=gates, trusted_domains=["*"]),
                        dict(gates=gates, trusted_domains=["192.168.1.20/24"]),
                        dict(gates=gates, extra=True)):
                review(dict(spec, extensions=dict(review=bad)), 1)
            review(dict(spec, gates=gates), 1)
            for options in (["--threshold", "0"], ["--prd-1"], ["--rain-1"], ["--self-test"]):
                self.assertEqual(cli("prd_validate", source, "--review-1", *options).returncode, 2)
            original = json.loads(cli("prd_validate", source, "--json").stdout)
            self.assertEqual(original["results"][0]["score"], 65)
            path.write_text("{", encoding="utf8")
            broken = cli("prd_validate", path, "--review-1")
            self.assertEqual(broken.returncode, 1)
            self.assertIn("line 1 column", json.loads(broken.stdout)["error"])

    def test_ready_handoff(self):
        doc = json.loads((ROOT / "templates" / SAMPLES[0]).read_text("utf8"))
        question = dict(id="Q-test", question="Select mode", owner="user",
                        status="answered", blocking=True)
        decision = dict(id="D-test", question="Select mode", decision_owner="user",
                        status="accepted", user_confirmed=True, chosen_option="A",
                        options=["A", "B"], rationale="Fits the test fixture")
        edge = {"from": "Q-test", "to": "D-test", "type": "locked_by"}
        doc.update(status="ready_for_plan", user_confirmation={"consensus_confirmed": True},
                   open_questions=[question], decisions=[decision], relations=[edge])
        conflict = dict(edge, type="contradicts")
        free = dict(decision)
        del free["options"]
        cases = [
            ("valid", {}, True),
            ("free", dict(decisions=[free]), True),
            ("draft", dict(status="draft", relations=[]), True),
            ("missing", dict(relations=[]), False),
            ("external", dict(open_questions=[dict(question, owner="external")]), False),
            ("outside", dict(decisions=[dict(decision, chosen_option="C")]), False),
            ("duplicate", dict(decisions=[decision, dict(decision, id="D-other", chosen_option="B")]), False),
            ("conflict", dict(relations=[edge, conflict]), False),
            ("owner", dict(decisions=[dict(decision, decision_owner="agent")]), False),
            ("unconfirmed", dict(decisions=[dict(decision, user_confirmed=False)]), False),
            ("empty", dict(decisions=[dict(decision, rationale=" ")]), False),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "handoff.json"
            for label, changes, valid in cases:
                path.write_text(json.dumps(dict(doc, **changes)), encoding="utf8")
                for tool in TOOLS:
                    with self.subTest(label=label, tool=tool):
                        p = cli(tool, path, "--prd-1")
                        self.assertEqual(p.returncode, 0 if valid else 1, p.stderr)
                        if valid:
                            self.assertIs(json.loads(p.stdout)["executed"], False)
                        else:
                            self.assertIn("$.open_questions[0]", p.stdout + p.stderr)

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
