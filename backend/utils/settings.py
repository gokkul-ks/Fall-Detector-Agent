import os
# pyrefly: ignore [missing-import]
from dotenv import load_dotenv

# Load .env file
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

class SystemConfig:
    # Read-only configuration from environment variables
    SECRET_KEY = os.getenv("SECRET_KEY", "default-secret-key-change-it-in-env")
    ALGORITHM = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480"))
    
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./database/fall_detection.db")
    
    # SMTP
    SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM = os.getenv("SMTP_FROM", "")
    
    # Twilio
    TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
    TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
    TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER", "")
    TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER", "")
    
    # Mock services toggle
    MOCK_SERVICES = os.getenv("MOCK_SERVICES", "True").lower() == "true"

# Define default dynamic settings
DEFAULT_SETTINGS = {
    "confidence_threshold": "0.50",
    "alarm_volume": "80",          # Percentage (0-100)
    "alert_delay": "4",            # Seconds (3-5s verification timer)
    "emergency_email": "family.caretaker@example.com",
    "emergency_phone": "+1234567890",
    "emergency_whatsapp": "+1234567890",
    "camera_source": "0",          # Laptop webcam, USB index, RTSP url or Video path
    "theme_mode": "light",         # 'light' or 'dark'
    "inactivity_threshold": "10.0", # Seconds of no movement before triggering alerts
    "detection_mode": "motion",    # 'motion' (fast) or 'yolo' (AI)
    "mirror_mode": "false"         # 'true' (mirrored) or 'false' (real view)
}

config = SystemConfig()
