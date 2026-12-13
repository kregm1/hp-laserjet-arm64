#!/bin/bash
# Compile and exercise the core using ORIGINAL SYNTHETIC test data only.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/ci
python3 - <<'PY'
from pathlib import Path
rows=[]
for name in ['screen_s10','screen_r10']:
    data=[]
    for dark in range(256):
        for y in range(12):
            for byte in range(4):
                value=0
                for bit in range(4):
                    x=byte*4+bit
                    level=min(3,(dark*3+((x*13+y*7)%16)*16)//256) if x<12 else 0
                    value|=level<<(6-2*bit)
                data.append(value)
    rows.append('static const uint8_t '+name+'[12288]={'+','.join(map(str,data))+'};')
Path('build/ci/screens.h').write_text('/* Original synthetic test screens. Not HP data. */\n#include <stdint.h>\n'+'\n'.join(rows)+'\n')
PY
xcrun clang -O2 -Wall -Wextra -Werror -Wno-deprecated-declarations -arch arm64 -mmacosx-version-min=11.0 -Ibuild/ci vendor/p1100/rastertop1102.c -lcups -o build/ci/rastertohp-arm64
codesign -s - -f build/ci/rastertohp-arm64
lipo -archs build/ci/rastertohp-arm64
xcrun clang -O2 -Wall -Wextra -Werror -Wno-deprecated-declarations -Ibuild/ci vendor/p1100/rastertop1102.c -lcups -o build/ci/rastertohp-host
xcrun clang -O2 -Wall -Wextra -Werror -Wno-deprecated-declarations tools/make_fixture.c -lcups -o build/ci/make_fixture
python3 tools/check_native.py
