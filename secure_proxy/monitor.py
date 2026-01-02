import time
from collections import defaultdict
from utils import logger, add_to_list, BLACKLIST_FILE

class ReputationMonitor:
    def __init__(self, filter_engine):
        self.access_counts = defaultdict(int)
        self.error_counts = defaultdict(int)
        self.filter_engine = filter_engine
        # Thresholds for auto-blacklisting
        self.ERROR_THRESHOLD = 4  # Number of errors before blocking
        self.SUSPICIOUS_THRESHOLD = 100 # Number of accesses in short time (basic rate limit, optional)

    def log_access(self, domain):
        self.access_counts[domain] += 1
        # In a real system, we'd reset counts periodically or use a sliding window

    def log_error(self, domain, error_code):
        # We focus on connection errors or 404s/500s which might indicate scanning or dead C2 servers
        if error_code in [404, 500, 502, 503, 504] or error_code == 'DNS_FAIL':
            self.error_counts[domain] += 1
            self.check_reputation(domain)

    def check_reputation(self, domain):
        if self.filter_engine.is_blocked(domain):
            return

        if self.error_counts[domain] >= self.ERROR_THRESHOLD:
            logger.warning(f"Auto-blacklisting {domain} due to high error rate ({self.error_counts[domain]})")
            add_to_list(BLACKLIST_FILE, domain)
            self.filter_engine.reload_rules()
