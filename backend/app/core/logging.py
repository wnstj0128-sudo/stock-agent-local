import logging
import re

SECRET_RE = re.compile(r"(?i)(authorization|client_secret|access_token)(\s*[:=]\s*)([^\s,]+)")


class SecretFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = SECRET_RE.sub(r"\1\2[REDACTED]", str(record.msg))
        record.args = ()
        return True


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.addFilter(SecretFilter())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)

