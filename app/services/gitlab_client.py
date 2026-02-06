import httpx
import logging
from app.config import settings

logger = logging.getLogger("uvicorn")

class GitLabClient:
    def __init__(self):
        self.token = settings.GITLAB_PERSONAL_TOKEN
        self.headers = {"Private-Token": self.token}

    async def post_comment(self, project_id: int, mr_iid: int, body: str):
        """
        呼叫 GitLab API 發布留言
        """
        url = f"https://gitlab.com/api/v4/projects/{project_id}/merge_requests/{mr_iid}/notes"
        # 如果是自託管 GitLab，請修改上方的 base URL
        
        logger.info(f"💬 正在回覆 MR: Project {project_id} / MR {mr_iid}")
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    url, 
                    headers=self.headers, 
                    json={"body": body}
                )
                response.raise_for_status()
                logger.info("✅ 留言發布成功")
            except httpx.HTTPStatusError as e:
                logger.error(f"❌ GitLab API 錯誤: {e.response.text}")
