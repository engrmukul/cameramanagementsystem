from flask import Response, render_template, request
import cv2
from ultralytics import YOLO
import os
import threading
import queue
import datetime
from ..models.stream_model import Stream
from ..extensions.db import db

class StreamController:
    # RTSP stream URL
    rtsp_url = "rtsp://admin:mnbl09612@172.17.15.220:554/Streaming/Channels/301"
    
    # OpenCV VideoCapture
    camera = None
    
    # YOLOv8 model
    model = None
    model_path = os.path.join("static", "yolov8n.pt")
    
    # Threaded queue for frame processing
    frame_queue = queue.Queue(maxsize=10)
    processed_frame = None
    human_count = 0
    
    # Thread lock for camera access
    camera_lock = threading.Lock()
    worker_thread = None
    is_running = False

    @classmethod
    def initialize(cls):
        """Initialize camera and YOLO model"""
        if cls.camera is None:
            cls.camera = cv2.VideoCapture(cls.rtsp_url)
        
        if cls.model is None:
            cls.model = YOLO(cls.model_path)
        
        # Start worker thread if not running
        if not cls.is_running:
            cls.is_running = True
            cls.worker_thread = threading.Thread(target=cls.process_frames, daemon=True)
            cls.worker_thread.start()

    @classmethod
    def detect_human(cls, frame):
        """Detect humans in the frame using YOLOv8"""
        # Convert BGR -> RGB
        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Detect humans only (class 0)
        results = cls.model.predict(img_rgb, classes=[0], verbose=False)

        # Count humans detected
        cls.human_count = len(results[0].boxes) if results[0].boxes is not None else 0

        # Annotated frame (BGR) - only bounding boxes, no text overlay
        annotated_frame = results[0].plot()
        
        return annotated_frame

    @classmethod
    def process_frames(cls):
        """Worker thread to process frames"""
        while cls.is_running:
            try:
                frame = cls.frame_queue.get(timeout=1)
                if frame is None:
                    break
                cls.processed_frame = cls.detect_human(frame)
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error processing frame: {e}")

    @classmethod
    def generate_frames(cls):
        """Generator for Flask streaming"""
        cls.initialize()
        frame_count = 0

        while True:
            with cls.camera_lock:
                success, frame = cls.camera.read()
            
            if not success:
                break

            # Resize for faster processing
            frame = cv2.resize(frame, (640, 360))

            frame_count += 1

            # Only process 1 frame every 5 frames
            if frame_count % 5 == 0:
                try:
                    cls.frame_queue.put_nowait(frame)
                except queue.Full:
                    pass
                frame_count = 0

            # Serve latest processed frame
            if cls.processed_frame is not None:
                ret, buffer = cv2.imencode('.jpg', cls.processed_frame)
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')

    @staticmethod
    def get_stream():
        """Render the camera stream page"""
        year = datetime.datetime.now().year
        return render_template('stream/camera_stream.html', 
                             year=year, 
                             human_count=StreamController.human_count)
    
    @staticmethod
    def get_human_count():
        """Return the current human count as JSON"""
        human_count = StreamController.human_count

        # Print the current human count to the console
        print(f"Current human count: {human_count}")
        
        stream = Stream(human_count=human_count, time=datetime.datetime.now())
        db.session.add(stream)
        db.session.commit()

        return {'count': human_count}


    @staticmethod
    def video_feed():
        """Return video feed response"""
        return Response(StreamController.generate_frames(),
                       mimetype='multipart/x-mixed-replace; boundary=frame')

    @staticmethod
    def get_counts():
        
        # Get page number from query params, default to 1
        page = request.args.get('page', 1, type=int)
        per_page = 10  # Items per page
        
        # Paginate the query
        pagination = Stream.query.order_by(Stream.time.desc()).paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        table_data = pagination.items

        # Define headers: {key: title}
        table_headers = {
            "time": "Timestamp",
            "human_count": "Human Count",
        }

        return render_template(
            'stream/counts.html',
            table_data=table_data,
            table_headers=table_headers,
            pagination=pagination
        )
