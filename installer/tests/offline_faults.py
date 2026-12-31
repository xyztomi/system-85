"""Bounded synthetic scenarios, loaded only after offline isolation probes."""
from dataclasses import replace
import hashlib
import os
from pathlib import Path
import random
import sys
import unittest

from virtual_camera import Action, Card, replay, require_isolation

ACTIONS: dict[str, Action] = {
    "S": "start", "E": "edit", "C": "close", "P": "shutdown",
    "D": "disconnect", "R": "reconnect", "X": "close\x00", "M": "remove",
    "W": Card(), "F": Card(full=True), "B": Card(corrupt=True), "L": Card(read_only=True),
}
COVERAGE = {"off", "shooting", "menu", "stock", "offline", "refused", "saved",
            "full", "read-only", "corrupt", "missing"}
DEFAULT = 32
STRESS = 4096
LIMIT = 48


def generate(seed: int) -> str:
    rng = random.Random(seed)
    chunks = ("SEC", "SEP", "PS", "E", "C", "DEC", "RC", "X", "PB", "PF", "PL", "PM", "PW")
    return "".join(rng.choice(chunks) for _ in range(16))


def scenarios(args: list[str]):
    if not args or args == ["stress"]:
        for seed in range(STRESS if args else DEFAULT):
            yield seed, generate(seed)
        return
    if len(args) in (1, 2) and args[0].isascii() and args[0].isdigit() and len(args[0]) <= 4:
        seed = int(args[0])
        trace = args[1] if len(args) == 2 else generate(seed)
        if seed < STRESS and 0 < len(trace) <= LIMIT and set(trace) <= ACTIONS.keys():
            yield seed, trace
            return
    raise ValueError("Expected --faults [stress | seed [trace]] within campaign bounds")


def violation(trace: str, seen: set[str]) -> str | None:
    try:
        steps = replay(Card(), tuple(ACTIONS[token] for token in trace))
    except Exception:
        return "replay-error"
    if len(steps) != len(trace) + 1:
        return "incomplete-trace"
    for token, previous, step in zip(trace, steps, steps[1:]):
        before, after = previous.state, step.state
        card = before.card
        if step.action != ACTIONS[token] or after.preparation != "prepared" or after.profile != before.profile:
            return "identity"
        if token in "DR":
            expected = "connected" if token == "R" else "disconnected"
            if step.result != expected or after != replace(before, connected=token == "R"):
                return "connection"
        elif token in "EC" and not before.connected:
            if step.result != "offline" or after != before:
                return "offline-command"
        elif token == "C" and before.interface == "menu" and card is not None:
            if card.full or card.read_only:
                expected = "full" if card.full else "read-only"
                if step.result != expected or after.card != card:
                    return "blocked-write"
            elif step.result != "saved" or after.card != Card(theme=1):
                return "lost-save"
            if after != replace(before, interface="shooting", card=after.card):
                return "close"
        elif token == "E" and before.interface == "shooting":
            if step.result != "edited" or after != replace(before, interface="menu", theme=1):
                return "edit"
        elif token == "P" and before.interface != "off":
            if step.result != "stopped" or after != replace(before, interface="off", theme=None):
                return "shutdown"
        elif token == "S" and before.interface == "off":
            theme = None if card is None else (4 if card.theme is None else card.theme)
            expected = "missing" if card is None else ("corrupt" if card.corrupt else "started")
            boot = replace(before, interface="stock" if card is None else "shooting", theme=theme)
            if step.result != expected or after != boot:
                return "restart"
        elif before.interface == "off" and (token in "WFBL" or (token == "M" and card is not None)):
            replacement = ACTIONS[token] if token != "M" else None
            expected = "removed" if token == "M" else "replaced"
            if step.result != expected or after != replace(before, card=replacement):
                return "storage"
        elif step.result != "refused" or after != before:
            return "unsafe-refusal"
        seen.update((after.interface, step.result))
    return None


def minimize(trace: str, failure: str) -> str:
    index = 0
    while index < len(trace):
        shorter = trace[:index] + trace[index + 1:]
        if violation(shorter, set()) == failure:
            trace, index = shorter, 0
        else:
            index += 1
    return trace


class SeededFaults(unittest.TestCase):
    def test_campaign(self):
        require_isolation()
        args = sys.argv[3:] if sys.argv[2:3] == ["--faults"] else []
        seen: set[str] = set()
        count = 0
        failure = None
        host = os.uname()
        source = hashlib.sha256()
        for name in ("offline_faults.py", "virtual_camera.py"):
            source.update(Path(__file__).with_name(name).read_bytes())
        print(f"Campaign source={source.hexdigest()} Python {sys.version.split()[0]} "
              f"Darwin {host.release} {host.machine}", flush=True)
        for seed, trace in scenarios(args):
            count += 1
            failure = violation(trace, seen)
            if failure:
                print(f"Fault {seed} {trace} failure={failure} minimal={minimize(trace, failure)}", flush=True)
                break
        uncovered = ",".join(sorted(COVERAGE - seen)) or "none"
        print(f"Faults scenarios={count} failures={int(bool(failure))} uncovered={uncovered}", flush=True)
        self.assertIsNone(failure)
        if not args or args == ["stress"]:
            self.assertEqual(count, STRESS if args else DEFAULT)
            self.assertEqual(uncovered, "none")

    def test_lost_save_regression(self):
        require_isolation()
        self.assertIsNone(violation("SEC", set()))
