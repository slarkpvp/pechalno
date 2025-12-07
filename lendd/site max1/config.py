import os

# Порты для сервисов
BACKEND_PORT = 8000
BOT_PORT = 8001
 
# URL для ngrok (будет заполняться автоматически)
NGROK_URL = os.getenv('NGROK_URL', '') 