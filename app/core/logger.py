import logging
import json
import contextvars
from datetime import datetime
import uuid

# Context variable to hold the correlation ID per async request
correlation_id_ctx: contextvars.ContextVar[str] = contextvars.ContextVar(
    "correlation_id", default=""
)

# Sensitive keys to aggressively mask in log dictionaries
SENSITIVE_KEYS = {"password", "token", "secret", "authorization", "credit_card", "cvv"}

def mask_sensitive_data(val: dict) -> dict:
    masked = {}
    for k, v in val.items():
        if isinstance(v, dict):
            masked[k] = mask_sensitive_data(v)
        elif any(sensitive in k.lower() for sensitive in SENSITIVE_KEYS):
            masked[k] = "***MASKED***"
        else:
            masked[k] = v
    return masked

class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "correlation_id": correlation_id_ctx.get(),
            "module": record.module,
            "func": record.funcName,
            "path": record.pathname,
            "line": record.lineno,
        }

        # Include exception traceback if present
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)

        # Include extra kwargs if attached via .info(msg, extra={"key": "val"})
        if hasattr(record, "extra") and isinstance(record.extra, dict):
            log_entry["extra"] = mask_sensitive_data(record.extra)

        return json.dumps(log_entry)

# Config
logger = logging.getLogger("store_app")
logger.setLevel(logging.INFO)

# Prevent log duplication
logger.propagate = False

if not logger.handlers:
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(JSONFormatter())
    logger.addHandler(console_handler)

def get_logger() -> logging.Logger:
    return logger
