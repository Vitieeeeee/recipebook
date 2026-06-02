from __future__ import annotations

from app.crud import IngredientInput, RecipeInput


class RecipeParseError(ValueError):
    pass


def parse_recipe_command(text: str) -> RecipeInput:
    """Parse /add_recipe command.

    Format:
    /add_recipe Название | Категория | 30 | Описание | мука:200 г, яйца:2 шт | шаг 1; шаг 2
    """
    raw = text.replace("/add_recipe", "", 1).strip()
    parts = [part.strip() for part in raw.split("|")]
    if len(parts) != 6:
        raise RecipeParseError(
            "Нужно 6 блоков через |: название | категория | время | описание | ингредиенты | шаги"
        )
    title, category, time_raw, description, ingredients_raw, steps_raw = parts
    if not title:
        raise RecipeParseError("Название рецепта не может быть пустым.")
    cooking_time_min = None
    if time_raw and time_raw != "-":
        if not time_raw.isdigit():
            raise RecipeParseError("Время приготовления указывается числом минут или символом -.")
        cooking_time_min = int(time_raw)

    ingredients = []
    for raw_item in ingredients_raw.split(','):
        raw_item = raw_item.strip()
        if not raw_item:
            continue
        if ':' in raw_item:
            name, amount = raw_item.split(':', 1)
        else:
            name, amount = raw_item, "по вкусу"
        if name.strip():
            ingredients.append(IngredientInput(title=name.strip(), amount=amount.strip()))
    if not ingredients:
        raise RecipeParseError("Укажите хотя бы один ингредиент.")

    steps = [step.strip() for step in steps_raw.split(';') if step.strip()]
    if not steps:
        raise RecipeParseError("Укажите хотя бы один шаг приготовления.")

    return RecipeInput(
        title=title,
        category=category or None,
        cooking_time_min=cooking_time_min,
        description=description,
        ingredients=ingredients,
        steps=steps,
    )
