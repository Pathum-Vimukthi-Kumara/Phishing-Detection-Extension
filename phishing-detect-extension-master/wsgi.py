from server.serve_models import app

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5123))
    app.run(host="0.0.0.0", port=port, debug=False)