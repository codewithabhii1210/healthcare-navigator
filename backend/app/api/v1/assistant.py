from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.ml.intent.classifier import intent_classifier
from app.models.facility import Specialty, Service
from app.services import mongo_store

router = APIRouter(prefix="/assistant", tags=["assistant"])


class ChatMessage(BaseModel):
    role: str  # 'user' | 'assistant'
    content: str


class ChatRequest(BaseModel):
    message: str
    language: str = "en"  # 'en' | 'hi'
    history: List[ChatMessage] = []
    # Optional client session id — when present the turn is persisted to the
    # MongoDB secondary store so the conversation survives a page reload.
    session_id: Optional[str] = Field(default=None, max_length=64)


class ChatResponse(BaseModel):
    reply: str
    intent: str
    is_emergency: bool
    needs_clarification: bool
    confidence: float
    suggested_specialty_code: Optional[str] = None
    suggested_specialty_name: Optional[str] = None
    suggested_service_code: Optional[str] = None
    action_button_label: Optional[str] = None
    action_filter: Optional[Dict[str, Any]] = None


@router.post("/chat", response_model=ChatResponse)
def clinical_assistant_chat(req: ChatRequest, db: Session = Depends(get_db)):
    msg = req.message.strip()
    is_hi = req.language == "hi" or any("\u0900" <= c <= "\u097f" for c in msg)

    intent, specialty_code, service_code, confidence, is_emergency = intent_classifier.predict(msg)

    # 1. EMERGENCY ESCALATION
    if is_emergency:
        reply = (
            "⚠️ यह स्थिति गंभीर या आपातकालीन लग सकती है। कृपया सामान्य परामर्श का इंतज़ार न करें। "
            "तुरंत राष्ट्रीय आपातकालीन नंबर 112 या एम्बुलेंस सेवा 108 पर कॉल करें, या तुरंत निकटतम 24x7 आपातकालीन अस्पताल जाएं।"
            if is_hi
            else "⚠️ This symptom may indicate a medical emergency. Please do not wait for an online estimate or routine appointment. "
            "Immediately call 112 (National Emergency) or 108 (Ambulance), or proceed directly to the nearest 24x7 emergency hospital."
        )
        resp = ChatResponse(
            reply=reply,
            intent="emergency",
            is_emergency=True,
            needs_clarification=False,
            confidence=1.0,
            action_button_label="Open Emergency Care Nearby / आपातकालीन केंद्र देखें",
            action_filter={"emergency_only": True},
        )
        _persist_turn(req, resp)
        return resp

    # 2. UNCLEAR INPUT
    if intent == "unclear" or (not specialty_code and intent != "general_health"):
        reply = (
            "मैं सही विशेषज्ञ का सुझाव देने के लिए थोड़ी और जानकारी चाहता हूँ। "
            "क्या आप घुटने/हड्डी के दर्द, आँखों की जांच (मोतियाबिंद), या किसी टेस्ट (एमआरआई/सीबीसी) के बारे में पूछ रहे हैं?"
            if is_hi
            else "To suggest the most appropriate specialist, could you clarify your primary concern? "
            "For example: knee/joint pain, vision/cataract checkup, or a diagnostic test (MRI/blood work)?"
        )
        resp = ChatResponse(
            reply=reply,
            intent="unclear",
            is_emergency=False,
            needs_clarification=True,
            confidence=confidence,
        )
        _persist_turn(req, resp)
        return resp

    # 3. GROUNDED GUIDANCE WITH SPECIALIST SUGGESTION
    spec = db.query(Specialty).filter(Specialty.code == specialty_code).first() if specialty_code else None
    svc = db.query(Service).filter(Service.code == service_code).first() if service_code else None

    spec_name = (spec.name_hi if is_hi else spec.name_en) if spec else "Specialist"

    if intent == "cost_inquiry" and svc:
        reply = (
            f"भोपाल के अस्पतालों में {svc.name_hi if is_hi else svc.name_en} के लिए सामान्य पैकेज और दरें उपलब्ध हैं। "
            f"अस्पताल के वर्ग और कमरे की श्रेणी के अनुसार दरों की तुलना करने के लिए नीचे दिए गए बटन पर क्लिक करें। "
            f"(नोट: यह केवल जानकारी है, कोई औपचारिक निदान या प्रिस्क्रिप्शन नहीं।)"
            if is_hi
            else f"Indicative verified package tariffs for {svc.name_en} are available across Bhopal facilities. "
            f"Click below to compare published hospital tariffs and check potential scheme coverage. "
            f"(Note: Informational guidance only; does not replace a clinical consultation.)"
        )
    else:
        reply = (
            f"आपके बताए अनुसार, परामर्श के लिए उपयुक्त विशेषता **{spec_name}** है। "
            f"आप भोपाल के उपलब्ध विशेषज्ञ डॉक्टरों और अस्पतालों की सूची देखकर परामर्श योजना बना सकते हैं। "
            f"(चिकित्सीय सलाह: यह सहायक केवल नेविगेशन मार्गदर्शन देता है, चिकित्सीय निदान नहीं करता।)"
            if is_hi
            else f"Based on what you described, the recommended specialty for an initial consultation is **{spec_name}**. "
            f"You can review available hospitals, check consultation fees, and plan your care in Bhopal. "
            f"(Clinical notice: Informational guidance only; not a formal clinical diagnosis or prescription.)"
        )

    btn_label = (
        f"भोपाल में {spec_name} अस्पताल देखें"
        if is_hi
        else f"Find {spec_name} Facilities in Bhopal"
    )

    resp = ChatResponse(
        reply=reply,
        intent=intent,
        is_emergency=False,
        needs_clarification=False,
        confidence=confidence,
        suggested_specialty_code=specialty_code,
        suggested_specialty_name=spec_name,
        suggested_service_code=service_code,
        action_button_label=btn_label,
        action_filter={"specialty_code": specialty_code, "service_code": service_code},
    )
    _persist_turn(req, resp)
    return resp


def _persist_turn(req: ChatRequest, resp: ChatResponse) -> None:
    """Best-effort write to the MongoDB secondary store (never raises)."""
    if not req.session_id:
        return
    mongo_store.save_chat_turn(
        session_id=req.session_id,
        user_message=req.message.strip(),
        assistant_reply=resp.reply,
        language=req.language,
        intent=resp.intent,
    )


class HistoryResponse(BaseModel):
    session_id: str
    messages: List[ChatMessage]
    store: str  # 'mongodb' | 'unavailable'


@router.get("/history/{session_id}", response_model=HistoryResponse)
def clinical_assistant_history(session_id: str):
    """Return the persisted chat history for a session.

    Honest degradation: when the MongoDB secondary store is not configured or
    unreachable, `store` is 'unavailable' and `messages` is empty — the API
    never fabricates a conversation.
    """
    if len(session_id) > 64:
        raise HTTPException(status_code=422, detail="session_id too long")
    messages = mongo_store.get_chat_history(session_id)
    status = mongo_store.chat_history_status()
    return HistoryResponse(
        session_id=session_id,
        messages=[ChatMessage(**m) for m in messages],
        store="mongodb" if status.get("connected") else "unavailable",
    )
