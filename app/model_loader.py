import importlib
import logging
import os
from enum import Enum

import yaml

from app.config import settings

logger = logging.getLogger("ModelLoader")


class ModelType(Enum):
    REASONING = "REASONING"
    REASONING_LIGHT = "REASONING_LIGHT"
    SUMMARY = "SUMMARY"
    SUMMARY_LIGHT = "SUMMARY_LIGHT"
    VISION = "VISION"
    VISION_LIGHT = "VISION_LIGHT"
    CRITIQUE = "CRITIQUE"


class ModelLoader:
    def __init__(self, models_yml_path=None):
        self.env_config = settings
        if models_yml_path is None:
            models_yml_path = os.path.join(os.path.dirname(__file__), "models.yml")
        if not os.path.exists(models_yml_path):
            logger.error(f"models.yml not found at {models_yml_path}")
            raise FileNotFoundError(f"models.yml not found at {models_yml_path}")
        with open(models_yml_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            self.models_config = data.get("models", {})
            self.model_mappings = data.get("model_mappings", {})

        if not self.models_config:
            logger.error("No models found in models.yml")
            raise ValueError("No models found in models.yml")

    def get_model_config(self, model_key: str) -> dict:
        if model_key not in self.models_config:
            logger.error(f"Model '{model_key}' not found in models.yml")
            raise ValueError(f"Model '{model_key}' not found in models.yml")
        cfg = dict(self.models_config[model_key])
        provider = cfg.get("provider", "")
        # Inject API keys for known providers
        if provider == "tongyi":
            cfg["api_key"] = self.env_config.DASHSCOPE_API_KEY
        elif provider == "deepseek":
            cfg["api_key"] = self.env_config.DEEPSEEK_API_KEY
        elif provider == "huggingface":
            cfg["api_token"] = self.env_config.HUGGINGFACEHUB_API_TOKEN
        return cfg

    def load_model(self, model_key: str):
        # Check if it's a mapped key first
        if model_key in self.model_mappings:
            model_key = self.model_mappings[model_key]
        elif isinstance(model_key, ModelType):
            model_key = self.model_mappings.get(model_key.value)
            if not model_key:
                raise ValueError(f"No mapping found for ModelType {model_key}")

        cfg = self.get_model_config(model_key)
        class_path = cfg.get("class")
        if not class_path:
            logger.error(f"Missing 'class' for model '{model_key}' in models.yml")
            raise ValueError(f"Missing 'class' for model '{model_key}' in models.yml")
        module_name, class_name = class_path.rsplit(".", 1)
        try:
            module = importlib.import_module(module_name)
            model_class = getattr(module, class_name)
        except Exception as e:
            logger.error(f"Failed to import {class_path}: {e}")
            raise
        params = cfg.get("params", {})

        # Special handling for HuggingFaceEmbeddings
        if class_path == "langchain_huggingface.HuggingFaceEmbeddings":
            offline = cfg.get("offline", False)
            model_path = cfg.get("path")
            if offline:
                current_folder = os.path.dirname(os.path.abspath(__file__))
                resolved_path = os.path.join(current_folder, model_path)
                logger.info(
                    f"Instantiating {class_path} with local model_path='{resolved_path}' and params={params}"
                )
                try:
                    return model_class(model_name=resolved_path, **params)
                except Exception as e:
                    logger.error(f"Failed to instantiate {class_path} (offline): {e}")
                    raise
            else:
                logger.info(
                    f"Instantiating {class_path} with remote model_name='{model_path}' and params={params}"
                )
                try:
                    return model_class(model_name=model_path, **params)
                except Exception as e:
                    logger.error(f"Failed to instantiate {class_path} (remote): {e}")
                    raise
        # Default: pass all as kwargs
        kwargs = dict(params)
        for key in ["model", "path", "api_key", "api_token", "mode"]:
            if key in cfg and class_path not in [
                "langchain_huggingface.HuggingFaceEmbeddings"
            ]:
                kwargs[key] = cfg[key]

        # Mask sensitive keys before logging
        safe_kwargs = kwargs.copy()
        for sensitive_key in [
            "api_key",
            "api_token",
            "openai_api_key",
            "dashscope_api_key",
        ]:
            if sensitive_key in safe_kwargs:
                safe_kwargs[sensitive_key] = "***"

        logger.info(f"Instantiating {class_path} with {safe_kwargs}")
        try:
            return model_class(**kwargs)
        except Exception as e:
            logger.error(f"Failed to instantiate {class_path}: {e}")
            raise

    def get_model(self, model_key):
        return self.load_model(model_key)

    def list_models(self):
        return list(self.models_config.keys())


# Global instance
model_loader = ModelLoader()

if __name__ == "__main__":
    logger.info("Testing ModelLoader main...")
    loader = ModelLoader()

    models = loader.list_models()
    prompt = "Hello, are you online?"
    for key in models:
        try:
            logger.info(f"\n--- Testing model: {key} ---")
            model = loader.get_model(key)
            logger.info(f"Loaded model type: {type(model)}")
            # Try invoking if it's a chat model
            if hasattr(model, "invoke"):
                try:
                    result = model.invoke(prompt)
                    logger.info(f"Response: {result}")
                    print(f"{key} response: {result}")
                except Exception as e:
                    logger.error(f"Error invoking model '{key}': {e}")
                    print(f"{key} invoke error: {e}")
            else:
                result = model.embed_query(prompt)
                print(f"{key} response: {result}")
        except Exception as e:
            logger.error(f"Error loading model '{key}': {e}")
            print(f"{key} load error: {e}")
    print("\nModelLoader main test complete.")
