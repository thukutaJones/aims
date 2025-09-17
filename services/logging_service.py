# logging_service.py
import logging
from datetime import datetime

# logging_service.py
import logging
from datetime import datetime
from configs.database_configs import get_collection

logs_collection = get_collection("logs")

class LoggingService:
    def __init__(self):
        self.logger = logging.getLogger("AppLogger")
        self.logger.setLevel(logging.INFO)

        if not self.logger.handlers:
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(logging.Formatter(
                "%(asctime)s | %(levelname)s | %(message)s"
            ))
            self.logger.addHandler(console_handler)

            file_handler = logging.FileHandler("app.log")
            file_handler.setFormatter(logging.Formatter(
                "%(asctime)s | %(levelname)s | %(message)s"
            ))
            self.logger.addHandler(file_handler)

    def log(self, *, user_id: str, endpoint: str, message: str, message_type: str = "INFO"):
        log_entry = (
            f"UserID: {user_id} | "
            f"Endpoint: {endpoint} | "
            f"Message: {message}"
        )

        logs_collection.insert_one({
            "user_id": user_id,
            "endpoint": endpoint,
            "message": message,
            "message_type":message_type,
            "created": str(datetime.now())
        })

        if message_type.upper() == "INFO":
            self.logger.info(log_entry)
        elif message_type.upper() == "WARNING":
            self.logger.warning(log_entry)
        elif message_type.upper() == "ERROR":
            self.logger.error(log_entry)
        else:
            self.logger.debug(log_entry)


logger = LoggingService()