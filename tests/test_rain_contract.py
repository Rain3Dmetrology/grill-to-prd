"""Run from the repository with python -B tests/test_rain_contract.py."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ("prd_validate", "graph_derive")


def cli(tool, *args):
    return subprocess.run([sys.executable, "-B", str(ROOT/"scripts"/(tool+".py")), *args],
                          cwd=ROOT, capture_output=True, encoding="utf8", timeout=15)


class RainTests(unittest.TestCase):
    def test_pairs(self):
        for mode, order in (("small", []), ("pipeline", ["read", "count"])):
            results = []
            for ext in ("json", "md"):
                path = "templates/rain-1-"+mode+"."+ext
                a = cli(TOOLS[0], path, "--rain-1", "--json")
                b = cli(TOOLS[1], path, "--rain-1")
                self.assertEqual((a.returncode, b.returncode), (0, 0), a.stderr+b.stderr)
                report = json.loads(a.stdout)["results"][0]
                view = json.loads(b.stdout)
                self.assertEqual(report["order"], order)
                self.assertEqual(view["order"], order)
                self.assertEqual(report["contract_sha256"], view["contract_sha256"])
                self.assertEqual([row["id"] for row in view["flat"]], ["AC1"])
                self.assertEqual(view["graph"], [{"from":"read","to":"count","type":"depends_on"}] if order else [])
                self.assertIs(report["executed"], False)
                self.assertNotIn("score", report)
                results.append(view)
            self.assertEqual(*results)

    def test_invalid_shared(self):
        sys.path.insert(0, str(ROOT/"scripts"))
        from rain_contract import parse
        original = (ROOT/"templates/rain-1-pipeline.json").read_text(encoding="utf8")
        for path, value in [
            (("nodes",1,"needs"),["missing"]), (("nodes",1,"needs"),["read","read"]),
            (("nodes",1,"input"),"wrong"), (("nodes",0,"needs"),["count"]),
            (("nodes",1,"fallback"),""), (("transitions",),[]), (("objects",),[]),
            (("version",),"rain-2"), (("permissions",),None), (("stop",)," "),
            (("budget",),False), (("rollback",),1), (("source",),[]),
            (("gates",0,"id"),"read"), (("gates",0,"definition"),""),
            (("gates",0,"mount_point"),None), (("gates",0,"acceptance_command"),""),
            (("nodes",0,"id")," count "), (("unexpected",),True)]:
            with self.subTest(field=path):
                doc = json.loads(original)
                target = doc
                for part in path[:-1]:
                    target = target[part]
                target[path[-1]] = value
                with self.assertRaises(ValueError):
                    parse(doc)

    def test_failure_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"invalid.md"
            valid = (ROOT/"templates/rain-1-small.md").read_text(encoding="utf8")
            for text in (valid+valid, valid.replace('"version":', '"version":0,"version":'),
                         valid.replace('"rain-1"', '"rain-9"'), valid.replace("~~~json", "~~~text")):
                path.write_text(text, encoding="utf8")
                a = cli(TOOLS[0], path, "--rain-1", "--json")
                b = cli(TOOLS[1], path, "--rain-1")
                self.assertEqual((a.returncode,b.returncode),(1,1))
                self.assertEqual(json.loads(a.stdout)["results"][0]["error"],json.loads(b.stdout)["error"])
                self.assertFalse(a.stderr or b.stderr)

    def test_gate_is_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"doc.json"
            marker = Path(tmp)/"should-not-exist"
            doc = json.loads((ROOT/"templates/rain-1-small.json").read_text(encoding="utf8"))
            doc["gates"][0]["acceptance_command"] = f'echo invalid > "{marker}"'
            path.write_text(json.dumps(doc), encoding="utf8")
            for tool in TOOLS:
                self.assertEqual(cli(tool, path, "--rain-1").returncode, 0)
                self.assertFalse(marker.exists())

    def test_missing_lifecycle(self):
        doc = json.loads((ROOT/"templates/rain-1-pipeline.json").read_text(encoding="utf8"))
        sys.path.insert(0, str(ROOT/"scripts"))
        from rain_contract import parse
        for key in ("transitions","objects","stop","rollback","permissions","budget","source"):
            with self.assertRaisesRegex(ValueError, key):
                parse({k:v for k,v in doc.items() if k != key})

    def test_unknown_version_never_looks_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp)/"new.json"
            f.write_text('{"version":"rain-2","nodes":[]}', encoding="utf8")
            result = cli(TOOLS[1], f)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn("Traceback", result.stderr)
            md = cli(TOOLS[1], "templates/rain-1-small.md")
            self.assertEqual(md.returncode, 2)
            self.assertNotIn("Traceback", md.stderr)

    def test_modes(self):
        path = "templates/rain-1-small.json"
        for opts in (["--compliance-strict"], ["--threshold","0"], ["--self-test"]):
            self.assertEqual(cli(TOOLS[0],path,"--rain-1",*opts).returncode, 2)
        self.assertEqual(cli(TOOLS[1],path,"--rain-1","--format","mermaid").returncode, 2)
        self.assertNotEqual(cli(TOOLS[1],path).returncode, 0)
        self.assertEqual(cli(TOOLS[0],"--self-test").returncode, 0)


if __name__ == "__main__":
    unittest.main()
