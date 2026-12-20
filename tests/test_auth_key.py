"""Round trip: a key made by tools/nf_auth_key.py must decrypt and be accepted by the add-on."""
import base64
import json
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
import nf_auth_key  # noqa: E402  pylint: disable=wrong-import-position,import-error

from Cryptodome.Cipher import AES  # noqa: E402
from Cryptodome.Util import Padding  # noqa: E402


class TestAuthKey(unittest.TestCase):
    def test_round_trip(self):
        cookies = [{'name': n, 'value': 'x' + n, 'domain': '.netflix.com', 'path': '/', 'expires': time.time() + 9999,
                    'size': 10, 'httpOnly': True, 'secure': True, 'session': False, 'sameSite': 'Lax'}
                   for n in nf_auth_key.NEEDED_COOKIES]
        cookies.append(dict(cookies[0], name='other', domain='.example.com'))
        data = {'app_name': 'NFAuthenticationKey', 'app_version': '1.0.0', 'app_system': 'Linux',
                'app_author': 'Roccodt', 'timestamp': int(time.time()) + 86400, 'data': {'cookies': cookies}}
        blob = nf_auth_key.encrypt(data, '4821')
        # same decryption as resources/lib/common/credentials.py _get_authentication_key_data
        cipher = AES.new(('4821' * 4).encode('utf-8'), AES.MODE_CBC, ('\x00' * 16).encode('utf-8'))
        decoded = json.loads(Padding.unpad(cipher.decrypt(base64.b64decode(blob)), 16).decode('utf-8'))
        self.assertEqual(decoded, data)
        from resources.lib.common import credentials  # pylint: disable=import-outside-toplevel
        prepared = credentials._prepare_authentication_key_data(decoded)  # pylint: disable=protected-access
        self.assertEqual(len(prepared['cookies']), 3)


if __name__ == '__main__':
    unittest.main()
