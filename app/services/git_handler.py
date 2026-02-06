import os
import subprocess
import shutil
import logging
from app.config import settings

logger = logging.getLogger("uvicorn")

class GitHandler:
    @staticmethod
    def get_safe_repo_name(path_with_namespace: str) -> str:
        """將 group/project 轉換為 group_project 以作為資料夾名稱"""
        return path_with_namespace.replace("/", "_")

    @staticmethod
    def update_cache(repo_name: str, git_ssh_url: str) -> str:
        """
        更新或建立 Git Bare Repo 快取
        回傳: Bare Repo 的絕對路徑
        """
        cache_path = os.path.join(settings.GIT_CACHE_DIR, f"{repo_name}.git")
        
        if os.path.exists(cache_path):
            logger.info(f"🔄 更新 Git Cache: {repo_name}")
            # 如果目錄存在，執行 fetch 更新物件
            subprocess.run(
                ["git", "fetch", "--all", "--prune"],
                cwd=cache_path,
                check=True,
                capture_output=True
            )
        else:
            logger.info(f"⬇️ 初始化 Git Cache: {repo_name}")
            # 如果目錄不存在，建立鏡像 (Mirror)
            subprocess.run(
                ["git", "clone", "--mirror", git_ssh_url, cache_path],
                check=True,
                capture_output=True
            )
        
        return cache_path

    @staticmethod
    def create_workspace(cache_path: str, git_ssh_url: str, work_dir: str, branch: str):
        """
        使用 --reference 快速建立工作區並切換分支
        """
        logger.info(f"📂 建立工作區: {work_dir} (Ref: {cache_path})")
        
        # 1. Clone using reference (極快，因為物件都在本地)
        subprocess.run(
            ["git", "clone", "--reference", cache_path, git_ssh_url, "."],
            cwd=work_dir,
            check=True,
            capture_output=True
        )
        
        # 2. Checkout target branch
        logger.info(f"🌿 切換分支至: {branch}")
        subprocess.run(
            ["git", "checkout", branch],
            cwd=work_dir,
            check=True,
            capture_output=True
        )
    
    @staticmethod
    def cleanup(work_dir: str):
        """清理暫存工作區"""
        if os.path.exists(work_dir):
            logger.info(f"🧹 清理暫存目錄: {work_dir}")
            shutil.rmtree(work_dir, ignore_errors=True)