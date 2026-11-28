"""Step 10: measure message rate, loss and CAN -> MQTT latency.

Run while gateway.py and ecu_simulator.py are both running:
    python measure.py          (30 s test by default)
    python measure.py 60       (custom duration in seconds)

How it works: this script listens to the simulated CAN bus AND subscribes
to the MQTT topics. Each CAN frame is decoded and timestamped on arrival,
then matched with the identical MQTT message published by the gateway.
Latency = MQTT arrival time - CAN arrival time (same machine, same clock).
"""
import json
import statistics
import sys
import threading
import time
from collections import Counter

import cantools
import paho.mqtt.client as mqtt

from common import DBC_FILE, open_bus

DURATION = int(sys.argv[1]) if len(sys.argv) > 1 else 30

lock = threading.Lock()
pending = {}            # key -> CAN arrival time
latencies_ms = []
can_count = Counter()
mqtt_count = Counter()
stop = threading.Event()


def make_key(name, signals):
    return (name.lower(), tuple(sorted((k, float(v)) for k, v in signals.items())))


def can_listener(db):
    bus = open_bus()
    while not stop.is_set():
        msg = bus.recv(timeout=0.5)
        if msg is None:
            continue
        now = time.time()
        try:
            decoded = db.decode_message(msg.arbitration_id, msg.data)
            name = db.get_message_by_frame_id(msg.arbitration_id).name
        except (KeyError, ValueError):
            continue
        with lock:
            pending[make_key(name, decoded)] = now
            can_count[name.lower()] += 1
    bus.shutdown()


def on_message(client, userdata, msg):
    now = time.time()
    name = msg.topic.split("/")[-1]
    try:
        key = make_key(name, json.loads(msg.payload))
    except ValueError:
        return
    with lock:
        mqtt_count[name] += 1
        t_can = pending.pop(key, None)
        if t_can is not None:
            latencies_ms.append((now - t_can) * 1000)


def main():
    db = cantools.database.load_file(DBC_FILE)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_message = on_message
    client.connect("localhost", 1883)
    client.subscribe("vehicle/#")
    client.loop_start()

    threading.Thread(target=can_listener, args=(db,), daemon=True).start()

    print(f"Measuring for {DURATION} s ... (keep gateway.py and ecu_simulator.py running)")
    time.sleep(DURATION)
    stop.set()
    time.sleep(1)
    client.loop_stop()
    client.disconnect()

    total_can = sum(can_count.values())
    total_mqtt = sum(mqtt_count.values())
    print("\n===== RESULTS =====")
    print(f"Duration              : {DURATION} s")
    for name in sorted(can_count):
        print(f"{name:<22}: CAN {can_count[name]:>5} frames | MQTT {mqtt_count[name]:>5} msgs "
              f"| {mqtt_count[name] / DURATION:.1f} msg/s")
    print(f"Total CAN frames      : {total_can}")
    print(f"Total MQTT messages   : {total_mqtt}")
    if total_can:
        loss = max(0.0, (1 - total_mqtt / total_can) * 100)
        print(f"Loss                  : {loss:.2f} %")
    if latencies_ms:
        s = sorted(latencies_ms)
        p95 = s[int(len(s) * 0.95) - 1]
        print(f"Matched messages      : {len(s)}")
        print(f"Latency mean / median : {statistics.mean(s):.2f} / {statistics.median(s):.2f} ms")
        print(f"Latency p95 / max     : {p95:.2f} / {s[-1]:.2f} ms")
    else:
        print("No matched messages: are gateway.py and ecu_simulator.py running?")


if __name__ == "__main__":
    main()
