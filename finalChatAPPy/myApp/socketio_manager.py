from flask import request
from flask_socketio import SocketIO, emit, join_room, leave_room

socketio = SocketIO(cors_allowed_origins="*", async_mode='eventlet')

# Track connected users
connected_users = {}  # username -> session_id

@socketio.on('connect')
def handle_connect():
    username = request.args.get('username')
    if username:
        connected_users[username] = request.sid
        print(f"{username} connected with SID {request.sid}")

@socketio.on('disconnect')
def handle_disconnect():
    disconnected = [user for user, sid in connected_users.items() if sid == request.sid]
    for user in disconnected:
        print(f"{user} disconnected.")
        connected_users.pop(user, None)

@socketio.on('offer')
def handle_offer(data):
    recipient = data['to']
    offer = data['offer']
    sender = request.args.get('username')
    if recipient in connected_users:
        emit('offer', {'from': sender, 'offer': offer}, room=connected_users[recipient])
        print(f"Offer from {sender} to {recipient}")
    else:
        print(f"User {recipient} not connected")

@socketio.on('answer')
def handle_answer(data):
    recipient = data['to']
    answer = data['answer']
    sender = request.args.get('username')
    if recipient in connected_users:
        emit('answer', {'answer': answer}, room=connected_users[recipient])
        print(f"Answer from {sender} to {recipient}")
    else:
        print(f"User {recipient} not connected")

@socketio.on('ice_candidate')
def handle_ice_candidate(data):
    recipient = data['to']
    candidate = data['candidate']
    sender = request.args.get('username')
    if recipient in connected_users:
        emit('ice_candidate', {'candidate': candidate}, room=connected_users[recipient])
        print(f"ICE candidate from {sender} to {recipient}")
    else:
        print(f"User {recipient} not connected")

@socketio.on('end_call')
def handle_end_call(data):
    recipient = data['to']
    sender = request.args.get('username')
    if recipient in connected_users:
        emit('end_call', {}, room=connected_users[recipient])
        print(f"Call ended by {sender} to {recipient}")
