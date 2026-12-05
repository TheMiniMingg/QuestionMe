"""Merge the two feeds into one ordered event stream."""
import heapq


def merged(events_a, events_b):
    """Events from both feeds in time order. Each event carries `recv_ns`, the local
    clock of the server that received it."""
    return heapq.merge(events_a, events_b, key=lambda e: e["recv_ns"])
