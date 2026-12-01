import random

from config import (CHECK_INTERVAL, LINGER_MAX, LINGER_MIN, REACTION_DELAY_MAX, REACTION_DELAY_MIN,
                    TYPING_DELAY_MAX, TYPING_DELAY_MIN, TYPING_MAX_SECONDS)

HESITATION_CHANCE = 0.03


def reaction_delay():
    return random.uniform(REACTION_DELAY_MIN, REACTION_DELAY_MAX)


def poll_interval():
    return CHECK_INTERVAL * random.uniform(0.7, 1.3)


def linger():
    return random.uniform(LINGER_MIN, LINGER_MAX)


def char_delays(text):
    delays = []
    for char in text:
        delay = random.uniform(TYPING_DELAY_MIN, TYPING_DELAY_MAX)
        if char == " ":
            delay += random.uniform(0, 0.12)
            if random.random() < HESITATION_CHANCE:
                delay += random.uniform(0.8, 2)
        elif char in ",;:":
            delay += random.uniform(0.2, 0.5)
        elif char in ".!?\n":
            delay += random.uniform(0.4, 1)
        delays.append(delay)
    total = sum(delays)
    if total > TYPING_MAX_SECONDS:
        delays = [d * TYPING_MAX_SECONDS / total for d in delays]
    return delays
