# sockets.py
from flask_socketio import emit
from flask import session, request

connected_users = {}

def register_socket_events(socketio):
    @socketio.on("connect")
    def handle_connect():
        username = request.args.get('username') or session.get("username")
        if username:
            connected_users[username] = request.sid
            print(f"{username} connected with SID: {request.sid}")

    @socketio.on("disconnect")
    def handle_disconnect():
        for user, sid in list(connected_users.items()):
            if sid == request.sid:
                print(f"{user} disconnected")
                del connected_users[user]
                break

    @socketio.on("offer")
    def handle_offer(data):
        to = data.get("to")
        offer = data.get("offer")
        sender = session.get("username")
        if to in connected_users:
            emit("offer", {"from": sender, "offer": offer}, to=connected_users[to])

    @socketio.on("answer")
    def handle_answer(data):
        to = data.get("to")
        answer = data.get("answer")
        sender = session.get("username")
        if to in connected_users:
            emit("answer", {"from": sender, "answer": answer}, to=connected_users[to])

    @socketio.on("ice_candidate")
    def handle_ice_candidate(data):
        to = data.get("to")
        candidate = data.get("candidate")
        if to in connected_users:
            emit("ice_candidate", {"candidate": candidate}, to=connected_users[to])

    @socketio.on("end_call")
    def handle_end_call(data):
        to = data.get("to")
        if to in connected_users:
            emit("end_call", {}, to=connected_users[to])
