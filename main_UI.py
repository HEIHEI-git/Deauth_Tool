import tkinter as tk
from tkinter import messagebox, TclError, ttk
import sqlite3
import pandas as pd
import csv
import threading
import subprocess
import os
import re
import time
import shutil
from config import *
from airodump_script import (
    SW_interface_mode,
    get_available_interfaces,
    load_oui_data,
    run_airodump,
    parse_csv,
    find_new_csv,
    clean_old_csv_files,
    CapturedData
)
from aireplay_script import DeauthLog,run_aireplay_script_threaded

available_interfaces = get_available_interfaces()
interface = available_interfaces[0] if available_interfaces else None

def create_db():
    global db_path
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS WL_MAC_ADDRESS (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    bssid_mac TEXT NOT NULL,
                    station_mac TEXT,
                    channel INTEGER,
                    device_name TEXT,
                    device_type TEXT,
                    UNIQUE (bssid_mac, station_mac) ON CONFLICT IGNORE)''')
    
    cursor.execute('''CREATE TABLE IF NOT EXISTS BL_MAC_ADDRESS (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    bssid_mac TEXT NOT NULL,
                    station_mac TEXT,
                    channel INTEGER,
                    device_name TEXT,
                    device_type TEXT,
                    UNIQUE (bssid_mac, station_mac) ON CONFLICT IGNORE)''')
    conn.commit()
    conn.close()

def is_valid_mac_address(mac_address):
    pattern = re.compile(r'^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$')
    return pattern.match(mac_address) is not None or mac_address == "(not associated)"

def save_WL_mac_address():
    bssid_mac = entry_bssid_mac_whitelist.get().strip()
    station_mac = entry_station_mac_whitelist.get().strip()
    channel = entry_channel_whitelist.get().strip()
    device_name = entry_device_name_whitelist.get() or None
    device_type = device_type_var_whitelist.get()

    if not device_type:
        messagebox.showwarning("Input Error", "Please select a Device Type.")
        return
    
    if device_type == "BSSID":
        if not bssid_mac:
            messagebox.showwarning("Input Error", "Please enter a MAC address(BSSID).")
            return
        if not is_valid_mac_address(bssid_mac):
            messagebox.showwarning("Input Error", "\t[BSSIS]\n""   Invalid MAC address format.\n""Please use XX:XX:XX:XX:XX:XX.")
            return
    
    if device_type == "Station MAC":
        if not bssid_mac:
            messagebox.showwarning("Input Error", "Please enter a MAC address(BSSID).")
            return
        if not station_mac:
            messagebox.showwarning("Input Error", "Please enter a MAC address(Station MAC).")
            return
        if not is_valid_mac_address(bssid_mac) or not is_valid_mac_address(station_mac):
            messagebox.showwarning("Input Error", "\t[Station MAC]\n""   Invalid MAC address format.\n""Please use XX:XX:XX:XX:XX:XX.")
            return
        
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    try:
        cursor.execute('''SELECT 1 FROM BL_MAC_ADDRESS WHERE bssid_mac = ? AND station_mac = ?''', (bssid_mac, station_mac))
        if cursor.fetchone():
            messagebox.showwarning("Input Error", "This MAC address pair already exists in the Blacklist.")
            return

        if edit_mode.get():
            cursor.execute('''UPDATE WL_MAC_ADDRESS 
                              SET bssid_mac = ?, station_mac = ?, channel = ?, device_name = ?, device_type = ? 
                              WHERE id = ?''',
                           (bssid_mac, station_mac, channel, device_name, device_type, edit_id.get()))
            messagebox.showinfo("Success", "Whitelist MAC address updated successfully.")
        else:
            cursor.execute('''INSERT INTO WL_MAC_ADDRESS (bssid_mac, station_mac, channel, device_name, device_type) 
                            VALUES (?, ?, ?, ?, ?)''',
                            (bssid_mac, station_mac, channel, device_name, device_type))
            messagebox.showinfo("Success", "Whitelist MAC address added successfully.")
        
        conn.commit()
        load_WL_MAC_ADDRESS()
        edit_mode.set(False)
        edit_id.set(None)
        btn_save_whitelist.config(text="Save MAC Address")

        entry_bssid_mac_whitelist.delete(0, tk.END)
        entry_station_mac_whitelist.delete(0, tk.END)
        entry_channel_whitelist.delete(0, tk.END)
        entry_device_name_whitelist.delete(0, tk.END)
        device_type_var_whitelist.set("")

    except sqlite3.IntegrityError:
        messagebox.showwarning("Input Error", "This MAC address already exists in the Whitelist.")
    finally:
        conn.close()

def save_BL_mac_address():
    bssid_mac = entry_bssid_mac_blacklist.get().strip()
    station_mac = entry_station_mac_blacklist.get().strip()
    channel = entry_channel_blacklist.get().strip()
    device_name = entry_device_name_blacklist.get() or None
    device_type = device_type_var_blacklist.get()

    if not device_type:
        messagebox.showwarning("Input Error", "Please select a Device Type.")
        return
    
    if device_type == "BSSID":
        if not bssid_mac:
            messagebox.showwarning("Input Error", "Please enter a MAC address(BSSID).")
            return
        if not is_valid_mac_address(bssid_mac):
            messagebox.showwarning("Input Error", "Invalid MAC address format. Please use XX:XX:XX:XX:XX:XX.")
            return
    
    if device_type == "Station MAC":
        if not bssid_mac:
            messagebox.showwarning("Input Error", "Please enter a MAC address(BSSID).")
            return
        if not station_mac:
            messagebox.showwarning("Input Error", "Please enter a MAC address(Station MAC).")
            return
        if not is_valid_mac_address(bssid_mac) or not is_valid_mac_address(station_mac):
            messagebox.showwarning("Input Error", "Invalid MAC address format. Please use XX:XX:XX:XX:XX:XX.")
            return

    station_mac = station_mac if station_mac else None   
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    try:
        cursor.execute('''SELECT 1 FROM WL_MAC_ADDRESS WHERE bssid_mac = ? AND station_mac = ?''', (bssid_mac, station_mac))
        if cursor.fetchone():
            messagebox.showwarning("Input Error", "This MAC address pair already exists in the Whitelist.")
            return
            
        if edit_mode.get():
            cursor.execute('''UPDATE BL_MAC_ADDRESS 
                              SET bssid_mac = ?, station_mac = ?, channel = ?, device_name = ?, device_type = ? 
                              WHERE id = ?''',
                           (bssid_mac, station_mac, channel, device_name, device_type, edit_id.get()))
            messagebox.showinfo("Success", "Blacklist MAC address updated successfully.")
        else:
            cursor.execute('''INSERT INTO BL_MAC_ADDRESS (bssid_mac, station_mac, channel, device_name, device_type) 
                            VALUES (?, ?, ?, ?, ?)''',
                            (bssid_mac, station_mac, channel, device_name, device_type))
            messagebox.showinfo("Success", "Blacklist MAC address added successfully.")
        
        station_mac = station_mac if station_mac else None
        conn.commit()
        load_BL_MAC_ADDRESS()
        edit_mode.set(False)
        edit_id.set(None)
        btn_save_blacklist.config(text="Save MAC Address")

        entry_bssid_mac_blacklist.delete(0, tk.END)
        entry_station_mac_blacklist.delete(0, tk.END)
        entry_channel_blacklist.delete(0, tk.END)
        entry_device_name_blacklist.delete(0, tk.END)
        device_type_var_blacklist.set("")

    except sqlite3.IntegrityError:
        messagebox.showwarning("Input Error", "This MAC address already exists in the Blacklist.")
    finally:
        conn.close()

def load_WL_MAC_ADDRESS():
    for row in tree_whitelist.get_children():
        tree_whitelist.delete(row)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('''SELECT ROW_NUMBER() OVER (ORDER BY id) AS id, bssid_mac, station_mac, channel, device_name, device_type FROM WL_MAC_ADDRESS''')
    for row in cursor.fetchall():
        tree_whitelist.insert('', tk.END, values=row)
    conn.close()

def load_BL_MAC_ADDRESS():
    for row in tree_blacklist.get_children():
        tree_blacklist.delete(row)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('''SELECT ROW_NUMBER() OVER (ORDER BY id) AS id, bssid_mac, station_mac, channel, device_name, device_type FROM BL_MAC_ADDRESS''')
    for row in cursor.fetchall():
        tree_blacklist.insert('', tk.END, values=row)
    conn.close()

def delete_mac_address(is_blacklist=False):
    selected_item = tree_whitelist.selection() if not is_blacklist else tree_blacklist.selection()
    if selected_item:
        tree = tree_whitelist if not is_blacklist else tree_blacklist
        item = tree.item(selected_item)
        bssid_mac = item['values'][1]
        station_mac = item['values'][2]
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        try:
            table = 'BL_MAC_ADDRESS' if is_blacklist else 'WL_MAC_ADDRESS'
            cursor.execute(f'DELETE FROM {table} WHERE bssid_mac = ? AND station_mac = ?', (bssid_mac, station_mac))
            conn.commit()

            cursor.execute(f"DELETE FROM sqlite_sequence WHERE name='{table}'")
            conn.commit()

            if is_blacklist:
                load_BL_MAC_ADDRESS()
            else:
                load_WL_MAC_ADDRESS()
        finally:
            conn.close()
    else:
        messagebox.showwarning("Selection Error", "Please select a MAC address to delete.")

def edit_WL_mac_address():
    selected_item = tree_whitelist.selection()
    if selected_item:
        item = tree_whitelist.item(selected_item)
        entry_id = item['values'][0]
        bssid_mac = item['values'][1]
        station_mac = item['values'][2]
        channel = item['values'][3]
        device_name = item['values'][4]
        device_type = item['values'][5]

        entry_bssid_mac_whitelist.delete(0, tk.END)
        entry_bssid_mac_whitelist.insert(0, bssid_mac)
        entry_station_mac_whitelist.delete(0, tk.END)
        entry_station_mac_whitelist.insert(0, station_mac)
        entry_channel_whitelist.delete(0, tk.END)
        entry_channel_whitelist.insert(0, channel)
        entry_device_name_whitelist.delete(0, tk.END)
        entry_device_name_whitelist.insert(0, device_name)
        device_type_var_whitelist.set(device_type)

        edit_mode.set(True)
        edit_id.set(entry_id)
        btn_save_whitelist.config(text="Update MAC Address")
    else:
        messagebox.showwarning("Selection Error", "Please select a MAC address to edit.")

def edit_BL_mac_address():
    selected_item = tree_blacklist.selection()
    if selected_item:
        item = tree_blacklist.item(selected_item)
        entry_id = item['values'][0]
        bssid_mac = item['values'][1]
        station_mac = item['values'][2]
        channel = item['values'][3]
        device_name = item['values'][4]
        device_type = item['values'][5]

        entry_bssid_mac_blacklist.delete(0, tk.END)
        entry_bssid_mac_blacklist.insert(0, bssid_mac)
        entry_station_mac_blacklist.delete(0, tk.END)
        entry_station_mac_blacklist.insert(0, station_mac)
        entry_channel_blacklist.delete(0, tk.END)
        entry_channel_blacklist.insert(0, channel)
        entry_device_name_blacklist.delete(0, tk.END)
        entry_device_name_blacklist.insert(0, device_name)
        device_type_var_blacklist.set(device_type)

        edit_mode.set(True)
        edit_id.set(entry_id)
        btn_save_blacklist.config(text="Update MAC Address")
    else:
        messagebox.showwarning("Selection Error", "Please select a MAC address to edit.")


def run_threaded():
    global interface
    if not interface:
        messagebox.showerror("Error", "No valid network interface selected. Please refresh and select an interface.")
        return
    
    if not USE_OLD_VER:
        print("[*]Cleaning up old capture files...")
        clean_old_csv_files(capture_dir, keep_count=2)

    def threaded_airodump():
        run_airodump()

    airodump_thread = threading.Thread(target=threaded_airodump)
    airodump_thread.daemon = True
    airodump_thread.start()
    root.after(1000, lambda: CapturedData(device_log_tab, status_bar).update_gui())

is_switching = False
def switch_interface_mode():
    global is_switching
    if is_switching:
        return
    is_switching = True

    selected_interface = interface_var.get()
    if not selected_interface:
        messagebox.showerror("Error", "No interface selected.")
        is_switching = False
        return
    
    def threaded_switch():
        global is_switching
        try:
            result = SW_interface_mode(selected_interface)
            if result:
                messagebox.showinfo("Success", f"Interface {selected_interface} switched successfully.")
            else:
                messagebox.showerror("Error", f"Failed to switch interface {selected_interface}.")
        except Exception as e:
            print(f"Error: {e}")
            messagebox.showerror("Error", str(e))
        finally:
            is_switching = False
        refresh_interfaces()

    threading.Thread(target=threaded_switch, daemon=True).start()

def refresh_interfaces():
    global interface
    interfaces = get_available_interfaces()
    if interfaces:
        interface_combobox['values'] = interfaces
        interface_combobox.current(0)
        interface_var.set(interfaces[0])
        interface = interfaces[0]
    else:
        messagebox.showwarning("Warning", "No available wireless interfaces found!")
        interface_combobox['values'] = []
        interface = None

auto_BL_running = True
def stop_auto_BL():
    global auto_BL_running
    auto_BL_running = not auto_BL_running
    if auto_BL_running:
        btn_auto_BL.config(text="Auto Blacklist: Running")
    else:
        btn_auto_BL.config(text="Auto Blacklist: Stopped")


def refresh_database():
    load_WL_MAC_ADDRESS()
    load_BL_MAC_ADDRESS()
    tree_whitelist.update_idletasks()
    tree_blacklist.update_idletasks()
    root.after(5000, refresh_database)

def read_BL_manufacturers(filepath):
    manufacturers = set()
    try:
        with open(filepath, 'r', encoding='utf-8') as file:
            reader = csv.reader(file)
            for row in reader:
                manufacturers.add(row[0].strip())
    except Exception as e:
        pass
        # print(f"Error reading blacklisted manufacturer file: {e}")
    return manufacturers

def get_detected_macs():
    latest_csv = find_new_csv(capture_dir)
    if not latest_csv:
        return []
    return parse_csv(latest_csv)

def is_WL_mac(conn, bssid_mac, station_mac):
    cursor = conn.cursor()
    cursor.execute('''SELECT 1 FROM WL_MAC_ADDRESS WHERE bssid_mac = ? AND station_mac = ?''', (bssid_mac, station_mac))
    return cursor.fetchone() is not None

def auto_add_BL_mac():
    while True:
        if auto_BL_running:
            blacklisted_manufacturers = read_BL_manufacturers(auto_BL_file_path)
            detected_macs = get_detected_macs()
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            for device in detected_macs:
                bssid_mac = device['BSSID']
                station_mac = device['Station MAC']
                organization = device['Organization']
                channel = device['Channel']
                if bssid_mac == "(not associated)" or is_WL_mac(conn, bssid_mac, station_mac):
                    continue
                if organization in blacklisted_manufacturers:
                    device_type = "BSSID" if bssid_mac and not station_mac else "Station MAC"
                    try:
                        cursor.execute('''INSERT INTO BL_MAC_ADDRESS (bssid_mac, station_mac, channel, device_name, device_type) VALUES (?, ?, ?, ?, ?)''', 
                                    (bssid_mac, station_mac, channel, organization, device_type))
                        conn.commit()
                    except sqlite3.IntegrityError:
                        continue
        conn.close()
        time.sleep(30)
threading.Thread(target=auto_add_BL_mac, daemon=True).start()

def auto_add_BL_mac_class():
    while True:
        if auto_BL_running:
            detected_macs = get_detected_macs()
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()

            for device in detected_macs:
                bssid_mac = device['BSSID']
                station_mac = device['Station MAC']
                channel = device['Channel']
                organization = device['Organization']
                device_class = device.get("Device Class", "")
                # connected_to_phone = device.get("Connected to phone", False)
                device_type = "BSSID" if bssid_mac and not station_mac else "Station MAC"

                if bssid_mac == "(not associated)" or is_WL_mac(conn, bssid_mac, station_mac):
                    continue

                if device_class == "IP Camera":
                    try:
                        cursor.execute('''INSERT INTO BL_MAC_ADDRESS 
                            (bssid_mac, station_mac, channel, device_name, device_type) 
                            VALUES (?, ?, ?, ?, ?)''', 
                            (bssid_mac, station_mac, channel, organization, device_type))
                        conn.commit()
                    except sqlite3.IntegrityError:
                        continue

            conn.close()
        time.sleep(30)
threading.Thread(target=auto_add_BL_mac_class, daemon=True).start()

def backup_to_old_version(script_dir):
    old_ver_dir = os.path.join(script_dir, "old_ver")

    if not os.path.exists(old_ver_dir):
        os.makedirs(old_ver_dir)

    for item in os.listdir(script_dir):
        if item == "old_ver":
            continue

        source_path = os.path.join(script_dir, item)
        destination_path = os.path.join(old_ver_dir, item)

        if os.path.isdir(source_path):
            if os.path.exists(destination_path):
                shutil.rmtree(destination_path)
            shutil.copytree(source_path, destination_path)
        elif os.path.isfile(source_path):
            shutil.copy2(source_path, destination_path)

def on_closing():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    backup_to_old_version(script_dir)
    global stop_threads
    stop_threads = True

    global is_switching
    is_switching = False

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    conn.close()
    
    if interface:
        if not interface.endswith("mon"):
            SW_interface_mode(interface) #<-- not print ###

    subprocess.run(["pkill", "-f", "airodump-ng"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["pkill", "-f", "aireplay-ng"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("\t\t==========Stop All process==========\t\t")

    os._exit(0)

def check_database_conflict():
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT bssid_mac, station_mac FROM WL_MAC_ADDRESS")
        wl_data = set(cursor.fetchall())
        cursor.execute("SELECT bssid_mac, station_mac FROM BL_MAC_ADDRESS")
        bl_data = set(cursor.fetchall())
        conflicts = list(wl_data & bl_data)

        def handle_conflict(index=0):
            if index >= len(conflicts):
                conn.close()
                root.after(10000, check_database_conflict)
                return
            
            bssid_mac, station_mac = conflicts[index]

            conflict_window = tk.Toplevel(root)
            conflict_window.title("Conflict Warning")
            conflict_window.grab_set()

            msg = (f"Discovered that the same MAC address exists simultaneously in both the whitelist and the blacklist within the database:\n\n"
                   f"BSSID: {bssid_mac}\nStation MAC: {station_mac}\n\n"
                   f"Please choose which list to retain the MAC address:")

            tk.Label(conflict_window, text=msg, justify="center", anchor="center").pack(padx=10, pady=10)

            def keep_whitelist():
                cursor.execute("DELETE FROM BL_MAC_ADDRESS WHERE bssid_mac=? AND station_mac=?", (bssid_mac, station_mac))
                conn.commit()
                load_BL_MAC_ADDRESS()
                conflict_window.destroy()
                handle_conflict(index + 1)

            def keep_blacklist():
                cursor.execute("DELETE FROM WL_MAC_ADDRESS WHERE bssid_mac=? AND station_mac=?", (bssid_mac, station_mac))
                conn.commit()
                load_WL_MAC_ADDRESS()
                conflict_window.destroy()
                handle_conflict(index + 1)

            def delete_both():
                cursor.execute("DELETE FROM WL_MAC_ADDRESS WHERE bssid_mac=? AND station_mac=?", (bssid_mac, station_mac))
                cursor.execute("DELETE FROM BL_MAC_ADDRESS WHERE bssid_mac=? AND station_mac=?", (bssid_mac, station_mac))
                conn.commit()
                load_WL_MAC_ADDRESS()
                load_BL_MAC_ADDRESS()
                conflict_window.destroy()
                handle_conflict(index + 1)

            def on_close_conflict_window():
                conflict_window.destroy()
                handle_conflict(index + 1)
            conflict_window.protocol("WM_DELETE_WINDOW", on_close_conflict_window)

            btn_frm = tk.Frame(conflict_window)
            btn_frm.pack(pady=10)
            
            tk.Button(btn_frm, text="Keep to Whitelist", command=keep_whitelist).pack(side=tk.LEFT, padx=10)
            tk.Button(btn_frm, text="Keep to Blacklist", command=keep_blacklist).pack(side=tk.LEFT, padx=10)
            tk.Button(btn_frm, text="Delete from Whitelist & Blacklist", command=delete_both).pack(side=tk.LEFT, padx=10)
        handle_conflict()
        
    except Exception as e:
        print(f"[Error]: {e}")
        try:
            conn.close()
        except:
            pass
        root.after(10000, check_database_conflict)



#==================================================TK part==================================================#

root = tk.Tk()
width = root.winfo_width()
height = root.winfo_height()
root.title("Deauth Tool")
try:
    root.state('zoomed')
except TclError:
    root.attributes('-zoomed', True)

edit_mode = tk.BooleanVar(value=False)
edit_id = tk.IntVar(value=None)

root.grid_rowconfigure(2, weight=0)
root.grid_columnconfigure(0, weight=1)

class StatusBar:
    def __init__(self, master):
        self.status_label = ttk.Label(master, text="", relief=tk.SUNKEN, anchor="w")
        self.status_label.grid(row=2, column=0, sticky="ew")

    def show_message(self, message, duration=2000):
        self.status_label.config(text=message)
        self.status_label.after(duration, lambda: self.status_label.config(text=""))

status_bar = StatusBar(root)

notebook = ttk.Notebook(root)
# notebook.pack(fill='both', expand=True)
notebook.grid(row=0, column=0, sticky="nsew")

device_log_tab = ttk.Frame(notebook)
notebook.add(device_log_tab, text="Detected Devices Log")

deauth_log_tab = ttk.Frame(notebook)
notebook.add(deauth_log_tab, text='Deauth Log')
DeauthLog(deauth_log_tab, status_bar)

whitelist_tab = ttk.Frame(notebook)
notebook.add(whitelist_tab, text='whitelist IP Cameras')

blacklist_tab = ttk.Frame(notebook)
notebook.add(blacklist_tab, text='Blacklist IP Cameras')

for tab in [device_log_tab, deauth_log_tab, whitelist_tab, blacklist_tab,]:
    tab.grid_rowconfigure(1, weight=1)
    tab.grid_columnconfigure(0, weight=1)

select_device_type = ["", "BSSID", "Station MAC"]

root_frame = ttk.Frame(root)
# root_frame.pack(pady=10, padx=10, fill=tk.X)
root_frame.grid(row=1, column=0, pady=10, padx=10, sticky='ew')

whitelist_frame = ttk.Frame(whitelist_tab)
# whitelist_frame.pack(pady=10, padx=10, fill=tk.X)
whitelist_frame.grid(row=0, column=0, pady=10, padx=10, sticky='ew')

tk.Label(root_frame, text="Select Interface").grid(row=0, column=0, padx=5, pady=5, sticky='w')
interface_var = tk.StringVar()
interface_combobox = ttk.Combobox(root_frame, textvariable=interface_var, state="readonly")
interface_combobox['values'] = None
interface_combobox.grid(row=0, column=1, padx=5, pady=5, sticky='ew')

tk.Label(whitelist_frame, text="BSSID").grid(row=0, column=0, padx=5, pady=5, sticky='w')
entry_bssid_mac_whitelist = ttk.Entry(whitelist_frame, font=("Arial", 12))
entry_bssid_mac_whitelist.grid(row=0, column=1, padx=5, pady=5, sticky='ew')

tk.Label(whitelist_frame, text="Station MAC").grid(row=0, column=2, padx=5, pady=5, sticky='w')
entry_station_mac_whitelist  = ttk.Entry(whitelist_frame, font=("Arial", 12))
entry_station_mac_whitelist.grid(row=0, column=3, padx=5, pady=5, sticky='ew')

tk.Label(whitelist_frame, text="Channel").grid(row=0, column=4, padx=5, pady=5, sticky='w')
entry_channel_whitelist = ttk.Entry(whitelist_frame, font=("Arial", 12))
entry_channel_whitelist.grid(row=0, column=5, padx=5, pady=5, sticky='ew')

tk.Label(whitelist_frame, text="Device Name").grid(row=0, column=6, padx=5, pady=5, sticky='w')
entry_device_name_whitelist = ttk.Entry(whitelist_frame, font=("Arial", 12))
entry_device_name_whitelist.grid(row=0, column=7, padx=5, pady=5, sticky='ew')

tk.Label(whitelist_frame, text="Device Type").grid(row=0, column=8, padx=5, pady=5, sticky='w')
device_type_var_whitelist = tk.StringVar()
device_type_combobox_whitelist = ttk.Combobox(whitelist_frame, textvariable=device_type_var_whitelist, state="readonly")
device_type_combobox_whitelist["values"] = select_device_type
device_type_combobox_whitelist.grid(row=0, column=9, padx=5, pady=5, sticky='ew')

btn_save_whitelist = ttk.Button(whitelist_frame, text="Save MAC Address", command=save_WL_mac_address)
btn_save_whitelist.grid(row=0, column=10, padx=5, pady=5, sticky='ew')

btn_delete_whitelist = ttk.Button(whitelist_frame, text="Delete MAC Address", command=lambda: delete_mac_address(False))
btn_delete_whitelist.grid(row=0, column=11, padx=5, pady=5, sticky='ew')

btn_edit_whitelist = ttk.Button(whitelist_frame, text="Edit", command=edit_WL_mac_address)
btn_edit_whitelist.grid(row=0, column=12, padx=5, pady=5, sticky='ew')

btn_exit_whitelist = ttk.Button(whitelist_frame, text="Exit", command=on_closing)
btn_exit_whitelist.grid(row=0, column=13, padx=5, pady=5, sticky='ew')

btn_SW_interface = ttk.Button(root_frame, text="Switch Interface Mode", command=switch_interface_mode)
btn_SW_interface.grid(row=0, column=2, padx=5, pady=5, sticky='ew')

btn_refresh_interfaces = ttk.Button(root_frame, text="Refresh Interfaces", command=refresh_interfaces)
btn_refresh_interfaces.grid(row=0, column=3, padx=5, pady=5, sticky='ew')

btn_auto_BL = ttk.Button(root_frame, text="Auto Blacklist: Running", command=stop_auto_BL)
btn_auto_BL.grid(row=0, column=4, padx=5, pady=5, sticky='ew')

tree_whitelist_frame = ttk.Frame(whitelist_tab)
# tree_whitelist_frame.pack(expand=True, fill='both')
tree_whitelist_frame.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
whitelist_tab.grid_rowconfigure(1, weight=1)
whitelist_tab.grid_columnconfigure(0, weight=1)

tree_whitelist = ttk.Treeview(tree_whitelist_frame, columns=("ID", "BSSID", "Station MAC", "Channel", "Device Name", "Device Type"), show='headings')
tree_whitelist.heading("ID", text="ID")
tree_whitelist.heading("BSSID", text="BSSID")
tree_whitelist.heading("Station MAC", text="Station MAC")
tree_whitelist.heading("Channel", text="Channel")
tree_whitelist.heading("Device Name", text="Device Name")
tree_whitelist.heading("Device Type", text="Device Type")
# tree_whitelist.pack(expand=True, fill=tk.BOTH)
tree_whitelist.grid(row=0, column=0, sticky="nsew")

tree_whitelist_frame.grid_rowconfigure(0, weight=1)
tree_whitelist_frame.grid_columnconfigure(0, weight=1)

for col in ("ID", "BSSID", "Station MAC", "Channel", "Device Name", "Device Type"):
    tree_whitelist.heading(col, text=col)

blacklist_frame = ttk.Frame(blacklist_tab)
# blacklist_frame.pack(pady=10, padx=10, fill=tk.X)
blacklist_frame.grid(row=0, column=0, pady=10, padx=10, sticky='ew')

tk.Label(blacklist_frame, text="BSSID").grid(row=0, column=0, padx=5, pady=5, sticky='w')
entry_bssid_mac_blacklist = ttk.Entry(blacklist_frame, font=("Arial", 12))
entry_bssid_mac_blacklist.grid(row=0, column=1, padx=5, pady=5, sticky='ew')

tk.Label(blacklist_frame, text="Station MAC").grid(row=0, column=2, padx=5, pady=5, sticky='w')
entry_station_mac_blacklist = ttk.Entry(blacklist_frame, font=("Arial", 12))
entry_station_mac_blacklist.grid(row=0, column=3, padx=5, pady=5, sticky='ew')

tk.Label(blacklist_frame, text="Channel").grid(row=0, column=4, padx=5, pady=5, sticky='w')
entry_channel_blacklist = ttk.Entry(blacklist_frame, font=("Arial", 12))
entry_channel_blacklist.grid(row=0, column=5, padx=5, pady=5, sticky='ew')

tk.Label(blacklist_frame, text="Device Name").grid(row=0, column=6, padx=5, pady=5, sticky='w')
entry_device_name_blacklist = ttk.Entry(blacklist_frame, font=("Arial", 12))
entry_device_name_blacklist.grid(row=0, column=7, padx=5, pady=5, sticky='ew')

tk.Label(blacklist_frame, text="Device Type").grid(row=0, column=8, padx=5, pady=5, sticky='w')
device_type_var_blacklist = tk.StringVar()
device_type_combobox_blacklist = ttk.Combobox(blacklist_frame, textvariable=device_type_var_blacklist, state="readonly")
device_type_combobox_blacklist["values"] = select_device_type
device_type_combobox_blacklist.grid(row=0, column=9, padx=5, pady=5, sticky='ew')

btn_save_blacklist = ttk.Button(blacklist_frame, text="Save MAC Address", command=save_BL_mac_address)
btn_save_blacklist.grid(row=0, column=10, padx=5, pady=5, sticky='ew')

btn_delete_blacklist = ttk.Button(blacklist_frame, text="Delete MAC Address", command=lambda: delete_mac_address(True))
btn_delete_blacklist.grid(row=0, column=11, padx=5, pady=5, sticky='ew')

btn_edit_blacklist = ttk.Button(blacklist_frame, text="Edit", command=edit_BL_mac_address)
btn_edit_blacklist.grid(row=0, column=12, padx=5, pady=5, sticky='ew')

btn_exit_blacklist = ttk.Button(blacklist_frame, text="Exit", command=on_closing)
btn_exit_blacklist.grid(row=0, column=13, padx=5, pady=5, sticky='ew')

tree_blacklist_frame = ttk.Frame(blacklist_tab)
# tree_blacklist_frame.pack(expand=True, fill='both')

tree_blacklist_frame.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
blacklist_tab.grid_rowconfigure(1, weight=1)
blacklist_tab.grid_columnconfigure(0, weight=1)

tree_blacklist = ttk.Treeview(tree_blacklist_frame, columns=("ID", "BSSID", "Station MAC", "Channel", "Device Name", "Device Type"), show='headings')
tree_blacklist.heading("ID", text="ID")
tree_blacklist.heading("BSSID", text="BSSID")
tree_blacklist.heading("Station MAC", text="Station MAC")
tree_blacklist.heading("Channel", text="Channel")
tree_blacklist.heading("Device Name", text="Device Name")
tree_blacklist.heading("Device Type", text="Device Type")
# tree_blacklist.pack(expand=True, fill=tk.BOTH)
tree_blacklist.grid(row=0, column=0, sticky="nsew")

tree_blacklist_frame.grid_rowconfigure(0, weight=1)
tree_blacklist_frame.grid_columnconfigure(0, weight=1)

for col in ("ID", "BSSID", "Station MAC", "Channel", "Device Name", "Device Type"):
    tree_blacklist.heading(col, text=col)

root.grid_rowconfigure(0, weight=1)
root.grid_columnconfigure(0, weight=1)

if __name__ == "__main__":
    create_db()
    refresh_interfaces()
    load_WL_MAC_ADDRESS()
    load_BL_MAC_ADDRESS()
    refresh_database()
    run_threaded()

    root.after(10000, check_database_conflict)
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

