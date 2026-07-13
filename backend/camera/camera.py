import os
import sys

# Append backend directory to PYTHONPATH dynamically to resolve imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# pyrefly: ignore [missing-import]
import cv2
import time
import threading
from collections import deque
from utils.logger import get_logger
from database.database import get_setting_value

logger = get_logger("camera")

class CameraStream:
    def __init__(self):
        self.source = None
        self.username = None
        self.cap = None
        self.running = False
        self.thread = None
        self.lock = threading.Lock()
        self.latest_frame = None
        self.is_connected = False
        self.fps = 25.0
        
        # Rolling buffer for video recordings (holds approx. 5 seconds of historical frames)
        # 5 seconds * 25 FPS = 125 frames
        self.history_buffer = deque(maxlen=125)
        
    def start(self, source=None, username=None):
        """
        Start the background frame capture thread.
        source: can be an integer (webcam index), RTSP url, or file path.
        If None, it retrieves from database settings.
        """
        with self.lock:
            if self.running:
                logger.info("Camera stream already running.")
                return True
                
            if source is None:
                source = get_setting_value("camera_source", "0")
                
            self.source = source
            self.username = username
            self.running = True
            self.thread = threading.Thread(target=self._capture_loop, name="CameraCaptureThread", daemon=True)
            self.thread.start()
            logger.info(f"Camera stream capture thread started. Source: {source} | User: {username}")
            return True

    def stop(self):
        """
        Stop the capture loop and release camera resources.
        """
        logger.info("Stopping camera stream capture thread...")
        self.running = False
        if self.thread:
            self.thread.join(timeout=3.0)
            self.thread = None
            
        with self.lock:
            if self.cap:
                self.cap.release()
                self.cap = None
            self.latest_frame = None
            self.is_connected = False
            self.history_buffer.clear()
        logger.info("Camera stream stopped.")

    def update_source(self, new_source):
        """
        Dynamically restart the stream with a new source.
        """
        logger.info(f"Updating camera source to: {new_source}")
        self.stop()
        self.start(new_source)

    def get_frame(self):
        """
        Thread-safe getter for the latest frame.
        Returns (success, frame).
        """
        with self.lock:
            if self.latest_frame is None:
                return False, None
            return True, self.latest_frame.copy()

    def get_history_frames(self):
        """
        Returns a snapshot copy of the frames currently in the history buffer.
        """
        with self.lock:
            return list(self.history_buffer)

    def _capture_loop(self):
        """
        Continuous frame reading loop running in a daemon thread.
        """
        # Parse source (webcam index vs RTSP/video path)
        parsed_source = self.source
        try:
            if str(self.source).isdigit():
                parsed_source = int(self.source)
        except ValueError:
            pass

        # Attempt connection
        retry_delay = 2.0
        while self.running:
            with self.lock:
                self.latest_frame = None  # Clear any stale frames before connecting/reconnecting
            try:
                # DirectShow (CAP_DSHOW) on Windows is much faster and stable for webcams
                if isinstance(parsed_source, int):
                    cap = cv2.VideoCapture(parsed_source, cv2.CAP_DSHOW)
                    if not cap.isOpened():
                        cap = cv2.VideoCapture(parsed_source)
                else:
                    cap = cv2.VideoCapture(parsed_source)

                if not cap.isOpened():
                    raise Exception("Failed to open video capture source.")
                
                # Optimize buffer size for real-time capture (no frames backlog/latency)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

                # Retrieve FPS from source if possible
                source_fps = cap.get(cv2.CAP_PROP_FPS)
                if source_fps and source_fps > 0:
                    self.fps = source_fps
                else:
                    self.fps = 25.0
                
                logger.info(f"Successfully connected to camera source. Native FPS: {self.fps}")
                
                with self.lock:
                    self.cap = cap
                    self.is_connected = True
                
                frame_delay = 1.0 / self.fps
                frame_count = 0
                mirror_mode_active = False
                
                while self.running:
                    start_time = time.time()
                    ret, frame = cap.read()
                    
                    if not ret:
                        # For video file playback, auto-rewind to loop continuously
                        if isinstance(parsed_source, str) and parsed_source.endswith(('.mp4', '.avi', '.mkv', '.mov')):
                            logger.debug("Looping video file...")
                            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                            continue
                        else:
                            logger.warning("Failed to read frame from camera. Reconnecting...")
                            with self.lock:
                                self.latest_frame = None  # Clear stale frame immediately on failure
                            break
                    
                    # Query mirror_mode setting every 25 frames
                    if frame_count % 25 == 0:
                        try:
                            mirror = get_setting_value("mirror_mode", username=self.username, default="false")
                            mirror_mode_active = str(mirror).lower() == "true"
                        except Exception as e:
                            logger.error(f"Error reading mirror_mode: {e}")
                            
                    frame_count += 1
                    
                    if mirror_mode_active:
                        frame = cv2.flip(frame, 1)
                    
                    # Store frame and append to history deque
                    with self.lock:
                        self.latest_frame = frame
                        self.history_buffer.append(frame.copy())
                    
                    # Calculate sleep time to respect FPS
                    elapsed = time.time() - start_time
                    sleep_time = max(0.001, frame_delay - elapsed)
                    time.sleep(sleep_time)
                
                # Release inside retry loop
                cap.release()
                with self.lock:
                    self.is_connected = False
                    self.latest_frame = None
                    
            except Exception as e:
                logger.error(f"Error in camera loop: {e}. Retrying in {retry_delay}s...")
                with self.lock:
                    self.is_connected = False
                    self.latest_frame = None
                time.sleep(retry_delay)
                
        # Final cleanup
        with self.lock:
            if self.cap:
                self.cap.release()
                self.cap = None
            self.is_connected = False

# Global camera stream instance
camera_stream = CameraStream()
