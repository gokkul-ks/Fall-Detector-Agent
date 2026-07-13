import os
import sys
import queue

# Append backend directory to PYTHONPATH dynamically to resolve imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# pyrefly: ignore [missing-import]
import cv2
import time
import base64
import asyncio
import threading
from typing import Optional
from datetime import datetime, timedelta
# pyrefly: ignore [missing-import]
from fastapi import FastAPI, Depends, HTTPException, status, WebSocket, WebSocketDisconnect, Query
# pyrefly: ignore [missing-import]
from fastapi.middleware.cors import CORSMiddleware
# pyrefly: ignore [missing-import]
from fastapi.staticfiles import StaticFiles
# pyrefly: ignore [missing-import]
from fastapi.responses import StreamingResponse, FileResponse
# pyrefly: ignore [missing-import]
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
# pyrefly: ignore [missing-import]
from pydantic import BaseModel

from utils.logger import get_logger
from utils.settings import config
from database.database import (
    get_user_by_username, create_user, pwd_context, 
    get_settings, update_settings, get_incidents, 
    update_incident, get_setting_value, get_incident
)
from camera.camera import camera_stream
from models.tracker import CentroidTracker
from models.detect import YOLODetector
from alerts.alert import alert_dispatcher
from dashboard.dashboard import manager, calculate_dashboard_stats

logger = get_logger("main")

app = FastAPI(title="AI Fall Detection & Emergency Response System")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to react server port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure static folder exists and mount it
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
static_dir = os.path.join(BASE_DIR, "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# --- Security & JWT Auth ---
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    username: str

class UserRegister(BaseModel):
    username: str
    password: str
    role: str # admin, caretaker, guest
    full_name: str

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=config.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, config.SECRET_KEY, algorithm=config.ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, config.SECRET_KEY, algorithms=[config.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
        
    user = get_user_by_username(username)
    if user is None:
        raise credentials_exception
    return dict(user)

# --- Background YOLO Inference Control ---
system_active = False
inference_thread = None
inference_fps = 0.0
detector_model = None
active_user = None

stream_queue = queue.Queue(maxsize=3)
main_loop = None

async def broadcast_queue_worker():
    loop = asyncio.get_running_loop()
    while True:
        try:
            # Safely fetch payload from thread queue without blocking event loop
            payload = await loop.run_in_executor(None, stream_queue.get)
            await manager.broadcast_stream(payload)
            stream_queue.task_done()
        except Exception as e:
            logger.error(f"Error in broadcast queue worker: {e}")
            await asyncio.sleep(0.01)

@app.on_event("startup")
async def startup_event():
    global main_loop
    main_loop = asyncio.get_running_loop()
    asyncio.create_task(broadcast_queue_worker())

def run_inference_loop():
    """
    Background worker thread running the YOLO inference pipeline.
    Streams output frames and stats to WebSocket managers.
    """
    global system_active, inference_fps, detector_model, active_user
    logger.info("YOLO Inference worker thread activated.")
    
    tracker = CentroidTracker()
    if detector_model is None:
        detector_model = YOLODetector()
        
    prev_time = time.time()
    
    # Run loop
    while system_active:
        success, frame = camera_stream.get_frame()
        if not success or frame is None:
            time.sleep(0.01)
            continue
            
        # Perform detection & tracking
        conf_thresh = float(get_setting_value("confidence_threshold", username=active_user, default="0.50"))
        
        annotated_frame, detections, fall_events = detector_model.detect_and_analyze(
            frame, tracker, conf_threshold=conf_thresh, username=active_user
        )
        
        # Calculate inference FPS
        curr_time = time.time()
        time_diff = curr_time - prev_time
        prev_time = curr_time
        inference_fps = 1.0 / time_diff if time_diff > 0 else 25.0
        
        # Trigger alert dispatcher if fall confirmed
        for event in fall_events:
            logger.warning(f"Confirmed fall event: {event}")
            # Spawn in alert dispatcher (will auto-throttle on cooldown)
            alert_dispatcher.process_fall_detection(frame, event["confidence"], active_user=active_user)

        # Broadcast frame stream to WebSocket clients
        if len(manager.stream_connections) > 0 and main_loop is not None:
            # Resize frame for efficient socket bandwidth transfer
            resized = cv2.resize(annotated_frame, (640, 480))
            _, buffer = cv2.imencode('.jpg', resized, [cv2.IMWRITE_JPEG_QUALITY, 80])
            frame_base64 = base64.b64encode(buffer).decode('utf-8')
            
            # Formulate payload
            payload = {
                "frame": frame_base64,
                "fps": round(inference_fps, 1),
                "detections": detections,
                "fall_alert": len(fall_events) > 0,
                "status": "Fall Detected" if any(t["state"] == "fallen" for t in tracker.metrics.values()) 
                          else "Warning" if any(t["state"] == "alert_pending" for t in tracker.metrics.values())
                          else "Safe"
            }
            
            # Push payload to queue thread-safely
            try:
                stream_queue.put_nowait(payload)
            except queue.Full:
                try:
                    stream_queue.get_nowait()
                    stream_queue.put_nowait(payload)
                except Exception:
                    pass
            
        # Sleep slightly to prevent CPU locking
        time.sleep(0.005)

    logger.info("YOLO Inference worker thread terminated.")

# --- API Endpoints ---

@app.post("/auth/register", status_code=201)
def register(user: UserRegister):
    user_id = create_user(
        username=user.username,
        password_raw=user.password,
        role=user.role,
        full_name=user.full_name
    )
    if user_id is None:
        raise HTTPException(status_code=400, detail="Username already exists")
    return {"message": "User registered successfully", "id": user_id}

@app.post("/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = get_user_by_username(form_data.username)
    if not user or not pwd_context.verify(form_data.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(data={"sub": user["username"]})
    return {
        "access_token": access_token, 
        "token_type": "bearer",
        "role": user["role"],
        "username": user["username"]
    }

@app.post("/detection/start")
def start_detection(current_user: dict = Depends(get_current_user)):
    global system_active, inference_thread, active_user
    if system_active:
        return {"status": "running", "message": "Inference already active"}
        
    system_active = True
    active_user = current_user["username"]
    camera_source = get_setting_value("camera_source", username=active_user, default="0")
    
    # Start Camera Stream
    camera_stream.start(camera_source, username=active_user)
    
    # Start Inference Thread
    inference_thread = threading.Thread(target=run_inference_loop, name="InferenceWorkerThread", daemon=True)
    inference_thread.start()
    
    logger.info(f"Detection system started by user '{active_user}'.")
    return {"status": "started", "message": "Detection system activated"}

@app.post("/detection/stop")
def stop_detection(current_user: dict = Depends(get_current_user)):
    global system_active, inference_thread, active_user
    if not system_active:
        return {"status": "stopped", "message": "Inference already inactive"}
        
    system_active = False
    active_user = None
    if inference_thread:
        inference_thread.join(timeout=3.0)
        inference_thread = None
        
    camera_stream.stop()
    
    logger.info("Detection system stopped by user.")
    return {"status": "stopped", "message": "Detection system deactivated"}

@app.get("/detection/status")
def get_detection_status():
    global system_active
    return {
        "active": system_active,
        "camera_connected": camera_stream.is_connected,
        "camera_source": camera_stream.source,
        "fps": round(inference_fps, 1) if system_active else 0.0
    }

@app.get("/dashboard")
def get_dashboard_data(current_user: dict = Depends(get_current_user)):
    global system_active
    stats = calculate_dashboard_stats(
        camera_connected=camera_stream.is_connected,
        current_fps=inference_fps if system_active else 0.0,
        username=current_user["username"]
    )
    return stats

@app.get("/incidents")
def get_incident_history(current_user: dict = Depends(get_current_user)):
    return get_incidents(username=current_user["username"])

@app.put("/incidents/{incident_id}")
def update_incident_record(
    incident_id: int, 
    payload: dict,
    current_user: dict = Depends(get_current_user)
):
    resolved = payload.get("resolved", False)
    false_alarm = payload.get("false_alarm", False)
    remarks = payload.get("remarks", "")
    
    success = update_incident(incident_id, resolved, false_alarm, remarks)
    if not success:
        raise HTTPException(status_code=404, detail="Incident not found")
    return {"message": "Incident updated successfully"}

@app.delete("/incidents")
def clear_all_incidents(current_user: dict = Depends(get_current_user)):
    """
    Clears incident logs for the logged-in user from the database,
    deletes their screenshot/video files, and clears their mock alerts log.
    """
    username = current_user["username"]
    
    # 1. Fetch user's incidents to get file paths before clearing
    user_incidents = get_incidents(username=username)
    
    # 2. Clear database for user
    from database.database import clear_incidents_db
    clear_incidents_db(username=username)
    
    # 3. Delete static files belonging to this user
    deleted_files_count = 0
    for inc in user_incidents:
        for path_key in ["screenshot_path", "video_path"]:
            path_val = inc.get(path_key)
            if path_val:
                rel_path = path_val.lstrip("/")
                abs_path = os.path.join(BASE_DIR, rel_path)
                try:
                    if os.path.exists(abs_path) and os.path.isfile(abs_path):
                        os.unlink(abs_path)
                        deleted_files_count += 1
                except Exception as e:
                    logger.error(f"Failed to delete user file {abs_path}: {e}")
                    
    # 4. Clear user-specific mock alerts log file
    log_filename = f"mock_alerts_{username}.log" if username else "mock_alerts.log"
    mock_log_path = os.path.join(static_dir, log_filename)
    if os.path.exists(mock_log_path):
        try:
            with open(mock_log_path, "w", encoding="utf-8") as f:
                f.write("") # truncate
            logger.info(f"Mock alerts log truncated for user '{username}'.")
        except Exception as e:
            logger.error(f"Failed to truncate mock alerts log for user '{username}': {e}")
            
    logger.info(f"All fall history cleared for user '{username}'. Deleted {deleted_files_count} media files.")
    return {"message": "Incident history and media files cleared successfully."}

@app.get("/alerts")
def get_alert_history(current_user: dict = Depends(get_current_user)):
    """
    Exposes simulated/mock alerts log file.
    If no alerts exist, returns an empty list.
    """
    username = current_user["username"]
    log_filename = f"mock_alerts_{username}.log" if username else "mock_alerts.log"
    log_path = os.path.join(BASE_DIR, "static", log_filename)
    if not os.path.exists(log_path):
        return {"logs": f"No alerts dispatched yet for user '{username}'."}
        
    try:
        with open(log_path, "r", encoding="utf-8") as f:
            content = f.read()
        return {"logs": content}
    except Exception as e:
        logger.error(f"Failed to read mock logs for user '{username}': {e}")
        return {"logs": "Error reading notification logs."}

@app.get("/settings")
def get_system_settings(current_user: dict = Depends(get_current_user)):
    return get_settings(username=current_user["username"])

@app.post("/settings")
def save_system_settings(settings_dict: dict, current_user: dict = Depends(get_current_user)):
    # Check if camera source changed. If so, apply dynamically
    old_source = get_setting_value("camera_source", username=current_user["username"], default="0")
    new_source = settings_dict.get("camera_source")
    
    update_settings(settings_dict, username=current_user["username"])
    
    if new_source is not None and str(new_source) != str(old_source):
        logger.info("Camera source settings changed. Reinitializing camera stream...")
        if camera_stream.running:
            camera_stream.update_source(new_source)
            
    # Check if custom model needs reloading (if user flags it)
    if settings_dict.get("reload_model") and detector_model:
        detector_model.reload_model()
        
    return {"message": "Settings updated successfully"}

@app.get("/reports/csv")
def download_csv_report(current_user: dict = Depends(get_current_user)):
    from reports.reports import generate_csv_report
    csv_data = generate_csv_report(username=current_user["username"])
    return StreamingResponse(
        iter([csv_data]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=incident_report_{datetime.now().strftime('%Y%m%d')}.csv"}
    )

@app.get("/reports/pdf")
def download_pdf_report(current_user: dict = Depends(get_current_user)):
    from reports.reports import generate_pdf_report
    pdf_filename = f"incident_report_{datetime.now().strftime('%Y%m%d')}.pdf"
    pdf_path = os.path.join(static_dir, pdf_filename)
    
    success = generate_pdf_report(pdf_path, username=current_user["username"])
    if not success:
        raise HTTPException(status_code=500, detail="Failed to build PDF report file")
        
    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=pdf_filename
    )

# --- WebSockets Server ---

@app.websocket("/detection/ws")
async def websocket_stream(websocket: WebSocket):
    await manager.connect_stream(websocket)
    try:
        while True:
            # Wait for any text or keepalive from React client
            data = await websocket.receive_text()
            # Echo back keepalive
            await websocket.send_json({"keepalive": True})
    except WebSocketDisconnect:
        manager.disconnect_stream(websocket)
    except Exception as e:
        logger.error(f"Error in stream websocket: {e}")
        manager.disconnect_stream(websocket)

@app.websocket("/dashboard/ws")
async def websocket_dashboard(websocket: WebSocket, username: Optional[str] = Query(None)):
    await manager.connect_dashboard(websocket)
    global system_active
    try:
        while True:
            # Compute stats and push every second
            stats = calculate_dashboard_stats(
                camera_connected=camera_stream.is_connected,
                current_fps=inference_fps if system_active else 0.0,
                username=username
            )
            await websocket.send_json(stats)
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        manager.disconnect_dashboard(websocket)
    except Exception as e:
        logger.error(f"Error in stats websocket: {e}")
        manager.disconnect_dashboard(websocket)

@app.on_event("shutdown")
def shutdown_event():
    logger.info("FastAPI Server shutting down. Releasing streams...")
    global system_active
    system_active = False
    camera_stream.stop()
