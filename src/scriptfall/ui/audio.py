"""Optional event-driven sound. No mixer callback ever reaches simulation."""
import pygame
from scriptfall.game.dungeon.themes import DUNGEON_THEMES


class Audio:
    def __init__(self, assets, preferences, enabled=True):
        self.assets, self.preferences = assets, preferences
        self.enabled = enabled and bool(pygame.mixer.get_init())
        if self.enabled:
            from scriptfall.ui.assets import AssetError
            try:
                for name in self.assets.manifest.get('sounds', {}):
                    self.assets.path('sounds', name)
            except AssetError:
                import logging
                logging.getLogger('scriptfall.host').warning('Optional audio assets unavailable; audio disabled')
                self.enabled = False
        self.track = None
        self.music = None
        self.played = 0
        if self.enabled:
            pygame.mixer.set_num_channels(16)
            pygame.mixer.set_reserved(1)
            self.music = pygame.mixer.Channel(0)

    def configure(self, preferences):
        self.preferences = preferences
        if self.music:
            self.music.set_volume(preferences.master_volume * preferences.music_volume)
        if pygame.mixer.get_init() and preferences.master_volume == 0:
            for index in range(1, 16):
                pygame.mixer.Channel(index).stop()

    def play(self, name, category='effects'):
        volume = self.preferences.master_volume * getattr(self.preferences, category + '_volume')
        if not self.enabled or volume <= 0:
            return
        sound = self.assets.sound(name)
        channel = pygame.mixer.find_channel()
        if sound and channel:
            channel.set_volume(volume)
            channel.play(sound)
            self.played += 1

    def ambience(self, state, paused=False):
        if not self.enabled:
            return
        theme = DUNGEON_THEMES[state.dungeon_theme].asset_theme if state.dungeon_theme else 'town'
        track = 'boss_music' if any(e.is_boss and e.alive for e in state.enemies) else theme
        if track != self.track:
            self.music.play(self.assets.sound(track), loops=-1, fade_ms=150)
            self.track = track
        self.music.set_volume(self.preferences.master_volume * self.preferences.music_volume)
        if paused:
            self.music.pause()
        else:
            self.music.unpause()

    def event(self, event):
        names = {'player_damaged': 'hurt', 'enemy_damaged': 'critical' if event.data.get('critical') else 'explosion' if event.data.get('damage_type') == 'fire' else 'melee',
                 'enemy_died': 'death', 'boss_ability': 'boss', 'item_picked_up': 'pickup',
                 'item_equipped': 'equip', 'item_unequipped': 'equip', 'level_up': 'pickup',
                 'poison_applied': 'cast', 'trap_triggered': 'explosion', 'combo_finisher': 'critical',
                 'flow_changed': 'cast', 'counter_triggered': 'melee', 'chest_opened': 'menu', 'shrine_activated': 'cast'}
        if event.type == 'skill_cast':
            skill = event.data['skill_id']
            name = 'arrow' if skill in ('basic_shot', 'multishot', 'rain_of_arrows') else 'melee' if skill in ('slash', 'whirlwind', 'charge') else 'cast'
            self.play(name)
        elif event.type in names:
            self.play(names[event.type], 'ui' if event.type.startswith('item_') else 'effects')
