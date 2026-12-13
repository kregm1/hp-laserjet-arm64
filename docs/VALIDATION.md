# Validation record

Date: 2026-12-13. Local test host: macOS 15.4.1, arm64.

## Software checks completed

- Nine Python unit tests cover the audited model registry, per-model identities,
  UTF-8 preservation, twelve USB model selections, the P 1102w alias, stable and
  distinct device queue names, network address validation and read-only dry runs.
- The native codec compiles for arm64. Synthetic-data checks exercise simplex,
  copies, both quality encodings, odd-page manual duplex and invalid input.
- All eight runtime shell scripts pass syntax checks with macOS Bash 3.2.
- The local installer expands correctly, contains twelve model-specific PPDs,
  uses root:wheel ownership, and carries a valid ad-hoc-signed arm64 filter.
- For all twelve production PPDs, a local PDF was rendered by Apple's CUPS raster
  filter and encoded by the new filter. Each complete output stream matched the
  installed original HP filter byte for byte. The reference comparison requires
  the old HP executable/Rosetta for testing only; runtime printing is native.
- Both HP PPDs are required and hash-checked. The installed-data extraction and
  missing/modified wireless-PPD fallback paths were checked without downloading.
- The staged public source tree is audited by `tools/check_public_tree.py` to
  exclude HP build assets, packages, compiled binaries, captured raster streams,
  personal filesystem paths and credential patterns.

These are software configuration and encoding checks. They do not prove that
all twelve physical printer variants work, nor do they test a real network.

## Physical evidence

The P1102 native print path was verified on 2026-12-09: the user confirmed a
correct physical test page sent first through the USB backend, then as an
ordinary PDF through the installed P1102-specific CUPS queue. This project
retains that filter core. Its expanded 1.1.0 installer and other physical models
have not been installed or tested on hardware in this run.

Upstream separately reports P1109 over USB and P1109w over network socket.
See the model table and source links in the README. All remaining models retain
their untested status until a physical result is reported.

No installed printer queues, default settings or drivers were changed during
preparation of this expansion. No physical pages were sent in this run.
