from fastapi import FastAPI
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, declarative_base
import time

DATABASE_URL = "sqlite:///./ekox.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

app = FastAPI()

# ========== DATABASE MODEL ==========

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(String, unique=True)
    username = Column(String)
    balance = Column(Integer, default=0)
    weekly = Column(Integer, default=0)
    referals = Column(Integer, default=0)

Base.metadata.create_all(bind=engine)

# ========== REGISTER USER ==========

@app.post("/register")
def register(data: dict):
    db = SessionLocal()
    user = db.query(User).filter_by(telegram_id=data["telegram_id"]).first()

    if not user:
        user = User(
            telegram_id=data["telegram_id"],
            username=data.get("username",""),
            balance=0,
            weekly=0
        )
        db.add(user)
        db.commit()

    return {"balance": user.balance, "weekly": user.weekly}

# ========== TAP SYSTEM (ANTI CHEAT) ==========

last_tap = {}

@app.post("/tap")
def tap(data: dict):
    db = SessionLocal()
    user = db.query(User).filter_by(telegram_id=data["telegram_id"]).first()

    if not user:
        return {"error": "User not found"}

    now = time.time()

    # anti cheat: 0.2 sekunddan tez bo‘lmasin
    if data["telegram_id"] in last_tap:
        if now - last_tap[data["telegram_id"]] < 0.2:
            return {"error": "Too fast"}

    last_tap[data["telegram_id"]] = now

    user.balance += 1
    user.weekly += 1
    db.commit()

    return {"balance": user.balance}

# ========== LEADERBOARD ==========

@app.get("/leaderboard")
def leaderboard():
    db = SessionLocal()
    top = db.query(User).order_by(User.weekly.desc()).limit(10).all()

    return [
        {"username": u.username, "weekly": u.weekly}
        for u in top
    ]

# ========== WITHDRAW REQUEST ==========

@app.post("/withdraw")
def withdraw(data: dict):
    db = SessionLocal()
    user = db.query(User).filter_by(telegram_id=data["telegram_id"]).first()

    if user.balance < data["amount"]:
        return {"error": "Not enough balance"}

    user.balance -= data["amount"]
    db.commit()

    return {"status": "Withdraw requested"}