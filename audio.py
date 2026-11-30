"""Procedurally synthesized, asset-free sound effects."""

from __future__ import annotations

import array
import math
import random

import pygame


class Audio:
    def __init__(self):
        self.enabled = False
        self.muted = False
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.enabled = True
            for name in ("shot", "rocket", "tesla", "explosion", "brrrt", "groan", "click"):
                self.sounds[name] = self._synthesize(name)
        except pygame.error:
            self.enabled = False

    def _synthesize(self, name: str) -> pygame.mixer.Sound:
        sample_rate = 22050
        durations = {"shot": 0.075, "rocket": 0.18, "tesla": 0.12, "explosion": 0.34,
                 "brrrt": 8.0, "groan": 0.38, "click": 0.045}
        duration = durations[name]
        samples = array.array("h")
        for index in range(int(sample_rate * duration)):
            t = index / sample_rate
            progress = t / duration
            envelope = (1 - progress) ** (1.6 if name not in ("brrrt", "groan") else 0.65)
            noise = random.uniform(-1, 1)
            if name in ("shot", "brrrt", "explosion", "rocket"):
                frequency = {"shot": 125, "brrrt": 83, "explosion": 62, "rocket": 110}[name]
                value = math.sin(math.tau * frequency * t) * 0.65 + noise * (0.9 if name != "shot" else 0.42)
                if name == "brrrt":
                    value *= 0.35 + (0.65 if int(t * 25) % 2 == 0 else 0.18)
            elif name == "groan":
                value = math.sin(math.tau * (85 - 34 * progress) * t) * 0.7 + noise * 0.15
            elif name == "tesla":
                value = math.sin(math.tau * (850 + 450 * noise) * t) * 0.7 + noise * 0.3
            else:
                value = math.sin(math.tau * (1050 - 480 * progress) * t) * 0.8
            samples.append(int(max(-1, min(1, value * envelope)) * 32767))
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def set_muted(self, muted: bool) -> None:
        self.muted = muted
        if self.muted:
            pygame.mixer.stop()

    def toggle_mute(self) -> bool:
        self.set_muted(not self.muted)
        return self.muted

    def play(self, name: str, volume: float = 0.45) -> None:
        if self.enabled and not self.muted and name in self.sounds:
            self.sounds[name].set_volume(volume)
            self.sounds[name].play()