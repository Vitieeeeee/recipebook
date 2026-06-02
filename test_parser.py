import pytest

from app.services.parser import RecipeParseError, parse_recipe_command


def test_parse_recipe_command_success():
    data = parse_recipe_command(
        "/add_recipe Омлет | Завтраки | 10 | Быстро | яйца:2 шт, соль | Взбить; Пожарить"
    )
    assert data.title == "Омлет"
    assert data.category == "Завтраки"
    assert data.cooking_time_min == 10
    assert len(data.ingredients) == 2
    assert data.steps == ["Взбить", "Пожарить"]


def test_parse_recipe_command_error_on_wrong_format():
    with pytest.raises(RecipeParseError):
        parse_recipe_command("/add_recipe только название")
