# WebSocket utilities for real-time notifications
from datetime import datetime

_socketio = None

def init_socketio(socketio_instance):
    """Initialize the global socketio instance"""
    global _socketio
    _socketio = socketio_instance

def emit_withdrawal_update(event_type, withdrawal_data):
    """
    Emit a withdrawal update to all connected clients via WebSocket
    event_type: 'approved', 'rejected', 'pending'
    withdrawal_data: dict with withdrawal details
    """
    if _socketio:
        try:
            _socketio.emit('withdrawal_' + event_type, withdrawal_data, room='withdrawal_updates')
            print(f"[WebSocket] Emitted withdrawal_{event_type} event")
        except Exception as e:
            print(f"[WebSocket] Failed to emit event: {e}")
    else:
        print(f"[WebSocket] SocketIO not initialized, skipping emit for withdrawal_{event_type}")

def emit_withdrawal_list_refresh():
    """Emit a signal to refresh the withdrawal list"""
    if _socketio:
        try:
            _socketio.emit('refresh_withdrawals', {'timestamp': datetime.utcnow().isoformat()}, room='withdrawal_updates')
            print(f"[WebSocket] Emitted refresh_withdrawals event")
        except Exception as e:
            print(f"[WebSocket] Failed to emit refresh event: {e}")
    else:
        print(f"[WebSocket] SocketIO not initialized, skipping emit for refresh_withdrawals")
