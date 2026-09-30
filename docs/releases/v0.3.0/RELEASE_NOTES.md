# Scriptfall 0.3.0-rc1 release notes

This is the first technical release candidate for v0.3. The scripting API remains **1.0** and the save schema remains **9**. Existing schema 5–8 saves are supported by the current migration path.

## What changed since v0.2.0

- **Town:** reusable NPC services, a functional Blacksmith and General Merchant, and a permanent Training Dummy with DPS measurement and no progression rewards.
- **Economy:** persistent Gold, deterministic Gold/Scrap/Dust drops, equipment buying and selling, and Health Potions.
- **Equipment:** guaranteed enhancement through +5, five class Equipment Sets, and cumulative bonuses at two, three and four equipped pieces.
- **Controls and navigation:** named input actions, revised default controls, dynamic interaction hints, consistent Escape/back behavior, and clearer town service panels.

The controls reference, scripting guide, and API reference describe the current interfaces.

## Validation and known issue

Dedicated human playtesting of the complete v0.3 feature set was deferred. RC1 validation is based on automated, deterministic, headless, native Cocoa and frozen-package testing.

The scripting runtime uses an intentional 0.1-second wall-clock execution deadline. Severe host CPU contention can count scheduling delay against a script. Phase 5's isolated repeat passed 20/20, and its complete suite passed; no normal gameplay failure has been demonstrated. This remains a Medium risk. The RC1 technical report records current results.

The macOS app is ad-hoc signed and is not Apple notarized.
