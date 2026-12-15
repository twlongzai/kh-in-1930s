# 原 v1 的三條輸出路徑

本頁只供追溯原 v1，依當時的製作對話、建置腳本、操作說明與十輪紀錄整理。主專案目前使用考證修訂版。[九鏡對照](../../../../outputs/九鏡修訂對照.html)中的「初版」是整合前的動畫版，與本頁的原生 Metal 版分屬兩次製作。原 v1 影片、自由漫遊 App、專用程式和檢視圖已依使用者決定移除。現存 `src/build.sh` 建立考證修訂版 Blender 場景，現存 `src/blend.py` 沒有舊版 `--still` 入口。

**原樣重跑的前提**是取得完整舊版來源與對應資產。先在另一個目錄檢查舊版檔案。缺少原始碼時可以沿用 [共用建模與複查](scene.md) 或試渲現行場景。明確要求重做原生引擎時，依下列資料格式另行實作、標示為重製並獨立驗收。不要將新版從攝影機看到的畫面當成當年的互動程式，也不要在現行版恢復舊目錄結構。

若實際改善或重建舊版場景，也依[文獻流程](history.md)在舊版副本建立或更新 `refs/史實參考文獻.md`，每輪及交付時按舊版鏡頭、靜幀與實際輸出人工核對。現行 `check_history.py` 使用動畫版的取樣設定，不適用於原 v1。唯讀清點無須建檔。

## 先唯讀清點

先查有無原版成品、獨立備份或歷史版本。如有現成的 App 或九張 PNG，先在副本驗證來源、包內資產和尺寸。若僅有舊 .blend，核對內嵌圖、固定姿勢和原相機，可嘗試單獨重渲靜幀。現行 `frames/` 的同格號圖片屬考證修訂版，不能用來補舊版缺圖。

以下清單適用於待辨識的來源目錄。逐項列出缺件，再開檔確認內容。若只有現行專案，完成這段唯讀清點後就停止，報告可取得的資料與缺件。下文的舊命令只供持有舊原始碼者使用。

```zsh
for f in src/{assets.py,geo.py,takao.py,camera.py,make.sh,build.sh,blend.py,clearance.py,requirements.txt,prepare.py,studio.mm,walk.inc,light.metal,package.sh,check.sh,film.sh,chapters.py} tests/{MetalProbe.swift,cycles.py,movie.py,reopen.py,delivery.py}; do
  test -f "$f" || echo "未找到 $f"
done
grep -nE 'clang[+][+]|studio[.]mm|build[.]py|letters[.]dat|freight|--still' src/{build.sh,make.sh,camera.py,blend.py} || true
```

舊版 build 要編譯 studio.mm，make 要產生 letters.dat，camera 不依賴 freight，blend 要支援 --still。核對舊版 tests 與資產格式，避免混用同名檔。只需原生 App 時走第 1、4 節，另查必要的場景與操作。只重建靜幀時需基礎素材、幾何和舊相機，執行舊 make 和第 5 節即可，略過原生引擎與影片。需要全套才做完整十輪及交付測試。

## 1. 準備舊版副本

下列寫入操作只在確認過版本的獨立舊版副本執行。保留唯一備份與現行根目錄。用舊版 requirements 建立新環境。在舊副本設定工作目錄後執行下列檢查，任何一項不符就停止該版建置。只產出靜幀時不需原生編譯器，可單獨核對舊版 blend 與相機。測試環境沿用 [Metal 測試](../SKILL.md) 的探測指令，勿將工作目錄切回現行專案。

```zsh
set -eo pipefail
export BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
grep -q -- --still src/blend.py
grep -q studio.mm src/build.sh
grep -q letters.dat src/make.sh
test -f src/studio.mm
test -f src/light.metal
test -f src/walk.inc
mkdir -p work logs outputs checks
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r src/requirements.txt
.venv/bin/python -c 'import cv2, numpy, PIL'
```

若缺 Poly Haven 素材，先按 [素材檢查](scene.md) 補齊，沿用舊版 `src/assets.py` 的材質順序。舊版有 80 位固定姿勢人物，船隻本體靜止，水面和鏡頭會動。第七鏡沿碼頭前進，當時還沒有雙人搬運跟拍。

```zsh
.venv/bin/python src/prepare.py | tee logs/maps.log
src/make.sh
src/build.sh
.venv/bin/python src/clearance.py > logs/clearance.tsv
```

- `prepare.py` 用 OpenCV 將建材縮至 1536²，將 BGR 轉 RGB，按每通道均值校正。以 RGBA8 把顏色與粗糙度合入 `work/albedo.dat`，OpenGL 法線補第四通道寫入 `normal.dat`，天空寫為 RGBA float16 的 `sky.dat`。`make.sh` 將招牌圖另轉 RGBA8 `letters.dat`。
- 以 Objective-C++、C++20、ARC 連結 Cocoa、Metal、MetalKit、QuartzCore，編譯 `src/studio.mm` 為 `work/Takao`。共用 `scene.bin`、`groups.txt`、`camera.txt` 和四份 .dat。Metal 頂點用兩個 packed_float3、一個 packed_float2、一個 uint，核對 stride 為 36 bytes。逐組按邊界裁切。
- `light.metal` 使用太陽深度圖、12 組天空遮蔽取樣、環境光與港區霧，倒影使用鏡射相機，水面加動態法線和船影。對每格取樣次像素位置和快門內時間，將時間限制在本鏡，不跨切點。

## 2. 十輪試片與修改

下表是原 v1 的歷史案例。沿用[複查原則](scene.md)分配互評、選格、建模、複拍與記錄。

| 輪 | 觀察、修改與複驗 |
|---|---|
| 01 | 合併場景，用同鏡位比較渲染。查州廳前穿屋、碼頭荷車與工場被船桅遮住，移動填景與泊位後重拍。 |
| 02 | 打開道路消失點，分散成排人群，清除擋住州廳正門的電桿。查 288、804 與市役所側翼。 |
| 03 | 九鏡比較霧、天空、材質對比與水面擾動。查 1356 的倒影及空拍倉庫層次。 |
| 04 | 按商家區分攤貨，補溝蓋、雜草、氣窗、落水管與堆貨。查 1、96、220、648。 |
| 05 | 第三鏡移到亭仔腳內，從 385–552 取九個位置，查柱間視差、招牌厚度和店內死黑。 |
| 06 | 補暖色反射光與船影，調樹木、官署與貨物旁站位。查 924 的立面、腳底及箱堆相交。 |
| 07 | 調整次像素與快門取樣，禁止跨切點插值。用 612–659 共 48 格、兩秒原生 4K 動態片檢查電線和細纜閃爍。 |
| 08 | 薄化招牌、調磚縫、分層窗簾與鞋底接地。查 527、864 及鏡頭最靠近建物處。 |
| 09 | 移除樹幹遮擋，微調騎樓眼高與注視點。複查 552、852、864、1128 及全片幾何淨距。 |
| 10 | 調整碼頭起訖與視線，確認貨輪、棧橋和吊臂同框。收斂霧、水色、取樣，重查九景、切點和全片解碼。 |

改幾何或相機後重跑 make，改引擎後重編譯，改材質重做 prepare。下列為歷史參數範例，每輪另給編號。

```zsh
src/check.sh 01
src/check.sh 02 288 390 468 648 750 804 924 1056 1100
mkdir -p checks/07
TAKAO_AA=8 src/film.sh 612 659 checks/07/motion.mp4
TAKAO_AA=16 src/check.sh 10 59 299 473 631 833 905 1128 1210 1430
```

`check.sh` 呼叫 `work/Takao frames 1280`，將 BGRA 1280 × 720 串流拆成九張 PNG，以 512 × 288 小圖組合成 3 × 3 對照圖。對同鏡位的 Metal 和 Cycles 畫面，先對齊構圖與輪廓，再判讀反射、陰影、霧與色調。確認動態片為 48 格、兩秒、無切鏡混影。

## 3. 原生 Metal 影片

```zsh
TAKAO_AA=16 src/film.sh 1 1440 work/Film.mp4 2>&1 | tee logs/render.log
mv work/Film.mp4 outputs/Takao-1930-4K.mp4
.venv/bin/python src/chapters.py | tee logs/chapters.log
.venv/bin/python tests/movie.py | tee logs/decode.log
```

`work/Takao movie 3840 1 1440` 將每格 16 次取樣的 BGRA 影像直接送給 FFmpeg。使用 3840 × 2160、24 fps、無聲、VideoToolbox 硬體 HEVC、hvc1、58M、GOP 48、yuv420p、BT.709 原色／矩陣／傳遞曲線、TV range、faststart。沒有逐格 Cycles PNG 續渲清單。以鏡頭表寫入 1/24 時基的九章，起點減一、終點維持原格號。重封裝前後核對 HEVC 封包雜湊一致。解碼 1,440 格，檢查黑格、重複格、八個切點及章節至 60 秒。從成片另擷取九景總覽。

## 4. Mac 自由漫遊

```zsh
src/package.sh 2>&1 | tee logs/viewer.log
APP="$PWD/outputs/高雄街景 1930.app"
plutil -lint "$APP/Contents/Info.plist"
codesign --verify --deep --strict "$APP"
(cd / && "$APP/Contents/MacOS/Takao" --self-test)
```

- `walk.inc` 用 MetalKit 顯示 1920 × 1080 內容，共用影片引擎。`package.sh` 只對新建的本機 App 做臨時簽署。可執行檔在 Contents/MacOS，Resources/src 放 shader，Resources/work 放幾何、分組、鏡頭與四份 .dat。這是 Apple Silicon 離線測試版，未經公開發行公證。
- 從專案外啟動，九個位置分別移動、轉向並讀回 GPU 畫面，另驗證 MTKView 連續顯示六格。視窗中查 WASD、滑鼠拖曳或方向鍵環視、Q/E 升降、Shift 加速、滾輪視角、1–9 跳點、0 重播、空白鍵切換自由與自動、H 說明、Esc 離開。自由攝影機沒有牆體碰撞，交付時說明跳點復位方式。

## 5. Blender 場景與九張獨立靜幀

```zsh
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P src/blend.py -- --still 96 274 469 626 810 924 1049 1200 1356 --samples 64 2>&1 | tee logs/production-cycles.log
"$BLENDER" -b --factory-startup --disable-autoexec outputs/Takao-1930.blend --python-exit-code 1 -P tests/reopen.py 2>&1 | tee logs/reopen.log
```

舊版 Blender 以相同幾何與鏡頭另建材質、日光、天空、海面、相機關鍵格，Cycles Metal 靜幀取樣上限 64。驗證 `outputs/Takao-1930-####.png` 共九張原生 UHD，另製 `checks/Cycles.jpg`。重開 .blend 核對 44 張影像已內嵌、572 組幾何與海面，抽查起訖及切點兩側的機位、注視方向和水平視角。

全套交付時最後整合 README、製作方式、素材與考證筆記、九景預覽、十輪修改紀錄和各輪對照圖。實測舊版的 `.venv/bin/python tests/delivery.py`，複核所有相對連結、九張靜幀、十輪共九十張檢視圖、影片、場景、App 與測試紀錄。向使用者區分可編輯場景、即時視窗、影片及光線追蹤靜幀各自的限制。
