"""Public model registry and PPD derivation; standard library only."""
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTALL_DIR = "/Library/Printers/HPHostBasedArm64"


def registry(path=None):
    value = json.loads((path or ROOT / "models.json").read_text())
    ids = set()
    for model in value["models"]:
        key = model["id"]
        if not re.fullmatch(r"P110[246789]w?", key) or key in ids:
            raise ValueError("Invalid or duplicated model: " + key)
        ids.add(key)
        family = "p1100w" if key.endswith("w") else "p1100"
        if model["family"] != family or model["transports"] != (["usb", "socket"] if key.endswith("w") else ["usb"]):
            raise ValueError("Model family/transport mismatch: " + key)
        if model["products"][0] != "HP LaserJet Professional " + key:
            raise ValueError("Model identity mismatch: " + key)
    if len(ids) != 12:
        raise ValueError("Expected the twelve audited P1100/P1100w model identities")
    return value


def ppd_name(model):
    return "HP-" + model["id"] + "-ARM64.ppd.gz"


def transform_ppd(data, model):
    """Narrow an upstream-derived PPD to one exact model and its known aliases."""
    out = []
    display = "HP LaserJet " + model["id"] + " (Apple Silicon)"
    for line in data.decode("latin-1").split("\n"):
        if line.startswith("*Product:"):
            if line.split('"', 2)[1].strip("()") not in model["products"]:
                continue
        elif line.startswith("*1284DeviceID:"):
            identity = line.split('"', 2)[1]
            match = re.search(r"(?:MODEL|MDL):([^;]+)", identity)
            if not match or match[1] not in model["products"]:
                continue
        if line.startswith("*PCFileName:"):
            line = '*PCFileName: "' + model["id"].upper() + '.PPD"'
        elif line.startswith("*ModelName:"):
            line = '*ModelName: "HP LaserJet ' + model["id"] + ' ARM64"'
        elif line.startswith("*ShortNickName:"):
            line = '*ShortNickName: "HP ' + model["id"] + ' ARM64"'
        elif line.startswith("*NickName:"):
            line = '*NickName: "' + display + '"'
        elif re.match(r"\*[a-zA-Z_]+\.Translation (ModelName|ShortNickName|NickName)/", line):
            line = re.sub(r"/.*:", "/" + display + ":", line)
        if line.startswith("*cupsIPPReason") or re.match(r"\*[a-zA-Z_]+\.cupsIPPReason", line):
            continue  # The native filter supplies correct localized status messages.
        out.append(line)
    result = ("\n".join(out).rstrip("\n") + "\n").encode("latin-1")
    if ("*Product: \"(" + model["products"][0] + ")\"").encode() not in result:
        raise ValueError("Source PPD does not contain model " + model["id"])
    return result


def generate_ppds(hp_dir, destination):
    destination.mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location("upstream_ppd", ROOT / "vendor/p1100/make_ppd.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.FILTER = INSTALL_DIR + "/rastertohp"
    module.ICON = INSTALL_DIR + "/printer.icns"
    module.VERSION = registry()["version"]
    for family, source in [("p1100", "hp1100.ppd.gz"), ("p1100w", "hp1100w.ppd.gz")]:
        intermediate = destination / (family + ".derived")
        module.main(str(hp_dir / source), str(intermediate))
        data = intermediate.read_bytes()
        intermediate.unlink()
        for model in registry()["models"]:
            if model["family"] == family:
                (destination / ppd_name(model)[:-3]).write_bytes(transform_ppd(data, model))
