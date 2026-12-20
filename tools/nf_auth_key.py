# /// script
# requires-python = ">=3.8"
# dependencies = ["websocket-client>=1.6", "pycryptodomex>=3.15"]
# ///
"""Create an NFAuthentication.key file for the Netflix Kodi add-on.

Works on Windows, macOS and Linux with Chrome, Chromium, Brave or Microsoft Edge installed.
Run it on a normal computer (not on the Kodi box), log in to Netflix in the browser window it
opens, and it writes NFAuthentication.key next to this script and shows you a 4-digit PIN.
Copy the file to the Kodi device and choose "Login with Authentication key" in the add-on.

    uv run nf_auth_key.py                 (uv installs the two dependencies itself)
or
    pip install websocket-client pycryptodomex
    python nf_auth_key.py

What it does, so you can check it: it starts the browser with a NEW, empty, temporary profile
(your normal browser profile, passwords and cookies are never touched), waits until you are
logged in, reads only the cookies of that temporary profile, keeps the netflix.com ones,
encrypts them with the PIN (AES-CBC, same format as the original CastagnaIT tool) and deletes
the temporary profile. Nothing is sent anywhere except to netflix.com by the browser itself.

The key expires after 5 days. Delete the file once you have logged in with it: anyone with the
file and the PIN can use your Netflix login.

SPDX-License-Identifier: MIT
"""
import base64
import json
import os
import platform
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

try:
    import websocket  # websocket-client
    from Cryptodome.Cipher import AES
    from Cryptodome.Util import Padding
except ImportError:
    sys.exit('Missing packages. Run:  pip install websocket-client pycryptodomex\n'
             '(or run this script with:  uv run nf_auth_key.py)')

APP_VERSION = '1.0.0'
LOGIN_URL = 'https://www.netflix.com/login'
LOGIN_TIMEOUT = 10 * 60
KEY_DAYS = 5
NEEDED_COOKIES = ('nfvdid', 'SecureNetflixId', 'NetflixId')


def find_browser():
    system = platform.system()
    if system == 'Windows':
        roots = [os.environ.get(v, '') for v in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA')]
        rel = [r'Google\Chrome\Application\chrome.exe', r'BraveSoftware\Brave-Browser\Application\brave.exe',
               r'Chromium\Application\chrome.exe', r'Microsoft\Edge\Application\msedge.exe']
        candidates = [os.path.join(r, p) for r in roots if r for p in rel]
    elif system == 'Darwin':
        candidates = ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                      '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser',
                      '/Applications/Chromium.app/Contents/MacOS/Chromium',
                      '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge']
    else:
        candidates = [shutil.which(n) for n in ('google-chrome', 'google-chrome-stable', 'chromium',
                                                'chromium-browser', 'brave-browser', 'brave',
                                                'microsoft-edge')]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    sys.exit('No supported browser found. Install Google Chrome, Chromium, Brave or Microsoft Edge.\n'
             'Note: Snap/Flatpak browsers on Linux may not work, use the .deb/.rpm version.')


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


class DevTools:
    """Minimal Chrome DevTools Protocol client for one page."""

    def __init__(self, port):
        deadline = time.time() + 30
        while True:
            try:
                with urllib.request.urlopen(f'http://127.0.0.1:{port}/json', timeout=3) as r:
                    pages = [p for p in json.load(r) if p.get('type') == 'page']
                if pages:
                    break
            except OSError:
                pass
            if time.time() > deadline:
                sys.exit('The browser did not start its debug port. Close all its windows and try again.')
            time.sleep(0.5)
        self.ws = websocket.create_connection(pages[0]['webSocketDebuggerUrl'], timeout=30,
                                              suppress_origin=True)
        self.msg_id = 0

    def call(self, method, **params):
        self.msg_id += 1
        self.ws.send(json.dumps({'id': self.msg_id, 'method': method, 'params': params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get('id') == self.msg_id:
                if 'error' in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get('result', {})

    def current_url(self):
        hist = self.call('Page.getNavigationHistory')
        return hist['entries'][hist['currentIndex']]['url']


def wait_for_login(dt):
    print('\nLog in to Netflix in the browser window (and choose a profile if it asks).')
    print('Waiting for you... (max 10 minutes)')
    deadline = time.time() + LOGIN_TIMEOUT
    while time.time() < deadline:
        try:
            if '/browse' in dt.current_url():
                time.sleep(3)  # let the page finish setting its cookies
                return
        except (RuntimeError, websocket.WebSocketException, KeyError):
            pass
        time.sleep(1)
    sys.exit('Timed out waiting for the login. Run the script again.')


def check_membership(dt):
    html = dt.call('Runtime.evaluate', expression='document.documentElement.outerHTML',
                   returnByValue=True).get('result', {}).get('value', '')
    if 'membershipStatus' in html and '"membershipStatus":"CURRENT_MEMBER"' not in html:
        sys.exit('This Netflix account is not active (not confirmed, renewed or reactivated). '
                 'Fix that on netflix.com first.')


def encrypt(data, pin):
    cipher = AES.new((pin * 4).encode('utf-8'), AES.MODE_CBC, b'\x00' * 16)
    return base64.b64encode(cipher.encrypt(Padding.pad(json.dumps(data).encode('utf-8'), 16)))


def main():
    browser = find_browser()
    port = free_port()
    profile = tempfile.mkdtemp(prefix='nfauthkey-')
    print(f'Using browser: {browser}')
    proc = subprocess.Popen([browser, f'--user-data-dir={profile}', f'--remote-debugging-port={port}',
                             '--remote-allow-origins=*', '--no-first-run', '--no-default-browser-check',
                             LOGIN_URL], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        dt = DevTools(port)
        dt.call('Network.enable')
        dt.call('Page.enable')
        wait_for_login(dt)
        check_membership(dt)
        cookies = dt.call('Network.getAllCookies').get('cookies', [])
        cookies = [c for c in cookies if 'netflix' in c.get('domain', '')]
        missing = [n for n in NEEDED_COOKIES if not any(c['name'] == n for c in cookies)]
        if missing:
            sys.exit(f'Login cookies not found ({", ".join(missing)}). Log in again and wait until '
                     'the Netflix home page with your titles is shown.')
        pin = f'{secrets.randbelow(9000) + 1000}'
        data = {'app_name': 'NFAuthenticationKey',
                'app_version': APP_VERSION,
                'app_system': {'Windows': 'Windows', 'Darwin': 'MacOS'}.get(platform.system(), 'Linux'),
                'app_author': 'Roccodt',
                'timestamp': int(time.time()) + KEY_DAYS * 86400,
                'data': {'cookies': cookies}}
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'NFAuthentication.key')
        with open(out, 'wb') as f:
            f.write(encrypt(data, pin))
        print('\nDone!')
        print(f'  File: {out}')
        print(f'  PIN:  {pin}')
        print(f'  Valid until: {time.strftime("%Y-%m-%d %H:%M", time.localtime(data["timestamp"]))}')
        print('\nCopy the file to your Kodi device, open the Netflix add-on, choose "Authentication key",')
        print('select the file and enter the PIN. Delete the file afterwards.')
    finally:
        try:
            dt.ws.close()
        except Exception:  # pylint: disable=broad-except
            pass
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == '__main__':
    main()
