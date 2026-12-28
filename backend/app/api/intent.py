"""意图分类调试接口：调用路由器返回标准化意图类别。"""

from fastapi import APIRouter
from pydantic import BaseModel

from app.router.intent_router import classify

router = APIRouter(prefix="/api/intent", tags=["intent"])


class IntentRequest(BaseModel):
    text: str


@router.post("")
def classify_intent(payload: IntentRequest):
    return classify(payload.text)
