# 臺灣主角的近景眼神與表演

這個版本使用八人角色包中的 V26 主角 you。開啟同資料夾的 `hero-closeup.glb`，選擇動畫 `NoticeAndSmile` 即可播放。影片和四格預覽都從這個 GLB 重新匯入 Blender 渲染。

![主角四個動作的近景對照](preview.jpg)

[Blender 可編輯模型](hero-closeup.blend) · [GLB 動畫模型](hero-closeup.glb) · [MP4 預覽](hero-closeup.mp4)

[開啟七項人物滑桿說明](SLIDERS.md) · [下載可調身形與表情的 Blender 場景](hero-sliders.blend)

## 怎麼編輯

使用交付包內的 `hero-closeup.blend`，按空白鍵即可預覽。要改視線，選眼球網格，開啟「物件資料屬性 → 形狀鍵」，在需要的影格調整數值並插入關鍵影格。Left 和 Right 指角色自己的左右眼。每眼各有向內、向外、向上、向下四項。例如要看向畫面右邊，可同步調高 `eyeLookOutLeft` 和 `eyeLookInRight`。水平控制全量為 18°，垂直為 10°。同一軸同時使用兩個相反方向會讓形狀鍵線性混合，建議一次使用一個方向。

這段 2.9 秒的表演由第 0 格到第 87 格，每秒 30 格。角色先移動視線，頭部跟著轉約 13°，回頭時眨眼，最後微笑並回到中性表情。GLB 提供 53 骨、既有 10 個人體表情和新增 8 個眼球形狀鍵。模型的原始中性外觀、貼圖解析度、衣著皆沿用主角 V26。本輪著重眼神、頭部及臉部動作，頭髮髮片與膚質近看仍較簡化。

## 從原角色重建

來源是 `taiwan_v29_eight_character_current_bundle.zip` 內的 `models/you.glb`。原始 SHA-256 為 `f6a4e98ecdd4e36f93b353a74448ffb0d3d79437fc695bfed65596ffc7ea8c7b`。來源角色由 MPFB 產生，服裝、Faceunits 與配件來源見隨附紀錄。這個腳本針對該版本眼球座標、名稱和骨架。執行需要 Python 3 和 NumPy，渲染另需 Blender，本次測試版本為 4.3.2。

從此目錄執行，下方的 SOURCE 換成原角色 GLB 的路徑。

```sh
python build.py SOURCE.glb output/hero-closeup.glb
python verify.py SOURCE.glb output/hero-closeup.glb
blender -b --python-exit-code 1 -P review.py -- output/hero-closeup.glb output
```

`verify.py` 比對原二進位資料、骨架、網格、UV、材質、紋理和既有形狀鍵，並逐項核對左右眼隔離、轉動方向、距離及法線長度。`review.py` 於乾淨場景讀取成品、抽查六個影格、檢查內嵌圖片、建立含攝影機與燈光的可編輯場景，並輸出五張實際渲染。交付的 .blend 由 GLB 建立，可編輯網格、表情、動畫及鏡位。MPFB 原生人體的參數化建模歷程保存在既有 V26 母檔。此次驗證涵蓋 Blender，遊戲引擎與手機端尚待測試。

## 角色來源

主角沿用 V26 的 MakeHuman 人體、短髮、鞋與臉部表情。Polo 衫來自 Namuhekam，褲裝來自 Cortu，Faceunits01 來自 Mika Suominen。主角的帽領外套與識別證沿用 V26；本次新增眼球變形資料和表演時間軸。原始素材來源紀錄見 [V26 角色穿搭與授權](https://github.com/aitest-ai/3dcodeverse-lab/pull/45) 及 [MPFB](https://github.com/makehumancommunity/mpfb2)。
