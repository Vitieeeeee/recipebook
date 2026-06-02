from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
from dotenv import load_dotenv


load_dotenv()


def get_db_path() -> Path:
    """Получает путь к SQLite БД из DATABASE_URL."""
    database_url = os.getenv("DATABASE_URL", "sqlite:///recipe_book.db")
    if database_url.startswith("sqlite:///"):
        return Path(database_url.replace("sqlite:///", "", 1))
    return Path("recipe_book.db")


@st.cache_data(ttl=10)
def load_data(db_path: str) -> dict[str, pd.DataFrame]:
    """Загружает данные из SQLite в DataFrame."""
    path = Path(db_path)

    if not path.exists():
        return {
            "recipes": pd.DataFrame(),
            "categories": pd.DataFrame(),
            "ingredients": pd.DataFrame(),
            "favorites": pd.DataFrame(),
            "users": pd.DataFrame(),
        }

    conn = sqlite3.connect(path)

    recipes = pd.read_sql_query(
        """
        SELECT
            r.id,
            r.title AS recipe_title,
            COALESCE(c.title, 'Без категории') AS category,
            r.description,
            r.cooking_time_min,
            r.created_at,
            COALESCE(u.username, u.full_name, 'unknown') AS author
        FROM recipes r
        LEFT JOIN categories c ON c.id = r.category_id
        LEFT JOIN users u ON u.id = r.author_id
        ORDER BY r.created_at DESC
        """,
        conn,
    )

    categories = pd.read_sql_query(
        """
        SELECT
            c.id,
            c.title AS category,
            COUNT(r.id) AS recipe_count
        FROM categories c
        LEFT JOIN recipes r ON r.category_id = c.id
        GROUP BY c.id, c.title
        ORDER BY recipe_count DESC, c.title
        """,
        conn,
    )

    ingredients = pd.read_sql_query(
        """
        SELECT
            i.title AS ingredient,
            COUNT(ri.id) AS usage_count
        FROM ingredients i
        LEFT JOIN recipe_ingredients ri ON ri.ingredient_id = i.id
        GROUP BY i.id, i.title
        ORDER BY usage_count DESC, i.title
        """,
        conn,
    )

    favorites = pd.read_sql_query(
        """
        SELECT
            r.title AS recipe_title,
            COUNT(f.id) AS favorite_count
        FROM recipes r
        LEFT JOIN favorites f ON f.recipe_id = r.id
        GROUP BY r.id, r.title
        ORDER BY favorite_count DESC, r.title
        """,
        conn,
    )

    users = pd.read_sql_query(
        """
        SELECT
            id,
            telegram_id,
            username,
            full_name,
            is_admin,
            created_at
        FROM users
        ORDER BY created_at DESC
        """,
        conn,
    )

    conn.close()

    return {
        "recipes": recipes,
        "categories": categories,
        "ingredients": ingredients,
        "favorites": favorites,
        "users": users,
    }


def show_bar_chart(data: pd.DataFrame, x: str, y: str, title: str, xlabel: str, ylabel: str) -> None:
    if data.empty:
        st.info("Нет данных для построения графика.")
        return

    fig, ax = plt.subplots()
    ax.bar(data[x].astype(str), data[y])
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.tick_params(axis="x", rotation=35)
    st.pyplot(fig)


def main() -> None:
    st.set_page_config(
        page_title="Дашборд книги рецептов",
        page_icon="📚",
        layout="wide",
    )

    st.title("📚 Книга рецептов — аналитический дашборд")
    st.write(
        "Дашборд используется для просмотра данных, которые создаются через Telegram-бота. "
        "Он подключается к общей базе SQLite и показывает рецепты, категории, ингредиенты, пользователей и избранное."
    )

    db_path = get_db_path()
    st.sidebar.header("Настройки")
    st.sidebar.write("База данных:")
    st.sidebar.code(str(db_path))

    if st.sidebar.button("Обновить данные"):
        st.cache_data.clear()

    data = load_data(str(db_path))

    if data["recipes"].empty and not db_path.exists():
        st.error(
            "Файл базы данных не найден. Сначала запусти Telegram-бота и добавь хотя бы один рецепт."
        )
        return

    recipes = data["recipes"]
    categories = data["categories"]
    ingredients = data["ingredients"]
    favorites = data["favorites"]
    users = data["users"]

    st.subheader("Общая сводка")

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Рецепты", len(recipes))
    col2.metric("Категории", len(categories))
    col3.metric("Ингредиенты", len(ingredients))
    col4.metric("Пользователи", len(users))
    col5.metric("Добавлений в избранное", int(favorites["favorite_count"].sum()) if not favorites.empty else 0)

    st.divider()

    st.subheader("Фильтрация рецептов")

    selected_category = st.selectbox(
        "Категория",
        ["Все категории"] + sorted(recipes["category"].dropna().unique().tolist()) if not recipes.empty else ["Все категории"],
    )

    search_query = st.text_input("Поиск по названию или описанию")

    filtered = recipes.copy()
    if selected_category != "Все категории":
        filtered = filtered[filtered["category"] == selected_category]

    if search_query.strip():
        query = search_query.strip().lower()
        filtered = filtered[
            filtered["recipe_title"].str.lower().str.contains(query, na=False)
            | filtered["description"].str.lower().str.contains(query, na=False)
        ]

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True,
        column_config={
            "id": "ID",
            "recipe_title": "Название",
            "category": "Категория",
            "description": "Описание",
            "cooking_time_min": "Время, мин",
            "created_at": "Дата создания",
            "author": "Автор",
        },
    )

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Количество рецептов по категориям")
        show_bar_chart(
            categories.head(10),
            x="category",
            y="recipe_count",
            title="Рецепты по категориям",
            xlabel="Категория",
            ylabel="Количество рецептов",
        )

    with right:
        st.subheader("Популярные ингредиенты")
        show_bar_chart(
            ingredients.head(10),
            x="ingredient",
            y="usage_count",
            title="Частота использования ингредиентов",
            xlabel="Ингредиент",
            ylabel="Количество использований",
        )

    st.divider()

    left2, right2 = st.columns(2)

    with left2:
        st.subheader("Избранные рецепты")
        st.dataframe(
            favorites.head(20),
            use_container_width=True,
            hide_index=True,
            column_config={
                "recipe_title": "Рецепт",
                "favorite_count": "Количество добавлений",
            },
        )

    with right2:
        st.subheader("Пользователи")
        st.dataframe(
            users,
            use_container_width=True,
            hide_index=True,
            column_config={
                "id": "ID",
                "telegram_id": "Telegram ID",
                "username": "Username",
                "full_name": "Имя",
                "is_admin": "Админ",
                "created_at": "Дата регистрации",
            },
        )

    st.divider()
    st.caption("Дашборд разработан как дополнительный программный модуль для командного проекта.")


if __name__ == "__main__":
    main()
