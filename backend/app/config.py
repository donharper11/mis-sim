from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str  # required, like SECRET_KEY: no built-in credentials
    SECRET_KEY: str
    #: Interactive API docs (/docs, /redoc, /openapi.json). Off unless a developer turns them on.
    API_DOCS: bool = False
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    ALGORITHM: str = "HS256"

    # AI providers are deliberately disabled by default.  The approved fleet is
    # the local LiteLLM OpenAI-compatible gateway (purpose aliases: tutor, fast,
    # analyst).  These settings are non-secret routing values; the optional API
    # key fields are supplied only through the runtime environment or compose
    # secret injection and are never committed.
    AI_PRIMARY_ENABLED: bool = False
    AI_PRIMARY_PROVIDER: str = "litellm"
    AI_PRIMARY_MODEL: str = "tutor"
    AI_PRIMARY_URL: str | None = "http://192.168.50.220:4100/v1"
    AI_PRIMARY_API_KEY: str | None = None
    AI_PRIMARY_TIMEOUT_MS: int = 9000
    AI_FALLBACK_ENABLED: bool = False
    AI_FALLBACK_PROVIDER: str = "litellm"
    AI_FALLBACK_MODEL: str = "fast"
    AI_FALLBACK_URL: str | None = "http://192.168.50.220:4100/v1"
    AI_FALLBACK_API_KEY: str | None = None
    AI_FALLBACK_TIMEOUT_MS: int = 9000
    AI_LOCAL_ENABLED: bool = False
    AI_LOCAL_PROVIDER: str = "litellm"
    AI_LOCAL_MODEL: str = "tutor"
    AI_LOCAL_URL: str | None = "http://192.168.50.220:4100/v1"
    AI_LOCAL_API_KEY: str | None = None
    AI_LOCAL_TIMEOUT_MS: int = 9000

    # Textbook RAG (AI-02): Qdrant `mis_textbook` + the LiteLLM `embed` alias.
    TEXTBOOK_QDRANT_URL: str = "http://192.168.50.186:6333"
    TEXTBOOK_QDRANT_COLLECTION: str = "mis_textbook"
    TEXTBOOK_TOP_K: int = 4
    AI_EMBEDDING_MODEL: str = "embed"
    AI_EMBEDDING_URL: str | None = "http://192.168.50.220:4100/v1"
    AI_EMBEDDING_API_KEY: str | None = None
    AI_EMBEDDING_TIMEOUT_MS: int = 5000

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
