
import logging
import json
from datetime import datetime, timezone


class JsonFormatter(logging.Formatter):

    def format(self, record):
        log = {
            "timestamp": datetime.fromtimestamp(
                record.created, timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "service": "fintech-api",
            "message": record.getMessage()
        }

        for field in (
            "request_id",
            "method",
            "path",
            "status_code",
            "duration_ms"
        ):
            if hasattr(record, field):
                log[field] = getattr(record, field)

        return json.dumps(log)


logger = logging.getLogger("fintech-api")
logger.setLevel(logging.INFO)
logger.propagate = False

if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
