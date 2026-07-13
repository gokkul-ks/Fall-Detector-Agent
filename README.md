# AI-Based Intelligent Fall Detection and Emergency Response System

CareGuard AI is a production-ready, multi-threaded computer vision application designed to monitor indoor environments, detect human falls in real-time, verify alerts via a countdown timer, and dispatch multi-channel notifications (SMS, WhatsApp, email, local sound, and desktop alerts) to caretakers. 

Developed with a FastAPI backend and a React.js dashboard, this project is optimized to prevent the critical "long lie" (prolonged time spent on the floor after a fall) using intelligent verification.

---

## 🛠️ Tech Stack

### Frontend
- **React.js** (v19) - SPA structure
- **Tailwind CSS** (v3) - Responsive layout styling
- **Framer Motion** - Micro-animations & layouts
- **Recharts** - Dynamic statistics visualization
- **Axios** - HTTP client communication
- **Lucide React** - Clean hospital iconography

### Backend
- **FastAPI** (Python) - High performance ASGI API server
- **OpenCV** - Multi-threaded camera acquisition & processing
- **Ultralytics YOLO** - Model inference (pre-configured for custom YOLOv11s `best.pt` weights)
- **WebSockets** - Real-time base64 frame stream and statistic telemetry
- **SQLite3** - Database engine storing incidents, settings, and users
- **Twilio SDK** - Mobile SMS and WhatsApp dispatchers
- **SMTP** - Email notifications with screenshot attachments
- **ReportLab** - Dynamic PDF summary report generator

---

## 📂 Project Directory Structure

```
fall_detector/
├── frontend/                   # React Single Page Application
│   ├── public/                 # Static public files & HTML
│   ├── src/
│   │   ├── components/         # Shared dashboard subcomponents
│   │   ├── pages/              # Login, Dashboard, Analytics, Incidents, Reports, Settings, Contacts, About
│   │   ├── App.js              # Router, contexts, and global WS alert listener
│   │   ├── index.js            # Frontend entry point
│   │   └── index.css           # Tailwind CSS directives & theme config
│   ├── package.json
│   └── tailwind.config.js
├── backend/                    # FastAPI Backend Application
│   ├── .venv/                  # Isolated Python environment
│   ├── camera/
│   │   └── camera.py           # Multi-threaded frame reader (webcam, RTSP, video files)
│   ├── models/
│   │   ├── detect.py           # YOLO detector, fall aspect ratio/speed logic, skeleton renderer
│   │   └── tracker.py          # Centroid tracking & object state manager
│   ├── weights/
│   │   └── best.pt             # YOLOv11s weights (loads fallback yolo11s.pt if missing)
│   ├── database/
│   │   └── database.py         # SQLite connection & CRUD models
│   ├── services/
│   │   ├── email_service.py    # SMTP email sender (SSL/TLS support)
│   │   └── sms_service.py      # Twilio SMS & WhatsApp notifications dispatcher
│   ├── alerts/
│   │   └── alert.py            # Emergency dispatcher, local alarm beeps & OS notification popups
│   ├── dashboard/
│   │   └── dashboard.py        # Dashboard stats calc & active WebSocket hub
│   ├── reports/
│   │   └── reports.py          # PDF and CSV report builders
│   ├── utils/
│   │   ├── logger.py           # System logger (daily rotating file handler)
│   │   ├── settings.py         # Environmental configurations
│   │   └── video_recorder.py   # Multi-threaded 15s MP4 clip writer (includes pre-fall frames)
│   ├── static/                 # Served storage for media alerts
│   │   ├── screenshots/        # JPG fall frames
│   │   └── recordings/         # 15-second MP4 recordings
│   ├── templates/              # Jinja2 mail layouts
│   ├── .env                    # System secret keys (Twilio, SMTP, DB)
│   ├── requirements.txt
│   └── main.py                 # FastAPI application entrypoint
```

---

## 🏗️ System Architecture & Data Flow

### Sequence Diagram: Fall Detection & Incident Recording

```mermaid
sequenceDiagram
    participant Cam as Camera Thread (camera.py)
    participant Det as Detection Pipeline (detect.py)
    participant Tracker as Centroid Tracker (tracker.py)
    participant DB as Database (database.py)
    participant WS as WebSocket Hub (dashboard.py)
    participant Alert as Alert Dispatcher (alert.py)

    loop Stream Frame Read
        Cam->>Cam: Pull Frame from webcam/file
        Cam->>Cam: Append to rolling history_buffer (deque)
    end

    loop Core Inference Loop
        Det->>Cam: Fetch Latest Frame
        Det->>Det: Run YOLO Inference (best.pt / yolo11s.pt)
        Det->>Tracker: Update Centroids with Bounding Boxes
        
        alt Bounding Box W/H ratio flip (W > H) OR Centroid speed sudden vertical drop
            Det->>Tracker: Transition state: "normal" -> "alert_pending"
            Note over Det, Tracker: Start verification timer (3-5s countdown)
            
            alt Subject stands up before timer expires
                Det->>Tracker: Transition state: "alert_pending" -> "normal"
            else Countdown expires
                Det->>Tracker: Transition state: "alert_pending" -> "fallen"
                Det->>DB: Add Incident details to database
                Det->>Cam: Get pre-fall historical frames from buffer
                Det->>Alert: Trigger Emergency Response Loop (Async Thread)
                
                par Asynchronous Alarm & Record Tasks
                    Alert->>Alert: Capture and save screenshot JPG
                    Alert->>Alert: Spawn video_recorder.py to write 15s MP4 clip
                    Alert->>Alert: Play hardware Beeps (winsound)
                    Alert->>Alert: Send Twilio SMS & WhatsApp messages
                    Alert->>Alert: Send SMTP Email (attached screenshot)
                    Alert->>Alert: Display Windows Toast Notification
                end
                
                Det->>WS: Broadcast confirmed fall update to dashboard
            end
        end
        Det->>WS: Stream frame with box overlay + skeleton (Base64 JPEG)
    end
```

---

## 📝 Database Schema (SQLite)

```
  +------------------+         +------------------+         +------------------+
  |      users       |         |    incidents     |         |     settings     |
  +------------------+         +------------------+         +------------------+
  | id (INT, PK)     |         | id (INT, PK)     |         | key (TEXT, PK)   |
  | username (TEXT)  |         | timestamp (TEXT) |         | value (TEXT)     |
  | pw_hash (TEXT)   |         | screenshot(TEXT) |         +------------------+
  | role (TEXT)      |         | video_path (TEXT)|
  | full_name (TEXT) |         | confidence (REAL)|
  | created_at (TEXT)|         | location (TEXT)  |
  +------------------+         | alert_sent (INT) |
                               | resolved (INT)   |
                               | remarks (TEXT)   |
                               | false_alarm (INT)|
                               +------------------+
```

---

## 🚀 Installation & Deployment Guide

### Prerequisites
- **Python 3.10+** (Tested on Python 3.14.0)
- **Node.js 18+** & **npm**

---

### Step 1: Backend Setup
1. Open PowerShell and navigate to the backend directory:
   ```powershell
   cd backend
   ```
2. Activate the virtual environment:
   ```powershell
   .venv\Scripts\Activate
   ```
3. Install required Python packages:
   ```powershell
   pip install -r requirements.txt
   ```
4. Verify environment configuration inside `.env` file:
   - To test local dispatching without API keys, verify:
     ```env
     MOCK_SERVICES=True
     ```
     This logs all outgoing emails and SMS messages into `backend/static/mock_alerts.log`.
   - To connect production notifications, set `MOCK_SERVICES=False` and fill in SMTP/Twilio keys.
5. (Optional) Dropping Custom Weights:
   - Copy your custom-trained weights file (`best.pt`) into the folder `backend/weights/`. 
   - If missing, the engine automatically downloads a standard YOLO configuration so the app functions instantly out-of-the-box.
6. Launch the FastAPI server:
   ```powershell
   python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
   ```
   The API documentation will be available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

---

### Step 2: Frontend Setup
1. Open a separate terminal and navigate to the frontend directory:
   ```powershell
   cd frontend
   ```
2. Start the React development server:
   ```powershell
   npm start
   ```
3. Open your browser and navigate to [http://localhost:3000](http://localhost:3000) to view the system dashboard.

---

### Step 3: Login Credentials
To simplify testing, use the **Quick Login** buttons on the Login page:
- **Administrator Role:** Username `admin` / Password `admin123` (Full configuration access)
- **Caretaker Role:** Username `caretaker` / Password `caretaker123` (Incident logs & analytics access)
- **Guest Role:** Username `guest` / Password `guest123` (Read-only live video stream observer)

---

## 📡 API Endpoints List

### Authentication
- `POST /auth/register` - Registers new caretaker/admin users.
- `POST /auth/login` - Accepts credentials, returns JWT Bearer token and role permission level.

### System Control & Feeds
- `POST /detection/start` - Starts camera acquisition thread and inference pipeline.
- `POST /detection/stop` - Terminates background YOLO loop and releases camera lock.
- `GET /detection/status` - Checks active states, FPS, source path, and connections.
- `WS /detection/ws` - WebSocket stream pushing base64 JPEGs (overlays, trackers, skeleton) to UI.

### Incident Review & Telemetry
- `GET /dashboard` - Computes total falls, resolved ratios, and system uptime.
- `WS /dashboard/ws` - WebSocket pushing dashboard telemetry counts to client-side.
- `GET /incidents` - Returns all incident records sorted chronologically.
- `PUT /incidents/{id}` - Updates caretaker remarks, resolution flags, and false alarms status.
- `GET /alerts` - Reads and returns compiled mock log records.

### Settings & Reports
- `GET /settings` - Retrieves thresholds, cameras, and contacts.
- `POST /settings` - Save changes (applies camera updates dynamically and allows reloading weights).
- `GET /reports/csv` - Downloads complete incident history spreadsheet.
- `GET /reports/pdf` - Compiles and downloads formal hospital summary reports.

---

## 🔮 Future Scopes Roadmap
1. **Voice Assistant Integration:** Listen for emergency keywords ("Help me up", "I fell down").
2. **GPS Integration:** Tracks coordinates for outdoor mobile cases.
3. **Wearable Sensor Integration:** Combine wrist IMU accelerometer telemetry with vision inference.
4. **Nurse HUD HUD Display:** Centralised ward display overlays with face recognition tags.
