import os
import httpx
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse, FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import logging
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Получаем URL домена из переменных окружения
DOMAIN_URL = os.getenv('DOMAIN_URL', 'http://localhost:8000')
BOT_PORT = os.getenv('BOT_PORT', '8001')
BOT_API_URL = f"http://localhost:{BOT_PORT}/broadcast"
SECRET_KEY = os.getenv('SECRET_KEY', 'your_secret_key')

app = FastAPI()

# Разрешаем запросы с фронта
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Монтируем статические файлы
current_dir = os.path.dirname(os.path.abspath(__file__))
app.mount("/static", StaticFiles(directory=current_dir), name="static")

class FormData(BaseModel):
    name: str
    passport: str
    card: str

@app.get("/")
async def root():
    """Корневой маршрут, возвращает index.html"""
    return FileResponse(os.path.join(current_dir, "index.html"))

@app.get("/domain")
async def get_domain():
    """Эндпоинт для получения текущего домена"""
    return {"domain": DOMAIN_URL}

@app.post("/submit")
async def submit_form(data: FormData):
    logger.info(f"Получены данные формы: {data}")
    
    # Формируем текст для Telegram
    text = (
        f"<b>Новая заявка с сайта {DOMAIN_URL}</b>\n"
        f"<b>ФИО:</b> {data.name}\n"
        f"<b>Паспорт:</b> {data.passport}\n"
        f"<b>Карта:</b> {data.card}"
    )
    
    # Отправляем в Telegram-бот
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(BOT_API_URL, json={"secret": SECRET_KEY, "text": text})
            resp.raise_for_status()
            logger.info("Данные успешно отправлены в Telegram-бот")
        except Exception as e:
            logger.error(f"Ошибка отправки в Telegram-бот: {e}")
            return JSONResponse(
                {"ok": False, "error": str(e)}, 
                status_code=500
            )
    
    return JSONResponse(
        {"ok": True, "message": "Данные успешно отправлены в Telegram"}, 
        status_code=status.HTTP_200_OK
    )

# Обработка остальных статических файлов
@app.get("/{file_path:path}")
async def serve_static(file_path: str):
    """Обработка всех остальных статических файлов"""
    file_location = os.path.join(current_dir, file_path)
    if os.path.isfile(file_location):
        return FileResponse(file_location)
    return JSONResponse({"error": "File not found"}, status_code=404)

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv('BACKEND_PORT', '8000'))
    logger.info(f"Запуск сервера на порту {port}")
    logger.info(f"Используется домен: {DOMAIN_URL}")
    uvicorn.run(app, host="0.0.0.0", port=port) 