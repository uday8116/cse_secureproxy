import http.server
import http.client
import socket
import select
from urllib.parse import urlparse
from utils import logger, PROXY_HOST, PROXY_PORT
from filters import FilterEngine
from monitor import ReputationMonitor

class ProxyRequestHandler(http.server.BaseHTTPRequestHandler):
    
    # These will be set by the server class
    filter_engine = None
    monitor = None

    def __init__(self, *args, **kwargs):
        self.protocol_version = "HTTP/1.1" # Try to persist connection
        super().__init__(*args, **kwargs)

    def log_message(self, format, *args):
        # Override to use our logger
        logger.info(f"{self.client_address[0]} - {format % args}")

    def do_CONNECT(self):
        """Handle HTTPS tunneling (CONNECT method)."""
        host_port = self.path
        if ':' in host_port:
            host, port = host_port.split(':')
            port = int(port)
        else:
            host = host_port
            port = 443

        self.monitor.log_access(host)

        if self.filter_engine.is_blocked(host):
            self.send_error(403, f"Access to {host} is BLOCKED by policy.")
            return

        try:
            # Connect to destination
            target_sock = socket.create_connection((host, port))
            self.send_response(200, 'Connection Established')
            self.end_headers()
            
            # Tunnel data
            self._tunnel(self.connection, target_sock, host)
        except Exception as e:
            self.monitor.log_error(host, 'DNS_FAIL')
            self.send_error(502, f"Bad Gateway: {e}")

    def do_GET(self):
        self._handle_http_request()

    def do_POST(self):
        self._handle_http_request()

    def do_PUT(self):
        self._handle_http_request()
    
    def do_DELETE(self):
        self._handle_http_request()

    def do_HEAD(self):
        self._handle_http_request()

    def _handle_http_request(self):
        url = self.path
        # If it's an absolute URL (common in proxy requests), parse it
        if not url.startswith('http'):
            # In transparent mode or some configs, it might be relative, but usually proxies get absolute
            # If relative, we assume host from header, but standard proxies receive absolute URI
            pass 
        
        parsed = urlparse(url)
        host = parsed.netloc
        if not host and 'Host' in self.headers:
            host = self.headers['Host']
            
        # Remove port if present for filtering
        domain = host.split(':')[0] if host else ""
        
        self.monitor.log_access(domain)

        if self.filter_engine.is_blocked(domain):
            self.send_error(403, f"Access to {domain} is BLOCKED by policy.")
            return

        # Forward request
        try:
            self._proxy_request(url, self.command, self.headers)
        except Exception as e:
            self.monitor.log_error(domain, 500)
            self.send_error(500, f"Proxy Error: {e}")

    def _proxy_request(self, url, method, headers):
        # Basic implementation using urllib (requests might be heavier, sticking to stdlib/simple)
        # However, http.client is lower level. Let's use basic socket or http.client.
        # For simplicity and robustness in this demo, let's use requests logic slightly adapted or just http.client
        
        parsed = urlparse(url)
        protocol = parsed.scheme
        host = parsed.netloc
        path = parsed.path
        if parsed.query:
            path += "?" + parsed.query
        
        if not host:
             # Fallback if parsing failed or relative path
             host = headers.get('Host')
        
        if not host:
            self.send_error(400, "Bad Request: No Host")
            return

        target_port = 80
        if ':' in host:
            host_clean, p = host.split(':')
            target_port = int(p)
            host = host_clean # for connection
        
        conn = http.client.HTTPConnection(host, target_port)
        
        # Clean headers (hops)
        headers_to_send = {k: v for k, v in headers.items() if k.lower() not in ['proxy-connection', 'connection', 'host']}
        headers_to_send['Host'] = host
        headers_to_send['Connection'] = 'close' # Simplify life by closing

        content_len = int(headers.get('Content-Length', 0))
        body = None
        if content_len > 0:
            body = self.rfile.read(content_len)

        try:
            conn.request(method, path, body, headers_to_send)
            response = conn.getresponse()
            
            self.send_response(response.status)
            for k, v in response.getheaders():
                self.send_header(k, v)
            self.end_headers()
            
            self.wfile.write(response.read())
            conn.close()
            
            if response.status >= 400:
                self.monitor.log_error(host, response.status)

        except Exception as e:
            logger.error(f"Request failed: {e}")
            raise e

    def _tunnel(self, client_sock, target_sock, host):
        sockets = [client_sock, target_sock]
        # Reduce timeout to allow frequent checks for blocking status
        timeout = 1.0 
        while True:
            # Check if domain was added to blacklist mid-connection
            if self.filter_engine.is_blocked(host):
                logger.warning(f"Terminating active connection to {host} due to new blacklist rule.")
                break

            r, w, e = select.select(sockets, [], sockets, timeout)
            
            if not r and not e:
                # Timeout happened, loop back to check filter
                continue

            if e: break
            
            try:
                data_exchanged = False
                for sock in r:
                    other = target_sock if sock is client_sock else client_sock
                    data = sock.recv(4096)
                    if not data:
                        return
                    other.sendall(data)
                    data_exchanged = True
                
                # If we processed data, fast-loop (but maybe check filter every N bytes or force timeout logic? 
                # For simplicity, relying on the loop cycling or timeout. 
                # If high traffic, select returns immediately. We should check filter periodically.
                # Adding a check here might slow down throughput slightly but ensures safety.
                if data_exchanged and self.filter_engine.is_blocked(host):
                     logger.warning(f"Terminating active connection to {host} due to new blacklist rule.")
                     break

            except Exception:
                break
        
        target_sock.close()
        # Client sock closed by server framework or outer loop

class ProxyServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = True

    def __init__(self, server_address, handler_class):
        super().__init__(server_address, handler_class)
        self.filter_engine = FilterEngine()
        self.monitor = ReputationMonitor(self.filter_engine)
        handler_class.filter_engine = self.filter_engine
        handler_class.monitor = self.monitor
