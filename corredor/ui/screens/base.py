"""Common screen interface used by the App state machine."""

import pygame


class Screen:
    """One full window state. The App forwards events and frames to it."""

    def __init__(self, app):
        self.app = app

    @property
    def sim(self):
        return self.app.sim

    def handle(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.click(event.pos)
        elif event.type == pygame.KEYDOWN:
            self.key(event.key)

    def click(self, pos):
        pass

    def key(self, key):
        pass

    def update(self, dt):
        pass

    def draw(self, surface):
        raise NotImplementedError
