# 從基礎街廓製作考證修訂版動畫

現行主專案已整合考證修訂的九鏡，重建時無須載入原 v1 或整合前的動畫版。用 [共用流程](scene.md) 在 `rebuild` 副本跑完 `src/make.sh`，再從空白場景重建。沿用已封裝場景重渲時使用 `packed`。僅重編碼現有影格用 `batch`，直接到 [製作與驗收](production.md) 第 3 節。

改動下列任一模組前，依[文獻流程](history.md)確認鏡號與舊稿。改後同步修訂相應的推論與場景設計。例如調整抬箱步距時，對照 `freight.py` 及新試片更新第 07 鏡的步數、距離與動作時點。原有港邊照片只能支持其中可見的細節。

## 素材與綁定前置檢查

- 核對 [材質表](../../../../refs/材質表.md) 與 `assets/head/`。現有 MakeHuman HM08 的 `base.obj`、15 份 MPFB 的 .target.gz 及年輕／中年／年長、男女共六張 PNG。缺 OBJ 時取對應 HM08 的原始檔，不要保存 GitHub 網頁。檢查頂點編號與 UV。使用虛構人物。
- 缺形態檔用 `.venv/bin/python work/targets.py`，它依 `work/tree.json` 指定的 MPFB 修訂補下載。缺膚色圖用 `.venv/bin/python work/extract.py "$ARCHIVE"`，先令 ARCHIVE 指向本機的 MakeHuman CC0 系統 ZIP。用 `.venv/bin/python src/headmesh.py` 檢查臉型、眼睛、下顎等群組。素材齊備時省略下載與解壓縮。
- 原始群組順序、`group_index`、隨機種子與三角面編號決定部位。調整 `people.py` 拓撲、`takao.py` 排列或人物順序時，重跑 make，檢查 `work/performers/trace.py` 的插入點是否仍對應人物生成器，再以專案 Python 執行，逐人核對 `parts.json` 的角色、部位和三角面數。程式實際讀取 `src/performers.py` 內的 `_SEGMENTS`，需同步更新該資料與 routes。碼頭另查 `freight.py` 中 233–235、257 等索引是否仍依序對應營造工、工人、挑夫與棧橋荷車。能獨立追加的物件優先在基礎群組後加入。
- 若改建材編號，連同 `geo.py`、`blend.py`、`facades.py` 與依材質名稱取用的程式一起核對。更改店屋開間、朝向或座標要同步 `shops.shop`、`takao.py` 和 `facades.profile`。

## 依建置順序修改

現行 `src/build.py` 先呼叫 `blend.base_scene()` 建幾何、PBR 材質、天空、海面與攝影機，再由 `animate()` 依序套用下列六個模組和攝影機曲線。基底尚無完整運鏡，不可直接交付。每次從乾淨基底建一次，避免在已打包的動畫上重複套用。

1. **市街人物**　`performers.py` 為 51 人建立相對形態鍵。34 條 routes 記錄中點格號、位置、朝向、速度、週期及起訖。方向角從 −Y 繞 Z 軸計算，完整步態週期的前進距離為速度 × 週期格數 ÷ 24。每循環 28 個姿態，腳跟著地、平掌抵消根節點位移、腳尖推離、屈膝擺腿。用兩節逆向運動學解腿，髖肩反向、雙臂交替，包袋和擔子跟隨握點。對位移和權重強制線性插值，避免落腳時打滑。17 位停留者以 12 個樣本、不同起始相位做呼吸和轉頭。
2. **碼頭貨運**　`freight.py` 以 `i = f - 985` 取 0–143 的動作資料。`cargo(i)` 同時驅動木箱、兩人握把目標與第七鏡跟拍。兩人分站兩端，一人前進、一人後退。先定兩組墊木與把手，再解手臂、腿、軀幹與重心。第 1007–1024 格抬高約 0.412 m，1022–1096 格六步共走 2.58 m，1094–1112 格降到另一對墊木，至 1128 格鬆手起身。起步與收步和升降略有重疊。使用集合 `碼頭鐵道・抬運`，保留寬簷草帽、頭巾和無商號印記的箱面。檢查後方挑擔工、軌道淨空、接觸陰影和手指空隙。動作寫成形態鍵與位置關鍵格。港區從原有 29 人增加兩位抬工，連同市街共 82 人。
3. **面孔**　`headmesh.py` 混合年齡、臉型、鼻寬和表情，`portraits.py` 用眼睛至下顎與頭部朝向對齊，保留 HM08 UV 和帽子。五名巡查採白色夏服、長褲和深色鞋。為了維持部位索引，基礎網格仍有舊眼鏡，`portraits.py` 把巡查的鏡框併入 `Replaced skin` 隱藏，保留帽簷金屬件。其他角色另依設定處理。遮住舊臉，補眼球、虹膜、眉毛、皮膚微凹凸與次表面散射。市街 51 張臉沿用身體的 Action 與 slot，兩名抬工另加錯開的眨眼，共 53 張。檢查頸線、帽沿穿插和頭身是否同步。
4. **街屋與官署**　`facades.py` 僅處理目標店面、官署、岸壁上屋、工廠及遠景。用真實尺度控制磚縫、灰泥、水痕與粗糙度，近處倒角，補窗框、竹簾、窗簾、排水管、盆栽及庭樹。確認 `湊町市役所・粗面壁` 只用於中央立面，並比對非目標物件有無被共用材質牽連。
5. **街道與自然光**　`streets.py` 以世界座標延伸車轍和壓實土色，打散重複紋理，碎石落葉集中路緣。核對東南向太陽、HDR 亮點方向與單一主影，騎樓及碼頭以面光源模擬反射。現行 AgX Medium High Contrast 曝光為 +0.19，注意 `streets.light` 會覆蓋基底部分設定。檢查暗處木門和地磚仍能辨認。
6. **港灣收尾**　`finish_quay.py` 加舷窗、盤索、鉚釘、鋼板與鏽色，調整搬運工布料和膚色。依物件的 `source_name` 找出「小船」群組，為十二艘小船各自設定不同相位的升沉與搖擺，檢查吃水、船影與 `blend.py` 動態水面法線在時間上是否連續。

相機讀取 `work/camera.txt`。以 36 mm 水平片幅換算焦距，保持四元數符號連續，線性插值。按鏡頭指定對焦距離，光圈 f/7.1。各鏡首格前、末格後多固定 0.26 格，確保 0.32 格快門不跨鏡拖影。

## 建置與局部診斷

```zsh
src/build.sh
```

在獨立批次內直接輸出 `outputs/Takao-1930.blend`。打包並核對實際使用的 50 張圖，使用以 .blend 為基準的相對路徑。若改用 `src/build.sh --out work/rebuilt/Takao-1930.blend`，只有存檔位置改變，work、logs 仍會寫入，試渲需明確載入該檔。正式腳本固定讀取 outputs 下的檔案，切勿僅搬動 .blend 破壞相對路徑。

有疑點時按需執行下列診斷，函式定義見 [SKILL.md](../SKILL.md)。各自開獨立背景程序。先執行[封裝、模型、服飾、軌道與步態檢查](production.md)，再觀察局部畫面。

| 目標 | 操作 |
|---|---|
| 臉部、步態與道具 | `takao_scene tests/faces.py` 拍 64、68、72 號臉部。`takao_scene work/performers/test.py -- 259 274 294` 核對權重並輸出三張預覽。`takao_scene work/performers/profile.py` 看 69、66、71 號側身。 |
| 握點和動作持久性 | `takao_scene work/freight/measure.py` 列出腿、臂伸展比超過 1.01 的次數，需人工確認首兩組計數均為零。`takao_scene work/freight/persistence.py` 測集合寫出重載，`takao_scene work/freight/test.py` 試拍七個時點。要看雙手與把手，使用 [Metal 原鏡位與特寫](production.md) 的 `--grips`。`takao_scene work/freight/hands.py` 用 CPU，只取其中一側。 |
| 建築 | `takao_scene work/facades/test.py -- 435 627 804 922 1205` 會在 `work/facades/` 出五張圖，省略格號時只會印出統計。僅在 make 完成的批次用 `"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P work/facades/verify.py` 單測立面，此腳本清空記憶體場景重建。 |

若 71 號人物在 281–301 格的側身圖被果攤遮住，請先檢查鏡位。若要核對鞋底與提箱，僅在工作副本把 `work/performers/profile.py` 另存同一目錄的 `profile71.py`，在關閉景深後設定 `cam.data.clip_start = 2.4`，將外層迴圈改為 `for i in (71,):`，輸出前綴由 `side-` 改為 `clip-`。再跑 `takao_scene work/performers/profile71.py` 取得六張對照圖。近裁切僅供動作檢視，仍要用原鏡位判斷遮擋，並以步態測試檢查碰撞。

正式播放應能在禁止自動執行腳本的狀態下運作，無需外部動畫快取、執行期驅動程式或 MakeHuman 外掛。
