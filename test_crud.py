from app import crud
from app.crud import IngredientInput, RecipeInput
from app.db import build_session_factory


def test_crud_recipe_lifecycle(tmp_path):
    db_path = tmp_path / "test.db"
    session_factory = build_session_factory(f"sqlite:///{db_path}")
    with session_factory() as session:
        user = crud.get_or_create_user(session, telegram_id=1, username="tester", full_name="Test User")
        recipe = crud.create_recipe(
            session,
            user,
            RecipeInput(
                title="Омлет",
                category="Завтраки",
                cooking_time_min=10,
                description="Простой рецепт",
                ingredients=[IngredientInput("яйца", "2 шт"), IngredientInput("молоко", "50 мл")],
                steps=["Взбить ингредиенты", "Обжарить"],
            ),
        )
        assert recipe.id is not None
        assert crud.get_recipe(session, recipe.id).title == "Омлет"
        assert len(crud.search_recipes(session, "омлет")) == 1
        assert crud.add_favorite(session, user, recipe.id)
        assert len(crud.list_favorites(session, user)) == 1
        assert crud.update_recipe_description(session, recipe.id, "Обновленное описание")
        assert crud.get_recipe(session, recipe.id).description == "Обновленное описание"
        assert crud.remove_favorite(session, user, recipe.id)
        assert crud.delete_recipe(session, recipe.id, user)
        assert crud.get_recipe(session, recipe.id) is None


def test_non_author_cannot_delete(tmp_path):
    session_factory = build_session_factory(f"sqlite:///{tmp_path / 'test.db'}")
    with session_factory() as session:
        author = crud.get_or_create_user(session, telegram_id=1)
        other = crud.get_or_create_user(session, telegram_id=2)
        recipe = crud.create_recipe(
            session,
            author,
            RecipeInput(
                title="Салат",
                category="Салаты",
                cooking_time_min=None,
                description="",
                ingredients=[IngredientInput("огурец", "1 шт")],
                steps=["Нарезать"],
            ),
        )
        assert not crud.delete_recipe(session, recipe.id, other)
        assert crud.get_recipe(session, recipe.id) is not None
