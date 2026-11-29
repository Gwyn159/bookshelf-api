from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Обязательные поля: если их не окажется в .env, программа сразу выдаст ошибку при запуске
    postgres_user: str
    postgres_password: str
    postgres_db: str

    # Поля со значением по умолчанию: если в .env их нет, подставятся эти значения
    postgres_host: str = "db"
    postgres_port: int = 5432  # Pydantic сам превратит строку "5432" из файла в число int

    openlibrary_base_url: str = "https://openlibrary.org"
    openlibrary_timeout: float = 5.0

    # Инструкция для самой библиотеки pydantic-settings: откуда и как читать
    model_config = SettingsConfigDict(
        env_file=".env",           # Искать файл .env в корне проекта
        env_file_encoding="utf-8", # Читать в кодировке UTF-8
        extra="ignore",            # Если в .env есть лишние переменные (например, для Grafana), не ругаться, а просто пропустить их
    )

    # @property превращает метод в обычное поле: можно писать settings.database_url без скобок ()
    @property
    def database_url(self) -> str:
        # Собираем единую ссылку-адрес для подключения к базе данных (DSN)
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


# Создаём один объект настроек, который будем импортировать во всех остальных файлах
settings = Settings()