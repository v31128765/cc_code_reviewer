import os
import uuid
import asyncio
import logging
from fastapi import FastAPI, Request, BackgroundTasks, HTTPException
from pydantic import BaseModel
from app.config import settings
from app.services.git_handler import GitHandler
from app.services.claude_handler import ClaudeHandler
from app.services.gitlab_client import GitLabClient

# 設定 Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("uvicorn")

app = FastAPI(title="GitLab Claude Reviewer")

# 全局信號量 (Semaphore) 控制並發數
sem = asyncio.Semaphore(settings.MAX_CONCURRENT_REVIEWS)

class GitlabWebhookPayload(BaseModel):
    object_kind: str
    project: dict
    object_attributes: dict

async def process_mr_review(payload: dict):
    """
    實際執行的背景任務邏輯
    """
    # 獲取 Semaphore，若已滿則等待，避免 EC2 負載過高
    async with sem:
        project = payload['project']
        mr = payload['object_attributes']
        
        project_id = project['id']
        mr_iid = mr['iid']
        git_ssh_url = project['git_ssh_url']
        path_with_namespace = project['path_with_namespace']
        source_branch = mr['source_branch']
        
        repo_safe_name = GitHandler.get_safe_repo_name(path_with_namespace)
        
        # 建立臨時工作目錄 /tmp/review-{uuid}
        temp_dir = f"/tmp/review-{uuid.uuid4()}"
        os.makedirs(temp_dir, exist_ok=True)
        
        gitlab_client = GitLabClient()

        try:
            # 1. 更新 Git Cache (Bare Repo)
            cache_path = GitHandler.update_cache(repo_safe_name, git_ssh_url)
            
            # 2. 建立工作區 (Clone --reference)
            GitHandler.create_workspace(cache_path, git_ssh_url, temp_dir, source_branch)
            
            # 3. 執行 Claude Review
            review_result = ClaudeHandler.run_review(temp_dir)
            
            # 4. 回傳結果到 GitLab
            await gitlab_client.post_comment(project_id, mr_iid, review_result)
            
        except Exception as e:
            logger.error(f"處理失敗: {str(e)}")
            error_msg = f"❌ **Code Review System Error**\n\n系統處理您的 Request 時發生錯誤: {str(e)}"
            await gitlab_client.post_comment(project_id, mr_iid, error_msg)
            
        finally:
            # 5. 清理環境
            GitHandler.cleanup(temp_dir)

@app.post("/webhook")
async def handle_webhook(request: Request, background_tasks: BackgroundTasks):
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    # 1. 簡易過濾
    kind = payload.get("object_kind")
    if kind != "merge_request":
        return {"status": "ignored", "reason": "Not a merge request"}
    
    state = payload.get("object_attributes", {}).get("state")
    if state != "opened":
        return {"status": "ignored", "reason": "MR is not opened"}

    # 2. 啟動背景任務 (立刻回傳 200 OK 給 GitLab，避免 Timeout)
    logger.info(f"🚀 收到 MR Event: {payload['project']['path_with_namespace']} MR!{payload['object_attributes']['iid']}")
    
    background_tasks.add_task(process_mr_review, payload)
    
    return {"status": "queued", "message": "Review task started in background"}

@app.get("/health")
def health_check():
    return {"status": "ok", "max_concurrent": settings.MAX_CONCURRENT_REVIEWS}