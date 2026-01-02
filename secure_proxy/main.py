import threading
import time
from proxy_core import ProxyServer, ProxyRequestHandler
from admin_gui import start_admin
from utils import PROXY_HOST, PROXY_PORT, logger

def run_proxy():
    logger.info(f"Starting Proxy Server on {PROXY_HOST}:{PROXY_PORT}")
    httpd = ProxyServer((PROXY_HOST, PROXY_PORT), ProxyRequestHandler)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()

def main():
    # Start Admin GUI in a separate thread
    admin_thread = threading.Thread(target=start_admin, daemon=True)
    admin_thread.start()
    logger.info(f"Admin GUI started on port 5000")

    # Run Proxy in Main Thread
    run_proxy()

if __name__ == "__main__":
    main()
