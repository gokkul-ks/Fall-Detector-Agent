import math
import time
from collections import OrderedDict
from utils.logger import get_logger

logger = get_logger("tracker")

class CentroidTracker:
    def __init__(self, max_disappeared=30):
        # Store object ID -> centroid (x, y)
        self.next_object_id = 0
        self.objects = OrderedDict()
        self.disappeared = OrderedDict()
        self.max_disappeared = max_disappeared
        
        # Extended tracking metrics: object ID -> dictionary of metrics
        # e.g., box, aspect_ratio, speed, inactivity_start_time, state
        self.metrics = OrderedDict()

    def register(self, centroid, box):
        # Register new person object
        object_id = self.next_object_id
        self.objects[object_id] = centroid
        self.disappeared[object_id] = 0
        
        x1, y1, x2, y2 = box
        w = x2 - x1
        h = y2 - y1
        aspect_ratio = float(w) / float(h) if h > 0 else 0
        
        self.metrics[object_id] = {
            "id": object_id,
            "box": box,
            "aspect_ratio": aspect_ratio,
            "speed": 0.0,
            "max_speed_seen": 0.0,
            "dx": 0.0,
            "dy": 0.0,
            "actual_centroid": centroid,
            "last_detection_frame": getattr(self, "frame_counter", 0),
            "history": [centroid],
            "box_history": [box],
            "state": "normal", # 'normal', 'alert_pending', 'fallen'
            "state_changed_time": time.time(),
            "inactivity_timer": None, # Time stamp when person became completely static
            "last_active_time": time.time(),
            "max_normal_height": h,
            "detection_count": 1,
            "confirmed": False
        }
        
        self.next_object_id += 1
        logger.debug(f"Registered object {object_id} at centroid {centroid}")
        return object_id

    def deregister(self, object_id):
        # Deregister object when missing too long
        if object_id in self.objects:
            del self.objects[object_id]
        if object_id in self.disappeared:
            del self.disappeared[object_id]
        if object_id in self.metrics:
            del self.metrics[object_id]
        logger.debug(f"Deregistered object {object_id}")

    def update(self, rects, increment=1):
        """
        rects: List of bounding boxes [x1, y1, x2, y2]
        Returns: Dict of registered tracked objects and their extended metrics
        """
        # If no bounding boxes are detected, increment missing counter and check for cleanups
        if len(rects) == 0:
            for object_id in list(self.disappeared.keys()):
                self.disappeared[object_id] += increment
                if self.disappeared[object_id] > self.max_disappeared:
                    self.deregister(object_id)
            return self.metrics

        # Compute centroids for the input rectangles
        input_centroids = []
        for (x1, y1, x2, y2) in rects:
            cX = int(x1 + (x2 - x1) / 2.0)
            cY = int(y1 + (y2 - y1) / 2.0)
            input_centroids.append((cX, cY))

        # If no objects are currently tracked, register all input centroids
        if len(self.objects) == 0:
            for i in range(0, len(input_centroids)):
                self.register(input_centroids[i], rects[i])
        else:
            # Match existing centroids to new centroids based on Euclidean distance
            object_ids = list(self.objects.keys())
            object_centroids = list(self.objects.values())

            # Compute distances between each pair of object centroids and input centroids
            D = []
            for o_c in object_centroids:
                row = []
                for i_c in input_centroids:
                    dist = math.sqrt((o_c[0] - i_c[0])**2 + (o_c[1] - i_c[1])**2)
                    row.append(dist)
                D.append(row)

            # Match based on minimum distance
            # Find the minimum of each row and sort rows by value
            rows = []
            for i in range(len(D)):
                min_val = min(D[i])
                min_idx = D[i].index(min_val)
                rows.append((min_val, i, min_idx))
            rows.sort()

            # Find matching pairs
            used_rows = set()
            used_cols = set()

            for dist, row, col in rows:
                if row in used_rows or col in used_cols:
                    continue

                # Don't match if distance is too large (meaning it's likely a different person)
                if dist > 150: # Threshold in pixels
                    continue

                object_id = object_ids[row]
                old_centroid = self.objects[object_id]
                new_centroid = input_centroids[col]
                new_box = rects[col]

                # Calculate velocity based on actual detection centroids
                metric = self.metrics[object_id]
                last_actual = metric.get("actual_centroid", old_centroid)
                last_det_frame = metric.get("last_detection_frame", 0)
                frame_cnt = getattr(self, "frame_counter", 0)
                elapsed = frame_cnt - last_det_frame
                if elapsed <= 0:
                    elapsed = 5
                
                # Actual displacement since last detection frame
                actual_dx = new_centroid[0] - last_actual[0]
                actual_dy = new_centroid[1] - last_actual[1]
                
                # Velocity per frame
                dx_step = actual_dx / float(elapsed)
                dy_step = actual_dy / float(elapsed)
                speed = math.sqrt(dx_step**2 + dy_step**2)

                # Update object and reset disappearance count
                self.objects[object_id] = new_centroid
                self.disappeared[object_id] = 0

                # Update extended metrics
                x1, y1, x2, y2 = new_box
                w = x2 - x1
                h = y2 - y1
                aspect_ratio = float(w) / float(h) if h > 0 else 0

                metric["box"] = new_box
                metric["aspect_ratio"] = aspect_ratio
                metric["speed"] = speed
                metric["max_speed_seen"] = max(metric.get("max_speed_seen", 0.0), speed)
                metric["dx"] = dx_step
                metric["dy"] = dy_step
                metric["actual_centroid"] = new_centroid
                metric["last_detection_frame"] = frame_cnt
                metric["history"].append(new_centroid)
                metric["box_history"].append(new_box)
                
                # Update standing height baseline if in normal state
                if metric["state"] == "normal":
                    metric["max_normal_height"] = max(metric.get("max_normal_height", h), h)
                
                # Cap history size to avoid memory bloat
                if len(metric["history"]) > 60:
                    metric["history"].pop(0)
                    metric["box_history"].pop(0)

                # Check for activity levels (static vs moving)
                # If moving centroid speed is above threshold (scale by per-frame velocity step), update last active time
                if speed > 1.6:
                    metric["last_active_time"] = time.time()

                metric["detection_count"] = metric.get("detection_count", 0) + 1
                if metric["detection_count"] >= 3: # Confirmed after 3 matches
                    metric["confirmed"] = True

                used_rows.add(row)
                used_cols.add(col)

            # Deregister missing objects and register newly discovered ones
            unused_rows = set(range(0, len(object_centroids))).difference(used_rows)
            unused_cols = set(range(0, len(input_centroids))).difference(used_cols)

            # Deregister missing objects
            for row in unused_rows:
                object_id = object_ids[row]
                self.disappeared[object_id] += increment
                if self.disappeared[object_id] > self.max_disappeared:
                    self.deregister(object_id)

            # Register new objects
            for col in unused_cols:
                self.register(input_centroids[col], rects[col])

        return self.metrics
