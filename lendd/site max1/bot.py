import asyncio
import json
import os
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import Message
from aiogram.enums import ParseMode
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from aiogram.client.default import DefaultBotProperties

load_dotenv()
API_TOKEN = os.environ.get("BOT_TOKEN")
SECRET_KEY = os.environ.get("SECRET_KEY", "changeme")
if not API_TOKEN:
    raise RuntimeError("BOT_TOKEN не найден в переменных окружения. Добавьте его в .env файл или окружение.")
USERS_FILE = "users.json"

bot = Bot(
    token=API_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)
dp = Dispatcher()

# --- FastAPI сервер для приёма данных от backend ---
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/broadcast")
async def broadcast(request: Request):
    data = await request.json()
    if data.get("secret") != SECRET_KEY:
        return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
    text = data.get("text")
    if not text:
        return JSONResponse({"ok": False, "error": "No text"}, status_code=400)
    await broadcast_to_all(text)
    return {"ok": True}

# --- Хелперы для работы с пользователями ---
def load_users():
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    except Exception:
        return set()

def save_users(users):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(list(users), f)

# --- Хендлеры ---
@dp.message(CommandStart())
async def cmd_start(message: Message):
    if message.from_user and message.from_user.id is not None:
        user_id = message.from_user.id
        users = load_users()
        users.add(user_id)
        save_users(users)
        await message.answer("Вы подписаны на уведомления!")
    else:
        await message.answer("Ошибка: не удалось определить ваш user_id.")

# --- Функция рассылки ---
async def broadcast_to_all(text: str):
    users = load_users()
    tasks = [bot.send_message(user_id, text) for user_id in users]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    for user_id, result in zip(users, results):
        if isinstance(result, Exception):
            print(f"Не удалось отправить {user_id}: {result}")

# --- Интеграция aiogram с FastAPI ---
@app.on_event("startup")
async def on_startup():
    asyncio.create_task(dp.start_polling(bot))

# Запуск только через: uvicorn bot:app --host 0.0.0.0 --port 8080 