"""Virtual ECU: sends VehicleSpeed and EngineData frames at 10 Hz."""
import math
import random
import time

import can
import cantools

from common import DBC_FILE, open_bus

PERIOD = 0.1  # 10 Hz


def main():
    db = cantools.database.load_file(DBC_FILE)
    speed_msg = db.get_message_by_name("VehicleSpeed")
    engine_msg = db.get_message_by_name("EngineData")

    bus = open_bus()
    t0 = time.time()
    temp = 20.0
    print("ECU simulator started (Ctrl+C to stop)")

    try:
        while True:
            t = time.time() - t0

            # Speed oscillates between 0 and 120 km/h (60 s cycle)
            speed = 60 + 60 * math.sin(2 * math.pi * t / 60 - math.pi / 2)
            # RPM follows speed + a little noise
            rpm = 800 + speed * 30 + random.uniform(-40, 40)
            # Coolant warms up slowly toward 95 degC
            temp += (95 - temp) * 0.002

            bus.send(can.Message(
                arbitration_id=speed_msg.frame_id,
                data=speed_msg.encode({"Speed": round(speed, 2)}),
                is_extended_id=False,
            ))
            bus.send(can.Message(
                arbitration_id=engine_msg.frame_id,
                data=engine_msg.encode({
                    "RPM": int(rpm),
                    "CoolantTemp": round(temp),
                }),
                is_extended_id=False,
            ))
            time.sleep(PERIOD)
    except KeyboardInterrupt:
        pass
    finally:
        bus.shutdown()


if __name__ == "__main__":
    main()
