# 將已驗收的修訂版整合回主專案

只有使用者指定取代正本時才執行。完整移交現成影片時保留封裝檔、影格、影片及渲染來源紀錄，避免重新儲存 Blender 或重新編碼造成雜湊失配。

## 確認來源與回復點

1. 依 [SKILL.md](../SKILL.md) 設好環境，將 SOURCE 設為待整合的絕對路徑。用實體路徑或 `samefile` 確認它與 PROJECT 彼此獨立，兩邊都已停止寫入。查 `git status --short`、未追蹤檔、容量、隱藏檔與連結，清點來源副本未帶入的正式腳本。
2. 在 SOURCE 用主專案的 Python 執行下列檢查。若來源使用舊版測試，另以整合後的驗收規則驗證。缺影格或雜湊不符時先釐清批次，不能用改寫原始清單補救。

```zsh
cd "$SOURCE"
"$PROJECT/.venv/bin/python" -B "$SKILL/scripts/status.py" --movie
"$PROJECT/.venv/bin/python" -B tests/delivery.py
python3 -B "$SKILL/scripts/check_history.py" --final
```

3. 在主專案外另存將被變更的全部資料，包括忽略檔、未提交的文件、腳本與 Skill。APFS 可用 `/bin/cp -cRp` 建立獨立副本，確認檔案可讀、數量與雜湊相符。備份不與正本共用可寫硬連結。保留使用者的原始修訂目錄。

## 成套替換

- 在同一磁碟的全新暫存目錄組合 `src/`、`tests/`、`work/`、`assets/`、`refs/`、首頁、`outputs/`、`frames/`、`logs/`、`previews/` 和 `checks/`。相同素材可沿用。比較差異後補回仍有效的共用工具，例如 `work/performers/test.sh`。遷移可重用的測試到 `tests/`，更新相對路徑。保留對照、修訂差異、日誌及文獻快照。留在原批次的一次性改稿或產製腳本不得在主目錄重播。
- 將整組舊目錄移到主專案外，再依對應位置換入新目錄。避免以逐檔覆蓋留下舊產物。保留主專案的 Git、虛擬環境與其他 Skills，合併指定 Skill 的改動。中途失敗依相反順序還原，驗收不符時先隔離有問題的資料再從同一回復點還原。
- 同步首頁、製作說明、史實與專題筆記、Skill 使用方式和測試。沿用考證成果時保留史料原意，交代對照圖中各版本的身分。歷史日誌與 PNG 的 File 欄可保留產製時路徑。新程式依當前專案相對位置尋檔，新檢查另寫到 `logs/integration/`。

## 從主目錄驗收

1. `cd "$PROJECT"`，確認 Python 環境，逐檔比對來源與主目錄的成片、封裝場景、1,440 張 PNG 及預覽。執行 `.venv/bin/python -B "$SKILL/scripts/status.py" --movie --ready`，核對所有 Metal 紀錄及影格。
2. 依[製作與驗收](production.md)跑 Metal、封裝場景、修訂內容、步態、軌道及人物測試。每鏡選一張原格試渲至全新檢查目錄，比對正式影格。不要覆蓋 frames。另建 rebuild 副本從素材生成並核對網格、字圖、鏡頭和試渲。
3. 保存舊的影片檢查報告後，完整解碼並核對九章和切點。若有本專案的九鏡對照頁，執行 `tests/viewer.zsh` 測試桌面與窄螢幕。執行文獻 `--final` 與 `tests/delivery.py`，檢查三種副本和 Skill 連結。交付時註明回復點、保留的來源、實測範圍與限制。

## 提交 GitHub 文件前

- 從各文件所在位置連到 Git 追蹤的檔案或目錄，包含三張正式預覽。僅存於本機的 `frames/`、`checks/`、`logs/`、`previews/` 等資料以行內程式碼記錄路徑，不建立超連結。
- 工作副本的影片和場景可能連到本機 `outputs/`。公開文件改用對應版本的 GitHub Release 附件下載網址，核對檔名、版本與檔案雜湊。未發布的成果先寫明狀態，避免連到上一版。
- 在含 Git 的主專案根目錄，將本次要交付的檔案納入索引後執行 `python3 -B tests/doc_links.py`。另查外部網頁與 Release 下載是否可用。副本內的 `tests/delivery.py` 檢查本機交付，無法判定哪些檔案會出現在 GitHub。
