"""Compatibility shim — server code moved to server/serve_models.py

This module keeps the original import path available. Use the
`server/serve_models.py` implementation for full functionality.
"""

from server.serve_models import app  # re-export the app for compatibility

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5123))
    # Run the server implementation from the new package
    import server.serve_models as _svc
    _svc.app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
