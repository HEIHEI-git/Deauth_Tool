import os
import re
import subprocess
import threading
import time
import csv
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
from config import *

is_updating = True
latest_file = None

if not os.path.exists(capture_dir):
    os.makedirs(capture_dir)
if not os.path.exists(oui_dir):
    os.makedirs(oui_dir)



# 刷新可用嘅 Interface
def get_available_interfaces():
    try:
        iwconfig_result = subprocess.run(
            ["iwconfig"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True
        )
        iw_interfaces = re.findall(r'^(\S+)\s+IEEE 802\.11', iwconfig_result.stdout, re.MULTILINE)
        
        # 使用 ip link 獲取所有 interface
        ip_link_result = subprocess.run(
            ["ip", "link"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True
        )
        ip_interfaces = re.findall(r'^\d+:\s+(\S+?):', ip_link_result.stdout, re.MULTILINE)
        
        # 合併兩個結果並過濾包含 'wlan' 或 'mon' 的 interface
        wireless_interfaces = [iface for iface in set(iw_interfaces + ip_interfaces) if re.match(r'wlan\d*|.*mon', iface)]
        
        return wireless_interfaces
    
    except Exception as e:
        print(f"Error fetching interfaces: {e}")
        return []

# 初始化 interface
def get_default_interface():
    interfaces = get_available_interfaces()
    return interfaces[0] if interfaces else None
interface = get_default_interface()

# 切換 Interface 模式
def SW_interface_mode(selected_interface):
    global interface
    try:
        org_interface = selected_interface
        if 'mon' in selected_interface:
            mode = "managed"
            new_interface = selected_interface.replace('mon', '')
            commands = [
                # ["sudo", "ip", "link", "set", selected_interface, "down"],
                # ["sudo", "ip", "link", "set", selected_interface, "name", new_interface],
                # ["sudo", "ip", "link", "set", new_interface, "up"],
                # ["sudo", "airmon-ng", "check", "kill"],
                # ["sudo", "systemctl", "restart", "NetworkManager"],
                # ["sudo", "iw", "dev", new_interface, "set", "type", "managed"],
                # ["iwconfig"]
                ["sudo", "ip", "link", "set", selected_interface, "down"],
                ["sudo", "iw", "dev", selected_interface, "set", "type", "managed"],
                ["sudo", "ip", "link", "set", selected_interface, "name", new_interface],
                ["sudo", "ip", "link", "set", new_interface, "up"],
                ["sudo", "systemctl", "restart", "NetworkManager"],
                ["iwconfig"]
            ]
        else:
            mode = "monitor"
            new_interface = f"{selected_interface}mon"
            commands = [
                # ["sudo", "ip", "link", "set", selected_interface, "down"],
                # ["sudo", "ip", "link", "set", selected_interface, "name", new_interface],
                # ["sudo", "ip", "link", "set", new_interface, "up"],
                # ["sudo", "airmon-ng", "check", "kill"],
                # ["sudo", "systemctl", "restart", "NetworkManager"],
                # ["sudo", "iw", "dev", new_interface, "set", "type", "monitor"],
                # ["iwconfig"]
                ["sudo", "systemctl", "stop", "NetworkManager"],
                ["sudo", "airmon-ng", "check", "kill"],
                ["sudo", "ip", "link", "set", selected_interface, "down"],
                ["sudo", "iw", "dev", selected_interface, "set", "type", "monitor"],
                ["sudo", "ip", "link", "set", selected_interface, "name", new_interface],
                ["sudo", "ip", "link", "set", new_interface, "up"],
                ["sudo", "systemctl", "restart", "NetworkManager"],
                ["iwconfig"]
            ]
        
        for cmd in commands:
            subprocess.run(cmd, check=True)
            time.sleep(1)
        iwconfig_result = subprocess.run(
            ["iwconfig"], stdout=subprocess.PIPE, text=True
        ).stdout
        
        if mode == "managed" and new_interface in iwconfig_result and "Mode:Managed" in iwconfig_result:
            print(f"Interface {org_interface} successfully switched to MANAGED mode as {new_interface}.")
        elif mode == "monitor" and new_interface in iwconfig_result and "Mode:Monitor" in iwconfig_result:
            print(f"Interface {org_interface} successfully switched to MONITOR mode as {new_interface}.")
        else:
            raise Exception(f"Failed to verify interface mode change for {new_interface}.")

        interface = new_interface
        print(f"Interface {org_interface} switched to {mode} mode as ({new_interface}) successfully.")
        return new_interface
    
    except subprocess.CalledProcessError as e:
        print(f"Failed to switch interface mode: {e}")
        messagebox.showerror("Error", f"Failed to switch interface: {e}")
        return None
    
    except Exception as e:
        print(f"Unexpected errors: {e}")
        messagebox.showerror("Error", f"Unexpected error: {e}")
        return None

# 下載 OUI
def oui_dl():
    try:
        download_url = "http://standards-oui.ieee.org/oui/oui.csv"
        output_file = os.path.join(oui_dir, "oui.csv")
        
        print("[*]Downloading latest OUI file...")
        command = f"sudo wget {download_url} -O {output_file}"
        process = subprocess.run(command, shell=True, check=True)
        print(f"↳OUI file downloaded to: {output_file}")
        messagebox.showinfo("Success", f"OUI data has been successfully downloaded to: {output_file}")

    except subprocess.CalledProcessError as e:
        print(f"Error downloading OUI file: {e}")
        messagebox.showerror("Error", "Failed to download the OUI file. Please check your network connection or permissions!")

# 載入&解析 OUI 資料,從指定嘅 CSV file中讀取 MAC 地址同公司名稱對應關係
def load_oui_data(filepath):
    try:
        # 加載 OUI 資料中嘅 Assignment(MAC_OUI) 同 Organization Name 欄
        df = pd.read_csv(filepath, usecols=["Assignment", "Organization Name"], encoding="utf-8")
        df["Assignment"] = df["Assignment"].str.strip().str.upper()
        df["Organization Name"] = df["Organization Name"].str.strip()

        oui_data = df.set_index("Assignment")["Organization Name"].to_dict()
        return oui_data
    except Exception as e:
        print(f"Unable to load OUI data: {e}")
        return {}

# 從 CSV 載入相應的 Device Class
def Load_device_class(filepath):
    device_class_dict = {} 

    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as csvfile:
            reader = csv.reader(csvfile)
            for row in reader:
                if len(row) >= 2:
                    manufacturer = row[0].strip()
                    device_class = row[1].strip()
                    device_class_dict[manufacturer] = device_class
                
    except Exception as e:
        print(f"Unable to load Device Class data: {e}")

    return device_class_dict

# 判斷裝置類型
def get_device_class(organization):
    if organization in device_class_dict:
        return device_class_dict[organization]
    for manufacturer, device_class in device_class_dict.items():
        if manufacturer.lower() in organization.lower():
            return device_class
    return "Unknown"

# 設置 OUI file路徑
if os.path.exists(oui_filepath):
    oui_dict = load_oui_data(oui_filepath)
else:
    oui_dict = {}

# 設置 Device Class file路徑
if os.path.exists(device_class_path):
    device_class_dict = Load_device_class(device_class_path)
else:
    device_class_dict = {}

# airodump-ng 執行 function
# 啟動 airodump-ng 並將output保存為 CSV file
def run_airodump():
    if not interface:
        print("Error: Interface is not set. Please select a valid interface.")
        print (f"{interface}")
        return

    while True:
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(capture_dir, f"airodump_output_{timestamp}.csv")

        clean_old_csv_files(capture_dir, keep_count=1)

        command = [
            "sudo", "airodump-ng", "--band", band, interface, "--output-format", "csv", "--write", output_file
        ]

        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        stdout, stderr = process.communicate()

        if process.returncode == 0:
            print(f"[Airodump-ng] Results saved to: {output_file}")
        else:
            print(f"[Airodump-ng] Error occurred: {stderr.decode()}")

        time.sleep(1)

# 解析 CSV file
# 從 airodump-ng 生成嘅 CSV file中提取 BSSID 同 Station MAC 資料
def parse_csv(filepath):
    # print(f"Parsing file: {filepath}")
    combined_data = []  # 合併嘅 BSSID 同 Station 資料
    bssid_channel = {}  # 用嚟儲存 BSSID 
    bssid_class = {} # 判斷 BSSID 連接嘅類型


    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as csvfile:
            reader = csv.reader(csvfile)
            current_section = None

            for row in reader:
                if len(row) == 0:
                    continue
                if row[0] == "BSSID":
                    current_section = "bssid"
                    continue
                elif row[0] == "Station MAC":
                    current_section = "station"
                    continue

                # 解析 BSSID 資料
                if current_section == "bssid" and len(row) >= 14:
                    bssid = row[0].strip()
                    channel = row[3].strip()
                    oui_key = bssid.replace(":", "").upper()[:6]  # 提取前 6 位作為 OUI Key
                    bssid_org = oui_dict.get(oui_key, "Unknown")
                    device_class = get_device_class(bssid_org)
                    bssid_channel[bssid] = channel
                    bssid_class[bssid] = device_class
                    combined_data.append({"BSSID": bssid, "Station MAC": "", "Channel": channel, "Organization": bssid_org, "Device Class": device_class, "Connected to phone": False})

                # 解析 Station 資料
                elif current_section == "station" and len(row) >= 6:
                    station_mac = row[0].strip()
                    bssid = row[5].strip()
                    oui_key_station = station_mac.replace(":", "").upper()[:6]  # 提取 Station MAC 的 OUI Key
                    station_org = oui_dict.get(oui_key_station, "Unknown")
                    device_class = get_device_class(station_org)
                    channel = bssid_channel.get(bssid, "")
                    bssid_class[station_mac] = device_class
                    connected_to_phone = "Phone" in bssid_class.get(bssid, "")
                    combined_data.append({"BSSID": bssid, "Station MAC": station_mac, "Channel": channel, "Organization": station_org, "Device Class": device_class, "Connected to phone": connected_to_phone})

    except csv.Error as e:
        print(f"CSV parsing error: {e}")
    except Exception as e:
        print(f"An error occurred while parsing the CSV: {e}")

    return combined_data

# 搜索指定目錄下最新生成嘅 CSV file
def find_new_csv(capture_dir):
    csv_files = [os.path.join(capture_dir, f) for f in os.listdir(capture_dir) if f.endswith(".csv")]
    if not csv_files:
        return None
    
    if USE_OLD_VER:
        csv_files.sort(key=os.path.getctime)
        return csv_files[0]
    else:
        csv_files.sort(key=os.path.getctime)
        return csv_files[-1]

# 刪除目錄中多餘嘅舊 CSV file
# 清理舊file嘅function (keep 2個CSV file[1舊,1新])
def clean_old_csv_files(directory, keep_count=1):
    csv_files = [os.path.join(directory, f) for f in os.listdir(directory) if f.endswith(".csv")]

    if len(csv_files) > keep_count:
        csv_files.sort()
        for file_to_delete in csv_files[:-keep_count]:
            try:
                os.remove(file_to_delete)
                print(f"↳Deleted old file: {file_to_delete}")
            except PermissionError:
                print(f"Permission denied. Try deleting {file_to_delete} with sudo.")
                subprocess.run(["sudo", "rm", "-f", file_to_delete], check=True)
                print(f"↳Deleted old file with sudo: {file_to_delete}")
            except Exception as e:
                print(f"Failed to delete file {file_to_delete}: {e}")


# GUI 應用程序,用嚟顯示同篩選捕獲嘅數據
class CapturedData:
    def __init__(self, root, status_bar):
        self.root = root
        self.status_bar = status_bar

        # 主頁面
        self.frame = ttk.Frame(self.root)
        self.frame.pack(fill="both", expand=True)

        # 搜索欄
        self.filter_frame = tk.Frame(self.frame)
        self.filter_frame.pack(fill="x", padx=10, pady=5)

        tk.Label(self.filter_frame, text="Search:").pack(side="left", padx=5)
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(self.filter_frame, textvariable=self.search_var)
        self.search_entry.pack(side="left", padx=5)

        self.search_button = ttk.Button(self.filter_frame, text="Search", command=self.filter_data)
        self.search_button.pack(side="left", padx=10)

        # Combobox 篩選器
        tk.Label(self.filter_frame, text="Select Organization Name:").pack(side="left", padx=5)
        self.org_combobox = ttk.Combobox(self.filter_frame, state="readonly")
        self.org_combobox.pack(side="left", padx=5)
        
        # Combobox 篩選器 'tag'
        tk.Label(self.filter_frame, text="Tag:").pack(side="left", padx=5)
        self.tag_combobox = ttk.Combobox(self.filter_frame, state="readonly")
        self.tag_combobox.pack(side="left", padx=5)

        # Stop/Continue 按鈕
        self.stop_button = ttk.Button(self.filter_frame, text="Stop", command=self.toggle_update)
        self.stop_button.pack(side="left", padx=5)

        # Whitelist/Blacklist 按鈕
        self.add_whitelist_button = ttk.Button(self.filter_frame, text="Add In Whitelist", command=self.add_to_whitelist)
        self.add_whitelist_button.pack(side="left", padx=5)

        self.add_blacklist_button = ttk.Button(self.filter_frame, text="Add In Blacklist", command=self.add_to_blacklist)
        self.add_blacklist_button.pack(side="left", padx=5)

        # TK 顯示嘅數據
        self.tree = ttk.Treeview(self.frame, columns=("BSSID", "Station MAC", "Channel", "Organization", "Device Class"), show="headings")
        self.tree.heading("BSSID", text="BSSID")
        self.tree.heading("Station MAC", text="Station MAC")
        self.tree.heading("Channel", text="Channel")
        self.tree.heading("Organization", text="Organization")
        self.tree.heading("Device Class", text="Device Class")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree_frame = ttk.Frame(self.frame)
        self.tree_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self.scrollbar = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.scrollbar.set)
        self.scrollbar.pack(side="right", fill="y")

        self.unique_organizations = set()
        self.update_gui()

        # 初始化
        self.update_combobox()
        self.org_combobox.bind("<<ComboboxSelected>>", self.apply_combobox_filter)
        self.tag_combobox.bind("<<ComboboxSelected>>", self.apply_tag_filter)

        # WL/BL 顏色
        self.tree.tag_configure("whitelist bssid", background="#ccffcc")
        self.tree.tag_configure("whitelist station", background="lightgreen")
        self.tree.tag_configure("blacklist bssid", background="#ffcccc")
        self.tree.tag_configure("blacklist station", background="lightcoral")

        # BL候選/電話連接
        self.tree.tag_configure("blacklist candidate", background="yellow")
        self.tree.tag_configure("phone connect", background="#ccf2ff")

    # 喺whitelist攞data
    def get_whitelist_macs(self):
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT bssid_mac, station_mac FROM WL_MAC_ADDRESS")
        rows = cursor.fetchall()
        conn.close()
        wl_bssid = set()
        wl_station = set()
        for bssid_mac, station_mac in rows:
            if bssid_mac:
                wl_bssid.add(bssid_mac)
            if station_mac:
                wl_station.add(station_mac)
        return wl_bssid, wl_station
    
    # 喺blacklist攞data
    def get_blacklist_macs(self):
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT bssid_mac, station_mac FROM BL_MAC_ADDRESS")
        rows = cursor.fetchall()
        conn.close()
        bl_bssid = set()
        bl_station = set()
        for bssid_mac, station_mac in rows:
            if bssid_mac:
                bl_bssid.add(bssid_mac)
            if station_mac:
                bl_station.add(station_mac)
        return bl_bssid, bl_station


    # 記錄 whitelist 配對組合 (BSSID, Station MAC)
    def get_whitelist_pairs(self):
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT bssid_mac, station_mac FROM WL_MAC_ADDRESS")
        pairs = set(cursor.fetchall())
        conn.close()
        return pairs

    # 記錄 blacklist 配對組合 (BSSID, Station MAC)
    def get_blacklist_pairs(self):
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT bssid_mac, station_mac FROM BL_MAC_ADDRESS")
        pairs = set(cursor.fetchall())
        conn.close()
        return pairs


    # 定期更新 GUI 顯示嘅數據
    def update_gui(self):
        global latest_file, is_updating
        if not is_updating:
            self.root.after(1000, self.update_gui)
            return
        try:
            new_file = find_new_csv(capture_dir)
            if new_file:
                latest_file = new_file

            if latest_file:
                self.status_bar.show_message(f"Update Captured Data ==> Parsing file: {latest_file}")
                combined_data = parse_csv(latest_file)
                self.tree.delete(*self.tree.get_children())
                self.unique_organizations.clear()
                wl_pairs = self.get_whitelist_pairs()
                bl_pairs = self.get_blacklist_pairs()
                for data in combined_data:
                    bssid = data["BSSID"]
                    station_mac = data["Station MAC"]
                    channel = data["Channel"]
                    org_name = data["Organization"]
                    device_class = data.get("Device Class", "Unknown")
                    connected_to_phone = data.get("Connected to phone", False)

                    tag = ""

                    if (bssid, station_mac) in wl_pairs:
                        tag = "whitelist station" if station_mac else "whitelist bssid"
                    elif (bssid, station_mac) in bl_pairs:
                        tag = "blacklist station" if station_mac else "blacklist bssid"
                    elif device_class == "IP Camera":
                        tag = "blacklist candidate"
                    elif connected_to_phone:
                        tag = "phone connect"


                    self.tree.insert("", "end", values=(bssid, station_mac, channel, org_name, device_class), tags=(tag,) if tag else ())
                    self.unique_organizations.add(org_name)

                self.update_combobox()

        except Exception as e:
            print(f"An error occurred while updating the capture data page: {e}")
        finally:
            self.root.after(1000, self.update_gui)

    # 更新篩選條件嘅下拉列表
    def update_combobox(self):
        current_values = list(self.unique_organizations)
        self.org_combobox["values"] = ["All"] + current_values
        self.org_combobox.current(0)

        all_tags = set()
        for item_id in self.tree.get_children():
            tags = self.tree.item(item_id, "tags")
            if tags:
                all_tags.update(tags)

        self.tag_combobox["values"] = ["All"] + sorted(all_tags)
        self.tag_combobox.current(0)

    # # 根據搜索欄嘅文字篩選數據 (need Enter ":")
    # def filter_data(self):
    #     search_text = self.search_var.get().lower()
    #     self.tree.delete(*self.tree.get_children())
    #     for data in parse_csv(latest_file):
    #         if any(search_text in str(value).lower() for value in data.values()):
    #             self.tree.insert("", "end", values=(data["BSSID"], data["Station MAC"], data["Organization"]))
    #     self.update_combobox()

    # 根據搜索欄嘅文字篩選數據
    def filter_data(self):
        search_text = self.search_var.get().lower()

        # 被無視嘅keyword
        ignored_keywords = ["phone", "computer", "iot device", "router", "ip camera", "none"] # unknown 除外
        if search_text in ignored_keywords:
            return

        # 格式化 MAC 地址為部分帶冒號嘅格式
        def formatted_mac(mac_address):
            mac_address = re.sub(r'[^a-fA-F0-9]', '', mac_address) # 刪除16進制以外嘅文字
            return ':'.join(mac_address[i:i+2] for i in range(0, len(mac_address), 2)) # 添加冒號
                
        format_mac = formatted_mac(search_text)
        self.tree.delete(*self.tree.get_children())
        wl_pairs = self.get_whitelist_pairs()
        bl_pairs = self.get_blacklist_pairs()
        for data in parse_csv(latest_file):
            bssid = data["BSSID"]
            station_mac = data["Station MAC"]
            channel = data["Channel"]
            org_name = data["Organization"]
            device_class = data.get("Device Class", "Unknown")
            connected_to_phone = data.get("Connected to phone", False)

            fmt_bssid = bssid.lower()
            fmt_station_mac = station_mac.lower()
            fmt_org_name = org_name.lower()

            if (format_mac and (format_mac in fmt_bssid or format_mac in fmt_station_mac)) or (search_text in channel) or (search_text in fmt_org_name):
                tag = ""
                if (bssid, station_mac) in wl_pairs:
                    tag = "whitelist station" if station_mac else "whitelist bssid"
                elif (bssid, station_mac) in bl_pairs:
                    tag = "blacklist station" if station_mac else "blacklist bssid"
                elif device_class == "IP Camera":
                    tag = "blacklist candidate"
                elif connected_to_phone:
                    tag = "phone connect"

                self.tree.insert("", "end", values=(bssid, station_mac, channel, org_name, device_class), tags=(tag,) if tag else ())

            # if (format_mac and (format_mac in bssid or format_mac in station_mac)) or (search_text in channel) or (search_text in org_name):
            #     self.tree.insert("", "end", values=(data["BSSID"], data["Station MAC"], data["Channel"], data["Organization"], device_class))

    # 根據下拉選單篩選數據
    def apply_combobox_filter(self, event):
        selected_org = self.org_combobox.get()
        self.tree.delete(*self.tree.get_children())
        wl_pairs = self.get_whitelist_pairs()
        bl_pairs = self.get_blacklist_pairs()
        for data in parse_csv(latest_file):
            bssid = data["BSSID"]
            station_mac = data["Station MAC"]
            channel = data["Channel"]
            org_name = data["Organization"]
            device_class = data.get("Device Class", "Unknown")
            connected_to_phone = data.get("Connected to phone", False)
            if selected_org == "All" or data["Organization"] == selected_org:
                tag = ""
                if (bssid, station_mac) in wl_pairs:
                        tag = "whitelist station" if station_mac else "whitelist bssid"
                elif (bssid, station_mac) in bl_pairs:
                    tag = "blacklist station" if station_mac else "blacklist bssid"
                elif device_class == "IP Camera":
                    tag = "blacklist candidate"
                elif connected_to_phone:
                    tag = "phone connect"

                self.tree.insert("", "end", values=(bssid.upper(), station_mac.upper(), channel, org_name, device_class), tags=(tag,) if tag else ())
                # self.tree.insert("", "end", values=(data["BSSID"], data["Station MAC"], data["Channel"], data["Organization"], device_class))

    # 根據下拉選單篩選數據 'tag'
    def apply_tag_filter(self, event):
        selected_tag = self.tag_combobox.get()
        self.tree.delete(*self.tree.get_children())
        wl_pairs = self.get_whitelist_pairs()
        bl_pairs = self.get_blacklist_pairs()
        for data in parse_csv(latest_file):
            bssid = data["BSSID"]
            station_mac = data["Station MAC"]
            channel = data["Channel"]
            org_name = data["Organization"]
            device_class = data.get("Device Class", "Unknown")
            connected_to_phone = data.get("Connected to phone", False)
            tag = ""
            if (bssid, station_mac) in wl_pairs:
                tag = "whitelist station" if station_mac else "whitelist bssid"
            elif (bssid, station_mac) in bl_pairs:
                tag = "blacklist station" if station_mac else "blacklist bssid"
            elif device_class == "IP Camera":
                tag = "blacklist candidate"
            elif connected_to_phone:
                tag = "phone connect"

            if selected_tag == "All" or tag == selected_tag:
                self.tree.insert("", "end", values=(bssid.upper(), station_mac.upper(), channel, org_name, device_class), tags=(tag,) if tag else ())

    # 切換數據更新 Continue/Stop 嘅狀態
    def toggle_update(self):
        global is_updating
        is_updating = not is_updating
        self.stop_button.config(text="Continue" if not is_updating else "Stop")
        if is_updating:
            self.update_gui()

    # 加入 Whitelist
    def add_to_whitelist(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Selection Error", "Please select a MAC address from the list.")
            return
        
        item = self.tree.item(selected_item)
        bssid = item['values'][0]
        station_mac = item['values'][1]
        channel = item['values'][2]

        if bssid == "(not associated)":
            messagebox.showwarning("Selection Error", "Sorry, This MAC Address cannot be selected.")
            return
        
        if not bssid and not station_mac:
            messagebox.showwarning("Selection Error", "Invalid MAC address selected.")
            return
        

        if station_mac:
            mac_address = station_mac
            device_type = "Station MAC"
        else:
            mac_address = bssid
            device_type = "BSSID"

        mac_address = station_mac if station_mac else bssid

        oui_key = mac_address.replace(":", "").upper()[:6]
        organization_name = oui_dict.get(oui_key, "Unknown")
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        try:
            cursor.execute('''SELECT 1 FROM BL_MAC_ADDRESS WHERE bssid_mac = ? AND station_mac = ?''', (bssid, station_mac))
            if cursor.fetchone():
                messagebox.showwarning("Input Error", "This MAC address pair already exists in the Blacklist.")
                return
            cursor.execute('INSERT OR IGNORE INTO WL_MAC_ADDRESS (bssid_mac, station_mac, channel, device_name, device_type) VALUES (?, ?, ?, ?, ?)',
                        (bssid, station_mac, channel, organization_name, device_type))
            conn.commit()
            messagebox.showinfo("Success", f"{mac_address} added to Whitelist successfully.")
        except sqlite3.IntegrityError:
            messagebox.showwarning("Duplicate Entry", f"{mac_address} already exists in the Whitelist.")
        finally:
            conn.close()

    # 加入 Blacklist
    def add_to_blacklist(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Selection Error", "Please select a MAC address from the list.")
            return
        
        item = self.tree.item(selected_item)
        bssid = item['values'][0]
        station_mac = item['values'][1]
        channel = item['values'][2]

        if bssid == "(not associated)":
            messagebox.showwarning("Selection Error", "Sorry, This MAC Address cannot be selected.")
            return

        if not bssid and not station_mac:
            messagebox.showwarning("Selection Error", "Invalid MAC Address selected.")
            return
        
        if station_mac:
            mac_address = station_mac
            device_type = "Station MAC"
        else:
            mac_address = bssid
            device_type = "BSSID"
        
        mac_address = station_mac if station_mac else bssid

        oui_key = mac_address.replace(":", "").upper()[:6]
        organization_name = oui_dict.get(oui_key, "Unknown")
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        try:
            cursor.execute('''SELECT 1 FROM WL_MAC_ADDRESS WHERE bssid_mac = ? AND station_mac = ?''', (bssid, station_mac))
            if cursor.fetchone():
                messagebox.showwarning("Input Error", "This MAC address pair already exists in the Whitelist.")
                return
            cursor.execute('INSERT OR IGNORE INTO BL_MAC_ADDRESS (bssid_mac, station_mac, channel, device_name, device_type) VALUES (?, ?, ?, ?, ?)',
                        (bssid, station_mac, channel, organization_name, device_type))
            conn.commit()
            messagebox.showinfo("Success", f"{mac_address} added to Blacklist successfully.")
        except sqlite3.IntegrityError:
            messagebox.showwarning("Duplicate Entry", f"{mac_address} already exists in the Blacklist.")
        finally:
            conn.close()

# 啟動threading,執行 airodump-ng 同 GUI
def run_airodump_script_threaded():
    print("Clean up old capture files...")
    clean_old_csv_files(capture_dir, keep_count=1)
    oui_dl()

    airodump_thread = threading.Thread(target=run_airodump)
    airodump_thread.daemon = True
    airodump_thread.start()

    root = tk.Tk()
    app = CapturedData(root)
    root.mainloop()

# main function,用嚟檢查 用戶權限(root) & 啟動program
if __name__ == "__main__":
    if os.geteuid() != 0:
        print("Please run this script using sudo")
    else:
        print("Script is running, please wait...")
        run_airodump_script_threaded()