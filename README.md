# KUNTEYNIR HUB (Retro Desktop 98 / XP)

Локальный ретро-десктоп и медиа-хаб на **FastAPI + WebSockets + Web Audio API**.

## Возможности
- **Winamp 2.91** с живым эквалайзером и FX-микшером (Speed/Pitch, Bass, Overdrive, Echo, Reverb, Lo-Fi Radio)
- Загрузка MP3 с диска и скачивание аудио по ссылкам через `yt-dlp`
- **Драм-машина AKAI MPC-98** с 9 пэдами (клавиши `QWE/ASD/ZXC`) и 16-шаговым секвенсором
- **Чат ICQ 2002a** на базе `SQLite` и `WebSockets` со звуком «О-о!» и синхронизацией треков между пользователями
- **Диспетчер задач 98** с мониторингом CPU/RAM и таймером выключения ПК
- Переключение тем оформления (**Denon Antique**, **Windows 98**, **Windows XP**) и эффект **CRT-монитора**

## Как запустить у себя
1. Скачайте репозиторий или клонируйте его:
   `git clone https://github.com`
2. Установите зависимости:
   `pip install -r requirements.txt`
3. Запустите сервер:
   `python -m uvicorn app:app --host 0.0.0.0 --port 8000`
4. Откройте в браузере `http://localhost:8000`
