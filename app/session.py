"""Hold private pages in memory with a monotonic expiry and one writer per notebook."""

import asyncio
import secrets
import time
from dataclasses import dataclass, field
from app.config import settings
from app.errors import Problem
from app.llm.base import Client
from app.policy import State
from app.schemas import ReadResult, Reference, Diagnosis, Step, Twin


@dataclass
class Session:
    id: str = field(default_factory=lambda: secrets.token_urlsafe(24))
    llm: Client = field(default_factory=Client)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    touched: float = field(default_factory=time.monotonic)
    language: str = "en"
    images: list = field(default_factory=list)
    quality: list = field(default_factory=list)
    typed_question: str = ""
    typed_steps: str = ""
    sample: str = ""
    pack: dict = field(default_factory=dict)
    read: ReadResult | None = None
    reference: Reference | None = None
    diagnosis: Diagnosis | None = None
    state: State = field(default_factory=State)
    messages: list = field(default_factory=list)
    redo_steps: list[Step] = field(default_factory=list)
    corrections: dict[int, str] = field(default_factory=dict)
    receipts: dict = field(default_factory=dict)
    twin: Twin | None = None
    twins: int = 0
    twins_solved: int = 0
    events: list = field(default_factory=list)
    action: str = ""
    pending_solve: object = None
    pending_question: str = ""

    @property
    def mastered(self):
        return self.twins_solved == 2


class Store:
    def __init__(self, ttl=None, cap=None):
        self.data = {}
        self.ttl = settings.session_ttl_min * 60 if ttl is None else ttl
        self.cap = settings.session_cap if cap is None else cap

    def sweep(self):
        for key, s in list(self.data.items()):
            if time.monotonic() - s.touched >= self.ttl and not s.lock.locked():
                self.drop(key)

    def drop(self, key):
        s = self.data.pop(key, None)
        if s and s.pending_solve and not s.pending_solve.done():
            s.pending_solve.cancel()

    def add(self, s):
        self.sweep()
        if len(self.data) >= self.cap:
            raise Problem("capacity", "All notebooks are in use. Try again shortly.", 503)
        self.data[s.id] = s
        return s

    def get(self, key):
        self.sweep()
        if key not in self.data:
            raise Problem("expired", "That session expired. Start a new notebook.", 404)
        s = self.data[key]
        s.touched = time.monotonic()
        return s


store = Store()
