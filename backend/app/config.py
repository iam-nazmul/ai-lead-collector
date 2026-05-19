from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Anthropic
    anthropic_api_key: str

    # Supabase
    supabase_url: str
    supabase_anon_key: str
    supabase_service_key: str
    supabase_jwt_secret: str

    # Resend
    resend_api_key: str
    email_from: str = "leads@yourdomain.com"

    # App
    app_env: str = "development"
    secret_key: str = "change-me"
    frontend_url: str = "http://localhost:3000"

    # Optional observability
    sentry_dsn: str = ""
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"

    # Scheduler
    ingestion_interval_minutes: int = 60
    digest_cron_hour: int = 7


settings = Settings()
