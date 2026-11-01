"""Intentionally unavailable until exact installed M2EX APIs are qualified."""


class NativeAdapterBlocked(RuntimeError):
    pass


def apply_native_effects(state):
    raise NativeAdapterBlocked(
        'Native adapter blocked: installed API bindings, diplomacy/AI behavior, '
        'save/load and event timing are unverified. Offline state is not a game save.')
