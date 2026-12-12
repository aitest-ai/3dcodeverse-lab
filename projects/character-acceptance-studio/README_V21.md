# 港町人物誌　角色工作室 V21

本版是六位著衣人物的外觀與動作審查包。所有人物均為 0.21.0 候選。原有地圖、母檔與 PR 保持原狀，沒有自動升級。

## 從 GitHub Actions 交付包開始

1. 下載本次工作流程的 `port-town-v21-studio-*` 並完整解壓縮。以 Chrome 或 Edge 開啟 `OPEN_STUDIO_V21.html`。這個檔案已內嵌 6 位新角、2 位原角、骨架設定與 Three.js。母檔、說明和影片另存於同一資料夾內。
2. 選左欄肖像，按「臉部」「側臉」「領口」「肘袖」「腰臀」或用滑鼠拖曳旋轉、滾輪縮放。勾「同鏡位比較」，左側可選原角或其他人物，右側顯示新角。全身同尺度，臉部各自跟隨頭骨。跨骨架只同步播放進度，沒有互換骨頭或套用另一人的動畫。
3. 選擇待機、走路、跑步、起步、停步或左右轉身。暫停後每次按「±1 格」移動 1/60 秒。步行、跑步預設循環，關閉「跟隨人物」再按「世界位移」可檢視根節點移動。「串接」是逐段播放，未做過渡混合。
4. 展開「版本、模型下載與授權」可取得檔案。選部位、紀錄觀察並匯出 JSON。觀察包含時間、動作、鏡位和雙方的 ID、版本與 SHA-256。檢查記錄留在瀏覽器分頁，關閉之前請匯出。
5. 若本機瀏覽器限制 file URL，請在解壓目錄以 Python 3 執行 `python3 START_STUDIO_V21.py --open`。預設網址為 `http://localhost:8821/web-v21/`，需要 WebGL 2。沒有網路依賴或降級模型。

## 六位人物

| ID | 人物 | 原生骨架 | 外觀設計與檢查重點 |
| --- | --- | --- | --- |
| port-qing | 以晴，陶藝師 | Harbor 65 | 圓顎、髮髻、耳環、陶紅短外套、橫扣與低袋 |
| port-wen | 文修，書店主人 | MPFB 53 | 收窄顎線、灰白短髮、圓框眼鏡、靛藍開襟與單袋 |
| port-lan | 沐嵐，潮間帶調查員 | Harbor 65 | 短髮、橢圓框眼鏡、雙排釦與直筒褲 |
| port-hai | 海叔，船舶木工 | MPFB 53 | 寬顎、鬍鬚、羅紋針織帽、較厚腰圍與雙工作袋 |
| port-rui | 芮安，單車領騎員 | Harbor 65 | 高顴骨、編髮、紫色運動上衣與窄身線條 |
| port-song | 松伯，茶園主人 | MPFB 53 | 方顎、短鬍、寬簷草帽、橄欖綠上衣與盤扣 |

六人共用兩套基底，臉、四肢長度及原動作仍有家族相似性。調整集中在顎線、顴骨、鼻樑、下巴、嘴角、肩、胸、腰、臀與褲管。保留手指、鞋底、骨長和既有步態。肩胸腰臀的參數是局部變形係數，不能當作量身尺寸。

### 素材和修改記錄

- 原生輸入鎖在 `59af33c8b5c1ca8f4893b1c9f010dd3244739f66` 的 `assets/{harbor-courier-review,taiwan-oldman-review}/0.3.0`。沿用 #176 樹中可重建的 V03 來源，沒有把 V20 被退回的袖口測試當成成品。沒有併入其他分支、外部遊戲人物或商用權重。
- Harbor 來自 #137 的 Quaternius Universal Base Characters 和 Universal Animation Library，CC0。服裝與既有適配來自原專案。另一基底為台灣 V29，MakeHuman Community、Data Collection AB、Joel Palmius、Jonas Hauquier 的 CC0 素材及 MRT 的 CC0 T 恤與毛料褲。動作沿用各角色已適配的 0.3.0 原生 NLA。七段片段的編排、起停轉身與接地修正沿用專案記錄，沒有訓練或宣稱使用真人擷取。
- 詳見 `THIRD_PARTY_NOTICES.md`、`sources/harbor-v02/assets/source-lock.json`、`sources/oldman-v29/LICENSE-SOURCE-HEADERS.txt`、`docs/INVENTORY.md` 和 `docs/GARMENT_STAGE_V03.md`。V21 程式、髮型、眼鏡、裝飾、版型和角色設計為本專案新增，沿用原專案授權範圍。第三方素材保留各自授權。
- 原始基底和原始貼圖保存在交付包，複本保持原解析度和原位元組。各新角色可改材質，部分服裝改用純色材質。GLB 只內嵌實際使用的貼圖。未把 0.3.0 已有的輸出貼圖當作更早期作者的最高解析母圖。
- `scripts/v21/roles.py` 定義人物，`sculpt.py` 在各自休息姿勢修改所有表情鍵，`forms.py` 負責權重與座標，`wardrobe.py` 產生版型與投影袋扣，`hairstyles.py` 建立髮型和配件。新角移除原包袋、手機及舊頭飾。MPFB 候選裁掉不透明衣物內的皮膚面，仍可從未裁切的原母檔另作版型。換成短褲、短上衣或透明布料前必須重新處理遮蔽。
- 每人檔案在 `library-v21/<id>/0.21.0/outputs/`，含可編輯母檔、GLB、原貼圖、骨架設定、asset_manifest.json、validation.json 與 report.json。根目錄 `receipt-v21.json` 列出每一組識別，`FILES.sha256` 列出除索引自身以外的交付檔。比較對象、來源 GLB、母檔和新模型各自有雜湊。

## 固定取用與重建

僅供隔離審查使用。將下例的 SHA 換成同一交付包 receipt 的完整值。工具會拒絕錯誤 ID、版本、雜湊、未明示審查用途及已存在的目的地。

```sh
python3 scripts/v21/pin.py --id port-qing --version 0.21.0 --sha256 <SHA256> --candidate-review --dest review/qing
```

下列指令於專案目錄執行。需要 Python 3.12、Blender 5.2.3，瀏覽器測試另需 Node 22、Playwright 1.57.0、Chromium、FFmpeg 及 Noto CJK。匯出固定 Blender 版本與 NLA_TRACKS，保留原骨架和表情。下載包已含成品，可用新資料夾作重建測試。

```sh
export BLENDER_BIN=/path/to/blender
python3 scripts/v21/build.py --out work/rebuild-21
mkdir -p work/cold-21
"$BLENDER_BIN" -b -t 4 --python-exit-code 1 -P scripts/v21/model.py -- reexport library-v21 work/cold-21
python3 scripts/v21/audit.py --cold work/cold-21 --output work/geometry-21.json
```

從 Git 空白輸出目錄建置時，執行 `python3 scripts/v21/build.py` 建立預設的 library-v21，之後可從 localhost 進入工作室。完整縮圖、影片、離線檔案和下載查驗的順序見 `.github/workflows/character-studio-v21.yml`。在修改前複製工作目錄，另設版本並重新產生雜湊。重新存檔可能因壓縮或匯出器中繼資料改變位元組，原鎖不會自動跟著變更。

## 已知問題與驗收分工

| 項目 | 證據和限制 |
| --- | --- |
| 程式與資料 | `evidence-v21/geometry.json`、各人 validation.json。驗證 ID 鎖、原圖位元組、骨架、原生動畫通道與不同的臉部位置資料。檢查不涵蓋全部拓樸缺陷。 |
| Blender | 5.2.3 背景模式建模與 GLB 匯出。第二個驗證包內的 geometry.json 記錄下載後重新開啟母檔並再匯出的比較。Blender GUI 與離線美術渲染未測。 |
| 瀏覽器 | `evidence-v21/browser.json` 記錄 Chromium WebGL 控制測試。`evidence-v21/index.html` 收錄每位的肖像、前後對照、多鏡位圖及走跑影片。另有下載包離線測試。 |
| 人工與裝置 | 手機真機、真人美術簽核、其他引擎與地圖整合均未測。390px 是 Chromium 窄視窗，軟體繪圖速度不代表手機效能。 |

第一版造型失敗，MPFB 頭飾和瞳孔重複套用物件縮放，Harbor 缺眉、胸線尖折。第二次調整移除重複縮放並重建上衣曲面，但男角衣襬過寬及單側小腿仍鼓起。以上過程保留在 Git 歷史。交付候選再修下襬、褲管權重、袖口、髮型和領緣。髮束、鬍鬚與布料未做物理模擬。注意短髮和肩部接觸、辮尾、袖口、雙手緊握、肩袖接縫、褲襠與鞋面的動態間隙。原生動作相同不代表已通過接地、步幅、手肘與動作美術驗收。這些候選仍禁止自動發佈或替換地圖中的角色。
