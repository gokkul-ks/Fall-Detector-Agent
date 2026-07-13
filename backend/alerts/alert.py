import os
import sys

# Append backend directory to PYTHONPATH dynamically to resolve imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# pyrefly: ignore [missing-import]
import cv2
import time
import subprocess
import threading
from datetime import datetime
from utils.logger import get_logger
from utils.settings import config
from camera.camera import camera_stream
from database.database import add_incident, get_setting_value
from services.sms_service import send_sms_alert, send_whatsapp_alert
from services.email_service import send_email_alert
from utils.video_recorder import record_incident_clip

logger = get_logger("alert")

# Import winsound on Windows for audio alarms
try:
    import winsound
except ImportError:
    winsound = None

class AlertDispatcher:
    def __init__(self):
        self.lock = threading.Lock()
        self.last_alert_time = 0
        # Cooldown timer to prevent multiple alerts for the same person in close proximity
        self.cooldown_period = 30.0 # Seconds

    def process_fall_detection(self, frame, confidence, location="Main Living Area", active_user=None):
        """
        Main entrypoint called when a fall event is confirmed.
        Orchestrates DB insertion, video recording, email/SMS dispatching,
        and audio alarms inside non-blocking threads.
        """
        now = time.time()
        with self.lock:
            # Check cooldown
            if now - self.last_alert_time < self.cooldown_period:
                logger.info("Fall detected, but alert suppressed due to active cooldown window.")
                return None
            self.last_alert_time = now

        logger.warning("FALL CONFIRMED! Initializing Emergency Response Routine...")
        
        # 1. Capture Screenshot
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        screenshots_dir = os.path.join(base_dir, "static", "screenshots")
        if not os.path.exists(screenshots_dir):
            os.makedirs(screenshots_dir)
            
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        screenshot_filename = f"incident_{timestamp_str}.jpg"
        screenshot_path = os.path.join(screenshots_dir, screenshot_filename)
        
        try:
            cv2.imwrite(screenshot_path, frame)
            logger.info(f"Fall screenshot saved to {screenshot_path}")
        except Exception as e:
            logger.error(f"Failed to save screenshot: {e}")
            screenshot_path = None

        # 2. Add Incident to Database
        timestamp_iso = datetime.now().isoformat()
        
        # Save relative paths so frontend can easily serve them
        db_screenshot_path = f"/static/screenshots/{screenshot_filename}" if screenshot_path else None
        
        # We will record video clip next
        video_dir = os.path.join(base_dir, "static", "recordings")
        
        # Insert incident row to get ID
        incident_id = add_incident(
            timestamp=timestamp_iso,
            screenshot_path=db_screenshot_path,
            video_path=None,  # Will update once recorder finishes
            confidence=confidence,
            location=location,
            alert_sent=True,
            username=active_user
        )
        
        # 3. Start Asynchronous 15-second Video Recording
        video_path, video_filename = record_incident_clip(incident_id, camera_stream, video_dir)
        
        # Update database with the video path
        db_video_path = f"/static/recordings/{video_filename}"
        self._update_incident_video_path(incident_id, db_video_path)
 
        # 4. Formulate Emergency message
        date_str = datetime.now().strftime("%Y-%m-%d")
        time_str = datetime.now().strftime("%I:%M:%S %p")
        
        alert_message = (
            f"🚨 EMERGENCY ALERT 🚨\n"
            f"Possible human fall detected!\n\n"
            f"Date: {date_str}\n"
            f"Time: {time_str}\n"
            f"Location: {location}\n"
            f"Confidence: {confidence * 100:.1f}%\n"
            f"Incident Ref ID: #INC-{incident_id}\n\n"
            f"Please check on the patient immediately!"
        )
 
        # 5. Dispatch Notifications in a background thread
        dispatch_thread = threading.Thread(
            target=self._async_notification_dispatch,
            args=(alert_message, recipient_emails(active_user), recipient_phones(active_user), recipient_whatsapps(active_user), screenshot_path, active_user),
            name=f"Dispatch-INC-{incident_id}",
            daemon=True
        )
        dispatch_thread.start()
 
        # 6. Play Local Sound Alarm and OS Desktop notification
        self._trigger_local_hardware_alerts(location, active_user=active_user)
 
        return incident_id
 
    def _update_incident_video_path(self, incident_id, db_video_path):
        """Update incident record with the video path once initialized."""
        from database.database import get_db_connection
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE incidents SET video_path = ? WHERE id = ?", (db_video_path, incident_id))
            conn.commit()
            conn.close()
            logger.info(f"Incident {incident_id} DB record updated with video path: {db_video_path}")
        except Exception as e:
            logger.error(f"Failed to update incident {incident_id} with video path: {e}")
 
    def _async_notification_dispatch(self, message, emails, phones, whatsapps, screenshot_path, username=None):
        """Dispatches email, SMS, and WhatsApp alerts in parallel."""
        logger.info("Executing alert dispatch pipeline in background thread...")
        
        # Send Email (with screenshot attachment)
        email_subject = "⚠️ EMERGENCY: Fall Detected"
        for email in emails:
            send_email_alert(email_subject, message, recipient_email=email, screenshot_path=screenshot_path, username=username)
            
        # Send Twilio SMS
        for phone in phones:
            send_sms_alert(message, recipient_phone=phone, username=username)
            
        # Send Twilio WhatsApp
        for whatsapp in whatsapps:
            send_whatsapp_alert(message, recipient_whatsapp=whatsapp, username=username)

    def _trigger_local_hardware_alerts(self, location, active_user=None):
        """Trigger beeps and OS desktop popup in separate threads."""
        # 1. Beep alarm (non-blocking)
        def beep_loop():
            alarm_volume = int(get_setting_value("alarm_volume", username=active_user, default="80"))
            if alarm_volume <= 0:
                logger.info("Alarm volume is set to 0. Sound alert skipped.")
                return
                
            if winsound:
                logger.info("Playing local audio warning beep pattern...")
                for _ in range(5): # Play 5 rapid warning beep pairs
                    winsound.Beep(2000, 250)  # Frequency (Hz), Duration (ms)
                    winsound.Beep(1500, 250)
                    time.sleep(0.1)
            else:
                logger.info("[MOCK AUDIO ALARM] Beep sequence executed.")

        threading.Thread(target=beep_loop, daemon=True).start()

        # 2. Desktop Toast Notification (non-blocking PowerShell helper)
        def show_toast():
            try:
                ps_script = (
                    f"[void][System.Reflection.Assembly]::LoadWithPartialName('System.Windows.Forms'); "
                    f"$objNotification = New-Object System.Windows.Forms.NotifyIcon; "
                    f"$objNotification.Icon = [System.Drawing.SystemIcons]::Shield; "
                    f"$objNotification.BalloonTipIcon = 'Error'; "
                    f"$objNotification.BalloonTipTitle = '🚨 EMERGENCY ALERT - FALL DETECTED'; "
                    f"$objNotification.BalloonTipText = 'A possible fall was detected at {location}. Please check immediately.'; "
                    f"$objNotification.Visible = $True; "
                    f"$objNotification.ShowBalloonTip(10000)"
                )
                subprocess.Popen(["powershell", "-Command", ps_script], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                logger.info("Windows desktop toast notification successfully triggered.")
            except Exception as e:
                logger.error(f"Failed to display OS notification: {e}")

        threading.Thread(target=show_toast, daemon=True).start()

# Dynamic getters for emergency contacts
def recipient_emails(username=None):
    email = get_setting_value("emergency_email", username=username, default="")
    return [email] if email else []

def recipient_phones(username=None):
    phone = get_setting_value("emergency_phone", username=username, default="")
    return [phone] if phone else []

def recipient_whatsapps(username=None):
    whatsapp = get_setting_value("emergency_whatsapp", username=username, default="")
    return [whatsapp] if whatsapp else []

# Global alert dispatcher
alert_dispatcher = AlertDispatcher()
