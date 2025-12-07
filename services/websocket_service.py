from flask_socketio import SocketIO, emit

socketio = SocketIO(cors_allowed_origins="*")

@socketio.on("connect")
def on_connect():
    print("Frontend connected via WebSocket")
    emit("connected", {"message": "Connected to AI Service"})

@socketio.on("disconnect")
def on_disconnect():
    print("Frontend disconnected")
