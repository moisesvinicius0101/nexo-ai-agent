import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "test-only-secret-key-with-at-least-32-characters"
os.environ["ALLOWED_ORIGINS"] = "http://testserver,http://localhost:3000"
