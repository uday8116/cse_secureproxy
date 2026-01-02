import logging
import os
import threading

# Configuration
PROXY_HOST = '0.0.0.0'
PROXY_PORT = 8080
ADMIN_HOST = '0.0.0.0'
ADMIN_PORT = 5001

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BLACKLIST_FILE = os.path.join(BASE_DIR, 'blacklist.txt')
WHITELIST_FILE = os.path.join(BASE_DIR, 'whitelist.txt')
LOG_FILE = os.path.join(BASE_DIR, 'proxy.log')

# Ensure files exist
if not os.path.exists(BLACKLIST_FILE):
    open(BLACKLIST_FILE, 'w').close()
if not os.path.exists(WHITELIST_FILE):
    open(WHITELIST_FILE, 'w').close()

def setup_logger(name='ProxyLogger'):
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    
    # File Handler
    file_handler = logging.FileHandler(LOG_FILE)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # Console Handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    return logger

logger = setup_logger()

# Thread-safe log reader for GUI
def get_recent_logs(n=100):
    if not os.path.exists(LOG_FILE):
        return []
    with open(LOG_FILE, 'r') as f:
        lines = f.readlines()
        return lines[-n:][::-1] # Last n lines, reversed

def add_to_list(filename, domain):
    try:
        with open(filename, 'a') as f:
            f.write(f"\n{domain.strip()}")
        return True
    except Exception as e:
        logger.error(f"Error writing to {filename}: {e}")
        return False

def get_list_content(filename):
    if not os.path.exists(filename):
        return ""
    with open(filename, 'r') as f:
        return f.read()

def save_list_content(filename, content):
    try:
        with open(filename, 'w') as f:
            f.write(content)
        return True
    except Exception as e:
        logger.error(f"Error saving {filename}: {e}")
        return False
