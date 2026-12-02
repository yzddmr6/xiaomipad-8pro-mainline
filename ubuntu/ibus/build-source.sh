#!/bin/sh
# Run inside a clean Ubuntu resolute build directory with the locked source archives.
set -eu
recipe=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
python3 - "$recipe" <<'PY'
import hashlib, json, sys
from pathlib import Path
recipe = Path(sys.argv[1])
lock = json.loads((recipe / 'source.json').read_text())
for directory, entries in [(Path.cwd(), lock['files']), (recipe, lock['patches'])]:
    for item in entries:
        p = directory / item['file']
        if hashlib.sha256(p.read_bytes()).hexdigest() != item['sha256']:
            sys.exit(f'Input differs from the source lock: {p}')
PY
dpkg-source -x ibus_1.5.34~rc2-1ubuntu0.1.dsc ibus
cd ibus
cp "$recipe/engineproxy-cancel-use-after-free.patch" debian/patches/
printf '%s\n' engineproxy-cancel-use-after-free.patch >>debian/patches/series
{ cat "$recipe/changelog-entry"; echo; cat debian/changelog; } >debian/changelog.new
mv debian/changelog.new debian/changelog
dpkg-buildpackage -b -us -uc
