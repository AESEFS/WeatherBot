import os
import requests
from datetime import datetime, timedelta
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
from dotenv import load_dotenv

# Загрузка переменных окружения из .env файла
load_dotenv()

# Доступ к API ключам
WEATHER_API_KEY = os.getenv('OPENWEATHER_API_KEY')
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

DAYS_OF_WEEK_RU = {
    'Monday': 'Понедельник',
    'Tuesday': 'Вторник',
    'Wednesday': 'Среда',
    'Thursday': 'Четверг',
    'Friday': 'Пятница',
    'Saturday': 'Суббота',
    'Sunday': 'Воскресенье'
}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Привет! Отправьте название города, чтобы увидеть прогноз погоды на неделю.")


async def weekly_weather_forecast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    city_name = update.message.text.strip()

    # Запрашиваем прогноз погоды на неделю по городу используя OpenWeatherMap API
    try:
        response = requests.get(
            f'https://api.openweathermap.org/data/2.5/forecast?q={city_name}&units=metric&lang=ru&appid={WEATHER_API_KEY}'
        )

        if response.status_code != 200:
            error_msg = response.json().get('message', '').lower()
            if 'city not found' in error_msg:
                raise Exception("Город не найден.")
            else:
                raise Exception(f"Ошибка при получении данных: {error_msg}")

        data = response.json()

        # Создаем полный набор дат на неделю вперёд
        today = datetime.now()
        week_dates = [(today + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(7)]

        forecast_list = []
        for date in week_dates:
            day_data = next((item for item in data["list"] if item["dt_txt"].startswith(date)), None)
            if not day_data:
                continue

            temp_celsius = round(float(day_data["main"]["temp"]), 1)
            description = day_data["weather"][0]["description"]

            # Преобразование английского дня недели в русский
            date_obj = datetime.strptime(date, '%Y-%m-%d')
            day_eng = date_obj.strftime('%A')
            day_rus = DAYS_OF_WEEK_RU.get(day_eng, '')

            forecast_list.append({
                "date": f'{day_rus} {date_obj.day}.{date_obj.month}',
                "temp": temp_celsius,
                "desc": description.capitalize(),
            })

        max_date_len = max(len(f["date"]) for f in forecast_list)
        formatted_forecast = [
            f'- {f["date"]:<{max_date_len}} |  {f["temp"]:+3.1f} °C |  {f["desc"]}'
            for f in forecast_list
        ]

        message = "Прогноз погоды на неделю:\n\n" + '\n'.join(formatted_forecast)

        await update.message.reply_text(message)

    except Exception as e:
        await update.message.reply_text(f" {str(e)}")


def main():
    application = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    # Обработчики команд
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, weekly_weather_forecast))

    # Запускаем бота
    application.run_polling()


if __name__ == '__main__':
    main()
