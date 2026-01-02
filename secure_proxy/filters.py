import os
import re
import threading
import time
from utils import BLACKLIST_FILE, WHITELIST_FILE, logger

class FilterEngine:
    def __init__(self):
        self.whitelist = set()
        self.blacklist = set()
        self.lock = threading.Lock()
        self.running = True
        
        # Initial load
        self.reload_rules()
        
        # Start background reloader
        self.reloader_thread = threading.Thread(target=self._auto_reload_loop, daemon=True)
        self.reloader_thread.start()
        
    def _auto_reload_loop(self):
        while self.running:
            time.sleep(1.0) # Check every 1 second
            self.reload_rules()

    def reload_rules(self):
        try:
            new_whitelist = self._load_file(WHITELIST_FILE)
            new_blacklist = self._load_file(BLACKLIST_FILE)
            
            # Use lock to ensure thread safety during swap
            with self.lock:
                # Optional: Only log if rules changed to avoid noise
                if new_blacklist != self.blacklist or new_whitelist != self.whitelist:
                    logger.info(f"Rules updated. Whitelist: {len(new_whitelist)}, Blacklist: {len(new_blacklist)}")
                    self.whitelist = new_whitelist
                    self.blacklist = new_blacklist
        except Exception as e:
            logger.error(f"Error reloading rules: {e}")

    def _load_file(self, filepath):
        domains = set()
        if os.path.exists(filepath):
            with open(filepath, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        domains.add(line.lower())
        return domains
    
    def is_blocked(self, domain):
        # FAST check (no file I/O)
        
        with self.lock:
            # Allow if explicitly whitelisted
            if domain in self.whitelist:
                return False
                
            # Check specific domain match
            if domain in self.blacklist:
                return True
            
            # Check wildcard/subdomain matches
            for blocked in self.blacklist:
                if domain.endswith("." + blocked) or domain == blocked:
                    return True
                
        return False
