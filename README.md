# app-min-versions

Galaxy Store minimum-version files. The Galaxy builds of our apps read `https://sathvic-kollu.github.io/app-min-versions/<package>.json` on start and show a blocking "Update required" screen when their versionCode is below `min_version_code`. Play builds use Play In-App Updates and do not read these files. Served by GitHub Pages; this repo is public and holds only these files and their check (no secrets, no app code, no tracking).

## Format (one file per package, `<package>.json`)

    {"min_version_code": 0, "store_url": "samsungapps://ProductDetail/<package>", "store": "samsungapps://ProductDetail/<package>"}

- `min_version_code`: integer. Installed versionCode below it is blocked. `0` (or missing/invalid) means nobody is blocked.
- `store_url` and `store`: the same store link under both key names, because the apps read different keys. Always `samsungapps://ProductDetail/<package>`.
- Keep it one small flat object (apps cap the body at ~4 KB and parse with simple matchers).

## Raising a minimum version

1. Ship the new build to Galaxy Store and wait until it is 100% live (visible and installable for users in the store, not just "approved").
2. Only then record that build in `tools/galaxy-live.json` (versionCode and version name from a Seller Portal read, with the date) and set `min_version_code` in the package's file.
3. Open a pull request. The `check` workflow (`python3 -I tools/check.py`) refuses a value above the recorded live versionCode, and a record whose version name is not what the public Galaxy Store shows. Merge only when it is green, wait for Pages to deploy, and curl the URL to confirm.
4. Never set a value above the highest live Galaxy versionCode: users would be blocked with no update to install.
5. To undo, set it back to `0` (or a lower code).

## Fail-open behaviour

Every app lets the user in on any problem: offline, 5 s timeout, HTTP error (including 404 for a missing file), malformed JSON, missing key, Galaxy Store app not installed. A new app's file may therefore be absent or `0` until it is needed; blocking only happens on a valid answer that is above the installed versionCode. GitHub Pages caches for a few minutes, so changes are not instant.
