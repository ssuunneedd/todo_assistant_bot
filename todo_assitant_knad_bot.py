import telebot
from telebot.async_telebot import AsyncTeleBot
from google.colab import userdata
import requests
import json
import os
import asyncio
import time
import xmltodict
import hashlib
from collections import Counter

BOT_TOKEN = userdata.get("BOT_TOKEN")
bot = AsyncTeleBot(BOT_TOKEN)

if not os.path.exists("data.json"):
    with open("data.json", "w") as f:
        json.dump({
            "users": {},
            "stats": {
                "users": [],
                "commands": {},
                "start_time": time.time()
            }
        }, f)

async def load_data():
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, lambda: json.load(open("data.json", "r")))

async def save_data(data):
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, lambda: json.dump(data, open("data.json", "w")))


@bot.message_handler(commands=['start'])
async def start(message):
    data = await load_data()
    cmd = message.text.split()[0]
    data["stats"]["commands"][cmd] = data["stats"]["commands"].get(cmd, 0) + 1
    await save_data(data)

    user_id = str(message.from_user.id)
    if user_id not in data["users"]:
        data["users"][user_id] = {"todo": []}
        data["stats"]["users"].append(user_id)
        await save_data(data)
    await bot.reply_to(message, "Привет! Это бот УниПомощник. Напиши /help, чтобы увидеть список команд")


@bot.message_handler(commands=['help'])
async def help_cmd(message):
    data = await load_data()
    cmd = message.text.split()[0]
    data["stats"]["commands"][cmd] = data["stats"]["commands"].get(cmd, 0) + 1
  
    text = (
        "Команды:\n"
        "/todo add <текст> - добавить задачу\n"
        "/todo list - показать список задач\n"
        "/todo done <номер> - отметить задачу выполненной\n"
        "/weather <город> - узнать погоду\n"
        "/rate <BASE> <SYM1,SYM2,...> - узнать курс валют\n"
        "/fileinfo - обработать файл\n"
        "/stats - служебная команда"
    )

    await bot.reply_to(message, text)
    await save_data(data)


@bot.message_handler(commands=['todo'])
async def todo(message):
    data = await load_data()
    cmd = message.text.split()[0]
    data["stats"]["commands"][cmd] = data["stats"]["commands"].get(cmd, 0) + 1
    
    user_id = str(message.from_user.id)
    todo_request = message.text.split(maxsplit=2)

    if len(todo_request) < 2:
        await bot.reply_to(message, "Используй /todo add <текст> или /todo list или /todo done <номер>")
        return

    if todo_request[1] == "add" and len(todo_request) == 3:
        task_text = todo_request[2]
        data["users"][user_id]["todo"].append({"text": task_text, "done": False})
        task_id = len(data["users"][user_id]["todo"])
        await bot.reply_to(message, f"Под номером {task_id} добавлена задача: {task_text}")

    elif todo_request[1] == "list":
        tasks = data["users"][user_id]["todo"]
        if not tasks:
            await bot.reply_to(message, "У тебя пока нет задач")
        else:
            text = ""
            for i, task in enumerate(tasks):
                status = ""
                if task["done"]:
                    status = "✅"
                text += f"{i + 1}. {task['text']} {status}\n"
            await bot.reply_to(message, text)

    elif todo_request[1] == "done" and len(todo_request) == 3:
        task_id = int(todo_request[2])
        if 0 < task_id <= len(data["users"][user_id]["todo"]):
            data["users"][user_id]["todo"][task_id - 1]["done"] = True
            await bot.reply_to(message, "Отмечено как выполнено ✅")
        else:
            await bot.reply_to(message, "Такой задачи нет")

    else:
        await bot.reply_to(message, "Неправильный формат команды")

    await save_data(data)

@bot.message_handler(commands=['weather'])
async def weather(message):
    data = await load_data()
    cmd = message.text.split()[0]
    data["stats"]["commands"][cmd] = data["stats"]["commands"].get(cmd, 0) + 1
    
    city_request = message.text.split(maxsplit=1)
    if len(city_request) < 2:
        await bot.reply_to(message, "Напиши: /weather <город>")
        return

    city = city_request[1]
    api_key = "a646e853d7b6f5ce8128a566b3fd70af"
    url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric&lang=ru"

    max_retries = 5
    for i in range(max_retries):
        try:
            response = requests.get(url, timeout=5)
            response.raise_for_status()
            weather_data = response.json()

            if weather_data.get("cod") != 200:
                await bot.reply_to(message, "Ваш город не найден")
                return

            temp = weather_data["main"]["temp"]
            humidity = weather_data["main"]["humidity"]
            wind = weather_data["wind"]["speed"]
            description = weather_data["weather"][0]["description"]

            text = (
                f"Погода в {city}:\n"
                f"Температура: {temp}°C\n"
                f"Влажность: {humidity}%\n"
                f"Скорость ветра: {wind} м/с\n"
                f"Описание: {description}"
            )
            await bot.reply_to(message, text)
            return 

        except:
            if i >= max_retries - 1:
              await bot.reply_to(message, "Ошибка сети, попробуй позже")

    await save_data(data)


@bot.message_handler(commands=['rate'])
async def rate(message):
    data = await load_data()
    cmd = message.text.split()[0]
    data["stats"]["commands"][cmd] = data["stats"]["commands"].get(cmd, 0) + 1

    parts = message.text.split()
    if len(parts) != 3:
        await bot.reply_to(message, "Используй /rate <BASE> <SYM1,SYM2,...>")
        return

    base = parts[1]
    syms = [s for s in parts[2].split(",")]

    url = "https://www.cbr.ru/scripts/XML_daily.asp"

    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()

        data = xmltodict.parse(response.content)
        vals = {i["CharCode"]: {"Value": float(i["Value"].replace(",", ".")), "Nominal": int(i["Nominal"])} for i in data["ValCurs"]["Valute"]}

       
        if base == "RUB":
            base_rate = 1.0
        elif base in vals:
            base_rate = vals[base]["Value"]
        else:
            await bot.reply_to(message, f"Валюта {base} не найдена")
            return

        text = f"Курсы относительно {base}:\n"
        for sym in syms:
            if sym == "RUB":
                rate = 1.0 / base_rate
            elif sym in vals:
                rate = vals[sym]["Value"] / base_rate
            else:
                text += f"Валюта {sym} не найдена\n"
                continue
            text += f"{sym}: {rate:.4f}\n"

        await bot.reply_to(message, text)

    except:
        await bot.reply_to(message, "Ошибка при получении курса валют")
    
    await save_data(data)


@bot.message_handler(content_types=['document'])
async def getfileinfo(message):
    file_info = await bot.get_file(message.document.file_id)
    file_name = message.document.file_name
    file_size = message.document.file_size
    file_data = await bot.download_file(file_info.file_path)
    sha256 = hashlib.sha256(file_data).hexdigest()

    text = (
        f"Имя: {file_name}\n"
        f"Размер: {file_size / 1024:.4f} КБ\n"
        f"SHA-256: {sha256}"
    )

    await bot.reply_to(message, text)


@bot.message_handler(commands=['fileinfo'])
async def fileinfo(message):
    data = await load_data()
    cmd = message.text.split()[0]
    data["stats"]["commands"][cmd] = data["stats"]["commands"].get(cmd, 0) + 1

    await bot.reply_to(message, "Отправь файл:")
    await save_data(data)


@bot.message_handler(commands=['stats'])
async def stats(message):
    data = await load_data()
    cmd = message.text.split()[0]
    data["stats"]["commands"][cmd] = data["stats"]["commands"].get(cmd, 0) + 1

    data = await load_data()

    uptime = time.time() - data["stats"]["start_time"]
    users = len(data["stats"]["users"])
    commands_counter = Counter(data["stats"]["commands"])
    file_size = os.path.getsize("data.json") / 1024.0

    text = (
        f"Статистика бота:\n"
        f"Аптайм: {round(uptime)} сек\n"
        f"Число ользователей: {users}\n"
        f"Размер файла хранения: {file_size:.4f} КБ\n\n"
        f"Команды:\n"
    )

    for cmd, count in commands_counter.items():
        text += f"{cmd}: {count} раз(а)\n"

    await bot.reply_to(message, text)
    await save_data(data)


await bot.polling()