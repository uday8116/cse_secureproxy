# Project Report: Secure Proxy Server with URL Filtering and Auto-Blacklisting

## 1. Project Title
**Secure Proxy Server with URL Filtering and Auto-Blacklisting**

## 2. Abstract
This project focuses on the design and implementation of a **Secure Proxy Server** tailored for enhancing local network security and monitoring. In an era where cyber threats are increasingly sophisticated, standard firewalls often fail to capture granular, application-level anomalies. This project addresses that gap by introducing a Python-based intermediary server that not only tunnels network traffic but actively inspects destination domains against rigid security policies.

The core innovation of this system is its **Auto-Blacklisting Mechanism**. Unlike static blocking tools, this system dynamically monitors connection health; repeated failures (such as DNS errors or 502 Bad Gateway responses) are treated as indicators of compromise—often signalling potential Command and Control (C2) beaconing or malware scanning attempts. Upon detecting such patterns, the system automatically appends the suspicious domain to a blacklist, effectively neutralizing the threat without human intervention. The project also features a user-friendly **Admin GUI** for real-time log visualization and rule management, making it a complete, self-contained security tool.

## 3. Objectives and Solution

### Objective 1: Restrict Access to Malicious Sites
*   **Context**: Users may inadvertently visit phishing sites or download malware from known bad actors.
*   **Solution**: Integrated a robust `FilterEngine` that serves as the gatekeeper for all outgoing requests. It cross-references every requested hostname against a persistent `blacklist.txt`.
*   **Mechanism**: If a user attempts to access `malicious-site.com`, the proxy intercepts the HTTP/HTTPS handshake and immediately terminates the connection, returning a `403 Forbidden` error page. This prevents the browser from ever establishing a data stream with the attacker.

### Objective 2: Real-time Threat Detection (Auto-Blacklisting)
*   **Context**: Modern malware often uses Domain Generation Algorithms (DGA) or rapid-flux domains that aren't yet on public blacklists. However, these often result in high connection failure rates.
*   **Solution**: Implemented a `ReputationMonitor` that tracks the "health" of connections to every unique domain.
*   **Mechanism**: The system maintains a sliding window of error counts. If a domain generates frequent `5xx` server errors or `DNS_FAIL` events (exceeding a threshold of 4), the monitor infers malicious or unstable behavior and programmatically enforces a block, updating the security policy in real-time.

### Objective 3: Ease of Management and Visibility
*   **Context**: Security tools are often command-line based and opaque, making it hard for administrators to see what is happening.
*   **Solution**: Developed a Flask-based **Admin Dashboard** running on a separate thread.
*   **Mechanism**: This GUI provides a live feed of the `proxy.log`, showing who is accessing what. It also offers a simple form to manually add or remove domains from the whitelist/blacklist, democratizing security management.

## 4. Problem Statement
The modern digital landscape is fraught with perils ranging from drive-by downloads to sophisticated ransomware attacks. A significant vulnerability in many small-to-medium networks is the lack of **egress filtering**—monitoring what data leaves the network. Combating this presents several challenges:
1.  **Reactive Defense**: Administrators typically block sites only *after* an attack has occurred.
2.  **Alert Fatigue**: Constant logs make it hard to spot the "needle in the haystack" (e.g., a single infected host beaconing out).
3.  **Complexity**: Enterprise proxy solutions are often expensive and overkill for smaller setups or educational purposes.
4.  **Silent Failures**: Malware trying to reach a taken-down C2 server results in failed connections that usually go unnoticed by standard firewalls.

## 5. Proposed Solution
The **Secure Proxy Server** proposes a lightweight, intelligent, and proactive defense system:
1.  **Proactive Blocking**: By utilizing a pre-populated blacklist, known threats are neutralized at the source.
2.  **Behavioral Analysis**: By monitoring error rates, the system turns "silent failures" into actionable intelligence, blocking domains that behave anomalously.
3.  **Transparency**: The Admin GUI brings visibility to network traffic, allowing admins to audit browsing habits and system performance easily.
4.  **Portability**: Written in standard Python, the tool is cross-platform and requires minimal dependencies, making it easy to deploy on any server or workstation.

## 6. Tools & Technologies Used
The project utilizes a robust stack of open-source technologies:
*   **Python 3.10+**: The core programming language, chosen for its readability and powerful networking libraries.
*   **`socket` & `select` modules**: These lowest-level networking interfaces allow for fine-grained control over TCP connections and non-blocking I/O multiplexing, essential for handling multiple proxy clients simultaneously.
*   **`http.server` & `http.client`**: Python's standard libraries for parsing HTTP protocols, simplifying the creation of a compliant web server.
*   **Flask Framework**: A micro web framework used to build the Admin GUI. It was selected for its simplicity and ability to run in a separate thread alongside the main proxy loop.
*   **HTML/CSS**: used for the frontend of the Admin Dashboard, providing a clean, responsive interface for log viewing.

## 7. Algorithms / Techniques Used

### Domain Filtering Algorithm
The filtering logic employs both **Exact Matching** and **Suffix Matching** to ensure comprehensive coverage.
1.  **Normalization**: All domains are converted to lowercase.
2.  **Whitelist Check**: If `domain` in `whitelist`, ACCESS GRANTED.
3.  **Blacklist Check**:
    *   Direct: If `domain` in `blacklist`, ACCESS DENIED.
    *   Wildcard: If `domain` ends with `.blocked_domain` (e.g., `ads.google.com` matches `google.com`), ACCESS DENIED.
4.  **Default**: If no rules match, ACCESS GRANTED.

### Auto-Blacklisting Heuristic
This algorithm transforms raw error logs into security rules.
*   **Data Structure**: A hash map (dictionary) tracking `ErrorCount` for each `TargetDomain`.
*   **Trigger Events**: 
    *   HTTP Status Codes: 500, 502, 503, 504 (Server Errors).
    *   Network Exceptions: `socket.gaierror` (DNS Resolution Failure), `ConnectionRefused`.
*   **Logic Flow**:
    ```python
    function log_error(domain, error_type):
        if error_type is CRITICAL:
            error_counts[domain] += 1
        
        if error_counts[domain] >= THRESHOLD (4):
            if domain not in whitelist:
                append_to_blacklist(domain)
                reload_filter_engine()
                log_warning(f"Auto-blocked {domain}")
    ```

## 8. Implementation Details

### Module 1: `proxy_core.py`
This is the heart of the system. It defines the `ProxyRequestHandler` class which inherits from `BaseHTTPRequestHandler`.
*   **`do_CONNECT()`**: Handles HTTPS traffic. Since the proxy cannot see inside encrypted SSL/TLS packets, it establishes a TCP tunnel. It connects to the target, sends a `200 Connection Established` to the client, and then shuffles bytes back and forth using `select()`.
*   **`do_GET()`**: Handles standard HTTP traffic. It parses the request, fetches the content from the remote server, and relays the response headers and body back to the client.

### Module 2: `filters.py`
Responsible for persistence and thread safety.
*   It loads `blacklist.txt` and `whitelist.txt` into memory sets for O(1) lookup speed.
*   It uses a `threading.Lock()` to prevent race conditions—ensuring that the proxy doesn't read the blacklist while the Admin GUI is writing to it.

### Module 3: `monitor.py`
The "brain" of the auto-defense system.
*   It sits passively observing the `ProxyRequestHandler`.
*   When a request fails, the handler notifies `monitor.py`.
*   The monitor checks its internal counters and triggers a blacklist update if necessary.

### Module 4: `admin_gui.py`
A Flask application running on `http://127.0.0.1:5000`.
*   **`/` Route**: Reads the last 50 lines of `proxy.log` and renders them in a scrolling text box.
*   **`/rules` Route**: Provides text areas to edit the blacklist and whitelist files directly from the browser.

## 9. Results
The following log extracts demonstrate the system in operation.

**System Initialization**:
The logs confirm that both the Admin interface and the Proxy Core started successfully, loading 6 initial blacklist rules.
```text
2026-01-04 17:17:20,799 - INFO - Admin GUI started on port 5000
2026-01-04 17:17:20,800 - INFO - Starting Proxy Server on 0.0.0.0:8080
2026-01-04 17:17:20,805 - INFO - Rules updated. Whitelist: 1, Blacklist: 6
```

**Security Enforcement (Blocking)**:
Here, a user attempted to access `chartgpt.com` (a typo-squatting or blacklisted domain). The filter caught it, logged the event, and returned a 403 error.
```text
2026-01-04 17:02:22,846 - INFO - 127.0.0.1 - code 403, message Access to chartgpt.com is BLOCKED by policy.
2026-01-04 17:02:22,846 - INFO - 127.0.0.1 - "GET http://chartgpt.com/ HTTP/1.1" 403 -
```

**Normal Traffic Flow**:
Standard background traffic (e.g., Firefox telemetry) is tunneled successfully via the `CONNECT` method.
```text
2026-01-04 17:05:42,951 - INFO - 127.0.0.1 - "CONNECT aus5.mozilla.org:443 HTTP/1.1" 200 -
2026-01-04 17:05:43,024 - INFO - 127.0.0.1 - "CONNECT incoming.telemetry.mozilla.org:443 HTTP/1.1" 200 -
```

## 10. Limitations
While effective, the current implementation has specific constraints:
1.  **HTTPS Visibilty**: The proxy uses HTTP Tunneling (`CONNECT`). This means it sees the *destination* (`google.com`) but not the *path* (`post/123`) or *payload* (password). Deep Packet Inspection (DPI) would be required to see content, which requires installing a root CA certificate on the client.
2.  **Stateless Filtering**: The filter does not track user sessions or time-based quotas (e.g., "allow 1 hour of YouTube").
3.  **Performance**: The `ThreadingHTTPServer` spawns a new thread for every connection. While robust for hundreds of users, this approach does not scale to tens of thousands of concurrent connections as efficiently as an asynchronous event loop (e.g., `asyncio` or Nginx).

## 11. Future Enhancements
To evolve this project into an enterprise-grade solution, the following features are proposed:
1.  **SSL/TLS Interception (MITM)**: generating dynamic certificates to decrypt HTTPS traffic, allowing the proxy to block specific URLs (e.g., blocking `facebook.com/games` while allowing `facebook.com`).
2.  **Machine Learning Anomaly Detection**: implementing a Random Forest or Neural Network model to analyze packet sizes and timing. This could detect data exfiltration attempts that don't necessarily generate error codes.
3.  **User Authentication**: Integrating with LDAP or Active Directory to enforce per-user policies (e.g., "Interns cannot access social media").
4.  **Database Backend**: Migrating from text files to a high-speed database like Redis or SQLite would improve rule lookup speeds to sub-millisecond latency.

## 12. Conclusion & Learning Outcomes
The **Secure Proxy Server** project serves as a proof-of-concept for actionable, automated network defense. It successfully moves beyond static firewall rules by implementing dynamic, behavior-based blocking.

**Key Learning Outcomes:**
*   **Socket Programming & Network Protocols**: Developed a profound understanding of the TCP/IP stack, the HTTP request/response lifecycle, and the mechanics of HTTP Tunneling.
*   **Concurrency & Thread Safety**: Mastered the use of Python's `threading` module to handle simultaneous clients and used `Locks` to manage shared resources (the blacklist) safely.
*   **System Architecture**: Gained experience in designing a multi-component system where a web server, a proxy core, and a monitoring agent interact seamlessly.
*   **Cybersecurity Defense Principles**: Learned how defensive tools view network traffic and the importance of monitoring "failure" signals as indicators of compromise.

## 13. References
This project relied on standard documentation and established networking literature:
1.  **Python 3.10 Documentation**: Specifically the `socket` and `http.server` library references. [https://docs.python.org/3/](https://docs.python.org/3/)
2.  **RFC 2616 (HTTP/1.1)**: The defining standard for Hypertext Transfer Protocol, used to ensure proxy compliance. [https://tools.ietf.org/html/rfc2616](https://tools.ietf.org/html/rfc2616)
3.  **RFC 2817**: Upgrading to TLS Within HTTP/1.1, explaining the `CONNECT` method. [https://tools.ietf.org/html/rfc2817](https://tools.ietf.org/html/rfc2817)
4.  **"Foundations of Python Network Programming"**: A key resource for understanding low-level socket operations and non-blocking I/O.
5.  **Flask Documentation**: For building the Admin GUI. [https://flask.palletsprojects.com/](https://flask.palletsprojects.com/)

## 14. Folder Structure
The codebase follows a modular design pattern, separating logic, configuration, and logs.

```
secure_proxy/
├── code/
│   ├── main.py          # Application entry point; orchestrates threads.
│   ├── proxy_core.py    # Request handling logic; the "engine" of the proxy.
│   ├── filters.py       # Rule management; loads and checks blacklists.
│   ├── monitor.py       # Security monitor; detects errors and updates rules.
│   ├── admin_gui.py     # Web interface for human operators.
│   └── utils.py         # Shared constants (PORTS, HOSTS) and logging setup.
│
├── dataset_or_logs/
│   ├── proxy.log        # Real-time append-only log of all traffic.
│   ├── blacklist.txt    # Persistent storage for blocked domains.
│   └── whitelist.txt    # Persistent storage for allowed domains.
│
└── report/
    └── Project_Report.md # This detailed documentation file.
```
