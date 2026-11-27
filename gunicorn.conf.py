"""Allow synchronous coach tool calls to finish before the worker is killed."""
import os

# Coach generation has a 240-second budget; the browser waits 300 seconds.
# Gunicorn discovers this file for both Render and Docker startup commands.
timeout = int(os.environ.get("GUNICORN_TIMEOUT", "330"))
