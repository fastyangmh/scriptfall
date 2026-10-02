"""Factual skill inspection; input submits the same commands as Python."""
from dataclasses import dataclass
from textwrap import wrap
from scriptfall.ui.bindings import KEYMAP
import pygame
from scriptfall.game.commands import LearnSkill, UpgradeSkill, EquipSkill, UnequipSkill, RespecSkills
from scriptfall.ui.items import modifier_label


@dataclass
class BuildPanel:
    open: bool = False
    selected: int = 0
    slot: int = 0
    scroll: int = 0

    attributes_tab: bool = False
    attribute_selected: int = 0
    pending_attribute: str | None = None
    attribute_message: str = ""

    def handle(self, event, state, submit, transform=None):
        if KEYMAP.matches(event, 'build_panel'):
            self.pending_attribute = None
            self.open = not self.open
            return True
        if not self.open:
            return False
        if event.type == pygame.KEYDOWN and event.key == KEYMAP.key("attributes", "build"):
            self.attributes_tab = not self.attributes_tab
            self.pending_attribute = None
            return True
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
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = transform.point(event.pos) if transform else event.pos
            if pos is not None:
                x, y = pos
                if 40 <= y < 124 and x < 230:
                    self.selected = min(len(state.skill_catalog) - 1, self.scroll + int((y - 40) // 12))
                elif 174 <= y < 222:
                    self.slot = int((y - 174) // 12)
        return True

    @staticmethod
    def facts(skill):
        if skill.category == 'passive':
            return [modifier_label(m) for m in skill.passive_modifiers] + (wrap(skill.description, 38) if skill.passive_hook else [])
        return [f'Base damage {skill.damage_multiplier:g}x / {skill.hits} hits' + (f' / +{skill.status_bonus:.0%} {skill.required_status}' if skill.required_status else ''),
                f'Base cost {skill.resource_cost:g} / cooldown {skill.cooldown:g}s',
                f'Range {skill.range:g} / area {skill.area_of_effect:g}' + (f' / trap {skill.trap_lifetime:g}s' if skill.trap_lifetime else f' / chain {skill.chain_jumps}' if skill.chain_jumps else ''),
                f'Buff {skill.buff_duration:g}s / slow {skill.slow_duration:g}s / counter {skill.counter_window:g}s',
                f'Poison {skill.poison_duration:g}s @{skill.poison_multiplier:g}x / burn {skill.burn_duration:g}s @{skill.burn_multiplier:g}x' if skill.poison_duration or skill.burn_duration else
                f'Gain {skill.resource_gain:g} / restore {skill.resource_restore:g} / Combo +{skill.combo_gain}']

    def draw(self, surface, state, font):
        if self.attributes_tab:
            self.draw_attributes(surface, state, font)
            return
        surface.fill((21, 22, 30))
        def text(message, x, y, color=(216, 208, 187)):
            surface.blit(font.render(message, False, color), (x, y))
        text(f'SKILLS / {state.skill_points} points / {KEYMAP.label("build_panel")} close / {KEYMAP.label("back")} back', 10, 10)
        text('Town only / Tab: Attributes / free skill respec', 10, 25)
        self.selected = min(self.selected, len(state.skill_catalog) - 1)
        self.scroll = max(0, min(self.scroll, self.selected))
        if self.selected >= self.scroll + 7:
            self.scroll = self.selected - 6
        for i, skill in enumerate(state.skill_catalog[self.scroll:self.scroll + 7], self.scroll):
            label = f'{">" if i == self.selected else " "} {skill.name} R{skill.rank} {skill.category}'
            text(label, 10, 40 + 12 * (i - self.scroll))
        text(f'Rows {self.scroll+1}-{min(len(state.skill_catalog), self.scroll+7)} / {len(state.skill_catalog)}', 10, 134)
        mechanic = f'Combo Points {state.combo_points}/{state.max_combo_points}' if state.max_combo_points else f'Flow {state.flow}/{state.max_flow} / {state.flow_remaining:.1f}s' if state.max_flow else ''
        text(mechanic, 10, 148)
        skill = state.skill_catalog[self.selected]
        cost = ('upgrade 1pt' if skill.next_rank else 'max rank') if skill.learned else 'learn 1pt'
        text(f'Lv {skill.unlock_level} / max {skill.definition.max_rank} / {cost}', 238, 40)
        for i, fact in enumerate(self.facts(skill.definition)):
            text(fact, 238, 54 + i * 12)
        for i, line in enumerate(wrap('Tags: ' + ', '.join(skill.tags), 38)[:2]):
            text(line, 238, 128 + i * 12)
        if skill.category == 'active':
            effective = skill.effective_definition
            text(f'Now cost {effective.resource_cost:g} / CD {skill.effective_cooldown:.2f}s' if effective else
                 skill.preview_reason, 238, 146, (153, 217, 198))
            text(f'Remaining {skill.remaining_cooldown:.2f}s / target effects extra', 238, 158)
        text('Next rank base:' if skill.next_rank else 'Maximum rank', 238, 170)
        for i, fact in enumerate(self.facts(skill.next_rank) if skill.next_rank else []):
            text(fact, 238, 182 + i * 12)
        for i, s in enumerate(state.skill_slots):
            text(f'{">" if i == self.slot else " "} Slot {i+1}: {s or "empty"}', 10, 174 + i * 12)
        text(KEYMAP.hint('{previous}/{next} skill | {previous_slot}/{next_slot} slot', 'build'), 10, 226)
        text(KEYMAP.hint('{learn_upgrade} learn/upgrade | {equip} equip | {unequip} off | {respec} respec', 'build'), 10, 240)
        labels = {'LearnSkill': 'Skill learned', 'UpgradeSkill': 'Rank upgraded',
                  'EquipSkill': 'Skill equipped', 'UnequipSkill': 'Slot cleared',
                  'RespecSkills': 'Skills reset'}
        text(next((str(e.data.get('message', labels.get(e.data.get('action'), 'Build updated')))[:84] for e in reversed(state.events) if e.type in ('build_changed', 'build_rejected')), 'Active and passive skills share all four slots'), 10, 254)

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
        text(f'ATTRIBUTES / {available_points(state.progression.level, state.attribute_allocations)} points / Tab: Skills', 10)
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
