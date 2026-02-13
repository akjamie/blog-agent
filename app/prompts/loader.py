from pathlib import Path


class PromptLoader:
    _instance = None
    _prompts = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(PromptLoader, cls).__new__(cls)
            cls._instance._load_prompts()
        return cls._instance

    def _load_prompts(self):
        """Loads all prompt templates from the templates directory."""
        current_dir = Path(__file__).parent
        templates_dir = current_dir / "templates"

        if not templates_dir.exists():
            raise FileNotFoundError(
                f"Prompt templates directory not found at {templates_dir}"
            )

        for prompt_file in templates_dir.glob("*.txt"):
            prompt_name = prompt_file.stem
            with open(prompt_file, "r", encoding="utf-8") as f:
                self._prompts[prompt_name] = f.read()

    def get_prompt(self, name: str, **kwargs) -> str:
        """
        Retrieves and formats a prompt by name.

        Args:
            name: The name of the prompt file (without extension).
            **kwargs: Arguments to format the prompt string.

        Returns:
            The formatted prompt string.

        Raises:
            KeyError: If the prompt name is not found.
        """
        if name not in self._prompts:
            raise KeyError(
                f"Prompt '{name}' not found. Available prompts: {list(self._prompts.keys())}"
            )

        return self._prompts[name].format(**kwargs)


# Global instance
prompt_loader = PromptLoader()
