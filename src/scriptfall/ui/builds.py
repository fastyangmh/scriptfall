"""Factual skill inspection; input submits the same commands as Python."""
from dataclasses import dataclass
from textwrap import wrap
import pygame
from scriptfall.game.commands import LearnSkill, UpgradeSkill, EquipSkill, UnequipSkill, RespecSkills
from scriptfall.ui.items import modifier_label


@dataclass
class BuildPanel:
    open: bool = False
    selected: int = 0
    slot: int = 0
    scroll: int = 0

    def handle(self, event, state, submit, transform=None):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_F6:
            self.open = not self.open
            return True
        if not self.open:
            return False
        if event.type == pygame.KEYDOWN:
            key = event.key
            if key == pygame.K_ESCAPE:
                self.open = False
            elif key in (pygame.K_UP, pygame.K_DOWN):
                self.selected = (self.selected + (-1 if key == pygame.K_UP else 1)) % len(state.skill_catalog)
            elif key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.slot = (self.slot + (-1 if key == pygame.K_LEFT else 1)) % 4
            elif key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                self.slot = key - pygame.K_1
            elif key == pygame.K_RETURN:
                skill = state.skill_catalog[self.selected]
                submit(UpgradeSkill(skill.id) if skill.learned else LearnSkill(skill.id))
            elif key == pygame.K_e:
                submit(EquipSkill(state.skill_catalog[self.selected].id, self.slot))
            elif key == pygame.K_u:
                submit(UnequipSkill(self.slot))
            elif key == pygame.K_r:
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
        return [f'Damage {skill.damage_multiplier:g}x / {skill.hits} hits' + (f' / +{skill.status_bonus:.0%} {skill.required_status}' if skill.required_status else ''),
                f'Cost {skill.resource_cost:g} / cooldown {skill.cooldown:g}s',
                f'Range {skill.range:g} / area {skill.area_of_effect:g}' + (f' / trap {skill.trap_lifetime:g}s' if skill.trap_lifetime else f' / chain {skill.chain_jumps}' if skill.chain_jumps else ''),
                f'Buff {skill.buff_duration:g}s / slow {skill.slow_duration:g}s / counter {skill.counter_window:g}s',
                f'Poison {skill.poison_duration:g}s @{skill.poison_multiplier:g}x / burn {skill.burn_duration:g}s @{skill.burn_multiplier:g}x' if skill.poison_duration or skill.burn_duration else
                f'Gain {skill.resource_gain:g} / restore {skill.resource_restore:g} / Combo +{skill.combo_gain}']

    def draw(self, surface, state, font):
        surface.fill((21, 22, 30))
        def text(message, x, y, color=(216, 208, 187)):
            surface.blit(font.render(message, False, color), (x, y))
        text(f'SKILLS / {state.skill_points} points / F6 close', 10, 10)
        text('Build changes and free respec require town', 10, 25)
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
        text('Next rank (1 point):' if skill.next_rank else 'Maximum rank', 238, 156)
        for i, fact in enumerate(self.facts(skill.next_rank) if skill.next_rank else []):
            text(fact, 238, 170 + i * 12)
        for i, s in enumerate(state.skill_slots):
            text(f'{">" if i == self.slot else " "} Slot {i+1}: {s or "empty"}', 10, 174 + i * 12)
        text('Up/Down skill / Left/Right or 1-4 slot', 10, 226)
        text('Enter learn/upgrade / E equip / U unequip / R respec', 10, 240)
        labels = {'LearnSkill': 'Skill learned', 'UpgradeSkill': 'Rank upgraded',
                  'EquipSkill': 'Skill equipped', 'UnequipSkill': 'Slot cleared',
                  'RespecSkills': 'Skills reset'}
        text(next((str(e.data.get('message', labels.get(e.data.get('action'), 'Build updated')))[:84] for e in reversed(state.events) if e.type in ('build_changed', 'build_rejected')), 'Active and passive skills share all four slots'), 10, 254)
