from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./smart_reception.db"
    SECRET_KEY: str = "supersecretjwtkeythatshouldbechangedinproduction12345"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    
    OPENAI_API_KEY: str = "your_openai_api_key_here"
    VAPI_API_KEY: str = "your_vapi_api_key_here"
    VAPI_SECRET_KEY: str = "your_vapi_webhook_secret_here"
    
    HUBSPOT_ACCESS_TOKEN: str = "your_hubspot_access_token_here"
    
    GOOGLE_CALENDAR_CLIENT_ID: str = "your_gcal_client_id_here"
    GOOGLE_CALENDAR_CLIENT_SECRET: str = "your_gcal_client_secret_here"
    GOOGLE_CALENDAR_REFRESH_TOKEN: str = "your_gcal_refresh_token_here"
    
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = "your_email@gmail.com"
    SMTP_PASSWORD: str = "your_app_password_here"
    SMTP_FROM_EMAIL: str = "your_email@gmail.com"
    SMTP_FROM_NAME: str = "Smart Reception AI"
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
