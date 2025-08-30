// static/js/chat_call.js

const socket = io({ query: { username: "{{ current_user }}" } });

const localVideo = document.getElementById("localVideo");
const remoteVideo = document.getElementById("remoteVideo");
const callModal = new bootstrap.Modal(document.getElementById("callModal"));
const ringtone = document.getElementById("ringtone");

let incomingOffer = null;
let callerId = null;
let localStream;
let peerConnection;
const config = { iceServers: [{ urls: "stun:stun.l.google.com:19302" }] };

// Offer received
socket.on("offer", ({ from, offer }) => {
  incomingOffer = offer;
  callerId = from;

  ringtone.loop = true;
  ringtone.currentTime = 0;
  ringtone.play().catch(console.warn);

  const incomingModal = new bootstrap.Modal(document.getElementById("incomingCallModal"));
  incomingModal.show();
});

// Accept Call
document.getElementById("acceptCall").addEventListener("click", () => {
  bootstrap.Modal.getInstance(document.getElementById("incomingCallModal")).hide();
  ringtone.pause(); ringtone.currentTime = 0;

  navigator.mediaDevices.getUserMedia({ audio: true, video: true }).then(stream => {
    setupPeer(stream);
    peerConnection.setRemoteDescription(new RTCSessionDescription(incomingOffer));
    peerConnection.createAnswer().then(answer => {
      peerConnection.setLocalDescription(answer);
      socket.emit("answer", { to: callerId, answer });
    });
    callModal.show();
  });
});

// Reject Call
document.getElementById("rejectCall").addEventListener("click", () => {
  bootstrap.Modal.getInstance(document.getElementById("incomingCallModal")).hide();
  ringtone.pause(); ringtone.currentTime = 0;
  socket.emit("end_call", { to: callerId });
  incomingOffer = null;
  callerId = null;
});

// Outgoing Call (voice)
document.getElementById("startCall").addEventListener("click", () => {
  ringtone.play().catch(() => {});
  startCall(false);
});

// Outgoing Call (video)
document.getElementById("startVideo").addEventListener("click", () => {
  ringtone.play().catch(() => {});
  startCall(true);
});

// End Call
document.getElementById("endCall").addEventListener("click", () => {
  endCall();
  socket.emit("end_call", { to: "{{ chat_with }}" });
});

// Answer received
socket.on("answer", ({ answer }) => {
  peerConnection.setRemoteDescription(new RTCSessionDescription(answer));
});

// ICE candidate exchange
socket.on("ice_candidate", ({ candidate }) => {
  peerConnection.addIceCandidate(new RTCIceCandidate(candidate));
});

// Call ended remotely
socket.on("end_call", endCall);

// Helpers
function startCall(video = false) {
  navigator.mediaDevices.getUserMedia({ audio: true, video }).then(stream => {
    setupPeer(stream);
    peerConnection.createOffer().then(offer => {
      peerConnection.setLocalDescription(offer);
      socket.emit("offer", { to: "{{ chat_with }}", offer });
    });
    callModal.show();
  });
}

function setupPeer(stream) {
  localStream = stream;
  localVideo.srcObject = stream;
  peerConnection = new RTCPeerConnection(config);
  stream.getTracks().forEach(track => peerConnection.addTrack(track, stream));

  peerConnection.ontrack = event => {
    remoteVideo.srcObject = event.streams[0];
  };

  peerConnection.onicecandidate = event => {
    if (event.candidate) {
      socket.emit("ice_candidate", {
        to: callerId || "{{ chat_with }}",
        candidate: event.candidate
      });
    }
  };
}

function endCall() {
  if (peerConnection) peerConnection.close();
  if (localStream) localStream.getTracks().forEach(t => t.stop());
  peerConnection = null;
  localStream = null;
  ringtone.pause(); ringtone.currentTime = 0;
  callModal.hide();
}

// Emoji, file, delete logic
document.getElementById('emoji-btn')?.addEventListener('click', () => {
  const picker = document.getElementById('emoji-picker');
  picker.style.display = picker.style.display === 'block' ? 'none' : 'block';
});

document.querySelectorAll('#emoji-picker span').forEach(emoji => {
  emoji.addEventListener('click', () => {
    const input = document.getElementById('message');
    const emojiChar = emoji.textContent;
    const start = input.selectionStart, end = input.selectionEnd;
    input.value = input.value.substring(0, start) + emojiChar + input.value.substring(end);
    input.selectionStart = input.selectionEnd = start + emojiChar.length;
    input.focus();
    document.getElementById('emoji-picker').style.display = 'none';
  });
});

document.getElementById('file-input')?.addEventListener('change', () => {
  const span = document.getElementById('file-name');
  span.textContent = fileInput.files.length ? fileInput.files[0].name : '';
});

document.getElementById('toggle-actions-btn')?.addEventListener('click', () => {
  const actionsBox = document.getElementById('message-actions');
  const show = actionsBox.classList.toggle('d-none');
  document.querySelectorAll('.message').forEach(msg => msg.classList.toggle('show-checkboxes', !show));
});

document.getElementById('select-all')?.addEventListener('change', function () {
  document.querySelectorAll('input[name="message_ids"]').forEach(cb => cb.checked = this.checked);
});

function deleteSelectedMessages() {
  const selectedIds = [...document.querySelectorAll('input[name="message_ids"]:checked')].map(cb => cb.value);
  if (!selectedIds.length) return;

  fetch("{{ url_for('delete_selected_messages') }}", {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message_ids: selectedIds })
  }).then(res => res.json()).then(data => {
    if (data.success) {
      selectedIds.forEach(id => document.querySelector(`.message[data-id="${id}"]`)?.remove());
      document.getElementById('select-all').checked = false;
      bootstrap.Modal.getInstance(document.getElementById('confirmDeleteModal')).hide();
    } else {
      alert('Failed to delete messages.');
    }
  }).catch(err => {
    alert('Error deleting messages.'); console.error(err);
  });
}

window.addEventListener('load', () => {
  const container = document.getElementById('message-container');
  if (container) container.scrollTop = container.scrollHeight;
});

document.querySelector('form')?.addEventListener('submit', () => {
  const container = document.getElementById('message-container');
  if (container) setTimeout(() => {
    container.scrollTop = container.scrollHeight;
  }, 100);
});
