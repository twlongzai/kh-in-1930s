---
name: rebuild-takao-1930s
description: 在 kh-in-1930s 考證、重建或驗收約 1930 年的高雄街景與港灣。用於鹽埕街屋、人物步態與碼頭搬運的修改和試渲、Blender Cycles + Metal 的 4K 漫遊影片製作、查進度、續渲、重編碼，以及追溯原 v1 的 Mac 漫遊流程。
---

# 重建 1930 年代高雄街景

**初版即現行動畫版（原 v2）。** 先看[專案首頁](../../../README.md)和[製作說明](../../../src/README.md)，確認使用者要的成果、來源批次與停止位置。兩版曾用過相同的檔名。原 v1 的靜態人物、原生 Metal 影片與 Mac 互動程式已撤下。

| 任務 | 起點與停止位置 |
|---|---|
| 說明沿革、考證或列出原 v1 缺件 | 查[史料與鏡頭表](references/scene.md)或[原 v1 清點表](references/native-metal.md)。只做查考時不建副本、不啟動渲染。 |
| 只查進度、是否缺格或既有交付 | 在指定批次執行下方唯讀查詢，按需加跑[交付檢查](references/production.md)。不要呼叫 production、finish 或完整 movie 測試。 |
| 試看現有場景、握把或指定影格 | 用 `packed`，依[試渲流程](references/production.md)產生所需對照圖就停止。 |
| 改場景、人物、鏡頭或從素材重建 | 用 `rebuild`，依[共用建模](references/scene.md) → [動畫與精修](references/animation.md) → [驗收與試渲](references/production.md)。完整重製要留十輪真實修改紀錄。 |
| 從已封裝場景重渲整片 | 用 `packed`，通過場景、Metal 與代表格檢查後，依[正式製作](references/production.md)輸出 1,440 格。 |
| 中斷續渲、重編碼或完整解碼驗證 | 先確認既有批次。續渲指定工作副本時可原地補格。保留正本、重編碼或執行會寫入紀錄的驗證時，先用 `batch` 複製，再從[既有影格檢查](references/production.md)開始。 |

## 先定位專案與批次

下列指令用 zsh。預設從本機專案開始，若指定其他批次，將 SOURCE 改為該批次的絕對路徑。原始目錄有這份 Skill，工作副本沒有。每次開新 shell 都要重設變數與函式，續做時直接切回已記錄的批次，勿重建空目錄。

```zsh
set -eo pipefail
PROJECT="$HOME/projects/confludata/kh-in-1930s"
SKILL="$PROJECT/.codex/skills/rebuild-takao-1930s"
SOURCE="$PROJECT"
export BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
export PYTHONDONTWRITEBYTECODE=1
takao_scene() {
  "$BLENDER" -b --factory-startup --disable-autoexec outputs/Takao-1930.blend --python-exit-code 1 -P "$@"
}
cd "$SOURCE"
```

只查進度時執行第一行。要同時核對既有影片的 SHA-256 時改用第二行。[status.py](scripts/status.py) 只讀檔案，不啟動 Blender。若該批次沒有 .venv，可從該目錄用 `"$PROJECT/.venv/bin/python"` 執行。零缺格仍需通過 `--ready` 才可編碼。

```zsh
.venv/bin/python -B "$SKILL/scripts/status.py"
.venv/bin/python -B "$SKILL/scripts/status.py" --movie
```

## 僅在需要新副本時執行

[stage.py](scripts/stage.py) 的 `rebuild` 帶入原始碼和素材，`packed` 多帶入已封裝場景、招牌圖和鏡頭資料。**兩者的 frames 都是空的**。`batch` 保留既有影格、清單、日誌、成片和檢視圖，適用於驗證或補格。先確認來源已停止寫入，預留完整複本的空間。macOS 優先採用檔案系統複製，目的地必須在來源之外且尚不存在。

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

記下腳本印出的絕對路徑。套件已快取時可在 uv venv 與 uv pip install 加 `--offline`。專案 Python 用 NumPy 與 Pillow，含 `bpy` 的腳本交給 Blender。工作副本內的製作說明可能沿用原機的 cd 範例，執行前以 `pwd` 確認仍在目標批次。

## 渲染前確認 Metal

在要建模或渲染的工作副本內測試。只查檔案、解碼或重編碼可略過。執行下列命令會寫入測試圖與日誌。

```zsh
"$BLENDER" --version
xcrun swift tests/MetalProbe.swift 2>&1 | tee logs/metal-probe.log
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/cycles.py 2>&1 | tee logs/blender-metal.log
```

Swift 要讀回 64 × 64 三角形的綠色中心與黑色背景。Blender 5.3.1 的 Cycles 測試應顯示 `METAL True`、`CPU False`，且 480 × 270、8 spp 的 PNG 亮度檢查通過。若無裝置或測試失敗，核對當次環境、執行檔與裝置列表，暫停正式渲染。過去在 Full Access 的測試結果不能代替本次驗證。

交付時列出批次目錄、成果、執行過的驗證與未測項目。保留「約 1930 年高雄街景・3D 推想復原」及推估範圍。只在使用者要求更新正本時才替換正式檔案。
