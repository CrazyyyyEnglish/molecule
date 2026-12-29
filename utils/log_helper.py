import logging
import os
from logging.handlers import TimedRotatingFileHandler
from typing import Optional


def create_logger(name, log_file: Optional[str] = None, screen: bool = True, interval: Optional[int] = None):
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    logger.propagate = False  # Prevents log messages from propagating to parent loggers

    # Clear handles if any.
    logger.handlers.clear()
    formatter = logging.Formatter("%(asctime)s - %(name)s:%(lineno)d - %(levelname)s - %(message)s")

    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        if interval:
            # Rotate log file every {interval} days.
            log_file = os.path.abspath(log_file).split(".log")[0]
            fh = TimedRotatingFileHandler(log_file, when="midnight", interval=interval)
            fh.suffix = "%Y-%m-%d.log"
        else:
            fh = logging.FileHandler(log_file)

        fh.setLevel(logging.INFO)
        fh.setFormatter(formatter)
        logger.addHandler(fh)

    if screen:
        ch = logging.StreamHandler()
        ch.setLevel(logging.INFO)
        ch.setFormatter(formatter)
        logger.addHandler(ch)

    return logger