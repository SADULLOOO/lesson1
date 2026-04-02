from db import engine
from sqlalchemy import Column, Integer, BigInteger, String, ForeignKey, Text
from sqlalchemy.orm import declarative_base, sessionmaker
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import (
    InlineKeyboardButton, InlineKeyboardMarkup,
    KeyboardButton, Message, ReplyKeyboardMarkup, CallbackQuery
)
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
import asyncio
import psycopg2
from groq import Groq,Client
import os
from dotenv import load_dotenv

load_dotenv()


Base = declarative_base()
dp = Dispatcher()

Session = sessionmaker(bind=engine)

class Models(Base):
    __tablename__ = 'models'

    id = Column(Integer, primary_key=True)
    model_name = Column(String(100), nullable=False)
    description = Column(Text)
    price = Column(Integer, nullable=False)
    emoji = Column(String(10))


class Orders(Base):
    __tablename__ = 'orders'

    id = Column(Integer, primary_key=True)
    tg_id = Column(BigInteger, nullable=False)
    model_id = Column(Integer, ForeignKey('models.id'))
    full_name = Column(String(100))
    delivery_address = Column(Text)
    phone_number = Column(String(20))

Base.metadata.create_all(engine)

session = Session()

if session.query(Models).count() == 0:
    models = [
        Models(model_name='Mercedes SLR', description='Sport And Luxury car', price=300000, emoji='🚗'),
        Models(model_name='Maserati', description='Luxury car', price=200000, emoji='🚗'),
        Models(model_name='Xiaomi Car', description='Fast Electro Car', price=90000, emoji='🚗'),
        Models(model_name='Buggati Chiron', description='Fast Car', price=90000, emoji='🚗'),
        Models(model_name='Buggati Veyron', description='Monster of roads Car', price=90000, emoji='🚗'),
        Models(model_name='Corvette', description='Fast Car', price=90000, emoji='🚗'),
        Models(model_name='Bentley', description='Luxury car', price=90000, emoji='🚗'),
        Models(model_name='Wolsvagen', description='Sport And Luxury car', price=90000, emoji='🚗')
    ]
    session.add_all(models)
    session.commit()

session.close()

class OrderState(StatesGroup):
    full_name = State()
    address = State()
    phone = State()

@dp.message(CommandStart())
async def start(message: Message):
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text='📱 View Models')],
            [KeyboardButton(text='🛒 My Orders')],
            [KeyboardButton(text='⚙️ Update Address')],
            [KeyboardButton(text='❌ Cancel')]
        ],
        resize_keyboard=True
    )

    await message.answer("Welcome!", reply_markup=keyboard)

@dp.message(F.text == '📱 View Models')
async def view_models(message: Message):
    session = Session()
    models = session.query(Models).all()

    keyboard = InlineKeyboardMarkup(inline_keyboard=[])

    for m in models:
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(
                text=f"{m.emoji} {m.model_name}",
                callback_data=f"model_{m.id}"
            )
        ])

    session.close()
    await message.answer("Choose model:", reply_markup=keyboard)

@dp.callback_query(F.data.startswith('model_'))
async def select_model(callback: CallbackQuery):
    model_id = int(callback.data.split('_')[1])

    session = Session()
    model = session.get(Models, model_id)

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text='🛒 Order Now', callback_data=f"order_{model.id}")]
    ])

    text = f"{model.emoji} {model.model_name}\n{model.description}\nPrice: {model.price}"

    session.close()
    await callback.message.answer(text, reply_markup=keyboard)

@dp.callback_query(F.data.startswith('order_'))
async def start_order(callback: CallbackQuery, state: FSMContext):
    model_id = int(callback.data.split('_')[1])
    await state.update_data(model_id=model_id)

    await callback.message.answer("Enter your full name:")
    await state.set_state(OrderState.full_name)

@dp.message(OrderState.full_name)
async def get_name(message: Message, state: FSMContext):
    await state.update_data(full_name=message.text)
    await message.answer("Enter address:")
    await state.set_state(OrderState.address)

@dp.message(OrderState.address)
async def get_address(message: Message, state: FSMContext):
    await state.update_data(address=message.text)
    await message.answer("Enter phone:")
    await state.set_state(OrderState.phone)

@dp.message(OrderState.phone)
async def get_phone(message: Message, state: FSMContext):
    data = await state.get_data()

    session = Session()
    order = Orders(
        tg_id=message.from_user.id,
        model_id=data['model_id'],
        full_name=data['full_name'],
        delivery_address=data['address'],
        phone_number=message.text
    )

    session.add(order)
    session.commit()
    session.close()

    await message.answer("✅ Order created!")
    await state.clear()

@dp.message(F.text == '🛒 My Orders')
async def my_orders(message: Message):
    session = Session()
    orders = session.query(Orders).filter_by(tg_id=message.from_user.id).all()

    if not orders:
        await message.answer("No orders")
        return

    text = "Your orders:\n\n"
    for o in orders:
        text += f"ID: {o.id} | Model: {o.model_id} | {o.full_name}\n"

    session.close()
    await message.answer(text)

@dp.message(F.text == '⚙️ Update Address')
async def update_address(message: Message):
    session = Session()
    order = session.query(Orders).filter_by(tg_id=message.from_user.id).first()

    if not order:
        await message.answer("No address. Create order first")
    else:
        order.delivery_address = "UPDATED ADDRESS"
        session.commit()
        await message.answer("Address updated")

    session.close()

@dp.message(F.text == '❌ Cancel')
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Cancelled")


client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)
print("KEY:", os.getenv("GROQ_API_KEY"))

bot = Bot(token=os.getenv("BOT_TOKEN"))

@dp.message()
async def ai_response(message: Message):
    session = Session()
    menu_models = session.query(Models).all()
    session.close()
    print(menu_models)
    text = ''
    for m in menu_models:
        text += f'{m.model_name} name of tools {m.price} and there price in tajik'

    AI_PROMT = f"""
    Speeking only by tajik and english !
    when user speeks with you speek politely and answer to him shortly and clear
    dont forget you are only worker and your job is selling cars for example you have on your shop many tools for example{Models}
    more cars,
    and when the user talk yo you about another things you can replay im only a shop assistant and allways
    use emojis allways be funny and dont forget you have to do funny our users and never dont be neyrwious
    DONT SPEEK IN UZBEK AND EACH OTHER LANGUAGE SPEEK ONLY BY ENGLEASH RUSSIAN AND TAJIK!!!
    when user speeks in engleash speek only in engleash
    when user speeks in tajik you hav to speek in tajik
    when the user speeks in russian speek only in russian
    ITS ESPECIALLY OUR JOB GOOD LUCK DEAR AI!!
    """

    response = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=[
        {"role": "system", "content": AI_PROMT + text},
        {"role": "user", "content": message.text}
    ]
)

    ai_answer = response.choices[0].message.content
    await message.answer(ai_answer)


async def main():
    print('Bot started!')
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())

