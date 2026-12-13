# Third-party notices

## Native P1100 filter

The files under `vendor/p1100/` originate from [Pawlash/p1100-macos-driver](https://github.com/Pawlash/p1100-macos-driver), commit `a4a65ca380f24eedab6b9229273bbf5984229be5`.

Copyright (c) 2026 Paweł Jurkiewicz. The upstream MIT license is retained verbatim in [LICENSE](LICENSE). It permits source redistribution and modification with the copyright and permission notice included.

The vendored filter includes local checks for empty, truncated or oversized raster input, allocation failure and output-stream errors. The fetch script now requires and verifies both HP PPD variants. Project-specific code adds the model registry, per-model descriptions, queue configuration, packaging and software checks. Those source files are provided under the repository's MIT license.

## HP build data

The filter's production build uses two halftone screens extracted from HP's `rastertozjs`, together with HP PPDs and an icon. The local fetch script verifies the installed HP files or downloads and verifies Apple's official HP 5.1.1 distribution before extraction.

These HP inputs are not included in this repository:

- `sdtahs10.bin` and `sdtahr10.bin`;
- `hp1100.ppd.gz` and `hp1100w.ppd.gz`;
- `hp1100.icns`;
- the source HP executable or driver disk image.

The repository's MIT license does not grant redistribution rights for those inputs. The build-generated `screens.h`, derived PPDs and production executable/package contain or embed HP data. They are local artifacts, excluded from source publication and public releases until redistribution permission has been established.

The upstream project uses the same source-only publication boundary: [upstream license and legal notes](https://github.com/Pawlash/p1100-macos-driver#legal). Apple hosts the source driver distribution at [HP 5.1.1 Printer Software Update](https://support.apple.com/en-us/106385). Availability of a download does not itself establish permission to redistribute its contents.

CI uses synthetic screens and generated test data only. It does not download the HP distribution or upload a compiled filter, generated PPD or installer.

## Names and affiliation

HP and LaserJet are trademarks of HP Inc. This independent interoperability project is not affiliated with or endorsed by HP or Apple.
