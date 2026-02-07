from threading import Event

_sort_stop = Event()

def request_sort_stop():
    _sort_stop.set()
    return {"ok": True, "message": "Stop requested"}

def clear_sort_stop():
    _sort_stop.clear()

def should_stop_sort() -> bool:
    return _sort_stop.is_set()