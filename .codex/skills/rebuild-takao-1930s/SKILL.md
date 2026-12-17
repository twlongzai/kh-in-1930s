---
name: rebuild-takao-1930s
description: 從 kh-in-1930s 的現行素材一次重建約 1930 年高雄街景，製作 Blender 場景、4K 漫遊、人物及街廓特寫。也適用於逐鏡考證、修改模型與動作、獨立審圖退修、跨代理 Blender 排程、兼顧網頁操作與 4K 60fps 播放、查進度、補格、交付驗收、整合及專案 PR。
---

# 重建 1930 年代高雄街景

以含本 Skill 的專案根目錄為唯一來源。先看[首頁](../../../README.md)與[製作說明](../../../src/README.md)。九張[獨立重繪](../../../assets/illustrations/README.md)各存一次，四張直接用於人物材質。不要尋找舊版目錄、套用差異檔或把舊影格拼入新批次。保留「約 1930 年高雄街景・3D 推想復原」和推估範圍。

## Blender 排程與中斷恢復

- **所有代理共用一個佇列，總上限三個名額。** 子代理可平行考證、寫程式、檢視既有圖片。需要 Blender 時，將批次、用途、腳本與格號交給主代理透過 [queued_blender.py](../../../src/queued_blender.py) 派工。同一台 Mac、同一使用者的各份副本共用上限。只有同一控制程序的正式渲染可以並行，建置、封裝、預覽、特寫、重開與自動檢查各自獨占佇列。
- **先查舊工作。** 佇列只管理經此入口啟動的工作。首次派工、重啟或切換批次前，用活動監視器或 `ps -axo pid,ppid,command` 核對批次路徑與父子程序。等先前的控制程序、排隊中的啟動器和 Blender 子程序都退出後再派工。
- **網頁操作與 4K 60fps 播放優先。** 從單工開始。所有螢幕休眠、Mac 仍在運作且資源連續穩定 60 秒，才增加一個名額。任一螢幕亮著或狀態不明時，額外程序寫完當格就退出。此時若連續三次測得 CPU ≥ 90% 或 GPU ≥ 95%，剩下的一個程序也會暫停。依[前景流暢度驗收](references/production.md#foreground)實測，專案成片維持 4K 24fps。
- **區分派工與退出門檻。** 約每 5 秒取樣一次。只在記憶體壓力正常、Swap 用量未增加、估計記憶體與 CPU 使用率各低於 75%、GPU 使用率低於 80% 時派工或重試。估計記憶體用量達 90% 或壓力危急時，要求全部正式渲染程序寫完當格後退出。暫停或退出後，派工條件連續滿足 60 秒才恢復。詳細規則見[共用排程](../../../src/README.md#blender-共用排程)。
- **說明等待原因。** 先查當批次的 `logs/blender-queue.jsonl`。若控制程序仍在等待或暫停，依[首頁的本機資源限制](../../../README.md#本機資源限制)說明原因，不另開工作。若出現 `blocked`，先排查監測失敗、來源異動或連續三次退出都沒有完成影格的原因。只有正式渲染能逐格暫停，預覽、封裝及其他 Blender 檢查只在啟動前受限。
- **中斷後先驗證再補格。** 查當批次 `logs/blender-queue.jsonl` 的工作類型、PID、起訖時間、退出碼、記憶體壓力、交換空間與格號。確認已停止寫入，再依[續渲與交付](references/production.md)執行 `status.py --check-resume`。只補通過來源與完整性檢查後列出的缺格。編碼前執行 `status.py --ready`。唯讀查進度不啟動佇列。

## 一次產出

要求從素材重建現行內容時，在根目錄執行以下一條命令。需要 Apple Silicon、Metal、Blender 5.3.1、Xcode 命令列工具、宋體、uv、ffmpeg 及 ffprobe。腳本會建立獨立目錄和 Python 3.13 環境，將本 Skill 與製作素材一起複製進去。之後的試渲、驗收及圖集製作都由副本內的程式執行，完成後可從該目錄用同一行命令再次重建。

```zsh
python3 -B .codex/skills/rebuild-takao-1930s/scripts/rebuild.py --workers 1
```

[rebuild.py](scripts/rebuild.py) 從乾淨副本核對圖檔和文獻、探測 Metal、編譯網格、封裝場景、重開測試、試渲與檢查。接著產生 1,440 格、60 秒 4K HEVC、九章、四張成片取樣、連續動作及放大圖、[全片索引](../../../src/screening.py)和離線圖集。查看列印的目錄，逐步紀錄在 `logs/steps.jsonl`，影像在 `outputs/` 和 `checks/`。若只做場景與試渲用 `--preview`。可用 `--output` 指定在專案外且尚不存在的目錄。

一鍵重建以 `--workers` 設定正式渲染的並行上限，可選 1、2 或 3，省略時使用 1。這個值會覆蓋環境中的 `TAKAO_PRODUCTION_LIMIT`。實測資源穩定後再逐步提高上限。

每次先渲 46 張市街與港區的 4K 原鏡位、6 個搬運時點與 12 張 1,408 × 480 的握把近照，再另設機位拍 59 張人物近照及 11 張港口、搬運與街廓檢查圖。完整重建後從 `outputs/看圖.html` 輸入格號，或從 32 張特寫選「同格原景」。圖集直接讀取 `frames/`，按左右鍵逐格看，按 `1`、`2` 切到原尺寸和兩倍放大。`--preview` 只顯示已有的圖。技術機位的無模糊畫面與成片取樣分欄顯示。模型和動畫來自 `src/`，無須取回任何外部腳本或不同批次的成果。

59 張人物近照每像素取樣 512 次。[人物特寫複核](scripts/portrait_repeat.py)另開 Blender，以相反順序重拍。發現明顯差異時單獨重開該鏡，核對後只保留一張完整的原始渲染圖。`logs/portrait-repeat.json` 列出差異位置、像素數及採用圖檔的雜湊。仍須肉眼查看眼神、指節、衣褶和背景。

[正式影格複核](../../../src/film_repeat.py)另開程序倒序重渲 1,440 格。每格比較 RGB 差異，遇到局部消失或整段漏畫時，另開程序依序重拍有疑問的格子。採用圖還要與 52 張獨立試渲的 4K 原鏡位比對。只保留一組 4K 原格。完整製作需預留兩輪全片渲染時間。查 `logs/film-repeat.json` 和 `logs/film-repeat.log`，到圖集核對重拍格及前後動作。驗證既有複核紀錄可用 `.venv/bin/python -B src/film_repeat.py --verify`，不會啟動 Blender。

遇到失敗，從最後一步的日誌找出原因。重建場景要另起空目錄。若只有正式渲染中斷，依[續渲與交付](references/production.md)在該批次核對來源與缺格，保留可用影格。只驗證輸入或修改建置流程時執行 `python3 -B .codex/skills/rebuild-takao-1930s/scripts/check_sources.py`，它會另建一次乾淨副本，不啟動 Blender。

## 依任務選取範圍

| 使用者需求 | 做法 |
|---|---|
| 查進度、缺格、既有成果 | 在目標批次用專案 Python 執行 [status.py](scripts/status.py)，`--movie` 另核對影片，`--ready` 完整驗證影格。只查詢不渲染、不改文件。 |
| 考證或只更新文獻 | 依[文獻流程](references/history.md)與[九鏡表](references/scene.md)逐鏡處理。只查史料不啟動製作。 |
| 看現有場景、指定格或人物特寫 | 建立 `packed` 副本，依[試渲與近景](references/production.md#details)出圖，核對同一封裝的雜湊。 |
| 修改場景或動作 | 先留文獻快照，在 `rebuild` 副本依[共用建模](references/scene.md)、[人物與動畫](references/animation.md)製作。局部修改只查受影響的鏡頭，完整重新設計時依實際輪次記錄。 |
| 寫實度檢查與退修 | 依[獨立審圖](references/animation.md#quay-review)把當輪原格、近景和動作交給未參與建模的審圖者。以格號、座標和可見缺陷要求建模者修正，再重建、同鏡位複查並檢查前後格。按委託的品質與時限停止。不得用靜圖、模糊或技術檢查代替實際驗收。 |
| 補格、重編碼或驗證 | 要保留正本時用 `batch` 副本，從[既有影格檢查](references/production.md)開始。 |
| 更新主專案 | 只有受託才依[成套整合](references/integration.md)更新。每項只保留最新來源與相符的交付物。 |
| 提交、建立或合併 PR | 依 [Pull Request 流程](references/pull-request.md)操作。只要求提 PR 時不啟用 Auto-merge。受託合併時，核對最新提交的兩筆 `doc-links`。確認自動合併成功且 GitHub 已刪除遠端來源分支後，切回並同步本機 `main`。確認本機來源分支仍指向已併入 `main` 的 PR 來源提交，再用 `git branch -d -- "$branch"` 刪除並回報結果。若有額外提交或檢查失敗，保留分支並說明原因。 |

每次調整模型、材質、攝影機或動畫，先依[文獻流程](references/history.md)留存舊稿，每輪同步更新同批次的 `refs/史實參考文獻.md`。已定稿場景的原樣重建沿用當前文獻並複核。交付時分開說明量測、實際目視範圍、未驗證項目及殘留問題。

## 正式成果封存

1. 受託正式封存時，核對同批成片和場景，保留 `outputs/` 原檔。記下對應的完整 Git commit SHA。若只能確認封存當下的主版，在兩份 README 註明此限制。
2. 新建本機 `releases/YYYY-MM-DD/`，同日再次封存時加上短版 SHA，不覆寫舊版。複製 `Takao-1930-4K.mp4` 與 `Takao-1930.blend`，在該目錄執行 `shasum -a 256 Takao-1930-4K.mp4 Takao-1930.blend > SHA256SUMS` 和 `shasum -a 256 -c SHA256SUMS`。在封存的 `README.md` 記錄日期、版本連結、完整 SHA、檔案大小、SHA-256 與驗證方式。
3. 在 Google Drive 的 [kh-in-1930s/releases](https://drive.google.com/drive/folders/1GKwvvCKsBze9TTNEtt1NxCyKG_9So73-) 建立同名子目錄，只上傳上述四個檔案。確認知道連結的任何人都有檢視及下載權限，逐檔核對大小和 SHA-256，並以未登入狀態驗證目錄及下載。
4. 驗證成功後，更新[根目錄 README](../../../README.md)頂端的最新封存資料夾、成片、場景與校驗檔連結，並同步更新封存日期、完整 Git commit SHA 和兩份原檔的 SHA-256。若驗證失敗，保留上一版連結並回報原因。正式成果以 Google Drive 為準，本機 `releases/` 不提交至 Git。

## 手動作業環境

在主專案根目錄用 zsh 設定。自訂 Blender 路徑時，將 `TAKAO_BLENDER_BIN` 設為實際執行檔的絕對路徑，`BLENDER` 保持指向佇列。只讀操作停在第一段。要另建副本時才執行第二段。新 shell 要重新設定變數，續做時切到既有批次。

```zsh
set -eo pipefail
PROJECT="$(pwd -P)"
SKILL="$PROJECT/.codex/skills/rebuild-takao-1930s"
SOURCE="$PROJECT"
export TAKAO_BLENDER_BIN="${TAKAO_BLENDER_BIN:-${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}}"
export BLENDER="$PROJECT/src/queued_blender.py"
export TAKAO_PRODUCTION_LIMIT=1
export PYTHONDONTWRITEBYTECODE=1
takao_scene() {
  "$BLENDER" -b --factory-startup --disable-autoexec outputs/Takao-1930.blend --python-exit-code 1 -P "$@"
}
```

```zsh
mode=packed  # 按任務改為 rebuild 或 batch
df -h "$PROJECT/.."
BATCH="$(mktemp -d "$PROJECT/../takao-run.XXXXXXXX")/scene"
python3 -B "$SKILL/scripts/stage.py" "$mode" "$BATCH" --source "$SOURCE"
cd "$BATCH"
SKILL="$BATCH/.codex/skills/rebuild-takao-1930s"
export BLENDER="$BATCH/src/queued_blender.py"
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r src/requirements.txt
uv pip check --python .venv/bin/python --offline
```

[stage.py](scripts/stage.py) 的三種模式都會複製本專案隨附的 Skill。切換目錄後，使用副本內的檢查腳本與排程程式。`rebuild` 和 `packed` 都從空影格開始，`batch` 保留交付與原始紀錄。不要在 `packed` 內改建模型。手動建模或渲染前另跑以下檢查，確認 Swift 讀回綠色三角形，Cycles 顯示 METAL True、CPU False 且亮度測試通過。若失敗先排查裝置與執行環境。

```zsh
xcrun swift tests/MetalProbe.swift 2>&1 | tee logs/metal-probe.log
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/cycles.py 2>&1 | tee logs/blender-metal.log
```
