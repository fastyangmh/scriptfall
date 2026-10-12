"""An optional corrupt clip or lost mixer must not stop rendering or gameplay."""
from dataclasses import replace
import json
import shutil

import pygame
import pytest

from scriptfall.game.simulation import Simulation
from scriptfall.game.events import EventBuffer
from scriptfall.persistence.mappers import Preferences
from scriptfall.ui.assets import Assets
from scriptfall.ui.audio import Audio
from scriptfall.ui.presentation import Presentation


@pytest.fixture
def mixer(monkeypatch):
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    pygame.mixer.init(frequency=22050, size=-16, channels=1)
    yield
    pygame.mixer.quit()


@pytest.mark.parametrize('broken', ['missing', 'corrupt'])
def test_one_bad_sound_is_muted_once_and_valid_effects_still_play(mixer, tmp_path, caplog, broken):
    original = Assets()
    shutil.copyfile(original.path('sounds', 'pickup'), tmp_path/'good.wav')
    if broken == 'corrupt':
        (tmp_path/'bad.wav').write_bytes(b'this is not a wave file')
    (tmp_path/'manifest.json').write_text(json.dumps({
        'clips': {}, 'sounds': {'cast': 'bad.wav', 'pickup': 'good.wav', 'town': 'bad.wav'}}))
    audio = Audio(Assets(tmp_path), Preferences(master_volume=1))
    state = Simulation(start='town').snapshot()
    for _ in range(3):
        audio.play('cast')
        audio.ambience(state)
    audio.play('pickup', 'ui')
    assert audio.enabled and audio.played == 1
    assert audio.failed_sounds == {'cast', 'town'}
    assert not audio.music.get_busy()
    assert len([record for record in caplog.records if 'this clip is muted' in record.message]) == 2


def test_missing_scene_music_stops_previous_track_but_preserves_effects(mixer):
    assets = Assets()
    audio = Audio(assets, Preferences(master_volume=1))
    state = Simulation(start='town').snapshot()
    audio.ambience(state)
    assert audio.music.get_busy() and audio.track == 'town'
    assets.manifest['sounds'].pop('ashen_catacombs')
    audio.ambience(replace(state, dungeon_theme='ashen_catacombs'))
    assert audio.enabled and not audio.music.get_busy()
    audio.play('pickup')
    assert audio.played == 1


def test_mixer_closed_after_startup_leaves_presentation_read_only_and_silent(mixer):
    game = Simulation(start='town')
    presentation = Presentation(audio=True)
    state, rng = game.snapshot(), game.rng.getstate()
    presentation.update(state)
    pygame.mixer.quit()
    presentation.configure(Preferences(master_volume=0))
    presentation.audio.play('cast')
    presentation.update(state)
    assert not presentation.audio.enabled
    assert game.snapshot() == state and game.rng.getstate() == rng


@pytest.mark.parametrize('operation', ['set_num_channels', 'set_reserved', 'Channel'])
def test_channel_setup_failure_disables_optional_audio(mixer, monkeypatch, operation):
    def unavailable(*args, **kwargs):
        raise pygame.error('device disappeared')
    monkeypatch.setattr(pygame.mixer, operation, unavailable)
    audio = Audio(Assets(), Preferences())
    assert not audio.enabled
    audio.play('cast')
    audio.configure(Preferences())
    audio.ambience(Simulation(start='town').snapshot())


class FailingChannel:
    def __init__(self, operation):
        self.operation = operation

    def __getattr__(self, name):
        def call(*args, **kwargs):
            if name == self.operation:
                raise pygame.error('device disappeared during '+name)
        return call


@pytest.mark.parametrize('operation,entry', [
    ('play', 'effect'), ('set_volume', 'effect'),
    ('play', 'ambience'), ('set_volume', 'ambience'),
    ('pause', 'ambience'), ('unpause', 'ambience'), ('stop', 'ambience'),
    ('set_volume', 'configure'), ('stop', 'configure'),
])
def test_playback_and_settings_device_failures_are_contained(mixer, monkeypatch, operation, entry):
    audio = Audio(Assets(), Preferences())
    channel = FailingChannel(operation)
    audio.music = channel
    audio.channels = (channel,)
    if entry == 'effect':
        audio.play('cast')
    elif entry == 'configure':
        audio.configure(Preferences(master_volume=0))
    else:
        if operation == 'stop':
            audio.failed_sounds.add('town')
        audio.ambience(Simulation(start='town').snapshot(), paused=operation == 'pause')
    assert not audio.enabled and audio.music is None
    audio.play('cast')
    audio.ambience(Simulation(start='town').snapshot())


def test_channel_state_failure_and_full_pool_are_safe(mixer):
    audio = Audio(Assets(), Preferences())
    sound = audio.assets.sound('cast')
    for channel in audio.channels:
        channel.play(sound, loops=-1)
    audio.play('cast')
    assert audio.enabled and audio.played == 0
    assert not audio.music.get_busy()
    audio.channels = (FailingChannel('get_busy'),)
    audio.play('cast')
    assert not audio.enabled and audio.played == 0


def test_effects_never_occupy_idle_ambience_channel(mixer):
    audio = Audio(Assets(), Preferences(master_volume=1, music_volume=0))
    audio.play('cast')
    assert audio.played == 1 and not audio.music.get_busy()
    assert any(channel.get_busy() for channel in audio.channels)
    audio.ambience(Simulation(start='town').snapshot(), paused=True)
    assert audio.music.get_volume() == 0
    assert any(channel.get_volume() > 0 for channel in audio.channels if channel.get_busy())


def test_explicit_no_audio_never_inspects_or_changes_mixer(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail('--no-audio touched the mixer')
    for name in ('get_init', 'set_num_channels', 'set_reserved', 'Channel', 'find_channel'):
        monkeypatch.setattr(pygame.mixer, name, forbidden)
    audio = Audio(Assets(), Preferences(), enabled=False)
    audio.configure(Preferences(master_volume=0))
    audio.play('cast')
    audio.ambience(Simulation(start='town').snapshot())
    assert not audio.enabled and audio.played == 0


@pytest.mark.parametrize('skill,clip', [('jab', 'melee'), ('knight_strike', 'melee'),
    ('fury_strike', 'melee'), ('assassin_cut', 'melee'), ('aimed_shot', 'arrow'),
    ('prepared_dart', 'arrow'), ('basic_shot', 'arrow'), ('spirit_bolt', 'cast'), ('ice_lance', 'cast')])
def test_skill_cues_follow_current_combat_role_in_all_classes(mixer, monkeypatch, skill, clip):
    audio = Audio(Assets(), Preferences())
    sounds = []
    monkeypatch.setattr(audio, 'play', lambda name, category='effects': sounds.append(name) or True)
    assert audio.event(EventBuffer().emit('skill_cast', 0, 0, skill_id=skill))
    assert sounds == [clip]


def test_non_audio_events_do_not_exhaust_combat_sound_budget(mixer):
    game = Simulation(start='town')
    state = game.snapshot()
    events = EventBuffer()
    for _ in range(12):
        events.emit('command_rejected', 0, 0, message='not an audio cue')
    for _ in range(12):
        events.emit('item_picked_up', 0, 0, 'item')
    scene = Presentation(audio=True)
    scene.update(replace(state, events=events.views()))
    assert scene.audio.played == 8
    scene.update(replace(state, events=events.views()))
    assert scene.audio.played == 8
