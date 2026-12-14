from collections.abc import Mapping
from dataclasses import dataclass

ENV_API_KEY = "ANTHROPIC_API_KEY"
ENV_MODEL = "EMAIL_DRAFTER_MODEL"
ENV_STYLE_GUIDE = "EMAIL_DRAFTER_STYLE_GUIDE"
ENV_CLIENT_SECRET = "GOOGLE_CLIENT_SECRET_FILE"
ENV_TOKEN = "GOOGLE_TOKEN_FILE"

ENV_NAMES = (ENV_API_KEY, ENV_MODEL, ENV_STYLE_GUIDE, ENV_CLIENT_SECRET, ENV_TOKEN)


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Config:
    anthropic_api_key: str
    model_name: str
    style_guide_path: str
    client_secret_path: str
    token_path: str


def load_config(env: Mapping[str, str]) -> Config:
    if not env.get(ENV_API_KEY):
        raise ConfigError(f"missing environment variable: {ENV_API_KEY}")
    return Config(
        anthropic_api_key=env[ENV_API_KEY],
        model_name=env.get(ENV_MODEL) or "claude-sonnet-5-5",
        style_guide_path=env.get(ENV_STYLE_GUIDE) or "./style_guide.md",
        client_secret_path=env.get(ENV_CLIENT_SECRET) or "./credentials.json",
        token_path=env.get(ENV_TOKEN) or "./token.json",
    )
