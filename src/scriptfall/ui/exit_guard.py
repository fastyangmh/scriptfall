"""Dirty-buffer decisions shared by all normal host exit requests."""
from scriptfall.ui.release import Menu


class ExitGuard:
    def __init__(self, editor):
        self.editor = editor
        self.action = None
        self.menu = None

    def request(self, action):
        if self.action is not None:
            return False
        if not self.editor.dirty:
            return True
        self.action = action
        self.menu = Menu('Unsaved Python changes', ('Save', 'Discard', 'Cancel'))
        return False

    def choose(self, choice):
        if choice in ('Cancel', 'Back'):
            self.action = self.menu = None
            return None
        if choice not in ('Save', 'Discard'):
            return None
        if choice == 'Save':
            try:
                self.editor.save()
            except (OSError, ValueError) as error:
                self.menu = Menu('Script save failed; buffer retained', ('Save', 'Discard', 'Cancel'),
                                 (str(error),))
                return None
        action = self.action
        self.action = self.menu = None
        return action
