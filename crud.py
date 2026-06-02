from __future__ import annotations

from dataclasses import dataclass
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Category, CookingStep, Favorite, Ingredient, Recipe, RecipeIngredient, User


@dataclass(frozen=True)
class IngredientInput:
    title: str
    amount: str = "по вкусу"


@dataclass(frozen=True)
class RecipeInput:
    title: str
    description: str
    category: str | None
    cooking_time_min: int | None
    ingredients: list[IngredientInput]
    steps: list[str]


def get_or_create_user(session: Session, telegram_id: int, username: str | None = None, full_name: str | None = None, is_admin: bool = False) -> User:
    user = session.scalar(select(User).where(User.telegram_id == telegram_id))
    if user:
        user.username = username or user.username
        user.full_name = full_name or user.full_name
        user.is_admin = user.is_admin or is_admin
        session.commit()
        return user
    user = User(telegram_id=telegram_id, username=username, full_name=full_name, is_admin=is_admin)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def list_users(session: Session) -> list[User]:
    return list(session.scalars(select(User).order_by(User.created_at.desc())))


def get_or_create_category(session: Session, title: str) -> Category:
    clean = title.strip().capitalize()
    category = session.scalar(select(Category).where(func.lower(Category.title) == clean.lower()))
    if category:
        return category
    category = Category(title=clean)
    session.add(category)
    session.commit()
    session.refresh(category)
    return category


def list_categories(session: Session) -> list[Category]:
    return list(session.scalars(select(Category).order_by(Category.title)))


def delete_category(session: Session, category_id: int) -> bool:
    category = session.get(Category, category_id)
    if not category:
        return False
    session.delete(category)
    session.commit()
    return True


def get_or_create_ingredient(session: Session, title: str) -> Ingredient:
    clean = title.strip().lower()
    ingredient = session.scalar(select(Ingredient).where(func.lower(Ingredient.title) == clean.lower()))
    if ingredient:
        return ingredient
    ingredient = Ingredient(title=clean)
    session.add(ingredient)
    session.commit()
    session.refresh(ingredient)
    return ingredient


def search_ingredients(session: Session, query: str) -> list[Ingredient]:
    # Python-level filtering is used for correct case-insensitive search in Cyrillic with SQLite.
    query = query.strip().lower()
    ingredients = list(session.scalars(select(Ingredient).order_by(Ingredient.title)))
    return [item for item in ingredients if query in item.title.lower()]


def create_recipe(session: Session, author: User, data: RecipeInput) -> Recipe:
    category = get_or_create_category(session, data.category) if data.category else None
    recipe = Recipe(
        title=data.title.strip(),
        description=data.description.strip(),
        cooking_time_min=data.cooking_time_min,
        author_id=author.id,
        category_id=category.id if category else None,
    )
    session.add(recipe)
    session.commit()
    session.refresh(recipe)

    for item in data.ingredients:
        ingredient = get_or_create_ingredient(session, item.title)
        link = RecipeIngredient(recipe_id=recipe.id, ingredient_id=ingredient.id, amount=item.amount.strip() or "по вкусу")
        session.add(link)

    for index, text in enumerate(data.steps, start=1):
        session.add(CookingStep(recipe_id=recipe.id, step_number=index, text=text.strip()))

    session.commit()
    return get_recipe(session, recipe.id)  # type: ignore[return-value]


def get_recipe(session: Session, recipe_id: int) -> Recipe | None:
    return session.scalar(
        select(Recipe)
        .options(
            joinedload(Recipe.category),
            joinedload(Recipe.author),
            joinedload(Recipe.ingredients).joinedload(RecipeIngredient.ingredient),
            joinedload(Recipe.steps),
        )
        .where(Recipe.id == recipe_id)
    )


def list_recipes(session: Session, limit: int = 10, offset: int = 0) -> list[Recipe]:
    return list(
        session.scalars(
            select(Recipe)
            .options(joinedload(Recipe.category))
            .order_by(Recipe.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        .unique()
    )


def search_recipes(session: Session, query: str, limit: int = 10) -> list[Recipe]:
    # Python-level filtering is used for correct case-insensitive search in Cyrillic with SQLite.
    pattern = query.strip().lower()
    recipes = list(
        session.scalars(
            select(Recipe)
            .options(joinedload(Recipe.category))
            .order_by(Recipe.created_at.desc())
        )
        .unique()
    )
    return [
        recipe
        for recipe in recipes
        if pattern in recipe.title.lower() or pattern in (recipe.description or "").lower()
    ][:limit]


def update_recipe_description(session: Session, recipe_id: int, description: str) -> bool:
    recipe = session.get(Recipe, recipe_id)
    if not recipe:
        return False
    recipe.description = description.strip()
    session.commit()
    return True


def delete_recipe(session: Session, recipe_id: int, requester: User) -> bool:
    recipe = session.get(Recipe, recipe_id)
    if not recipe:
        return False
    if recipe.author_id != requester.id and not requester.is_admin:
        return False
    session.delete(recipe)
    session.commit()
    return True


def add_favorite(session: Session, user: User, recipe_id: int) -> bool:
    recipe = session.get(Recipe, recipe_id)
    if not recipe:
        return False
    exists = session.scalar(select(Favorite).where(Favorite.user_id == user.id, Favorite.recipe_id == recipe_id))
    if exists:
        return True
    session.add(Favorite(user_id=user.id, recipe_id=recipe_id))
    session.commit()
    return True


def remove_favorite(session: Session, user: User, recipe_id: int) -> bool:
    favorite = session.scalar(select(Favorite).where(Favorite.user_id == user.id, Favorite.recipe_id == recipe_id))
    if not favorite:
        return False
    session.delete(favorite)
    session.commit()
    return True


def list_favorites(session: Session, user: User) -> list[Recipe]:
    favorites = session.scalars(
        select(Recipe)
        .join(Favorite, Favorite.recipe_id == Recipe.id)
        .options(joinedload(Recipe.category))
        .where(Favorite.user_id == user.id)
        .order_by(Favorite.created_at.desc())
    )
    return list(favorites.unique())


def stats(session: Session) -> dict[str, int]:
    return {
        "users": session.scalar(select(func.count(User.id))) or 0,
        "recipes": session.scalar(select(func.count(Recipe.id))) or 0,
        "categories": session.scalar(select(func.count(Category.id))) or 0,
        "ingredients": session.scalar(select(func.count(Ingredient.id))) or 0,
        "favorites": session.scalar(select(func.count(Favorite.id))) or 0,
    }
