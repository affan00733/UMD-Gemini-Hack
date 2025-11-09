from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    gcp_project: str | None = None
    bigquery_dataset: str | None = None
    bigquery_table: str | None = None

    model_name: str = "sentence-transformers/all-MiniLM-L6-v2"

    class Config:
        env_prefix = ""
        env_file = ".env"

settings = Settings()

