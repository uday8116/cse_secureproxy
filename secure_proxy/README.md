# Secure Proxy Server with URL Filtering and Auto-Blacklisting

A Python-based secure proxy server that intercepts and filters HTTP/HTTPS traffic, featuring automatic blacklisting of malicious domains and a web-based admin interface.

## 🚀 Features

- **Proxy Server**: Intercepts and filters HTTP/HTTPS traffic on port 8080
- **URL & Domain Filtering**: Block or allow websites based on configurable whitelist/blacklist
- **Auto-Blacklisting**: Automatically blocks domains based on:
  - DNS resolution failures
  - Reputation monitoring
  - Suspicious patterns detection
- **Admin GUI**: Web interface (port 5001) to:
  - View real-time proxy access logs
  - Manage whitelist/blacklist entries
  - Monitor blocked requests
- **Detailed Logging**: Comprehensive logging of all proxy activities

## 📋 Prerequisites

- Python 3.x
- `pip` (Python package installer)

## ⚙️ Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/uday8116/cse_secureproxy.git
   cd secure_proxy
   ```

2. **Create a virtual environment** (optional but recommended):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows use `.venv\Scripts\activate`
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## ▶️ Running the Project

1. **Start the Proxy Server and Admin GUI**:
   ```bash
   python main.py
   ```

2. **Access the Admin GUI**:
   Open your web browser and navigate to: [http://localhost:5001](http://localhost:5001)

3. **Configure your Browser/System Proxy**:
   Set your browser or system to use the proxy server at:
   - **Host**: `localhost` (or `127.0.0.1`)
   - **Port**: `8080`

## 📁 Project Structure

| File | Description |
|------|-------------|
| `main.py` | Main entry point - starts proxy server and admin GUI |
| `proxy_core.py` | Core proxy server implementation |
| `filters.py` | URL and domain filtering logic |
| `monitor.py` | DNS failure and reputation monitoring |
| `admin_gui.py` | Flask-based admin web interface |
| `utils.py` | Utility functions and configuration |
| `blacklist.txt` | List of blocked domains |
| `whitelist.txt` | List of allowed domains |

## 🛡️ How It Works

1. **Request Interception**: All HTTP/HTTPS requests pass through the proxy
2. **Filter Check**: Each request is checked against whitelist/blacklist rules
3. **Auto-Blacklisting**: Domains with DNS failures or poor reputation are automatically blocked
4. **Logging**: All access decisions are logged for review in the admin GUI

## 📝 License

This project is for educational purposes as part of a Cybersecurity course.

## 👤 Author

Uday - [GitHub](https://github.com/uday8116)
