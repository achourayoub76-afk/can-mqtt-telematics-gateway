"""Shared simulated-bus settings.

The python-can 'virtual' interface only works inside ONE process, so we use
'udp_multicast' instead: it simulates a CAN bus over UDP and lets two
separate scripts (ECU + gateway) talk to each other on the same machine.
"""
import can

DBC_FILE = "vehicle.dbc"


def open_bus() -> can.BusABC:
    return can.Bus(
        interface="udp_multicast",
        channel="239.74.163.2",
        port=43113,
    )
