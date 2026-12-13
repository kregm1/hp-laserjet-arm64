HP P1100 Series ARM64 1.1.0 - local installer

Native Apple Silicon CUPS driver. No Rosetta, Homebrew or Ghostscript at runtime.
Supports P1102/1104/1106/1107/1108/1109 and their w variants.
P1102 USB was physically verified in this project. Other model configurations
require hardware testing; see the public README for upstream reports.
Minimum compilation target: macOS 11.0. Verified OS: macOS 15.4.1 arm64.

Connect USB printers before installing. Each detected supported USB device gets
its own queue. No existing queues or default-printer preferences are changed.
In Command-P, select the new HP <model> (Apple Silicon) queue.
For network w models use the installed configure-printer.sh as documented.
The network transport is raw JetDirect/socket, not IPP Everywhere.

This package is unsigned; the arm64 filter has an ad-hoc code signature.
It is a private local build that includes verified HP halftone screens,
derived PPDs and icon. Those HP data are not covered by the MIT source license.
Do not upload this package as an open-source GitHub release.
