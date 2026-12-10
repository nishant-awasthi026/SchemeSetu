"""HTTP routes — app.py mounts each router under /api.

    from routes import service, chat, auth, system
"""
from routes import auth, chat, service, system

__all__ = ["auth", "chat", "service", "system"]
