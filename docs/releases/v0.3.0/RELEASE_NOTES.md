# Scriptfall 0.3.0 release notes

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

The scripting API remains **1.0** and the save schema remains **9**. Existing schema 5–8 saves are supported by the current migration path.

## Town & Services

Reusable NPC services include a functional Blacksmith and General Merchant. The permanent Training Dummy measures DPS without progression rewards.

## Economy

Gold persists across sessions. Dungeon rewards include deterministic Gold, Scrap and Dust. The Merchant buys and sells equipment and sells Health Potions.

## Equipment Progression

Enhancement succeeds through +5. Five class Equipment Sets provide cumulative bonuses at two, three and four equipped pieces.

## Controls & UX

Named input actions, revised default controls, dynamic interaction hints, consistent Escape/back behavior and clearer town service panels support the new services.

The controls reference, scripting guide, and API reference describe the current interfaces.

## Validation and known issue

Dedicated human playtesting of the complete v0.3 feature set was deferred. Release validation is based on automated, deterministic, headless, native Cocoa and frozen-package testing.

The scripting runtime uses an intentional 0.1-second wall-clock execution deadline. Severe host CPU contention can count scheduling delay against a script. RC1's isolated repeat passed 20/20, and its complete suite passed; no normal gameplay failure has been demonstrated. This remains a Medium risk. The stable release report records the baseline and final cleanup validation.

The macOS app is ad-hoc signed and is not Apple notarized.
