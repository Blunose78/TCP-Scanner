"""
Configuration Module - Ingot Scanner (Industrial Standard)
------------------------------------------------------
This module centralizes all environment-specific and visual settings for the 
service. By decoupling these from the logic, we allow for future migrations 
to cloud-based configuration providers (e.g., AWS Parameter Store) with 
zero changes to the core state machine.
"""

# --- SERVER SETTINGS ---
# 0.0.0.0 allows connections from any networked device (essential for RF scanners)
SERVER_HOST = '0.0.0.0'
SERVER_PORT = 5000

# Connection Timeouts (Seconds)
# If a scanner is completely silent for this duration, the thread will die gracefully.
SOCKET_TIMEOUT_SECS = 3600 # 1 hour of total idle time before reaping an inactive thread

# --- UI / HARDWARE COMPATIBILITY ---
UI_WIDTH = 40

UI_CHAR_HEADER = "="  # Used for stylized screen titles
UI_CHAR_SEP = "-"     # Used for visual grouping of metadata

# Some older Windows CE terminals throw garbage text when receiving standard ANSI colors. 
# Toggle this to False if your fleet uses legacy hardware.
ENABLE_ANSI_COLORS = True

# Standard ASCII bell. Replace this with specific hardware escape sequences 
# if your Zebra/Honeywell scanners have custom vibration/audio profiles configured.
CUSTOM_BEEP_SEQ = "\a"

# --- DATA SETTINGS ---
TIMESTAMP_FORMAT = "%Y-%m-%d_%H-%M-%S"

# --- LOGGING SETTINGS ---
LOG_FILE = "scanner_server.log"
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(threadName)s: %(message)s"

# --- EMAIL EXPORT CONFIGURATION ---
# Toggle this to False to securely disable emails without crashing the app
ENABLE_EMAIL_NOTIFICATIONS = True

# Standard SMTP Relay (e.g., localhost for EC2 internal Postfix, or smtp.gmail.com)
SMTP_HOST = "localhost"
SMTP_PORT = 25 # typically 587 for TLS, 465 for SSL, or 25 for local unencrypted relay

# Leave blank if using a local unauthenticated relay
SMTP_USERNAME = ""
SMTP_PASSWORD = ""

# Required Addresses
EMAIL_SENDER = "scanner-daemon@yourdomain.com"
EMAIL_RECIPIENT = "admin@yourdomain.com"
