# 現行初版的試渲、續渲與交付

先從 [SKILL.md](../SKILL.md) 載入變數與 `takao_scene` 函式，確認 `pwd`。新建場景從第 1 節開始。查進度、補格、驗證與重編碼先看第 3 節。範例中的 tee、預覽與編碼均在工作副本執行。用 zsh 的 `set -eo pipefail` 讓錯誤中止後續操作。

## 1. 重開場景與檢查動作

在 `packed` 副本或已完成 [建模及動畫](animation.md) 的 `rebuild` 副本內執行。核對退出狀態、數值及實際載入的 .blend。若只唯讀查核，省略 tee。

```zsh
takao_scene tests/packed.py 2>&1 | tee logs/reopen.log
takao_scene tests/gait.py 2>&1 | tee logs/gait.log
takao_scene tests/gait_final.py 2>&1 | tee logs/gait-final.log
```

- `packed.py` 核對初版標記、787 個物件、50 張內嵌影像與相對來源位元組、53 組臉部綁定、無外部函式庫、1,440 格相機位置與 144 個箱位。機位誤差 < 0.00015 m，切點快門內位移 < 0.005 m，箱位誤差 < 0.00001 m。
- `gait.py` 查 1–984 格。`gait_final.py` 查 1–1440 整格中 34 名行人與其他人、建物、設施和樹木。平掌滑移 < 0.2 mm／格、支撐高度偏差 < 4 mm、交叉配對為零。排除碎石、落葉與 8 mm 以下的地表細節。碼頭動作、子幀與手指接觸仍須另查。
- 記下穿插的格號與物件，在建模副本調整路線、時段、步幅或陳設再重建。若設計刻意改變物件數量，逐項核對變更並同步測試與文件。不要只為了通過而調整斷言。

## 2. 依需求選擇試渲

單格與多格預覽的參數依序為百分比、每像素取樣數、格號。下例輸出 `previews/P0274.png` 及 `P0627.png`，同格會覆寫。以 PNG 尺寸、Frame 和 cycles.ViewLayer.samples 確認實際設定，common.gpu 的標頭顯示的是套用試渲參數前的預設值。

```zsh
takao_scene src/render.py -- preview 50 16 274 627
```

需要保存前後差異時，使用 [review.py](../scripts/review.py)。下列為兩個獨立範例。按需求選一個，先查 ffmpeg 可用。改成新的編號或名稱就能保留上次成果。每個格號只能列一次，允許非連續與自訂順序。

**九景或單輪複查**　使用十輪流程時每輪挑九個代表格，先複查前一輪問題，再記錄新觀察。對照圖存在 `checks/01/all.jpg`，同目錄保留 frames.txt 和九張 4K PNG。把日誌留在 logs 並在輪次紀錄中連回。

```zsh
takao_scene "$SKILL/scripts/review.py" -- 01 97 274 435 627 804 922 1052 1205 1377 2>&1 | tee -a logs/round-01.log
```

**雙人抬箱**　以下只渲三個時點，保存原鏡位和兩端特寫。第一張為 `checks/dock/all.jpg`。第二張 `checks/dock/details/grips.jpg` 從上到下依照輸入格號排列，左右欄分別是原鏡頭的畫面左端與右端。檢查四隻手與把手間的縫隙、穿插及箱底和墊木的接觸，動態連貫性另用短片判斷。

```zsh
takao_scene "$SKILL/scripts/review.py" -- dock 1007 1024 1112 --grips 2>&1 | tee -a logs/dock.log
```

`--grips` 限第 985–1128 格。特寫用額外的俯視相機，調整近裁切、關閉景深及動態模糊，方便觀察接觸。它不會儲存或改寫原場景。若改過把手位置或造型，先對照 `freight._crate` 調整診斷機位。只要求試拍時，檢視圖片、交付對照圖路徑後就停止。

**連續試片與估速**　區間含首尾，選需要的片段，使用新的試拍目錄。第一行測三段各八格，第二、三行製作檢查細纜閃爍的兩秒短片。用 ffprobe 核對 48 格、24 fps、3840 × 2160。

```zsh
takao_scene src/render.py -- work/trial 16 269-276 420-427 1048-1055
takao_scene src/render.py -- work/cables 16 612-659
ffmpeg -nostdin -n -v error -framerate 24 -start_number 612 -i work/cables/%04d.png -frames:v 48 -an -vf 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p' -c:v hevc_videotoolbox -allow_sw 0 -tag:v hvc1 -color_primaries bt709 -colorspace bt709 -color_trc iec61966-2-1 work/cables/motion.mp4
ffprobe -v error -select_streams v -show_entries stream=width,height,nb_frames,avg_frame_rate,duration work/cables/motion.mp4
```

另可用 `takao_scene tests/bench.py` 看七張 4–12 spp 試片。用 `I=1 takao_scene tests/bench2.py` 測 313–320 的八張 10 spp 影格，輸出 `work/speed1`。bench2 自己不驗證或印出 GPU，需先確認 Metal。兩種測速的反彈設定皆不同於正式渲染，試拍圖不得移入 frames。

## 3. 查進度、決定能否補格或編碼

在正確批次的根目錄執行 [status.py](../scripts/status.py)。以下操作皆唯讀，均不會啟動渲染。

| 指令 | 用途與判讀 |
|---|---|
| `.venv/bin/python -B "$SKILL/scripts/status.py"` | 快查。比對場景名稱、SHA-256、取樣、尺寸、幀率、格數。列出全部待補格號，連續缺格合併為區間。未建清單且無 PNG 時會說明尚未開始。 |
| `.venv/bin/python -B "$SKILL/scripts/status.py" --movie` | 快查並核對既有 MP4 的 SHA-256 與 `logs/movie.log` 最後一次驗證結果。即使部分 PNG 缺失也能查。雜湊相符僅表示影片與該份紀錄一致。 |
| `.venv/bin/python -B "$SKILL/scripts/status.py" --check-resume` | 停止寫入後檢查所有已完成格。允許缺格，但拒絕空批次、半寫檔及來源不明的影格。只有待補格數大於零且檢查成功才需續渲。 |
| `.venv/bin/python -B "$SKILL/scripts/status.py" --ready` | 編碼前要求 1,440 格全數到齊，通過來源和完整性檢查。失敗即停下，查看格號及錯誤原因。 |

- 快查的 `missing()` 只核對 200,000 bytes 下限、PNG 檔頭、4K 尺寸與 IEND。`--check-resume` 和 `--ready` 還核對各次寫入的裝置紀錄、`tests/movie.py --partial` 的格號、色彩、場景與 16 spp，再逐張驗證 PNG 校驗碼並解碼像素。完整一批約 35.9 GB，每解碼 240 格會列印進度。單用 --partial 可能在零格或缺少裝置紀錄時成功。
- 出現半寫、毀損或不合格 PNG，先確認沒有程序寫入，在副本中將問題檔移至 frames 外保留，再檢查。缺清單、裝置紀錄或場景雜湊不合時先追查來源，不能用修改清單或複製其他批次的紀錄來通過驗收。整批沒有可用格時先另建乾淨的新批次。
- `render_source` 保留整合前的來源。原 v2 的 `Takao-1930-Cycles.blend` 重封裝後是 `Takao-1930.blend`，PNG 的 File 可能仍是原名。保留此資訊，不按歷史絕對路徑找檔。
- **只查既有交付**時加跑 `.venv/bin/python -B tests/delivery.py`、`ffprobe -v error -show_streams -show_chapters -of json outputs/Takao-1930-4K.mp4`。若允許啟動 Blender，可另跑 `takao_scene tests/packed.py`。完整 `tests/movie.py` 會改寫 CSV 和 JSON，需保留正本時在 `batch` 副本執行，不必重編碼。

## 4. 正式渲染、續渲與編碼

確認 `df -h .` 仍有足夠容量，另計場景、影片、試片和暫存。工作副本內 `outputs/Takao-1930.blend` 才是正式來源。`src/build.sh --out work/rebuilt/Takao-1930.blend` 只供比對，若要交付新場景，請在新的 rebuild 副本直接執行 `src/build.sh`。

**新渲染或補格才執行**。新渲染使用空的 frames，續渲先通過第 3 節的 --check-resume。核對 Blender 版本、`src/common.py` 與 `src/render.py`，它們未列入 production.json 的六欄比對。這些設定或場景有變就另開新批次。避免同一目錄同時啟動兩個控制程序。

```zsh
.venv/bin/python -u src/production.py 3 16 2>&1 | tee -a logs/production.log
```

- `src/common.py` 使用 Cycles Metal、16 spp、OpenImageDenoise（RGB、反照率、法線）、0.32 格快門、固定種子、關閉自適應取樣、啟用持續資料快取。輸出 RGB 8-bit、sRGB PNG。
- 第一個參數為程序數，根據吞吐、記憶體、磁碟調整。第二個固定 16。每 48 個待補格輪派一次，最多自動跑兩輪。查看每輪 Processes 返回碼及 cycles 日誌，找出非零原因，核對重試結果。控制程序可能在子程序報錯後仍印 COMPLETE。不要用重跑 production 的方式查進度。

**新片與重編碼**都先跑下列檢查。已經有完整影格時從此處開始。確認 `logs/shots.txt` 是本批次九段鏡頭表，起訖與[鏡頭表](scene.md)相符。請在副本執行，合片與預覽會取代同名檔案。

```zsh
.venv/bin/python -B "$SKILL/scripts/status.py" --ready
ffmpeg -hide_banner -encoders | grep hevc_videotoolbox
ffmpeg -hide_banner -hwaccels | grep videotoolbox
ffprobe -version
.venv/bin/python src/finish.py 2>&1 | tee logs/encode.log
.venv/bin/python src/proofs.py 2>&1 | tee logs/proofs.log
```

`finish.py` 從 0001 讀至 1440，輸出 60 秒無聲 HEVC（hvc1），VideoToolbox 硬編 78M、GOP 48、yuv420p、faststart。保留 BT.709 原色和矩陣、TV range、sRGB 傳遞曲線（iec61966-2-1）。章節時基為 1/24，起點減一、終點用原格號，各章開頭設關鍵格。確認 `work/labels.ffmeta` 和九章，暫存影片通過檢查後才替換正式 MP4。

## 5. 驗證成片與交付

```zsh
.venv/bin/python tests/movie.py 2>&1 | tee logs/movie.log
```

1. 比對 MP4 與 HEVC 位元流色彩資訊，核對尺寸、24 fps、60 秒、無聲與九章。全片解碼後，亮度標準差最小值 > 9，相鄰灰階平均差最小值 > 0.001，八個最大畫面變化位於第 192、384、552、744、864、984、1128、1272 格之後。九景與原圖同縮至 480 × 270，各色頻平均絕對誤差均 < 5／255。核對 `logs/frame-data.csv` 的 1,440 筆、`ffprobe.json` 的規格，以及 `movie.log` 中的影片 SHA-256 與 PASS。
2. `proofs.py` 從成片取九景、259–294 每隔 7 格的六張局部步態，以及 985、1012、1026、1048、1065、1087、1106、1114、1128 九張搬運動作。目視三張 JPEG。動線有變要調整裁切和取樣點。
3. 重建相同設計時，用 `cmp` 對照來源與副本的 `work/scene.bin`、`work/groups.json`、`work/letters.png`、`work/camera.txt` 和 `logs/shots.txt`。對 274、1052 的 4K RGB 計算與原圖的平均絕對誤差與第 99 百分位。只重編碼時另比對預覽及解碼雜湊，對兩支影片各跑 `ffmpeg -v error -i "$MOVIE" -map 0:v:0 -pix_fmt yuv420p -f hash -hash sha256 -`。記錄預期與實際差異，勿把原版報告當成新測試。
4. 在新交付批次整理 `logs/rebuild-check.log`，明列比較範圍、數值和未測項目。若未進行重建比對，更新副本 README 與 src/README 中相應連結和敘述。確認 `logs/reopen.log` 和 `logs/gait-final.log` 可追溯。更新考證筆記、輪次紀錄與交付索引後執行 `.venv/bin/python tests/delivery.py 2>&1 | tee logs/delivery.log`。它核對首頁、製作說明與 refs 的本機連結、場景和影片雜湊、影格、CSV 及三張 JPEG。其餘新增文件另查連結。
5. 交付 `outputs/` 下的 `Takao-1930.blend`、`Takao-1930-4K.mp4`、`九景預覽.jpg`、`步行動作.jpg` 和 `搬運動作.jpg`，以及要求的筆記與檢查紀錄。保留相符的原圖、清單、日誌和程式版本。
