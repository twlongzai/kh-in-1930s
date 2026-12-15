# 考證修訂版的場景製作與驗證

[返回專案首頁](../README.md)　 ·　[下載 Blender 場景檔](https://github.com/twlongzai/kh-in-1930s/releases/download/v1.0.0/Takao-1930.blend)　 ·　[下載 4K 漫遊影片](https://github.com/twlongzai/kh-in-1930s/releases/download/v1.0.0/Takao-1930-4K.mp4)　 ·　[逐鏡史實與推論](../refs/史實參考文獻.md)

主專案只有一套正式場景。相機、日光、店面、地面、人物、搬運及小船動畫都在同一個 Blender 檔案中。開啟後可直接拖曳時間軸。第 274 格看行人，第 627 格看右起「金物店」與直書「細工製造」，第 1052 格看兩名搬運工。

## 檢查文件連結

在 Git 專案根目錄執行 `python3 -B tests/doc_links.py`。[連結檢查程式](../tests/doc_links.py)會按 Git 追蹤的檔名和目錄驗證相對連結及圖片。即使本機有檔案，只要 Git 未追蹤，檢查就會指出問題。新增公開文件或圖片時，先將檔案加入 Git 暫存區再檢查。外站、Release 附件和頁內定位另行核對。

修改首頁或本製作說明後，在主專案根目錄跑 `python3 -B .codex/skills/rebuild-takao-1930s/scripts/check_versions.py`。這會分別在臨時目錄套用 v2、v3、v4，並驗證 v4 素材及各版文獻，結束後自動清理。這一步不驗證 Blender 動作或成片。

## 從主目錄檢查現有成果

本機使用 Apple Silicon、Blender 5.3.1、Python 3.13、支援 VideoToolbox 的 FFmpeg 和 ffprobe。重建招牌需要 macOS 的宋體字型。以下各節沿用同一個 zsh 環境。先在有 Skill 的主專案根目錄開啟終端機，依目標版本設定 SOURCE。

```zsh
set -eo pipefail
PROJECT="$(pwd -P)"
test -f "$PROJECT/.codex/skills/rebuild-takao-1930s/SKILL.md"
SKILL="$PROJECT/.codex/skills/rebuild-takao-1930s"
SOURCE="$PROJECT"  # v4 用 "${PROJECT}-v4"，v2、v3 分別改用對應的尾碼
cd "$SOURCE"
export BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
export PYTHONDONTWRITEBYTECODE=1
takao_scene() {
  "$BLENDER" -b --factory-startup --disable-autoexec outputs/Takao-1930.blend --python-exit-code 1 -P "$@"
}
test -f "$SOURCE/src/production.py"
pwd
if [[ -x .venv/bin/python ]]; then
  uv pip check --python .venv/bin/python --offline
  if [[ -f outputs/Takao-1930.blend ]]; then
    .venv/bin/python -B "$SKILL/scripts/status.py"
  fi
fi
```

只有程式和素材時直接依下一節建立 `rebuild` 副本。若場景已有成片、正式清單、預覽及影片驗證日誌，才執行下方的交付查核。尚未合片時，使用 `check_history.py` 不加 `--final`。正式編碼前另執行 `.venv/bin/python -B "$SKILL/scripts/status.py" --ready` 驗證全部 PNG 和 Metal 紀錄。

```zsh
.venv/bin/python -B "$SKILL/scripts/status.py" --movie
python3 -B "$SKILL/scripts/check_history.py" --final
.venv/bin/python -B tests/delivery.py
```

## 選擇副本

| 模式 | 副本用途 | 隨附資料 |
|---|---|---|
| `packed` | 試渲或原樣重渲 | 已封裝場景、招牌字圖與字樣清單、相機和鏡頭表。正式影格目錄為空。 |
| `rebuild` | 改模型、人物、動作或從素材重建 | 原始碼、素材、測試、製作工具和文獻。需先建立場景。 |
| `batch` | 續渲、重新編碼或完整驗收 | 既有場景、成片、影格、渲染清單、日誌、預覽及驗收資料。 |

`packed` 另有 `logs/packed-source.json` 可供比對。試渲結果的 `review.json` 記錄場景雜湊、取樣設定與各格鏡位。[步態與材質 v4](../README.md#motion-v4)在新副本還要複製四張來源圖。人物與街廓 v3 見[試渲與重建](../README.md#people-v3)。碼頭 v2 的重建步驟見[專案首頁](../README.md#quay-v2)，請另跑 `tests/quay_view.py` 和 `tests/freight_contact.py`。

新副本放在主專案外。依需要改第一行。接續已存在的副本時，直接進入其目錄，不需重做這一步。

```zsh
mode=packed
BATCH="$(mktemp -d "$PROJECT/../takao-run.XXXXXXXX")/scene"
python3 -B "$SKILL/scripts/stage.py" "$mode" "$BATCH" --source "$SOURCE"
cd "$BATCH"
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r src/requirements.txt
uv pip check --python .venv/bin/python --offline
```

一般 Python 負責網格生成、影格檢查和編碼，含有 `bpy` 的腳本交給 Blender。資料夾不含主專案的虛擬環境或 Skill。以下產生檔案的步驟都在新副本執行。

## 測試 Metal 與從素材重建

需要建模或渲染時先測試 Metal。Swift 應讀回綠色三角形，Blender 應顯示 `METAL True`、`CPU False` 並通過測試圖檢查。

```zsh
xcrun swift tests/MetalProbe.swift 2>&1 | tee logs/metal-probe.log
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/cycles.py 2>&1 | tee logs/blender-metal.log
```

**以下兩行只在 `rebuild` 副本執行。** 先把 `refs/史實參考文獻.md` 存一份獨立快照。每次修改或重建都要更新同批文獻，逐鏡核對史料、推論、場景設計及未確定之處。

```zsh
src/make.sh
src/build.sh
```

[場景生成](takao.py)與[幾何工具](geo.py)建立街廓、港灣、人物和招牌。尺度為公尺，X 正向朝東，Y 正向朝北，Z 軸向上。[相機路線](camera.py)在第七段讀取[搬運動作](freight.py)的跟拍軌跡。第一行在 [work](../work/) 產生網格、分組、字圖和相機資料，並更新 `logs/` 的鏡頭表。現行值為 572 組、3,459,864 個三角形及 61 筆招牌資料。

第二行從空白場景開始，透過 [blend.py](blend.py) 建立模型與光線，再由 [build.py](build.py) 加入立面、車轍、人物表演和碼頭貨運，主版、v2、v3 封裝 50 張影像，v4 封裝 54 張，寫入 `outputs/Takao-1930.blend`。表面素材在 [assets](../assets/)，臉型與膚色在 [assets/head](../assets/head/)，來源見[材質表](../refs/材質表.md)。只想另存模型可指定 `src/build.sh --out work/rebuilt/Takao-1930.blend`，下節驗收仍以副本的正式場景為準。

## 重開模型與試渲

在 `packed` 或已建好的 `rebuild` 副本執行。最後兩行將原生 4K 代表格存入新的 `checks/sample/`。若名稱已使用，請另取名稱。只驗證場景時可省略最後兩行。

```zsh
takao_scene tests/packed.py 2>&1 | tee logs/reopen.log
takao_scene tests/edition.py 2>&1 | tee logs/edition.log
takao_scene tests/packed_people.py 2>&1 | tee logs/packed-people.log
takao_scene tests/quay_clearance.py 2>&1 | tee logs/quay-clearance.log
if [[ -f src/quay_v2.py ]]; then
  takao_scene tests/quay_view.py
  takao_scene tests/freight_contact.py
fi
if [[ -f src/groom.py ]]; then
  takao_scene tests/groom.py
  takao_scene tests/cloth.py
  takao_scene tests/wrist_motion.py
  takao_scene tests/freight_contact.py -- --subframes
  if [[ -f work/scene.bin && -f work/groups.json ]]; then
    .venv/bin/python -B tests/roof_blocks.py
  else
    echo '缺少編譯檔，另在完整重建副本驗證街廓幾何。'
  fi
fi
if [[ -f src/transfer.py ]]; then
  for check in photo_binding eye_motion carrier_gait; do
    takao_scene "tests/$check.py" 2>&1 | tee "logs/$check.log"
  done
fi
takao_scene tests/gait.py 2>&1 | tee logs/gait.log
takao_scene tests/gait_final.py 2>&1 | tee logs/gait-final.log
takao_scene "$SKILL/scripts/review.py" -- sample 274 627 1052
.venv/bin/python -B "$SKILL/scripts/check_review.py" sample
```

- [封裝檢查](../tests/packed.py)核對貼圖、臉部綁定、相機與貨箱位置。[修訂內容](../tests/edition.py)檢查上屋、小船、招牌、官署材質和碼頭集合。
- [步態](../tests/gait.py)與[最終網格](../tests/gait_final.py)檢查腳掌接地和行人碰撞。[巡查與草帽](../tests/packed_people.py)及[軌道淨空](../tests/quay_clearance.py)涵蓋巡查的帽簷、眼鏡和兩名抬工在 144 個整格的相交測試。
- 低解析度試看可用 `takao_scene src/render.py -- preview 50 16 274 627 1052`，依序指定解析度百分比、每像素取樣數和格號。輸出在 `previews/`，同格會覆寫。要檢查握把可執行 `takao_scene "$SKILL/scripts/review.py" -- dock 1007 1024 1112 --grips`。

## 正式渲染與驗收

新製作先通過試渲及文獻檢查。中斷的 `batch` 副本先執行 `.venv/bin/python -B "$SKILL/scripts/status.py" --check-resume`，查明影格來源和完整性。**只有新渲染或確有缺格時**才執行下一行。場景、取樣、渲染程式或設定有變時請另開空批次。

```zsh
.venv/bin/python -u src/production.py 3 16 2>&1 | tee -a logs/production.log
```

[production.py](production.py) 使用三個 Blender 程序、每像素 16 次取樣。已有完整影格時直接從以下步驟開始。[finish.py](finish.py) 寫入 HEVC 影片與九章，[proofs.py](proofs.py) 擷取九景、步態和搬運預覽。完整[影片測試](../tests/movie.py)會更新影格 CSV 和 ffprobe 資訊。

```zsh
.venv/bin/python -B "$SKILL/scripts/status.py" --ready
.venv/bin/python src/finish.py 2>&1 | tee logs/encode.log
.venv/bin/python src/proofs.py 2>&1 | tee logs/proofs.log
.venv/bin/python tests/movie.py 2>&1 | tee logs/movie.log
python3 -B "$SKILL/scripts/refresh_links.py"
```

恢復連結後逐鏡對照本批次畫面，核對圖說、文獻與兩份 README，移除未製作項目的暫存標記。副本若另有九鏡離線對照頁，可執行 [tests/viewer.zsh](../tests/viewer.zsh) 用 Chrome 測試桌面與窄螢幕。最後執行[交付檢查](../tests/delivery.py)。

```zsh
python3 -B "$SKILL/scripts/check_history.py" --final
.venv/bin/python -B "$SKILL/scripts/status.py" --movie
.venv/bin/python -B tests/delivery.py
```

## 版本與查驗紀錄

[十輪修改紀錄](../outputs/十輪修改紀錄.md)和[九鏡修訂對照](../outputs/九鏡修訂對照.html)可用來比較整合前後的畫面。下載 HTML 後以瀏覽器開啟。完整製作目錄另有九鏡差異紀錄 `logs/rebuild-check.log`。`checks/history/` 保留當時文獻原稿，快照中的相對連結以 `refs/` 為起點。整合後的九鏡試渲與獨立重建結果分別存於 `logs/integration/pixels.log` 和 `logs/integration/rebuild.log`。

場景沿用產製時的 `初版考證修訂` 標記。本機渲染清單 `logs/production.json` 中的 `scene` 與 `sha256` 對應這個封裝檔。全部正式 PNG 由它直接渲染，沒有轉封裝用的 `render_source` 欄位。原始 PNG 與製作日誌中的絕對路徑記載當時位置，程式從目前專案讀取檔案。請勿為改名重存已驗收的 Blender 場景，否則會改變雜湊。
