import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from predictor import ScorePredictor

# Settings
API_TOKEN = "YOUR_API_TOKKEN_GOES_HERE"
logging.basicConfig(level=logging.INFO)

bot = Bot(token=API_TOKEN)
dp = Dispatcher()
predictor = ScorePredictor()

# States
class Quiz(StatesGroup):
    language = State()
    age = State()
    course = State()
    study_hours = State()
    class_attendance = State()
    sleep_hours = State()
    sleep_quality = State()
    study_method = State()
    facility_rating = State()
    exam_difficulty = State()
    grading_system = State()

# Localization
# Localization - Объединяем всё в один правильный словарь
LEXICON = {
    'ru': {
        'start': "Выберите язык / Choose language:",
        'age': "Введите ваш возраст:",
        'course': "Выбери направление обучения:",
        'study_hours': "Сколько часов в день ты учишься?",
        'attendance': "Твоя посещаемость (0-100%):",
        'sleep_hours': "Сколько часов в сутки спишь?",
        'sleep_quality': "Качество сна?",
        'study_method': "Как ты обучаешься?",
        'facility_rating': "Как ты оценишь условия обучения?",
        'exam_difficulty': "Сложность экзамена?",
        'system': "В какой системе показать результат?",
        'result_title': "*Ваш прогноз:*",
        'interval': "Диапазон: от {low} до {high}",
        'likely': "Наиболее вероятно: {mid}",
        'retry': "Попробовать снова",
        'error': "Ошибка расчета.",
        'input_error': "Пожалуйста, введи корректное число!",
        'courses_labels': ["ИТ", "Гуманитарные", "Наука", "Экономика", "Менеджмент"],
        'methods_labels': ["Самостоятельно", "В группе", "Коучинг", "Онлайн-видео", "Смешанное"],
        'facilities_labels': ["Отличное", "Среднее", "Плохое"],
        'sleep_labels': ["Хорошее", "Среднее", "Плохое"],
        'diff_labels': ["Легко", "Умеренно", "Сложно"]
    },
    'en': {
        'start': "Choose language / Выберите язык:",
        'age': "Enter your age:",
        'course': "Select your field of study:",
        'study_hours': "How many hours a day do you study?",
        'attendance': "Your attendance (0-100%):",
        'sleep_hours': "How many hours do you sleep?",
        'sleep_quality': "Sleep quality?",
        'study_method': "Which way you approach your studies?",
        'facility_rating': "How will you rate your facility?",
        'exam_difficulty': "Exam difficulty?",
        'system': "Which grading system to use?",
        'result_title': "*Your Prediction:*",
        'interval': "Range: from {low} to {high}",
        'likely': "Most likely: {mid}",
        'retry': "Try again",
        'error': "Calculation error.",
        'input_error': "Please enter a valid number!",
        'courses_labels': ["IT", "Humanities", "Science", "Economy", "Management"],
        'methods_labels': ["Self-study", "Group study", "Coaching", "Online videos", "Mixed"],
        'facilities_labels': ["High", "Medium", "Low"],
        'sleep_labels': ["Good", "Average", "Poor"],
        'diff_labels': ["Easy", "Moderate", "Hard"]
    }
}

# Technical Values (Маппинги для модели)
COURSES = ["BCA", "BA", "B.Sc", "B.Com", "BBA"]
METHODS = ["self-study", "group study", "coaching", "online videos", "mixed"]
FACILITIES = ["high", "medium", "low"]
SLEEP = ["good", "average", "poor"]
DIFFICULTY = ["easy", "moderate", "hard"]

# Helper functions
def build_kb(labels, values, width=2):
    kb = InlineKeyboardBuilder()
    for label, val in zip(labels, values):
        kb.button(text=label, callback_data=val)
    kb.adjust(width)
    return kb.as_markup()

# Language selection on start
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    kb = InlineKeyboardBuilder()
    kb.button(text="Русский 🇷🇺", callback_data="lang_ru")
    kb.button(text="English 🇺🇸", callback_data="lang_en")
    await message.answer(LEXICON['ru']['start'], reply_markup=kb.as_markup())
    await state.set_state(Quiz.language)

@dp.callback_query(F.data.startswith("lang_"))
async def set_language(callback: types.CallbackQuery, state: FSMContext):
    lang = callback.data.split("_")[1]
    await state.update_data(lang=lang)
    await callback.message.edit_text(LEXICON[lang]['age'])
    await state.set_state(Quiz.age)

# Age input
@dp.message(Quiz.age)
async def process_age(message: types.Message, state: FSMContext):
    data = await state.get_data()
    lang = data['lang']
    if not message.text.isdigit():
        return await message.answer(LEXICON[lang]['input_error'])
    
    await state.update_data(age=int(message.text))
    markup = build_kb(LEXICON[lang]['courses_labels'], COURSES)
    await message.answer(LEXICON[lang]['course'], reply_markup=markup)
    await state.set_state(Quiz.course)

# Study hours
@dp.callback_query(Quiz.course)
async def process_course(callback: types.CallbackQuery, state: FSMContext):
    await state.update_data(course=callback.data)
    data = await state.get_data()
    await callback.message.edit_text(LEXICON[data['lang']]['study_hours'])
    await state.set_state(Quiz.study_hours)

# Attendency rate
@dp.message(Quiz.study_hours)
async def process_study_hours(message: types.Message, state: FSMContext):
    data = await state.get_data()
    lang = data['lang']
    val = message.text.replace(',', '.')
    try:
        await state.update_data(study_hours=float(val))
        await message.answer(LEXICON[lang]['attendance'])
        await state.set_state(Quiz.class_attendance)
    except ValueError:
        await message.answer(LEXICON[lang]['input_error'])

# Sleep hours
@dp.message(Quiz.class_attendance)
async def process_attendance(message: types.Message, state: FSMContext):
    data = await state.get_data()
    lang = data['lang']
    if not message.text.isdigit() or not (0 <= int(message.text) <= 100):
        return await message.answer(LEXICON[lang]['input_error'])
        
    await state.update_data(class_attendance=float(message.text))
    await message.answer(LEXICON[lang]['sleep_hours'])
    await state.set_state(Quiz.sleep_hours)

# Sleep quality
@dp.message(Quiz.sleep_hours)
async def process_sleep_hours(message: types.Message, state: FSMContext):
    data = await state.get_data()
    lang = data['lang']
    try:
        await state.update_data(sleep_hours=float(message.text.replace(',', '.')))
        markup = build_kb(LEXICON[lang]['sleep_labels'], SLEEP, width=1)
        await message.answer(LEXICON[lang]['sleep_quality'], reply_markup=markup)
        await state.set_state(Quiz.sleep_quality)
    except ValueError:
        await message.answer(LEXICON[lang]['input_error'])

# Study method
@dp.callback_query(Quiz.sleep_quality)
async def process_sleep_quality(callback: types.CallbackQuery, state: FSMContext):
    await state.update_data(sleep_quality=callback.data)
    data = await state.get_data()
    lang = data['lang']
    markup = build_kb(LEXICON[lang]['methods_labels'], METHODS, width=1)
    await callback.message.edit_text(LEXICON[lang]['study_method'], reply_markup=markup)
    await state.set_state(Quiz.study_method)


# Facility rating
@dp.callback_query(Quiz.study_method)
async def process_study_method(callback: types.CallbackQuery, state: FSMContext):
    await state.update_data(study_method=callback.data)
    data = await state.get_data()
    lang = data['lang']
    markup = build_kb(LEXICON[lang]['facilities_labels'], FACILITIES, width=1)
    await callback.message.edit_text(LEXICON[lang]['facility_rating'], reply_markup=markup)
    await state.set_state(Quiz.facility_rating)
    
# Exam difficulty
@dp.callback_query(Quiz.facility_rating)
async def process_facility_rating(callback: types.CallbackQuery, state: FSMContext):
    await state.update_data(facility_rating=callback.data) # Исправлено сохранение
    data = await state.get_data()
    lang = data['lang']
    markup = build_kb(LEXICON[lang]['diff_labels'], DIFFICULTY, width=1)
    await callback.message.edit_text(LEXICON[lang]['exam_difficulty'], reply_markup=markup)
    await state.set_state(Quiz.exam_difficulty)

# Exam difficulty
@dp.callback_query(Quiz.exam_difficulty)
async def ask_grading_system(callback: types.CallbackQuery, state: FSMContext):
    await state.update_data(exam_difficulty=callback.data)
    data = await state.get_data()
    lang = data['lang']
    
    kb = InlineKeyboardBuilder()
    kb.button(text="5", callback_data="5")
    kb.button(text="12", callback_data="12")
    kb.button(text="A-F", callback_data="ABC")
    kb.button(text="100%", callback_data="100")
    kb.adjust(2)
    
    await callback.message.edit_text(LEXICON[lang]['system'], reply_markup=kb.as_markup())
    await state.set_state(Quiz.grading_system)

# Result and restart
@dp.callback_query(Quiz.grading_system)
async def show_final_result(callback: types.CallbackQuery, state: FSMContext):
    system = callback.data
    data = await state.get_data()
    lang = data['lang']
    

    try:

        low, mid, high = predictor.predict_with_interval(data, rmse=9.45)
        
        # Score convertion
        res_low = ScorePredictor.convert_score(low, system)
        res_high = ScorePredictor.convert_score(high, system)
        res_mid = ScorePredictor.convert_score(mid, system)
        
        # Result text
        res_title = LEXICON[lang]['result_title']
        res_range = LEXICON[lang]['interval'].format(low=res_low, high=res_high)
        res_prob = LEXICON[lang]['likely'].format(mid=res_mid)
        
        final_text = f"{res_title}\n\n{res_range}\n{res_prob}"
        
        # Restart button
        kb = InlineKeyboardBuilder()
        kb.button(text=LEXICON[lang]['retry'], callback_data="restart_quiz")
        
        await callback.message.edit_text(final_text, parse_mode="Markdown", reply_markup=kb.as_markup())
    except Exception as e:
        logging.error(f"Error: {e}")
        await callback.message.answer(LEXICON[lang]['error'])
    
    await state.clear()

# Restart
@dp.callback_query(F.data == "restart_quiz")
async def restart_quiz(callback: types.CallbackQuery, state: FSMContext):
    await cmd_start(callback.message, state)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())