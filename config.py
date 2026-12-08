import os

USE_OLD_VER = os.environ.get("USE_OLD_VER") == "1"
script_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "old_ver") if USE_OLD_VER else os.path.dirname(os.path.abspath(__file__))
# script_dir = os.path.dirname(os.path.abspath(__file__))
capture_dir = os.path.join(script_dir, "Deauth_Tool_capture_data")
auto_BL_file_path = os.path.join(script_dir, "blacklisted_manufacturer.csv")
oui_dir = os.path.join(script_dir, "OUI_Folder")
oui_filepath = os.path.join(oui_dir, "oui.csv")
db_path = os.path.join(script_dir, "camera_system.db")
deauth_log_path = os.path.join(script_dir, "deauth_log.log")
device_class_path = os.path.join(script_dir, "device_types.csv")

auto_BLfile_download_url = "https://raw.githubusercontent.com/HEIHEI-git/DL_file/refs/heads/main/blacklisted_manufacturer.csv"
device_class_download_url = "https://raw.githubusercontent.com/HEIHEI-git/DL_file/refs/heads/main/device_types.csv"

band = "abg"
stop_threads = False

oui_download_url = "http://standards-oui.ieee.org/oui/oui.csv"

for folder in [capture_dir, oui_dir]:
    if not os.path.exists(folder):
        os.makedirs(folder)
