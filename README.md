# Netflix add-on for Kodi: maintained community fork

[![CI](https://github.com/Roccodt/plugin.video.netflix/actions/workflows/ci.yml/badge.svg)](https://github.com/Roccodt/plugin.video.netflix/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Roccodt/plugin.video.netflix)](https://github.com/Roccodt/plugin.video.netflix/releases)
[![Kodi](https://img.shields.io/badge/kodi-19%20|%2020%20|%2021-blue)](https://kodi.tv/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE.md)

The original add-on by [CastagnaIT](https://github.com/CastagnaIT/plugin.video.netflix) is no longer
developed (last release 1.23.5, August 2025), and Netflix has changed its website several times since then.
This fork collects the fixes the community has made since, tests them, and ships them through a
**Kodi repository with automatic updates**, so a fix reaches your Kodi without you doing anything.

It uses the same add-on id (`plugin.video.netflix`), so it replaces the original add-on and keeps your
settings and library.

> Not affiliated with Netflix. "Netflix" is a trademark of Netflix, Inc. You need your own Netflix
> account. The use of this add-on may not be legal in your country; check your local laws.

## What is fixed compared to the original 1.23.5

- Browsing, profiles, lists and search after the 2026 Netflix API changes
  (go-vegan's netflix-api-fixes 19 and jesubiag's fixes, via [lekma](https://github.com/lekma/plugin.video.netflix))
- Login with an Authentication key (the password check Netflix removed no longer blocks the login)
- Black picture / sound only ("Decrypt Sample returns failure"): the H.264 formats that cannot be decrypted are no longer requested
- Licence refused (`DEVICE_EOL_FINAL`): current Chrome user agent ([SchapplM](https://github.com/SchapplM/plugin.video.netflix))
- Black picture after the adverts on the ADS plan ([blauesgruen](https://github.com/blauesgruen/plugin.video.netflix))
- Missing posters and fan art ([lockpicker](https://github.com/lockpicker/plugin.video.netflix))
- A new, open-source tool to create the Authentication key on Windows, macOS and Linux ([tools/nf_auth_key.py](tools/nf_auth_key.py))

See [changelog.txt](changelog.txt) for every release.

## Install

### 1. Prerequisites

- Kodi 19 or newer (Kodi 21 "Omega" recommended)
- **InputStream Adaptive** and **InputStream Helper**: Kodi installs these itself the first time you play something.
  On Linux distributions (Ubuntu, Debian, Raspberry Pi OS) install them with the package manager instead:
  ```
  sudo apt install kodi-inputstream-adaptive python3-pycryptodome
  ```
- The **Widevine** library: InputStream Helper offers to install it the first time you play a video; answer Yes.

### 2. Add the repository (once)

**Option A, from Kodi (easiest, no computer needed)**
1. Kodi → Settings → **File manager** → **Add source**
2. Enter `https://roccodt.github.io/plugin.video.netflix/` and name it `roccodt`
3. Settings → **Add-ons** → **Install from zip file** → `roccodt` → `repository.roccodt-1.0.0.zip`
   (if Kodi asks, allow installing from unknown sources first: Settings → System → Add-ons → Unknown sources)

**Option B, with a downloaded file**
1. Download the repository zip from the [latest release](https://github.com/Roccodt/plugin.video.netflix/releases/latest)
   (`repository.roccodt-x.x.x.zip`) and copy it to the Kodi device (USB stick, network share…)
2. Settings → **Add-ons** → **Install from zip file** → choose the file

### 3. Install Netflix

Settings → **Add-ons** → **Install from repository** → **Roccodt Repository** → **Video add-ons** → **Netflix** → Install.

If you already had the original Netflix add-on, Kodi updates it to this version (higher version number).
Kodi now checks the repository regularly and installs new fixes automatically
(Settings → System → Add-ons → Updates: "Install updates automatically").

## Log in with an Authentication key

Netflix blocks logging in with e-mail and password from Kodi, so you log in once in a normal web
browser on a computer, and a small tool turns that login into a file (the *Authentication key*) that
Kodi can use. The key file is protected with a 4-digit PIN and is valid for 5 days; once Kodi is
logged in, the key is not needed any more.

### Make the key (on a Windows, Mac or Linux computer, not on the Kodi box)

You need **Google Chrome, Chromium, Brave or Microsoft Edge** and **Python 3.8+**.

1. Download [`nf_auth_key.py`](https://raw.githubusercontent.com/Roccodt/plugin.video.netflix/main/tools/nf_auth_key.py)
   (right-click → Save link as)
2. Open a terminal / command prompt in the folder where you saved it and run **one** of:
   ```
   uv run nf_auth_key.py
   ```
   (if you have [uv](https://docs.astral.sh/uv/), it installs what is needed by itself), or
   ```
   pip install websocket-client pycryptodomex
   python nf_auth_key.py
   ```
3. A browser window opens on the Netflix login page. Log in and pick your profile.
4. When Netflix shows your titles, the tool closes the browser and prints the **PIN**. The file
   `NFAuthentication.key` is saved next to the script.

The tool uses a new, temporary browser profile: your normal browser, its passwords and cookies are not
touched, and the temporary profile is deleted at the end. Read the script, it is short.

Key files from the original CastagnaIT tools also still work with this add-on.

### Use the key in Kodi

1. Copy `NFAuthentication.key` to the Kodi device (USB stick, network share, or the Kodi `userdata` folder)
2. Open the Netflix add-on → choose **Authentication key** → select the file → enter the **PIN**
3. Enter your Netflix password when asked (Netflix can no longer check it at this step, so type it
   carefully; it is only stored, encrypted, for the add-on's own use)
4. Delete the key file: anyone with the file and the PIN can use your Netflix login for 5 days

## Video quality and devices

Netflix gives the best quality only to certified devices. With this add-on:

| System | Typical quality | Notes |
| --- | --- | --- |
| Raspberry Pi, LibreELEC, CoreELEC, OSMC, Linux | up to 1080p, often 540p–720p | software Widevine (L3) |
| Android TV boxes | up to 1080p / 4K on Netflix-certified L1 devices | uncertified boxes may not play |
| Windows, macOS | usually not playable | Netflix refuses the licence on these systems |
| iOS / tvOS | not supported | |

## Known problems

- **Profiles locked with a PIN**: Netflix removed the address that checks the profile PIN. Opening a
  PIN-locked profile shows an error instead of quietly skipping your parental lock. Remove the lock in
  your Netflix account, or use another profile.
- **Raspberry Pi / ARM, Widevine or InputStream Helper 0.8.6 problems**: if Kodi cannot install or
  load Widevine after an update, install InputStream Helper **0.8.5** and switch off its automatic
  updates (details in [upstream issue #1804](https://github.com/CastagnaIT/plugin.video.netflix/issues/1804)).
- Live and interactive titles are not supported. The mobile plan is not supported.

## Something does not work

1. In the add-on settings → **Expert** → turn on **Enable debug logging**
2. In Kodi → Settings → System → Logging → turn on **Enable debug logging**
3. Do what fails, then upload the log with the [Kodi log uploader](https://paste.kodi.tv) or attach `kodi.log`
4. Open an [issue](https://github.com/Roccodt/plugin.video.netflix/issues) with your device, Kodi
   version, add-on version and the log link

The log does not contain your password, but it can contain your e-mail address: check before posting.

## For contributors and maintainers

- Branch `main` = what is released. Fixes come in as pull requests; CI compiles, lints, runs the
  tests, builds the zips and runs the official Kodi add-on checker.
- Build locally (Python standard library only): `python tools/build_repo.py` → `dist/`
- Release: raise the `version` in `addon.xml`, add a section to `changelog.txt`, commit, then
  `git tag v<version> && git push origin v<version>`. The Release workflow builds everything, publishes
  the repository on GitHub Pages and creates the GitHub release; every Kodi with the repository
  installed updates itself.
- Upstream and other forks are kept as git remotes to pick up their fixes (`git cherry-pick -x`).

## Credits and licence

Original add-on: [CastagnaIT](https://github.com/CastagnaIT/plugin.video.netflix) and contributors.
2026 API fixes: go-vegan, jesubiag, [lekma](https://github.com/lekma/plugin.video.netflix). Other fixes:
SchapplM, blauesgruen, lockpicker, jankofron and everyone reporting in the upstream issues.

Licensed under the [MIT License](LICENSE.md).
