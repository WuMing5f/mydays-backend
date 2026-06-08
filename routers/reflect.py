"""AI 反思 & 周报生成"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import date, timedelta
import json

from utils.db import get_db
from models.task import DailyTask, DayRecord
from services.llm import ask_llm

router = APIRouter(prefix="/api", tags=["reflect"])

REFLECT_SYSTEM = """你是时间管理教练，帮用户回顾今天/本周的表现。

## 你的风格
- 温暖但不矫情，直接但不冰冷
- 先肯定完成的事，再指出可以改进的地方
- 给1-2条具体可执行的建议

## 输出格式（JSON）
{
  "summary": "一句话总结",
  "what_worked": "今天做得好的地方（1-2句）",
  "what_slipped": "可以改进的地方（1-2句）",
  "suggestion": "明天/下周的具体建议",
  "encouragement": "一句鼓励"
}

用中文输出。"""


class ReflectRequest(BaseModel):
    type: str = "daily"  # daily / weekly


@router.post("/reflect")
async def generate_reflection(req: ReflectRequest, db: Session = Depends(get_db)):
    today = date.today()

    if req.type == "weekly":
        start = today - timedelta(days=7)
    else:
        start = today

    # 获取数据
    tasks = db.query(DailyTask).filter(
        DailyTask.planned_date >= start, DailyTask.planned_date <= today
    ).all()

    records = db.query(DayRecord).filter(
        DayRecord.day >= start, DayRecord.day <= today
    ).all()

    done = sum(1 for t in tasks if t.status == "done")
    partial = sum(1 for t in tasks if t.status == "partial")
    total = len(tasks)
    avg_completion = round(sum(r.completion for r in records) / len(records), 2) if records else 0

    context = {
        "period": f"{start} ~ {today}",
        "tasks_total": total,
        "tasks_done": done,
        "tasks_partial": partial,
        "avg_daily_completion": avg_completion,
        "days_reflected": sum(1 for r in records if r.reflected),
        "reflections": [r.reflection_text for r in records if r.reflection_text],
    }

    user_prompt = f"以下是{'本周' if req.type == 'weekly' else '今天'}的数据：\n{json.dumps(context, ensure_ascii=False, indent=2)}\n\n请生成{'周' if req.type == 'weekly' else '日'}反思。"

    result = await ask_llm(REFLECT_SYSTEM, user_prompt, temperature=0.6, max_tokens=1500)
    content = result.get("content", "")
    parsed = None
    if content:
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            parsed = {"summary": content}

    return {
        "success": bool(parsed),
        "data": parsed or {},
        "tokens_used": result.get("tokens_used", 0),
        "error": result.get("error"),
    }
