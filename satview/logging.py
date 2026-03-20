"""
logging
"""
import logging

_LOGLEVEL = logging.DEBUG


def set_loglevel(level):
    """
    sets the log level
    """
    global _LOGLEVEL
    _LOGLEVEL = level
    for name in logging.Logger.manager.loggerDict:
        logger = logging.getLogger(name)
        for handler in logger.handlers:
            handler.setLevel(_LOGLEVEL)
        logger.setLevel(_LOGLEVEL)


def get_logger(name):
    """
    gets a logger by name
    """
    logger = logging.getLogger(name)
    logger.setLevel(_LOGLEVEL)
    if len(logger.handlers) > 0:
        return logger

    fmt = logging.Formatter(fmt=("%(asctime)s - %(levelname)s - "
                                 "%(name)s.%(funcName)s - %(message)s"))

    # fmt = logging.Formatter(fmt='%(asctime)s - %(levelname)s - %(message)s')

    handler = logging.StreamHandler()
    handler.setLevel(_LOGLEVEL)
    handler.setFormatter(fmt)
    logger.addHandler(handler)

    return logger
