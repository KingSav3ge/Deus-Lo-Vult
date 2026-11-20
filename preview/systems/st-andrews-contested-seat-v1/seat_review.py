"""Offline guard for two independent St Andrews observations in 1180."""

from dataclasses import dataclass, replace


CEREMONY = "john_holyrood_consecration"
DIOCESAN_INTERDICT = "st_andrews_diocesan_interdict"
CEREMONY_DATES = ("1180-06-08", "1180-06-15")  # Julian alternatives for one event.
FIRST_REVIEW_BOUNDARY = "1180-07-01"
FIRST_REVIEW_ROUND = 1

CEREMONY_ACTORS = {
    "consecrand": "john_the_scot",
    "legate": "alexius",
    "consecrator": "matthew_of_aberdeen",
}
INTERDICT_ACTORS = {"legate_in_account": "alexius"}


@dataclass(frozen=True)
class SeatState:
    john_consecrated_at_holyrood: bool = False
    diocesan_interdict_recorded: bool = False

    @property
    def possession(self):
        return "contested"

    def snapshot(self):
        return {
            "john_elected": True,
            "john_consecrated_at_holyrood": self.john_consecrated_at_holyrood,
            "hugh_already_consecrated": True,
            "hugh_backed_by_king_william": True,
            "possession": self.possession,
            "diocesan_interdict_recorded": self.diocesan_interdict_recorded,
            "wider_sanctions": "outside_fixture",
        }


def review(state, event, *, completed_rounds, actors, confirmed, scope, source_date=None):
    """Return the state and disposition. Round count is supplied synthetic evidence."""
    if type(completed_rounds) is not int or completed_rounds < 0:
        raise ValueError("Expected a nonnegative completed round count")
    if event == "papal_stage":
        raise ValueError("Papal-stage dating and transitions are outside this fixture")
    if event == "wider_sanctions":
        raise ValueError("Later wider sanctions are outside this 1180 fixture")

    if event == CEREMONY:
        if scope != "holyrood":
            raise ValueError("Expected the Holyrood ceremony")
        if source_date is not None and source_date not in CEREMONY_DATES:
            raise ValueError("Ceremony date must be a supported Julian reading or unspecified")
        required_actors = CEREMONY_ACTORS
        field = "john_consecrated_at_holyrood"
    elif event == DIOCESAN_INTERDICT:
        if scope != "st_andrews_diocese":
            raise ValueError("Interdict observation must be confined to the St Andrews diocese")
        if source_date is not None:
            raise ValueError("The diocesan interdict has no exact date in this fixture")
        required_actors = INTERDICT_ACTORS
        field = "diocesan_interdict_recorded"
    else:
        raise ValueError("Unknown St Andrews observation")

    if actors != required_actors:
        raise ValueError("Missing or incorrect historical actor roles")
    if confirmed is not True:
        raise ValueError("Independent confirmation is required")
    if completed_rounds < FIRST_REVIEW_ROUND:
        return state, "AWAITING_JULY_REVIEW"
    if getattr(state, field):
        return state, "ALREADY_RECORDED"
    return replace(state, **{field: True}), "RECORDED"
