# 港町人物誌　V21 驗收紀錄

[完整工作室 ZIP](https://github.com/aitest-ai/3dcodeverse-lab/actions/runs/48928150194/artifacts/16597086547) · [下載後驗證](https://github.com/aitest-ai/3dcodeverse-lab/actions/runs/48928150194/artifacts/16597301894) · [建置與檢查](https://github.com/aitest-ai/3dcodeverse-lab/actions/runs/48928150194) · [操作說明](https://github.com/aitest-ai/3dcodeverse-lab/blob/783d6af46ddbcfc4e2a7ca2fa9be72045545355b/projects/character-acceptance-studio/README_V21.md)

下載後請解壓縮整包，開啟 `OPEN_STUDIO_V21.html`。完整的角色母檔、GLB、骨架與授權在同一包內。GitHub 需要登入及儲存庫讀取權限。GitHub Actions 交付包預定保留到 2027-03-12 03:59 UTC，若需長期使用請另存完整 ZIP。

![工作室六位人物及全身輪廓](portraits.jpg)

## 檢視人物

每位都是 0.21.0 候選。點人物可查看同一段走路與跑步的多鏡位連續畫面。完整影片在解壓縮後的 `evidence-v21/index.html`。各段依時間取樣，不能從播放秒數推算遊戲速度。

| 人物 | ID | GLB SHA-256 |
| --- | --- | --- |
| [以晴](port-qing.jpg) | port-qing | `05ac667712029bf8912f775796fc97379eb72dc2fd24122eac77ae452ee5984f` |
| [文修](port-wen.jpg) | port-wen | `9edd8865544487d8b1a2aebed5609f1fb90b42dd1afcf7ac290e457f7b656e69` |
| [沐嵐](port-lan.jpg) | port-lan | `265e606dbc8668229d70b1ddf4e6e3fd9367c714313b97a44fa0c9c87f2ccd5e` |
| [海叔](port-hai.jpg) | port-hai | `e0581669a1721be0ebb2abada44950cbf52e133ae92c8fdbac8afaa27cf2669f` |
| [芮安](port-rui.jpg) | port-rui | `fb236dced0f6705b8a2ceeae16fa9c179ae1e3ad186052864bcb5911183dea27` |
| [松伯](port-song.jpg) | port-song | `cfec8cf58868259fdf2fef5a48ae9b4406575965385089d9ac3d60fd64a67b47` |

兩套來源均取自 59af33c8b5c1ca8f4893b1c9f010dd3244739f66 的 0.3.0 可編輯母檔。模型、角色骨架與來源三項鎖請見 [交付紀錄](receipt-v21.json)。下載後可執行 `sha256sum -c FILES.sha256` 逐檔複查。

![工作室操作畫面](viewer.jpg)

## 這輪造型檢查

取用同一時間點，從左到右依序是原角正面、新角正面、側面、背面和局部。前 3 格是步行，後 3 格是跑步。步行近看肘袖，跑步近看腰臀和衣襬。這些是從 [六支影片擷取的畫面](https://github.com/aitest-ai/3dcodeverse-lab/actions/runs/48928683572)，下列是看圖後的觀察，仍待美術人員確認。

| 人物 | 這次改動 | 尚需修正或確認 |
| --- | --- | --- |
| [以晴](port-qing.jpg) | 髮髻與耳環，圓顎，陶紅短外套 | 胸前原本的尖折已減輕。跑步時手掌仍握緊，抬腿時須檢查褲襠。 |
| [文修](port-wen.jpg) | 灰白短髮，窄顎，靛藍開襟 | 步行側面能看見肩膀前移，跑步 42% 的側傾明顯。要另驗肩頸和重心。 |
| [沐嵐](port-lan.jpg) | 短髮與橢圓眼鏡，雙排釦 | 肩線接縫清楚，側面髮尾貼近肩膀。需補做轉頭與聳肩時的間隙測試。 |
| [海叔](port-hai.jpg) | 寬顎、鬍鬚與針織帽，加厚腰身及雙工作袋 | 肖像可見鬍鬚分段條紋。大步時後襬與腰頭距離偏小。 |
| [芮安](port-rui.jpg) | 顴骨、編髮與髮帶，運動上衣 | 辮尾與後領接近，跑步時沒有獨立髮辮動態。肩袖仍有稜角。 |
| [松伯](port-song.jpg) | 方顎、短鬍與草帽，綠色盤扣衫 | 跑步 42% 身體明顯側傾，胸袋和衣襬跟著軀幹變形。須檢查袋口與腰頭。 |

以晴、沐嵐、芮安沿用 Harbor 的 65 根骨骼與休息姿勢，文修、海叔、松伯沿用台灣 V29 的 53 根骨骼與休息姿勢。兩組共用檢視、取樣和雜湊查核方式，各用自己的骨長、衣物權重與七段動作。每組內的四肢長度和步態仍相似。下輪先把步態和服裝分開檢查，從側傾最明顯的一格向前、後逐格確認腳底接觸、髖部位置與身體傾角。

## 驗收邊界

- 程式核對六個不同角色的網格、骨架與動作，原始 GLB 與母檔未變。含六人各七段原生動作的時間取樣。各段比對 15% 和 44% 兩個時間點，確認關節有移動。未重做原有步態。
- Blender 5.2.3 背景建模和下載後母檔重開、重新匯出皆有驗證。獨立執行機核對 ZIP 及 274 個檔案的清單，六份重新匯出的 GLB 皆與交付檔逐位元組一致。未做 Blender GUI 或離線渲染美術審查。
- Chromium WebGL 在本機伺服器與離線單檔上執行互動測試。窄視窗是軟體測試，沒有手機真機、人工美術簽核或地圖上線驗收。
- 走跑時的手指握得偏緊，有些肩袖銜接仍有折角。步態、手肘、腳滑和穿地尚未取得美術驗收結論。暫不套用到任何地圖。

## 封存

- 建置來源為 [`783d6af46ddb`](https://github.com/aitest-ai/3dcodeverse-lab/commit/783d6af46ddbcfc4e2a7ca2fa9be72045545355b)。
- 完整 ZIP 的 SHA-256 為 `d821056ccc280261f77a342824a10ce04e9b45ace06cb2e10de44da564be855c`。
- 獨立驗證 ZIP 的 SHA-256 為 `c790cf3e6700739b659be77332c2b030866d6b005bce0446649c4ec5c19faf0b`。
- 本目錄保存實際 Chromium 截圖、從 MP4 擷取的第 2、7、12、18、22、26 格對照及各人固定識別。工作室程式與背景建置步驟見 [專案目錄](https://github.com/aitest-ai/3dcodeverse-lab/tree/783d6af46ddbcfc4e2a7ca2fa9be72045545355b/projects/character-acceptance-studio/)。
