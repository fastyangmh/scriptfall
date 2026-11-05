# Scriptfall 九職業技能圖鑑

這份索引使用繁體中文解說，技能名稱保留遊戲畫面顯示的英文。Python 策略以反引號中的 ID 指定技能。數值為無裝備、天賦、寶石連結修正時的基礎定義。實際施放請看角色工作區的當前消耗及冷卻。

**怎麼讀技能來源**：標示「起始」的技能在創角時已免費取得一級精通。至多前四顆起始寶石會裝入盤面並綁定快捷鍵。盜賊與武術家各有六顆免費起始寶石，多出的兩顆留在收藏。起始寶石仍須達到表列角色等級才能發動。「學習／掉落」表示達到等級後，可以花技能點學習，或從合資格的地城擊殺取得基礎技能石。所有職業都有 5×5 寶石盤，主動與被動都要裝入盤面才生效。基礎普攻另有未入盤時的普通攻擊規則。[寶石盤與精通說明](SKILL_SYSTEM.md)

## 九種新主動技能

RC3 有 65 種主動和 61 種被動，共 126 種職業技能。RC4 這批技能讓每個職業各多一種主動。九種都在角色等級 **10** 開放，透過學習或掉落取得。下表描述基礎一級的效果，距離以遊戲世界單位表示。

| 職業／技能 | 一級效果與出招時機 |
| --- | --- |
| 戰士 **Cinder Reach** | 近身 24 內命中，火焰再從上一個目標跳向 34 內的新目標，最多兩跳。每段為 0.95 倍攻擊，存活目標燃燒 2 秒，每秒造成 0.18 倍攻擊。適合從一群敵人的前排起手。 |
| 遊俠 **Shatterline Arrow** | 150 內射出冰箭，第一擊後可跳向 45 內另一個目標。基礎每擊為 0.95 倍攻擊，各目標若已受冰霜緩速，該擊傷害提高 55%。先控場再射擊，可以提高整條路線的收益。 |
| 法師 **Rime Halo** | 以自身為中心，命中距離 24 至 48 的圓環，造成 1.20 倍冰傷。倖存敵人減速 35%，持續 2 秒。敵人貼身時應先拉開距離，再施放。 |
| 盜賊 **Gall Bloom** | 在 90 內放置陷阱，0.5 秒後啟動，存續 7 秒。敵人進入 44 範圍會觸發一次 0.65 倍攻擊的爆發。倖存目標中毒 4 秒，每秒受到 0.32 倍攻擊的毒傷。 |
| 武術家 **Thunder Relay** | 在 24 內打出 0.80 倍雷擊，最多接續兩個新目標，每跳最遠 38。需要 Flow，命中時消耗整組 Flow，每點讓這次攻擊的傷害增加 35%。 |
| 召喚師 **Lantern Concord** | 由存活召喚物各自發出半徑 34 的雷電脈衝，基礎為 1 倍攻擊。只有玩家可見的敵人能命中，同一敵人落在重疊區也只受一次傷害。召喚物位置決定攻擊能碰到誰。 |
| 騎士 **Vesper Ring** | 在 82 以內指定圓心，命中距該點 16 至 32 的敵人，造成 1.65 倍物理攻擊。瞄準敵人腳邊時，須把敵人放在環帶上。 |
| 野蠻人 **Crater Fist** | 向指定方向擊出最遠 40 的正面扇形，基礎為 1.20 倍攻擊。距離 16 以內的敵人額外承受 45% 傷害，貼近敵人能換取較高爆發。 |
| 刺客 **Veil Needle** | 對 108 內的單體打出兩次 0.65 倍攻擊。目標在 22 以內時，每一擊傷害提高 40%。相同技能可用來遠距補刀或近身強攻。 |

設計參考了《Path of Exile》中環形攻擊與逐段連鎖的玩法。Scriptfall 的技能名稱、觸發條件、距離與傷害數值由本作定義。[Shock Nova](https://poedb.tw/us/Shock_Nova) · [Arc](https://poedb.tw/us/Arc)

## 兩個可實際排出的入門配置

以下座標從左上角 **(0, 0)** 起算，使用基本形狀、旋轉 0，四顆原有起始寶石都可以留在原位。

- **戰士・近戰連鎖**：先把 Haste 放在 **(0, 1)**，它會強化起始的 Slash。等級 10 取得 Cinder Reach 後，放在 **(1, 2)**，同一顆 Haste 也會碰到它。Cinder Reach 的基礎冷卻由 4 秒變成 3.2 秒。對密集怪群選第一個近身敵人出手，讓後兩跳接續命中。
- **法師・冰霜環帶**：先用 Spread 在 **(1, 1)** 同時支援 Fireball 與 Frost Nova。等級 10 取得 Rime Halo 後，把 Spread 移到 **(2, 2)**，再把 Rime Halo 放在 **(1, 1)**。現在 Spread 同時支援 Frost Nova 與 Rime Halo。環帶擴成約 **33.6 至 67.2**，貼身的敵人會落在內圈空白處。讓 Frost Nova 處理靠近的敵人，再拉開距離使用 Rime Halo。

## 六種支援寶石與 Prism

這七顆按支援效果與收藏計數，與下方職業技能總數分開。支援寶石須和符合標籤的技能共邊，斜角不連結。跨職業支援還須與 Prism 共邊。

| 遊戲名稱 | ID | 適用條件 | 效果 |
| --- | --- | --- | --- |
| Haste | `swift_link` | 主動 | 新施放的冷卻 ×0.80。 |
| Spread | `wide_link` | 範圍 | 半徑或扇形角度 ×1.40，直接命中傷害 ×0.85。圓環的內外緣都隨之移動。 |
| Concentrate | `focus_link` | 範圍 | 半徑或扇形角度 ×0.70，直接命中傷害 ×1.25。 |
| Fork | `fork_link` | 遊俠，符合條件的投射物 | 命中時可多打擊一個範圍內的新可見目標，直接命中傷害 ×0.70。 |
| Might | `vigor_link` | 野蠻人，近戰 | 直接命中傷害 ×1.20，資源消耗 ×1.15。 |
| Conserve | `thrift_link` | 法師，消耗資源的技能 | 資源消耗 ×0.75。 |
| Prism | `prism_link` | 特殊寶石 | 啟用鄰接的異職業支援。支援仍須碰到相容的技能。 |

<!-- generated skill catalog: start -->

全遊戲有 **135 種不同的職業技能**，其中 74 種主動、61 種被動。職業表會分別列出共用技能。共用項目為 Endurance（`endurance`，5 個職業），全遊戲總數只計一次。

| 職業 | 主動 | 被動 | 初始免費精通 |
| --- | ---: | ---: | ---: |
| [戰士 Warrior](#warrior) | 10 | 9 | 4 |
| [遊俠 Ranger](#ranger) | 10 | 9 | 4 |
| [法師 Mage](#mage) | 10 | 9 | 4 |
| [盜賊 Rogue](#rogue) | 10 | 11 | 6 |
| [武術家 Martial Artist](#martial-artist) | 10 | 11 | 6 |
| [召喚師 Summoner](#summoner) | 6 | 4 | 2 |
| [騎士 Knight](#knight) | 6 | 4 | 2 |
| [野蠻人 Barbarian](#barbarian) | 6 | 4 | 2 |
| [刺客 Assassin](#assassin) | 6 | 4 | 2 |

## Warrior

戰士使用 Rage 作為職業資源。

| 遊戲技能名稱 | Python ID | 類型／瞄準 | 需求等級 | 來源 | 資源／冷卻 |
| --- | --- | --- | ---: | --- | --- |
| Slash | `slash` | 主動・單體 | 1 | 起始・已入盤 | 0／0.6 秒 |
| Whirlwind | `whirlwind` | 主動・周身 | 1 | 起始・已入盤 | 20／3 秒 |
| Charge | `charge` | 主動・單體 | 6 | 起始・已入盤 | 15／5 秒 |
| War Cry | `war_cry` | 主動・自身 | 10 | 起始・已入盤 | 20／10 秒 |
| Cleave | `cleave` | 主動・方向 | 1 | 學習／掉落 | 0／1.2 秒 |
| Heavy Strike | `heavy_strike` | 主動・單體 | 1 | 學習／掉落 | 28／4 秒 |
| Bulwark | `bulwark` | 主動・自身 | 1 | 學習／掉落 | 16／8 秒 |
| Rally | `rally` | 主動・自身 | 1 | 學習／掉落 | 0／9 秒 |
| Pressing Advance | `pressing_advance` | 主動・單體 | 8 | 學習／掉落 | 18／5 秒 |
| Cinder Reach | `cinder_reach` | 主動・單體 | 10 | 學習／掉落 | 20／4 秒 |
| Battle Training | `battle_training` | 被動 | 1 | 學習／掉落 | — |
| Iron Skin | `iron_skin` | 被動 | 1 | 學習／掉落 | — |
| Rage Flow | `rage_flow` | 被動 | 1 | 學習／掉落 | — |
| Endurance | `endurance` | 被動 | 1 | 學習／掉落 | — |
| Retaliatory Guard | `retaliatory_guard` | 被動 | 1 | 學習／掉落 | — |
| Battle Reserves | `battle_reserves` | 被動 | 1 | 學習／掉落 | — |
| Sweeping Discipline | `sweeping_discipline` | 被動 | 1 | 學習／掉落 | — |
| Cry Discipline | `cry_discipline` | 被動 | 1 | 學習／掉落 | — |
| Tempered Rhythm | `tempered_rhythm` | 被動 | 1 | 學習／掉落 | — |

## Ranger

遊俠使用 Energy 作為職業資源。

| 遊戲技能名稱 | Python ID | 類型／瞄準 | 需求等級 | 來源 | 資源／冷卻 |
| --- | --- | --- | ---: | --- | --- |
| Basic Shot | `basic_shot` | 主動・單體 | 1 | 起始・已入盤 | 0／0.6 秒 |
| Multishot | `multishot` | 主動・方向 | 1 | 起始・已入盤 | 20／2 秒 |
| Dash | `dash` | 主動・指定位置 | 6 | 起始・已入盤 | 10／4 秒 |
| Rain of Arrows | `rain_of_arrows` | 主動・指定位置 | 10 | 起始・已入盤 | 25／6 秒 |
| Aimed Shot | `aimed_shot` | 主動・單體 | 1 | 學習／掉落 | 24／3.5 秒 |
| Piercing Shot | `piercing_shot` | 主動・方向 | 1 | 學習／掉落 | 18／3 秒 |
| Binding Arrow | `binding_arrow` | 主動・單體 | 1 | 學習／掉落 | 12／4 秒 |
| Reposition | `reposition` | 主動・指定位置 | 1 | 學習／掉落 | 8／6 秒 |
| Spacing Shot | `spacing_shot` | 主動・單體 | 8 | 學習／掉落 | 16／2.5 秒 |
| Shatterline Arrow | `shatterline_arrow` | 主動・單體 | 10 | 學習／掉落 | 17／3.8 秒 |
| Keen Eye | `keen_eye` | 被動 | 1 | 學習／掉落 | — |
| Volley Training | `volley_training` | 被動 | 1 | 學習／掉落 | — |
| Fleet Foot | `fleet_foot` | 被動 | 1 | 學習／掉落 | — |
| Endurance | `endurance` | 被動 | 1 | 學習／掉落 | — |
| Lone Marksman | `lone_marksman` | 被動 | 1 | 學習／掉落 | — |
| Efficient Volley | `efficient_volley` | 被動 | 1 | 學習／掉落 | — |
| Skirmisher | `skirmisher` | 被動 | 1 | 學習／掉落 | — |
| Binding Focus | `binding_focus` | 被動 | 1 | 學習／掉落 | — |
| Ranging Discipline | `ranging_discipline` | 被動 | 1 | 學習／掉落 | — |

## Mage

法師使用 Mana 作為職業資源。

| 遊戲技能名稱 | Python ID | 類型／瞄準 | 需求等級 | 來源 | 資源／冷卻 |
| --- | --- | --- | ---: | --- | --- |
| Fireball | `fireball` | 主動・單體 | 1 | 起始・已入盤 | 5／0.6 秒 |
| Frost Nova | `frost_nova` | 主動・周身 | 1 | 起始・已入盤 | 25／4 秒 |
| Teleport | `teleport` | 主動・指定位置 | 6 | 起始・已入盤 | 15／5 秒 |
| Chain Lightning | `chain_lightning` | 主動・單體 | 10 | 起始・已入盤 | 20／5 秒 |
| Flame Wave | `flame_wave` | 主動・方向 | 1 | 學習／掉落 | 22／4 秒 |
| Ice Lance | `ice_lance` | 主動・單體 | 1 | 學習／掉落 | 12／1.4 秒 |
| Lightning Orb | `lightning_orb` | 主動・單體 | 1 | 學習／掉落 | 18／2.5 秒 |
| Arcane Pulse | `arcane_pulse` | 主動・周身 | 1 | 學習／掉落 | 0／5 秒 |
| Thermal Exchange | `thermal_exchange` | 主動・單體 | 8 | 學習／掉落 | 20／4 秒 |
| Rime Halo | `rime_halo` | 主動・周身 | 10 | 學習／掉落 | 22／4.8 秒 |
| Burning Soul | `burning_soul` | 被動 | 1 | 學習／掉落 | — |
| Frozen Heart | `frozen_heart` | 被動 | 1 | 學習／掉落 | — |
| Arcane Flow | `arcane_flow` | 被動 | 1 | 學習／掉落 | — |
| Endurance | `endurance` | 被動 | 1 | 學習／掉落 | — |
| Elemental Exposure | `elemental_exposure` | 被動 | 1 | 學習／掉落 | — |
| Storm Discipline | `storm_discipline` | 被動 | 1 | 學習／掉落 | — |
| Mana Recovery | `mana_recovery` | 被動 | 1 | 學習／掉落 | — |
| Blink Guard | `blink_guard` | 被動 | 1 | 學習／掉落 | — |
| Spell Conservation | `spell_conservation` | 被動 | 1 | 學習／掉落 | — |

## Rogue

盜賊使用 Energy 作為職業資源。

| 遊戲技能名稱 | Python ID | 類型／瞄準 | 需求等級 | 來源 | 資源／冷卻 |
| --- | --- | --- | ---: | --- | --- |
| Quick Strike | `quick_strike` | 主動・單體 | 1 | 起始・已入盤 | 4／0.5 秒 |
| Fan of Knives | `fan_of_knives` | 主動・周身 | 1 | 起始・已入盤 | 20／3 秒 |
| Shadowstep | `shadowstep` | 主動・單體 | 6 | 起始・已入盤 | 10／5 秒 |
| Finisher | `finisher` | 主動・單體 | 1 | 起始・已入盤 | 18／1.8 秒 |
| Poison Blade | `poison_blade` | 主動・單體 | 1 | 起始・收藏 | 14／2 秒 |
| Poison Trap | `poison_trap` | 主動・指定位置 | 6 | 起始・收藏 | 24／5 秒 |
| Crippling Cut | `crippling_cut` | 主動・單體 | 1 | 學習／掉落 | 10／3 秒 |
| Venom Burst | `venom_burst` | 主動・周身 | 1 | 學習／掉落 | 26／4 秒 |
| Venom Throw | `venom_throw` | 主動・單體 | 8 | 學習／掉落 | 22／4.5 秒 |
| Gall Bloom | `gall_bloom` | 主動・指定位置 | 10 | 學習／掉落 | 28／7 秒 |
| Deadly Precision | `deadly_precision` | 被動 | 1 | 學習／掉落 | — |
| Venom Mastery | `venom_mastery` | 被動 | 1 | 學習／掉落 | — |
| Toxic Momentum | `toxic_momentum` | 被動 | 1 | 學習／掉落 | — |
| Energy Discipline | `energy_discipline` | 被動 | 1 | 學習／掉落 | — |
| Opportunist | `opportunist` | 被動 | 1 | 學習／掉落 | — |
| Prepared Traps | `prepared_traps` | 被動 | 1 | 學習／掉落 | — |
| Elusive Steps | `elusive_steps` | 被動 | 1 | 學習／掉落 | — |
| Endurance | `endurance` | 被動 | 1 | 學習／掉落 | — |
| Control Exploit | `control_exploit` | 被動 | 1 | 學習／掉落 | — |
| Finisher Discipline | `finisher_discipline` | 被動 | 1 | 學習／掉落 | — |
| Poison Extension | `poison_extension` | 被動 | 1 | 學習／掉落 | — |

## Martial Artist

武術家使用 Spirit 作為職業資源。

| 遊戲技能名稱 | Python ID | 類型／瞄準 | 需求等級 | 來源 | 資源／冷卻 |
| --- | --- | --- | ---: | --- | --- |
| Jab | `jab` | 主動・單體 | 1 | 起始・已入盤 | 0／0.45 秒 |
| Roundhouse Kick | `roundhouse` | 主動・周身 | 1 | 起始・已入盤 | 10／1.5 秒 |
| Dash Strike | `dash_strike` | 主動・單體 | 6 | 起始・已入盤 | 10／4 秒 |
| Counter | `counter` | 主動・自身 | 1 | 起始・已入盤 | 8／5 秒 |
| Flurry | `flurry` | 主動・單體 | 1 | 起始・收藏 | 18／2 秒 |
| Spirit Burst | `spirit_burst` | 主動・周身 | 1 | 起始・收藏 | 30／4 秒 |
| Palm Strike | `palm_strike` | 主動・單體 | 1 | 學習／掉落 | 0／2 秒 |
| Centering | `centering` | 主動・自身 | 1 | 學習／掉落 | 0／8 秒 |
| Turning Sweep | `turning_sweep` | 主動・方向 | 8 | 學習／掉落 | 16／4 秒 |
| Thunder Relay | `thunder_relay` | 主動・單體 | 10 | 學習／掉落 | 18／4.5 秒 |
| Swift Hands | `swift_hands` | 被動 | 1 | 學習／掉落 | — |
| Flowing Form | `flowing_form` | 被動 | 1 | 學習／掉落 | — |
| Spirit Discipline | `spirit_discipline` | 被動 | 1 | 學習／掉落 | — |
| Measured Sequence | `measured_sequence` | 被動 | 1 | 學習／掉落 | — |
| Iron Counter | `iron_counter` | 被動 | 1 | 學習／掉落 | — |
| Thousand Hands | `thousand_hands` | 被動 | 1 | 學習／掉落 | — |
| Fleet Stance | `fleet_stance` | 被動 | 1 | 學習／掉落 | — |
| Endurance | `endurance` | 被動 | 1 | 學習／掉落 | — |
| Patient Guard | `patient_guard` | 被動 | 1 | 學習／掉落 | — |
| Burst Discipline | `burst_discipline` | 被動 | 1 | 學習／掉落 | — |
| Counter Cadence | `counter_cadence` | 被動 | 1 | 學習／掉落 | — |

## Summoner

召喚師使用 Mana 作為職業資源。

| 遊戲技能名稱 | Python ID | 類型／瞄準 | 需求等級 | 來源 | 資源／冷卻 |
| --- | --- | --- | ---: | --- | --- |
| Spirit Bolt | `spirit_bolt` | 主動・單體 | 1 | 起始・已入盤 | 0／0.7 秒 |
| Summon Guard | `summon_guard` | 主動・自身 | 1 | 起始・已入盤 | 24／4 秒 |
| Summon Spirit | `summon_spirit` | 主動・自身 | 3 | 學習／掉落 | 30／5 秒 |
| Spirit Ward | `spirit_ward` | 主動・自身 | 5 | 學習／掉落 | 18／10 秒 |
| Directed Ward | `directed_ward` | 主動・自身 | 8 | 學習／掉落 | 20／9 秒 |
| Lantern Concord | `lantern_concord` | 主動・周身 | 10 | 學習／掉落 | 21／5 秒 |
| Mana Discipline | `mana_discipline` | 被動 | 1 | 學習／掉落 | — |
| Bound Vigor | `bound_vigor` | 被動 | 1 | 學習／掉落 | — |
| Spirit Training | `spirit_training` | 被動 | 1 | 學習／掉落 | — |
| Paired Binding | `paired_binding` | 被動 | 1 | 學習／掉落 | — |

## Knight

騎士使用 Resolve 作為職業資源。

| 遊戲技能名稱 | Python ID | 類型／瞄準 | 需求等級 | 來源 | 資源／冷卻 |
| --- | --- | --- | ---: | --- | --- |
| Knight Strike | `knight_strike` | 主動・單體 | 1 | 起始・已入盤 | 0／0.65 秒 |
| Shield Guard | `shield_guard` | 主動・方向 | 1 | 起始・已入盤 | 0／10 秒 |
| Judgment | `judgment` | 主動・單體 | 3 | 學習／掉落 | 24／4 秒 |
| Sanctuary | `sanctuary` | 主動・自身 | 5 | 學習／掉落 | 18／20 秒 |
| Resolve Wave | `resolve_wave` | 主動・方向 | 8 | 學習／掉落 | 20／5 秒 |
| Vesper Ring | `vesper_ring` | 主動・指定位置 | 10 | 學習／掉落 | 22／5 秒 |
| Tempered Blade | `tempered_blade` | 被動 | 1 | 學習／掉落 | — |
| Steadfast | `steadfast` | 被動 | 1 | 學習／掉落 | — |
| Resolve Discipline | `resolve_discipline` | 被動 | 1 | 學習／掉落 | — |
| Sanctuary Momentum | `sanctuary_momentum` | 被動 | 1 | 學習／掉落 | — |

## Barbarian

野蠻人使用 Fury 作為職業資源。

| 遊戲技能名稱 | Python ID | 類型／瞄準 | 需求等級 | 來源 | 資源／冷卻 |
| --- | --- | --- | ---: | --- | --- |
| Fury Strike | `fury_strike` | 主動・單體 | 1 | 起始・已入盤 | 0／0.65 秒 |
| Heavy Swing | `heavy_swing` | 主動・單體 | 1 | 起始・已入盤 | 20／2 秒 |
| Ground Slam | `ground_slam` | 主動・周身 | 3 | 學習／掉落 | 15／6 秒 |
| Berserk | `berserk` | 主動・自身 | 5 | 學習／掉落 | 30／14 秒 |
| Fury Surge | `fury_surge` | 主動・自身 | 8 | 學習／掉落 | 20／8 秒 |
| Crater Fist | `crater_fist` | 主動・方向 | 10 | 學習／掉落 | 21／3.5 秒 |
| Thick Hide | `thick_hide` | 被動 | 1 | 學習／掉落 | — |
| Measured Fury | `measured_fury` | 被動 | 1 | 學習／掉落 | — |
| Reckless Power | `reckless_power` | 被動 | 1 | 學習／掉落 | — |
| Calm Cycle | `calm_cycle` | 被動 | 1 | 學習／掉落 | — |

## Assassin

刺客使用 Energy 作為職業資源。

| 遊戲技能名稱 | Python ID | 類型／瞄準 | 需求等級 | 來源 | 資源／冷卻 |
| --- | --- | --- | ---: | --- | --- |
| Assassin Cut | `assassin_cut` | 主動・單體 | 1 | 起始・已入盤 | 0／0.65 秒 |
| Patient Mark | `patient_mark` | 主動・單體 | 1 | 起始・已入盤 | 8／5 秒 |
| Precision Strike | `precision_strike` | 主動・單體 | 3 | 學習／掉落 | 18／3 秒 |
| Measured Step | `measured_step` | 主動・指定位置 | 5 | 學習／掉落 | 10／6 秒 |
| Prepared Dart | `prepared_dart` | 主動・單體 | 8 | 學習／掉落 | 14／3 秒 |
| Veil Needle | `veil_needle` | 主動・單體 | 10 | 學習／掉落 | 16／3.2 秒 |
| Patient Focus | `patient_focus` | 被動 | 1 | 學習／掉落 | — |
| Energy Reserve | `energy_reserve` | 被動 | 1 | 學習／掉落 | — |
| Light Footwork | `light_footwork` | 被動 | 1 | 學習／掉落 | — |
| Mobile Preparation | `mobile_preparation` | 被動 | 1 | 學習／掉落 | — |

<!-- generated skill catalog: end -->
