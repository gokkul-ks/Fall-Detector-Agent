import os
# pyrefly: ignore [missing-import]
import cv2
import time
import threading
from utils.logger import get_logger

logger = get_logger("video_recorder")

class VideoRecorderThread(threading.Thread):
    def __init__(self, incident_id, pre_frames, camera_stream, output_dir, duration=15.0):
        super().__init__(name=f"RecorderThread-Incident-{incident_id}", daemon=True)
        self.incident_id = incident_id
        self.pre_frames = pre_frames  # Copy of historical frames leading up to the fall
        self.camera_stream = camera_stream
        self.output_dir = output_dir
        self.duration = duration
        
        # Output filename
        self.filename = f"incident_{incident_id}.mp4"
        self.output_path = os.path.join(output_dir, self.filename)
        
        # Ensure output folder exists
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

    def run(self):
        try:
            logger.info(f"Starting video recording for incident {self.incident_id}...")
            
            # Determine frame properties from first available frame
            first_frame = None
            if len(self.pre_frames) > 0:
                first_frame = self.pre_frames[0]
            else:
                success, live_frame = self.camera_stream.get_frame()
                if success:
                    first_frame = live_frame
            
            if first_frame is None:
                logger.error("Could not capture frame to initialize video recorder.")
                return

            h, w = first_frame.shape[:2]
            fps = self.camera_stream.fps
            if not fps or fps <= 0:
                fps = 25.0
                
            # Open VideoWriter
            # Using 'mp4v' codec for writing standard MP4 video
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            writer = cv2.VideoWriter(self.output_path, fourcc, fps, (w, h))
            
            if not writer.isOpened():
                logger.error(f"Failed to open OpenCV VideoWriter for path {self.output_path}")
                return

            # Write historical frames
            logger.debug(f"Writing {len(self.pre_frames)} historical pre-fall frames to clip.")
            for frame in self.pre_frames:
                writer.write(frame)
                
            # Write subsequent frames in real time
            target_frame_count = int(self.duration * fps)
            written_count = len(self.pre_frames)
            
            frame_delay = 1.0 / fps
            
            logger.debug(f"Writing remaining {target_frame_count - written_count} frames in real time...")
            
            while written_count < target_frame_count and self.camera_stream.running:
                start_time = time.time()
                
                success, frame = self.camera_stream.get_frame()
                if success:
                    writer.write(frame)
                    written_count += 1
                
                # Sleep to match frame rate pacing
                elapsed = time.time() - start_time
                sleep_time = max(0.001, frame_delay - elapsed)
                time.sleep(sleep_time)

            writer.release()
            logger.info(f"Video recording saved successfully at: {self.output_path} (Frames: {written_count})")
            
        except Exception as e:
            logger.error(f"Error during video recording thread execution: {e}")

def record_incident_clip(incident_id, camera_stream, output_dir):
    """
    Spawns and starts the background video recorder thread for a verified fall.
    """
    pre_frames = camera_stream.get_history_frames()
    recorder = VideoRecorderThread(incident_id, pre_frames, camera_stream, output_dir)
    recorder.start()
    return recorder.output_path, recorder.filename
