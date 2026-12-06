"""Development entry point: ``python run.py``.

Loads ``.env`` if present, creates the app and serves it on
127.0.0.1:5000. Debug is controlled by the FLASK_DEBUG env var
(``FLASK_DEBUG=1`` to enable).
"""
import os

from dotenv import load_dotenv

load_dotenv()

from app import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "0") == "1",
    )
