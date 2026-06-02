from __future__ import annotations

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject
from aiogram.types import Message
from sqlalchemy.orm import sessionmaker

from app import crud
from app.config import Settings
from app.services.formatters import recipe_card, recipe_list
from app.services.parser import RecipeParseError, parse_recipe_command

HELP_TEXT = """
Команды бота «Книга рецептов»:
/start — зарегистрироваться и открыть меню
/help — показать справку
/myid — показать свой Telegram ID для настройки администратора
/add_recipe Название | Категория | Время | Описание | ингредиенты | шаги — добавить рецепт
/list — последние рецепты
/search текст — найти рецепты
/recipe ID — открыть рецепт
/fav ID — добавить в избранное
/unfav ID — удалить из избранного
/favorites — список избранного
/delete_recipe ID — удалить свой рецепт
/categories — список категорий
/stats — статистика (для администратора)

Пример:
/add_recipe Омлет | Завтраки | 10 | Быстрый омлет | яйца:2 шт, молоко:50 мл, соль | Взбить яйца; Обжарить 5 минут
""".strip()


def build_dispatcher(session_factory: sessionmaker, settings: Settings) -> Dispatcher:
    dp = Dispatcher()

    def resolve_user(message: Message):
        with session_factory() as session:
            return crud.get_or_create_user(
                session,
                telegram_id=message.from_user.id,
                username=message.from_user.username,
                full_name=message.from_user.full_name,
                is_admin=message.from_user.id in settings.admin_ids,
            )

    @dp.message(Command("start"))
    async def start(message: Message):
        resolve_user(message)
        await message.answer("Привет! Я бот-книга рецептов. Используй /help, чтобы посмотреть команды.")

    @dp.message(Command("help"))
    async def help_command(message: Message):
        await message.answer(HELP_TEXT)

    @dp.message(Command("myid"))
    async def myid(message: Message):
        await message.answer(f"Ваш Telegram ID: {message.from_user.id}")

    @dp.message(Command("add_recipe"))
    async def add_recipe(message: Message):
        with session_factory() as session:
            user = crud.get_or_create_user(
                session,
                message.from_user.id,
                message.from_user.username,
                message.from_user.full_name,
                message.from_user.id in settings.admin_ids,
            )
            try:
                data = parse_recipe_command(message.text or "")
            except RecipeParseError as exc:
                await message.answer(f"Не удалось добавить рецепт: {exc}\n\n{HELP_TEXT}")
                return
            recipe = crud.create_recipe(session, user, data)
            await message.answer(f"Рецепт добавлен ✅\n\n{recipe_card(recipe)}")

    @dp.message(Command("list"))
    async def list_command(message: Message):
        with session_factory() as session:
            recipes = crud.list_recipes(session, limit=10)
            await message.answer(recipe_list(recipes))

    @dp.message(Command("search"))
    async def search(message: Message, command: CommandObject):
        query = (command.args or "").strip()
        if not query:
            await message.answer("Напиши запрос после команды: /search омлет")
            return
        with session_factory() as session:
            await message.answer(recipe_list(crud.search_recipes(session, query)))

    @dp.message(Command("recipe"))
    async def recipe(message: Message, command: CommandObject):
        if not command.args or not command.args.strip().isdigit():
            await message.answer("Укажи ID: /recipe 1")
            return
        with session_factory() as session:
            result = crud.get_recipe(session, int(command.args.strip()))
            await message.answer(recipe_card(result) if result else "Рецепт не найден.")

    @dp.message(Command("fav"))
    async def fav(message: Message, command: CommandObject):
        if not command.args or not command.args.strip().isdigit():
            await message.answer("Укажи ID: /fav 1")
            return
        with session_factory() as session:
            user = crud.get_or_create_user(session, message.from_user.id, message.from_user.username, message.from_user.full_name)
            ok = crud.add_favorite(session, user, int(command.args.strip()))
            await message.answer("Добавлено в избранное ⭐" if ok else "Рецепт не найден.")

    @dp.message(Command("unfav"))
    async def unfav(message: Message, command: CommandObject):
        if not command.args or not command.args.strip().isdigit():
            await message.answer("Укажи ID: /unfav 1")
            return
        with session_factory() as session:
            user = crud.get_or_create_user(session, message.from_user.id, message.from_user.username, message.from_user.full_name)
            ok = crud.remove_favorite(session, user, int(command.args.strip()))
            await message.answer("Удалено из избранного." if ok else "Такого рецепта нет в избранном.")

    @dp.message(Command("favorites"))
    async def favorites(message: Message):
        with session_factory() as session:
            user = crud.get_or_create_user(session, message.from_user.id, message.from_user.username, message.from_user.full_name)
            await message.answer(recipe_list(crud.list_favorites(session, user)))

    @dp.message(Command("delete_recipe"))
    async def delete_recipe(message: Message, command: CommandObject):
        if not command.args or not command.args.strip().isdigit():
            await message.answer("Укажи ID: /delete_recipe 1")
            return
        with session_factory() as session:
            user = crud.get_or_create_user(
                session,
                message.from_user.id,
                message.from_user.username,
                message.from_user.full_name,
                message.from_user.id in settings.admin_ids,
            )
            ok = crud.delete_recipe(session, int(command.args.strip()), user)
            await message.answer("Рецепт удален." if ok else "Рецепт не найден или нет прав на удаление.")

    @dp.message(Command("categories"))
    async def categories(message: Message):
        with session_factory() as session:
            categories = crud.list_categories(session)
            text = "\n".join(f"#{c.id} — {c.title}" for c in categories) or "Категорий пока нет."
            await message.answer(text)

    @dp.message(Command("stats"))
    async def stats(message: Message):
        with session_factory() as session:
            user = crud.get_or_create_user(
                session,
                message.from_user.id,
                message.from_user.username,
                message.from_user.full_name,
                message.from_user.id in settings.admin_ids,
            )
            if not user.is_admin:
                await message.answer("Команда доступна только администратору.")
                return
            data = crud.stats(session)
            await message.answer("\n".join(f"{key}: {value}" for key, value in data.items()))

    @dp.message(F.text)
    async def unknown_text(message: Message):
        await message.answer("Команда не распознана. Используй /help.")

    return dp


async def run_bot(settings: Settings, session_factory: sessionmaker):
    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN не задан. Скопируйте .env.example в .env и укажите токен.")
    bot = Bot(settings.bot_token)
    dp = build_dispatcher(session_factory, settings)
    await dp.start_polling(bot)
