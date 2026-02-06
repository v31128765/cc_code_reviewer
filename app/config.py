import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # GitLab 設定
    GITLAB_PERSONAL_TOKEN: str
    
    # Git 快取設定
    GIT_CACHE_DIR: str = "/opt/git-cache"
    
    # 服務設定
    MAX_CONCURRENT_REVIEWS: int = 3
    CLAUDE_CLI_COMMAND: str = "claude"
    
    class Config:
        env_file = ".env"

settings = Settings()

# 確保快取根目錄存在
if not os.path.exists(settings.GIT_CACHE_DIR):
    os.makedirs(settings.GIT_CACHE_DIR, exist_ok=True)