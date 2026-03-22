"""
Session Module - Ingot Scanner (Industrial Standard)
--------------------------------------------------
This is the core "State Machine" or "Brain" of the application. It manages 
the logical workflow for a single operator from login to data persistence.

State Machine Flow:
1. INIT: Worker provides identification (User Name).
2. CONTAINER: Worker selects a physical asset (ISO 6346 Container).
3. SCANNING: Worker pulls the trigger to capture IDs (Barcodes/Ingots).
4. SUMMARY: Worker reviews the batch and commits to disk.
5. DISCONNECT: Graceful cleanup and socket closure.

Design Principles:
- Single-Focus Screens: Only one task or decision per screen.
- Defensive Input: All data is cleaned, uppercased, and validated.
- High-Contrast Alerts: Dedicated "Full-Page" acknowledgment for all errors.
"""

import time
from terminal_io import TerminalIO
import logging
from datetime import datetime
from ui.renderer import UIRenderer
from validators import verify_container_number
from storage import save_scan_results

logger = logging.getLogger("IngotServer")

class ScannerSession:
    """
    Encapsulates a single connection session with an RF handheld scanner.
    Maintains the state machine and session-specific data (barcodes, user).
    """
    # State Mapping Constants
    STATE_MENU = "MENU"           # Main system menu
    STATE_CONTAINER = "CONTAINER"       # Asset selection phase
    STATE_SCANNING = "SCANNING"        # Data capture phase
    STATE_SUMMARY = "SUMMARY"         # Review & Save phase
    STATE_DISCONNECT = "DISCONNECT"      # Terminate phase

    def __init__(self, client_socket, address):
        """
        Initializes the session infrastructure.
        
        Args:
            client_socket (socket): The TCP socket for this specific handheld.
            address (tuple): IP and Port of the remote device.
        """
        self.address = address
        self.term = TerminalIO(client_socket)
        self.ui = UIRenderer(self.term)
        
        # Volatile Session State
        self.current_state = self.STATE_MENU
        self.container = ""
        self.barcodes = []
        self.scanned_barcodes_set = set() # O(1) lookup duplicate protection
        self.last_barcode = ""
        self.scan_start_time = None
        self.scanned_containers = set() # Track what has been handled in this long-running session

    def run(self):
        """
        Main operation loop for the session thread.
        Routes the program flow based on the current_state.
        """
        try:
            while self.term.is_connected and self.current_state != self.STATE_DISCONNECT:
                # State Routing
                if self.current_state == self.STATE_MENU:
                    self._handle_menu()
                elif self.current_state == self.STATE_CONTAINER:
                    self._handle_container()
                elif self.current_state == self.STATE_SCANNING:
                    self._handle_scanning()
                elif self.current_state == self.STATE_SUMMARY:
                    self._handle_summary()
                    
        except Exception as e:
            logger.error(f"Session crashed unexpectedly for {self.address}: {e}")
            # Ensure the state machine gracefully exits on major faults
            self.current_state = self.STATE_DISCONNECT
            
        finally:
            logger.info(f"CLOSING CONNECTION: {self.address}")
            # Write partial data if the session crashed mid-scan?
            # For strict industrial adherence, we only save explicitly confirmed batches.
            # Thus, we just clean up the socket here.
            self.term.disconnect()

    def _handle_menu(self):
        """
        (MENU State) Main navigation hub.
        """
        self.ui.draw_menu_screen()
        self.ui.draw_prompt("SELECT OPTION")
        choice = self.term.receive()

        if choice is None:
            self.current_state = self.STATE_DISCONNECT
            return

        clean_choice = choice.strip()
        if clean_choice == "1":
            self.current_state = self.STATE_CONTAINER
        elif clean_choice == "2":
            self.current_state = self.STATE_DISCONNECT
        elif clean_choice == "":
            pass # Just refresh
        else:
            self.prompt_message("INVALID SELECTION. PLEASE USE 1 OR 2.", title="INPUT ERROR")

    def _handle_container(self):
        """
        (CONTAINER State) Processes the physical asset ID.
        Performs ISO 6346 validation and duplicate session checks.
        """
        # Note: error_msg is no longer used for inline alerts in this v7 state
        self.ui.draw_container_screen()
        self.ui.draw_prompt("CONTAINER NUMBER (PRESS ENTER TO EXIT)")
        container_input = self.term.receive()
        
        if container_input is None:
            self.current_state = self.STATE_DISCONNECT
            return

        # Empty Enter signals intent to Exit the scanning workflow
        if container_input == "":
            exit_confirm = self.prompt_yes_no(
                "EXIT SCANNER SESSION?\r\n\r\n1. YES\r\n2. NO", 
                title="CONFIRM EXIT"
            )
            if exit_confirm is None or exit_confirm:
                self.current_state = self.STATE_DISCONNECT
            return

        # Canonicalize the ID
        container_input = container_input.upper().strip()
        
        # Step 1: Algorithmic Check
        is_valid, error = verify_container_number(container_input)
        if not is_valid:
            # Full-page alert demands operator attention
            self.prompt_message(error, title="VALIDATION ERROR", beeps=2)
            return

        # Step 2: Session Guard (Prevent double-scanning the same container twice)
        if container_input in self.scanned_containers:
            self.prompt_message(
                f"DUPLICATE ERROR:\r\n{container_input} ALREADY SCANNED.", 
                title="DUPLICATE ALERT", 
                beeps=3
            )
            return

        # Success: Lock in the asset and start scanning
        self.container = container_input
        self.barcodes = []
        self.last_barcode = ""
        self.scan_start_time = datetime.now()
        self.current_state = self.STATE_SCANNING

    def _handle_scanning(self):
        """
        (SCANNING State) The core production loop.
        Captures barcodes and detects duplicates within the current batch.
        """
        self.ui.draw_scan_screen(self.container, self.barcodes, self.last_barcode)
        self.ui.draw_prompt("SCAN BARCODE (PRESS ENTER TO FINISH)")
        barcode = self.term.receive()
        
        if barcode is None:
            self.current_state = self.STATE_DISCONNECT
            return

        # Empty Enter signals batch completion
        if barcode == "":
            confirm = self.prompt_yes_no(
                "FINISH SCANNING?\r\n\r\n1. YES\r\n2. NO", 
                title="BATCH COMPLETE"
            )
            if confirm is None:
                self.current_state = self.STATE_DISCONNECT
            elif confirm:
                self.current_state = self.STATE_SUMMARY
            return

        # Canonicalize
        barcode = barcode.upper().strip()

        if not barcode:
            return
            
        # Optional: Allow operator to exit scanning phase manually
        if barcode == "":
            pass # handled natively by standard return logic
            
        # Core Business Rule: O(1) Duplicate Prevention
        if barcode in self.scanned_barcodes_set:
            self.ui.draw_alert_page("DUPLICATE SCAN", "BARCODE ALREADY IN BATCH", beeps=2)
            commit_dup = self.prompt_yes_no(
                "PROCEED ANYWAY?\r\n\r\n1. YES\r\n2. NO", 
                title="DUPLICATE ALERT",
                context_beeps=3,
                error_context=f"DUPLICATE DETECTED: {barcode}"
            )
            if commit_dup is None:
                self.current_state = self.STATE_DISCONNECT
                return
            if not commit_dup:
                return

        # Append to internal tracking state
        self.barcodes.append(barcode)
        self.scanned_barcodes_set.add(barcode)
        self.last_barcode = barcode

    def _handle_summary(self):
        """
        (SUMMARY State) Persists data and offers the next container.
        """
        if self.barcodes:
            # Write JSON batch to disk
            scan_end_time = datetime.now()
            save_scan_results(self.container, self.barcodes, self.scan_start_time, scan_end_time)
            # Add to local 'finished' set
            self.scanned_containers.add(self.container)
            
            # Reset volatile batch state
            self.container = ""
            self.barcodes = []
            self.scanned_barcodes_set.clear()
            self.last_barcode = ""
            self.scan_start_time = None
            
        self.ui.draw_summary_screen(self.container, self.barcodes)
        
        # Decision: Loop back for another job or Exit?
        another = self.prompt_yes_no(
            "SCAN ANOTHER CONTAINER?\r\n\r\n1. YES\r\n2. NO", 
            title="NEXT CONTAINER?"
        )
        
        if another is None:
            self.current_state = self.STATE_DISCONNECT
        elif another:
            self.current_state = self.STATE_CONTAINER
        else:
            self.current_state = self.STATE_MENU

    def _redraw_current_state(self):
        """Background helper to re-render the screen after an alert is acknowledged."""
        if self.current_state == self.STATE_MENU:
            self.ui.draw_menu_screen()
        elif self.current_state == self.STATE_CONTAINER:
            self.ui.draw_container_screen()
        elif self.current_state == self.STATE_SCANNING:
            self.ui.draw_scan_screen(self.container, self.barcodes, self.last_barcode)
        elif self.current_state == self.STATE_SUMMARY:
            self.ui.draw_summary_screen(self.container, self.barcodes)

    def prompt_message(self, message, title="ALERT", beeps=1):
        """
        Utility: Displays a full-page message requiring operator acknowledgment.
        """
        self.ui.draw_alert_page(title, message, beeps=beeps)
        # Block until worker presses ENTER
        self.term.receive()
        # Clean up the visual context before returning to active work
        self._redraw_current_state()

    def prompt_yes_no(self, prompt_text, title="", error_context="", context_beeps=1):
        """
        Utility: Handles a binary YES/NO decision with full-page visual clarity.
        
        Pattern:
        - 1 or Y = Yes (True)
        - 2 or N = No (False)
        - Empty Enter = Reprompt
        """
        def _draw_full_page(override_error=None):
            # Precision Hierarcy: If an override (like INVALID INPUT) exists, it 
            # replaces the background error context at the absolute top.
            active_error = override_error if override_error else error_context
            if title or active_error:
                header_title = title if title else "ALERT"
                # Select Red for Errors, Green for Confirmations
                header_color = self.term.COLOR_RED if active_error else self.term.COLOR_GREEN
                self.ui.draw_confirm_page(header_title, prompt_text, 
                                        error_msg=active_error, 
                                        color=header_color, 
                                        beeps=context_beeps)
            else:
                self._redraw_current_state()
                self.ui.draw_prompt(prompt_text)

        # Initial Draw
        _draw_full_page()
            
        while True:
            # Cursor only (Yellow)
            self.ui.draw_prompt("")
            response = self.term.receive()
            if response is None:
                return None
                
            clean_resp = response.strip().lower()
            if clean_resp in ('y', 'yes', '1'):
                return True
            elif clean_resp in ('n', 'no', '2'):
                return False
            elif clean_resp == "":
                # Just redraw the screen
                _draw_full_page()
            else:
                # Top-Aligned Error Override: Instant feedback for invalid keys
                _draw_full_page("INVALID INPUT. PLEASE ENTER 1 (YES) OR 2 (NO).")
