# 高雄街景・一九三〇 v4

約 1930 年高雄街景・3D 推想復原。v4 由 v3 的人物、街廓和商船延伸，重新計算行人交會、抬箱、放箱與起身。原本獨立的四張碼頭人物重繪現在用於模型的顏色與表面凹凸。

## 從哪裡看

本機完整批次在主專案旁的 `kh-in-1930s-v4`。進入該目錄，開啟 `outputs/Takao-1930-4K.mp4` 觀看 60 秒、24 fps 的 4K 片。若要檢查模型，開啟 `outputs/Takao-1930.blend`。主專案發行頁的同名檔案有自己的版本。影片、場景和逐格 PNG 均留在本機批次。

- **行人交會**　00:30 看灰衣職員和提箱人，跟到 00:31 切鏡。第 744 格的兩人投影由重疊 102 畫素改成相隔 269 畫素。
- **合力抬箱**　00:43–00:46 看前進者的腳跟、後退者的腳掌如何承接重量。第 985–1128 格包含準備、起身、換步、煞停、屈膝、放手及站直。
- **前後比較**　`outputs/交會與搬運對照.mp4` 左為 v3，右為 v4。前 8 秒按原速播放，接著用半速看放大處。每個原格重播兩次。另開 `outputs/九鏡修訂對照.html` 拖動分界線。

[人物與街廓對照](人物與街廓對照.html)內有兩版的原鏡頭和另設機位的特寫，可放大看四指握擔、髖部與衣袖。[交會六格](交會動作.jpg)和[搬運九格](搬運動作.jpg)均從新成片解碼。[九景預覽](九景預覽.jpg)依播放順序排列。

![頭巾工的耳側、眼神和頸部受光，來自 v4 的 Blender 檢查相機](頭巾工.jpg)

![袖褶、掌指和髖部，來自 v4 的 Blender 檢查相機](握把與袖褶.jpg)

以上照片感來自模型、紋理和燈光。放大時，西裝男的眉眼、草帽工頸側與袖口、沿岸同型貨輪和貨列仍可看出建模痕跡。歷史圖像能支持作業環境與服飾類型，無法確定角色身分、動作時序、個別戶界或實際航次。

## 從 Git 素材建立 v4

下列指令在有 Skill 的主專案根目錄用 zsh 執行。[v4 差異檔](Takao-v4.patch)從全新主版副本套用一次，內含所需的前版程式、測試、說明與逐鏡文獻。已有完整的 v4 批次時，可直接用它做 `--source`，省略載入差異檔及複製圖片。

```zsh
set -eo pipefail
PROJECT="$(pwd -P)"
SKILL="$PROJECT/.codex/skills/rebuild-takao-1930s"
BATCH="$(mktemp -d "$PROJECT/../takao-v4.XXXXXXXX")/scene"
python3 -B "$SKILL/scripts/stage.py" rebuild "$BATCH" --source "$PROJECT"
cd "$BATCH"
git apply --check --whitespace=error "$PROJECT/v4/Takao-v4.patch"
git apply --whitespace=error "$PROJECT/v4/Takao-v4.patch"
mkdir -p assets/transfer
cp "$PROJECT/v3/頭巾工近景.png" assets/transfer/portrait.png
cp "$PROJECT/v3/握把與袖褶.png" assets/transfer/grip.png
cp "$PROJECT/v3/草履落步.png" assets/transfer/step.png
cp "$PROJECT/v3/抬箱過軌.png" assets/transfer/pair.png
shasum -a 256 -c "$PROJECT/v4/來源圖.sha256"
python3 -B "$SKILL/scripts/check_history.py"
```

接續副本的 `src/README.md` 建環境、測試 Metal、更新史實文獻並重建。四張 [v3 來源圖](../v3/README.md)須先通過[來源檢查](來源圖.sha256)。在 Blender 使用 `tests/photo_binding.py` 檢查內嵌來源和材質節點，`tests/eye_motion.py` 抽查眼瞼，`tests/gait_final.py`、`tests/carrier_gait.py` 核對交會及步態。完整的 v3 批次只在重新製作跨版對照時用到。
