import os
import time
import re
import subprocess
import tkinter as tk
from tkinter import simpledialog, messagebox
from airodump_script import get_available_interfaces
from config import *

# def get_password():
#     root = tk.Tk()
#     root.withdraw()
#     password = simpledialog.askstring("Password", "Enter your sudo password:", show="*")
#     root.destroy()
#     return password

def execute_command(command):
    try:
        # print(f"Executing Command: {command}")
        process = subprocess.Popen(
            command, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        stdout, stderr = process.communicate()
        return process.returncode, stdout, stderr
    except Exception as e:
        messagebox.showerror("Error", f"An error occurred: {e}")
        return -1, "", str(e)

def verify_password(password):
    returncode, stdout, stderr = execute_command("sudo -S -k whoami", password)
    if returncode == 0 and "root" in stdout:
         return True
    else:
        return False
    
def start_airmon(start_status_bar, interface, debug=False):
    interfaces = get_available_interfaces()
    if not interfaces:
        messagebox.showerror("Error", "No wireless interfaces detected. Please check your WiFi adapter.")
        start_status_bar.show_message("[Error] No wireless interfaces detected. Please check your WiFi adapter.")
        return False

    if interface not in interfaces:
        messagebox.showerror("Error", f"'{interface}' device not found. Please select a valid interface.")
        start_status_bar.show_message(f"[Error] '{interface}' device not found. Please select a valid interface.")
        return False

    returncode, stdout, stderr = execute_command(f"sudo -S airmon-ng start {interface}")

    if debug:
        print("Command Output (stdout):", stdout)
        print("Command Error (stderr):", stderr)

    if "monitor mode enabled" in stdout or "monitor mode already enabled" in stdout:
        if not interface.endswith("mon"):
            new_interface = interface + "mon"
            rename_cmd = f"sudo ip link set {interface} down && sudo ip link set {interface} name {new_interface} && sudo ip link set {new_interface} up"
            rc, out, err = execute_command(rename_cmd)
            if rc != 0:
                start_status_bar.show_message(f"[Error] Failed to rename interface: {err}")
                messagebox.showerror("Error", f"Failed to rename interface: {err}")
                return False
            interface = new_interface
        start_status_bar.show_message(f"[Success] Monitor mode for '{interface}' is enabled.")
        # messagebox.showinfo("Success", f"Monitor mode for '{interface}' is enabled.")
        return True
    elif "managed mode enabled" in stdout or "managed mode already enabled" in stdout:
        start_status_bar.show_message(f"[Success] Managed mode for '{interface}' is enabled.")
        # messagebox.showinfo("Success", f"Managed mode for '{interface}' is enabled.")
        return True
    elif "does not exist" in stderr:
        start_status_bar.show_message(f"[Error] '{interface}' device not found. Please insert the WiFi USB Adapter.")
        messagebox.showerror("Error", f"'{interface}' device not found. Please insert the WiFi USB Adapter.")
        return False
    else:
        start_status_bar.show_message(f"[Error] Failed to enable '{interface}'. Debug info:\n{stdout}")
        messagebox.showerror("Error", f"Failed to enable '{interface}'. Debug info:\n{stdout}")
        return False

def oui_dl(start_status_bar):
    try:
        output_file = os.path.join(oui_dir, "oui.csv")

        if os.path.exists(output_file):
            modified_time = os.path.getmtime(output_file)
            if time.time() - modified_time < 86400:
                print("OUI file is up-to-date. Skipping download.")
                start_status_bar.show_message("[OUI Data] OUI file is already up-to-date.")
                # messagebox.showinfo("OUI Data", "OUI file is already up-to-date.")
                return

        print("[*]Downloading latest OUI file...")

        start_status_bar.show_message("[Download] Starting download of OUI CSV file...")
        # messagebox.showinfo("Download", "Starting download of OUI CSV file...")

        # progress_window = tk.Toplevel()
        # progress_window.title("Downloading OUI Data...")
        # progress_window.geometry("400x100")
        # progress_label = tk.Label(progress_window, text="Downloading: 0%", font=("Arial", 12))
        # progress_label.pack(pady=20)
        # progress_window.lift()
        # progress_window.update()

        command = ["sudo", "wget", "-q", "--show-progress", "-O", output_file, oui_download_url]
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        while True:
            line = process.stderr.readline()
            if not line:
                break

            if "%" in line:
                percent_match = re.search(r"(\d+)%", line)
                if percent_match:
                    progress = int(percent_match.group(1))
                    # progress_label.config(text=f"Downloading: {progress}%")
                    start_status_bar.show_message(f"Downloading OUI Data...[Downloading: {progress}%]")
                    # progress_window.update()

        process.wait()
        # progress_window.destroy()

        if process.returncode == 0:
            start_status_bar.show_message(f"[Success] OUI data has been successfully downloaded to: {output_file}")
            # messagebox.showinfo("Success", f"OUI data has been successfully downloaded to: {output_file}")
            print(f"↳OUI file downloaded to: {output_file}")
            print(f"==>Loading OUI data: {output_file}")
        else:
            start_status_bar.show_message("[Error] Failed to download the OUI file. Please check your network connection or permissions!")
            messagebox.showerror("Error", "Failed to download the OUI file. Please check your network connection or permissions!")
    
    except subprocess.CalledProcessError as e:
        print(f"Error downloading OUI file: {e}")
        start_status_bar.show_message("[Error] Failed to download the OUI file. Please check your network connection or permissions!")
        messagebox.showerror("Error", "Failed to download the OUI file. Please check your network connection or permissions!")

def filter_CSV_dl(start_status_bar):
    try:
        output_file = os.path.join(script_dir, "blacklisted_manufacturer.csv")

        if os.path.exists(output_file):
            modified_time = os.path.getmtime(output_file)
            if time.time() - modified_time < 86400:
                print("Blacklisted Manufacturer CSV is up-to-date. Skipping download.")
                start_status_bar.show_message("[Blacklisted Manufacturer Data] Blacklisted Manufacturer file is already up-to-date.")
                # messagebox.showinfo("Blacklisted Manufacturer Data", "Blacklisted Manufacturer file is already up-to-date.")
                return

        print("[*]Downloading latest Blacklisted Manufacturer CSV file...")

        start_status_bar.show_message("[Download] Starting download of Blacklisted Manufacturer CSV file...")
        # messagebox.showinfo("Download", "Starting download of Blacklisted Manufacturer CSV file...")

        # progress_window = tk.Toplevel()
        # progress_window.title("Downloading Blacklisted Manufacturer Data...")
        # progress_window.geometry("400x100")
        # progress_label = tk.Label(progress_window, text="Downloading: 0%", font=("Arial", 12))
        # progress_label.pack(pady=20)
        # progress_window.lift()
        # progress_window.update()
        
        command = ["sudo", "wget", "-q", "--show-progress", "-O", output_file, auto_BLfile_download_url]
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        while True:
            line = process.stderr.readline()
            if not line:
                break

            if "%" in line:
                percent_match = re.search(r"(\d+)%", line)
                if percent_match:
                    progress = int(percent_match.group(1))
                    # progress_label.config(text=f"Downloading: {progress}%")
                    start_status_bar.show_message(f"Downloading Blacklisted Manufacturer Data...[Downloading: {progress}%]")
                    # progress_window.update()

        process.wait()
        # progress_window.destroy()

        if process.returncode == 0:
            start_status_bar.show_message(f"[Success] Blacklisted Manufacturer data has been successfully downloaded to: {output_file}")
            # messagebox.showinfo("Success", f"Blacklisted Manufacturer data has been successfully downloaded to: {output_file}")
            print(f"↳Blacklisted Manufacturer CSV downloaded to: {output_file}")
        else:
            start_status_bar.show_message("[Error] Failed to download the blacklist manufacturer file. Please check your network connection or permissions!")
            messagebox.showerror("Error", "Failed to download the blacklist manufacturer file. Please check your network connection or permissions!")

    except subprocess.CalledProcessError as e:
        print(f"Error downloading blacklist CSV: {e}")
        start_status_bar.show_message("[Error] Failed to download the blacklist manufacturer file. Please check your network connection or permissions!")
        messagebox.showerror("Error", "Failed to download the blacklist manufacturer file. Please check your network connection or permissions!")

def device_class_dl(start_status_bar):
    try:
        output_file = os.path.join(script_dir, "device_types.csv")

        if os.path.exists(output_file):
            modified_time = os.path.getmtime(output_file)
            if time.time() - modified_time < 86400:
                print("Device Class CSV is up-to-date. Skipping download.")
                start_status_bar.show_message("[Device Class Data] Device Class file is already up-to-date.")
                return
        print("[*]Downloading latest Device Class CSV file...")
        start_status_bar.show_message("[Download] Starting download of Device Class CSV file...")
        command = ["sudo", "wget", "-q", "--show-progress", "-O", output_file, device_class_download_url]
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        while True:
            line = process.stderr.readline()
            if not line:
                break

            if "%" in line:
                percent_match = re.search(r"(\d+)%", line)
                if percent_match:
                    progress = int(percent_match.group(1))
                    start_status_bar.show_message(f"Downloading Device Class Data...[Downloading: {progress}%]")

        process.wait()

        if process.returncode == 0:
            start_status_bar.show_message(f"[Success] Device Class data has been successfully downloaded to: {output_file}")
            print(f"↳Device Class CSV downloaded to: {output_file}")
        else:
            start_status_bar.show_message("[Error] Failed to download the Device Class file. Please check your network connection or permissions!")
            messagebox.showerror("Error", "Failed to download the Device Class file. Please check your network connection or permissions!")

    except subprocess.CalledProcessError as e:
        print(f"Error downloading blacklist CSV: {e}")
        start_status_bar.show_message("[Error] Failed to download the Device Class file. Please check your network connection or permissions!")
        messagebox.showerror("Error", "Failed to download the Device Class file. Please check your network connection or permissions!")

# def main():
#     for _ in range(3):
#         password = get_password()
#         if not password:
#             messagebox.showerror("Error", "Password is required to proceed.")
#             return

#         if verify_password(password):
#             messagebox.showinfo("Success", "Password verified successfully.")
#             break
#         else:
#             messagebox.showerror("Error", "Incorrect password! Please try again.")
#     else:
#         messagebox.showerror("Error", "Too many incorrect password attempts. Exiting.")
#         return

#     filter_CSV_dl()
#     start_airmon(password)

def main():
    if os.geteuid() != 0:
        print("Please run this script using sudo")
        return

    if not USE_OLD_VER:
        filter_CSV_dl()
        device_class_dl()
        oui_dl()
        
        available_interfaces = get_available_interfaces()
        if available_interfaces:
            start_airmon(available_interfaces[0])

if __name__ == "__main__":
    main()