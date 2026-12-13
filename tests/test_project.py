import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from project import registry, transform_ppd


class ModelTests(unittest.TestCase):
    def test_exact_supported_models_and_transports(self):
        rows = registry()["models"]
        base = {"P1102", "P1104", "P1106", "P1107", "P1108", "P1109"}
        self.assertEqual({m["id"] for m in rows}, base | {s + "w" for s in base})
        self.assertEqual([m["id"] for m in rows if m["verified_here"]], ["P1102"])
        for model in rows:
            self.assertEqual("socket" in model["transports"], model["id"].endswith("w"))

    def test_registry_rejects_unsupported_model_and_duplicate(self):
        for value in ["P1566", "P1102"]:
            data = registry()
            data["models"][1]["id"] = value
            with tempfile.TemporaryDirectory() as d:
                path = Path(d) / "models.json"
                path.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    registry(path)

    def test_one_model_per_ppd_preserves_korean_utf8_bytes(self):
        rows = registry()["models"]
        identities = []
        for m in rows:
            for name in m["products"]:
                identities += ['*Product: "(' + name + ')"', '*1284DeviceID: "MANUFACTURER:Hewlett-Packard;MODEL:' + name + '"']
        korean = '*ko.Translation MediaType/용지 종류: ""'
        source = ("\n".join(identities + ['*PCFileName: "OLD.PPD"', '*ModelName: "old"', '*ShortNickName: "old"', '*NickName: "old"', '*ko.Translation NickName/old: ""', korean, '*cupsIPPReason ManualDuplex/old: "Go button"']) + "\n").encode("utf-8")
        for model in rows:
            output = transform_ppd(source, model)
            self.assertIn(korean.encode("utf-8"), output)
            self.assertIn(("HP LaserJet " + model["id"] + " (Apple Silicon)").encode(), output)
            self.assertNotIn(b"Go button", output)
            products = [line for line in output.decode("utf-8").split("\n") if line.startswith("*Product:")]
            self.assertEqual(len(products), len(model["products"]))
            for other in rows:
                if other != model:
                    self.assertNotIn(('*Product: "(' + other["products"][0] + ')"').encode(), output)

    def test_missing_source_identity_fails(self):
        with self.assertRaises(ValueError):
            transform_ppd(b'*Product: "(unrelated)"\n', registry()["models"][0])


if __name__ == "__main__":
    unittest.main()
