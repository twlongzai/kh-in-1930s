# 透過 Pull Request 提交專案變更

在含 Git 的主專案根目錄操作，確認 `origin` 是 `twlongzai/kh-in-1930s`。渲染副本不含 Git。只提交文件或 Skill 時，直接從這裡開始。若也要替換本機正本，先準備分支，再依[整合與回復](integration.md)驗收。

## 保護規則與工作分支

`main` 要求 GitHub Actions 提供的 `doc-links` 通過，管理員也適用。禁止強制推送和刪除 `main`，目前未強制人工核准或要求分支追上最新主版。本專案用 PR 交付，勿直接推送到 `main`、繞過檢查或調降保護。

1. 檢查 `git status --short --branch` 與 `git remote get-url origin`。已有指定分支或 PR 時先比對來源與目標，續用同一分支。保留使用者尚未提交的修改，避免將無關檔案帶入提交。
2. 新工作先 `git fetch origin`，從 `origin/main` 建立用途明確的分支，例如 `git switch --no-track -c docs/update-readme origin/main`。記下分支名稱。

## 提交前檢查

- 從各文件所在位置連到 Git 追蹤的檔案或目錄，包含三張正式預覽。僅存於本機的 `frames/`、`checks/`、`logs/`、`previews/` 等資料以行內程式碼記錄路徑，不建立超連結。
- 工作副本的影片和場景可能連到本機 `outputs/`。公開文件改用對應版本的 GitHub Release 附件下載網址，核對檔名、版本與檔案雜湊。未發布的成果先寫明狀態，避免連到上一版。
- 用 `git add --` 逐一指定本次檔案，檢視 `git diff --cached` 並執行 `git diff --cached --check` 和 `python3 -B tests/doc_links.py`。連結檢查按 Git 索引列出檔名，讀取工作目錄中的文件。另查外部網頁、Release 下載與頁內錨點。副本內的 `tests/delivery.py` 檢查本機交付，無法判定哪些檔案會出現在 GitHub。
- 依改動執行相關測試。提交時說明變更目的，記下 `git rev-parse HEAD`。若只要求本機提交，在此停止。

## 建立 PR 與驗證

1. 推送工作分支（`git push -u origin HEAD`），以 `main` 為目標建立或更新 PR，列出變更與測試。記下 PR 編號及網址。以下查詢在工作分支分別執行。若 `--watch` 回傳非零結束碼，先查明是檢查尚未出現、執行失敗或查詢出錯，勿繼續合併。

   ```sh
   gh pr checks --required --watch
   gh pr checks --required --json name,event,state,link
   gh pr view --json number,url,state,baseRefName,headRefName,headRefOid,isDraft,mergeStateStatus
   ```

2. 核對 PR 的來源分支、目標 `main`、最新 `headRefOid` 與本機提交。查看[文件連結檢查](https://github.com/twlongzai/kh-in-1930s/actions/workflows/doc-links.yml)的 `push` 與 `pull_request` 兩筆 `doc-links`，兩者都須為 `SUCCESS`。檢查尚未出現或仍在執行時，等待並重查。失敗時讀取日誌，依檔名與行號修正，在同一分支重測、提交並推送，重新核對最新提交。
3. 只受託建立 PR 時，交付 PR 與檢查連結，保留分支。若也受託合併，必須確認 PR 已開啟、非草稿、所有必要檢查通過且 `mergeStateStatus` 為 `CLEAN`。僅無合併衝突不足以判定可合併。

## 合併與清理

本儲存庫已啟用 **Automatically delete head branches**（`delete_branch_on_merge`）。GitHub 在 PR 合併後處理遠端來源分支。只關閉 PR 不會觸發自動刪除。

1. **核對來源。** 記下 PR 編號 `PR`、來源分支 `branch`（`headRefName`）及已通過檢查的完整 `SHA`（`headRefOid`）。對本儲存庫的工作分支，在合併前後各查一次 `git ls-remote --heads origin refs/heads/main "refs/heads/$branch"`。合併前確認來源分支存在且指向該 SHA。若提交改變，重查差異與檢查結果。若來源是 fork，改查來源儲存庫的設定與分支，勿以 `origin` 的查詢結果推斷。
2. **合併。** 執行 `gh pr merge "$PR" --merge --match-head-commit "$SHA"` 或以相同 SHA 限定合併請求。勿附加 `--delete-branch` 或手動刪除遠端分支。確認 PR 為 `MERGED` 並記下合併提交。未合併時保留分支。
3. **驗證自動刪除。** 重查遠端。指令成功且只列出 `refs/heads/main` 表示來源分支已消失，可再查看 PR 時間軸的分支刪除紀錄。若稍候重查仍存在，核對來源儲存庫的自動刪除設定（本專案用 `gh api repos/twlongzai/kh-in-1930s --jq .delete_branch_on_merge`）、分支保護與儲存庫規則，保留分支並回報。查詢失敗時不能判定已刪除。
4. **同步本機。** 執行 `git fetch --prune origin`、`git switch main`、`git merge --ff-only origin/main`，確認主版包含合併提交且與遠端一致。`--prune` 只清理失效的追蹤參照。清理本機分支前，確認它仍指向已合併的 SHA，再用 `git branch -d "$branch"`。若有額外提交則保留。回報 PR、必要檢查、合併提交、遠端自動刪除與本機同步結果。
