"""Factual skill inspection; input submits the same commands as Python."""
from dataclasses import dataclass, field
from textwrap import wrap
from scriptfall.ui.bindings import KEYMAP
import pygame
from scriptfall.game.commands import BindGem, LearnSkill, UpgradeSkill, EquipSkill, UnequipSkill, RespecSkills
from scriptfall.ui.items import modifier_label
from scriptfall.ui.navigation import (buttons, cycle_focus, draw_text_view, focus_step, hit, paint_controls,
                                     pointer, reject_action_repeat, tab_step, wrapped_lines)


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
    messages = [skill.name, f'Lv {skill.unlock_level} / max {skill.definition.max_rank} / {cost}',
                *BuildPanel.facts(skill.effective_definition or skill.definition),
                'Tags: ' + ', '.join(skill.tags)]
    if skill.category == 'active':
        effective = skill.effective_definition
        messages += [f'Now cost {effective.resource_cost:g} / CD {skill.effective_cooldown:.2f}s' if effective else skill.preview_reason,
                     f'Active {skill.active_remaining:.2f}s / recovery {skill.recovery_remaining:.2f}s' if skill.id == 'berserk' else f'Remaining {skill.remaining_cooldown:.2f}s / target effects extra']
        if skill.id == 'heavy_strike':
            messages.append(skill.definition.description)
        from scriptfall.game.dungeon.world import PERCEPTION_RANGE
        if skill.definition.range or skill.definition.area_of_effect:
            messages += ['Range is theoretical. Selected enemies and hit candidates must be visible.',
                         f'Terrain maps: perception up to {PERCEPTION_RANGE:g}, limited by line of sight.',
                         'Training without terrain has no perception cap.',
                         'Direction casts can succeed without a visible hit.']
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
    workspace_mode: bool = False
    selected: int = 0
    slot: int = 0
    scroll: int = 0
    detail_scroll: int = 0
    _detail_skill_id: str | None = field(default=None, init=False, repr=False)

    focus: str = "list"
    action_index: int = 0
    hover: str | None = None
    pending_skill: str | None = None
    character_id: str | None = None
    preset_selected_id: str | None = None
    preset_selection_missing: bool = False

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
        self.pending_skill = self.pending_attribute = self.pending_preset = self.name_action = self.pending_paragon = self.pending_talent = None

    @property
    def tab_index(self):
        return 4 if self.talents_tab else 3 if self.paragon_tab else 2 if self.presets_tab else 1 if self.attributes_tab else 0

    def select_tab(self, index):
        self.cancel_pending()
        self.attributes_tab, self.presets_tab, self.paragon_tab, self.talents_tab = (index == i for i in range(1, 5))
        self.focus, self.action_index = 'list', 0

    def tabs(self):
        if self.workspace_mode:
            return ()
        return buttons(tuple((f'tab_{i}', name) for i, name in enumerate(('Skills', 'Attributes', 'Presets', 'Paragon', 'Talents'))), y=3, width=420, height=18)

    def list_geometry(self, state):
        left, top, width, spacing, count = (
            (10, 40, 220, 12, min(7, len(state.skill_catalog))),
            (10, 43, 460, 13, 3),
            (10, 43, 460, 13, len(state.build_presets)),
            (10, 58, 460, 14, 4),
            (10, 54, 450, 14, 6),
        )[self.tab_index]
        return pygame.Rect(left, top, width, spacing*count), spacing

    def detail_rect(self):
        return pygame.Rect(((238, 40, 232, 180), (10, 86, 460, 136),
                            (10, 132, 460, 84), (10, 120, 460, 102),
                            (10, 145, 460, 77))[self.tab_index])

    def controls(self):
        if self.naming:
            actions = (('learn_upgrade', 'Save name'), *( (('preset_capture', 'Gear on/off'),) if self.name_action[0] == 'save' else ()), ('back', 'Cancel'))
        elif self.pending_skill or self.pending_attribute or self.pending_paragon or self.pending_talent or self.pending_preset:
            actions = (('learn_upgrade', 'CONFIRM'), ('back', 'Cancel'))
            if self.pending_preset:
                mode = ('preset_capture', 'Gear on/off') if self.pending_preset[0] == 'overwrite' else ('preset_mode', 'Apply mode') if self.pending_preset[0] == 'apply' else None
                if mode:
                    actions = (actions[0], mode, actions[1])
        elif self.presets_tab:
            actions = (('preset_save', 'New'), ('preset_rename', 'Rename'), ('preset_overwrite', 'Replace'), ('preset_delete', 'Delete'), ('learn_upgrade', 'Apply'))
        elif self.tab_index:
            actions = (('learn_upgrade', 'Preview'), ('respec', 'Reset'), ('back', 'Close'))
        else:
            actions = (('learn_upgrade', 'Learn / rank'), ('equip', 'Quickbind' if self.workspace_mode else 'Equip'),
                       ('unequip', 'Clear key' if self.workspace_mode else 'Unequip'), ('respec', 'Reset'))
        return buttons(actions, y=235, height=17)

    def handle(self, event, state, submit, transform=None):
        if reject_action_repeat(event):
            return self.open
        if self.character_id is None:
            self.character_id = state.character_id
        elif self.character_id != state.character_id:
            self.character_id = state.character_id
            self.cancel_pending()
            self.selected = self.preset_selected = self.detail_scroll = 0
            self.preset_selected_id = None
            self.preset_selection_missing = False
        if self.presets_tab and self.preset_selected_id is not None:
            index = next((i for i, p in enumerate(state.build_presets) if p.id == self.preset_selected_id), None)
            if index is None:
                self.preset_selected_id = None
                self.preset_selection_missing = True
                self.preset_message = 'Selected preset disappeared; choose a row again'
            else:
                self.preset_selected = index
        elif self.presets_tab and state.build_presets and not self.preset_selection_missing:
            self.preset_selected = min(self.preset_selected, len(state.build_presets)-1)
            self.preset_selected_id = state.build_presets[self.preset_selected].id
        if self.pending_preset and not any(p.id == self.pending_preset[1] for p in state.build_presets):
            self.pending_preset = None
            self.preset_message = 'Selected preset disappeared; select and preview again'
        if self.name_action and self.name_action[0] == 'rename' and not any(p.id == self.name_action[1] for p in state.build_presets):
            self.name_action = None
            self.preset_message = 'Selected preset disappeared; rename cancelled'
        if self.naming:
            control = hit(self.controls(), pointer(event, transform)) if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 else None
            return self.handle_presets(event, state, submit, control.action if control else None)
        if any((self.pending_skill, self.pending_attribute, self.pending_preset,
                self.pending_paragon, self.pending_talent)):
            # The preview owns navigation until confirmation or cancellation.
            # Workspace delegates also pass through this boundary, so neither
            # keyboard page keys nor an inner tab can silently discard it.
            if tab_step(event):
                return True
            if (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                    and hit(self.tabs(), pointer(event, transform)) is not None):
                return True
        if KEYMAP.matches(event, 'build_panel'):
            if self.pending_skill or self.pending_attribute or self.pending_preset or self.pending_paragon or self.pending_talent:
                return True
            self.open = not self.open
            return True
        if not self.open:
            return False
        if tab_step(event):
            self.select_tab((self.tab_index+tab_step(event)) % 5)
            return True
        if focus_step(event):
            regions = ('list', 'slots', 'details', 'actions') if self.tab_index == 0 else ('list', 'details', 'actions')
            self.focus = cycle_focus(self.focus, regions, focus_step(event))
            return True
        action = None
        point = pointer(event, transform)
        if event.type == pygame.MOUSEMOTION:
            control = hit((*self.tabs(), *self.controls()), point)
            self.hover = control.action if control else None
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            control = hit((*self.tabs(), *self.controls()), point)
            if control:
                if control.action.startswith('tab_'):
                    self.select_tab(int(control.action[-1]))
                    return True
                self.focus = 'actions'
                self.action_index = self.controls().index(control)
                action = control.action
            elif point is not None:
                x, y = point
                if self.tab_index in (1, 2, 3):
                    rows, spacing = self.list_geometry(state)
                    index = int((y-rows.y)//spacing)
                    if rows.collidepoint(point):
                        self.focus = 'list'
                        field = 'paragon_selected' if self.paragon_tab else 'preset_selected' if self.presets_tab else 'attribute_selected'
                        setattr(self, field, index)
                        if self.presets_tab:
                            self.preset_selected_id = state.build_presets[index].id
                            self.preset_selection_missing = False
                        self.cancel_pending()
                        return True
                if self.detail_rect().collidepoint(point):
                    self.focus = 'details'
                    return True
                self.focus = 'slots' if self.tab_index == 0 and 10 <= x < 230 and 174 <= y < 222 else 'list'
        if event.type == pygame.KEYDOWN:
            if self.focus == 'actions' and event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
                self.action_index = (self.action_index + (-1 if event.key in (pygame.K_LEFT, pygame.K_UP) else 1)) % len(self.controls())
                return True
            if self.focus == 'actions' and event.key == pygame.K_RETURN:
                action = self.controls()[self.action_index % len(self.controls())].action
            elif self.focus == 'slots' and event.key in (pygame.K_UP, pygame.K_DOWN):
                self.slot = (self.slot + (-1 if event.key == pygame.K_UP else 1)) % 4
                return True
            elif self.focus == 'slots' and event.key == pygame.K_RETURN:
                action = 'equip'
            if event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN) or self.focus == 'details' and event.key in (pygame.K_UP, pygame.K_DOWN):
                step = (-1 if event.key in (pygame.K_PAGEUP, pygame.K_UP) else 1) * (5 if event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN) else 1)
                field = 'preset_detail_scroll' if self.presets_tab else 'talent_scroll' if self.talents_tab else 'detail_scroll'
                setattr(self, field, max(0, getattr(self, field)+step))
                return True
        if event.type == pygame.MOUSEWHEEL:
            if point is None:
                return True
            detail = self.detail_rect()
            if detail.collidepoint(point):
                field = 'preset_detail_scroll' if self.presets_tab else 'talent_scroll' if self.talents_tab else 'detail_scroll'
                setattr(self, field, max(0, getattr(self, field)-event.y))
                return True
            if not self.list_geometry(state)[0].collidepoint(point):
                return True
            field, count = ('selected', len(state.skill_catalog)) if self.tab_index == 0 else ('attribute_selected', 3) if self.attributes_tab else ('preset_selected', len(state.build_presets)) if self.presets_tab else ('paragon_selected', 4) if self.paragon_tab else ('talent_selected', 6)
            setattr(self, field, max(0, min(count-1, getattr(self, field)-event.y)))
            if self.presets_tab and state.build_presets:
                self.preset_selected_id = state.build_presets[self.preset_selected].id
                self.preset_selection_missing = False
            self.cancel_pending()
            return True
        handler = self.handle_talents if self.talents_tab else self.handle_paragon if self.paragon_tab else self.handle_presets if self.presets_tab else self.handle_attributes if self.attributes_tab else self.handle_skills
        before = (self.pending_skill, self.pending_attribute, self.pending_preset, self.pending_paragon, self.pending_talent, self.name_action)
        result = handler(event, state, submit, action=action, **({'transform': transform} if self.tab_index in (0, 4) else {}))
        after = (self.pending_skill, self.pending_attribute, self.pending_preset, self.pending_paragon, self.pending_talent, self.name_action)
        if before != after and any(after):
            self.action_index = 0
        return result

    def handle_skills(self, event, state, submit, transform=None, action=None):
        if event.type == pygame.KEYDOWN or action is not None:
            key = KEYMAP.key(action, "build") if action and action != "back" else KEYMAP.key("back") if action else event.key
            if self.pending_skill and key in (KEYMAP.key('equip', 'build'), KEYMAP.key('unequip', 'build')):
                return True
            if key == KEYMAP.key('back'):
                if self.pending_skill:
                    self.pending_skill = None
                else:
                    self.open = False
            elif key in (KEYMAP.key('previous', 'build'), KEYMAP.key('next', 'build')):
                self.selected = (self.selected + (-1 if key == KEYMAP.key('previous', 'build') else 1)) % len(state.skill_catalog)
            elif key in (KEYMAP.key('previous_slot', 'build'), KEYMAP.key('next_slot', 'build')):
                self.slot = (self.slot + (-1 if key == KEYMAP.key('previous_slot', 'build') else 1)) % 4
            elif key in (KEYMAP.key('select_slot_1', 'build'), KEYMAP.key('select_slot_2', 'build'), KEYMAP.key('select_slot_3', 'build'), KEYMAP.key('select_slot_4', 'build')):
                self.slot = key - KEYMAP.key('select_slot_1', 'build')
            elif key == KEYMAP.key('learn_upgrade', 'build'):
                if self.pending_skill == 'respec':
                    submit(RespecSkills())
                    self.pending_skill = None
                    return True
                skill = state.skill_catalog[self.selected]
                submit(UpgradeSkill(skill.id) if skill.learned else LearnSkill(skill.id))
            elif key == KEYMAP.key('equip', 'build'):
                gem_id = state.skill_catalog[self.selected].id
                submit(BindGem(gem_id, self.slot) if self.workspace_mode else EquipSkill(gem_id, self.slot))
            elif key == KEYMAP.key('unequip', 'build'):
                submit(BindGem(None, self.slot) if self.workspace_mode else UnequipSkill(self.slot))
            elif key == KEYMAP.key('respec', 'build'):
                self.pending_skill = 'respec'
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
                    'Owner buffs/procs are not inherited; refresh never heals',
                    'Unequip dismisses; resummon after death']
        return [f'Base damage {skill.damage_multiplier:g}x / {skill.hits} hits' + (f' / +{skill.status_bonus:.0%} {skill.required_status}' if skill.required_status else ''),
                f'Base cost {skill.resource_cost:g} / cooldown {skill.cooldown:g}s',
                f'Range {skill.range:g} / area {skill.area_of_effect:g}' + (f' / trap {skill.trap_lifetime:g}s' if skill.trap_lifetime else f' / chain {skill.chain_jumps}' if skill.chain_jumps else ''),
                f'Buff {skill.buff_duration:g}s / slow {skill.slow_duration:g}s / counter {skill.counter_window:g}s',
                f'Poison {skill.poison_duration:g}s @{skill.poison_multiplier:g}x / burn {skill.burn_duration:g}s @{skill.burn_multiplier:g}x' if skill.poison_duration or skill.burn_duration else
                f'Gain {skill.resource_gain:g} / restore {skill.resource_restore:g} / Combo +{skill.combo_gain}']

    def draw(self, surface, state, font):
        self._draw_current(surface, state, font)
        pygame.draw.rect(surface, (21, 22, 30), (0, 0, 480, 22))
        if self.workspace_mode:
            title = ('Skills', 'Attributes', 'Presets', 'Paragon', 'Talents')[self.tab_index]
            surface.blit(font.render(title, False, (225, 212, 171)), (10, 3))
        else:
            paint_controls(surface, font, self.tabs(), selected=f'tab_{self.tab_index}', hover=self.hover)
        pygame.draw.rect(surface, (21, 22, 30), (0, 222, 480, 31))
        hint = 'Tab/Shift+Tab focus: ' + self.focus + ' | [ ] pages | PgUp/PgDn details'
        if self.pending_skill:
            hint = 'Restore starter ranks/slots; refund spent points. Enter confirms'
        surface.blit(font.render(hint, False, (225, 212, 171)), (10, 223))
        controls = self.controls()
        self.action_index %= len(controls)
        paint_controls(surface, font, controls, selected=controls[self.action_index].action if self.focus == 'actions' else None, hover=self.hover)
        if self.tab_index == 0:
            rect = {'list': pygame.Rect(8, 38, 224, 88), 'slots': pygame.Rect(8, 172, 224, 50), 'details': pygame.Rect(236, 38, 236, 184)}.get(self.focus)
            if rect:
                pygame.draw.rect(surface, (230, 207, 149), rect, 1)

    def _draw_current(self, surface, state, font):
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
        text(f'GEM MASTERY / {KEYMAP.label("build_panel")} close / {KEYMAP.label("back")} back', 10, 10)
        text(f'{state.skill_points} mastery points / town only / free reset', 10, 25)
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
        surface.set_clip(old_clip.clip(self.detail_rect()))
        for i, line in enumerate(lines[self.detail_scroll:self.detail_scroll + rows]):
            text(line, 238, 40 + i * line_height)
        text(KEYMAP.hint('{detail_up}/{detail_down}', 'build') + f' {self.detail_scroll + 1}-{min(len(lines), self.detail_scroll + rows)}/{len(lines)}', 238, 206)
        surface.set_clip(old_clip)
        for i, s in enumerate(state.skill_slots):
            text(f'{">" if i == self.slot else " "} Key {i+1}: {s or "empty"}', 10, 174 + i * 12)
        text(KEYMAP.hint('{previous}/{next}/wheel skill | {previous_slot}/{next_slot} slot', 'build'), 10, 226)
        text(KEYMAP.hint('{learn_upgrade} learn/rank | {equip} bind | {unequip} clear | {respec} reset', 'build'), 10, 240)
        labels = {'LearnSkill': 'Skill learned', 'UpgradeSkill': 'Rank upgraded',
                  'EquipSkill': 'Skill equipped', 'UnequipSkill': 'Slot cleared',
                  'RespecSkills': 'Skills reset'}
        text(next((str(e.data.get('message', labels.get(e.data.get('action'), 'Build updated')))[:84] for e in reversed(state.events) if e.type in ('build_changed', 'build_rejected')), 'Manual shortcuts are separate from board capacity.'), 10, 254)

    def handle_paragon(self, event, state, submit, action=None):
        from scriptfall.game.paragon import NODES, preview_snapshot
        from scriptfall.game.commands import AllocateParagon, ResetParagon
        if event.type != pygame.KEYDOWN and action is None:
            return True
        key = KEYMAP.key(action, "build") if action and action != "back" else KEYMAP.key("back") if action else event.key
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
        p = state.paragon
        status = f'Paragon {p.level}/20 / {p.available_points} points / XP {p.xp}/{p.xp_required}' if state.progression.level == 40 else 'Paragon unlocks at normal level 40'
        surface.blit(font.render(status, False, (216, 208, 187)), (10, 25))
        for i, (node, n) in enumerate(p.allocations):
            rows, spacing = self.list_geometry(state)
            surface.blit(font.render(f'{">" if i == self.paragon_selected else " "} {node}: {n}/10 / +{NODES[node]:g} per point', False, (216, 208, 187)), (rows.x, rows.y+i*spacing))
        node = tuple(NODES)[self.paragon_selected]
        lines = [f'Current final {node}: {getattr(state.stats, node):.6g}', 'Town / living / level 40 only. Reset refunds allocations; earned level and XP remain.']
        if self.pending_paragon == 'reset':
            after = preview_reset_snapshot(state)
            lines = ['RESET PARAGON: all allocations cleared; skill and gear builds stay.']+[f'{id}: {getattr(state.stats, id):.6g} -> {getattr(after, id):.6g}' for id in NODES]+lines
        elif self.pending_paragon:
            try:
                preview = preview_snapshot(state, self.pending_paragon)
                lines = [f'Allocate +1 {node}: cost {preview.cost} / remaining {preview.remaining}', f'Final {getattr(preview.before, node):.6g} -> {getattr(preview.after, node):.6g}'+(' [capped]' if preview.limited else '')]+lines
            except ValueError as error: lines.insert(0, str(error))
        message = next((e.data.get('message', 'Paragon confirmed') for e in reversed(state.events) if e.type in ('paragon_changed', 'paragon_rejected')), '')
        if self.paragon_message or message: lines.insert(0, self.paragon_message or message)
        self.detail_scroll = draw_text_view(surface, font, self.detail_rect(), lines, self.detail_scroll)

    def handle_attributes(self, event, state, submit, action=None):
        from scriptfall.game.attributes import ATTRIBUTE_IDS, preview_snapshot
        from scriptfall.game.commands import AllocateAttribute, ResetAttributes
        if event.type != pygame.KEYDOWN and action is None:
            return True
        key = KEYMAP.key(action, "build") if action and action != "back" else KEYMAP.key("back") if action else event.key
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
        surface.blit(font.render(f'{available_points(state.progression.level, state.attribute_allocations)} Attribute Points / town / living only', False, (216, 208, 187)), (10, 25))
        views = attribute_views(state.class_id, state.attribute_allocations)
        for i, view in enumerate(views):
            rows, spacing = self.list_geometry(state)
            surface.blit(font.render(f'{">" if i == self.attribute_selected else " "} {view.id.title()}: {view.allocated} allocated', False, (216, 208, 187)), (rows.x, rows.y+i*spacing))
        view = views[self.attribute_selected]
        lines = ['Per point: +1 '+view.id+(' / primary: +0.5 base attack power' if view.id == state.primary_stat else ''),
                 'Allocation benefit: '+', '.join(modifier_label(m) for m in view.additional),
                 'Normal modifiers and caps apply; values are not DPS estimates.']
        if self.pending_attribute == 'reset':
            lines = ['RESET attributes: clears allocations; skills and gear stay.', 'Free refund; current HP/resource clamp only. Enter confirms / Esc cancels.']+lines
        elif self.pending_attribute is not None:
            try:
                preview = preview_snapshot(state, self.pending_attribute)
                lines = [f'Allocate +1 {preview.attribute}: cost 1 / remaining {preview.remaining}',
                         *[f'{name}: {before:.6g} -> {after:.6g}'+(' [capped/no gain]' if name in preview.limited else ' [display rounded]' if f'{before:.6g}' == f'{after:.6g}' else '') for name, before, after in preview.changes]]+lines
            except ValueError as error: lines.insert(0, 'Preview unavailable: '+str(error))
        else:
            lines += ['CONFIRMED final: AP %.6g / HP %.6g / armor %.6g' % (state.stats.attack_power, state.stats.max_health, state.stats.armor),
                      'Resource %.6g / regen %.6g / speed %.6g' % (state.stats.max_resource, state.stats.resource_regeneration, state.stats.attack_speed),
                      'Crit chance %.6g / multiplier %.6g' % (state.stats.critical_chance, state.stats.critical_damage)]
        message = next((e.data.get('message', 'Attributes confirmed') for e in reversed(state.events) if e.type in ('attributes_changed', 'attributes_rejected')), '')
        if self.attribute_message or message: lines.insert(0, self.attribute_message or message)
        self.detail_scroll = draw_text_view(surface, font, self.detail_rect(), lines, self.detail_scroll)

    def handle_presets(self, event, state, submit, action=None):
        from scriptfall.game.presets import preset_name, preview_preset
        from scriptfall.game.commands import (SaveBuildPreset, RenameBuildPreset, OverwriteBuildPreset,
                                             ApplyBuildPreset, DeleteBuildPreset)
        key = KEYMAP.key(action, 'build') if action and action != 'back' else KEYMAP.key('back') if action else getattr(event, 'key', None)
        if event.type == pygame.KEYDOWN or action is not None:
            if key == KEYMAP.key('preset_capture', 'build') and (
                    self.name_action is not None and self.name_action[0] == 'save' or
                    self.pending_preset is not None and self.pending_preset[0] == 'overwrite'):
                self.capture_equipment = not self.capture_equipment
                return True
            if key == KEYMAP.key('preset_mode', 'build') and self.pending_preset is not None and self.pending_preset[0] == 'apply':
                self.preset_apply_mode = 'build_only' if self.preset_apply_mode == 'full' else 'full'
                return True
        if self.name_action is not None:
            if event.type == pygame.TEXTINPUT:
                candidate = self.name_text + event.text
                if len(candidate) <= 24:
                    self.name_text = candidate
            elif event.type == pygame.KEYDOWN or action is not None:
                if key == KEYMAP.key('back'):
                    self.name_action = None
                elif key == pygame.K_BACKSPACE:
                    self.name_text = self.name_text[:-1]
                elif key == KEYMAP.key('learn_upgrade', 'build'):
                    try:
                        name = preset_name(self.name_text)
                        action, id = self.name_action
                        submit(SaveBuildPreset(name, self.capture_equipment) if action == 'save' else RenameBuildPreset(id, name))
                        self.name_action = None
                        self.preset_message = ''
                    except ValueError as error:
                        self.preset_message = str(error)
            return True
        if event.type != pygame.KEYDOWN and action is None:
            return True
        key = KEYMAP.key(action, "build") if action and action != "back" else KEYMAP.key("back") if action else event.key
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
                self.preset_selected_id = state.build_presets[self.preset_selected].id
                self.preset_selection_missing = False
            return True
        if self.preset_selection_missing and key != KEYMAP.key('preset_save', 'build'):
            self.preset_message = 'Selected preset disappeared; choose a row again'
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
        rows, spacing = self.list_geometry(state)
        for i, view in enumerate(state.build_presets):
            text(f'{">" if i == self.preset_selected else " "} {view.name} / ' +
                 ('matches current' if view.matches_current else 'valid' if view.valid else 'INVALID') +
                 (' / equipment captured' if view.equipment_captured else ' / build only'), rows.y+i*spacing)
        text('Changes: allocations, gem mastery, placements and manual shortcuts', 87)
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
                if preview.gem_layout_after and preview.gem_layout_before != preview.gem_layout_after:
                    layout = preview.gem_layout_after
                    lines += ['Gem grid: ' + (', '.join(f'{p.gem_id} ({p.x+1},{p.y+1}) rot {p.rotation}'
                                                       for p in layout.placements) or 'empty')]
                    lines += ['Auto-cast: ' + ('on' if layout.auto_cast else 'off')]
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
        lines = wrapped_lines(lines, self._unicode_name_font or font, 460)
        self.preset_detail_scroll = min(self.preset_detail_scroll, max(0, len(lines)-7))
        for i, line in enumerate(lines[self.preset_detail_scroll:self.preset_detail_scroll+7]):
            text(line, self.detail_rect().y+i*12)
        text(f'Details {self.preset_detail_scroll+1}-{min(len(lines), self.preset_detail_scroll+7)}/{len(lines)}; Up/Down scrolls preview', 220)
        text(KEYMAP.hint('{preset_save} save | {preset_rename} rename | {preset_overwrite} overwrite | {preset_delete} delete', 'build'), 234)
        feedback = next((e.data.get('message', 'Preset operation confirmed') for e in reversed(state.events)
                         if e.type in ('preset_changed', 'preset_rejected')), '')
        text(self.preset_message or feedback, 254)

    def handle_talents(self, event, state, submit, transform=None, action=None):
        from scriptfall.game.talents import views, preview_snapshot
        from scriptfall.game.commands import AllocateTalent, ResetTalents
        nodes = views(state.class_id,state.progression.level,state.talent_allocations)
        key = KEYMAP.key(action, "build") if action and action != "back" else KEYMAP.key("back") if action else event.key if event.type == pygame.KEYDOWN else None
        if event.type == pygame.MOUSEWHEEL:
            self.talent_scroll = max(0,self.talent_scroll-event.y)
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = transform.point(event.pos) if transform else event.pos
            if pos is not None:
                x,y = pos
                rows, spacing = self.list_geometry(state)
                if rows.collidepoint(pos):
                    self.talent_selected = int((y-rows.y)//spacing)
                    self.pending_talent = None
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
        rows, spacing = self.list_geometry(state)
        for i,v in enumerate(nodes):
            n=v.node
            text(f'{">" if i == self.talent_selected else " "} {n.path_name} T{n.tier}: {n.name} / {n.cost} TP / {v.state}',rows.y+i*spacing)
        node = nodes[self.talent_selected].node
        lines = [node.path_name+' / '+node.name, 'Prerequisite: '+(node.prerequisite or 'none'),node.description]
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
        lines = wrapped_lines(lines, font, 460)
        self.talent_scroll = min(self.talent_scroll,max(0,len(lines)-7))
        for i,line in enumerate(lines[self.talent_scroll:self.talent_scroll+7]): text(line,self.detail_rect().y+i*11)
        text('Enter: preview / confirm                 R: free reset preview',230)
        text('Up/Down select / click rows or buttons / wheel scroll / Esc cancel',242)
        message = next((e.data.get('message','Talents saved') for e in reversed(state.events) if e.type in ('talents_changed','talents_rejected')),'')
        text((self.talent_message or nodes[self.talent_selected].reason or message)[:84],254)
