#!/usr/bin/env python3
"""Refuses a minimum version that could lock users out.

    python3 -I tools/check.py             all files, asks the public Galaxy Store
    python3 -I tools/check.py --offline   format and recorded versions only

A file `<package>.json` passes when:
  * it is one small JSON object with the right package links;
  * `min_version_code` is a whole number, 0 or more;
  * a value above 1 is not higher than the live Galaxy versionCode recorded in
    tools/galaxy-live.json, and the public Galaxy Store shows the recorded
    version name right now (the public page has no versionCode).
0 and 1 can block nobody. If the store can't be read, a value above 1 fails:
unknown is not live.
"""
import json
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIVE = ROOT / 'tools' / 'galaxy-live.json'
STORE = 'https://galaxystore.samsung.com/api/detail/'
MAX_BYTES = 4096


def whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


def public_version_name(package):
    request = urllib.request.Request(
        STORE + package, headers={'User-Agent': 'app-min-versions-check'})
    with urllib.request.urlopen(request, timeout=20) as response:
        detail = json.loads(response.read()).get('DetailMain')
    name = detail.get('contentBinaryVersion') if isinstance(detail, dict) else None
    return name if isinstance(name, str) and name else None


def check(package, raw, live, store_name):
    """Problems of one file. store_name(package) is None = not asked."""
    if len(raw) > MAX_BYTES:
        return ['larger than %d bytes' % MAX_BYTES]
    try:
        data = json.loads(raw.decode('utf-8'))
    except ValueError as error:
        return ['not valid JSON: %s' % error]
    if not isinstance(data, dict):
        return ['not a JSON object']
    problems = []
    link = 'samsungapps://ProductDetail/' + package
    for key in ('store_url', 'store'):
        if data.get(key) != link:
            problems.append('%s must be %s' % (key, link))
    minimum = data.get('min_version_code')
    if not whole(minimum) or minimum < 0:
        return problems + ['min_version_code must be a whole number, 0 or more']
    if minimum <= 1:
        return problems
    record = live.get(package)
    if not isinstance(record, dict) or not whole(record.get('version_code')) \
            or not isinstance(record.get('version_name'), str):
        return problems + ['minimum %d has no live version in tools/galaxy-live.json' % minimum]
    if minimum > record['version_code']:
        problems.append('minimum %d is above the live version %d: users would be '
                        'blocked with nothing to install' % (minimum, record['version_code']))
    if store_name is not None:
        try:
            shown = store_name(package)
        except Exception as error:  # network, HTTP or an unexpected answer
            return problems + ['Galaxy Store not readable (%s): live version unproven' % error]
        if shown != record['version_name']:
            problems.append('Galaxy Store shows %s, the record says %s' % (
                shown or 'no listing', record['version_name']))
    return problems


def main(arguments):
    if [a for a in arguments if a != '--offline']:
        sys.exit(__doc__)
    store_name = None if '--offline' in arguments else public_version_name
    live = json.loads(LIVE.read_text(encoding='utf-8'))
    files = sorted(ROOT.glob('*.json'))
    failed = 0 if files else 1
    for file in files:
        for problem in check(file.stem, file.read_bytes(), live, store_name):
            failed += 1
            print('FAIL %s: %s' % (file.name, problem))
    for package in sorted(live):
        if not (ROOT / (package + '.json')).is_file():
            failed += 1
            print('FAIL tools/galaxy-live.json: %s has no file here' % package)
    print('%d files, %d problems' % (len(files), failed))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
