from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # App
    app_name: str = "BI Migration Platform"
    debug: bool = False
    api_prefix: str = "/api"

    # Database
    database_url: str = Field(..., env="DATABASE_URL")

    # Redis
    redis_url: str = Field(default="redis://localhost:6379", env="REDIS_URL")

    # Google Gemini
    google_application_credentials: str = Field(..., env="GOOGLE_APPLICATION_CREDENTIALS")
    gemini_model: str = Field(default="gemini-1.5-pro", env="GEMINI_MODEL")
    gemini_flash_model: str = Field(default="gemini-1.5-flash", env="GEMINI_FLASH_MODEL")

    # Azure AD / Power BI
    azure_tenant_id: str = Field(..., env="AZURE_TENANT_ID")
    azure_client_id: str = Field(..., env="AZURE_CLIENT_ID")
    azure_client_secret: str = Field(..., env="AZURE_CLIENT_SECRET")
    powerbi_api_url: str = "https://api.powerbi.com/v1.0/myorg"

    # JWT
    jwt_secret_key: str = Field(..., env="JWT_SECRET_KEY")
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480

    # LangGraph
    max_retries: int = 3
    hil_sla_hours: int = 4
    verification_pass_threshold: float = 90.0
    verification_warn_threshold: float = 70.0

    # Notifications
    teams_webhook_url: str = Field(default="", env="TEAMS_WEBHOOK_URL")
    smtp_host: str = Field(default="", env="SMTP_HOST")
    smtp_port: int = Field(default=587, env="SMTP_PORT")
    smtp_user: str = Field(default="", env="SMTP_USER")
    smtp_password: str = Field(default="", env="SMTP_PASSWORD")

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
