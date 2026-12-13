# HP LaserJet P1100 series on Apple Silicon

[Русская инструкция](docs/README.ru.md)

Native arm64 CUPS printing for the HP LaserJet Professional P1100 and P1100w families. Version **1.1.0** adds model-specific PPDs and queue setup for the 12 variants listed below. Applications print through the normal macOS print dialog.

The filter is based on [Paweł Jurkiewicz's native P1100 driver](https://github.com/Pawlash/p1100-macos-driver). Runtime dependencies are macOS system libraries; Rosetta, Homebrew and Ghostscript are not needed for printing.

## Models and evidence

The model registry is [models.json](models.json). An available model entry means the installer can configure that model; it does not mean that every model has been tested on hardware.

| Model | Connections configured | Hardware evidence |
| --- | --- | --- |
| P1102 | USB | Native print path verified here on macOS 15.4.1 arm64, 2026-12-09 |
| P1104 | USB | Untested |
| P1106 | USB | Untested |
| P1107 | USB | Untested |
| P1108 | USB | Untested |
| P1109 | USB | Working USB printing reported upstream |
| P1102w | USB, network socket | Untested |
| P1104w | USB, network socket | Untested |
| P1106w | USB, network socket | Untested |
| P1107w | USB, network socket | Untested |
| P1108w | USB, network socket | Untested |
| P1109w | USB, network socket | Working network socket printing reported upstream; USB untested here |

Network socket printing uses an already reachable printer on TCP port 9100. The package does not configure the printer's Wi-Fi connection. Upstream reports are linked in the [upstream compatibility table](https://github.com/Pawlash/p1100-macos-driver#supported-printers).

**Excluded:** P1566/P1606dn, LaserJet 1000/1005/1018/1020, the XQX-based P1005/P1006/P1007/P1008/P1505 family, and multifunction/scanning support. Those require additional protocol or device-specific work.

## Build your local installer

Use a Mac with Apple Silicon, Xcode Command Line Tools and Python 3.8 or newer. The deployment target is macOS 11.0; this is a build setting, not a guarantee of compatibility with every later macOS version. Our physical verification above was on macOS 15.4.1.

From the downloaded or cloned repository:

```bash
./build.sh
```

The build takes verified HP data from an installed HP driver. If the required files are unavailable, it downloads Apple's official HP 5.1.1 driver image once (about 584 MB), checks its SHA-256 and extracts the needed files without installing HP's package. Allow space for unpacking the image. See [third-party notices](THIRD_PARTY_NOTICES.md) for the data boundary.

The result is a **private local installer**:

```text
dist/HP-P1100-ARM64-1.1.0.pkg
```

The public project distributes source and build scripts. A locally generated `.pkg` includes HP data whose redistribution permission has not been established, so it must not be uploaded as a public release or CI artifact.

## Install and configure

Connect and power on a supported USB printer, then open the locally built package:

```bash
open dist/HP-P1100-ARM64-1.1.0.pkg
```

The standard macOS installer requests administrator authentication. It installs files under `/Library/Printers/HPHostBasedArm64`, registers a PPD per model and creates queues for supported USB printers it discovers. Queue names start with `HP_ARM64_`. Existing printer defaults and the earlier P1102-specific installer are left unchanged.

To configure a USB printer connected after installation:

```bash
sudo /Library/Printers/HPHostBasedArm64/configure-printer.sh
```

For a wireless model already connected to the network, supply the model and printer address; replace `HOST` with its address:

```bash
sudo /Library/Printers/HPHostBasedArm64/configure-printer.sh --model P1109w --uri socket://HOST:9100
```

In the macOS print dialog, select the newly added model. Start with A4, one copy and one-sided printing. Other models need hardware testing before their status can be upgraded from untested.

The package has no Developer ID signature or Apple notarization. Its arm64 executable has an ad-hoc code signature. If macOS blocks a package you built and reviewed, its standard Privacy & Security settings provide the Open Anyway action.

## Software checks

```bash
python3 -m unittest discover -s tests -v
bash tools/ci_compile.sh
```

CI runs the unit tests and compiles/exercises the native filter with synthetic screens and test data. It does not fetch HP assets, produce a public installer, upload binaries or print to hardware. Passing CI does not establish hardware compatibility or HP-equivalent halftone quality.

## Report a printer result

Use the printer-report issue form. Include the exact model, macOS version, Apple chip, connection type, build version and whether the physical page was correct. Share relevant errors with printer serial numbers and private network addresses removed.

The P1100 printers are host-based: a generic PostScript/PCL selection cannot replace this ZjStream filter. If the printer itself signals an error, resolve its cover, cartridge, paper or jam condition before repeating the print test. On the locally tested P1102, error 40021 cleared after checking the cartridge door and cartridge seating.

## License and publication

Source code is covered by the [MIT license](LICENSE), with upstream attribution retained. HP data used during a local build is excluded from that license and from this repository. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

This project is independent of HP. HP and LaserJet are trademarks of their respective owner. For GitHub access and publication instructions, see [docs/PUBLISH.ru.md](docs/PUBLISH.ru.md).
