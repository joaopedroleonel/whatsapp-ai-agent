import random

CHECK_INTERVAL = 2
REACTION_DELAY = (2, 10)
LINGER = (2, 5)
KEY_DELAY = (0.25, 0.6)
TYPING_DELAY = (0.12, 0.25)
TYPING_MAX_SECONDS = 60
HESITATION_CHANCE = 0.03


def reaction_delay():
    return random.uniform(*REACTION_DELAY)


def poll_interval():
    return CHECK_INTERVAL * random.uniform(0.7, 1.3)


def linger():
    return random.uniform(*LINGER)


def key_delay():
    return random.uniform(*KEY_DELAY)


def char_delays(text):
    delays = []
    for char in text:
        delay = random.uniform(*TYPING_DELAY)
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
