from pyrogram import Client
from pyrogram.types import InputPhoneContact
import pandas as pd
import time
import os
import json
from datetime import datetime, timedelta

# Get input from user
api_id = int(input("🔑 Enter your api_id: "))
api_hash = input("🔐 Enter your api_hash: ").strip()
session_name = input("📂 Enter session name: ").strip()

excel_path = input("📄 Enter path to Excel file with phone numbers (e.g. phoneNumbers.xlsx or E:\\data\\contacts.xlsx): ").strip()
message_text = input("📝 Enter the message text: ").strip()
caption_text = input("🖼️ Enter the photo caption: ").strip()
photo_path = input("📁 Enter the photo file path (e.g. present.jpg): ").strip()

max_messages_per_day = int(input("📊 Maximum number of messages to send per day: "))

# Read Excel file
df = pd.read_excel(excel_path)
results = []

# Load previous report log
report_file = "report_log.json"
if os.path.exists(report_file):
    with open(report_file, "r", encoding="utf-8") as f:
        previous_logs = json.load(f)
else:
    previous_logs = []

# Filter out numbers contacted in the last 7 days
now = datetime.now()
cutoff_time = now - timedelta(days=7)
recent_numbers = [entry["phone"] for entry in previous_logs if datetime.fromisoformat(entry["time"]) > cutoff_time]

sent_today = 0

with Client(session_name, api_id, api_hash) as app:
    for index, row in df.iterrows():
        local_number = str(row['phone']).strip()
        if local_number.startswith("0"):
            local_number = local_number[1:]
        full_number = "0098" + local_number

        if full_number in recent_numbers:
            print(f"⏩ Skipped (already messaged in the last 7 days): {full_number}")
            continue

        if sent_today >= max_messages_per_day:
            print("🚫 Daily message limit reached. Stopping.")
            break

        try:
            contact = InputPhoneContact(full_number, "Web Introduction", "Telegram")
            result = app.import_contacts([contact])
            time.sleep(1)

            user = result.users[0] if result.users else None
            if user is None:
                raise Exception("User not found after importing contact")

            chat_id = user.id
            app.send_message(chat_id, message_text)
            time.sleep(2)

            app.send_photo(chat_id, photo_path, caption=caption_text)
            time.sleep(2)

            app.delete_contacts(user_ids=[chat_id])
            print(f"✅ Message sent and contact deleted: {full_number}")

            results.append({"phone": full_number, "status": "Success", "error": ""})
            previous_logs.append({"phone": full_number, "time": now.isoformat()})
            sent_today += 1

        except Exception as e:
            error_msg = str(e)
            if "FLOOD_WAIT" in error_msg:
                wait_time = int(error_msg.split("FLOOD_WAIT_")[1].split("]")[0])
                print(f"⏳ Flood wait: sleeping for {wait_time} seconds...")
                time.sleep(wait_time)
                continue
            else:
                print(f"❌ Failed to send to {full_number}: {error_msg}")
                results.append({"phone": full_number, "status": "Failed", "error": error_msg})
                time.sleep(3)

# Save report files
report_df = pd.DataFrame(results)
report_df.to_csv("report.csv", index=False, encoding="utf-8-sig")

with open(report_file, "w", encoding="utf-8") as f:
    json.dump(previous_logs, f, ensure_ascii=False, indent=2)

print("📄 Report saved: report.csv and report_log.json")
