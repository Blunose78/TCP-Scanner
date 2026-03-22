# Ingot Scanner: Operations & Deployment Guide

This document outlines how to deploy the TCP server in a production warehouse environment and how to configure the physical Radio Frequency (RF) handheld scanners to interface with it appropriately.

## 1. Server Deployment

### Prerequisites
- Python 3.10+ installed on the host machine.
- Local Network / WiFi access covering the warehouse floor.

### Running as a Background Service
For production, the server should not simply be run in an open command window, as it will die if the user logs out. 

**On Windows (using NSSM):**
1. Download NSSM (Non-Sucking Service Manager).
2. Open an administrative terminal and run: `nssm install IngotScanner`
3. Set the `Path` to `python.exe` and `Arguments` to the absolute path of `ingotscanner.py`.
4. Start the service. It will now automatically boot if the server reboots.

**On Linux (Systemd):**
Create a `/etc/systemd/system/ingotscanner.service` file:
```ini
[Unit]
Description=Ingot Scanner TCP Server
After=network.target

[Service]
ExecStart=/usr/bin/python3 /path/to/ingotscanner.py
Restart=always
User=scanneradmin

[Install]
WantedBy=multi-user.target
```

### Networking & Firewalls
The server by default listens on `0.0.0.0:5000`.
- **Inbound TCP Port 5000** must be explicitly opened in the Windows Defender / Linux `ufw` firewall to allow traffic from the warehouse Wi-Fi subnet.

---

## 2. Hardware Configuration (Handheld Scanners)

The application communicates purely over a Raw TCP Socket using raw byte streams. It does *not* utilize Telnet protocol negotiation codes.

### Terminal Emulation Software
If your Zebra, Motorola, or Honeywell devices use terminal emulation software (like Ivanti Velocity or Wavelink):
- **Host Type**: Configure the Host Type connection to **RAW** or **VT100** (Do not select Telnet or SSH).
- **IP Address**: The internal static IP of the server running `ingotscanner.py`.
- **Port**: `5000`

### Barcode Suffix Configuration
The system relies on the `\n` (Newline/Enter) character to detect when a barcode transaction is complete. You must configure the physical laser scanner's "Data Formatting" settings to append an Enter/Return keystroke.
- **Zebra DataWedge**: Go to Basic Data Formatting -> Check **Send ENTER key**.
- **Honeywell** : Configure the suffix to `0x0D 0x0A` (CR LF).

### Disabling ANSI Colors (Legacy Devices)
If you connect an incredibly old Windows CE device and see strange characters like `[91m` or `[2J` scattered across the screen:
1. Open `config.py` on the server.
2. Change `ENABLE_ANSI_COLORS = True` to `ENABLE_ANSI_COLORS = False`.
3. Restart the server. The UI will instantly downgrade to raw ASCII text that is compatible with 100% of devices.

---

## 3. Logs & Troubleshooting

All critical events, socket crashes, and data dumps are captured in `scanner_server.log`.

**Log Format:**
`[TIMESTAMP] [THREAD_ID] [LEVEL]: [MESSAGE]`

**Common Errors:**
- `Scanner connection lost abruptly`: The physical device walked out of WiFi range or was hard-reset by the operator. The server cleanly closed the loop.
- `Timeout waiting for input`: The operator left the scanner on a menu without scanning anything for `SOCKET_TIMEOUT_SECS`. The session was culled to free up memory.
