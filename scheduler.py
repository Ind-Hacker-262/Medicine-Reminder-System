import threading
import time
from datetime import datetime
import pyttsx3
from plyer import notification
import winsound
import database
import socket
import sys

def get_lock():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.bind(("127.0.0.1", 12345))
        return s
    except socket.error:
        sys.exit(0)

class ReminderScheduler:
    def __init__(self):
        self.triggered_today = set()

    def run_forever(self):
        while True:
            now = datetime.now()
            current_time = now.strftime("%H:%M")
            current_date = now.strftime("%Y-%m-%d")
            # Locale-independent day name extraction
            day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
            current_day_short = day_names[now.weekday()]
            
            # Reset statuses to pending if a new day has started
            if database.reset_daily_statuses(current_date):
                self.triggered_today.clear() # Clear memory of triggered alarms for the new day
            
            reminders = database.get_all_reminders()
            for r in reminders:
                days = r.get('days', 'Everyday')
                # Check if it's scheduled for today
                is_today = (days == 'Everyday') or (current_day_short in days)
                
                if is_today and r['time'] == current_time and r['status'] == 'Pending':
                    trigger_id = f"{r['id']}_{current_date}"
                    if trigger_id not in self.triggered_today:
                        self.triggered_today.add(trigger_id)
                        threading.Thread(target=self.trigger_alert, args=(r,), daemon=True).start()
            
            time.sleep(10)  # Check every 10 seconds

    def trigger_alert(self, reminder):
        name = reminder['name']
        time_str = reminder['time']
        reminder_id = reminder['id']
        
        # 1. Desktop notification
        try:
            notification.notify(
                title="Medicine Reminder",
                message=f"Time to take: {name} at {time_str}.\nOpen the app and mark as 'Taken' or 'Missed' to stop the alarm.",
                app_name="Medicine Reminder System",
                timeout=10
            )
        except Exception as e:
            pass

        # 2. Voice Alert
        try:
            import pythoncom
            pythoncom.CoInitialize()
            engine = pyttsx3.init()
            engine.say(f"Time to take your medicine: {name}. Please open the app to stop the alarm.")
            engine.runAndWait()
        except Exception as e:
            pass

        # 3. Sound Alert (Continuous Beep until status changes)
        while True:
            current_r = [x for x in database.get_all_reminders() if x['id'] == reminder_id]
            if not current_r or current_r[0]['status'] != 'Pending':
                break
                
            try:
                winsound.Beep(1000, 1000)
            except Exception as e:
                pass
            time.sleep(1)

if __name__ == "__main__":
    _lock = get_lock()
    scheduler = ReminderScheduler()
    scheduler.run_forever()
