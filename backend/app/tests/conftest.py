import os
os.environ["AI_KEY"] = ""  # no test may call the real AI
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["JWT_SECRET"] = "test-secret-" * 4
