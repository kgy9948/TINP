"""Registry of the map compose functions (2026-12-16 map redesign). maps_small*.py / maps_medium*.py / maps_large.py
decorate each compose function with @design("<key>"); arena2.py looks them up by key."""
COMPOSE = {}


def design(key):
    def deco(fn):
        assert key not in COMPOSE, f"map {key} composed twice"
        COMPOSE[key] = fn
        return fn
    return deco
