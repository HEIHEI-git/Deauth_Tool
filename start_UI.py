import os
import sys
if os.geteuid() != 0:
    print("Please run this script using sudo")
    sys.exit(1)
import threading
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import shutil
import subprocess
from config import *
from start_func import start_airmon, verify_password, oui_dl, filter_CSV_dl, device_class_dl
from airodump_script import get_available_interfaces

available_interfaces = get_available_interfaces()
interface = available_interfaces[0] if available_interfaces else None

for root, dirs, files in os.walk(script_dir):
    if "main_UI.py" in files:
        main_UI_path = os.path.join(root, "main_UI.py")
        # print(f"main_UI.py found at: {main_UI_path}")
        break
else:
    raise FileNotFoundError("main_UI.py not found.")

class Start_StatusBar:
    def __init__(self, master):
        self.master = master
        self.status_label = ttk.Label(master, text="", relief=tk.SUNKEN, anchor="w")
        self.status_label.pack(fill="x", side="bottom")

    def show_message(self, message, duration=10000):
        print(f"{message}")
        self.status_label.config(text=message)
        self.master.update_idletasks()
        self.status_label.after(duration, lambda: self.status_label.config(text=""))

        
def update_interface_combobox():
    global interface
    interfaces = get_available_interfaces()
    if interfaces:
        interface_combobox['values'] = interfaces
        interface_combobox.current(0)
        interface = interfaces[0]
    else:
        messagebox.showwarning("Warning", "No available wireless interfaces found!")
        interface_combobox['values'] = []
        interface = None

def start_main_ui():
    window.quit()
    window.destroy()

    env = os.environ.copy()
    env["USE_OLD_VER"] = "1" if use_old_data.get() else "0"
    
    # if password:
    #     subprocess.run(
    #         ['sudo', '-S', sys.executable, main_UI_path],
    #         input=password + '\n',
    #         text=True,
    #     )
    subprocess.run(['sudo', '-E', sys.executable, main_UI_path], env=env)

def check_old_data_available():
    old_ver_dir = os.path.join(script_dir, "old_ver")
    return os.path.exists(old_ver_dir) and any(os.scandir(old_ver_dir))

def run_start_func_and_main_ui():
    global interface
    selected_interface = interface_var.get()
    if not selected_interface:
        messagebox.showerror("Error", "No interface selected. Please select a valid interface.")
        return
    interface = selected_interface

    # for _ in range(3):
    #     password = get_password()
    #     if not password:
    #         messagebox.showerror("Error", "Password is required to proceed.")
    #         return

    #     if verify_password(password):
    #         messagebox.showinfo("Success", "Password verified successfully.")
    #         break
    #     else:
    #         messagebox.showerror("Error", "Incorrect password! Please try again.")
    # else:
    #     messagebox.showerror("Error", "Too many incorrect password attempts. Exiting.")
    #     window.quit()
    #     window.destroy()
    #     return

    if use_old_data.get():
        os.environ["USE_OLD_VER"] = "1"
    else:
        os.environ["USE_OLD_VER"] = "0"

    if os.geteuid() != 0:
        window.quit()
        window.destroy()
        return

    new_interface = start_airmon(start_status_bar, interface)
    if not new_interface:
        window.quit()
        window.destroy()
        return
    interface = new_interface

    if not use_old_data.get():
        filter_CSV_dl(start_status_bar)
        device_class_dl(start_status_bar)
        oui_dl(start_status_bar)
    else:
        start_status_bar.show_message("[Info] Skipped all file download (old version mode).")
    start_main_ui()

window = tk.Tk()
use_old_data = tk.BooleanVar(value=False)
window.title("Start Menu")
window.geometry("650x600")
window.resizable(False, False)

title_label = tk.Label(window, text="Welcome To\nDeauthentication Unauthorized IP Camera Tool", font=("Arial", 14))
title_label.pack(pady=5)

interface_frame = tk.Frame(window)
interface_frame.pack(pady=5, fill="x")

tk.Label(interface_frame, text="Select Interface").grid(row=0, column=0, padx=5, pady=5, sticky="w")
interface_var = tk.StringVar(value=interface)
interface_combobox = ttk.Combobox(interface_frame, textvariable=interface_var, state="readonly")
interface_combobox['values'] = available_interfaces
interface_combobox.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

refresh_button = ttk.Button(interface_frame, text="Refresh Interfaces", command=update_interface_combobox)
refresh_button.grid(row=0, column=2, padx=5, pady=5)

interface_frame.columnconfigure(1, weight=1)

introduce_label = tk.Label(window, text="Introduce", font=("Arial", 16, "bold"))
introduce_label.pack(pady=5)

text_box = scrolledtext.ScrolledText(window, width=50, height=10, wrap=tk.WORD)
text_box.insert(tk.END, 
    "==============================================================================\n"
    "\t\tDEAUTH TOOL - UNAUTHORIZED IP CAMERA BLOCKER\n"
    "==============================================================================\n"
    "\t\t\tWelcome to Deauth Tool \n"
    "This tool is designed to help you identify and deauthenticate unauthorized\n"
    "IP cameras connected to your network. It works by capturing wireless traffic,\n"
    "detecting devices based on MAC addresses and manufacturer signatures,\n"
    "and optionally launching deauthentication attacks.\n\n\n"

    "Features:\n"
    "- Real-time monitoring of BSSID and Station MACs \n"
    "- Auto-detection and tagging of IP cameras \n"
    "- Whitelist and Blacklist management system \n"
    "- Optional automatic blocking based on manufacturer or device type \n"
    "- Persistent logging and configurable interface selection \n\n\n"

    "\n\t\t\t    [Press Start to Continue]\n"
)
text_box.config(state=tk.DISABLED)
text_box.pack(expand=True, fill="both")

button_frame = tk.Frame(window)
button_frame.pack(pady=10, fill="x")

Start_button = tk.Button(button_frame, text="Start", width=30, height=1, font=("Arial", 10), command=run_start_func_and_main_ui)
Start_button.grid(row=0, column=0, padx=100, pady=5)

Exit_button = tk.Button(button_frame, text="Exit", width=30, height=1, font=("Arial", 10), command=window.quit)
Exit_button.grid(row=0, column=1, padx=100, pady=5)

if check_old_data_available():
    use_old_checkbox = ttk.Checkbutton(button_frame, text="Use old version", variable=use_old_data)
    use_old_checkbox.grid(row=1, column=0, columnspan=2, pady=5)

button_frame.grid_columnconfigure(0, weight=1)
button_frame.grid_columnconfigure(1, weight=1)

start_status_bar = Start_StatusBar(window)
update_interface_combobox()
window.mainloop()