import os
from datetime import datetime, timedelta, timezone

import jwt
import psycopg
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash

from database import get_db, init_db, to_task
from schemas import TaskCreate, UserCreate

load_dotenv()

app = FastAPI()
init_db()
SECRET_KEY = os.environ["SECRET_KEY"]
security = HTTPBearer()
password_hash = PasswordHash.recommended()


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(
            credentials.credentials, SECRET_KEY, algorithms=["HS256"]
        )
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return int(payload["sub"])


# ---------- general ----------
@app.get("/health")
def health():
    return {"status": "ok"}


# ---------- users ----------
@app.post("/signup", status_code=201)
def signup(user: UserCreate):
    hashed = password_hash.hash(user.password)
    db = get_db()
    try:
        cursor = db.execute(
            "INSERT INTO users (username, password_hash) VALUES (%s, %s) RETURNING id",
            (user.username, hashed),
        )
        new_id = cursor.fetchone()["id"]
        db.commit()
    except psycopg.IntegrityError:
        raise HTTPException(status_code=409, detail="Username already taken")
    finally:
        db.close()
    return {"id": new_id, "username": user.username}


@app.post("/login")
def login(user: UserCreate):
    db = get_db()
    row = db.execute(
        "SELECT * FROM users WHERE username = %s", (user.username,)
    ).fetchone()
    db.close()
    if row is None or not password_hash.verify(user.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Wrong username or password")
    payload = {
        "sub": str(row["id"]),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}


@app.get("/me")
def me(user_id: int = Depends(get_current_user)):
    return {"user_id": user_id}


# ---------- tasks ----------
@app.get("/tasks")
def get_tasks(user_id: int = Depends(get_current_user)):
    db = get_db()
    rows = db.execute("SELECT * FROM tasks WHERE user_id = %s", (user_id,)).fetchall()
    db.close()
    return [to_task(row) for row in rows]


@app.get("/tasks/{task_id}")
def get_task(task_id: int, user_id: int = Depends(get_current_user)):
    db = get_db()
    row = db.execute(
        "SELECT * FROM tasks WHERE id = %s AND user_id = %s", (task_id, user_id)
    ).fetchone()
    db.close()
    if row is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return to_task(row)


@app.post("/tasks", status_code=201)
def create_task(task: TaskCreate, user_id: int = Depends(get_current_user)):
    db = get_db()
    cursor = db.execute(
        "INSERT INTO tasks (title, done, user_id) VALUES (%s, %s, %s) RETURNING id",
        (task.title, task.done, user_id),
    )
    new_id = cursor.fetchone()["id"]
    db.commit()
    db.close()
    return {"id": new_id, "title": task.title, "done": task.done}


@app.put("/tasks/{task_id}")
def update_task(
    task_id: int, task: TaskCreate, user_id: int = Depends(get_current_user)
):
    db = get_db()
    cursor = db.execute(
        "UPDATE tasks SET title = %s, done = %s WHERE id = %s AND user_id = %s",
        (task.title, task.done, task_id, user_id),
    )
    db.commit()
    db.close()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"id": task_id, "title": task.title, "done": task.done}


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, user_id: int = Depends(get_current_user)):
    db = get_db()
    cursor = db.execute(
        "DELETE FROM tasks WHERE id = %s AND user_id = %s", (task_id, user_id)
    )
    db.commit()
    db.close()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Task not found")