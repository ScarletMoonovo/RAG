"""应用配置定义。"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """集中管理应用运行配置。"""

    # 定义应用名称，供文档和接口说明复用。
    app_name: str = Field(default="RAG Knowledge Base API", alias="APP_NAME")
    # 定义运行环境，便于区分开发和生产模式。
    app_env: str = Field(default="development", alias="APP_ENV")
    # 定义调试开关。
    app_debug: bool = Field(default=True, alias="APP_DEBUG")
    # 定义 API 版本前缀。
    api_v1_prefix: str = Field(default="/api/v1", alias="API_V1_PREFIX")
    # 定义后端允许的跨域来源。
    backend_cors_origins: str = Field(default="http://localhost:3000", alias="BACKEND_CORS_ORIGINS")

    # 定义 PostgreSQL 连接参数。
    postgres_host: str = Field(default="127.0.0.1", alias="POSTGRES_HOST")
    postgres_port: int = Field(default=5432, alias="POSTGRES_PORT")
    postgres_db: str = Field(default="rag", alias="POSTGRES_DB")
    postgres_user: str = Field(default="rag_user", alias="POSTGRES_USER")
    postgres_password: str = Field(default="rag_password", alias="POSTGRES_PASSWORD")

    # 定义 Ollama 基础配置。
    ollama_base_url: str = Field(default="http://localhost:11434", alias="OLLAMA_BASE_URL")
    ollama_chat_model: str = Field(default="qwen3:8b", alias="OLLAMA_CHAT_MODEL")
    ollama_embed_model: str = Field(default="qwen3-embedding:4b", alias="OLLAMA_EMBED_MODEL")
    ollama_timeout_seconds: float = Field(default=180.0, alias="OLLAMA_TIMEOUT_SECONDS")

    # 定义默认 Provider 选择。
    default_chat_provider: str = Field(default="ollama", alias="DEFAULT_CHAT_PROVIDER")
    default_embed_provider: str = Field(default="ollama", alias="DEFAULT_EMBED_PROVIDER")

    # 定义云 API 配置。
    cloud_api_base_url: str = Field(default="", alias="CLOUD_API_BASE_URL")
    cloud_api_key: str = Field(default="", alias="CLOUD_API_KEY")
    cloud_chat_model: str = Field(default="", alias="CLOUD_CHAT_MODEL")
    cloud_embed_model: str = Field(default="", alias="CLOUD_EMBED_MODEL")
    cloud_api_timeout_seconds: float = Field(default=60.0, alias="CLOUD_API_TIMEOUT_SECONDS")

    # 定义文档上传目录和切分策略。
    document_upload_dir: str = Field(default="storage/documents", alias="DOCUMENT_UPLOAD_DIR")
    text_chunk_size: int = Field(default=800, alias="TEXT_CHUNK_SIZE")
    text_chunk_overlap: int = Field(default=120, alias="TEXT_CHUNK_OVERLAP")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", populate_by_name=True)

    @property
    def sqlalchemy_database_uri(self) -> str:
        """构造 SQLAlchemy 可使用的数据库连接串。"""
        # 组装 PostgreSQL 连接串，后续数据库层统一复用该值。
        database_uri = (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )
        return database_uri

    @property
    def backend_root_dir(self) -> Path:
        """返回后端目录绝对路径。"""
        # 根据当前配置文件位置推导 backend 根目录。
        return Path(__file__).resolve().parents[2]

    @property
    def document_upload_path(self) -> Path:
        """返回文档上传目录绝对路径。"""
        # 将配置中的相对路径转换为绝对路径，便于统一存储文件。
        return self.backend_root_dir / self.document_upload_dir


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """返回带缓存的应用配置实例。"""
    # 创建配置对象，避免在多个模块重复解析环境变量。
    settings = Settings()
    return settings


# 暴露全局配置实例，便于多数模块直接引用。
settings = get_settings()
