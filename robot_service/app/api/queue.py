# app/api/queue.py
from __future__ import annotations

from dataclasses import dataclass, field
from queue import Queue
from threading import Lock
from typing import Any, Dict, Optional
from uuid import uuid4
from datetime import datetime


@dataclass
class Task:
    id: str
    name: str
    payload: Dict[str, Any]
    status: str = "queued"   # queued | running | done | error
    result: Optional[Any] = None
    error: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())


_tasks: Dict[str, Task] = {}
_tasks_lock = Lock()

_command_queue: "Queue[str]" = Queue()


def enqueue(name: str, payload: Dict[str, Any] | None = None) -> str:
    payload = payload or {}
    task_id = str(uuid4())

    task = Task(id=task_id, name=name, payload=payload)

    with _tasks_lock:
        _tasks[task_id] = task

    _command_queue.put(task_id)
    return task_id


def get_task(task_id: str) -> Optional[Task]:
    with _tasks_lock:
        return _tasks.get(task_id)


def set_running(task_id: str) -> None:
    with _tasks_lock:
        t = _tasks.get(task_id)
        if t:
            t.status = "running"
            t.error = None


def set_done(task_id: str, result: Any = None) -> None:
    with _tasks_lock:
        t = _tasks.get(task_id)
        if t:
            t.status = "done"
            t.result = result
            t.error = None


def set_error(task_id: str, error: str) -> None:
    with _tasks_lock:
        t = _tasks.get(task_id)
        if t:
            t.status = "error"
            t.error = error


def pop_task_id(timeout: float = 0.5) -> str:

    return _command_queue.get(block=True, timeout=timeout)


def mark_done() -> None:
    _command_queue.task_done()