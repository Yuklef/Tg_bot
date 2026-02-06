from aiogram import Bot, Dispatcher
from aiogram.types import Message, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram import Router
from aiogram.filters import Command
import asyncio
from aiogram.fsm.state import State, StatesGroup
import aiohttp
from config import API_TOKEN, WEATHER_API_KEY
from datetime import datetime
import matplotlib.pyplot as plt

bot = Bot(token=API_TOKEN)

dp = Dispatcher()

router = Router()

@dp.message(Command("start"))
async def start(message: Message):
    await message.answer( "👋Привет! Я помогу тебе следить за питанием и водой.\n"
        "Для начала нужно настроить профиль — введи команду /set_profile\n"
        "Пример:\n"
        "Вес: 70\n"
        "Рост: 175\n"
        "Возраст: 23\n"
        "Активность: 40 минут\n"
        "Город: Moscow\n\n"
        "Укажите свой вес (кг) \n"
        "После этого ты сможешь:\n"
        "/log_food продукт — записать еду 🍎\n"
        "/log_water мл — записать воду 💧\n"
        "/log_workout тип минуты — записать тренировку 🏃‍♂️\n"
        "/check_progress — посмотреть прогресс за день 📊\n"
        "/water_plt и /food_plt — графики за сегодня"
                          )

users_data = {}
class Profile(StatesGroup):
    weight = State()
    height = State()
    age = State()
    activity_time = State()
    city = State()
    purpose = State()



@dp.message(Command("set_profile"))
async def set_profile(message: Message, state: FSMContext):
    await message.answer("Укажите свой вес (кг)")
    await state.set_state(Profile.weight)


@dp.message(Profile.weight)
async def weight(message: Message, state: FSMContext):
    await state.update_data(weight=message.text)
    await message.answer('Укажите ваш рост')
    await state.set_state(Profile.height)

@dp.message(Profile.height)
async def height(message: Message, state: FSMContext):
    await state.update_data(height=message.text)
    await message.answer('Укажите ваш возраст')
    await state.set_state(Profile.age)

@dp.message(Profile.age)
async def weight(message: Message, state: FSMContext):
    await state.update_data(age=message.text)
    await message.answer('Укажите вашу активность в день в минутах')
    await state.set_state(Profile.activity_time)

@dp.message(Profile.activity_time)
async def activity_time(message: Message, state: FSMContext):
    await state.update_data(activity_time=message.text)
    await message.answer("Укажите ваш город")
    await state.set_state(Profile.city)
@dp.message(Profile.city)
async def city(message: Message, state: FSMContext):
    await state.update_data(city=message.text)
    await state.set_state(Profile.purpose)
    data = await state.get_data()
    user_id = message.from_user.id
    users_data[user_id] = data
    users_data[user_id]['water'] = 0
    users_data[user_id]['food'] = 0
    users_data[user_id]["log_food"] = []
    users_data[user_id]["log_water"] = []
    users_data[user_id]["log_workout"] = []
    await state.clear()
    await message.answer("✅ Профиль сохранён")


async def Weather(user_id):
    async with aiohttp.ClientSession() as session:
        cities = users_data[user_id]["city"]
        try:
            async with session.get(f"http://api.openweathermap.org/data/2.5/weather?q={cities}&appid={WEATHER_API_KEY}&units=metric") as response:
                if response.status == 200:
                    data = await response.json()
                    return data['main']['temp']
        except:
            raise "Ошибка запроса"


async def Find_food(product_name):
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(f"https://world.openfoodfacts.org/cgi/search.pl?action=process&search_terms={product_name}&json=true") as response:
                if response.status == 200:
                    data = await response.json()
                    products = data["products"]
                    if products:
                        first_product = products[0]
                        return first_product['nutriments']['energy-kcal_100g']
        except:
            return "Ошибка запроса, попробуйте еще раз"


@dp.message(Command("log_food"))
async def log_food(message: Message):
    user_id = message.from_user.id
    product_name = message.text
    if len(product_name.split()) == 2 and isinstance(product_name.split()[1], str):
        kcal = await Find_food(product_name.split()[1])
        print(kcal)
        users_data[user_id]["log_food"].append(
            {"time": datetime.now().strftime("%H:%M"), "amount": kcal + users_data[user_id]["food"]})
        users_data[user_id]["food"] = kcal
        await message.answer(f"Записано {users_data[user_id]['food']} Ккал")
    else:
        await message.answer("Пожалуйста, введите сообщение в формате /log_food banana")


@dp.message(Command("log_water"))
async def log_water(message: Message):
    user_id = message.from_user.id
    message_user = message.text
    try:
        if len(message_user.split()) == 2:
            users_data[user_id]["log_water"].append(
                {"time": datetime.now().strftime("%H:%M"),
                 "amount": float(message_user.split()[1]) + users_data[user_id]["water"]})
            users_data[user_id]["water"] = float(message_user.split()[1])
            await message.answer(f"Записано {users_data[user_id]['water']} Мл")
        else:
            await message.answer("Пожалуйста, введите сообщение в формате /log_water 50")
    except:
        await message.answer("Пожалуйста, введите сообщение в формате /log_water 50")

@dp.message(Command("log_workout"))
async def log_workout(message: Message):
    try:
        user_id = message.from_user.id
        message_user = message.text
        if len(message_user.split()) == 3:
            kcal = float(message_user.split()[2]) * 10
            water = float(message_user.split()[2]) / 30 * 500
            users_data[user_id]['activity_time'] = float(users_data[user_id]['activity_time']) + float(message_user.split()[2])
            await message.answer(f"🏃‍♂️ {message_user.split()[1]} {message_user.split()[2]} минут — {kcal} ккал. Дополнительно: выпейте {water} мл воды.")
        else:
            await message.answer("Пожалуйста, введите сообщение в формате /log_workout бег 30")
    except:
        await message.answer("Пожалуйста, введите сообщение в формате /log_workout бег 30")


@dp.message(Command("check_progress"))
async def check_progress(message: Message):
    try:
        user_id = message.from_user.id
        print(users_data)
        if user_id not in users_data:
            await message.answer("Сначала заполни профиль: /set_profile")
            return
        weight = float(users_data[user_id]["weight"])
        height = float(users_data[user_id]["height"])
        age = float(users_data[user_id]["age"])
        workout = float(users_data[user_id]["activity_time"])
        kcal = 10 * weight + 6.25 * height - 5 * age
        temperature = await Weather(user_id)
        print(temperature)
        sport_water = float(workout) / 30 * 500
        if temperature > 25:
            add_water = 750
        else:
            add_water = 0
        water_norm = weight * 30 + add_water + sport_water
        water_consumed = water_norm - users_data[user_id]["water"]
        await message.answer(
            f"📊 Прогресс:\n Вода: \n - Выпито: {users_data[user_id]['water']} мл из {water_norm} мл. - Осталось: {water_consumed} мл.\n Калории:\n "
            f"- Потреблено: {users_data[user_id]['food']} ккал из {kcal} ккал. \n - Сожжено: {workout * 10} ккал. \n - Баланс: {users_data[user_id]['food'] - workout * 10} ккал.")
    except:
        return "Смотри пример заполнения профиля"

@dp.message(Command("water_plt"))
async def water_plt(message: Message):
    user_id = message.from_user.id
    log = users_data[user_id]["log_water"]
    times = [i["time"] for i in log]
    amounts = [i["amount"] for i in log]
    plt.plot(times, amounts, color="blue")
    plt.xlabel("Время")
    plt.ylabel("Вода (мл)")
    plt.title("Потребление воды за сегодня")
    plt.grid(True)
    plt.savefig('water.png')
    photo = FSInputFile("water.png")
    await bot.send_photo(chat_id=user_id, photo=photo)

@dp.message(Command("food_plt"))
async def food_plt(message: Message):
    user_id = message.from_user.id
    log = users_data[user_id]["log_food"]
    times = [i["time"] for i in log]
    amounts = [i["amount"] for i in log]
    plt.plot(times, amounts, color="blue")
    plt.xlabel("Время")
    plt.ylabel("Еда (Ккал)")
    plt.title("Потребление еды за сегодня")
    plt.grid(True)
    plt.savefig('eat.png')
    photo = FSInputFile("eat.png")
    await bot.send_photo(chat_id=user_id, photo=photo)
async def main():
    print("Бот запущен!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())