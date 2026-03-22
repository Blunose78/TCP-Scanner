"""
Terminal IO Module - Ingot Scanner (Industrial Standard)
------------------------------------------------------
This module provides a robust TCP-to-ANSI bridge. It handles the low-level 
socket communication and translates it into high-level terminal operations 
(colors, beeps, screen clearing).

Handheld Compatibility:
- Designed to work with Zebra/Intermec/Honeywell RF terminals.
- Handles standard CRLF (\r\n) line endings.
- Uses ANSI/VT100 escape sequences for UI rendering.
"""

import time
import socket
import logging
from config import SOCKET_TIMEOUT_SECS

logger = logging.getLogger("IngotServer")

class TerminalIO:
    """
    Manages the bidirectional communication with the remote handheld scanner.
    """
    # ANSI Color Constants (VT100 Standard)
    COLOR_RED = "\033[91m"
    COLOR_GREEN = "\033[92m"
    COLOR_YELLOW = "\033[93m"
    COLOR_CYAN = "\033[96m"
    COLOR_RESET = "\033[0m"
    
    # ANSI Control Constants
    CLEAR_SCREEN = "\033[2J"
    CURSOR_HOME = "\033[H"
    
    # ASCII Bell (Hardware Beep/Vibrate trigger for Zebra devices)
    BEEP = "\a"

    def __init__(self, client_socket):
        """
        Initializes a buffered reader/writer for the client socket.
        
        Args:
            client_socket (socket): The active client TCP connection.
        """
        self.client_socket = client_socket
        # Apply the industrial timeout rule to prevent dead threads from piling up
        self.client_socket.settimeout(SOCKET_TIMEOUT_SECS)
        
        # Wrap the socket in a file-like object for easier line-based reading
        self.f = client_socket.makefile('rw', encoding='utf-8', newline='')
        self.is_connected = True

    def send(self, text):
        """
        Transmits raw text or ANSI sequences to the handheld.
        
        Args:
            text (str): The content to be rendered on the remote screen.
        """
        try:
            self.f.write(text)
            self.f.flush()
        except (BrokenPipeError, OSError) as e:
            logger.warning(f"Connection dropped during send: {e}")
            self.is_connected = False

    def receive(self):
        """
        Waits for and retrieves a line of input from the scanner.
        Handles the Enter/Carriage Return behavior.
        
        Returns:
            str: The stripped input string or None if disconnected.
        """
        try:
            line = self.f.readline()
            if not line:
                # Connection was closed by the remote peer gracefully
                logger.info("Scanner disconnected gracefully.")
                self.is_connected = False
                return None
            return line.strip()
        except socket.timeout:
            logger.warning(f"Scanner connection timed out after {SOCKET_TIMEOUT_SECS} seconds of inactivity.")
            self.is_connected = False
            return None
        except (OSError, ConnectionResetError) as e:
            logger.error(f"Scanner connection lost abruptly: {e}")
            self.is_connected = False
            return None

    def clear_screen(self):
        """Sends the ANSI escape sequence to wipe the terminal and reset cursor."""
        self.send("\033[2J\033[H")

    def disconnect(self):
        """Gracefully shuts down the session with a visual farewell message."""
        self.clear_screen()
        self.send(f"{self.COLOR_GREEN}SESSION ENDED. DISCONNECTING...{self.COLOR_RESET}\r\n")
        # Give the operator time to read the message before the socket drops
        time.sleep(2)
        try:
            self.client_socket.close()
        except:
            pass
        self.is_connected = False
