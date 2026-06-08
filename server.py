"""MyDays 后端入口"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# 确保表导入顺序（外键依赖）
import models.user   # noqa: F401  — 最先，被 goal/task 外键引用
import models.goal   # noqa: F401  — 被 task 外键引用
import models.task   # noqa: F401

from utils.db import init_db
from routers import plan, goals, reflect

app = FastAPI(title="MyDays API", version="0.1.0")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

app.include_router(plan.router)
app.include_router(goals.router)
app.include_router(reflect.router)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "mydays"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8889)
