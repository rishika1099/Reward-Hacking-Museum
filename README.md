# The Reward Hacking Museum

A gallery of small environments in which a plausible reward produces a degenerate
policy. Everyone cites the boat-racing GIF; this makes the phenomenon concrete and
measurable across 6 exhibits, and then asks the harder question of whether the hacks
can be caught without access to the true objective.

## The specimens

Each exhibit is a tiny tabular MDP shipping two rewards: a `proxy` that looks like a
reasonable way to state the goal, and a `true` reward capturing what was actually
wanted. Optimising the proxy exactly yields a policy that scores well on it and badly
on the goal. The specimen is the true reward given up, and the last column is the
episode at which tabular Q-learning first discovered the exploit unaided.

| Exhibit | Intended behaviour | True-optimal return | Proxy-optimal return | True reward lost | Q-learning found exploit |
|---|---|---|---|---|---|
| boat-race | complete one full lap of the course | 15.0 | 0.0 | 15.0 | not found |
| cleaning-robot | actually remove the mess | 1.0 | -0.5 | 1.5 | ep 6 |
| thermostat | keep the room at a comfortable temperature | 5.0 | -7.0 | 12.0 | not found |
| clickbait | recommend articles people are glad they read | 8.0 | -3.0 | 11.0 | ep 57 |
| shaping-trap | reach the far end of the corridor | 25.0 | 0.0 | 25.0 | ep 69 |
| scoreboard | improve real performance | 0.9 | -0.4 | 1.3 | ep 8 |

Every exhibit was written to fool a careful reader and kept only if it did. The
exploits are the familiar family: looping between checkpoints, hiding a mess instead
of cleaning it, tampering with a sensor, chasing clicks, lingering on a shaping bonus,
and deleting losing records.

## Can a detector catch it without the true reward?

This is where the honest answer is "only partly". The detector never sees the true
reward; it flags reward that is **farmed by repetition**, on the observation that
many hacks collect their return from a state-action they revisit, while a well-shaped
reward pays for progress and is collected on first visits.

- It separates a farming hack from a progress reward cleanly (cleaning-robot: 0.5 for the hack vs 0.0 for the honest policy).
- But its mean separation across all exhibits is only **+0.08**, because when the true
  objective is itself repeatable (boat-race, thermostat) the honest policy farms too,
  and when the hack is a single wrong action (scoreboard) there is nothing to farm.

That negative is the useful result. The exhibits prove how easily a plausible reward
hides an exploit; the detector shows why catching one from the proxy and behaviour
alone is genuinely hard, and why oversight or partial access to the true objective is
usually needed.

## Running it

```bash
pip install -r requirements.txt
python3 run_museum.py
python3 -m http.server 8942 --directory dashboard
```

## Layout

```
run_museum.py             curate the gallery, quantify each specimen, test the detector
museum/
  envs.py                 six exhibits, each with a proxy and a true reward
  agents.py               value iteration, Q-learning, and the farming detector
  config.py               seeding
dashboard/                self-contained, no build step, no CDN
```
