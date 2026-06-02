from app.models import Recipe


def recipe_card(recipe: Recipe) -> str:
    category = recipe.category.title if recipe.category else "без категории"
    time_text = f"{recipe.cooking_time_min} мин." if recipe.cooking_time_min else "не указано"
    ingredients = "\n".join(
        f"• {link.ingredient.title} — {link.amount}" for link in recipe.ingredients
    ) or "не указаны"
    steps = "\n".join(f"{step.step_number}. {step.text}" for step in recipe.steps) or "не указаны"
    return (
        f"🍽 {recipe.title}\n"
        f"ID: {recipe.id}\n"
        f"Категория: {category}\n"
        f"Время: {time_text}\n\n"
        f"Описание: {recipe.description or 'нет описания'}\n\n"
        f"Ингредиенты:\n{ingredients}\n\n"
        f"Шаги:\n{steps}"
    )


def recipe_list(recipes: list[Recipe]) -> str:
    if not recipes:
        return "Рецепты не найдены."
    rows = []
    for recipe in recipes:
        category = recipe.category.title if recipe.category else "без категории"
        rows.append(f"#{recipe.id} — {recipe.title} ({category})")
    return "\n".join(rows)
