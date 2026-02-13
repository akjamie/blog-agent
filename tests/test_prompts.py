import pytest

from app.prompts.loader import PromptLoader


def test_prompt_loader_singleton():
    loader1 = PromptLoader()
    loader2 = PromptLoader()
    assert loader1 is loader2


def test_get_prompt_formatting():
    # Helper to test formatting without relying on actual files
    loader = PromptLoader()
    # Inject a test prompt directly
    loader._prompts["test_prompt"] = "Hello, {user_name}!"

    formatted = loader.get_prompt("test_prompt", user_name="World")
    assert formatted == "Hello, World!"


def test_get_prompt_missing_key():
    loader = PromptLoader()
    with pytest.raises(KeyError):
        loader.get_prompt("non_existent_prompt")
