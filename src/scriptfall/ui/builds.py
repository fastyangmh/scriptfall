"""Factual skill inspection; input submits the same commands as Python."""
from dataclasses import dataclass
import pygame
from scriptfall.game.commands import LearnSkill, UpgradeSkill, EquipSkill, UnequipSkill, RespecSkills
from scriptfall.ui.items import modifier_label


@dataclass
class BuildPanel:
    open: bool = False
    selected: int = 0
    slot: int = 0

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
                    self.selected = min(len(state.skill_catalog) - 1, int((y - 40) // 12))
                elif 174 <= y < 222:
                    self.slot = int((y - 174) // 12)
        return True

    @staticmethod
    def facts(skill):
        if skill.category == 'passive':
            return [modifier_label(m) for m in skill.passive_modifiers]
        return [f'Damage: {skill.damage:g} + {skill.damage_multiplier:g} x attack',
                f'Cost {skill.resource_cost:g} / cooldown {skill.cooldown:g}s',
                f'Range {skill.range:g} / area {skill.area_of_effect:g}',
                f'Buff {skill.buff_duration:g}s / slow {skill.slow_duration:g}s']

    def draw(self, surface, state, font):
        surface.fill((21, 22, 30))
        def text(message, x, y, color=(216, 208, 187)):
            surface.blit(font.render(message, False, color), (x, y))
        text(f'SKILLS / {state.skill_points} points / F6 close', 10, 10)
        text('Build changes and free respec require town', 10, 25)
        for i, skill in enumerate(state.skill_catalog):
            label = f'{">" if i == self.selected else " "} {skill.name} R{skill.rank} {skill.category}'
            text(label, 10, 40 + 12 * i)
        skill = state.skill_catalog[self.selected]
        text(f'Level {skill.unlock_level} / max rank {skill.definition.max_rank}', 238, 40)
        for i, fact in enumerate(self.facts(skill.definition)):
            text(fact, 238, 54 + i * 12)
        text('Next rank (1 point):' if skill.next_rank else 'Maximum rank', 238, 110)
        for i, fact in enumerate(self.facts(skill.next_rank) if skill.next_rank else []):
            text(fact, 238, 124 + i * 12)
        for i, s in enumerate(state.skill_slots):
            text(f'{">" if i == self.slot else " "} Slot {i+1}: {s or "empty"}', 10, 174 + i * 12)
        text('Up/Down skill / Left/Right or 1-4 slot', 10, 226)
        text('Enter learn/upgrade / E equip / U unequip / R respec', 10, 240)
        labels = {'LearnSkill': 'Skill learned', 'UpgradeSkill': 'Rank upgraded',
                  'EquipSkill': 'Skill equipped', 'UnequipSkill': 'Slot cleared',
                  'RespecSkills': 'Skills reset'}
        text(next((str(e.data.get('message', labels.get(e.data.get('action'), 'Build updated')))[:84] for e in reversed(state.events) if e.type in ('build_changed', 'build_rejected')), 'Active and passive skills share all four slots'), 10, 254)
