"""Release host resources independently, preserving cleanup error chains."""
from contextlib import ExitStack

import pygame
from scriptfall.ui.host_state import host_scope


class HostLifecycle:
    """Track partially assembled windows and the current session after restarts."""
    def __init__(self, session, logger):
        self.session = session
        self.logger = logger
        self.programming_window = None
        self.scope = ExitStack()

    def bind(self, host):
        self.scope.enter_context(host_scope(host))

    def __enter__(self):
        return self

    def __exit__(self, *_):
        try:
            close_host(application=self.session.application, simulation=self.session.simulation,
                       runtime=self.session.runtime, programming_window=self.programming_window,
                       logger=self.logger)
        finally:
            self.scope.close()


def _close_application(application, logger):
    if not application.close():
        if application.invalidated:
            logger.info('Removed character session closed without recreating its save')
        else:
            logger.error('Shutdown save failed; previous committed save retained')


def close_host(*, application, simulation, runtime, programming_window, logger):
    """Attempt every cleanup, including final persistence after a window failure."""
    with ExitStack() as cleanup:
        cleanup.callback(pygame.quit)
        if application is not None:
            cleanup.callback(_close_application, application, logger)
        if programming_window is not None:
            cleanup.callback(programming_window.shutdown, application)
        if runtime is not None:
            cleanup.callback(runtime.stop)
        if simulation is not None:
            cleanup.callback(simulation.evade.clear_window)
