# Telegram-бот «Книга рецептов»

Проект выбран как наиболее простой для индивидуальной работы: бот хранит рецепты, категории, ингредиенты, шаги приготовления и избранное. Веб-дашборд не требуется, потому что при индивидуальном выполнении по методическим указаниям достаточно реализовать телеграм-бота.

## Функции

- регистрация пользователя через `/start`;
- добавление рецепта командой `/add_recipe`;
- просмотр последних рецептов `/list`;
- поиск `/search текст`;
- просмотр рецепта `/recipe ID`;
- избранное `/fav ID`, `/unfav ID`, `/favorites`;
- удаление своего рецепта `/delete_recipe ID`;
- просмотр категорий `/categories`;
- админская статистика `/stats`.

## База данных

SQLite + SQLAlchemy. Таблицы: `users`, `categories`, `recipes`, `ingredients`, `recipe_ingredients`, `cooking_steps`, `favorites`.

## Запуск

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Укажите BOT_TOKEN в .env
python main.py
```

## Пример добавления рецепта

```text
/add_recipe Омлет | Завтраки | 10 | Быстрый омлет | яйца:2 шт, молоко:50 мл, соль | Взбить яйца; Обжарить 5 минут
```

## Тесты

```bash
pytest -q
```

## Структура

```text
app/
  bot.py                 # обработчики Telegram-команд
  config.py              # настройки окружения
  crud.py                # операции CRUD
  db.py                  # подключение к БД
  models.py              # SQLAlchemy-модели
  services/
    parser.py            # разбор команды /add_recipe
    formatters.py        # форматирование ответов
main.py                  # точка входа
tests/                   # pytest-тесты
```
