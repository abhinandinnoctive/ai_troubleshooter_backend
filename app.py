from flask import Flask
from flask_cors import CORS
from config.settings import Config
from services.websocket_service import socketio
from routes.analyze_route import bp as analyze_bp
from services.database_service import init_db

# ---------------------------------------------------------------------
# Initialize Flask App
# ---------------------------------------------------------------------
app = Flask(__name__)
app.config['SECRET_KEY'] = Config.SECRET_KEY

# Enable CORS for React frontend
CORS(app, resources={r"/*": {"origins": "*"}})

# Initialize SocketIO with the app
socketio.init_app(app, cors_allowed_origins="*")

# Initialize Database
init_db()

# ---------------------------------------------------------------------
# Register Blueprints (Routes)
# ---------------------------------------------------------------------
app.register_blueprint(analyze_bp)

# ---------------------------------------------------------------------
# Root Route
# ---------------------------------------------------------------------
@app.route('/', methods=['GET'])
def index():
    return {
        "service": "AI Troubleshooting Agent",
        "status": "running",
        "endpoints": {
            "analyze": "/analyze_issue [POST]",
            "health": "/health [GET]"
        }
    }, 200

# ---------------------------------------------------------------------
# Run Server
# ---------------------------------------------------------------------
if __name__ == "__main__":
    print(f"🚀 AI Troubleshooting Agent starting on port {Config.PORT}")
    print(f"📊 Vector DB: ChromaDB (./chroma_data)")
    print(f"🔌 WebSocket: Enabled")
    print(f"🤖 AI Model: GPT-4o-mini")
    socketio.run(app, host="0.0.0.0", port=Config.PORT, debug=True)
