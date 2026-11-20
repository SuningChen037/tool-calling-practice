import json
import logging

logger = logging.getLogger("drug_agent")
logger.setLevel(logging.INFO)

if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)


def log_event(event, **fields):
    logger.info(json.dumps({
        "event": event,
        **fields
    }))

