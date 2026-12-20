#!/usr/bin/env python3
"""Build the installable zips and the Kodi repository (addons.xml) for this fork.

    python tools/build_repo.py            -> dist/  (ready to publish on GitHub Pages)
    python tools/build_repo.py --check    -> build + sanity checks only

dist/ layout (what Kodi expects from a repository):
    index.html                                   links, so "Add source" in Kodi's file manager can browse it
    addons.xml / addons.xml.md5                  list of add-ons + checksum (Kodi polls this to auto-update)
    repository.roccodt-<v>.zip                   the zip users install first (copy at the top for easy download)
    repository.roccodt/repository.roccodt-<v>.zip
    plugin.video.netflix/plugin.video.netflix-<v>.zip

Only the Python standard library is used, so it runs the same on Windows, macOS, Linux and in CI.
"""
import hashlib
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, 'dist')
REPO_DIR = os.path.join(ROOT, 'repository.roccodt')
PLUGIN_FILES = ['addon.py', 'addon.xml', 'service.py', 'LICENSE.md', 'README.md', 'changelog.txt',
                'LICENSES', 'resources']
SKIP = re.compile(r'(__pycache__|\.pyc$|\.pyo$|\.orig$|\.rej$|\.new$|\.bak|~$|\.DS_Store$)')


def addon_info(xml_path):
    root = ET.parse(xml_path).getroot()
    return root.get('id'), root.get('version'), root


def zip_addon(src_root, addon_id, version, members):
    out_dir = os.path.join(DIST, addon_id)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f'{addon_id}-{version}.zip')
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for member in members:
            path = os.path.join(src_root, member)
            if os.path.isfile(path):
                z.write(path, f'{addon_id}/{member}')
                continue
            for dirpath, dirnames, filenames in os.walk(path):
                dirnames[:] = sorted(d for d in dirnames if not SKIP.search(d))
                for name in sorted(filenames):
                    if SKIP.search(name):
                        continue
                    full = os.path.join(dirpath, name)
                    z.write(full, f'{addon_id}/' + os.path.relpath(full, src_root).replace(os.sep, '/'))
    # Kodi shows these next to the zip in the repository browser
    for extra in ('icon.png', 'fanart.jpg'):
        for cand in (os.path.join(src_root, extra), os.path.join(src_root, 'resources', 'media', extra)):
            if os.path.isfile(cand):
                shutil.copy2(cand, os.path.join(out_dir, extra))
                break
    return out


def write_addons_xml(xml_paths):
    parts = []
    for p in xml_paths:
        text = open(p, encoding='utf-8').read()
        text = re.sub(r'^\s*<\?xml[^>]*\?>\s*', '', text)
        parts.append(text.strip())
    body = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<addons>\n' + '\n'.join(parts) + '\n</addons>\n'
    with open(os.path.join(DIST, 'addons.xml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(body)
    md5 = hashlib.md5(body.encode('utf-8')).hexdigest()
    with open(os.path.join(DIST, 'addons.xml.md5'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(md5)
    return md5


def write_index(entries):
    links = '\n'.join(f'<a href="{e}">{e}</a><br>' for e in entries)
    html = ('<!DOCTYPE html>\n<html><head><meta charset="utf-8"><title>Roccodt Kodi repository</title></head><body>\n'
            '<h1>Roccodt Kodi repository</h1>\n'
            '<p>Install <b>repository.roccodt</b> zip in Kodi, then install Netflix from it. '
            'Instructions: <a href="https://github.com/Roccodt/plugin.video.netflix#readme">README</a></p>\n'
            f'{links}\n</body></html>\n')
    with open(os.path.join(DIST, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(html)


def check(zip_path, addon_id, version):
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        assert f'{addon_id}/addon.xml' in names, f'{zip_path}: addon.xml missing'
        assert all(n.startswith(addon_id + '/') for n in names), f'{zip_path}: files outside {addon_id}/'
        assert not [n for n in names if SKIP.search(n)], f'{zip_path}: junk files inside'
        root = ET.fromstring(z.read(f'{addon_id}/addon.xml'))
        assert root.get('version') == version
        if addon_id == 'plugin.video.netflix':
            for need in ('addon.py', 'service.py', 'resources/lib/run_addon.py', 'resources/settings.xml'):
                assert f'{addon_id}/{need}' in names, f'{need} missing from {zip_path}'
            bad = [n for n in names if n.endswith('.py') and b'\r\n' in z.read(n)]
            assert not bad, f'Windows line endings in {bad[:3]}'
    print(f'  ok  {os.path.relpath(zip_path, ROOT)} ({len(names)} files)')


def main():
    shutil.rmtree(DIST, ignore_errors=True)
    os.makedirs(DIST)
    plugin_id, plugin_ver, _ = addon_info(os.path.join(ROOT, 'addon.xml'))
    repo_id, repo_ver, repo_root = addon_info(os.path.join(REPO_DIR, 'addon.xml'))
    print(f'Building {plugin_id} {plugin_ver} and {repo_id} {repo_ver}')
    plugin_zip = zip_addon(ROOT, plugin_id, plugin_ver, PLUGIN_FILES)
    repo_members = sorted(f for f in os.listdir(REPO_DIR) if not SKIP.search(f))
    repo_zip = zip_addon(REPO_DIR, repo_id, repo_ver, repo_members)
    shutil.copy2(repo_zip, os.path.join(DIST, os.path.basename(repo_zip)))
    md5 = write_addons_xml([os.path.join(REPO_DIR, 'addon.xml'), os.path.join(ROOT, 'addon.xml')])
    write_index([os.path.basename(repo_zip), 'addons.xml', 'addons.xml.md5', f'{repo_id}/', f'{plugin_id}/'])
    check(plugin_zip, plugin_id, plugin_ver)
    check(repo_zip, repo_id, repo_ver)
    urls = [d.text for d in repo_root.iter() if d.tag in ('info', 'checksum', 'datadir')]
    assert urls and all(u.startswith('https://') for u in urls), 'repository urls must be https'
    ET.parse(os.path.join(DIST, 'addons.xml'))  # must be valid XML
    print(f'  ok  addons.xml (md5 {md5})')
    print(f'Done: {DIST}')


if __name__ == '__main__':
    try:
        main()
    except AssertionError as exc:
        sys.exit(f'BUILD CHECK FAILED: {exc}')
