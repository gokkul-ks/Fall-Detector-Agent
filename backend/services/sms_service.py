import os
from utils.logger import get_logger
from utils.settings import config
from database.database import get_setting_value

logger = get_logger("sms_service")

# Try to import Twilio SDK (handled dynamically so mock works even without package installation)
try:
    # pyrefly: ignore [missing-import]
    from twilio.rest import Client as TwilioClient
except ImportError:
    TwilioClient = None

def get_twilio_client():
    if TwilioClient is None:
        return None
        
    sid = config.TWILIO_ACCOUNT_SID
    token = config.TWILIO_AUTH_TOKEN
    
    if not sid or not token or "ACXXXXXX" in sid:
        return None
        
    try:
        return TwilioClient(sid, token)
    except Exception as e:
        logger.error(f"Error creating Twilio client: {e}")
        return None

def send_sms_alert(body_text: str, recipient_phone: str = None, username: str = None) -> bool:
    """
    Sends an SMS alert using Twilio.
    If MOCK_SERVICES=True, logs the alert locally.
    """
    if recipient_phone is None:
        recipient_phone = get_setting_value("emergency_phone", username or "")
        
    if not recipient_phone:
        logger.warning("No recipient phone number configured. SMS dispatch aborted.")
        return False

    if config.MOCK_SERVICES:
        logger.info("[MOCK SMS ALERT] dispatching...")
        _write_mock_alert("SMS", recipient_phone, body_text, username=username)
        return True

    client = get_twilio_client()
    if client is None:
        logger.error("Twilio client is not initialized. Please verify TWILIO credentials. Falling back to mock logging.")
        _write_mock_alert("SMS (Fallback Mock)", recipient_phone, body_text, username=username)
        return True

    try:
        from_number = config.TWILIO_PHONE_NUMBER
        message = client.messages.create(
            body=body_text,
            from_=from_number,
            to=recipient_phone
        )
        logger.info(f"SMS alert successfully sent via Twilio. SID: {message.sid}")
        return True
    except Exception as e:
        logger.error(f"Failed to send SMS via Twilio: {e}. Falling back to mock logging.")
        _write_mock_alert("SMS (Error Fallback Mock)", recipient_phone, body_text, username=username)
        return True

def send_whatsapp_alert(body_text: str, recipient_whatsapp: str = None, username: str = None) -> bool:
    """
    Sends a WhatsApp alert using Twilio WhatsApp API.
    If MOCK_SERVICES=True, logs the alert locally.
    """
    if recipient_whatsapp is None:
        recipient_whatsapp = get_setting_value("emergency_whatsapp", username or "")
        
    if not recipient_whatsapp:
        logger.warning("No recipient WhatsApp number configured. WhatsApp dispatch aborted.")
        return False

    # Standardize recipient format for Twilio whatsapp link (must start with whatsapp:)
    to_whatsapp = recipient_whatsapp
    if not to_whatsapp.startswith("whatsapp:"):
        to_whatsapp = f"whatsapp:{to_whatsapp}"

    if config.MOCK_SERVICES:
        logger.info("[MOCK WHATSAPP ALERT] dispatching...")
        _write_mock_alert("WhatsApp", to_whatsapp, body_text, username=username)
        return True

    client = get_twilio_client()
    if client is None:
        logger.error("Twilio client is not initialized. Please verify TWILIO credentials. Falling back to mock logging.")
        _write_mock_alert("WhatsApp (Fallback Mock)", to_whatsapp, body_text, username=username)
        return True

    try:
        from_whatsapp = config.TWILIO_WHATSAPP_NUMBER
        if not from_whatsapp.startswith("whatsapp:"):
            from_whatsapp = f"whatsapp:{from_whatsapp}"
            
        message = client.messages.create(
            body=body_text,
            from_=from_whatsapp,
            to=to_whatsapp
        )
        logger.info(f"WhatsApp alert successfully sent via Twilio. SID: {message.sid}")
        return True
    except Exception as e:
        logger.error(f"Failed to send WhatsApp via Twilio: {e}. Falling back to mock logging.")
        _write_mock_alert("WhatsApp (Error Fallback Mock)", to_whatsapp, body_text, username=username)
        return True

def _write_mock_alert(alert_type: str, recipient: str, body: str, username: str = None):
    """
    Saves a text copy of the simulated alert into the static directory for dashboard viewing.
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
    log_entry += f"[{timestamp}] MOCK {alert_type} ALERT SENT TO {recipient}\n"
    log_entry += f"----------------------------------------\n"
    log_entry += f"{body}\n"
    log_entry += f"========================================\n\n"
    
    try:
        with open(mock_log, "a", encoding="utf-8") as f:
            f.write(log_entry)
        logger.info(f"Simulated {alert_type} alert logged inside: {mock_log}")
    except Exception as e:
        logger.error(f"Failed to write mock alert file log: {e}")
