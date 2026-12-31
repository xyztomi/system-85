"""In-memory lifecycle model. No installer, filesystem or transport dependencies."""
from dataclasses import dataclass, replace

# Process-local permission from offline_suite, never inherited through the environment.
probes_passed: bool = False


@dataclass(frozen=True)
class Profile:
    device_id: str | None
    sku: str | None
    model: str | None
    firmware: str | None
    lens: str | None
    memory: bytes | None
    region: str | None = None
    lens_firmware: str | None = None


# Fictional marker for replay only. No camera bytes or installation authority.
GX85 = Profile("virtual-001", "DMC-GX85KGCS", "DMC-GX85", "1.3", "H-X015", b"sim-13")


@dataclass(frozen=True)
class Card:
    theme: int | None = None
    read_only: bool = False
    corrupt: bool = False
    empty: bool = False
    full: bool = False

    def __post_init__(self):
        if self.empty and self.corrupt:
            raise ValueError("Empty storage cannot contain damaged settings")
        if self.theme is not None and (
            self.empty or self.corrupt or type(self.theme) is not int or self.theme not in range(5)
        ):
            raise ValueError("Expected readable settings with theme 0 through 4")


Action = str | Card


@dataclass(frozen=True)
class State:
    profile: Profile
    card: Card | None
    preparation: str = "prepared"
    interface: str = "off"
    connected: bool = True
    theme: int | None = None


@dataclass(frozen=True)
class Step:
    action: Action
    result: str
    state: State


def _advance(state: State, action: Action) -> Step:
    card = state.card
    if action == "disconnect":
        return Step(action, "disconnected", replace(state, connected=False))
    if action == "reconnect":
        return Step(action, "connected", replace(state, connected=True))
    if not state.connected and action in ("edit", "close"):
        return Step(action, "offline", state)
    if state.interface == "off":
        if isinstance(action, Card):
            return Step(action, "replaced", replace(state, card=action))
        if action == "remove" and card is not None:
            return Step(action, "removed", replace(state, card=None))
        if action == "start":
            if state.preparation != "prepared":
                return Step(action, "unknown", replace(state, interface="unknown"))
            if card is None or card.empty:
                reason = "missing" if card is None else "empty"
                return Step(action, reason, replace(state, interface="stock"))
            if card.corrupt:
                return Step(action, "corrupt", replace(state, interface="shooting", theme=4))
            theme = 4 if card.theme is None else card.theme
            return Step(action, "started", replace(state, interface="shooting", theme=theme))
    elif action == "shutdown":
        return Step(action, "stopped", replace(state, interface="off", theme=None))
    elif action == "edit" and state.interface == "shooting":
        return Step(action, "edited", replace(state, interface="menu", theme=1))
    elif action == "close" and state.interface == "menu" and card is not None:
        if card.read_only:
            return Step(action, "read-only", replace(state, interface="shooting"))
        if card.full:
            return Step(action, "full", replace(state, interface="shooting"))
        saved = replace(card, theme=state.theme, corrupt=False)
        return Step(action, "saved", replace(state, interface="shooting", card=saved))
    return Step(action, "refused", state)


def require_isolation():
    if not probes_passed:
        raise RuntimeError("Lifecycle requires offline probes")


def replay(card: Card | None, actions: tuple[Action, ...], *,
           preparation: str = "prepared", profile: Profile | None = GX85) -> list[Step]:
    """Start powered off. A Card action swaps storage, edit selects theme 1."""
    require_isolation()
    if type(profile) is not Profile or type(profile.memory) is not bytes or profile != GX85:
        raise ValueError("Missing or unsupported virtual camera profile")
    if preparation not in ("prepared", "unknown"):
        raise ValueError("Unsupported preparation state")
    state = State(profile, card, preparation)
    trace = [Step("initial", "ready", state)]
    for action in actions:
        trace.append(_advance(trace[-1].state, action))
    return trace
