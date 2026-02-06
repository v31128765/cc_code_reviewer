import subprocess
import logging
import os
from app.config import settings

logger = logging.getLogger("uvicorn")

class ClaudeHandler:
    @staticmethod
    def run_review(work_dir: str) -> str:
        """
        呼叫本地 Claude CLI 進行 Code Review
        """
        prompt = (
            "你是一位資深 DevOps 與 Python 後端工程師。請 Review 這個專案的變更。"
            "請重點關注：程式碼品質、潛在 Bug、安全性漏洞、以及效能問題。"
            "請用繁體中文回答，並使用 Markdown 格式條列出你的發現。"
            "如果程式碼看起來沒問題，請給予肯定的鼓勵。"
        )

        logger.info(f"🤖 Claude 正在分析: {work_dir}")
        
        try:
            # 建構指令: claude -p "prompt"
            # 注意: 這裡假設 claude 已經在 EC2 透過 claude login 登入過
            # 設定 cwd 為 work_dir，讓 Claude 能讀取當前目錄下的檔案
            cmd = [settings.CLAUDE_CLI_COMMAND, "-p", prompt]
            
            # 執行指令並捕獲輸出
            result = subprocess.run(
                cmd,
                cwd=work_dir,
                capture_output=True,
                text=True,
                timeout=600  # 設定 10 分鐘超時避免卡死
            )
            
            if result.returncode != 0:
                logger.error(f"Claude CLI Error: {result.stderr}")
                return f"⚠️ **Claude Review 執行失敗**\n\n錯誤訊息:\n```\n{result.stderr}\n```"
            
            return result.stdout

        except subprocess.TimeoutExpired:
            return "⚠️ **Claude Review 超時**\n\n分析時間過長，已終止執行。"
        except Exception as e:
            logger.error(f"Claude Exception: {str(e)}")
            return f"⚠️ **系統錯誤**\n\n{str(e)}"