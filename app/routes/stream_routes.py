from flask import Blueprint, jsonify, request, render_template
from ..controllers.stream_controller import StreamController

stream_bp = Blueprint('stream', __name__, url_prefix='/streams')

@stream_bp.route('/', methods=['GET'])
def get_streams():
    """Main camera stream page"""
    return StreamController.get_stream()

@stream_bp.route('/counts', methods=['GET'])
def get_counts():
    """Human counts table page"""
    return StreamController.get_counts()

@stream_bp.route('/human_count', methods=['GET'])
def get_human_count():
    """API endpoint to get current human count"""
    return jsonify(StreamController.get_human_count())

@stream_bp.route('/video_feed', methods=['GET'])
def video_feed():
    """Video feed endpoint for streaming"""
    return StreamController.video_feed()
    



