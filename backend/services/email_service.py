import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from utils.logger import get_logger
from utils.settings import config
from database.database import get_setting_value

logger = get_logger("email_service")

def send_email_alert(subject: str, body_text: str, recipient_email: str = None, screenshot_path: str = None, username: str = None) -> bool:
    """
    Sends an Email alert with optional screenshot attachment.
    If MOCK_SERVICES=True, logs the alert locally.
    """
    if recipient_email is None:
        recipient_email = get_setting_value("emergency_email", username or "")
        
    if not recipient_email:
        logger.warning("No recipient email address configured. Email dispatch aborted.")
        return False

    if config.MOCK_SERVICES:
        logger.info("[MOCK EMAIL ALERT] dispatching...")
        _write_mock_email(recipient_email, subject, body_text, screenshot_path, username=username)
        return True

    # Real SMTP send logic
    sender_email = config.SMTP_FROM
    sender_password = config.SMTP_PASSWORD
    smtp_server = config.SMTP_SERVER
    smtp_port = config.SMTP_PORT
    
    if not sender_email or not sender_password or not smtp_server:
        logger.error("SMTP credentials are not configured. Falling back to mock logging.")
        _write_mock_email(recipient_email, f"{subject} (SMTP CONFIG FAIL)", body_text, screenshot_path, username=username)
        return True

    try:
        # Construct email message
        msg = MIMEMultipart()
        msg["From"] = sender_email
        msg["To"] = recipient_email
        msg["Subject"] = subject
        
        # Attach body text
        msg.attach(MIMEText(body_text, "plain"))
        
        # Attach screenshot if available
        if screenshot_path and os.path.exists(screenshot_path):
            try:
                with open(screenshot_path, "rb") as f:
                    img_data = f.read()
                image_mime = MIMEImage(img_data, name=os.path.basename(screenshot_path))
                msg.attach(image_mime)
                logger.debug(f"Attached screenshot to email: {screenshot_path}")
            except Exception as attachment_err:
                logger.error(f"Failed to attach screenshot {screenshot_path}: {attachment_err}")
                
        # Send email using starttls
        logger.info(f"Connecting to SMTP server {smtp_server}:{smtp_port}...")
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, recipient_email, msg.as_string())
        server.quit()
        
        logger.info(f"Email alert successfully sent to {recipient_email}.")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send email via SMTP: {e}. Falling back to mock logging.")
        _write_mock_email(recipient_email, f"{subject} (SMTP SEND ERROR)", body_text, screenshot_path, username=username)
        return True

def _write_mock_email(recipient: str, subject: str, body: str, screenshot_path: str = None, username: str = None):
    """
    Saves a text copy of the simulated email into the static directory for dashboard viewing.
    """
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    log_filename = f"mock_alerts_{username}.log" if username else "mock_alerts.log"
    mock_log = os.path.join(base_dir, "static", log_filename)
    
    # Ensure static directory exists
    static_dir = os.path.dirname(mock_log)
    if not os.path.exists(static_dir):
        os.makedirs(static_dir)
        
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    log_entry = f"========================================\n"
    log_entry += f"[{timestamp}] MOCK EMAIL ALERT SENT TO {recipient}\n"
    log_entry += f"SUBJECT: {subject}\n"
    log_entry += f"ATTACHMENT: {screenshot_path if screenshot_path else 'None'}\n"
    log_entry += f"----------------------------------------\n"
    log_entry += f"{body}\n"
    log_entry += f"========================================\n\n"
    
    try:
        with open(mock_log, "a", encoding="utf-8") as f:
            f.write(log_entry)
        logger.info(f"Simulated email alert logged inside: {mock_log}")
    except Exception as e:
        logger.error(f"Failed to write mock email log: {e}")
