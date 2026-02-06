# GitLab Claude Code Reviewer (CLI Version)

本專案是一個部署於 AWS EC2 的自動化 Code Review 服務。
當 GitLab 收到 Merge Request (MR) 時，透過 Webhook 觸發此服務，並利用安裝於伺服器上的 **Claude Code CLI** 進行程式碼審查，最後將結果自動回覆於 MR 的留言區。

## 🎯 專案特點

* **零 API Key 費用**：不使用 Claude API Key，而是透過模擬 CLI 使用者操作 (需付費訂閱帳號)，大幅降低 Token 成本。
* **多專案支援 (Multi-Repo)**：支援多個 Repository，並針對不同專案動態管理 Git 快取。
* **高效 Git 操作**：採用 `Reference Clone` 與 `Bare Repo Cache` 機制，秒級完成程式碼下載，節省頻寬與磁碟空間。
* **並發控制**：內建 Semaphore 機制，限制同時執行的 Review 數量，保護 EC2 資源。

---

## 🏗️ 系統架構

```mermaid
sequenceDiagram
    participant GL as GitLab
    participant SVR as FastAPI Server (EC2)
    participant GIT as Git Service
    participant CL as Claude CLI
    
    GL->>SVR: Webhook (Merge Request Event)
    SVR->>SVR: 解析 Payload & 專案資訊
    SVR->>GIT: 準備工作區 (Reference Clone)
    alt Cache 不存在
        GIT->>GIT: git clone --mirror (建立 Cache)
    else Cache 存在
        GIT->>GIT: git fetch (更新 Cache)
    end
    GIT->>GIT: 建立 /tmp 臨時目錄 & Checkout Code
    SVR->>CL: 執行 claude -p "Review Prompt"
    CL-->>SVR: 輸出 Review 結果 (Markdown)
    SVR->>GL: 呼叫 API 寫入 MR Comment
    SVR->>SVR: 清除 /tmp 臨時目錄
