import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "packaging/support/configure-printer.sh"


class ConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        data = Path(self.tmp.name)
        rows = json.loads((ROOT / "models.json").read_text())["models"]
        (data / "model-map.tsv").write_text("".join(m["id"] + "\tHP-" + m["id"] + "-ARM64.ppd.gz\t" + ("1" if m["id"].endswith("w") else "0") + "\n" for m in rows))
        self.env = dict(os.environ, HP_ARM64_DRY_RUN_DIR=str(data))

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, *args):
        return subprocess.run(["/bin/bash", str(SCRIPT), *args], env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=10)

    def test_all_twelve_usb_models(self):
        rows = json.loads((ROOT / "models.json").read_text())["models"]
        for m in rows:
            uri = "usb://Hewlett-Packard/HP%20LaserJet%20Professional%20" + m["id"] + "?serial=TEST"
            result = self.call("--dry-run", "--uri", uri)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("MODEL=" + m["id"] + "\n", result.stdout)
            self.assertIn("PPD=HP-" + m["id"] + "-ARM64.ppd.gz", result.stdout)

    def test_model_alias_and_distinct_device_names(self):
        first = self.call("--dry-run", "--uri", "usb://HP/HP%20LaserJet%20Professional%20P%201102w?serial=A")
        second = self.call("--dry-run", "--uri", "usb://HP/HP%20LaserJet%20Professional%20P%201102w?serial=B")
        repeated = self.call("--dry-run", "--uri", "usb://HP/HP%20LaserJet%20Professional%20P%201102w?serial=A")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("MODEL=P1102w\n", first.stdout)
        queues = lambda s: [v for v in s.splitlines() if v.startswith("QUEUE=")]
        self.assertNotEqual(queues(first.stdout), queues(second.stdout))
        self.assertEqual(first.stdout, repeated.stdout)

    def test_network_supported_w_models_and_ipv6(self):
        for uri in ["socket://printer.local:9100", "socket://192.0.2.10:9100", "socket://[2001:db8::1]:9100"]:
            result = self.call("--dry-run", "--model", "P1109w", "--uri", uri)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_mismatches_other_engines_and_malformed_uris(self):
        bad = [
            ("P1102", "socket://printer.local:9100"),
            ("P1566", "usb://HP/HP%20LaserJet%20Professional%20P1566?serial=A"),
            ("P1102", "usb://HP/HP%20LaserJet%20Professional%20P1102w?serial=A"),
            ("P1102", "usb://HP/HP%20LaserJet%20Professional%20P11020?serial=A"),
            ("P1102", "usb://HP/HP%20LaserJet%20Professional%20P1102?serial=A\nBAD"),
            ("P1102", "usb://HP/HP%20LaserJet%20Professional%20P1102?serial=%0A"),
            ("P1109w", "socket://[::::]:9100"),
            ("P1109w", "socket://user@printer.local:9100"),
            ("P1109w", "socket://printer.local:9100;echo"),
            ("P1109w", "ipp://printer.local/ipp/print"),
            ("P1109w", "socket://printer.local:631"),
        ]
        for model, uri in bad:
            result = self.call("--dry-run", "--model", model, "--uri", uri)
            self.assertNotEqual(result.returncode, 0, (model, uri, result.stdout))

    def test_read_only_override_cannot_perform_setup(self):
        result = self.call("--model", "P1102", "--uri", "usb://HP/HP%20LaserJet%20Professional%20P1102?serial=TEST")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("allowed only", result.stderr)


if __name__ == "__main__":
    unittest.main()
