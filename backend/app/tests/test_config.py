from app.core.config import Settings

def test_hosting_values_are_cleaned():
    s = Settings(database_url="postgres://u:p@host/db", jwt_secret="x" * 32, frontend_origin="https://fans.example.com/")
    assert s.database_url == "postgresql+psycopg://u:p@host/db"
    assert s.frontend_origin == "https://fans.example.com"
