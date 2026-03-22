import re
from config import ENABLE_ANSI_COLORS, CUSTOM_BEEP_SEQ, UI_WIDTH, UI_CHAR_HEADER, UI_CHAR_SEP

# Pre-compile the regex designed to strip ANSI escape sequences
ANSI_ESCAPE_PATTERN = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')

def format_text(text):
    """
    Strips ANSI color codes if the global configuration disables them.
    This ensures compatibility with legacy hardware (e.g., old Windows CE scanners).
    """
    if not ENABLE_ANSI_COLORS:
        return ANSI_ESCAPE_PATTERN.sub('', text)
    return text

def draw_separator(term):
    """Draws a visual dividing line exactly spanning the UI width."""
    line = UI_CHAR_SEP * UI_WIDTH + "\r\n"
    term.send(format_text(f"{term.COLOR_CYAN}{line}{term.COLOR_RESET}"))

def draw_header(term, title, color=None):
    """
    Standardizes the screen headers used across the application.
    Automatically handles exact centering based on UI_WIDTH.
    """
    # 1. Clear Screen and Reset Cursor
    term.send(format_text(f"{term.CLEAR_SCREEN}{term.CURSOR_HOME}"))
    
    if color is None:
        color = term.COLOR_CYAN # Headings default to Cyan
        
    # 2. Build the visual title banner to exactly match UI_WIDTH
    title_str = f" [ {title} ] "
    total_padding = UI_WIDTH - len(title_str)
    pad_left = total_padding // 2
    pad_right = total_padding - pad_left
    
    banner = f"{color}{UI_CHAR_HEADER * pad_left}{title_str}{UI_CHAR_HEADER * pad_right}"
    
    # Header + Double Blank Line for vertical "breathing room"
    term.send(format_text(f"{banner}{term.COLOR_RESET}\r\n\r\n"))

def draw_prompt(term, text):
    """Standardizes input prompts at the bottom of the screen."""
    # Move cursor down to create space, then draw the prompt
    # Input prompts default to Green
    msg = f"\r\n{term.COLOR_GREEN}{text}\r\n> {term.COLOR_RESET}"
    term.send(format_text(msg))

def show_alert(term, message, is_error=True):
    """
    Flashes a brief, inline alert message perfectly bounded to the screen.
    """
    color = term.COLOR_RED if is_error else term.COLOR_YELLOW
    prefix = "[!]" if is_error else "[i]"
    beep = CUSTOM_BEEP_SEQ if is_error else ""
    
    alert_text = f"{prefix} {message}"
    # Truncate if it exceeds width to prevent terminal line-wrapping breaks
    if len(alert_text) > UI_WIDTH:
        alert_text = alert_text[:UI_WIDTH - 3] + "..."
    
    # Move up one line, clear it, print the alert, then move back down for the prompt
    alert_cmd = f"\033[1A\033[2K{beep}{color}{prefix} {message}{term.COLOR_RESET}\r\n\r\n"
    term.send(format_text(alert_cmd))
