from enum import Enum

class LogLevel(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    DEBUG = "DEBUG"
    ACTION = "ACTION"


LOG_LEVEL_STYLES = {
    LogLevel.INFO: "primary",
    LogLevel.WARNING: "warning",
    LogLevel.ERROR: "danger",
    LogLevel.DEBUG: "secondary",
    LogLevel.ACTION: "primary",
}