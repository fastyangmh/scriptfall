"""Generate/check the authoritative keyboard reference from the active defaults."""
import argparse
from pathlib import Path
from scriptfall.ui.bindings import KEYMAP, CONTEXT_BINDINGS


def markdown():
    lines = ['# Scriptfall controls', '',
        'The in-game title and pause menus include **Controls**. Keyboard shortcuts',
        'belong to the focused window. Gameplay uses held movement and one action per',
        'press; editing and menu arrow navigation may repeat.', '',
        'This reference is generated from `ui/bindings.py` with `python -m tools.controls_docs`.',
        'Defaults are fixed for v0.4. Internal action bindings are validated and reusable;',
        'a player remapping page and global preference persistence are future work.', '']
    groups = {
        'Movement': ('move_up', 'move_left', 'move_down', 'move_right'),
        'Combat': ('basic_attack', 'evade', *(f'skill_slot_{i}' for i in range(1, 5)), 'use_health_potion', 'focus_minions', 'regroup_minions'),
        'Town and world': ('interact', 'pickup', 'previous_tier', 'next_tier', 'theme', 'trials'),
        'UI': ('inventory', 'build_panel', 'settings', 'back', 'loot_labels', 'toggle_log', 'restart'),
        'Programming': ('programming_window', 'run_script', 'pause_script', 'stop_script', 'pause_simulation',
                        'step_simulation', 'api_reference', 'template', 'events', 'console'),
    }
    for group, actions in groups.items():
        lines += ['## '+group, '', '| Action | Binding |', '| --- | --- |']
        for action in actions:
            labels = ' / '.join(__import__('pygame').key.name(key).upper().replace('ESCAPE', 'Esc').replace('RETURN', 'Enter') for key in KEYMAP.keys(action))
            lines.append(f'| {action.replace("_", " ").title()} | {labels} |')
        lines += ['']
    lines += ['Active skills use their slot key. Passive and empty slots never cast.',
        'G focuses Summoner minions on the enemy under the pointer; H regroups without attacking.',
        'Orders never teleport, heal or reset cooldowns; editor focus consumes typing.',
        'C Evades toward the world pointer: up to 40 units, two charges, fixed sequential 4s recharge.',
        'The 0.20s window avoids direct enemy hits, not DoT, hazards or HP costs. No auto direction.',
        'Fully blocked/zero directions consume nothing. UI and editor focus consume the key.',
        'Shift + a slot aims at the pointer where the skill supports it.',
        'Q submits the authoritative Health Potion command: 30% HP, 30-second cooldown,',
        'maximum stack five. It does not edit HP in the UI.', '',
        'E uses the nearest object, including every NPC, the portal, doors and chests.',
        'Approach until the contextual prompt appears. Its label comes from the current',
        'binding. F collects nearby equipment, Gold and materials. Left click moves,',
        'attacks a target, collects nearby loot or approaches/interacts with an NPC.', '',
        'The town Training Dummy is immortal and grants no XP, loot or Gold. Attack it',
        'to measure DPS; E nearby resets the existing metrics. Results remain on the town HUD.', '',
        'I and B switch directly between Inventory and Build, closing any town service.',
        'The same key toggles its panel. Esc cancels a pending service preview first,',
        'then closes the panel; from gameplay it opens Pause, where Esc resumes.',
        'Esc in Programming hides that window without pausing simulation.', '',
        'Cmd/Ctrl+S saves the character with game focus, or the script with editor focus.',
        'Cmd/Ctrl+Shift+S explicitly overwrites an external script edit conflict.',
        'F5 runs the saved file; F6 consistently pauses/resumes Python, and B opens Build.',
        'Opening Programming clears held movement; returning requires a fresh game press.',
        'Editor typing never moves/casts/consumes/interacts. Game typing never edits code.',
        'On macOS, system function-key settings may require Fn for F4.', '',
        '## Panel shortcuts', '',
        'Every panel displays its local actions. Merchant Left/Right explicitly selects',
        'BUY/SELL; Enter previews the selected price, then a second press confirms.',
        'Esc cancels the preview before closing. Gold and mode are always visible.',
        'Blacksmith V/H selects Forge/Enhance. Salvage, Reroll and Powers have distinct',
        'tabs with selected item, cost, effect and confirmation. Equipment Set details',
        'show names, worn contribution, piece counts and ACTIVE/LOCKED thresholds.', '']
    lines += ['Character Stash uses ordinary town interaction. Tab switches carried/stored lists,',
        'Up/Down or pointer selects one stable item ID, and Enter/the button transfers it.',
        'O cycles slot/name/rarity/level sort; M changes direction; P/H filter rarity/slot.',
        '/ focuses text search; X clears filters. Search consumes gameplay and global keys;',
        'Enter/Esc ends search, and Esc then closes. Scroll does not change item identity.', '']
    lines += ['Inventory, stash and carried services: L protects; Shift+L unprotects from sale/salvage.',
        'Inventory U retains unequip. Merchant Sell / Blacksmith Salvage: Space or row click',
        'selects explicit IDs; Enter previews then confirms; Esc cancels. Up/Down or wheel',
        'pages the exact preview. Sort/scroll preserve selections; filters clear hidden IDs.',
        'Left returns to Merchant Buy; Tab/R opens reroll and Shift+H opens Enhance from',
        'bulk Salvage (H filters slots). / search consumes typing before window shortcuts.', '']
    lines += ['Build Tab cycles Skills → Attributes → Presets → Paragon. Presets use N to name/save,',
        'F2 rename, Enter preview/confirm, O overwrite confirmation and Delete deletion',
        'confirmation. Esc cancels name entry or a pending operation before closing.',
        'Up/Down scrolls full pending differences. All mutations require living town.',
        'Paragon unlocks at normal level 40: Up/Down inspect nodes, Enter previews then',
        'confirms one point, R previews free reset, and Esc cancels. Presets preserve',
        'current Paragon progression and allocations.', '']
    for context in ('inventory', 'organization', 'stash', 'build', 'merchant', 'blacksmith', 'forge', 'enhance', 'settings', 'menu'):
        lines += ['### '+context.title(), '', '| Action | Binding |', '| --- | --- |']
        for action in CONTEXT_BINDINGS[context]:
            labels = ' / '.join(__import__('pygame').key.name(key).upper().replace('RETURN', 'Enter') for key in KEYMAP.keys(action, context))
            lines.append(f'| {action.replace("_", " ").title()} | {labels} |')
        lines += ['']
    lines += ['## Editor conventions', '',
        'Cmd/Ctrl+A/C/X/V selects all/copies/cuts/pastes. Cmd/Ctrl+Z undoes;',
        'Cmd/Ctrl+Shift+Z or Ctrl+Y redoes. Arrows, Home/End and Page Up/Down navigate;',
        'Shift extends selection. Enter inserts an indented newline, Tab indents,',
        'Backspace/Delete removes text, click places the cursor and wheel scrolls.',
        'API uses Tab/Left/Right for categories and Up/Down/Page Up/Page Down to scroll.',
        'Console uses Page Up/Page Down to scroll. Native clipboard behavior is preserved.', '',
        'Developer-only launch flags and acceptance controllers are documented separately;',
        'there are no cheat/spawn keys or keyboard simulation APIs. Controller support',
        'and a player remapping page are not available in v0.4.', '']
    lines += ['## Ground loot settings', '',
        'The existing settings panel scrolls with Up/Down; Left/Right toggles the selected rule.',
        'Show ground rules default to all categories: Common, Magic, Rare, Legendary, Set,',
        'Gold and materials. Set membership takes precedence over rarity. Hide affects',
        'markers, labels and click/F selection only; explicit script pickup by ID remains valid.',
        'Auto-Loot defaults off, with an independent Gold/materials-only policy. Enabled',
        'Auto-Loot uses current sight and the normal 24-unit radius, never equip/sell/salvage.',
        'The HUD displays enabled/full-inventory status. Full equipment stays on the ground.',
        'Rules use existing global settings shared by characters in the same database.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--check', action='store_true')
    args = parser.parse_args(); text = markdown()
    for path in (Path('docs/controls/CONTROLS.md'), Path('src/scriptfall/resources/CONTROLS.md')):
        if args.check:
            assert path.read_text() == text, f'{path}: regenerate controls docs'
        else:
            path.write_text(text)


if __name__ == '__main__': main()
