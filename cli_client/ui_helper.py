# ui_helpers.py
import os
import sys

# Cross-platform single character keystroke capture hook
if os.name == 'nt':
    import msvcrt
    def get_key_stroke():
        ch = msvcrt.getch()
        if ch in (b'\x00', b'\xe0'):  # Arrow indicators on Windows
            ch = msvcrt.getch()
            if ch == b'H': return "up"
            if ch == b'P': return "down"
        if ch == b'\r': return "enter"
        return ch.decode('utf-8', errors='ignore')
else:
    import tty
    import termios
    def get_key_stroke():
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(sys.stdin.fileno())
            ch = sys.stdin.read(1)
            if ch == '\x1b':  # Multi-byte Escape sequences on Linux
                ch2 = sys.stdin.read(1)
                ch3 = sys.stdin.read(1)
                if ch3 == 'A': return "up"
                if ch3 == 'B': return "down"
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        if ch in ('\n', '\r'): return "enter"
        return ch

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def print_header(text):
    print("\n" + "=" * 50)
    print(f"{text.upper()}".center(50))
    print("=" * 50)

# Inside ui_helper.py

def select_inbox_record(items):
    """Allows traversing over full inbox dictionary models using Arrow Keys"""
    selected_idx = 0
    
    options = []
    for i in items:
        # Extract sender name safely from nested dictionary structure
        sender_obj = i.get('sender') or {}
        sender_name = sender_obj.get('username') if isinstance(sender_obj, dict) else "Unknown"
        
        # Pull out message or use a truncated version as a safe filename substitute
        msg_preview = i.get('message') or "No message attached"
        if len(msg_preview) > 20:
            msg_preview = msg_preview[:17] + "..."
            
        options.append(f"From: {sender_name} | Target: {msg_preview}")
        
    options.append("[Back to Dashboard Menu]")
    
    while True:
        print("\r", end="") 
        for idx, option in enumerate(options):
            if idx == selected_idx:
                print(f" \033[7m > {option.ljust(60)} \033[0m")
            else:
                print(f"   {option.ljust(60)} ")
        print("-" * 70)
        print(" Use [Up/Down] arrows to traverse records. Press [Enter] to select & download.")

        key = get_key_stroke()
        if key == "up":
            selected_idx = (selected_idx - 1) % len(options)
        elif key == "down":
            selected_idx = (selected_idx + 1) % len(options)
        elif key == "enter":
            if selected_idx == len(items):
                return None
            return items[selected_idx] 
            
        sys.stdout.write(f"\033[{len(options) + 2}A")

# 🌟 DYNAMIC ARROW SELECTION RENDERER
def get_arrow_choice(options):
    """Renders menu items dynamically and moves an indicator using arrow keys"""
    selected_idx = 0
    
    while True:
        # Move terminal cursor back to top to prevent messy rendering scroll jumps
        print("\r", end="") 
        
        # ANSI Escape rendering settings
        # \033[7m turns on reverse video color block (highlight)
        # \033[0m resets formatting back to normal text
        for idx, option in enumerate(options):
            if idx == selected_idx:
                print(f" \033[7m > {option.ljust(44)} \033[0m")
            else:
                print(f"   {option.ljust(44)} ")
        print("-" * 50)
        print(" Use [Up/Down] arrows to navigate. Press [Enter] to select.")

        key = get_key_stroke()
        
        if key == "up":
            selected_idx = (selected_idx - 1) % len(options)
        elif key == "down":
            selected_idx = (selected_idx + 1) % len(options)
        elif key == "enter":
            return selected_idx + 1 # Convert back to match your numerical index
            
        # Clean menu section lines out for next rendering rewrite loop
        sys.stdout.write(f"\033[{len(options) + 2}A")