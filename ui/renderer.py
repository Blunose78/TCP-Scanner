import ui.screens as screens
import ui.components as core

class UIRenderer:
    """
    Facade class that handles sending formatted visual screens to the 
    connected TCP terminal. This class bridges the domain logic (session.py)
    to the specific modular UI packages (screens and components).
    """
    def __init__(self, terminal_io):
        # We hold a reference to the TerminalIO instance to actually send bytes
        self.term = terminal_io

    # --- Full Screen Builders ---
    
    def draw_menu_screen(self):
        screens.draw_menu_screen(self.term)

    def draw_container_screen(self):
        screens.draw_container_screen(self.term)

    def draw_scan_screen(self, container, barcodes, last_barcode):
        screens.draw_scan_screen(self.term, container, barcodes, last_barcode)

    def draw_summary_screen(self, container, barcodes):
        screens.draw_summary_screen(self.term, container, barcodes)

    def draw_alert_page(self, title, message, beeps=1):
        screens.draw_alert_page(self.term, title, message, beeps)

    def draw_confirm_page(self, title, message, error_msg="", color=None, beeps=1):
        screens.draw_confirm_page(self.term, title, message, error_msg, color, beeps)

    # --- Form Elements ---
    
    def draw_prompt(self, text):
        core.draw_prompt(self.term, text)
        
    def show_alert(self, message, is_error=True):
        core.show_alert(self.term, message, is_error)
