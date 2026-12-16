# 透過 Pull Request 提交專案變更

在含 Git 的主專案根目錄操作，確認 `origin` 是 `twlongzai/kh-in-1930s`。渲染副本不含 Git。只提交文件或 Skill 時，直接從這裡開始。若也要替換本機正本，先準備分支，再依[整合與回復](integration.md)驗收。

## 保護規則與工作分支

`main` 要求 GitHub Actions 提供的 `doc-links` 通過，管理員也適用。禁止強制推送和刪除 `main`，目前未強制人工核准或要求分支追上最新主版。本專案用 PR 交付，勿直接推送到 `main`、繞過檢查或調降保護。

1. 檢查 `git status --short --branch` 與 `git remote get-url origin`。已有指定分支或 PR 時先比對來源與目標，續用同一分支。保留使用者尚未提交的修改，避免將無關檔案帶入提交。
2. 新工作先 `git fetch origin`，從 `origin/main` 建立用途明確的分支，例如 `git switch --no-track -c docs/update-readme origin/main`。記下分支名稱。

## 提交前檢查

- 從各文件所在位置連到 Git 追蹤的檔案或目錄，包含四張正式預覽和離線圖集。僅存於本機的 `frames/`、`checks/`、`logs/`、`previews/` 等資料以行內程式碼記錄路徑，不建立超連結。
- 工作副本的影片和場景可能連到本機 `outputs/`。公開文件改用對應版本的 GitHub Release 附件下載網址，核對檔名、版本與檔案雜湊。未發布的成果先寫明狀態，避免連到上一版。
- 用 `git add --` 逐一指定本次檔案，檢視 `git diff --cached` 並執行 `git diff --cached --check` 和 `python3 -B tests/doc_links.py`。連結檢查按 Git 索引列出檔名，讀取工作目錄中的文件。另查外部網頁、Release 下載與頁內錨點。副本內的 `tests/delivery.py` 檢查本機交付，無法判定哪些檔案會出現在 GitHub。
- 依改動執行相關測試。提交時說明變更目的，記下 `git rev-parse HEAD`。若只要求本機提交，在此停止。

## 建立 PR 與啟用 Auto-merge

儲存庫已開啟 **Allow auto-merge**（`allow_auto_merge`），仍須對每個 PR 個別啟用。**只受託建立 PR 時，不要啟用自動合併。** 交付 PR 網址與必要檢查結果，保留工作分支。

1. 推送工作分支（`git push -u origin HEAD`）。記下來源分支 `branch` 與完整提交 `SHA`。執行 `git ls-remote --heads origin refs/heads/main "refs/heads/$branch"`，確認來源存在且指向該提交。若來自 fork，改查來源儲存庫。
2. 建立或更新以 `main` 為目標的 PR，說明變更與測試，記下編號 `PR`。核對來源儲存庫、分支、`headRefOid`、目標及差異。受託合併時，確認 PR 為 `OPEN`、非草稿，且提交與本機驗證的 `SHA` 一致。
3. **在必要檢查尚未完成時啟用。** 用 GitHub 的 Auto-merge 功能，或執行 `gh pr merge "$PR" --auto --merge --match-head-commit "$SHA"`。使用合併提交，勿加 `--admin` 或 `--delete-branch`。若已可合併，CLI 可能立即合併。要求實測自動合併時，先確認檢查仍在等待或執行，記錄 `autoMergeRequest.enabledAt` 或 PR 時間軸的 `AutoMergeEnabledEvent`。

## 追蹤必要檢查與合併結果

以 PR 編號查詢，即使來源分支已刪除也能追查。若 `--watch` 回傳非零結束碼，分別查明檢查尚未出現、執行失敗或查詢出錯的原因。

```sh
gh pr checks "$PR" --required --watch
gh pr checks "$PR" --required --json name,event,state,link
gh pr view "$PR" --json state,baseRefName,headRefName,headRefOid,autoMergeRequest,mergedAt,mergeCommit
```

- 對照最新 `headRefOid` 與[文件連結檢查](https://github.com/twlongzai/kh-in-1930s/actions/workflows/doc-links.yml)。核對 `push` 和 `pull_request` 兩筆 `doc-links` 均為 `SUCCESS`。若只出現一筆，等另一筆出現並核對觸發事件。未觸發時檢查工作流程和合併衝突。
- 失敗時讀取日誌，在同一分支修正、重測、提交並推送。更新 `SHA`，重新核對差異與檢查結果。若 PR 仍開啟且 Auto-merge 已停用，確認原因與合併授權後再啟用。
- 等待 GitHub 完成合併，確認 `state` 為 `MERGED`，記錄合併提交與時間。驗證自動合併時，核對啟用紀錄、必要檢查完成時間與合併事件。單看 `MERGED` 無法判斷合併方式。尚未合併時保留分支。

## 驗證自動刪除與同步本機

本儲存庫已啟用 **Automatically delete head branches**（`delete_branch_on_merge`）。只關閉 PR 不會觸發自動刪除。驗證期間不要手動刪除遠端分支。

1. **驗證自動刪除。** 重跑合併前的 `git ls-remote` 查詢。指令成功且只列出 `refs/heads/main` 表示來源分支已消失，可再查看 PR 時間軸的分支刪除紀錄。若稍候重查仍存在，核對來源儲存庫的自動刪除設定（本專案用 `gh api repos/twlongzai/kh-in-1930s --jq .delete_branch_on_merge`）、分支保護與儲存庫規則，保留分支並回報。查詢失敗時不能判定已刪除。
2. **同步本機。** 執行 `git fetch --prune origin`、`git switch main`、`git merge --ff-only origin/main`，確認主版包含合併提交且與遠端一致。`--prune` 只清理失效的追蹤參照。清理本機分支前，確認它仍指向已合併的 SHA，再用 `git branch -d "$branch"`。若有額外提交則保留。回報 PR、必要檢查、自動合併與來源分支刪除紀錄、合併提交及本機同步結果。
