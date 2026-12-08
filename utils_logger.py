import os
import sys
from datetime import datetime
import config

log_filename = ""

def setup_directories():
    global log_filename
    for folder in [config.DIR_OUT_DATA, config.DIR_OUT_MKP, config.DIR_LOGS, 
                   config.DIR_EXTRACT, config.DIR_LIVERPOOL, config.DIR_MARKETPLACE]:
        os.makedirs(folder, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_filename = os.path.join(config.DIR_LOGS, f"ejecucion_{timestamp}.log")

def log_print(msg="", end="\n"):
    sys.stdout.write("\033[K") 
    print(msg, end=end, flush=True)
    if log_filename:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(log_filename, "a", encoding="utf-8") as f:
            clean_msg = msg.lstrip('\r\n') 
            f.write(f"[{timestamp}] {clean_msg}{end}")

def prompt_user(prompt_msg):
    print(prompt_msg, end="", flush=True)
    user_input = input().strip()
    if log_filename:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(log_filename, "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {prompt_msg}{user_input}\n")
    return user_input