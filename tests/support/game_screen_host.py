"""Reusable setup and drivers for game screen host tests."""


def capture_panels(monkeypatch):
    from scriptfall.ui import app
    captured = {}
    for name in ('ItemPanel', 'BuildPanel', 'SettingsPanel', 'WorldInfoPanel', 'DungeonEventPanel', 'GameScreen'):
        original = getattr(app, name)
        def construct(*args, _name=name, _original=original, **kwargs):
            instance = _original(*args, **kwargs)
            captured[_name] = instance
            return instance
        monkeypatch.setattr(app, name, construct)
    return captured


def capture_commands(monkeypatch, game):
    submitted = []
    original = game.commands.submit
    def submit(command):
        submitted.append(command)
        return original(command)
    monkeypatch.setattr(game.commands, 'submit', submit)
    return submitted
