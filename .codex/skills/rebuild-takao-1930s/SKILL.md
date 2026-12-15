---
name: rebuild-takao-1930s
description: 在 kh-in-1930s 逐鏡考證約 1930 年的高雄街景與港灣，更新史實參考文獻，重建建築與人物動畫、修訂碼頭商船、行人交會與搬運步態，把重繪材質套用到動畫人物、依古地圖與鳥瞰圖重繪屋頂及街廓、獨立審查寫實度，使用 Blender Cycles + Metal 試渲、製作或驗收 4K 漫遊影片。適用於查進度、補格、重編碼、整合修訂版、追溯原 v1 的 Mac 漫遊流程，以及透過 Pull Request 提交本專案的變更並驗證 doc-links。
---

# 重建 1930 年代高雄街景

**預設以主專案的考證修訂版為準。** 讀取[專案首頁](../../../README.md)和[製作說明](../../../src/README.md)，確認來源、成果和停止位置。比對圖中的「初版」指整合前的動畫，原 v1 的靜態人物與原生 Metal 漫遊程式早已撤下。歷次場景和影片可能同名，依清單與雜湊辨認版本。

**每次改善或重建場景，必須同步建立或更新同一批次的 `refs/史實參考文獻.md`。** 動手前先讀[文獻流程](references/history.md)，保存舊稿並圈定受影響鏡頭。每輪修訂後對照本機檔案或網路來源，寫明史料能支持什麼、哪些是推論與設計，再執行 [check_history.py](scripts/check_history.py)。即使只改一個細節、做到試渲就停止、沒有新史料或依原設計重建，也要完成核對。只查詢、試渲未改動的封裝場景、原樣重渲、補格、重編碼或驗證時，除非受託更新文獻，否則維持原文。

| 任務 | 起點與停止位置 |
|---|---|
| 說明沿革、考證或列出原 v1 缺件 | 查[史料與鏡頭表](references/scene.md)或[原 v1 清點表](references/native-metal.md)。只做查考時不建副本、不啟動渲染。 |
| 單獨建立、補查或修訂史實參考文獻 | 在指定目錄依[文獻流程](references/history.md)整理九鏡或更新指定範圍，核對相關筆記和首頁後停止。不啟動 Blender。 |
| 只查進度、是否缺格或既有交付 | 在指定批次執行下方唯讀查詢，按需加跑[交付檢查](references/production.md)。不要呼叫 production、finish 或完整 movie 測試。 |
| 試看現有場景、握把、人物特寫、屋頂、街廓或指定影格 | 用 `packed`，依[試渲流程](references/production.md)產生所需對照圖就停止。 |
| 改場景、人物、鏡頭或從素材重建 | 用 `rebuild`，在副本依[文獻流程](references/history.md)留存修改前的版本，再依[共用建模](references/scene.md) → [動畫與精修](references/animation.md) → [驗收與試渲](references/production.md)。完整重製要留十輪真實修改紀錄。 |
| 局部改版、重繪商船、人物或街廓 | 分清指定的是獨立靜圖、可編輯場景或成片。查[古圖與屋頂](references/scene.md#roofs)或[近景與退修](references/animation.md#quay-review)，用[試渲流程](references/production.md#details)重開同一批次複驗。修改交會、搬運或把重繪帶入動畫時，查[動作與材質](references/animation.md#motion-v4)。只改局部按實際輪次記錄。 |
| 從已封裝場景重渲整片 | 用 `packed`，通過場景、Metal 與代表格檢查後，依[正式製作](references/production.md)輸出 1,440 格。 |
| 中斷續渲、重編碼或完整解碼驗證 | 先確認既有批次。續渲指定工作副本時可原地補格。保留正本、重編碼或執行會寫入紀錄的驗證時，先用 `batch` 複製，再從[既有影格檢查](references/production.md)開始。 |
| 將完成的修訂版整合為主專案 | 依[整合與回復](references/integration.md)核對來源、備份、成套替換，再從主目錄和獨立副本驗收。 |
| 提交專案變更、建立或合併 PR | 依 [Pull Request 流程](references/pull-request.md)操作。只要求提 PR 時，不啟用 Auto-merge，回報連結與檢查結果後停止。受託合併至 `main` 時，在檢查期間為該 PR 啟用 Auto-merge。核對最新提交的兩筆 `doc-links`、合併結果與遠端來源分支自動刪除紀錄，再同步本機。 |

若任務包含 Git 提交，先在主專案準備工作分支。只修改文件、Skill 或處理 PR 時，不必建立渲染副本、啟動 Blender 或替換本機成品。

## 先定位專案與批次

在有 Skill 的主專案根目錄開啟 zsh。要查驗或延續既有版本時，把 SOURCE 改為該批次的絕對路徑，例如 `SOURCE="${PROJECT}-v4"`。原始目錄有這份 Skill，工作副本沒有。每次開新 shell 都要重設變數與函式，續做時直接切回已記錄的批次，勿重建空目錄。

```zsh
set -eo pipefail
PROJECT="$(pwd -P)"
test -f "$PROJECT/.codex/skills/rebuild-takao-1930s/SKILL.md"
SKILL="$PROJECT/.codex/skills/rebuild-takao-1930s"
SOURCE="$PROJECT"
export BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
export PYTHONDONTWRITEBYTECODE=1
takao_scene() {
  "$BLENDER" -b --factory-startup --disable-autoexec outputs/Takao-1930.blend --python-exit-code 1 -P "$@"
}
test -f "$SOURCE/src/production.py"
cd "$SOURCE"
```

只查進度時執行第一行。要同時核對既有影片的 SHA-256 時改用第二行。[status.py](scripts/status.py) 只讀檔案，不啟動 Blender。若該批次沒有 .venv，可從該目錄用 `"$PROJECT/.venv/bin/python"` 執行。零缺格仍需通過 `--ready` 才可編碼。

```zsh
.venv/bin/python -B "$SKILL/scripts/status.py"
.venv/bin/python -B "$SKILL/scripts/status.py" --movie
```

## 僅在需要新副本時執行

[stage.py](scripts/stage.py) 的三種副本都帶入 `refs/` 和 `README.md`。`rebuild` 帶入原始碼和素材，`packed` 多帶入已封裝場景、招牌圖、字樣清單和鏡頭資料。**兩者的 frames 都是空的**。`batch` 保留既有影格、清單、日誌、成片、預覽和檢查證據，適用於驗證或補格。先確認來源已停止寫入，預留完整複本的空間。macOS 優先採用檔案系統複製，目的地必須在來源之外且尚不存在。

```zsh
mode=packed  # 按任務改成 rebuild 或 batch
df -h "$PROJECT/.."
BATCH="$(mktemp -d "$PROJECT/../takao-run.XXXXXXXX")/scene"
python3 "$SKILL/scripts/stage.py" "$mode" "$BATCH" --source "$SOURCE"
cd "$BATCH"
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r src/requirements.txt
uv pip check --python .venv/bin/python --offline
```

沿用指定批次做下一版時，SOURCE 指向該批次，選 `rebuild` 和新目錄。只有 Git 版素材時，按專案首頁的[步態與人物材質 v4](../../../README.md#motion-v4)、[碼頭 v2](../../../README.md#quay-v2)或[人物與街廓 v3](../../../README.md#people-v3)選一個差異檔，套在從主專案新建的 `rebuild` 副本。v4 另依[版本指南](../../../v4/README.md)複製四張來源圖。已有來源副本時跳過套用。勿在 `packed` 副本重建，舊清單會與新封裝不符。

修改主版 README、製作說明、差異檔或建立副本的程式後，在主專案執行 `python3 -B "$SKILL/scripts/check_versions.py"`。這個[驗證程式](scripts/check_versions.py)在獨立副本依序重播三版差異檔，檢查 v4 來源圖及各版文獻，不啟動 Blender。若文件上下文已變，從新主版副本與原先套用成功的目標文件重建相應差異段，重驗三版，保留其餘建模程式。

記下腳本印出的絕對路徑。套件已快取時可在 uv venv 與 uv pip install 加 `--offline`。專案 Python 用 NumPy 與 Pillow，含 `bpy` 的腳本交給 Blender。執行前以 `pwd` 確認所在批次。

`packed` 與 `rebuild` 的文件會標明來源版本，本專案的 Release 影片與場景下載連結改指副本的 `outputs/`，未帶入的產物先顯示為文字。成片後在副本執行 `python3 -B "$SKILL/scripts/refresh_links.py"`，只恢復已存在的目標。依[文獻流程](references/history.md)核對圖說、未產生項目與註記，再做交付檢查。準備把文件提交至 Git 時，依 [Pull Request 流程](references/pull-request.md)核對公開連結。

## 渲染前確認 Metal

在要建模或渲染的工作副本內測試。只整理文獻、查檔案、解碼或重編碼可略過。執行下列命令會寫入測試圖與日誌。

```zsh
"$BLENDER" --version
xcrun swift tests/MetalProbe.swift 2>&1 | tee logs/metal-probe.log
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/cycles.py 2>&1 | tee logs/blender-metal.log
```

Swift 要讀回 64 × 64 三角形的綠色中心與黑色背景。Blender 5.3.1 的 Cycles 測試應顯示 `METAL True`、`CPU False`，且 480 × 270、8 spp 的 PNG 亮度檢查通過。若無裝置或測試失敗，核對當次環境、執行檔與裝置列表，暫停正式渲染。過去在 Full Access 的測試結果不能代替本次驗證。

交付時列出批次目錄、成果、執行過的驗證與未測項目。改善或重建場景時，一併交付同批次文獻，列出更新的鏡號、史實依據、推論及待查事項。保留「約 1930 年高雄街景・3D 推想復原」及推估範圍。只在使用者要求更新正本時才替換正式檔案。
