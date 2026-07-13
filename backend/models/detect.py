import os
import sys

# Append backend directory to PYTHONPATH dynamically to resolve imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# pyrefly: ignore [missing-import]
import cv2
import time
import math
# pyrefly: ignore [missing-import]
from ultralytics import YOLO
from utils.logger import get_logger
from database.database import get_setting_value

logger = get_logger("detect")

def compute_iou(box1, box2):
    """Calculates Intersection over Union (IoU) between two bounding boxes [x1, y1, x2, y2]."""
    x1_1, y1_1, x2_1, y2_1 = box1
    x1_2, y1_2, x2_2, y2_2 = box2
    
    # Calculate intersection
    xi1 = max(x1_1, x1_2)
    yi1 = max(y1_1, y1_2)
    xi2 = min(x2_1, x2_2)
    yi2 = min(y2_1, y2_2)
    
    inter_w = max(0, xi2 - xi1)
    inter_h = max(0, yi2 - yi1)
    inter_area = inter_w * inter_h
    
    # Calculate union
    area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
    area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
    union_area = area1 + area2 - inter_area
    
    if union_area == 0:
        return 0.0
    return inter_area / union_area

def get_overlap_ratio(box1, box2):
    """Calculates the ratio of the intersection area to the smaller box's area."""
    x1_1, y1_1, x2_1, y2_1 = box1
    x1_2, y1_2, x2_2, y2_2 = box2
    
    xi1 = max(x1_1, x1_2)
    yi1 = max(y1_1, y1_2)
    xi2 = min(x2_1, x2_2)
    yi2 = min(y2_1, y2_2)
    
    inter_w = max(0, xi2 - xi1)
    inter_h = max(0, yi2 - yi1)
    inter_area = inter_w * inter_h
    
    area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
    area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
    
    min_area = min(area1, area2)
    if min_area == 0:
        return 0.0
    return inter_area / min_area

class YOLODetector:
    def __init__(self):
        self.model = None
        self.classes = {}
        self.custom_model_loaded = False
        self.fgbg = None
        # Do not load model on initialization; lazy-load it only when YOLO mode is used.

    def _load_model(self):
        """
        Attempts to load custom model weights (weights/best.pt).
        If missing, loads/downloads standard yolov8n.pt or yolo11s.pt as fallback.
        """
        if self.model is not None:
            return
            
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        weights_dir = os.path.join(base_dir, "weights")
        custom_weights = os.path.join(weights_dir, "best.pt")
        
        # Ensure weights folder exists
        if not os.path.exists(weights_dir):
            os.makedirs(weights_dir)
            
        try:
            if os.path.exists(custom_weights) and os.path.getsize(custom_weights) > 0:
                logger.info(f"Loading custom YOLO weights from {custom_weights}...")
                self.model = YOLO(custom_weights)
                self.custom_model_loaded = True
                logger.info("Custom fall detection model loaded successfully.")
            else:
                fallback_model = "yolo11s.pt" # Default lightweight yolo11 model
                logger.warning(f"Custom weights not found at {custom_weights}. Falling back to default '{fallback_model}'...")
                self.model = YOLO(fallback_model)
                self.custom_model_loaded = False
                logger.info("Standard YOLO fallback model loaded successfully.")
                
            # Store class dictionary
            self.classes = self.model.names
            logger.info(f"Loaded classes: {self.classes}")
        except Exception as e:
            logger.critical(f"Failed to load YOLO model: {e}")
            self.model = None

    def reload_model(self):
        """Reloads model from scratch (useful if custom weights are dropped later)."""
        logger.info("Reloading YOLO model...")
        self._load_model()

    def detect_and_analyze(self, frame, tracker, conf_threshold=0.5, username=None):
        """
        Runs motion-based or YOLO detection on frame, feeds boxes to tracker, and analyzes for falls.
        Returns:
            annotated_frame: Frame with bounding boxes, labels, and status alerts drawn.
            detections: List of raw detection bounding boxes.
            fall_events: List of confirmed fall incidents in this frame.
        """
        # Read the detection mode setting
        detection_mode = get_setting_value("detection_mode", username=username, default="motion")
        
        # Initialize frame counter on tracker if not present
        if not hasattr(tracker, "frame_counter"):
            tracker.frame_counter = 0
            
        tracker.frame_counter += 1
        skip_frames = 5 # Run detection once every 5 frames
        
        # Determine if we should skip detection:
        # We only skip if there is an active tracked object, so we don't delay lock-on when person first appears.
        should_skip_detection = (tracker.frame_counter % skip_frames != 0) and (len(tracker.objects) > 0)
        
        if should_skip_detection:
            # Predict/move position of the tracked objects
            for obj_id in list(tracker.objects.keys()):
                if obj_id not in tracker.metrics:
                    continue
                metric = tracker.metrics[obj_id]
                dx = metric.get("dx", 0.0)
                dy = metric.get("dy", 0.0)
                
                # Update centroid position
                old_centroid = tracker.objects[obj_id]
                new_centroid = (int(old_centroid[0] + dx), int(old_centroid[1] + dy))
                tracker.objects[obj_id] = new_centroid
                
                # Update bounding box coordinates
                x1, y1, x2, y2 = metric["box"]
                new_box = [int(x1 + dx), int(y1 + dy), int(x2 + dx), int(y2 + dy)]
                metric["box"] = new_box
                
                # Update aspect ratio
                w = new_box[2] - new_box[0]
                h = new_box[3] - new_box[1]
                metric["aspect_ratio"] = float(w) / float(h) if h > 0 else 0
                
                # Append to history
                metric["history"].append(new_centroid)
                metric["box_history"].append(new_box)
                if len(metric["history"]) > 60:
                    metric["history"].pop(0)
                    metric["box_history"].pop(0)
                    
                # Pass on resetting disappeared count since it is handled during detection updates
                pass
                
            tracked_metrics = tracker.metrics
            
            # Populate dummy raw_detections for skipped frame output
            raw_detections = []
            for obj_id, metric in tracked_metrics.items():
                raw_detections.append({
                    "box": metric["box"],
                    "confidence": conf_threshold,
                    "label": "Person",
                    "cls_id": 0
                })
        else:
            candidates = []
            raw_detections = []

            if detection_mode == "yolo":
                # Ensure model is loaded (lazy loading)
                self._load_model()
                
                if self.model is not None:
                    # Run inference
                    results = self.model.predict(frame, conf=conf_threshold, verbose=False)
                    result = results[0]
                    
                    # Parse detections
                    for box in result.boxes:
                        coords = box.xyxy[0].tolist() # [x1, y1, x2, y2]
                        conf = float(box.conf[0])
                        cls_id = int(box.cls[0])
                        label = self.classes.get(cls_id, f"Class {cls_id}")
                        
                        x1, y1, x2, y2 = map(int, coords)
                        
                        # Add raw detection details (we'll filter this list to the selected candidate below)
                        raw_detections.append({
                            "box": [x1, y1, x2, y2],
                            "confidence": conf,
                            "label": label,
                            "cls_id": cls_id
                        })

                        # Handle Custom Model vs Fallback COCO Model
                        is_person = False
                        if self.custom_model_loaded:
                            label_lower = label.lower()
                            if "fall" in label_lower or "lying" in label_lower or "fallen" in label_lower:
                                is_person = True
                            elif "person" in label_lower or "standing" in label_lower or "sitting" in label_lower:
                                is_person = True
                        else:
                            if cls_id == 0:
                                is_person = True

                        if is_person:
                            candidates.append(([x1, y1, x2, y2], conf))
            else:
                # Motion-based detection
                if self.fgbg is None:
                    self.fgbg = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=50, detectShadows=True)
                    
                fgmask = self.fgbg.apply(frame)
                
                # Keep only actual foreground pixels (255), filter out shadows (127) and minor changes
                _, fgmask = cv2.threshold(fgmask, 250, 255, cv2.THRESH_BINARY)
                
                # Clean up mask noise
                kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
                fgmask = cv2.morphologyEx(fgmask, cv2.MORPH_OPEN, kernel)
                fgmask = cv2.morphologyEx(fgmask, cv2.MORPH_CLOSE, kernel)
                
                # Find contours
                contours, _ = cv2.findContours(fgmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                # Sort by area descending
                contours = sorted(contours, key=cv2.contourArea, reverse=True)
                
                max_area = 0
                if contours:
                    max_area = cv2.contourArea(contours[0])
                
                for contour in contours:
                    area = cv2.contourArea(contour)
                    if area < 8000:  # Ignore small background shifts and camera noise
                        continue
                    # Ignore minor background clutter/shifts if there is a main moving object (like a person)
                    if max_area > 0 and area < (0.3 * max_area):
                        continue
                        
                    x, y, w, h = cv2.boundingRect(contour)
                    # Ignore extremely thin or small boxes which are likely noise/wires/glitches
                    if w < 50 or h < 50:
                        continue
                        
                    x1, y1, x2, y2 = x, y, x + w, y + h
                    candidates.append(([x1, y1, x2, y2], 1.0))
                        
                # --- Tracker State Persistence ---
                # If a tracked person stops moving (no overlapping motion contour), but they are in a suspicious state,
                # or were active very recently, we persist their bounding box to avoid losing track of them.
                for obj_id, metric in list(tracker.metrics.items()):
                    cx_last, cy_last = metric["history"][-1]
                    
                    is_matched = False
                    for rx1, ry1, rx2, ry2 in [c[0] for c in candidates]:
                        rcx = int(rx1 + (rx2 - rx1) / 2.0)
                        rcy = int(ry1 + (ry2 - ry1) / 2.0)
                        dist = math.sqrt((cx_last - rcx)**2 + (cy_last - rcy)**2)
                        if dist < 80:  # Already covered by a current motion contour
                            is_matched = True
                            break
                            
                    if not is_matched:
                        time_since_active = time.time() - metric["last_active_time"]
                        # Persist if state is suspicious (alert_pending/fallen) or if active and moving recently (speed > 8)
                        if metric["state"] in ["alert_pending", "fallen"] or (time_since_active < 3.0 and metric.get("speed", 0.0) > 8.0):
                            candidates.append((metric["box"], 0.5))

            # Suppress duplicate/overlapping boxes (NMS style) to prevent double/overlapping boxes for the same person
            # Sort candidates by confidence score descending
            candidates.sort(key=lambda x: x[1], reverse=True)
            distinct_candidates = []
            for box, score in candidates:
                is_duplicate = False
                for sel_box, _ in distinct_candidates:
                    iou = compute_iou(box, sel_box)
                    overlap = get_overlap_ratio(box, sel_box)
                    if iou > 0.40 or overlap > 0.60:
                        is_duplicate = True
                        break
                if not is_duplicate:
                    distinct_candidates.append((box, score))

            person_rects = [c[0] for c in distinct_candidates]
            scores = [c[1] for c in distinct_candidates]

            # Filter raw_detections to contain only the distinct candidates
            if detection_mode == "yolo":
                filtered_raw = []
                for rd in raw_detections:
                    # Match by box coordinates
                    match_found = False
                    for db, _ in distinct_candidates:
                        if rd["box"] == db:
                            match_found = True
                            break
                    if match_found:
                        filtered_raw.append(rd)
                raw_detections = filtered_raw
            else:
                raw_detections = []
                for db, ds in distinct_candidates:
                    raw_detections.append({
                        "box": db,
                        "confidence": ds,
                        "label": "Person" if ds == 1.0 else "Person (Static)",
                        "cls_id": 0
                    })

            # Update Centroid Tracker with people detections
            tracked_metrics = tracker.update(person_rects, increment=skip_frames)
        
        fall_events = []
        frame_h, frame_w = frame.shape[:2]
        
        # Load settings
        alert_delay = float(get_setting_value("alert_delay", username=username, default="4.0"))
        inactivity_threshold = float(get_setting_value("inactivity_threshold", username=username, default="10.0"))
        
        # Annotate frame and analyze tracked metrics
        annotated_frame = frame.copy()
        
        for obj_id, metric in list(tracked_metrics.items()):
            # Only draw and analyze confirmed tracks (filters out transient/ghost background noise)
            if not metric.get("confirmed", False):
                continue
            x1, y1, x2, y2 = map(int, metric["box"])
            centroid = metric["history"][-1]
            aspect_ratio = metric["aspect_ratio"]
            speed = metric["speed"]
            last_active = metric["last_active_time"]
            
            # Calculate height metrics
            current_height = y2 - y1
            max_normal_height = metric.get("max_normal_height", current_height)
            height_ratio = current_height / max_normal_height if max_normal_height > 0 else 1.0
            
            # Analyze fall heuristics
            # A suspected fall occurs if:
            # 1. Bounding box is wider than tall (aspect ratio >= 1.15) OR height has shrunk significantly (< 55% of standing height)
            # 2. AND there was a sudden drop in the vertical coordinates of the centroid
            # 3. Or, if they are in an extreme horizontal position (aspect ratio > 1.4, as a fallback)
            
            is_horizontal = aspect_ratio > 1.15
            is_extremely_horizontal = aspect_ratio > 1.4
            significant_shrink = height_ratio < 0.55
            
            # Fall speed check: if centroid moved down rapidly (> 8% of frame height OR > 30% of standing height over 10 frames)
            y_history = [c[1] for c in metric["history"][-10:]]
            sudden_drop = False
            if len(y_history) >= 4:
                vertical_drop = y_history[-1] - y_history[0]
                if vertical_drop > (frame_h * 0.08) or vertical_drop > (max_normal_height * 0.30):
                    sudden_drop = True

            # Floor constraint: a fallen person must be in the lower/middle part of the frame
            # If the bottom of the bounding box is in the upper part of the frame, it's not a floor fall (ignores ceiling noise)
            is_on_floor = y2 > (frame_h * 0.45)

            # Check if the body is cut off or close to camera (full body not visible)
            # 1. Touches the top border (fallen people on the floor do not touch the top border)
            # 2. Touches the left or right border while being vertical (person walking in/out of frame)
            # 3. Touches both top and bottom borders (person standing very close to camera)
            border_margin = 15
            touches_top = (y1 <= border_margin)
            touches_bottom = (y2 >= frame_h - border_margin)
            touches_left_or_right = (x1 <= border_margin) or (x2 >= frame_w - border_margin)
            
            body_cut_off = touches_top or (touches_left_or_right and aspect_ratio < 0.95) or (touches_top and touches_bottom)

            # Suspect a fall if they are lying horizontal on the floor, or have shrunk significantly on the floor, or fell suddenly
            suspect_fall = is_on_floor and (is_horizontal or significant_shrink or sudden_drop)
            
            # Constraints to prevent false alarms:
            # 1. A person cannot be in a fallen state if they are upright/vertical (aspect_ratio < 0.90)
            if aspect_ratio < 0.90:
                suspect_fall = False
                
            # 2. If the body is cut off or close to the camera, suppress fall alerts
            if body_cut_off:
                suspect_fall = False
                
            # 3. If in motion mode, ensure the object has actually moved at least once to filter out static background noise (e.g. curtains)
            if detection_mode == "motion" and metric.get("max_speed_seen", 0.0) < 2.5:
                suspect_fall = False
            
            # Retrieve current time
            now = time.time()
            
            # State Machine transition
            if suspect_fall:
                if metric["state"] == "normal":
                    # Transition to alert_pending, start countdown timer
                    metric["state"] = "alert_pending"
                    metric["state_changed_time"] = now
                    logger.info(f"Person {obj_id} suspected fall! Starting {alert_delay}s verification timer.")
                
                elif metric["state"] == "alert_pending":
                    # Check if countdown timer has expired
                    elapsed = now - metric["state_changed_time"]
                    countdown_remaining = max(0.0, alert_delay - elapsed)
                    
                    # Overlay countdown text
                    if countdown_remaining > 0:
                        cv2.putText(annotated_frame, f"VERIFYING FALL: {int(countdown_remaining)+1}s", 
                                    (x1, y1 - 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)
                    else:
                        # Timer expired! Confirm fall
                        metric["state"] = "fallen"
                        metric["state_changed_time"] = now
                        logger.warning(f"Person {obj_id} fall confirmed after verification!")
                        fall_events.append({
                            "event": "fall_detected",
                            "confidence": max(scores) if scores else conf_threshold,
                            "box": [x1, y1, x2, y2],
                            "tracker_id": obj_id,
                            "timestamp": datetime_iso_str()
                        })
                
                elif metric["state"] == "fallen":
                    # Already fallen state - check inactivity duration
                    inactivity_duration = now - metric["state_changed_time"]
                    cv2.putText(annotated_frame, f"FALLEN - INACTIVE: {int(inactivity_duration)}s", 
                                (x1, y1 - 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                    
            else:
                # If they stand up/are no longer in a fall posture, and we were in alert_pending or fallen, reset!
                if metric["state"] in ["alert_pending", "fallen"]:
                    logger.info(f"Person {obj_id} is safe (no longer in fall posture). Resetting state to normal.")
                    metric["state"] = "normal"
                    metric["state_changed_time"] = now
            
            # --- Draw Annotations ---
            # If the object is currently missing/disappeared, do not draw it on the frame
            if tracker.disappeared.get(obj_id, 0) > 0:
                continue

            # Box color based on state
            if metric["state"] == "normal":
                box_color = (0, 255, 0) # Green (Safe)
                status_text = "Safe"
            elif metric["state"] == "alert_pending":
                box_color = (0, 165, 255) # Orange (Warning)
                status_text = "Warning"
            else:
                box_color = (0, 0, 255) # Red (Fall Detected)
                status_text = "FALL DETECTED"
                
            # Draw bounding box
            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), box_color, 2)
            
            # Draw label
            label_text = f"ID:{obj_id} ({status_text})"
            cv2.putText(annotated_frame, label_text, (x1, y1 - 8), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, box_color, 2)

        return annotated_frame, raw_detections, fall_events

    def _draw_mock_skeleton(self, frame, x1, y1, x2, y2, color):
        """Draws a simplified skeleton stick-figure overlay centered in the bounding box."""
        w = x2 - x1
        h = y2 - y1
        cx = x1 + w // 2
        
        # Keypoints coordinates
        head_r = max(4, min(12, h // 10))
        head_c = (cx, y1 + h // 6)
        neck = (cx, y1 + h // 4)
        pelvis = (cx, y1 + (h * 5) // 8)
        
        l_shoulder = (x1 + w // 4, y1 + h // 4)
        r_shoulder = (x2 - w // 4, y1 + h // 4)
        l_hand = (x1 + w // 6, y1 + h // 2)
        r_hand = (x2 - w // 6, y1 + h // 2)
        
        l_knee = (x1 + w // 3, y1 + (h * 3) // 4)
        r_knee = (x2 - w // 3, y1 + (h * 3) // 4)
        l_foot = (x1 + w // 4, y2 - 5)
        r_foot = (x2 - w // 4, y2 - 5)
        
        # Draw skeleton lines
        cv2.circle(frame, head_c, head_r, color, -1) # Head
        cv2.line(frame, neck, pelvis, color, 2)       # Spine
        
        # Arms
        cv2.line(frame, neck, l_shoulder, color, 2)
        cv2.line(frame, l_shoulder, l_hand, color, 2)
        cv2.line(frame, neck, r_shoulder, color, 2)
        cv2.line(frame, r_shoulder, r_hand, color, 2)
        
        # Legs
        cv2.line(frame, pelvis, l_knee, color, 2)
        cv2.line(frame, l_knee, l_foot, color, 2)
        cv2.line(frame, pelvis, r_knee, color, 2)
        cv2.line(frame, r_knee, r_foot, color, 2)

def datetime_iso_str():
    from datetime import datetime
    return datetime.now().isoformat()
