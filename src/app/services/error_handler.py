from __future__ import annotations

import faulthandler
import logging
import sys
import threading
import traceback
from logging.handlers import RotatingFileHandler
from pathlib import Path
from types import TracebackType
from typing import Callable

from ..config.paths import app_data_dir


LoggerCallback = Callable[[str], None]


class AppErrorHandler:
    def __init__(self, app_name: str = "Turbo C Editor") -> None:
        self._app_name = app_name
        self._logger = logging.getLogger("turboceditor")
        self._logger.setLevel(logging.INFO)
        self._logger.propagate = False
        self._fault_log_file = None
        self._fatal_callback: LoggerCallback | None = None

    def initialize(self, fatal_callback: LoggerCallback | None = None) -> None:
        self._fatal_callback = fatal_callback
        self._configure_logging()
        self._configure_fault_handler()
        self._install_runtime_hooks()

    def log_exception(
        self,
        context: str,
        exc_type: type[BaseException],
        exc_value: BaseException,
        exc_traceback: TracebackType | None,
    ) -> None:
        details = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
        self._logger.error("%s\n%s", context, details)

    def report_nonfatal(self, context: str, exception: BaseException) -> None:
        self.log_exception(context, type(exception), exception, exception.__traceback__)

    def report_message(self, level: int, message: str) -> None:
        self._logger.log(level, message)

    def _configure_logging(self) -> None:
        log_dir = app_data_dir() / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)

        if self._logger.handlers:
            return

        log_file = log_dir / "app.log"
        handler = RotatingFileHandler(log_file, maxBytes=1_500_000, backupCount=5, encoding="utf-8")
        formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        handler.setFormatter(formatter)
        self._logger.addHandler(handler)

    def _configure_fault_handler(self) -> None:
        crash_dir = app_data_dir() / "logs"
        crash_dir.mkdir(parents=True, exist_ok=True)
        crash_file = crash_dir / "crash.log"
        self._fault_log_file = crash_file.open("a", encoding="utf-8")
        faulthandler.enable(self._fault_log_file)

    def _install_runtime_hooks(self) -> None:
        def _excepthook(exc_type, exc_value, exc_traceback) -> None:
            if issubclass(exc_type, (KeyboardInterrupt, SystemExit)):
                sys.__excepthook__(exc_type, exc_value, exc_traceback)
                return

            self.log_exception("Unhandled exception", exc_type, exc_value, exc_traceback)
            if self._fatal_callback is not None:
                self._fatal_callback("".join(traceback.format_exception(exc_type, exc_value, exc_traceback)))

        def _thread_excepthook(args) -> None:
            self.log_exception("Unhandled thread exception", args.exc_type, args.exc_value, args.exc_traceback)
            if self._fatal_callback is not None:
                self._fatal_callback("".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)))

        def _unraisable_hook(unraisable) -> None:
            exc_type = type(unraisable.exc_value) if unraisable.exc_value is not None else RuntimeError
            message = f"Unraisable exception in {unraisable.object!r}"
            self.log_exception(message, exc_type, unraisable.exc_value or RuntimeError(message), unraisable.exc_traceback)

        sys.excepthook = _excepthook
        threading.excepthook = _thread_excepthook
        sys.unraisablehook = _unraisable_hook


ERROR_HANDLER = AppErrorHandler()
