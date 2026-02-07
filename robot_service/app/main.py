from fastapi import FastAPI
from app.api.commands import router as robot_router
from app.api.worker import robot_worker


app = FastAPI(
    title="Robot Control Service",
    version="0.1.0"
)

app.include_router(robot_router)

@app.on_event("startup")
def on_startup():
    robot_worker.start()