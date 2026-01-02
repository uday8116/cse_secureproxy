import sys
import os
import threading
import time
import urllib.request
import urllib.error
import unittest

# Add parent directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from proxy_core import ProxyServer, ProxyRequestHandler
from utils import PROXY_HOST, PROXY_PORT, BLACKLIST_FILE, WHITELIST_FILE, logger

class TestProxy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Clear rules
        with open(BLACKLIST_FILE, 'w') as f: f.write('')
        with open(WHITELIST_FILE, 'w') as f: f.write('')
        
        # Start Proxy in a thread
        cls.server = ProxyServer((PROXY_HOST, PROXY_PORT), ProxyRequestHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever)
        cls.thread.daemon = True
        cls.thread.start()
        time.sleep(1) # Wait for startup

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_1_allowed_access(self):
        print("\nTesting Allowed Access (example.com)...")
        proxy_url = f"http://{PROXY_HOST}:{PROXY_PORT}"
        proxy_handler = urllib.request.ProxyHandler({'http': proxy_url, 'https': proxy_url})
        opener = urllib.request.build_opener(proxy_handler)
        
        try:
            # We use example.com
            resp = opener.open('http://example.com', timeout=5)
            self.assertEqual(resp.getcode(), 200)
            print("Allowed Access: SUCCESS")
        except Exception as e:
            self.fail(f"Allowed access failed: {e}")

    def test_2_blocked_access(self):
        print("\nTesting Blocked Access...")
        with open(BLACKLIST_FILE, 'a') as f:
            f.write("\nexample.org")
            
        self.server.filter_engine.reload_rules()
        
        proxy_url = f"http://{PROXY_HOST}:{PROXY_PORT}"
        proxy_handler = urllib.request.ProxyHandler({'http': proxy_url})
        opener = urllib.request.build_opener(proxy_handler)
        
        try:
            opener.open('http://example.org', timeout=5)
            self.fail("Should have been blocked")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 403)
            print("Blocked Access: SUCCESS")
        except Exception as e:
            # If standard error, fail
            self.fail(f"Unexpected error: {e}")

    def test_3_auto_blacklisting(self):
        print("\nTesting Auto-Blacklisting...")
        domain = "bad-domain.test"
        monitor = self.server.monitor
        monitor.error_counts[domain] = 0
        
        # Trigger threshold
        for _ in range(5):
            monitor.log_error(domain, 500)
            
        with open(BLACKLIST_FILE, 'r') as f:
            content = f.read()
        
        self.assertIn(domain, content)
        print("Auto-Blacklisting: SUCCESS")
        
        self.assertTrue(self.server.filter_engine.is_blocked(domain))

if __name__ == '__main__':
    unittest.main()
