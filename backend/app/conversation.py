from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
import time, uuid

@dataclass
class ConversationState:
    session_id: str
    user_id: Optional[str]
    messages: List[Dict[str, Any]] = field(default_factory=list)
    symptoms: Dict[str, Any] = field(default_factory=dict)
    context: Dict[str, Any] = field(default_factory=dict)
    evidence: Dict[str, Any] = field(default_factory=dict)
    plan: Dict[str, Any] = field(default_factory=dict)
    followups_pending: List[str] = field(default_factory=list)
    urgency: Optional[str] = None
    version: int = 0
    created_at: float = field(default_factory=lambda: time.time())
    updated_at: float = field(default_factory=lambda: time.time())

    def to_public(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "messages": self.messages[-25:],  # trim for payload size
            "symptoms": self.symptoms,
            "context": self.context,
            "evidence": self.evidence,
            "plan": self.plan,
            "followups_pending": self.followups_pending,
            "urgency": self.urgency,
            "version": self.version,
        }

_state_store: Dict[str, ConversationState] = {}


def create_session(user_id: Optional[str]) -> ConversationState:
    sid = str(uuid.uuid4())
    st = ConversationState(session_id=sid, user_id=user_id)
    _state_store[sid] = st
    return st


def get_session(session_id: str) -> Optional[ConversationState]:
    return _state_store.get(session_id)


def append_message(state: ConversationState, role: str, content: str):
    state.messages.append({"role": role, "content": content, "ts": time.time()})
    state.updated_at = time.time()
    state.version += 1

SAFETY_RED_FLAGS = {
    "stroke": ["facial droop", "unilateral weakness", "speech difficulty"],
    "acs": ["severe chest pain", "exertional chest pain", "pain radiating to jaw"],
}


def apply_safety_overrides(symptoms: Dict[str, Any], plan: Dict[str, Any]) -> None:
    red_flags = set(symptoms.get("red_flags", []))
    # Stroke override
    stroke_hits = any(rf in red_flags for rf in SAFETY_RED_FLAGS["stroke"])
    acs_hits = any(rf in red_flags for rf in SAFETY_RED_FLAGS["acs"])
    if stroke_hits or acs_hits:
        plan["urgency"] = "call-emergency"
        do_now = plan.setdefault("do_now", [])
        if stroke_hits and not any("stroke" in x.lower() for x in do_now):
            do_now.append("Seek emergency stroke evaluation immediately (call emergency services).")
        if acs_hits and not any("emergency" in x.lower() for x in do_now):
            do_now.append("Call emergency services immediately; possible acute coronary syndrome.")

