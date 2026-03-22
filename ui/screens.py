from ui.components import draw_header, draw_separator, draw_prompt, format_text
from config import UI_WIDTH

def draw_menu_screen(term):
    """Main system menu for selecting operations."""
    draw_header(term, "MAIN MENU")
    draw_separator(term)
    
    # Numerical options for industrial keypad compatibility (Informational = Yellow)
    msg = f"{term.COLOR_YELLOW}1. SCAN INGOTS\r\n"
    msg += f"2. EXIT SYSTEM{term.COLOR_RESET}\r\n\r\n"
    term.send(format_text(msg))

def draw_container_screen(term):
    """Initial data-entry screen for selecting a physical asset (container)."""
    draw_header(term, "CONTAINER SELECTION")
    draw_separator(term)
    term.send("\r\n\r\n") # Vertical spacing

def draw_scan_screen(term, container, barcodes, last_barcode):
    """
    The primary "Active Work" screen.
    Displays persistent context (Container) and live progress (Total).
    """
    draw_header(term, "ACTIVE SCAN")
    # Layer 1: Job Metadata (Yellow Labels / White Context)
    msg = f"{term.COLOR_YELLOW}CONTAINER    : {term.COLOR_RESET}{container.upper()}\r\n"
    # Layer 2: Dynamic Progress (Yellow Labels / White Data)
    msg += f"{term.COLOR_YELLOW}TOTAL SCANNED: {term.COLOR_RESET}{len(barcodes)}\r\n"
    term.send(format_text(msg))
    draw_separator(term)
    
    if last_barcode:
        # Visual feedback of the operator's last action
        # Truncate just in case it's massive
        truncated = last_barcode[:UI_WIDTH - 4]
        term.send(format_text(f"{term.COLOR_GREEN}[+] {truncated}{term.COLOR_RESET}\r\n"))
    else:
        term.send("\r\n") # Keep vertical spacing consistent for eye-tracking

def draw_summary_screen(term, container, barcodes):
    """
    End-of-batch review screen. 
    Forces the operator to confirm before the job is persisted to storage.
    """
    draw_header(term, "BATCH SUMMARY")
    
    msg = f"{term.COLOR_YELLOW}CONTAINER    : {term.COLOR_RESET}{container.upper()}\r\n"
    msg += f"{term.COLOR_YELLOW}TOTAL QTY    : {term.COLOR_RESET}{len(barcodes)}\r\n"
    term.send(format_text(msg))
    draw_separator(term)
    
    if len(barcodes) == 0:
        # Warning visual for discarded/empty sessions
        term.send(format_text(f"{term.COLOR_RED}[ DISCARDED - EMPTY ]{term.COLOR_RESET}\r\n\r\n"))
    else:
        term.send("\r\n\r\n")

def draw_alert_page(term, title, message, beeps=1):
    """Standard Full-Page Error acknowledgment template."""
    draw_header(term, title, color=term.COLOR_RED)
    
    from config import CUSTOM_BEEP_SEQ
    audio = CUSTOM_BEEP_SEQ * beeps
    
    # Red Icon, Yellow Text
    msg = f"{audio}{term.COLOR_RED}[!] {term.COLOR_YELLOW}{message}{term.COLOR_RESET}\r\n"
    term.send(format_text(msg))
    draw_prompt(term, "PRESS ENTER TO CONTINUE")

def draw_confirm_page(term, title, message, error_msg="", color=None, beeps=1):
    """Standard Full-Page Yes/No confirmation template."""
    if color is None:
        color = term.COLOR_YELLOW
        
    draw_header(term, title, color=color)
    
    from config import CUSTOM_BEEP_SEQ
    msg = ""
    if error_msg:
        audio = CUSTOM_BEEP_SEQ * beeps
        msg += f"{audio}{term.COLOR_RED}[!] {error_msg}{term.COLOR_RESET}\r\n\r\n"
        
    msg += f"{term.COLOR_YELLOW}{message}{term.COLOR_RESET}\r\n"
    term.send(format_text(msg))
