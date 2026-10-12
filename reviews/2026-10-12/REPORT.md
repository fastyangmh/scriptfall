# Scriptfall 全面審查與修正報告

- 審查日期：2026-10-12（Asia/Taipei）
- Repository：[fastyangmh/scriptfall](https://github.com/fastyangmh/scriptfall)
- 審查基準：`main` / `7070aec69af11a90dfd128b4d107480b702da0a2`
- 修正分支：`review/2026-10-12-full-remediation`
- 結論：確認 **15 項缺陷，全部已完成實作修正**；完整測試 6,105 項全數通過。
- 最終產品來源 SHA-256：`a3ff80e9af5f0b4f6e2342e10ac93e9bfac882d73e8dca511787405d4dd72ee7`

本次以可重現問題、既有產品規格、回歸測試與實際繪圖結果作為判斷依據。
「已修正」指下列確認缺陷的修正及對應驗證，不代表所有平台、流派、隨機種子
或玩家的主觀體驗都已達到最優。原生設備與真人體驗的證據界線列於最後一節。

## 一、審查範圍與產品契約

| 範圍 | 檢查內容及結果 |
| --- | --- |
| UI／UX | 主遊戲 HUD、目標／危險提示、Character 七個區段、技能完整資訊、商店與物品服務、縮放及標籤碰撞；修復戰鬥提示及錯誤 Skills 導引。 |
| 操作體驗 | 方向鍵、指標選目標、鍵盤焦點、輸入擁有者、重綁提示、面板暫停、Programming 執行／暫停／單步；保留既有操作契約並納入回歸。 |
| 遊戲性與玩法 | 九職業目錄、四個共用槽、Counter、Guard、Evade、召喚歸屬、裝備與獎勵；修復死亡來源仍出招的錯誤。 |
| 終局內容 | 等級／技能／點數上限、Paragon、Tier／Trial 解鎖、密度與精英上限、目標完成及重玩；九職業自然成長與 18 個終局情境通過。 |
| 怪物設計 | 18 種敵人（含 2 種 Boss）、六種戰術角色、預警→生效→恢復、視線與地形、死亡清理；改善辨識、提示與死亡後行為。 |
| 遊玩體驗與打擊感 | 成功／拒絕施法事實、傷害與死亡事件、音效預算、揮擊範圍、暫停與減少閃爍；修復音效被吞及揮擊範圍不符。 |
| 角色與怪物外觀 | 九職業及六戰術怪物改為可區別的原創圖集，修復 Hellhound 面向；保留動畫狀態、尺寸與資源鍵。 |
| 音效 | WAV 損毀／缺漏、裝置關閉、聲道、音量與暫停、事件對應、PCM 完整性；新增隔離與混音／預算修正。 |
| Python 體驗 | 載入、熱重載、可信腳本限制、錯誤／恢復狀態、指令原子性；阻止超量讀取及無法執行的 lazy update。 |
| 程式碼與架構 | simulation 權威、不可變觀察、種子亂數、持久化交易／回滾、資源生命週期；修復隱藏來源外洩與 SQLite 連線未關閉。 |
| 單元／整合測試 | 為實際失敗新增回歸，完整 runner 確认每案恰好執行一次；新增執行前後來源一致性檢查。 |
| 說明文件 | 玩法、架構、腳本、藝術規格、控制說明及封裝副本、API 與範例同步修正並驗證。 |

保留 macOS Apple Silicon 發行範圍、方向鍵手動移動、四個共用主動／被動技能槽、
simulation 權威與種子亂數。Python API 仍為 1.0、存檔 schema 仍為 16，歷史
migration 不變。未提高 callback 時間／行數／來源大小預算，未略過失敗測試，
未改版本或發行狀態。

依據：[架構](../../ARCHITECTURE.md)、[貢獻規範](../../CONTRIBUTING.md)、
[成長規格](../../docs/gameplay/PROGRESSION.md)、[職業機制](../../docs/gameplay/CLASS_MECHANICS.md)。

## 二、確認缺陷與結案狀態

P1：可能中斷遊戲或產生錯誤戰鬥結果；P2：功能、辨識、可靠性或證據完整性
問題；P3：局部外觀／文字一致性問題。同一問題的多個測試不重複計數。

| ID | 優先級 | 確認問題 | 修正後行為 | 狀態 |
| --- | --- | --- | --- | --- |
| GAME-01 | P1 | Counter 擊殺來源後仍攻擊、召喚或觸發精英效果 | 同步傷害邊界重查來源生命狀態 | 已修正 |
| API-01 | P2 | 狀態效果洩漏隱藏敵人的 ID | 公開觀察遮蔽未知來源，內部歸屬保留 | 已修正 |
| AUDIO-01 | P1 | 音檔／mixer 錯誤可中斷遊戲 | 單音檔隔離、裝置錯誤降為靜音 | 已修正 |
| AUDIO-02 | P2 | 音效占用音樂 channel 0 | 音樂固定 0，音效只用 1–15 | 已修正 |
| AUDIO-03 | P2 | 無聲事件耗盡八個音效預算 | 只計算實際播放成功的提示 | 已修正 |
| AUDIO-04 | P2 | 新職業近戰／物理遠程技能使用通用施法音 | 依正式技能標籤選擇音效 | 已修正 |
| UI-01 | P2 | 實際 GameScreen 遺漏戰術與狀態標籤 | 原生文字、危險優先、持續幾何提示 | 已修正 |
| ART-01 | P2 | 多個職業及戰術怪物完全共用外觀 | 九職業、六戰術怪物使用獨立輪廓 | 已修正 |
| ART-02 | P3 | Hellhound 四個面向相同 | 左右鏡像、前後不同的四足輪廓 | 已修正 |
| FEEL-01 | P2 | 所有近戰弧線都固定為 18 單位半徑 | 使用該特效配置的半徑 | 已修正 |
| UI-02 | P3 | 技能導引指向已改名的 Build | 統一為實際 Skills 目的地 | 已修正 |
| PY-01 | P2 | stat 後檔案增大繞過 256 KiB 限制 | 實際二進位讀取有界，超量拒絕 | 已修正 |
| PY-02 | P2 | async／generator update 顯示 Running 卻未執行 | 載入及回傳值雙重拒絕，回滾指令 | 已修正 |
| SAVE-01 | P2 | Diagnostics 結束後 SQLite 連線仍開啟 | 成功與錯誤路徑立即關閉唯讀連線 | 已修正 |
| QA-01 | P2 | 來源在測試中改變仍可取得通過收據 | 前後指紋不一致即失敗，保留實際結果 | 已修正 |

### GAME-01：死亡後行為與反擊結算

讓剩 1 HP 的 Ash Tyrant 在 BLAST 結算時被 Counter 殺死，普通攻擊正好可用，
原始 AI 仍繼續普通攻擊，使玩家收到兩次傷害。Grave Warden 在普通攻擊被
Counter 殺死後也會繼續召喚到期的兩隻 Skeleton；精英效果迴圈亦未重查來源。

現在 Ash Tyrant 只保留觸發 Counter 的一次傷害、Grave Warden 不再死後召喚，
死亡 Fire Enchanted／Frozen 來源停止剩餘效果。活著的 Vampiric 敵人打出致命
一擊仍可正常吸血，Volatile 明確定義的延遲死亡爆炸也保留，避免取消合法效果。

實作：[AI](../../src/scriptfall/game/monsters/ai.py)、[精英](../../src/scriptfall/game/monsters/elite.py)。
證據：[Boss 回歸](../../tests/test_boss_counterplay.py) 的
`test_counter_kill_during_blast_cancels_ready_ordinary_attack_in_same_update`、
`test_counter_kill_during_warden_attack_cancels_due_summons_in_same_update`，及
[精英回歸](../../tests/test_f16_encounters.py) 的死亡來源與活來源致命吸血案例。

### API-01：霧中支援來源

看得見 Skeleton、看不見提供 keeper_cover 的 Crypt Keeper 時，原始
`StatusView.source` 仍公布 Keeper ID。發現／死亡事件及移出視野後的玩家狀態
也有相同問題。現在公開 snapshot 與 entity 事件以既有 `unseen` 表示未知敵人
來源，保留玩家與己方召喚物的已知歸屬。simulation 內部來源不變，死亡清理及
不疊加規則仍有效；新觀察依最新視野更新，舊觀察不被回溯修改。

實作：[Entity.view](../../src/scriptfall/game/models.py)、[Simulation](../../src/scriptfall/game/simulation.py)。
證據：[test_f18_archetypes.py](../../tests/test_f18_archetypes.py) 的
`test_effect_source_views_follow_visibility_without_mutating_ownership` 及
`test_discovery_and_death_events_do_not_expose_hidden_keeper_source`；保留 snapshot
重用既有可見集合、單次視野計算的契約。

### AUDIO-01～04：音訊可靠性與回饋

原始路徑預檢未涵蓋解碼、聲道建立、播放、音量、暫停及裝置關閉的失敗。
現在缺漏或損毀 clip 只記錄一次並單獨靜音，mixer 失效才停用本次 host 音訊。
新場景音樂缺漏時停止舊場景音樂，其他音效仍可用；no-audio 不接觸 mixer。

真實 dummy mixer 測試重現 `set_reserved(1)` 仍允許 `find_channel()` 回傳
空閒 channel 0，因此改用明確的 1–15 音效池；池滿丟棄提示，不占用音樂聲道。

原先八個無音效對應的事件就能耗盡八個提示額度。現在 Audio 回傳實際播放結果，
Presentation 只計算成功提示並保留去重；12 個無聲事件加 12 個有聲事件的案例
恰好播放八次，重看同個 snapshot 不重播。

技能依正式 metadata 分為 melee、physical+ranged 的 arrow、其他的 cast。
Jab、Knight Strike、Fury Strike、Assassin Cut、Aimed Shot、Prepared Dart 均有
案例；Spirit Bolt 與 Ice Lance 保留魔法音，不能只看到 projectile 就判定為箭。

實作：[audio.py](../../src/scriptfall/ui/audio.py)、[presentation.py](../../src/scriptfall/ui/presentation.py)。
證據：[test_audio_resilience.py](../../tests/test_audio_resilience.py)，包含真實損毀
WAV、裝置關閉、聲道隔離、池滿、預算、去重及技能分類。

### UI-01：戰術提示回到實際畫面

GameScreen 關閉舊 world labels 以避免放大低解析度文字，但最終解析度文字層未補回
Warden／Pursuer 準備與生效、Boss 轉階段、Chant／Haste 及戰術角色名稱，
玩家必須另外選目標查細節。現在使用玩家已觀察到的存活敵人資料繪製文字，
危險區與警告優先取得擺放位置，再放目標與角色，保持邊界且不重疊。

盾形、衝刺箭形、階段環、吟唱／加速線條在文字太密或減少閃爍時仍持續顯示。
呈現不增加隱藏資訊、不修改 simulation、不消耗 gameplay RNG。
實際檢視 1280×720 戰術情境及縮小畫面，確認 SLAM、PURSUER WINDUP、
WARDEN ARMING、CHANT 與六個角色能同時出現。

實作：[world.py](../../src/scriptfall/ui/world.py)。
證據：[test_world_scene_layers.py](../../tests/test_world_scene_layers.py) 的九個狀態
標籤、七個無文字幾何提示、危險優先及既有視野／邊界案例。

### ART-01～02：角色辨識與面向

基準九職業僅有五種圖集：Summoner 與 Mage、Knight／Barbarian 與 Warrior、
Assassin 與 Rogue 相同，六戰術怪物也沿用普通怪物外觀。這削弱從外形辨識
角色或威脅的功能，並與遺漏標籤互相放大。

沿用既有 deterministic 原創像素產生器，九職業分別採護肩、弓箭袋、帽與杖、
兜帽雙刃、拳套綁帶、骨製頭飾、冠盔與盾、粗臂斧、面罩圍巾。六戰術角色
分別採錘、光環長袍、圍巾弓、肋骨拳、叉形杖、塔盾。Ranger／Skeleton Archer
符合弓的辨識，Martial Artist 不再沿用劍形武器。

Hellhound 原產生器忽略 direction，四面都朝右；現在左右鏡像，前後四足形狀
不同。atlas 尺寸、狀態、方向及資源鍵保持相容，沒有外部圖像／音訊來源。
還原 88 份像素相同但編碼改變的 PNG，最後只改變七份既有 actor 圖像，增加
十份獨立 actor 圖像。Boss 圖像保留。

實作：[產生器](../../tools/generate_assets.py)、[manifest](../../src/scriptfall/assets/manifest.json)、
[ART_DIRECTION.md](../../ART_DIRECTION.md)。
證據：[test_actor_identity.py](../../tests/test_actor_identity.py) 驗證九職業四個 idle
面向各自具有不同輪廓、六戰術角色不同於原 alias、Hellhound 面向，另有完整
動畫矩陣與實際角色對照圖檢視。外觀代表職業／怪物角色，不是隨身裝備紙娃娃。
原創低解析度美術已改善辨識性，未宣稱達到最終商業美術的主觀品質。

### FEEL-01 與 UI-02：範圍與文字符合功能

特效配置已有不同 radius，例如 Cleave 35、Slash 18，但弧線繪圖固定為 18。
改用配置值後，35 單位案例的取樣誤差在一個取整像素內；命中計算及出招時序
不變。證據：[test_melee_sweep_uses_its_configured_reach](../../tests/test_presentation.py)。

HUD 按鈕為 `B Skills`，空槽卻說 `Empty - equip in Build`。同步修正 HUD、
空槽回饋、Berserk、World details、控制 registry、控制說明及封裝副本，全部
指向 Character 的 Skills。概念上的 build／preset 與內部 action IDs 保留。
較長的文字與共用 hit rectangle 一起驗證。
證據：[HUD](../../src/scriptfall/ui/hud.py)、[控制產生器](../../tools/controls_docs.py)、
[Character 回歸](../../tests/test_character_overview.py)、[完整資訊回歸](../../tests/test_game_info.py)。

### PY-01～02：來源邊界與同步 update

原本 stat 後無界讀取文字，外部編輯器若在兩步間增大來源，能在 callback
計時前載入超過 256 KiB。現在最多讀取 `MAX_SOURCE_BYTES + 1`，在 decode／
compile 前拒絕超量；恰好 256 KiB、含多位元組 UTF-8 中文的來源仍可接受。

原本僅檢查 `callable(update)`，async function、generator、async generator
及 async callable object 可通過載入，回傳 lazy object 卻未執行策略。現在
載入檢查 callback 型態，執行再檢查 awaitable／generator 回傳值，涵蓋同步
wrapper。拒絕位於時間限制及指令交易內，已排入命令不提交，普通 coroutine／
generator 會關閉。健康策略及明確恢復流程保留。

實作：[runtime.py](../../src/scriptfall/scripting/runtime.py)。
證據：[test_engineering_audit.py](../../tests/test_engineering_audit.py) 的 bounded
read、UTF-8 邊界、四類 lazy callback、回傳 coroutine 及 healthy reload 案例。
文件：[SCRIPTING.md](../../SCRIPTING.md)、[ARCHITECTURE.md](../../ARCHITECTURE.md)。
仍為可信 Python 策略環境，未新增 event loop 或改成不可信程式沙箱。

### SAVE-01：SQLite 資源擁有者

`with sqlite3.connect(...)` 管理交易而不關閉連線，原 Diagnostics 成功與
缺少 schema table 的錯誤路徑，結束後仍可對所捕捉的連線查詢。改用
`contextlib.closing` 後兩路徑立即關閉，錯誤回傳不變，存檔位元組完全相同。
實作：[diagnostics.py](../../src/scriptfall/diagnostics.py)。
證據：[test_readonly_diagnostics_closes_database_on_success_and_error](../../tests/test_engineering_audit.py)。
沒有 migration 或存檔格式變更。

### QA-01：收據綁定被驗證的來源

原完整 runner 只在開始記錄 source identity；真實 subprocess 中，一個修改
維護來源的成功測試仍能取得 passed。現在 worker 合併與案例完整性確認後再
雜湊來源，記錄前後 identity、`source_unchanged_since_start` 與
`changed_source_files`。不一致即失敗，但保留真實數量、JUnit、worker exit code。
回歸包含未變、修改、新增、刪除四種實際 subprocess。

實作：[run_tests.py](../../tools/run_tests.py)。
證據：[test_receipt_only_accepts_source_unchanged_through_test_execution](../../tests/test_test_runner.py)。
文件：[tools/README.md](../../tools/README.md)。此檢查比較起點與終點，不是檔案鎖，
也不宣稱可偵測異動後又還原完全相同位元組的暫時改變。

## 三、遊玩與終局驗證

### 3.1 九職業自然成長

使用維護中的 [natural_progression.py](../../tools/natural_progression.py) 的
`general` 策略、單 worker、`--require-endgame`。每案從新建 1 級角色開始，
使用正常取得的裝備、金幣、物品服務、技能及點數，未預先注入終局裝備或提高
callback 預算。策略會積極自動管理資源，因此模擬時間不等同新玩家上手時間。

| 職業 | Seed | 結束等級 | 總 ticks | 完成場次 | Paragon | 存檔重載 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Warrior | 27005 | 40 | 53,089 | 14 | 3 | 通過 |
| Ranger | 27006 | 40 | 53,779 | 13 | 3 | 通過 |
| Mage | 27007 | 40 | 61,789 | 12 | 2 | 通過 |
| Rogue | 27008 | 40 | 53,035 | 13 | 3 | 通過 |
| Martial Artist | 27009 | 40 | 57,085 | 14 | 3 | 通過 |
| Summoner | 27004 | 40 | 62,131 | 15 | 3 | 通過 |
| Knight | 27003 | 40 | 58,531 | 14 | 3 | 通過 |
| Barbarian | 27002 | 40 | 54,523 | 14 | 3 | 通過 |
| Assassin | 27001 | 40 | 50,011 | 13 | 3 | 通過 |

九案皆完成普通 Tier 1–10、重複 Trial 1 並解鎖 Trial 2；runtime errors、
異常 stop reason、指令拒絕均為零，存檔 roundtrip 全部成功。工具停點涵蓋
進入終局及封頂後進展，沒有自然一路完成 Trial 2–15。帳本、點數與資源使用
工具既有的嚴格對帳，未改驗收條件。

自然成長於整合期間執行，部分呈現／文字及活來源致命吸血邊界修正尚在完成，
因此這組是本次成長流程證據，不能冒稱每案都在最終相同指紋上執行。下列終局
矩陣與完整測試在所有產品來源凍結後執行，前後 identity 完全一致。

### 3.2 固定修正版的終局矩陣

九職業各測普通 Tier 10／Ashen Catacombs，以及 Trial 15／Infernal Crypt，
共 **18／18 完成、零死亡、零 runtime error**。每案 seed 123。

| 職業 | Tier 10 ticks | Trial 15 ticks | 結果 |
| --- | ---: | ---: | --- |
| Warrior | 5,329 | 5,251 | 兩案通過 |
| Ranger | 4,711 | 4,543 | 兩案通過 |
| Mage | 5,017 | 4,783 | 兩案通過 |
| Rogue | 4,435 | 4,633 | 兩案通過 |
| Martial Artist | 4,681 | 5,077 | 兩案通過 |
| Summoner | 5,383 | 5,161 | 兩案通過 |
| Knight | 5,545 | 5,983 | 兩案通過 |
| Barbarian | 4,987 | 4,921 | 兩案通過 |
| Assassin | 4,483 | 5,467 | 兩案通過 |

明確初始化配置：40 級、九件生成的 Rare ilvl 57 裝備各強化 +5、四個 FOCUSED
配置的 rank-5 技能、39 點職業主屬性、未配置 Talents／Paragon、五瓶藥水；
宣告普通 Tier 7 及前置 Trial 通關以解鎖端點。這些數值記在 driver 及收據，
不計為自然成長成果。

初始化後由正式 ScriptRuntime 執行維護中的 mechanic 策略；允許正常掉落的
正向升級，傷害、AI、掉落、固定步進與 callback 截止時間維持正式規則。
每案上限 40,000 ticks，矩陣 wall time **33.45 秒**。樣本證明指定配置能完成，
不能代表所有 build、種子、主題或玩家的難度與樂趣。

可重現附錄：[verify_endgame.py](verify_endgame.py)。執行前後 driver SHA-256：
`2efd07109eff0e7bd0543b13b30b5b4b6a6a359d3075cb68f46b4a0b49a03bdf`。
產品來源指紋與本報告開頭相同，兩者均未變。

### 3.3 設計評估

現有 Tier、Trial、Paragon、技能／裝備配置及怪物組合具有可測試的解鎖、進展
與完成契約。本次未發現必須增加上限、取消限制或重寫進度系統才能解決的阻塞，
因此集中修復錯誤結算、資訊公平性與回饋一致性。

普通遠程投射物依規格呈現已結算攻擊，沒有另外的飛行途中碰撞／閃躲模型；
預警型 Boss／精英技能則有模擬時間窗口與警告區。此差異記在
[MONSTERS.md](../../docs/gameplay/MONSTERS.md)。頭目數量、內容節奏、所有流派
吸引力及數十小時重玩意願，需要產品目標與真人資料；單一自動策略通關不足以
判定全面最佳化。

## 四、最終驗證紀錄

| 檢查 | 結果與範圍 |
| --- | --- |
| 完整測試 | **6,105 passed；0 failures／errors／skipped**。每個 collected case 恰好執行一次。pytest 347.98 秒，含 collection／收據的 runner 總耗時 354.27 秒。 |
| 來源一致性 | `source_unchanged_since_start=true`、`changed_source_files=[]`；開始／結束來源 SHA-256 相同，等於報告開頭與最終矩陣指紋。 |
| 文件 | 31 份 Markdown 的本地連結、兩份 generated API、51 份範例、366 段 Python snippets、schema／範例數及必要 notices 通過。 |
| 控制／範例同步 | `tools.controls_docs --check`、`tools.sync_examples --check` 通過。 |
| 公開 runtime 範例 | 51／51 通過，含 salvage、reroll、deposit、withdraw 的實際交易。 |
| 自然成長 | 九職業到 40 級、普通 Tier 1–10 與終局入口、存檔 roundtrip 通過。 |
| 固定版本終局 | 18／18 通過；產品與 driver 指紋前後相同。 |
| 主遊戲呈現 | 九職業／15 張最終截圖；HUD 在世界外、文字邊界不重疊、snapshot／RNG 不變；640×360、1280×720、1920×1080、1100×800 配置。 |
| Character workspace | 九職業／18 張圖，含七個區段與替代視窗尺寸。 |
| 技能／管理面板 | 九職業／130 次技能檢視／55 張圖，含裝備、商店、藥水、出售、分解、重鑄、Legendary、強化、倉庫。 |
| 音訊資料 | 16 個非靜音 WAV，全為 mono／22,050 Hz／16-bit；零削波，最大絕對取樣值 7,477。這是資料檢查，不是實際聆聽。 |
| macOS 建置輸入 | `build_release.py --platform macos --validate-only` 通過，146 個資源；版本仍 0.4.0。未執行原生打包或啟動 app。 |

完整 pytest 有四個來自既有 native slot helper 的 pygame
`Window.from_display_module()` DeprecationWarning，沒有失敗或略過，也未抑制
warning。這是目前鎖定依賴下的舊 display／Window 接合方式提醒；本次未更換
原生視窗架構，亦未把 warning 計為已通過的原生驗收。

開發期間另外通過工程 184、玩法 314、UI／音效最終影響範圍 386、較廣 UI／
操作 528 個 targeted cases；它們重疊，不可相加。Targeted 的 deselected 不混同
完整 runner 的 no-skip 要求。

中間失敗保留解釋：新圖集完成後，舊 release test 仍要求兩種怪物共用資源而
失敗，已改為現行獨立圖集契約並重驗；聲道隔離測試先重現錯誤假設再修實作。
交叉審查攔下「所有 projectile 都用箭聲」及「目標死亡就跳過活來源吸血」兩個
過度寬廣的修正，最後採精確條件並補回歸。沒有只展示無法解釋的成功重試。

原始 JSON、JUnit、日誌與圖片依專案規範留在忽略的 `build/validation/`，不混入
發行輸入。主要路徑：

- `review-20261012/full-final/`：完整結果、collection、JUnit、來源指紋。
- `review-20261012/examples-initial.json`：51 個公開 runtime 範例。
- `review-20261012/natural-warrior/`、`natural-eight-classes/`：自然成長及對帳。
- `review-2026-10-12/endgame-final.json`：最終初始化矩陣、來源與 driver identity。
- `review-2026-10-12/ui-after/`、`character/`、`panels/`：呈現收據與截圖。
- `review-2026-10-12/actor-lineup.png`、`tactical-cues.png`：人工檢視的角色與戰術畫面。
- `review-2026-10-12/audio-integrity.json`：PCM 檢查。

## 五、重現方式

本次環境：Linux x86_64、Python 3.12.14、pygame-ce 2.5.8、pytest 9.1.1，依
`uv.lock` 核對環境套件；macOS／Windows 專屬套件不在 Linux 安裝。設定
`PYTHONPATH=src` 確保使用當前 checkout，UI／音效採 SDL dummy。從 repository
root 執行，輸出必須使用新路徑，避免覆蓋證據：

```sh
uv sync --locked --extra dev --extra build

PYTHONPATH=src SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
  .venv/bin/python -m tools.run_tests --workers 1 \
  --output build/validation/review-20261012/full-final

PYTHONPATH=src .venv/bin/python tools/check_docs.py
PYTHONPATH=src .venv/bin/python -m tools.controls_docs --check
PYTHONPATH=src .venv/bin/python -m tools.sync_examples --check
PYTHONPATH=src .venv/bin/python tools/build_release.py --platform macos --validate-only

PYTHONPATH=src SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
  .venv/bin/python -m tools.validate_examples \
  --output build/validation/review-20261012/examples-initial.json

PYTHONPATH=src .venv/bin/python -m tools.natural_progression \
  --output build/validation/review-20261012/natural-warrior \
  --classes warrior --arms general --workers 1 --require-endgame

PYTHONPATH=src .venv/bin/python -m tools.natural_progression \
  --output build/validation/review-20261012/natural-eight-classes \
  --classes ranger mage rogue martial_artist summoner knight barbarian assassin \
  --arms general --workers 1 --require-endgame

.venv/bin/python reviews/2026-10-12/verify_endgame.py \
  --output build/validation/review-2026-10-12/endgame-final.json

git diff --check
```

需要完整歷史與 v0.1.0／v0.2.0 tags，讓 migration 回歸使用真實舊版資料。
凍結版本全測試期間不要編輯維護中的產品、測試、工具或現行文件。本報告及
專用附錄位於既有 identity policy 排除的 `reviews/`；補入測試結果不改寫
被驗證的產品，附錄另以 driver hash 綁定。

## 六、排除的疑點及驗收界線

相同數值裝備可能不停交換的疑點，已由 `compare_item()` 與既有案例排除：
近零差異被移除，完全相同比較回傳空集合。ORM 可能將損毀布林值默默轉為 True
的疑點，也在真實 migration CHECK constraints 及 preflight quick_check 檢查
後排除。沒有為尚未成立的推測重構或改動正確邏輯。

**本次確認的 15 項程式、外觀、文件及回饋缺陷沒有未修正項目。** 以下為本環境
無法建立的驗收證據，沒有被標為通過：

- macOS Apple Silicon 的實體鍵盤、焦點、CJK／IME、剪貼簿、多螢幕與音訊裝置。
- 確切 frozen app candidate 的原生包裝、啟動及發行接受檢查。
- 真人首次上手、長時間舒適度、音樂／音色品質、最終美術審美、主觀打擊感。
- 多策略、多種子與玩家樣本的平衡曲線、長時間重玩及內容消耗速度。

完整測試及樣本遊玩提供程式與機制證據，不會自動補足上述量測。
[工具與驗收指南](../../tools/README.md) 及 [原生檢查要求](../../CONTRIBUTING.md)
繼續作為相應設備與正式 candidate 的依據。
