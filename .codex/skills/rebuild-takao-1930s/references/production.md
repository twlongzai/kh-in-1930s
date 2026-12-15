# 考證修訂版的試渲、續渲與交付

先從 [SKILL.md](../SKILL.md) 載入變數與 `takao_scene` 函式，確認 `pwd`。新建場景從第 1 節開始。查進度、補格、驗證與重編碼先看第 3 節。範例中的 tee、預覽與編碼均在工作副本執行。用 zsh 的 `set -eo pipefail` 讓錯誤中止後續操作。

## 1. 重開場景與檢查動作

在 `packed` 副本或已完成 [建模及動畫](animation.md) 的 `rebuild` 副本內執行。核對退出狀態、數值及實際載入的 .blend。先確認 `work/letters.png`、`work/signs.json`、`logs/camera.txt` 和 `logs/shots.txt` 來自同一批次。若只唯讀查核，省略 tee。

```zsh
takao_scene tests/packed.py 2>&1 | tee logs/reopen.log
takao_scene tests/edition.py 2>&1 | tee logs/edition.log
takao_scene tests/packed_people.py 2>&1 | tee logs/packed-people.log
takao_scene tests/quay_clearance.py 2>&1 | tee logs/quay-clearance.log
if [[ -f src/quay_v2.py ]]; then
  takao_scene tests/quay_view.py 2>&1 | tee logs/quay-view.log
  takao_scene tests/freight_contact.py 2>&1 | tee logs/freight-contact.log
fi
if [[ -f src/groom.py ]]; then
  takao_scene tests/groom.py 2>&1 | tee logs/groom.log
  takao_scene tests/cloth.py 2>&1 | tee logs/cloth.log
  takao_scene tests/wrist_motion.py 2>&1 | tee logs/wrist.log
  takao_scene tests/freight_contact.py -- --subframes 2>&1 | tee logs/exposure.log
  if [[ -f work/groups.json && -f work/scene.bin ]]; then
    .venv/bin/python -B tests/roof_blocks.py 2>&1 | tee logs/roof-blocks.log
  else
    echo '缺少街廓編譯檔。可試看封裝，幾何檢查請另在完整的 rebuild 副本執行。'
  fi
fi
if [[ -f src/transfer.py ]]; then
  for check in photo_binding eye_motion carrier_gait; do
    takao_scene "tests/$check.py" 2>&1 | tee "logs/$check.log"
  done
fi
takao_scene tests/gait.py 2>&1 | tee logs/gait.log
takao_scene tests/gait_final.py 2>&1 | tee logs/gait-final.log
```

- `packed.py` 核對「考證修訂」與「3D 推想復原」標記、主版 787 個物件（碼頭 v2 為 790 個，人物與街廓 v3 為 843 個、v4 為 867 個）、內嵌影像數（主版至 v3 為 50 張、v4 為 54 張）與相對來源位元組、53 組臉部綁定、無外部函式庫、1,440 格相機位置與 144 個箱位。機位誤差 < 0.00015 m，切點快門內位移 < 0.005 m，箱位誤差 < 0.00001 m。
- `edition.py` 檢查 11 個岸壁上屋模組、12 艘有動作的小船、`碼頭鐵道・抬運` 集合、湊町市役所的獨立粗面材質及 61 筆招牌資料。右起「金物店」與直書「細工製造」要按方向判讀。另從第 627 格目視招牌、遮擋與自轉車。
- `packed_people.py` 檢查五名巡查隱藏眼鏡、保留帽簷金屬件，以及西向搬運工的草帽表面與臉部、身體網格。帽子檢查不含上緣束帶。白長褲與深色鞋另由第 804、922 格目視。
- `quay_clearance.py` 檢查兩位抬工與軌道、枕木及扣件網格是否相交，列出腳部到軌底內緣的最小距離。主版約 0.2902 m，碼頭 v2 第五輪約 0.2848 m。草帽與軌道測試均只涵蓋第 985–1128 格的 144 個整格。
- `gait.py` 查 1–984 格。`gait_final.py` 查 1–1440 整格中 34 名行人與其他人、建物、設施和樹木。平掌滑移 < 0.2 mm／格、支撐高度偏差 < 4 mm、交叉配對為零。排除碎石、落葉與 8 mm 以下的地表細節。步態檢查未涵蓋抬工動作，子幀與手指接觸仍須另查。
- 記下穿插的格號與物件，在建模副本調整路線、時段、步幅或陳設再重建。若設計刻意改變物件數量，逐項核對變更並同步測試與文件。不要只為了通過而調整斷言。

碼頭 v2 重開後要通過 `quay_view.py` 的視線與墊木檢查，以及 `freight_contact.py` 的挑夫、貨箱與握把檢查。這兩個檢查只採整格及指定表面點，鏡頭遮擋、手指接縫、子幀和負重姿勢仍需看片。

v4 的 `photo_binding.py` 核對內嵌原圖和顏色、法線節點路徑。`eye_motion.py` 在頭部座標抽查眼球與眼瞼的遮蔽。`carrier_gait.py` 查每名搬運工的 144 個整格和 429 個中間時點，含腳踝連續性、支撐、擺腳與指根。另由 `gait_final.py` 驗第四鏡交會。幾何與材質通過後仍需[逐段看成片](animation.md#motion-v4)。

v3 的額外檢查包括 53 組髮束的錨點與粗細、51 人裙面與小腿或上衣與褲管的形態鍵插值、伸手及鬆手時的腕掌投影，以及搬運 143 段各 0.1、0.5、0.9 格的實際接觸。僅涵蓋指定表面與取樣點。`packed` 會在 v3 來源具備兩件街廓編譯檔時一併複製並核對雜湊。

<a name="details"></a>
## 2. 依需求選擇試渲

新建的 `packed` 副本有 `logs/packed-source.json`，記錄場景、兩份相機表、鏡頭表、字圖及招牌清單的 SHA-256。查進度與試渲會比對這份清單。若不符，回查來源批次後重新製作副本。尚無 production.json 時，status 仍列印場景雜湊。兩種紀錄的用途不同，勿以試渲來源清單冒充正式影格清單。

試渲成功後讀 `checks/<名稱>/review.json`，比對封裝場景雜湊、Blender 版本、取樣數、尺寸及各原鏡位的焦距、光圈、對焦距離、快門與世界矩陣。舊檔沒有這份紀錄時，回查當時的相機表與日誌。

**本輪改過或重建場景時**，看完試片就依[文獻流程](history.md)更新實際可見的細節與推論，比對當輪快照後才結束局部工作或進下一輪。只交付試渲也要附上文獻，標明尚未核對成片。單純試看既有場景時保留原文獻。

單格與多格預覽的參數依序為百分比、每像素取樣數、格號。下例輸出 `previews/P0274.png` 及 `P0627.png`，同格會覆寫。以 PNG 尺寸、Frame 和 cycles.ViewLayer.samples 確認實際設定，common.gpu 的標頭顯示的是套用試渲參數前的預設值。

```zsh
takao_scene src/render.py -- preview 50 16 274 627
```

需要保存前後差異時，使用 [review.py](../scripts/review.py)。下列為兩個獨立範例。按需求選一個，先查 ffmpeg 可用。改成新的編號或名稱就能保留上次成果。每個格號只能列一次，允許非連續與自訂順序。

**九景或單輪複查**　使用十輪流程時每輪挑九個代表格，先複查前一輪問題，再記錄新觀察。對照圖存在 `checks/01/all.jpg`，同目錄保留 frames.txt 和九張 4K PNG。把日誌留在 `logs/`，在輪次紀錄中用行內程式碼標註本機檔名。`batch` 副本可能已有 `01` 至 `10` 及 `dock`，請改用新目錄與新日誌名稱。

```zsh
takao_scene "$SKILL/scripts/review.py" -- 01 97 274 435 627 804 922 1052 1205 1377 2>&1 | tee -a logs/round-01.log
```

**雙人抬箱**　以下只渲三個時點，保存原鏡位和兩端特寫。第一張為 `checks/dock/all.jpg`。第二張 `checks/dock/details/grips.jpg` 從上到下依照輸入格號排列，左右欄分別是原鏡頭的畫面左端與右端。檢查四隻手與把手間的縫隙、穿插及箱底和墊木的接觸，動態連貫性另用短片判斷。

```zsh
takao_scene "$SKILL/scripts/review.py" -- dock 1007 1024 1112 --grips 2>&1 | tee -a logs/dock.log
```

`--grips` 限第 985–1128 格。檢查鏡頭關閉景深與動態模糊，1007–1112 格從上方看握把，用近裁切避開帽沿。放手和接近箱子時改為斜視，避免截斷手腕。若改過握把形狀或接觸區間，同步修改診斷機位及時點。以同格原畫面確認遮擋和穿插，檢查相機不會寫回場景。

**人物與街廓 v3、v4**　在含 `src/detail_views.py` 的批次選要看的名稱。下例把原鏡位、左右握把與另設機位分開存。只需要人物就省去 `roofs blocks`，只看街廓就省去四個人物視角。主版或 v2 沒有該檔案，可單用 `review.py`。

```zsh
takao_scene "$SKILL/scripts/review.py" -- walk 244 274 307 515 627 735 804 922
takao_scene "$SKILL/scripts/review.py" -- lift 985 1007 1024 1052 1112 1128 --grips
takao_scene src/detail_views.py -- detail east west carry feet roofs blocks
.venv/bin/python -B "$SKILL/scripts/check_review.py" walk lift detail
```

`east west carry feet` 為 1052 格兩位工人的頭部、手臂與腳部。第 97 格的 `roofs` 為斜俯視，`blocks` 為正射。這六種視角關閉景深與動態模糊，輸出 `checks/detail/inspection.json` 及所選 PNG。依[人物近景與退修](animation.md#quay-review)或[屋頂判讀](scene.md#roofs)看原圖。

`scripts/check_review.py` 只讀取本次選用的目錄名稱，不加 `checks/`。它比對場景、清單、相機矩陣格式、取樣數、尺寸、格號與 PNG 完整性，並確認對照表可讀。若人物的腕掌彎折有疑慮，在全握與鬆手之間連續試看，例如用 zsh 執行 `takao_scene "$SKILL/scripts/review.py" -- transition {995..1006} {1113..1124}`。袖口與指根是否自然要從逐格畫面核對。`tests/wrist_motion.py` 重算來源模型的腕掌長度，不能取代封裝內的動作檢查。只查同一封裝的當次試渲。先前輪次會因雜湊不同而被拒絕。此檢查無法驗證畫面美感或證明每個像素的來源。只委託試渲時，交付選定的試片與檢查結果後停止。

**離線比對**　有 v3 的 `src/photo_compare.py` 和相符的五張獨立重繪時，在核對來源後執行 `.venv/bin/python src/photo_compare.py detail lift` 及 `.venv/bin/python tests/gallery.py`。第一個目錄需包含 `east carry feet roofs`，第二個目錄需有 1052 格。沒有重繪圖就省略。九鏡影片對照另用 `src/compare_v3.py` 讀取 v2 原格和 v2 對照頁。兩種頁面各自標明來源。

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
- 現行 `logs/production.json` 直接對應渲染時的 `Takao-1930.blend`，沒有 `render_source`。已封裝場景中的「初版考證修訂」為原始製作標記。PNG 與日誌可能保留整合前的絕對路徑，按當前批次的檔名、清單與雜湊查核即可。請保留原件，不要為改名而重存 .blend 或改寫 PNG。只有查考早期重封裝批次時才可能看到額外的 `render_source`。
- **只查既有交付**時加跑 `.venv/bin/python -B tests/delivery.py`、`ffprobe -v error -show_streams -show_chapters -of json outputs/Takao-1930-4K.mp4`。若需用 Blender 檢查現行模型，可另跑第 1 節的唯讀測試。完整 `tests/movie.py` 會改寫 CSV 和 JSON，需保留正本時在 `batch` 副本執行，不必重編碼。

## 4. 正式渲染、續渲與編碼

確認 `df -h .` 仍有足夠容量，另計場景、影片、試片和暫存。工作副本內 `outputs/Takao-1930.blend` 才是正式來源。`src/build.sh --out work/rebuilt/Takao-1930.blend` 只供比對，若要交付新場景，請在新的 rebuild 副本直接執行 `src/build.sh`。

改善或重建後要正式渲染，先確認[文獻檢查](history.md)通過。重建全部九鏡時，以整片開始前的快照執行 `--before`，核對九鏡都已更新。首次建檔時執行結構檢查。

**新渲染或補格才執行**。新渲染使用空的 frames，續渲先通過第 3 節的 --check-resume。核對 Blender 版本、`src/common.py` 與 `src/render.py`，它們未列入 production.json 的六欄比對。這些設定或場景有變就另開新批次。避免同一目錄同時啟動兩個控制程序。

```zsh
.venv/bin/python -u src/production.py 3 16 2>&1 | tee -a logs/production.log
```

- `src/common.py` 使用 Cycles Metal、16 spp、OpenImageDenoise（RGB、反照率、法線）、主版與 v2 用 0.32 格快門，v3、v4 用 0.20 格。固定種子、關閉自適應取樣、啟用持續資料快取。輸出 RGB 8-bit、sRGB PNG。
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

`finish.py` 從 0001 讀至 1440，輸出 60 秒無聲 HEVC（hvc1），VideoToolbox 硬編 78M、GOP 48、yuv420p、faststart。保留 BT.709 原色和矩陣、TV range、sRGB 傳遞曲線（iec61966-2-1）。章節時基為 1/24，起點減一、終點用原格號，各章開頭設關鍵格。核對 `work/labels.ffmeta`、`src/finish.py` 與九章，特別是「07　碼頭鐵道・合力搬運」和「09　泊地・小船與蒸汽貨輪」。暫存影片通過檢查後才替換正式 MP4。

## 5. 驗證成片與交付

```zsh
.venv/bin/python tests/movie.py 2>&1 | tee logs/movie.log
```

1. 比對 MP4 與 HEVC 位元流色彩資訊，核對尺寸、24 fps、60 秒、無聲、九章名稱與起訖，以及影片註解中的「3D 推想復原」。全片解碼後，亮度標準差最小值 > 9，相鄰灰階平均差最小值 > 0.001，八個最大畫面變化位於第 192、384、552、744、864、984、1128、1272 格之後。九景與原圖同縮至 480 × 270，各色頻平均絕對誤差均 < 5／255。核對 `logs/frame-data.csv` 的 1,440 筆、`ffprobe.json` 的規格，以及 `movie.log` 中的影片 SHA-256 與 PASS。
2. `proofs.py` 從成片取九景、259–294 每隔 7 格的六張局部步態，以及 985、1012、1026、1048、1065、1087、1106、1114、1128 九張搬運動作。目視三張 JPEG。動線有變要調整裁切和取樣點。
3. 重建相同設計時，用 `cmp` 對照來源與副本的 `work/scene.bin`、`work/groups.json`、`work/signs.json`、`work/letters.png`、`work/camera.txt` 和 `logs/shots.txt`。對 274、627、1052 的 4K RGB 計算與原圖的平均絕對誤差與第 99 百分位。只重編碼時另比對預覽及解碼雜湊，對兩支影片各跑 `ffmpeg -v error -i "$MOVIE" -map 0:v:0 -pix_fmt yuv420p -f hash -hash sha256 -`。記錄預期與實際差異，勿把原版報告當成新測試。
4. 新批次有重建比對時，在 `logs/rebuild-check.log` 明列兩個來源、比較範圍、數值和未測項目。現行主專案原有該檔比較的是整合前動畫版與考證修訂版，檔內路徑記錄當時位置。整合後重驗另存日誌。新批次未進行比對時，修正兩份 README 的相應敘述。
5. 在 `packed` 或 `rebuild` 副本完成成片、三張預覽和日誌後，從該副本執行 `python3 -B "$SKILL/scripts/refresh_links.py"`。它只復原已有檔案的連結，另核對圖說和未交付項目。改善或重建場景時，依[文獻流程](history.md)用成片及三張預覽逐鏡核實文獻，更新考證筆記、輪次紀錄與交付索引。執行 `python3 -B "$SKILL/scripts/check_history.py" --final`。
6. 若隨附 `outputs/九鏡修訂對照.html`，在備有專案虛擬環境與 Google Chrome 的副本執行 `tests/viewer.zsh 2>&1 | tee logs/viewer.log`。它核對 18 張 1920 × 1080 內嵌圖、九組切換、三個檢視模式和滑桿，在 `previews/` 產生桌面及窄版截圖。來源版和修訂版應按相同格號配對。對照檔須另製，`src/proofs.py` 只做三張預覽。
7. 完整交付再執行 `.venv/bin/python tests/delivery.py 2>&1 | tee logs/delivery.log`。它核對首頁、製作說明、`refs/` 和 `outputs/` 下 Markdown 的本機連結、場景和影片雜湊、影格、CSV 及三張 JPEG。其餘新增文件另查連結。
8. 交付 `outputs/` 下的 `Takao-1930.blend`、`Takao-1930-4K.mp4`、`九景預覽.jpg`、`步行動作.jpg` 和 `搬運動作.jpg`，以及要求的筆記與檢查紀錄。改善或重建場景時附上 `refs/史實參考文獻.md`，列出新證據、修改的推論與仍待查證的細節。保留相符的原圖、清單、日誌和程式版本。
