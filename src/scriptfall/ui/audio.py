"""Optional event-driven sound. No mixer callback ever reaches simulation."""
import pygame
from scriptfall.game.dungeon.themes import DUNGEON_THEMES
from scriptfall.game.skills import SKILLS


class Audio:
    """Keep optional asset/device failures outside the host's game loop.

    A bad clip is muted once, leaving other sounds usable. A failed mixer is
    disabled for this host session; no render/update retries a broken device.
    """
    def __init__(self, assets, preferences, enabled=True):
        self.assets, self.preferences = assets, preferences
        self.enabled = False
        self.track = None
        self.music = None
        self.channels = ()
        self.played = 0
        self.failed_sounds = set()
        if not enabled:
            return
        try:
            if not pygame.mixer.get_init():
                return
            pygame.mixer.set_num_channels(16)
            pygame.mixer.set_reserved(1)
            self.music = pygame.mixer.Channel(0)
            self.channels = tuple(pygame.mixer.Channel(index) for index in range(1, 16))
            self.enabled = True
        except pygame.error as error:
            self._disable(error)

    def _disable(self, error):
        import logging
        logging.getLogger('scriptfall.host').warning(
            'Optional audio device unavailable; continuing silently: %s', error)
        self.enabled = False
        self.music = None
        self.channels = ()
        self.track = None

    def _ready(self):
        if not self.enabled:
            return False
        if not pygame.mixer.get_init():
            self._disable('mixer closed')
            return False
        return True

    def _sound(self, name):
        from scriptfall.ui.assets import AssetError
        if name in self.failed_sounds:
            return None
        try:
            return self.assets.sound(name)
        except (AssetError, pygame.error, OSError) as error:
            import logging
            logging.getLogger('scriptfall.host').warning(
                'Optional audio clip %s unavailable; this clip is muted: %s', name, error)
            self.failed_sounds.add(name)
            return None

    def configure(self, preferences):
        self.preferences = preferences
        if not self._ready():
            return
        try:
            self.music.set_volume(preferences.master_volume * preferences.music_volume)
            if preferences.master_volume == 0:
                for channel in self.channels:
                    channel.stop()
        except pygame.error as error:
            self._disable(error)

    def play(self, name, category='effects') -> bool:
        volume = self.preferences.master_volume * getattr(self.preferences, category + '_volume')
        if volume <= 0 or not self._ready():
            return False
        sound = self._sound(name)
        if sound is None:
            return False
        try:
            # find_channel() can return explicitly reserved channels. Keep the
            # ambience channel outside the effects pool even when it is idle.
            channel = next((channel for channel in self.channels if not channel.get_busy()), None)
            if channel is not None:
                channel.set_volume(volume)
                channel.play(sound)
                self.played += 1
                return True
        except pygame.error as error:
            self._disable(error)
        return False

    def ambience(self, state, paused=False):
        if not self._ready():
            return
        theme = DUNGEON_THEMES[state.dungeon_theme].asset_theme if state.dungeon_theme else 'town'
        track = 'boss_music' if any(e.is_boss and e.alive for e in state.enemies) else theme
        try:
            if track != self.track:
                sound = self._sound(track)
                # Never carry town/boss music into another scene when its own
                # ambient clip is unavailable. Effects remain independent.
                if sound is None:
                    self.music.stop()
                else:
                    self.music.play(sound, loops=-1, fade_ms=150)
                self.track = track
            self.music.set_volume(self.preferences.master_volume * self.preferences.music_volume)
            if paused:
                self.music.pause()
            else:
                self.music.unpause()
        except pygame.error as error:
            self._disable(error)

    def event(self, event) -> bool:
        if event.type == 'run_failed':
            # Dungeon death can return to town in the same rendered frame.
            # Its outcome cue survives scene cleanup; voluntary retreat is quiet.
            return self.play('death') if not event.data.get('reason') else False
        names = {'player_damaged': 'hurt', 'enemy_damaged': 'critical' if event.data.get('critical') else 'explosion' if event.data.get('damage_type') == 'fire' else 'melee',
                 'enemy_died': 'death', 'boss_ability': 'boss', 'item_picked_up': 'pickup',
                 'item_equipped': 'equip', 'item_unequipped': 'equip', 'level_up': 'pickup',
                 'poison_applied': 'cast', 'trap_triggered': 'explosion', 'combo_finisher': 'critical',
                 'flow_changed': 'cast', 'counter_triggered': 'melee', 'chest_opened': 'menu', 'shrine_activated': 'cast'}
        if event.type == 'skill_cast':
            skill = event.data['skill_id']
            definition = SKILLS.get(skill)
            tags = definition.tags if definition else ()
            name = 'melee' if 'melee' in tags else 'arrow' if 'physical' in tags and 'ranged' in tags else 'cast'
            return self.play(name)
        elif event.type in names:
            return self.play(names[event.type], 'ui' if event.type.startswith('item_') else 'effects')
        return False
