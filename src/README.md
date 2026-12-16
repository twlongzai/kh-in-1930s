# 場景重建與影片驗收

[回到九鏡路線](../README.md)　·　[四張重繪的來源與用途](../refs/材質表.md)　·　[考證與逐鏡推論](../refs/史實參考文獻.md)

## Blender 共用排程

主代理統一派工。子代理可平行考證、寫程式、看現有影格。需要 Blender 時，將批次、工作類型、腳本與格號交給主代理排隊。依首頁的[本機資源限制](../README.md#本機資源限制)，同一台 Mac 上同一使用者的所有副本共用一個佇列，總上限三個名額。只有同一控制程序的正式渲染可並行。封裝、預覽、人物與港區特寫、重開場景和自動檢查各自獨占佇列。切換批次前先從活動監視器或 `ps` 核對舊控制程序與 Blender 子程序均已退出。不要另起一套排程或終止無關程序。

在主專案根目錄設定下列變數，再切換到工作副本。每個執行 Blender 的 shell 都要保留這組設定。自訂 Blender 路徑請設定 `TAKAO_BLENDER_BIN`。只查進度、整理文獻或看現成圖片時不必啟動佇列。

```zsh
export TAKAO_BLENDER_BIN="${TAKAO_BLENDER_BIN:-${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}}"
export BLENDER="$PWD/src/queued_blender.py"
export TAKAO_PRODUCTION_LIMIT=1
```

[佇列](queued_blender.py)只管理經此入口啟動的工作。[負載監測](blender_load.py)約每 5 秒取樣一次，只讀系統總量和顯示器狀態，不讀網頁或影音內容。以下門檻是保守的初始設定。

| 情況 | 派工與執行中的正式渲染 |
|---|---|
| 可派工 | 記憶體壓力正常、Swap 未增加、估計記憶體與 CPU 用量各低於 75%、GPU 低於 80%。空佇列先觀察 10 秒，從一個程序開始。未滿足條件時暫停新工作與重試。 |
| 追加程序 | Mac 保持運作、所有螢幕休眠、執行中的程序組合不變且連續 60 秒可派工，才加一個。任一螢幕亮起或狀態不明時，額外程序寫完當格退出。 |
| CPU ≥ 90% 或 GPU ≥ 95% 連續三次 | 額外程序退出。亮屏時最後一個程序也在格與格之間暫停，保留場景。全部螢幕休眠時允許單工繼續。 |
| 記憶體壓力警告或 Swap 上升 | 額外程序退出。連續三次警告或連續三次 Swap 增加時，最後一個程序也退出。暫停中的場景若連續三次記憶體使用率達 75%，也釋放記憶體。 |
| 估計記憶體 ≥ 90% 或壓力危急 | 首次偵測就要求全部正式渲染程序寫完當格退出。用量估值取匿名頁、核心鎖定頁及壓縮器實佔頁的總和乘上頁面大小，再除以實體記憶體容量，排除檔案快取。 |
| 恢復 | 暫停或退讓後，連續 60 秒可派工才恢復。保留已完成的格，在同一控制程序內只續做剩餘區間。監測失敗時停止新派工，檢查錯誤後再續做。 |

[正式渲染](render.py)會等正在寫入的影格完成，實際退讓時間包含取樣間隔及剩餘渲染時間。單次建置、試渲及檢查只受啟動前的限制，無法中途逐格退讓。佇列無法接管先前已啟動的 Blender。監測值無法證明網頁或 4K 60fps 影片流暢，請另做前景播放測試。

進度停住時，查看批次的 `logs/blender-queue.jsonl`。依 `launcher` 區分工作，核對各自的最新紀錄。

- `probe` 記錄派工前的負載與等候情況。`pause` 表示要求暫停，`run` 表示解除暫停。`retire` 表示要求寫完當格後退出，等 `end` 才能確認退出。控制程序仍在時，讓佇列自行安排剩餘影格。
- `blocked` 表示該工作已停止。查看 `error`，排查監測失敗、來源變動或連續三次退出都未完成影格等原因。確認沒有程序寫入後，依下方續渲流程驗證來源與現有影格。`closed_frames` 只列出這次取樣新發現的完整影格，不能憑最大格號跳過驗證。

## 一次重建

在主專案根目錄執行。需 Apple Silicon、Blender 5.3.1、Metal、Xcode 命令列工具、宋體、uv，以及支援 VideoToolbox 的 ffmpeg 和 ffprobe。腳本用 uv 建立 Python 3.13 環境並安裝 [鎖定的依賴](requirements.txt)。預設輸出至專案外的全新資料夾，不覆寫既有成果。程式會將重建 Skill 和素材一併複製，改從新目錄執行後續步驟。新目錄可獨立重建。

```zsh
python3 -B .codex/skills/rebuild-takao-1930s/scripts/rebuild.py --workers 1
```

一鍵重建會用 `--workers` 指定的並行上限覆蓋 `TAKAO_PRODUCTION_LIMIT`，可設為 1、2 或 3，省略時使用 1。實測資源穩定後再逐步提高上限。手動執行 `src/production.py` 時，則取第一個參數與 `TAKAO_PRODUCTION_LIMIT` 中較低的值。

可選 `--output /絕對路徑/新目錄` 指定目的地，或加 `--preview` 只製作場景、代表格、握把特寫與街廓，略過整片。舊影片與任何差異檔都不參與製作。人物使用[四張原圖](../refs/材質表.md)，另有[獨立生成圖](../assets/illustrations/README.md)供比對。修改模型、鏡位或材質時先留存文獻原稿，再按受影響的鏡號更新來源與推論。

每個搬運時點另拍木箱兩端，各保留 1,408 × 480 像素。握把六個時點從伸手排到鬆開，兩排的握把特寫直接從第 1,024、1,052 格的無損圖裁出。

人物檢查機位的每個像素取樣 512 次，成片和握把近照各取樣 36 次。取樣數列在[渲染設定](render_settings.json)。一鍵重建會[交叉核對人物特寫](../.codex/skills/rebuild-takao-1930s/scripts/portrait_repeat.py)。第二輪另開 Blender，倒序重拍相同的 59 個機位與時點。遇到明顯差異時再單獨重開該鏡，保留能重現的完整圖檔，核對紀錄在 `logs/portrait-repeat.json`。

全片也會[逐格複核](film_repeat.py)。程式重新開啟同一個封裝，從第 1,440 格往前渲染。若兩次結果有明顯差異，程式會重開 Blender，將同組有疑問的影格依格號由小到大重拍。完整重建還會核對另行試渲的 46 張街港原景和 6 張抬箱原景。若店屋、行人或陰影在整段畫面漏掉，倒序渲染和原景都能提供比對依據。疑點未釐清前會保留當組診斷圖並停止，通過後移除該組暫存圖。這一步會增加約一輪全片渲染時間。比對紀錄和每格採用的原檔雜湊在 `logs/film-repeat.json`。只想驗證既有紀錄，用 `.venv/bin/python -B src/film_repeat.py --verify`，不會啟動 Blender。

## 哪些地方適合放大看

用 `outputs/看圖.html` 選取圖片，再選 `100%` 或 `200%`。完整重建後，32 張特寫都能切到「同格原景」。[定位程式](film_focus.py)將檢查機位的目標投影到影片相機，讓畫面對準人物或物件。目標在鏡頭外時，先顯示全圖。直接輸入格號也能打開 `frames/` 內對應的 4K 原圖。按左右鍵逐格看，按 `0`、`1`、`2` 切換全圖、原尺寸、兩倍放大，按 `Esc` 關閉。`--preview` 不產生正式影格，圖集會隱藏原格功能。

從西裝男子側望、眨眼、回望到走近鏡頭，依序對照第 715、727–729、737、744 格。挑夫握擔看第 377 格，搬運工抓緊與鬆手看第 1052、1128 格。成片保留快門造成的動態模糊，檢查機位另拍細部，兩者的景深和位置可能不同。

唇緣顏色和反光隨[西裝男子的表情](clerk_expression.py)變化。走路時手指的彎曲和手背起伏見 [handmesh.py](handmesh.py)。調整指節細紋可從 [knuckles.py](knuckles.py) 與 [grasp.py](grasp.py) 查起，袖口接縫見 [tailoring.py](tailoring.py) 與 [armscye.py](armscye.py)。中泊位的[駕駛室](wheelhouse.py)有十八組橫拉窗。用 [harbor.py](../tests/harbor.py) 查玻璃位置和可透光的開口。比較三艘沿岸貨輪時，留意 [船橋](shiphouses.py)、[小艇](lifeboats.py) 與 [艙蓋](hatchwork.py)。[欄杆測試](../tests/rail_posts.py)檢查七艘船的 24 處轉角和 21 處直線接點。兩層橫杆都必須接到柱子，每個接點只用一根立柱。貨車的輪軸和板簧見 [rolling_stock.py](rolling_stock.py)，拉門、五金和板條見 [wagon_body.py](wagon_body.py)，軌道旁的碎石見 [ballast.py](ballast.py)。

## 核對已完成的場景

以下手動查驗命令從主專案根目錄開始。若要查另一個批次，請在設定 SKILL 後切換到該批次。

```zsh
set -eo pipefail
SKILL="$PWD/.codex/skills/rebuild-takao-1930s"
export TAKAO_BLENDER_BIN="${TAKAO_BLENDER_BIN:-${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}}"
export BLENDER="$PWD/src/queued_blender.py"
export TAKAO_PRODUCTION_LIMIT=1
takao_scene() {
  "$BLENDER" -b --factory-startup --disable-autoexec outputs/Takao-1930.blend --python-exit-code 1 -P "$@"
}
.venv/bin/python -B "$SKILL/scripts/status.py" --movie
.venv/bin/python -B tests/delivery.py
python3 -B "$SKILL/scripts/check_history.py" --final
```

[建模](takao.py)以公尺為單位，X 朝東、Y 朝北、Z 朝上。實際組數、三角形數和招牌數寫在 `logs/make.log` 及 `work/groups.json`。編譯人物時產生本批次的 `work/cast.json`，包含各部位邊界、帽子、手足位置與動作所需的參考點。重建時不匯入透過舊場景取得的編號。

[街廓](roofscape.py)與[街屋](shops.py)控制地塊、窗戶和後進，[植栽](trees.py)與[分枝](forks.py)生成枝幹與椰葉。[港灣](port.py)、[船殼和鉚接線](hull_lines.py)、[船樓](shiphouses.py)、[甲板](coasters.py)、[貨車](rolling_stock.py)和[港邊裝卸](port_goods.py)配置碼頭。鏡頭中同時出現的船舶和貨列共用場景、光線和相機時間。

[行人](performers.py)、[衣裝](street_cloth.py)、[肩線與領口](tailoring.py)和[指掌](handmesh.py)控制交會及步態。[搬運](freight.py)、[握把](grasp.py)和[袖口](dock_human.py)處理雙人動作。[人像](portraits.py)、[眼神](clerk_expression.py)、[眉眼](face_relief.py)和[髮束](groom.py)讓表情、毛髮隨頭部動作。重開[封裝](build.py)時核對 54 張內嵌影像和 81 組獨立綁定的臉部。第 82 人是[碼頭挑夫](porter_profile.py)，他的臉與身體共用網格。改模型、動作或材質後重新封裝、試看和渲染。

## 重開封裝、試看、退修

```zsh
for check in packed edition packed_people photo_binding eye_motion groom cloth wrist_motion gait gait_final carrier_gait quay_clearance quay_view freight_contact portrait_motion hand_surface foot_surface yoke_contact harbor canopy rolling_stock bag_contact cuffs sleeves quay_people rolled ledgers free_hands armholes sack_contact; do
  takao_scene "tests/$check.py" 2>&1 | tee "logs/$check.log"
done
takao_scene tests/freight_contact.py -- --subframes 2>&1 | tee logs/exposure.log
takao_scene "$SKILL/scripts/review.py" -- full05 97 193 244 274 307 435 627 721 737 744 804 922 985 1007 1024 1035 1047 1052 1061 1075 1088 1095 1099 1105 1112 1117 1125 1127 1128 1205 1377
takao_scene src/detail_views.py -- details05 east west feet carry roofs blocks ship0 ship1 ship2 rail van
takao_scene src/portrait_views.py -- faces05 715 728 737 744 --add 143:737,744 146:737,744 173:827
.venv/bin/python -B "$SKILL/scripts/check_review.py" full05 details05 faces05
```

`full05`、`details05` 和 `faces05` 是本批次試渲名稱範例。重試時換未用過的名稱。程式比對封裝雜湊，檢查依照相機與材質輸出的圖檔。技術特寫會關閉景深與動態模糊。請未參與該段建模的審圖者看原鏡及放大處，檢查手指、眼神、頭髮、重複街屋、跨步和落地陰影。幾何檢查不能斷定是否有照片感。

## 全片製作

先在本批次設定 `BEFORE` 為修改前獨立保存的文獻快照。以下在全新、空白 `frames/` 批次執行，先完成上述文獻核對與試片確認。中斷後先讓舊程序停止，以 `status.py --check-resume` 核對有來源紀錄的影格，缺格時才以相同封裝、程式、取樣數重跑 production。全程 3840 × 2160、24 fps、36 spp、0.20 格快門，使用 Metal 與 OpenImageDenoise。

```zsh
python3 -B "$SKILL/scripts/check_history.py" --before "$BEFORE"
.venv/bin/python -u src/production.py 1 36 2>&1 | tee -a logs/production.log
.venv/bin/python -u src/film_repeat.py 2>&1 | tee -a logs/film-repeat.log
.venv/bin/python -B "$SKILL/scripts/status.py" --ready
.venv/bin/python src/continuity.py
.venv/bin/python src/finish.py 2>&1 | tee logs/encode.log
.venv/bin/python src/proofs.py 2>&1 | tee logs/proofs.log
.venv/bin/python -u tests/movie.py 2>&1 | tee logs/movie.log
.venv/bin/python src/screening.py screen
```

[全片索引](screening.py)從已驗證的成片解碼，產生交會預覽和 `checks/screen/`。每頁依左至右、上至下排列，`index.json` 記載來源雜湊、格號、行列和裁圖範圍。看完整索引後另看原速與原尺寸，留意 697–744 和 985–1128 格。

每次先渲 46 張市街與港區的 4K 原鏡位、6 個搬運時點和兩側握把裁圖，再另設機位拍 59 張人物近照及 11 張港口、搬運與街廓檢查圖。[連續影格檢查](continuity.py)在同一鏡頭內比對五格，已排除切鏡兩側的格子。打開 `checks/continuity/report.json` 與相鄰格裁圖，辨別亮點是閃爍、遮擋還是反光。完整腳本另從同次封裝生成[圖集](gallery.py)，可開啟[看圖頁面](../outputs/看圖.html)對照成片、原格、技術近照和九張獨立重繪。
