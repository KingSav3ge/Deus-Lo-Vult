"""Pure Novgorod preview ledger for explicitly observed completed global rounds."""

from dataclasses import asdict, dataclass
import json
import re


SCHEMA = "dlva-novgorod-complete-round-ledger/1"
CALENDAR = "april-14-1180-julian-preview"


@dataclass(frozen=True)
class Gates:
    death_ready: bool
    invitation_ready: bool
    seating_ready: bool
    civic_ready: bool = False

    def __post_init__(self):
        if any(type(value) is not bool for value in self.values()):
            raise ValueError("Every preview gate must be a boolean")

    def values(self):
        return self.death_ready, self.invitation_ready, self.seating_ready, self.civic_ready


@dataclass(frozen=True)
class CompletedRound:
    campaign_id: str
    number: int
    whole_round_complete: bool
    free_control_returned: bool
    gates: Gates


@dataclass(frozen=True)
class Event:
    campaign_id: str
    event_id: str
    observed_round: int
    historical_day: str | None

    @property
    def delivery_key(self):
        return self.campaign_id, self.event_id


@dataclass(frozen=True)
class Ledger:
    campaign_id: str
    round_gates: tuple[Gates, ...]
    events: tuple[Event, ...]

    @property
    def completed_round(self):
        return len(self.round_gates)


@dataclass(frozen=True)
class Rule:
    event_id: str
    earliest_round: int | None
    historical_day: str | None


# Order is causal. The invitation has no independently dated threshold.
RULES = (
    Rule("mstislav_death", 1, "1180-06-14"),
    Rule("novgorod_invitation_to_svyatoslav_for_son", None, None),
    Rule("vladimir_seating", 2, "1180-08-17"),
)
CIVIC = Rule("novgorod_posadnik_zavid_to_mikhalko", None, None)


def start(campaign_id):
    """Create an empty preview. Opening the scene does not complete a round."""
    if type(campaign_id) is not str or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}", campaign_id) is None:
        raise ValueError("An explicit preview campaign ID is required")
    return Ledger(campaign_id, (), ())


def _eligible_events(campaign_id, number, gates, already_recorded):
    recorded_ids = {event.event_id for event in already_recorded}
    events = []
    princely_gates = gates.death_ready, gates.invitation_ready, gates.seating_ready
    for rule, ready in zip(RULES, princely_gates, strict=True):
        if rule.event_id in recorded_ids:
            continue
        if not ready or (rule.earliest_round is not None and number < rule.earliest_round):
            break
        events.append(Event(campaign_id, rule.event_id, number, rule.historical_day))
    if gates.civic_ready and CIVIC.event_id not in recorded_ids:
        events.append(Event(campaign_id, CIVIC.event_id, number, CIVIC.historical_day))
    return tuple(events)


def observe(ledger, observation):
    """Return the next immutable ledger and only its newly recorded events."""
    if type(observation) is not CompletedRound or type(observation.gates) is not Gates:
        raise ValueError("An explicit completed-round observation and gate snapshot are required")
    if observation.campaign_id != ledger.campaign_id:
        raise ValueError("Observation belongs to a different campaign")
    number = observation.number
    if type(number) is not int or number < 1:
        raise ValueError("A completed played-round number must be a positive integer")
    if observation.whole_round_complete is not True or observation.free_control_returned is not True:
        raise ValueError("Whole-round completion and return of control are required")
    if number <= ledger.completed_round:
        if ledger.round_gates[number - 1] != observation.gates:
            raise ValueError("Replay conflicts with the recorded round gates")
        return ledger, ()
    if number != ledger.completed_round + 1:
        raise ValueError("Missing intervening completed round")
    events = _eligible_events(ledger.campaign_id, number, observation.gates, ledger.events)
    return Ledger(ledger.campaign_id, ledger.round_gates + (observation.gates,), ledger.events + events), events


def _json(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def save(ledger):
    """Encode a deterministic offline checkpoint of round gates and recorded events."""
    return _json({
        "schema": SCHEMA,
        "calendar": CALENDAR,
        "campaign_id": ledger.campaign_id,
        "completed_round": ledger.completed_round,
        "round_gates": [list(gates.values()) for gates in ledger.round_gates],
        "events": [asdict(event) for event in ledger.events],
    })


def _unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate checkpoint key: " + key)
        result[key] = value
    return result


def restore(raw, *, expected_campaign_id):
    """Replay persisted gate decisions for validation and return state without delivery."""
    ledger = start(expected_campaign_id)
    if type(raw) is not bytes:
        raise ValueError("Checkpoint must be UTF-8 bytes")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    if (type(data) is not dict
            or data.keys() != {"schema", "calendar", "campaign_id", "completed_round", "round_gates", "events"}
            or data["schema"] != SCHEMA or data["calendar"] != CALENDAR):
        raise ValueError("Wrong preview checkpoint schema or calendar")
    if data["campaign_id"] != ledger.campaign_id:
        raise ValueError("Checkpoint belongs to a different campaign")
    rounds = data["round_gates"]
    if type(rounds) is not list or type(data["completed_round"]) is not int or data["completed_round"] != len(rounds):
        raise ValueError("Checkpoint round count differs from its recorded gates")

    snapshots = []
    events = []
    for number, values in enumerate(rounds, start=1):
        if type(values) is not list or len(values) != 4:
            raise ValueError("Malformed checkpoint gate snapshot")
        gates = Gates(*values)
        snapshots.append(gates)
        events.extend(_eligible_events(ledger.campaign_id, number, gates, events))
    if _json(data["events"]) != _json([asdict(event) for event in events]):
        raise ValueError("Checkpoint events differ from replayed gate history")
    return Ledger(ledger.campaign_id, tuple(snapshots), tuple(events))
