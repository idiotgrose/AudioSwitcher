from datetime import datetime
import sys
import threading
import traceback

ERROR_LOGS = []
LOG_LOCK = threading.Lock()
APP_REF = None


def set_app_ref(app):
  global APP_REF
  APP_REF = app


def append_log(message: str):
  timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
  entry = f"[{timestamp}] {message.rstrip()}\n"
  with LOG_LOCK:
    ERROR_LOGS.append(entry)
    if len(ERROR_LOGS) > 1000:
      del ERROR_LOGS[0]
  try:
    print(entry, end="", file=sys.__stderr__, flush=True)
  except Exception:
    pass
  if APP_REF is not None:
    try:
      APP_REF.root.after(0, APP_REF.refresh_console_text)
    except Exception:
      pass


def get_logs_text() -> str:
  with LOG_LOCK:
    return "".join(ERROR_LOGS) or "No logs yet."


def clear_logs_buffer():
  with LOG_LOCK:
    ERROR_LOGS.clear()


def _global_excepthook(exc_type, exc_value, exc_tb):
  tb_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
  append_log(f"UNHANDLED EXCEPTION:\n{tb_text}")


def _thread_excepthook(args):
  tb_text = "".join(
      traceback.format_exception(
          args.exc_type, args.exc_value, args.exc_traceback
      )
  )
  append_log(f"THREAD EXCEPTION ({args.thread.name}):\n{tb_text}")


def install_exception_hooks():
  sys.excepthook = _global_excepthook
  threading.excepthook = _thread_excepthook