"""
Ingot Scanner Entry Point - Industrial Standard
----------------------------------------------
The main server script for the Ingot Scanner TCP service.
This module initializes a multi-threaded TCP server that listens for 
connections from RF handheld devices.

Architecture:
- Thread-per-Client: Each connected scanner gets its own ScannerSession thread.
- Daemon Threads: Ensures the server can shut down without waiting for lingering clients.
- Centralized Layout: Config is decoupled to config.py.
"""

import socket
import threading
import logging
import sys
from config import SERVER_HOST, SERVER_PORT, LOG_FILE, LOG_FORMAT
from session import ScannerSession

# Configure the centralized logging system
logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("IngotServer")

def handle_client(client_socket, address):
    """
    Bridge function that spawns a stateful session for a new connection.
    
    Args:
        client_socket (socket): The low-level socket for the specific scanner.
        address (tuple): The IP and Port of the remote handheld.
    """
    logger.info(f"ACCEPTED SCANNER CONNECTION: {address}")
    # Initialize the high-level session controller
    session = ScannerSession(client_socket, address)
    session.run()

def start_server(host=SERVER_HOST, port=SERVER_PORT):
    """
    Initializes the TCP listener and enters the main accept loop.
    
    Args:
        host (str): Bound interface (defaulting to 0.0.0.0).
        port (int): Port to listen on (defaulting to 5000).
    """
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    # REUSEADDR: Critical for rapid restarts in industrial environments 
    # (prevents "Address already in use" during the OS cooldown period).
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    server.bind((host, port))
    server.listen(5)
    
    logger.info(f"INGOT SCANNER TCP SERVER: {host}:{port}")
    logger.info("SYSTEM READY. WAITING FOR HANDHELD CLIENTS...")
    
    try:
        while True:
            # Block until a scanner connects
            client_sock, address = server.accept()
            
            # Spawn a dedicated thread for this worker's session
            client_thread = threading.Thread(
                target=handle_client,
                args=(client_sock, address),
                daemon=True # Daemon=True ensures the process kills threads on exit
            )
            client_thread.start()
            
    except KeyboardInterrupt:
        logger.warning("SHUTDOWN COMMAND RECEIVED. TERMINATING SERVER.")
    finally:
        server.close()

if __name__ == "__main__":
    # Script entry point
    start_server()
