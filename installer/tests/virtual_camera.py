"""In-memory lifecycle model. No installer, filesystem or transport dependencies."""
from dataclasses import dataclass, replace

# Process-local permission from offline_suite, never inherited through the environment.
probes_passed: bool = False


@dataclass(frozen=True)
class Card:
    theme: int | None = None
    read_only: bool = False
    corrupt: bool = False
    empty: bool = False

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
    card: Card | None
    preparation: str = "prepared"
    interface: str = "off"
    theme: int | None = None


@dataclass(frozen=True)
class Step:
    action: Action
    result: str
    state: State


def _advance(state: State, action: Action) -> Step:
    card = state.card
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
        return Step(action, "stopped", State(card, state.preparation))
    elif action == "edit" and state.interface == "shooting":
        return Step(action, "edited", replace(state, interface="menu", theme=1))
    elif action == "close" and state.interface == "menu" and card is not None:
        if card.read_only:
            return Step(action, "read-only", replace(state, interface="shooting"))
        saved = replace(card, theme=state.theme, corrupt=False)
        return Step(action, "saved", replace(state, interface="shooting", card=saved))
    return Step(action, "refused", state)


def require_isolation():
    if not probes_passed:
        raise RuntimeError("Lifecycle requires offline probes")


def replay(card: Card | None, actions: tuple[Action, ...], *, preparation: str = "prepared") -> list[Step]:
    """Start powered off. A Card action swaps storage, edit selects theme 1."""
    require_isolation()
    if preparation not in ("prepared", "unknown"):
        raise ValueError("Unsupported preparation state")
    state = State(card, preparation)
    trace = [Step("initial", "ready", state)]
    for action in actions:
        trace.append(_advance(trace[-1].state, action))
    return trace
