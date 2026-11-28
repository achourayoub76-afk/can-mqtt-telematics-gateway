"""Gateway: CAN bus -> DBC decoding -> MQTT (JSON)."""
import json
import time

import cantools
import paho.mqtt.client as mqtt

from common import DBC_FILE, open_bus

MQTT_HOST = "localhost"
MQTT_PORT = 1883
TOPIC_PREFIX = "vehicle"


def main():
    db = cantools.database.load_file(DBC_FILE)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.connect(MQTT_HOST, MQTT_PORT)
    client.loop_start()

    bus = open_bus()
    print("Gateway started: CAN -> MQTT (Ctrl+C to stop)")

    try:
        for msg in bus:
            try:
                decoded = db.decode_message(msg.arbitration_id, msg.data)
                name = db.get_message_by_frame_id(msg.arbitration_id).name
            except (KeyError, ValueError):
                continue  # unknown ID or malformed frame

            payload = {k: float(v) for k, v in decoded.items()}
            topic = f"{TOPIC_PREFIX}/{name.lower()}"
            client.publish(topic, json.dumps(payload), qos=0)
            print(f"{time.strftime('%H:%M:%S')} {topic} {payload}")
    except KeyboardInterrupt:
        pass
    finally:
        bus.shutdown()
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
