# TCP Ingot Scanner

An industrial-grade, decoupled TCP server built in Python that acts as a real-time data ingestion point for handheld RF and barcode scanners in intense environments.

## Overview

The purpose of this application is to serve as a fast, resilient proxy between warehouse hardware (e.g., Zebra, Motorola, or Honeywell Windows CE / Android scanners) and a primary backend ingest system. 

It completely bypasses traditional Web UI paradigms, communicating directly over Raw TCP Sockets using VT100/ANSI terminal escape codes to draw text-based user interfaces directly on the handheld device's screen.

## Core Architecture

The system is highly modularized into several decoupled components:

1. **`ingotscanner.py`**: The main entry point. Spawns a listening socket thread. Each hardware connection spins up an isolated `Thread`.
2. **`session.py` (State Machine)**: Controls the logic for a single connected scanner. It uses a finite state machine (`STATE_MENU`, `STATE_CONTAINER`, `STATE_SCANNING`, `STATE_SUMMARY`) to route the workflow.
3. **`ui/` (Presentation Layer)**:
    - `components.py`: Low-level building blocks like headers, splitters, error alerts, and prompts. Perfectly aligns visual span elements to the `UI_WIDTH` config.
    - `screens.py`: Full-page layouts assembled using components.
    - `renderer.py`: A decoupled facade proxying `session.py` logic to the UI layer.
4. **`validators.py`**: Business logic. Contains mathematical checksums to ensure Container IDs conform strictly to the international ISO 6346 standard.
5. **`storage.py`**: Local data persistence. Captures the finished array of unique ingot barcodes into a JSON file, automatically preventing file-system race conditions on heavily concurrent saves by stamping payloads with atomic UUIDs.
6. **`terminal_io.py`**: The absolute lowest level. Bridges standard Python strings into network bytes and wraps the pipeline with strict connection timeout recovery logic.

---

## Developing & Extending

### Adding a New Item to the Main Menu

Expanding the workflow is designed to be highly straightforward. Here is exactly how a future developer would add a "3. SETTINGS" option to the menu.

**Step 1: Update the Presentation Layer (`ui/screens.py`)**

Open `ui/screens.py`, locate `draw_menu_screen`, and add your new visual option.

```python
def draw_menu_screen(term):
    draw_header(term, "MAIN MENU")
    draw_separator(term)
    
    msg = f"{term.COLOR_YELLOW}1. SCAN INGOTS\r\n"
    msg += f"2. EXIT SYSTEM\r\n"
    msg += f"3. SETTINGS{term.COLOR_RESET}\r\n\r\n" # <--- ADDED LINE
    term.send(format_text(msg))
```

**Step 2: Add the State Transition (`session.py`)**

Locate `_handle_menu` within `session.py` and capture the new '3' input.

```python
    def _handle_menu(self):
        self.ui.draw_menu_screen()
        choice = self.term.receive()
        
        if choice == "1":
            self.current_state = self.STATE_CONTAINER
        elif choice == "2":
            self.current_state = self.STATE_DISCONNECT
        elif choice == "3":
            self.current_state = self.STATE_SETTINGS # <--- ROUTE THE NEW INPUT
        else:
            self.ui.draw_alert_page("INVALID INPUT", "SELECT 1, 2, OR 3", beeps=2)
            self.term.receive()
```

**Step 3: Register the State and its Handler (`session.py`)**

At the top of the `ScannerSession` class, add the constant string:
```python
    STATE_MENU = "MENU"
    STATE_CONTAINER = "CONTAINER"
    STATE_SETTINGS = "SETTINGS" # <--- REGISTER THE STATE
```

Then, hook it into the main loop inside `run()`:
```python
            while self.term.is_connected:
                if self.current_state == self.STATE_MENU:
                    self._handle_menu()
                elif self.current_state == self.STATE_SETTINGS: # <--- HOOK IT IN
                    self._handle_settings()
```

Finally, implement the logic handler block below:
```python
    def _handle_settings(self):
        # Draw a screen, handle input, etc.
        self.ui.draw_prompt("Settings menu... Press Enter to return.")
        self.term.receive()
        
        # When done, route the state machine back to the main hub
        self.current_state = self.STATE_MENU
```

---

## Technical Resilience & Optimizations

- **O(1) Data Structures**: Operator scans are cross-checked instantly using native Python `set` hashtables, eradicating list-iteration lag during enormous, massive multi-thousand ingot batches.
- **Dead Thread Reaping**: Socket `timeout` properties are securely set. If the RF scanner's battery dies mid-scan or the worker walks out of WiFi range, the server explicitly cleans up and gracefully terminates the zombie thread.
- **Legacy Terminal Fallback**: The `ENABLE_ANSI_COLORS` configuration boolean in `config.py` guarantees that if older monochrome hardware (like deeply legacy Windows CE) connects, raw ASCII is sent instead, completely bypassing buggy ANSI byte-code rendering glitches across all UI elements.
- **Unit Testing**: Contains a robust, automated test suite (`test_validators.py`) written for `pytest` guaranteeing mathematics (like the ISO validation calculation logic) remain impervious to future coding regressions. 