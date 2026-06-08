"""配置中心"""
import os

DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///mydays.db")
DEEPSEEK_BASE_URL = "https://api.deepseek.com"

# 加载 .env
env_path = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_path):
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())
                if k.strip() == "DEEPSEEK_API_KEY":
                    DEEPSEEK_API_KEY = v.strip()
                elif k.strip() == "DATABASE_URL":
                    DATABASE_URL = v.strip()
