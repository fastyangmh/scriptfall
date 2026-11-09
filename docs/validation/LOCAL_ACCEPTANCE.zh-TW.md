# RC4 本機驗證與實機驗收

這份流程把可自動驗證的程式行為、Mac 原生建置及真人體驗分開記錄。每次結果都需對應實際來源與候選程式；目前版本請查 [版本準備狀態](../V1_READINESS.md)。以下是可重跑的步驟，不是已通過的驗收紀錄。

## 一次完成本機來源檢查

從 repository 根目錄執行。Linux 與 macOS 均可使用 Python 3.12 的鎖定環境：

```sh
uv sync --locked --extra dev --extra build --python 3.12
.venv/bin/python -m tools.local_acceptance
```

工具會建立新的 `build/validation/local-<時間>-<識別碼>/`，依序執行：

1. Ruff、文件檢查、操作說明與範例同步檢查。
2. 完整單程序測試；檢查每個收集到的案例恰好執行一次，且沒有失敗、錯誤或跳過。
3. 所有維護中的 Python 範例實際執行。
4. 技能／輔助組合與新技能實際施放的 [平衡量測](GEM_BALANCE.zh-TW.md)，結果保留在 `gem-balance.json`。
5. macOS 打包輸入檢查：素材、文件、範例與已安裝版本資料。

`summary.json` 保留環境、來源前後指紋、每步命令、退出碼及日誌位置。失敗後停止，尚未執行的步驟會標示 `not-run`；既有結果目錄不可覆寫。驗證途中修改來源會使整次驗證失敗。修正後另開一次執行，保留原本失敗紀錄。不要在完整驗證期間同時改程式或跑其他 CPU 壓測。

這個入口使用 SDL dummy 驅動，確認的是來源與打包輸入，沒有建出或驗收 macOS App。成功紀錄仍將 Mac 候選程式、原生依賴重建、實體操作及首小時試玩標記為待驗收。要先檢視命令而不執行，可使用：

```sh
.venv/bin/python -m tools.local_acceptance --list
```

更詳細的自動遊玩、密集戰鬥、存檔與效能工具見 [工具索引](../../tools/README.md)。各情境的初始化角色、自然養成角色與真人試玩，應各自記錄。

需要重測密集戰鬥／存檔或比較修改前後的效能時，使用新的結果目錄與獨立、乾淨的基準 checkout。這些情境有初始化角色，不能證明自然養成或實際螢幕幀率：

```sh
mkdir -p build/validation
performance_dir=$(mktemp -d "$PWD/build/validation/performance-XXXXXXXX")
.venv/bin/python -m tools.density_soak --iterations 20 --services --output "$performance_dir/density.json"
.venv/bin/python -m tools.session_save_profile --cycles 40 --samples 20 --output "$performance_dir/session-save"
```

CPU 回歸比較使用 `tools.compare_runtime_work` 的 `--baseline` 指向實際基準 checkout，並固定 `--cycles 4 --ticks 6000 --threshold 10` 及新的 `--output` 目錄。比較必須在相同主機、相同環境串行執行，保留失敗樣本及完整狀態／RNG 對照；來源或測試負載不同時不能直接比較數字。

## 自動遊玩與保留自然養成角色

下面會由新角色執行九職業的寶石構築及職業機制策略，保留逐職業結果及實際存檔。旅程驗證要求完成 Trials 1–15、結局與存讀檔；寶石策略另外要求實際施放該職業的新增技能。達到 tick 上限而未完成仍算失敗，不能把部分遊玩記作完成：

```sh
mkdir -p build/validation
autoplay_parent=$(mktemp -d "$PWD/build/validation/autoplay-XXXXXXXX")
autoplay_dir="$autoplay_parent/seed27101"
.venv/bin/python -m tools.natural_progression --output "$autoplay_dir" --arms gems mechanic --workers 1 --max-ticks 180000 --journey --require-endgame --seed 27101 --retain-saves
```

每份 `saves/<職業>-<策略>/` 包含 `scriptfall.db`、可獨立使用的維護版 `player.py` 與 `origin.json`。存檔來自實際獲取的經驗、裝備及獎勵；`origin.json` 記錄其角色、等級、seed、雜湊與存讀檔結果。保留原件，只用副本做人工技能試玩，例如 Mage 的寶石策略角色：

```sh
playtest_dir=$(mktemp -d "$PWD/build/validation/playtest-XXXXXXXX")
cp -R "$autoplay_dir/saves/mage-gems/." "$playtest_dir"
.venv/bin/python -m scriptfall --database "$playtest_dir/scriptfall.db" --user-data "$playtest_dir" --script "$playtest_dir/player.py" --no-auto --play
```

這個命令啟動來源版。要驗收已建好的 Mac 候選程式，改用後文的 `"$candidate_executable"` 取代 `.venv/bin/python -m scriptfall`，其餘參數保持相同。失敗或中斷的自動遊玩也可能留下部分進度存檔；先讀該次回報與 `origin.json`，不要把它當完成旅程的角色。自動遊玩的成功不代表真人首小時體驗已驗收。

## 在 Apple Silicon Mac 建立並檢查候選程式

使用可操作桌面的 Mac 帳號。原生建置的既有授權／來源資訊對應 **CPython 3.13.2、arm64**；請使用這個環境。下列原生工具會操作視窗與剪貼簿，因此在可觀察桌面的測試時段執行。

```sh
set -e
uv sync --locked --extra dev --extra build --python 3.13.2
.venv/bin/python -c 'import platform; assert platform.system() == "Darwin" and platform.machine() == "arm64"'
.venv/bin/python -m tools.local_acceptance
mkdir -p build/validation
acceptance_dir=$(mktemp -d "$PWD/build/validation/mac-XXXXXXXX")
.venv/bin/python tools/build_release.py --platform macos --output-dir "$acceptance_dir/candidate"
candidate_bundle="$acceptance_dir/candidate/Scriptfall.app"
candidate_executable="$candidate_bundle/Contents/MacOS/Scriptfall"
.venv/bin/python -m tools.packaged_smoke --executable "$candidate_executable" --output "$acceptance_dir/packaged-smoke.json"
.venv/bin/python -m tools.controls_acceptance --executable "$candidate_executable" --output "$acceptance_dir/controls"
.venv/bin/python -m tools.programming_acceptance --executable "$candidate_executable" --output-dir "$acceptance_dir/programming"
.venv/bin/python -m tools.native_clipboard_clean_install --bundle "$candidate_bundle" --output "$acceptance_dir/clipboard.json"
.venv/bin/python -m tools.native_density_performance --executable "$candidate_executable" --output "$acceptance_dir/density.json"
.venv/bin/python -m tools.review_notice_artifact --bundle "$candidate_bundle" --output "$acceptance_dir/notices.json"
.venv/bin/python -m tools.native_build_smoke --data "$acceptance_dir/source-gem-data" --output "$acceptance_dir/source-gem-board.json"
```

最後一項 `native_build_smoke` 驗證的是**來源版** Cocoa 技能盤，包括放置、連結、第五個技能、精通與存讀檔。前面的 `--executable`／`--bundle` 工具驗證指定的凍結候選程式。兩種結果分開保留；真人技能盤驗收須直接使用這個候選程式。

確認實際 `.app` 的簽章、壓縮後可執行權限與解壓縮後的行為：

```sh
set -e
/usr/bin/ditto -c -k --sequesterRsrc --keepParent "$candidate_bundle" "$acceptance_dir/Scriptfall-install.zip"
mkdir "$acceptance_dir/extracted"
/usr/bin/ditto -x -k "$acceptance_dir/Scriptfall-install.zip" "$acceptance_dir/extracted"
codesign --verify --deep --strict "$acceptance_dir/extracted/Scriptfall.app"
cp "$acceptance_dir/candidate/build-metadata.json" "$acceptance_dir/extracted/build-metadata.json"
.venv/bin/python -m tools.packaged_smoke --executable "$acceptance_dir/extracted/Scriptfall.app/Contents/MacOS/Scriptfall" --output "$acceptance_dir/extracted-smoke.json"
shasum -a 256 "$acceptance_dir/Scriptfall-install.zip"
```

這些步驟仍未完成依賴來源重建及最終發行核准。完整原生依賴重建、來源對應審查和候選程式綁定，依 [原生來源審查](../NATIVE_SOURCE_REVIEW.md) 與 [替換／重建說明](../../RELINKING.md) 執行；工作流定義位於 `.github/workflows/reconstruct.yml`。重建失敗或來源對應未審查時，保留待驗收狀態。

## 真人共同驗收：先測一個角色

先用 Mage 完成共同介面與操作項目，再分工試玩其餘職業。使用獨立資料目錄，避免更動日常角色；候選程式及變數接續上一節：

```sh
"$candidate_executable" --new --class mage --seed 901 --no-auto --user-data "$acceptance_dir/human-mage"
```

退出後續玩時移除 `--new`，讓遊戲讀取已存偏好，並從標題選擇 Continue：

```sh
"$candidate_executable" --user-data "$acceptance_dir/human-mage"
```

| 項目 | 操作 | 通過條件 |
| --- | --- | --- |
| 放置與旋轉 | 在城鎮按 B，切換收藏／技能盤焦點、旋轉、移動及取消操作；用鍵盤與滑鼠各做一次 | 預覽與實際佔格一致；重疊／越界被拒絕且不吃掉寶石；取消可回到原配置 |
| 相鄰輔助 | 使用 [Mage 的兩種合法配置](../gameplay/SKILL_SYSTEM.md#arrange-a-build)，分別實際施放 Fireball、Frost Nova | 連結只在共邊且標籤相符時成立；施放範圍與詳細資料一致；切換配置後效果同步 |
| 快捷鍵與自動施放 | 綁定、換位、解除一個快捷鍵；把已放置技能留在盤上但不綁鍵；切換 Auto | 鍵位提示正確；無快捷鍵的已放置主動仍可自動施放；關閉 Auto 後停止自動選招 |
| 實體按鍵 | 移動、攻擊、技能、閃避；長按、同時按兩方向；按住移動後切到其他視窗再放開 | 動作與提示一致；回到遊戲不持續移動或卡住按鍵；編輯器／管理面板不誤觸戰鬥 |
| 改鍵與保存 | 在 Settings 更換可改綁的攻擊、技能及面板鍵；關閉遊戲後重開 | 新鍵生效、舊鍵不觸發原動作、提示更新；重啟後設定保留。方向移動鍵目前固定，另按實體按鍵項目驗收 |
| 技能盤配置鍵 | 將戰鬥技能快捷鍵改為其他鍵，再開啟技能盤配置四個位置 | 技能盤顯示的配置鍵 1–4 可操作；戰鬥中的施放鍵及提示使用新設定，兩種情境不混淆 |
| 角色保存 | 調整盤面、旋轉、快捷鍵與 Auto，退出並 Continue | 寶石數量、形狀、精通、灰燼、盤面及偏好保留；再次戰鬥正常 |
| 舊角色升級 | 使用一份實際舊存檔的副本，記錄原版本及檔案雜湊後開啟 | 角色、裝備、腳本、精通及快捷鍵空位保留；舊角色預設關閉寶石 Auto；原檔不被測試流程覆寫 |
| 音效 | 在一般及密集戰鬥中調整音量／靜音，再重啟 | 攻擊、命中、選單聲音正常，無明顯爆音；音量與靜音設定保留 |
| 畫面縮放 | 分別用 `--scale 1`、`--scale 2`、`--scale 3` 及全螢幕；查看技能詳細資料與長文字 | 重要提示不被遮住；捲動可讀完整內容；滑鼠位置與實際按鈕／格子一致 |

普通新角色不保證一小時內取得三顆相同寶石與 1,000 灰燼。形狀重鑄／舊存檔升級可分開使用標示來源的驗收角色；尚未取得條件時標記待測，不用修改日常存檔湊齊資源。

## 九職業首小時與新增技能分工

每個職業從新角色開始，記錄首次死亡、第一趟回城、首次升級／學技能、下一步目標是否清楚，以及操作或構築的疑惑。六十分鐘到時保留實際等級與進度，不把到達指定等級當成所有職業必須達成的速度門檻。新技能均有 level 10 門檻；未達等級時，另記技能驗收待測。

| 職業參數 | 新技能 | 重點觀察 |
| --- | --- | --- |
| `warrior` | Cinder Reach | 近戰起手、火焰連鎖與燃燒可辨識 |
| `ranger` | Shatterline Arrow | 先緩速再射擊的順序及連鎖目標可理解 |
| `mage` | Rime Halo | 玩家中心環形傷害，內圈空洞與實際命中一致 |
| `rogue` | Gall Bloom | 放置位置、啟動延遲與毒傷有可理解的回饋 |
| `martial_artist` | Thunder Relay | Flow 生成／消耗及近戰閃電連鎖能配合操作 |
| `summoner` | Lantern Concord | 存活召喚物的脈衝位置清楚；重疊範圍不重複命中同一目標 |
| `knight` | Vesper Ring | 指定位置環形的內外邊界，以及手動／自動瞄準的可用性 |
| `barbarian` | Crater Fist | 前方錐形與近距離增傷鼓勵可辨識的站位 |
| `assassin` | Veil Needle | 雙次命中、近距離收益及實際施放範圍清楚 |

使用上一節的啟動命令，替換 `--class` 與資料目錄即可分工。準備好的高等級驗收角色只能縮短技能操作檢查，不能替代新角色首小時體驗。完整技能名稱、門檻與取得方式見 [技能圖鑑](../gameplay/SKILL_CATALOG.zh-TW.md)。

每份回報至少包含：來源提交／指紋、App 雜湊或 build metadata、macOS／硬體、職業、seed、螢幕縮放、鍵盤配置、實際步驟、預期／實際結果，以及 `通過／失敗／待測`。失敗附可重現存檔副本與日誌；只對已完成的項目打勾。中文輸入法與多螢幕依本次範圍決定排除。
