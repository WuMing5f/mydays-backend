"""目标 & 任务 & 事件 & 反思 CRUD"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import date, timedelta
import json

from utils.db import get_db
from models.goal import Goal, Milestone
from models.task import DailyTask, DayRecord, ScheduleEvent

router = APIRouter(prefix="/api", tags=["data"])


# ===== 目标 =====

class GoalCreate(BaseModel):
    title: str
    description: str = ""
    why: str = ""
    success_criteria: str = ""
    target_date: str = ""
    phase: str = ""
    is_ongoing: bool = False


@router.get("/goals")
def list_goals(limit: int = 50, db: Session = Depends(get_db)):
    goals = db.query(Goal).order_by(Goal.sort_order).limit(limit).all()
    return [{
        "id": g.id, "title": g.title, "description": g.description,
        "why": g.why, "success_criteria": g.success_criteria,
        "target_date": g.target_date, "phase": g.phase,
        "progress": g.progress, "health": g.health,
        "is_ongoing": g.is_ongoing,
        "milestones": [{"id": m.id, "title": m.title, "caption": m.caption, "completed": m.completed}
                        for m in g.milestones],
    } for g in goals]


@router.post("/goals")
def create_goal(g: GoalCreate, db: Session = Depends(get_db)):
    goal = Goal(**g.model_dump())
    db.add(goal)
    db.commit()
    return {"id": goal.id}


# ===== 任务 =====

class TaskCreate(BaseModel):
    title: str
    goal_id: Optional[str] = None
    note: str = ""
    is_essential: bool = False
    planned_date: str = ""  # 空字符串 = 默认今天，由 create_task 处理


class TaskUpdate(BaseModel):
    status: Optional[str] = None  # open/partial/done/deferred


@router.get("/tasks")
def list_tasks(date_str: str = "", db: Session = Depends(get_db)):
    target = date.fromisoformat(date_str) if date_str else date.today()
    tasks = db.query(DailyTask).filter(DailyTask.planned_date == target).order_by(DailyTask.sort_order).limit(100).all()
    return [{
        "id": t.id, "title": t.title, "goal_id": t.goal_id, "note": t.note,
        "status": t.status, "is_essential": t.is_essential,
        "planned_date": str(t.planned_date), "sort_order": t.sort_order,
    } for t in tasks]


@router.post("/tasks")
def create_task(t: TaskCreate, db: Session = Depends(get_db)):
    task_data = t.model_dump()
    planned = task_data.get("planned_date", "")
    task_data["planned_date"] = date.fromisoformat(planned) if planned else date.today()
    task = DailyTask(**task_data)
    db.add(task)
    db.commit()
    return {"id": task.id}


@router.patch("/tasks/{task_id}")
def update_task(task_id: str, t: TaskUpdate, db: Session = Depends(get_db)):
    task = db.query(DailyTask).filter(DailyTask.id == task_id).first()
    if not task:
        return {"error": "not found"}
    if t.status:
        task.status = t.status
    db.commit()
    return {"ok": True}


# ===== 日记录 =====

@router.get("/day-records")
def list_day_records(db: Session = Depends(get_db)):
    records = db.query(DayRecord).order_by(DayRecord.day.desc()).limit(30).all()
    import json
    return [{
        "id": r.id, "day": str(r.day), "completion": r.completion,
        "reflected": r.reflected, "reflection_text": r.reflection_text,
        "goal_ids": json.loads(r.goal_ids) if r.goal_ids else [],
    } for r in records]


@router.post("/day-records")
def create_day_record(day_str: str = "", db: Session = Depends(get_db)):
    import json
    target_date = date.fromisoformat(day_str) if day_str else date.today()
    # 检查是否已存在
    existing = db.query(DayRecord).filter(DayRecord.day == target_date).first()
    if existing:
        return {"id": existing.id, "completion": existing.completion, "note": "already exists"}
    # 计算当日完成度
    tasks = db.query(DailyTask).filter(DailyTask.planned_date == target_date).all()
    done = sum(1 for t in tasks if t.status == "done")
    partial = sum(1 for t in tasks if t.status == "partial")
    total = len(tasks)
    completion = (done + partial * 0.5) / total if total > 0 else 0
    goal_ids = list(set(t.goal_id for t in tasks if t.goal_id))

    record = DayRecord(
        day=target_date,
        completion=round(completion, 2),
        goal_ids=json.dumps(goal_ids, ensure_ascii=False),
    )
    db.add(record)
    db.commit()
    return {"id": record.id, "completion": record.completion}


# ===== 日程事件 =====

class EventCreate(BaseModel):
    title: str
    time_str: str  # "10:00"
    duration_min: int = 30
    recurring_rule: str = ""


@router.get("/events")
def list_events(db: Session = Depends(get_db)):
    events = db.query(ScheduleEvent).filter(ScheduleEvent.is_active == True).order_by(ScheduleEvent.sort_order).limit(20).all()
    return [{"id": e.id, "title": e.title, "time_str": e.time_str,
             "duration_min": e.duration_min, "recurring_rule": e.recurring_rule} for e in events]


@router.post("/events")
def create_event(ev: EventCreate, db: Session = Depends(get_db)):
    event = ScheduleEvent(**ev.model_dump())
    db.add(event)
    db.commit()
    return {"id": event.id}


@router.delete("/events/{event_id}")
def delete_event(event_id: str, db: Session = Depends(get_db)):
    event = db.query(ScheduleEvent).filter(ScheduleEvent.id == event_id).first()
    if event:
        event.is_active = False
        db.commit()
    return {"ok": True}


# ===== 反思 & 周报 =====

class ReflectionUpdate(BaseModel):
    reflection_text: str = ""
    reflected: bool = True


@router.patch("/day-records/{record_id}")
def update_day_record(record_id: str, body: ReflectionUpdate, db: Session = Depends(get_db)):
    record = db.query(DayRecord).filter(DayRecord.id == record_id).first()
    if not record:
        return {"error": "not found"}
    record.reflection_text = body.reflection_text
    record.reflected = body.reflected
    db.commit()
    return {"ok": True}


@router.get("/weekly-summary")
def weekly_summary(db: Session = Depends(get_db)):
    """返回近7天的汇总数据，供周报使用"""
    today = date.today()
    week_ago = today - timedelta(days=7)
    records = db.query(DayRecord).filter(
        DayRecord.day >= week_ago, DayRecord.day <= today
    ).order_by(DayRecord.day).all()

    days_data = [{
        "day": str(r.day), "completion": r.completion, "reflected": r.reflected,
        "reflection_text": r.reflection_text,
        "goal_ids": json.loads(r.goal_ids) if r.goal_ids else [],
    } for r in records]

    avg_completion = round(sum(r.completion for r in records) / len(records), 2) if records else 0
    reflected_count = sum(1 for r in records if r.reflected)

    return {
        "days": days_data,
        "avg_completion": avg_completion,
        "reflected_count": reflected_count,
        "total_days": len(records),
    }
