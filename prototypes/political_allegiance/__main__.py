"""Replay fixture-only events offline, emitting canonical JSON to stdout."""
import argparse
from pathlib import Path
from .model import apply_event, decode_json, dumps, loads


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', type=Path, required=True)
    parser.add_argument('--events', type=Path, required=True)
    args = parser.parse_args()
    state = loads(args.state.read_bytes())
    events = decode_json(args.events.read_bytes())
    if type(events) is not list:
        parser.error('events must be an array')
    for event in events:
        state = apply_event(state, event)
    print(dumps(state), end='')


if __name__ == '__main__':
    main()
