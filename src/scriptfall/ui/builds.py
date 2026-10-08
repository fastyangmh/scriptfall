"""Factual skill inspection; input submits the same commands as Python."""
from dataclasses import dataclass, field
from textwrap import wrap
from scriptfall.ui.bindings import KEYMAP
import pygame
from scriptfall.game.commands import LearnSkill, UpgradeSkill, EquipSkill, UnequipSkill, RespecSkills
from scriptfall.ui.items import modifier_label


def skill_row_label(skill, selected, font, width=220):
    """Keep rank/type visible without painting into the details column."""
    prefix = '> ' if selected else '  '
    suffix = f' R{skill.rank} {skill.category}'
    name = skill.name
    if font.size(prefix + name + suffix)[0] > width:
        while name and font.size(prefix + name + '...' + suffix)[0] > width:
            name = name[:-1]
        name += '...'
    return prefix + name + suffix


def skill_detail_lines(skill, font, width=232):
    """Wrap complete current and next-rank facts to the actual detail width."""
    cost = (f'+{skill.next_rank_cost}pt @Lv{skill.next_rank_level}' if skill.next_rank else 'max rank') if skill.learned else f'learn {skill.next_rank_cost}pt'
    messages = [f'Lv {skill.unlock_level} / max {skill.definition.max_rank} / {cost}',
                *BuildPanel.facts(skill.effective_definition or skill.definition),
                'Tags: ' + ', '.join(skill.tags)]
    if skill.category == 'active':
        effective = skill.effective_definition
        messages += [f'Now cost {effective.resource_cost:g} / CD {skill.effective_cooldown:.2f}s' if effective else skill.preview_reason,
                     f'Active {skill.active_remaining:.2f}s / recovery {skill.recovery_remaining:.2f}s' if skill.id == 'berserk' else f'Remaining {skill.remaining_cooldown:.2f}s / target effects extra']
    elif skill.next_effective_stats:
        messages += ['Next stats: ' + ', '.join(f'{m.stat} {getattr(skill.next_effective_stats, m.stat):g}' for m in skill.next_rank.passive_modifiers),
                     'Capped: ' + ', '.join(skill.capped_stat_fields) if skill.capped_stat_fields else 'Current equipped build']
    messages.append(skill.upgrade_reason or 'Next rank base:')
    if skill.next_rank:
        messages.extend(BuildPanel.facts(skill.next_rank))
    if skill.next_effective_definition:
        messages.append(f'Next effective cost {skill.next_effective_definition.resource_cost:g} / CD {skill.next_effective_cooldown:.2f}s')
    lines = []
    for message in messages:
        line = ''
        for word in message.split():
            candidate = line + (' ' if line else '') + word
            if line and font.size(candidate)[0] > width:
                lines.append(line)
                line = ''
            if font.size(word)[0] <= width:
                line += (' ' if line else '') + word
                continue
            for character in word:
                if line and font.size(line + character)[0] > width:
                    lines.append(line)
                    line = ''
                line += character
        lines.append(line)
    return lines


@dataclass
class BuildPanel:
    open: bool = False
    selected: int = 0
    slot: int = 0
    scroll: int = 0
    detail_scroll: int = 0
    _detail_skill_id: str | None = field(default=None, init=False, repr=False)

    talents_tab: bool = False
    talent_selected: int = 0
    pending_talent: str | None = None
    talent_message: str = ''
    talent_scroll: int = 0

    paragon_tab: bool = False
    paragon_selected: int = 0
    pending_paragon: str | None = None
    paragon_message: str = ""

    attributes_tab: bool = False
    attribute_selected: int = 0
    pending_attribute: str | None = None
    attribute_message: str = ""

    presets_tab: bool = False
    preset_selected: int = 0
    pending_preset: tuple[str, str] | None = None
    name_action: tuple[str, str] | None = None
    name_text: str = ''
    preset_message: str = ''
    capture_equipment: bool = False
    preset_apply_mode: str = 'full'
    preset_detail_scroll: int = 0
    _unicode_name_font: object = field(default=None, init=False, repr=False)

    @property
    def naming(self):
        return self.open and self.presets_tab and self.name_action is not None

    def cancel_pending(self):
        self.pending_attribute = self.pending_preset = self.name_action = self.pending_paragon = self.pending_talent = None

    def handle(self, event, state, submit, transform=None):
        if self.naming:
            return self.handle_presets(event, state, submit)
        if KEYMAP.matches(event, 'build_panel'):
            self.cancel_pending()
            self.open = not self.open
            return True
        if not self.open:
            return False
        if event.type == pygame.KEYDOWN and event.key == KEYMAP.key("attributes", "build"):
            if self.talents_tab:
                self.talents_tab = False
            elif self.paragon_tab:
                self.paragon_tab, self.talents_tab = False, True
            elif self.presets_tab:
                self.presets_tab = False
                self.paragon_tab = True
            elif self.attributes_tab:
                self.attributes_tab, self.presets_tab = False, True
            else:
                self.attributes_tab = True
            self.cancel_pending()
            return True
        if self.talents_tab:
            return self.handle_talents(event, state, submit, transform)
        if self.paragon_tab:
            return self.handle_paragon(event, state, submit)
        if self.presets_tab:
            return self.handle_presets(event, state, submit)
        if self.attributes_tab:
            return self.handle_attributes(event, state, submit)
        if event.type == pygame.KEYDOWN:
            key = event.key
            if key == KEYMAP.key('back'):
                self.open = False
            elif key in (KEYMAP.key('previous', 'build'), KEYMAP.key('next', 'build')):
                self.selected = (self.selected + (-1 if key == KEYMAP.key('previous', 'build') else 1)) % len(state.skill_catalog)
            elif key in (KEYMAP.key('previous_slot', 'build'), KEYMAP.key('next_slot', 'build')):
                self.slot = (self.slot + (-1 if key == KEYMAP.key('previous_slot', 'build') else 1)) % 4
            elif key in (KEYMAP.key('select_slot_1', 'build'), KEYMAP.key('select_slot_2', 'build'), KEYMAP.key('select_slot_3', 'build'), KEYMAP.key('select_slot_4', 'build')):
                self.slot = key - KEYMAP.key('select_slot_1', 'build')
            elif key == KEYMAP.key('learn_upgrade', 'build'):
                skill = state.skill_catalog[self.selected]
                submit(UpgradeSkill(skill.id) if skill.learned else LearnSkill(skill.id))
            elif key == KEYMAP.key('equip', 'build'):
                submit(EquipSkill(state.skill_catalog[self.selected].id, self.slot))
            elif key == KEYMAP.key('unequip', 'build'):
                submit(UnequipSkill(self.slot))
            elif key == KEYMAP.key('respec', 'build'):
                submit(RespecSkills())
            elif key in (KEYMAP.key('detail_up', 'build'), KEYMAP.key('detail_down', 'build')):
                self.detail_scroll = max(0, self.detail_scroll + (-5 if key == KEYMAP.key('detail_up', 'build') else 5))
        elif event.type == pygame.MOUSEWHEEL:
            position = getattr(event, 'pos', None)
            if position is None and pygame.display.get_init():
                position = pygame.mouse.get_pos()
            position = transform.point(position) if transform and position is not None else position
            if position is not None and 238 <= position[0] < 470 and 40 <= position[1] < 220:
                self.detail_scroll = max(0, self.detail_scroll - event.y)
            else:
                self.selected = max(0, min(len(state.skill_catalog) - 1, self.selected - event.y))
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = transform.point(event.pos) if transform else event.pos
            if pos is not None:
                x, y = pos
                if 40 <= y < 124 and 10 <= x < 230:
                    index = self.scroll + int((y - 40) // 12)
                    if index < len(state.skill_catalog):
                        self.selected = index
                elif 174 <= y < 222 and 10 <= x < 230:
                    self.slot = int((y - 174) // 12)
        return True

    @staticmethod
    def facts(skill):
        from scriptfall.game.skills import F19_SKILLS
        if skill.id in {pair[0] for pair in F19_SKILLS.values()}:
            summaries = {
                'pressing_advance': ('Approach + two hits; clear floor.', 'Bulwark/War Cry -> cost relief.'),
                'spacing_shot': ('At >=75 units: +50% damage.', 'Reposition -> cost relief.'),
                'thermal_exchange': ('Existing burn: +80% damage.', 'Flame Wave -> cold; Mana refund.'),
                'venom_throw': ('Spend all Combo: +75% per point.', 'Poison Blade -> poison extension.'),
                'turning_sweep': ('Spend all Flow: +35% per point.', 'Counter ready -> cost relief.'),
                'directed_ward': ('Living summons only; no owner buff.', 'Both summon slots -> cost relief.'),
                'resolve_wave': ('Forward cone; no Guard or zone.', 'Inside Sanctuary -> cost relief.'),
                'fury_surge': ('Speed window; no Berserk change.', 'Fury Strike -> one capped refund.'),
                'prepared_dart': ('Owned preparing Mark target only.', 'Step -> cost relief; no Mark spend.'),
            }
            magnitude = (f'Attack {next(m.percent for m in skill.buff_modifiers if m.stat == "attack_speed"):+.0%} / move {next(m.percent for m in skill.buff_modifiers if m.stat == "movement_speed"):+.0%}'
                if skill.buff_modifiers else f'{skill.damage_multiplier:g}x / {skill.hits} hits / {skill.damage_type}')
            return [magnitude,
                f'Cost {skill.resource_cost:g} / CD {skill.cooldown:g}s',
                f'Range {skill.range:g} / area {skill.area_of_effect:g}',
                f'Window {skill.buff_duration:g}s / slow {skill.slow_duration:g}s', *summaries[skill.id]]
        if skill.id in {pair[1] for pair in F19_SKILLS.values()}:
            summaries = {
                'tempered_rhythm': ('Heavy Strike / Pressing Advance', 'During owned Bulwark or War Cry', 'Other buffs excluded; no mitigation.'),
                'ranging_discipline': ('Aimed Shot / Spacing Shot', 'During owned Reposition window', 'Walking / Dash / Evade excluded.'),
                'spell_conservation': ('Ice Lance / Thermal Exchange', 'Primary hit on pre-existing burn', 'Once/cast; no ticks or procs.'),
                'poison_extension': ('Finisher / Venom Burst / Venom Throw', 'Primary hit: existing owned poison', 'Once/victim/cast; no ticks or procs.'),
                'counter_cadence': ('Flurry / Turning Sweep', 'During owned Counter readiness', 'No Counter refresh or Evade trigger.'),
                'paired_binding': ('Spirit Ward / Directed Ward', 'Guard + Spirit skills both equipped', 'No summon discount or minion proc.'),
                'sanctuary_momentum': ('Judgment / Resolve Wave', 'Inside owned equipped Sanctuary', 'Outside / Guard / hazards excluded.'),
                'calm_cycle': ('Fury Strike -> 2s single token', 'Heavy Swing / Slam / Fury Surge', 'No Berserk, ticks, procs or Evade.'),
                'mobile_preparation': ('Measured Step -> 2s window', 'Patient Mark / Prepared Dart', 'No walking / Evade / Mark extension.'),
            }
            magnitude = (f'Refund <= {skill.passive_value:g}; <= half paid' if skill.id in ('spell_conservation','calm_cycle') else
                f'Poison +{skill.passive_value:g}s toward 6s' if skill.id == 'poison_extension' else
                f'Cost -{skill.passive_value:.0%}; shared cap 50%')
            return [magnitude, *summaries[skill.id]] + (['Longer poison stays unchanged.'] if skill.id == 'poison_extension' else [])
        if skill.category == 'passive':
            return [modifier_label(m) for m in skill.passive_modifiers] + (
                [f'Hook {skill.passive_hook}: {skill.passive_value:g}'] + wrap(skill.description, 38)
                if skill.passive_hook else [])
        if skill.id == 'patient_mark':
            return [f'Cost {skill.resource_cost:g} Energy / CD {skill.cooldown:g}s',
                    f'Prepare {skill.buff_duration:g}s / ready {skill.slow_duration:g}s',
                    f'Bonus {skill.status_bonus:+.0%} / range {skill.range:g}',
                    'One visible hostile or dummy', 'First positive Cut / Precision hit only',
                    'Active recasts reject; build changes cancel']
        if skill.id == 'berserk':
            from scriptfall.game.combat.barbarian import BERSERK_INCOMING_MULTIPLIER, BERSERK_RECOVERY
            offense = sum(m.percent for m in skill.buff_modifiers if m.stat == 'attack_power')
            return [f'Cost {skill.resource_cost:g} Fury / base CD {skill.cooldown:g}s',
                    f'Window {skill.buff_duration:g}s / attack power {offense:+.0%}',
                    f'Incoming combat {BERSERK_INCOMING_MULTIPLIER-1:+.0%}',
                    'Direct living visible hostile hits',
                    'No DoT, ground or health payments',
                    f'Recovery >= {BERSERK_RECOVERY:g}s after active',
                    'Active recasts reject; remove cancels pair']
        if skill.id == 'fury_strike':
            from scriptfall.game.combat.barbarian import FURY_PER_ACTION_CAP
            return [f'Damage {skill.damage_multiplier:g}x / range {skill.range:g}',
                    f'Free / cooldown {skill.cooldown:g}s',
                    f'Positive owner hit: +{skill.resource_gain:g} Fury',
                    f'Once per action / cap {FURY_PER_ACTION_CAP:g}',
                    'Empty or zero damage: no Fury']
        if skill.guard_duration or skill.zone_duration:
            return ['Owner-only defense; no DoT/hazards',
                    f'Cost {skill.resource_cost:g} / CD {skill.cooldown:g}s',
                    f'Guard {skill.guard_duration:.2f}s / zone {skill.zone_duration:.2f}s',
                    'Guard: committed 120 deg / half speed',
                    'Physical direct visible hits: -50%',
                    'Resolve: <=6/hit, <=18/window',
                    'Zone: radius 32 / total reduction <=60%']
        if skill.summon_type:
            return [f'{skill.summon_type.title()} HP/attack rank scale {skill.summon_power:.2f}x',
                    f'Cost {skill.resource_cost:g} / CD {skill.cooldown:g}s',
                    'Caps 3 total / 2 per type; live stats',
                    'Permanent owner HP/AP/armor + passives',
                    'No temporary buffs, procs or free heals',
                    'Unequip dismisses; resummon after death']
        return [f'Base damage {skill.damage_multiplier:g}x / {skill.hits} hits' + (f' / +{skill.status_bonus:.0%} {skill.required_status}' if skill.required_status else ''),
                f'Base cost {skill.resource_cost:g} / cooldown {skill.cooldown:g}s',
                f'Range {skill.range:g} / area {skill.area_of_effect:g}' + (f' / trap {skill.trap_lifetime:g}s' if skill.trap_lifetime else f' / chain {skill.chain_jumps}' if skill.chain_jumps else ''),
                f'Buff {skill.buff_duration:g}s / slow {skill.slow_duration:g}s / counter {skill.counter_window:g}s',
                f'Poison {skill.poison_duration:g}s @{skill.poison_multiplier:g}x / burn {skill.burn_duration:g}s @{skill.burn_multiplier:g}x' if skill.poison_duration or skill.burn_duration else
                f'Gain {skill.resource_gain:g} / restore {skill.resource_restore:g} / Combo +{skill.combo_gain}']

    def draw(self, surface, state, font):
        if self.talents_tab:
            self.draw_talents(surface, state, font)
            return
        if self.paragon_tab:
            self.draw_paragon(surface, state, font)
            return
        if self.presets_tab:
            self.draw_presets(surface, state, font)
            return
        if self.attributes_tab:
            self.draw_attributes(surface, state, font)
            return
        surface.fill((21, 22, 30))
        def text(message, x, y, color=(216, 208, 187)):
            surface.blit(font.render(message, False, color), (x, y))
        text(f'SKILLS / {state.skill_points} Skill Points / {KEYMAP.label("build_panel")} close / {KEYMAP.label("back")} back', 10, 10)
        text('Town only / Tab: Attributes / free skill respec', 10, 25)
        self.selected = min(self.selected, len(state.skill_catalog) - 1)
        self.scroll = max(0, min(self.scroll, self.selected))
        if self.selected >= self.scroll + 7:
            self.scroll = self.selected - 6
        for i, skill in enumerate(state.skill_catalog[self.scroll:self.scroll + 7], self.scroll):
            label = skill_row_label(skill, i == self.selected, font)
            text(label, 10, 40 + 12 * (i - self.scroll))
        text(f'Rows {self.scroll+1}-{min(len(state.skill_catalog), self.scroll+7)} / {len(state.skill_catalog)}', 10, 134)
        mechanic = f'Combo Points {state.combo_points}/{state.max_combo_points}' if state.max_combo_points else f'Flow {state.flow}/{state.max_flow} / {state.flow_remaining:.1f}s' if state.max_flow else ''
        text(mechanic, 10, 122)
        skill = state.skill_catalog[self.selected]
        for i, line in enumerate(wrap(skill.name, 32)):
            text(line, 10, 148 + i * 12, (153, 217, 198))
        if self._detail_skill_id != skill.id:
            self._detail_skill_id = skill.id
            self.detail_scroll = 0
        lines = skill_detail_lines(skill, font)
        line_height = max(12, font.get_linesize())
        rows = 162 // line_height
        self.detail_scroll = min(self.detail_scroll, max(0, len(lines) - rows))
        old_clip = surface.get_clip()
        surface.set_clip(old_clip.clip(pygame.Rect(238, 40, 232, 180)))
        for i, line in enumerate(lines[self.detail_scroll:self.detail_scroll + rows]):
            text(line, 238, 40 + i * line_height)
        text(KEYMAP.hint('{detail_up}/{detail_down}', 'build') + f' {self.detail_scroll + 1}-{min(len(lines), self.detail_scroll + rows)}/{len(lines)}', 238, 206)
        surface.set_clip(old_clip)
        for i, s in enumerate(state.skill_slots):
            text(f'{">" if i == self.slot else " "} Slot {i+1}: {s or "empty"}', 10, 174 + i * 12)
        text(KEYMAP.hint('{previous}/{next}/wheel skill | {previous_slot}/{next_slot} slot', 'build'), 10, 226)
        text(KEYMAP.hint('{learn_upgrade} learn/upgrade | {equip} equip | {unequip} off | {respec} respec', 'build'), 10, 240)
        labels = {'LearnSkill': 'Skill learned', 'UpgradeSkill': 'Rank upgraded',
                  'EquipSkill': 'Skill equipped', 'UnequipSkill': 'Slot cleared',
                  'RespecSkills': 'Skills reset'}
        text(next((str(e.data.get('message', labels.get(e.data.get('action'), 'Build updated')))[:84] for e in reversed(state.events) if e.type in ('build_changed', 'build_rejected')), 'Active and passive skills share all four slots'), 10, 254)

    def handle_paragon(self, event, state, submit):
        from scriptfall.game.paragon import NODES, preview_snapshot
        from scriptfall.game.commands import AllocateParagon, ResetParagon
        if event.type != pygame.KEYDOWN:
            return True
        key = event.key
        if key == KEYMAP.key('back'):
            if self.pending_paragon:
                self.pending_paragon = None
            else:
                self.open = False
        elif key in (KEYMAP.key('previous', 'build'), KEYMAP.key('next', 'build')):
            self.paragon_selected = (self.paragon_selected + (-1 if key == KEYMAP.key('previous', 'build') else 1)) % 4
            self.pending_paragon = None
            self.paragon_message = ''
        elif key in (KEYMAP.key('respec', 'build'), KEYMAP.key('learn_upgrade', 'build')):
            if state.map_kind != 'town' or not state.player.alive or state.progression.level != 40:
                self.paragon_message = 'Requires a living level-40 character in town'
            elif key == KEYMAP.key('respec', 'build'):
                self.pending_paragon = 'reset'
            elif self.pending_paragon:
                submit(ResetParagon() if self.pending_paragon == 'reset' else AllocateParagon(self.pending_paragon))
                self.pending_paragon = None
            else:
                try:
                    node = tuple(NODES)[self.paragon_selected]
                    preview_snapshot(state, node)
                    self.pending_paragon = node
                    self.paragon_message = ''
                except ValueError as error:
                    self.paragon_message = str(error)
        return True

    def draw_paragon(self, surface, state, font):
        from scriptfall.game.paragon import NODES, preview_snapshot, preview_reset_snapshot
        surface.fill((21, 22, 30))
        def text(message, y):
            surface.blit(font.render(message, False, (216, 208, 187)), (10, y))
        p = state.paragon
        text(f'PARAGON {p.level}/20 / Normal level {state.progression.level}/40 / Tab: Talents', 10)
        text('MAX: no XP bank' if p.capped else f'XP {p.xp}/{p.xp_required}' if state.progression.level == 40 else 'Unlocks at normal level 40', 25)
        text(f'{p.available_points} points available / 20 total / each node capped at 10', 39)
        for i, (node, n) in enumerate(p.allocations):
            text(f'{">" if i == self.paragon_selected else " "} {node}: {n}/10 / +{NODES[node]:g} per point', 58 + i*14)
        node = tuple(NODES)[self.paragon_selected]
        text(f'Current final {node}: {getattr(state.stats, node):.6g}', 124)
        if self.pending_paragon == 'reset':
            text('RESET: clears Paragon allocations only; earned level/XP stay.', 137)
            after = preview_reset_snapshot(state)
            for i, id in enumerate(NODES):
                text(f'{id}: {getattr(state.stats, id):.6g} -> {getattr(after, id):.6g}', 149+i*9)
        elif self.pending_paragon:
            try:
                preview = preview_snapshot(state, self.pending_paragon)
                text(f'Preview +1 {node} / cost {preview.cost} / remaining {preview.remaining}', 145)
                old, new = getattr(preview.before, node), getattr(preview.after, node)
                text(f'Final {old:.6g} -> {new:.6g}' + (' (no gain/capped)' if preview.limited else ' (rounded)' if f'{old:.6g}' == f'{new:.6g}' else ''), 159)
            except ValueError as error:
                text(str(error), 145)
        text('Living / town only / free reset / HP and resource clamp only', 185)
        text('Presets exclude Paragon and preserve current allocations.', 199)
        text('Up/Down inspect / Enter preview then confirm / R reset preview', 230)
        text('Esc cancels pending changes / Tab next tab', 242)
        message = next((e.data.get('message', 'Paragon confirmed') for e in reversed(state.events)
                        if e.type in ('paragon_changed', 'paragon_rejected')), '')
        text((self.paragon_message or message)[:86], 254)

    def handle_attributes(self, event, state, submit):
        from scriptfall.game.attributes import ATTRIBUTE_IDS, preview_snapshot
        from scriptfall.game.commands import AllocateAttribute, ResetAttributes
        if event.type != pygame.KEYDOWN:
            return True
        key = event.key
        if key == KEYMAP.key('back'):
            if self.pending_attribute is not None:
                self.pending_attribute = None
            else:
                self.open = False
        elif key in (KEYMAP.key('previous', 'build'), KEYMAP.key('next', 'build')):
            self.attribute_selected = (self.attribute_selected + (-1 if key == KEYMAP.key('previous', 'build') else 1)) % 3
            self.pending_attribute = None
            self.attribute_message = ''
        elif key == KEYMAP.key('respec', 'build'):
            if state.map_kind == 'town' and state.player.alive:
                self.pending_attribute = 'reset'
        elif key == KEYMAP.key('learn_upgrade', 'build'):
            if state.map_kind != 'town' or not state.player.alive:
                self.attribute_message = 'Changes require a living character in town'
            elif self.pending_attribute == 'reset':
                submit(ResetAttributes())
                self.pending_attribute = None
            elif self.pending_attribute is not None:
                submit(AllocateAttribute(self.pending_attribute))
                self.pending_attribute = None
            else:
                try:
                    id = ATTRIBUTE_IDS[self.attribute_selected]
                    preview_snapshot(state, id)
                    self.pending_attribute = id
                    self.attribute_message = ''
                except ValueError as error:
                    self.attribute_message = str(error)
        return True

    def draw_attributes(self, surface, state, font):
        from scriptfall.game.attributes import attribute_views, available_points, preview_snapshot
        surface.fill((21, 22, 30))
        def text(message, y, color=(216, 208, 187)):
            surface.blit(font.render(message, False, color), (10, y))
        text(f'ATTRIBUTES / {available_points(state.progression.level, state.attribute_allocations)} points / Tab: Presets', 10)
        text('Town only / one point per level after level 1 / reset is free', 25)
        views = attribute_views(state.class_id, state.attribute_allocations)
        for i, view in enumerate(views):
            text(f'{">" if i == self.attribute_selected else " "} {view.id.title()}: {view.allocated} allocated', 43 + i*13)
        view = views[self.attribute_selected]
        text('Per point: +1 ' + view.id + (' / primary: +0.5 base attack power' if view.id == state.primary_stat else ''), 87)
        text('Allocation benefit: ' + ', '.join(modifier_label(m) for m in view.additional), 101)
        text('Normal modifiers and caps apply; values are not DPS estimates.', 115)
        if self.pending_attribute == 'reset':
            text('PENDING RESET: clears allocations; skills and gear stay.', 137)
            text('Enter confirms / Esc cancels / current HP/resource clamp only', 150)
        elif self.pending_attribute is not None:
            try:
                preview = preview_snapshot(state, self.pending_attribute)
                text(f'PENDING +1 {preview.attribute} / cost 1 / remaining {preview.remaining}', 137)
                for i, (name, before, after) in enumerate(preview.changes):
                    text(f'{name}: {before:.6g} -> {after:.6g}' + (' (capped/no gain)' if name in preview.limited else ' (display rounded)' if f'{before:.6g}' == f'{after:.6g}' else ''), 150+i*13)
                text('Enter confirms current state / Esc cancels', 214)
            except ValueError as error:
                text('Preview unavailable: ' + str(error), 137)
        else:
            text('CONFIRMED final: AP %.6g / HP %.6g / armor %.6g' % (state.stats.attack_power, state.stats.max_health, state.stats.armor), 137)
            text('Resource %.6g / regen %.6g / speed %.6g' % (state.stats.max_resource, state.stats.resource_regeneration, state.stats.attack_speed), 150)
            text('Crit chance %.6g / multiplier %.6g' % (state.stats.critical_chance, state.stats.critical_damage), 163)
        text('Up/Down inspect / Enter preview then confirm / R reset preview', 230)
        message = next((e.data.get('message', 'Attributes confirmed') for e in reversed(state.events)
                        if e.type in ('attributes_changed', 'attributes_rejected')), '')
        text((self.attribute_message or message)[:86], 254)

    def handle_presets(self, event, state, submit):
        from scriptfall.game.presets import preset_name, preview_preset
        from scriptfall.game.commands import (SaveBuildPreset, RenameBuildPreset, OverwriteBuildPreset,
                                             ApplyBuildPreset, DeleteBuildPreset)
        if event.type == pygame.KEYDOWN:
            if event.key == KEYMAP.key('preset_capture', 'build') and (
                    self.name_action is not None and self.name_action[0] == 'save' or
                    self.pending_preset is not None and self.pending_preset[0] == 'overwrite'):
                self.capture_equipment = not self.capture_equipment
                return True
            if event.key == KEYMAP.key('preset_mode', 'build') and self.pending_preset is not None and self.pending_preset[0] == 'apply':
                self.preset_apply_mode = 'build_only' if self.preset_apply_mode == 'full' else 'full'
                return True
        if self.name_action is not None:
            if event.type == pygame.TEXTINPUT:
                candidate = self.name_text + event.text
                if len(candidate) <= 24:
                    self.name_text = candidate
            elif event.type == pygame.KEYDOWN:
                if event.key == KEYMAP.key('back'):
                    self.name_action = None
                elif event.key == pygame.K_BACKSPACE:
                    self.name_text = self.name_text[:-1]
                elif event.key == KEYMAP.key('learn_upgrade', 'build'):
                    try:
                        name = preset_name(self.name_text)
                        action, id = self.name_action
                        submit(SaveBuildPreset(name, self.capture_equipment) if action == 'save' else RenameBuildPreset(id, name))
                        self.name_action = None
                        self.preset_message = ''
                    except ValueError as error:
                        self.preset_message = str(error)
            return True
        if event.type != pygame.KEYDOWN:
            return True
        key = event.key
        if key == KEYMAP.key('back'):
            if self.pending_preset is not None:
                self.pending_preset = None
            else:
                self.open = False
            return True
        if key in (KEYMAP.key('previous', 'build'), KEYMAP.key('next', 'build')):
            step = -1 if key == KEYMAP.key('previous', 'build') else 1
            if self.pending_preset is not None:
                self.preset_detail_scroll = max(0, self.preset_detail_scroll + step)
            elif state.build_presets:
                self.preset_selected = (self.preset_selected + step) % len(state.build_presets)
            return True
        if key == KEYMAP.key('learn_upgrade', 'build') and self.pending_preset is None and state.build_presets:
            self.preset_selected = min(self.preset_selected, len(state.build_presets)-1)
            self.pending_preset = ('apply', state.build_presets[self.preset_selected].id)
            self.preset_apply_mode = 'full'
            self.preset_detail_scroll = 0
            return True
        if state.map_kind != 'town' or not state.player.alive:
            self.preset_message = 'Changes require a living character in town'
            return True
        if key == KEYMAP.key('preset_save', 'build'):
            self.pending_preset = None
            self.name_action, self.name_text = ('save', ''), ''
            self.capture_equipment = False
            self.preset_message = ''
            return True
        if not state.build_presets:
            self.preset_message = 'No saved presets; N saves the current build'
            return True
        self.preset_selected = min(self.preset_selected, len(state.build_presets)-1)
        id = state.build_presets[self.preset_selected].id
        if key == KEYMAP.key('preset_rename', 'build'):
            self.pending_preset = None
            self.name_action, self.name_text = ('rename', id), state.build_presets[self.preset_selected].name
        elif key in (KEYMAP.key('preset_overwrite', 'build'), KEYMAP.key('preset_delete', 'build')):
            self.capture_equipment = False
            self.pending_preset = ('overwrite' if key == KEYMAP.key('preset_overwrite', 'build') else 'delete', id)
            self.preset_detail_scroll = 0
        elif key == KEYMAP.key('learn_upgrade', 'build'):
            if self.pending_preset is None:
                self.pending_preset = ('apply', id)
                self.preset_apply_mode = 'full'
                self.preset_detail_scroll = 0
            else:
                action, pending_id = self.pending_preset
                if action == 'apply':
                    preview = preview_preset(state, pending_id, self.preset_apply_mode)
                    if not preview.valid:
                        self.preset_message = preview.reason
                        return True
                submit(ApplyBuildPreset(pending_id, self.preset_apply_mode) if action == 'apply' else
                       OverwriteBuildPreset(pending_id, self.capture_equipment) if action == 'overwrite' else
                       DeleteBuildPreset(pending_id))
                self.pending_preset = None
                self.preset_message = ''
        return True

    def draw_presets(self, surface, state, font):
        from scriptfall.game.presets import preview_preset
        surface.fill((21, 22, 30))
        def text(message, y):
            selected_font = font
            if any(ord(c) > 127 for c in message):
                if self._unicode_name_font is None:
                    from scriptfall.ui.fonts import preset_name_font
                    self._unicode_name_font = preset_name_font()
                selected_font = self._unicode_name_font
            # Bound long invalid-content IDs and Unicode names to the panel.
            while message and selected_font.size(message)[0] > surface.get_width()-20:
                message = message[:-1]
            surface.blit(selected_font.render(message, False, (216, 208, 187)), (10, y))
        text(f'PRESETS / {len(state.build_presets)}/3 / Tab: Paragon / town only', 10)
        text(f'Owner: {state.character_name} / {state.class_id} / {state.character_id[:8]}', 25)
        self.preset_selected = min(self.preset_selected, max(0, len(state.build_presets)-1))
        for i, view in enumerate(state.build_presets):
            text(f'{">" if i == self.preset_selected else " "} {view.name} / ' +
                 ('matches current' if view.matches_current else 'valid' if view.valid else 'INVALID') +
                 (' / equipment captured' if view.equipment_captured else ' / build only'), 43+i*13)
        text('Changes: allocations, ALL learned ranks, four skill slots', 87)
        text('Equipment optional; Paragon and Python scripts stay current.', 101)
        text('HP/resource clamp; cooldowns stay; dependent effects reconcile.', 115)
        lines = []
        if self.name_action is not None:
            lines = ['Save current build name:' if self.name_action[0] == 'save' else 'Rename selected preset:',
                     self.name_text + '_', *([('Build + Equipment' if self.capture_equipment else 'Build only') + ' / F3 toggles capture'] if self.name_action[0] == 'save' else []), '1–24 Unicode characters; unique ignoring case',
                     'Enter saves / Esc cancels / Backspace removes']
        elif self.pending_preset is not None:
            action, id = self.pending_preset
            view = next((p for p in state.build_presets if p.id == id), None)
            if view is None:
                lines = ['Selected preset no longer exists; Esc cancels']
            elif action != 'apply':
                lines = [f'CONFIRM {action.upper()}: {view.name}',
                         (('Build + Equipment' if self.capture_equipment else 'Build only') + ' / F3 toggles capture') if action == 'overwrite' else 'Delete removes recipe only; equipment stays owned.',
                         'Enter confirms / Esc cancels; active build unchanged']
            else:
                preview = preview_preset(state, id, self.preset_apply_mode)
                lines = [f'PENDING APPLY: {preview.name} / ' + ('complete executable' if preview.valid else preview.reason),
                         'Equipment: ' + ('Captured' if preview.equipment_captured else 'Not captured'),
                         ('Full preset' if self.preset_apply_mode == 'full' else 'Build only (equipment ignored)') + ' / F4 switches mode']
                if preview.build_reason:
                    lines += ['Build: ' + preview.build_reason]
                if preview.valid:
                    lines += [f'Remaining: {preview.attribute_points} attribute / {preview.skill_points} skill points']
                lines += [f'Talent Points available: {preview.talent_points}']
                lines += [f'Talent {id}: {old} -> {new}' for id, old, new in preview.talent_changes]
                lines += [f'{n.name}: {n.description}' for n in preview.talent_effects]
                lines += [f'{id}: {old} -> {new}' for id, old, new in preview.attribute_changes]
                lines += [f'{id} rank: {old} -> {new}' for id, old, new in preview.rank_changes]
                lines += [f'Slot {i+1}: {old or "empty"} -> {new or "empty"}' for i, old, new in preview.slot_changes]
                lines += [f'{id}: {old:.6g} -> {new:.6g}' + (' (display rounded)' if f'{old:.6g}' == f'{new:.6g}' else '') for id, old, new in preview.stat_changes]
                from scriptfall.game.equipment import compare_item
                for change in preview.equipment_changes:
                    lines += [(f'{change.slot}: {change.current.name if change.current else "Empty"} -> {change.target.name if change.target else change.display_name}' if change.destination.startswith('equipped:') else f'Unequip {change.slot}: {change.display_name}'),
                              f'  {change.source} -> {change.destination}' + (f' / {change.reason}' if change.reason else '')]
                    if change.target and not change.reason:
                        comparison = compare_item(state.base_stats, state.primary_stat, state.intrinsic_modifiers,
                            state.equipment, change.target, change.slot, class_id=state.class_id)
                        lines += ['  Item comparison: ' + ', '.join(f'{key} {value:+.4g}' for key, value in comparison.items())]
                lines += [f'{s.name}: {s.equipped_pieces} pieces / active ' + ', '.join(str(b.pieces) for b in s.bonuses if b.active) for s in preview.resulting_sets]
                lines += ['Enter confirms current state / Esc cancels']
        elif state.build_presets:
            view = state.build_presets[self.preset_selected]
            preview = preview_preset(state, view.id)
            lines = ['Equipment: ' + ('Captured' if view.equipment_captured else 'Not captured'),
                     preview.reason if not preview.valid else 'Enter opens complete build/equipment differences.',
                     'No preset is automatically applied on load.']
        else:
            lines = ['No presets. N names and saves the current build.']
        self.preset_detail_scroll = min(self.preset_detail_scroll, max(0, len(lines)-7))
        for i, line in enumerate(lines[self.preset_detail_scroll:self.preset_detail_scroll+7]):
            text(line, 132+i*12)
        text(f'Details {self.preset_detail_scroll+1}-{min(len(lines), self.preset_detail_scroll+7)}/{len(lines)}; Up/Down scrolls preview', 220)
        text(KEYMAP.hint('{preset_save} save | {preset_rename} rename | {preset_overwrite} overwrite | {preset_delete} delete', 'build'), 234)
        feedback = next((e.data.get('message', 'Preset operation confirmed') for e in reversed(state.events)
                         if e.type in ('preset_changed', 'preset_rejected')), '')
        text(self.preset_message or feedback, 254)

    def handle_talents(self, event, state, submit, transform=None):
        from scriptfall.game.talents import views, preview_snapshot
        from scriptfall.game.commands import AllocateTalent, ResetTalents
        nodes = views(state.class_id,state.progression.level,state.talent_allocations)
        key = event.key if event.type == pygame.KEYDOWN else None
        if event.type == pygame.MOUSEWHEEL:
            self.talent_scroll = max(0,self.talent_scroll-event.y)
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = transform.point(event.pos) if transform else event.pos
            if pos is not None:
                x,y = pos
                if 10 <= x < 460 and 54 <= y < 138:
                    self.talent_selected = min(5,int((y-54)//14))
                    self.pending_talent = None
                elif 10 <= x < 220 and 226 <= y < 242:
                    key = KEYMAP.key('learn_upgrade','build')
                elif 225 <= x < 460 and 226 <= y < 242:
                    key = KEYMAP.key('respec','build')
        if key == KEYMAP.key('back'):
            if self.pending_talent is not None: self.pending_talent = None
            else: self.open = False
        elif key in (KEYMAP.key('previous','build'),KEYMAP.key('next','build')):
            self.talent_selected = (self.talent_selected + (-1 if key == KEYMAP.key('previous','build') else 1)) % 6
            self.pending_talent = None
            self.talent_scroll = 0
        elif key in (KEYMAP.key('learn_upgrade','build'),KEYMAP.key('respec','build')):
            if state.map_kind != 'town' or not state.player.alive:
                self.talent_message = 'Changes require a living character in town'
            elif key == KEYMAP.key('respec','build'):
                self.pending_talent = 'reset'
                self.talent_scroll = 0
            elif self.pending_talent is not None:
                submit(ResetTalents() if self.pending_talent == 'reset' else AllocateTalent(self.pending_talent))
                self.pending_talent = None
            else:
                try:
                    id = nodes[self.talent_selected].id
                    preview_snapshot(state,id)
                    self.pending_talent = id
                    self.talent_message = ''
                except ValueError as error: self.talent_message = str(error)
        return True

    def draw_talents(self, surface, state, font):
        from scriptfall.game.talents import views, earned_points, validate_allocations, preview_snapshot
        surface.fill((21,22,30))
        def text(message,y):
            surface.blit(font.render(message,False,(216,208,187)),(10,y))
        remaining = validate_allocations(state.class_id,state.progression.level,state.talent_allocations)
        text('TALENTS / Tab: Skills / town only / level 20 unlock',10)
        text(f'Talent Points: {remaining} available / {earned_points(state.progression.level)-remaining} spent / 6 maximum',25)
        text('Path costs: Tier 1 = 1 / Tier 2 = 1 / Tier 3 = 2',39)
        nodes = views(state.class_id,state.progression.level,state.talent_allocations)
        for i,v in enumerate(nodes):
            n=v.node
            text(f'{">" if i == self.talent_selected else " "} {n.path_name} T{n.tier}: {n.name} / {n.cost} TP / {v.state}',54+i*14)
        node = nodes[self.talent_selected].node
        lines = ['Prerequisite: '+(node.prerequisite or 'none'),node.description]
        lines += ['Active: '+v.node.description for v in nodes if v.allocated]
        if self.pending_talent:
            try:
                preview = preview_snapshot(state,None if self.pending_talent == 'reset' else self.pending_talent)
                lines += [f'Preview: cost {preview.cost} Talent Points / spent {preview.spent} / available {preview.available}',
                    f'Final max HP {preview.before.max_health:g} -> {preview.after.max_health:g}; resource {preview.before.max_resource:g} -> {preview.after.max_resource:g}',
                    'Enter confirms / Esc cancels; reset refunds Talent Points only.']
                # Put confirmation first so active effects cannot obscure it.
                lines = lines[-3:]+lines[:-3]
            except ValueError as error: lines.insert(0,str(error))
        lines = [line for message in lines for line in wrap(message,84)]
        self.talent_scroll = min(self.talent_scroll,max(0,len(lines)-7))
        for i,line in enumerate(lines[self.talent_scroll:self.talent_scroll+7]): text(line,145+i*11)
        text('Enter: preview / confirm                 R: free reset preview',230)
        text('Up/Down select / click rows or buttons / wheel scroll / Esc cancel',242)
        message = next((e.data.get('message','Talents saved') for e in reversed(state.events) if e.type in ('talents_changed','talents_rejected')),'')
        text((self.talent_message or nodes[self.talent_selected].reason or message)[:84],254)
