# 場景製作與驗證

[返回專案首頁](../README.md)　 ·　[編輯完整場景](../outputs/Takao-1930.blend)　 ·　[播放影片](../outputs/Takao-1930-4K.mp4)

專案只有一套 Blender 場景。相機、日光、店面、地面、人物、搬運及漁船動畫都儲存在同一檔案中。開啟後可直接拖曳時間軸，或以 Blender 的相機視角播放。第 274 格適合看行人，第 1052 格可看兩名搬運工。

## 本機環境

本機主要專案目錄為 `~/projects/confludata/kh-in-1930s`。以下指令皆從該目錄執行。製作環境為 Apple Silicon、Blender 5.3.1、Python 3.13，以及含 VideoToolbox 的 FFmpeg 和 ffprobe。重建招牌需要 macOS 的宋體字型。已附的虛擬環境與素材可直接使用。

```zsh
cd ~/projects/confludata/kh-in-1930s
export BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
source .venv/bin/activate
uv pip check --python .venv/bin/python --offline
```

換機後若需建立 Python 環境，可執行 `uv venv --python 3.13 .venv` 與 `uv pip install -r src/requirements.txt`。一般 Python 負責網格生成、影格檢查和編碼，含有 `bpy` 的腳本由 Blender 執行。

## 先確認場景與 Metal

```zsh
"$BLENDER" -b --factory-startup --disable-autoexec outputs/Takao-1930.blend --python-exit-code 1 -P tests/packed.py
"$BLENDER" -b --factory-startup --disable-autoexec outputs/Takao-1930.blend --python-exit-code 1 -P src/render.py -- preview 50 16 274 627 1052
```

試渲參數依序為解析度百分比、每像素取樣數和格號。檔案會放進 [previews](../previews/)，不會改動正式影格。渲染腳本只啟用 Metal 裝置。測試如需單獨檢查 Metal，可執行 `xcrun swift tests/MetalProbe.swift` 或以空白啟動參數執行 `"$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/cycles.py`。

## 從素材重建場景

[場景生成](takao.py)和[幾何工具](geo.py)建立基本街廓、港灣、行人與招牌。尺度為公尺，X 正向朝東、Y 正向朝北，Z 軸向上。[相機路線](camera.py)在第七段直接讀取[搬運動作](freight.py)的跟拍軌跡。

```zsh
src/make.sh
src/build.sh --out work/rebuilt/Takao-1930.blend
```

第一行在 [work](../work/) 產生網格、分組、字圖和相機資料，並更新 [logs](../logs/) 的鏡頭表。第二行讓 Blender 從空白場景開始，透過 [blend.py](blend.py) 建立模型與光線，再由 [build.py](build.py) 一次加入街屋細節、車轍、人物表演和碼頭貨運，最後封裝 50 張影像。此例將重建結果另存到工作目錄。若省略 `--out`，便會覆寫正式場景 [outputs/Takao-1930.blend](../outputs/Takao-1930.blend)。

表面素材在 [assets](../assets/)，臉型與膚色資料在 [assets/head](../assets/head/)，來源見[材質表](../refs/材質表.md)。新建工作目錄只需複製 `src`、`assets`、`tests` 並備妥 Python 環境，即可執行上述建模流程。

## 正式影格、影片與預覽

```zsh
.venv/bin/python src/production.py 3 16
.venv/bin/python src/finish.py
.venv/bin/python src/proofs.py
```

[production.py](production.py) 以三個 Blender 程序分批渲染，每像素 16 次取樣。正式輸出共 1,440 張 4K PNG，約占 35.9 GB。若所有影格都已就緒，續渲會顯示 `0 pending`。若場景或取樣數有變，請另用工作目錄，或先把既有 `frames` 和對應的 `logs` 留存，再為新場景生成鏡頭表與影格，避免混用不同批次。

[finish.py](finish.py) 用第 1 至 1,440 格建立 HEVC 影片與九個章節。[proofs.py](proofs.py) 從成片擷取九景、步態和搬運預覽。兩個步驟都會更新 [outputs](../outputs/) 中的同名檔案。

## 驗證方式

```zsh
"$BLENDER" -b --factory-startup --disable-autoexec outputs/Takao-1930.blend --python-exit-code 1 -P tests/gait_final.py
.venv/bin/python tests/movie.py | tee logs/movie.log
.venv/bin/python tests/delivery.py
```

- [場景檢查](../tests/packed.py)核對相對路徑、50 張內嵌貼圖、臉部動畫、相機與貨箱位置。
- [步態檢查](../tests/gait_final.py)依正式場景的網格檢查腳掌接地，以及行人與周圍人物、建築和樹木的交叉情形。
- [成片檢查](../tests/movie.py)逐格讀取 PNG 的 Cycles 資料，完整解碼影片，核對時間、章節、切點、亮度與色彩。
- [交付檢查](../tests/delivery.py)核對文件連結、預覽、場景雜湊與正式影格目錄。[重建比對](../logs/rebuild-check.log)記載獨立重建後的街道及碼頭畫面差異。

正式 PNG 保留渲染時的原始檔名與時間資訊。[渲染設定](../logs/production.json) 的 `scene` 與 `sha256` 對應目前可編輯的場景，`render_source` 保留這批影格輸出當時的來源檔名和雜湊。渲染時的紀錄只供查考，執行程式不需依照當時的絕對路徑尋找檔案。
