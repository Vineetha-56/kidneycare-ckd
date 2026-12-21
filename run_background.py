"""Background runner for KidneyCare so http://127.0.0.1:5000 stays available cleanly without console errors."""
import os
import socket
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(BASE_DIR, "server.log")


def is_port_in_use(host="127.0.0.1", port=5000):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def main():
    os.chdir(BASE_DIR)
    if is_port_in_use("127.0.0.1", 5000):
        return

    log_file = open(LOG_PATH, "a", encoding="utf-8", buffering=1)
    sys.stdout = log_file
    sys.stderr = log_file

    from app import app, db_manager

    port = int(os.environ.get("PORT", 5000))
    print(f"Starting KidneyCare Portal on http://127.0.0.1:{port}...")
    print(f"Database: {db_manager.db_type.upper()}")
    app.run(host="0.0.0.0", port=port, debug=False)


if __name__ == "__main__":
    main()
