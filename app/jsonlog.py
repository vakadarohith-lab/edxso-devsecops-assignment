import json
import logging
from datetime import datetime, timezone


class JSONFormatter(logging.Formatter):
    def format(self, record):
        try:
            message = json.loads(record.getMessage())
        except (json.JSONDecodeError, TypeError):
            message = {"message": record.getMessage()}
        if not isinstance(message, dict):
            message = {"message": message}
        message.update({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
        })
        if record.exc_info:
            message["exception"] = self.formatException(record.exc_info)
        return json.dumps(message, default=str)


def configure_json_logging():
    root = logging.getLogger()
    root.handlers.clear()
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    root.addHandler(handler)
    root.setLevel(logging.INFO)
