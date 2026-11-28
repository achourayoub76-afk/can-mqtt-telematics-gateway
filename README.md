# CAN2Cloud - CAN-IoT gateway for automotive telematics (simulated)

`ecu_simulator.py` -> simulated CAN bus -> `gateway.py` (DBC decoding) -> MQTT (Mosquitto)
-> Telegraf -> InfluxDB -> Grafana

## Run
1. `docker compose up -d`
2. `python -m venv .venv` then activate it, then `pip install -r requirements.txt`
3. Terminal A: `python gateway.py`
4. Terminal B: `python ecu_simulator.py`
5. Grafana: http://localhost:3000 (admin / admin), data source "InfluxDB" is preconfigured.

## Grafana Flux queries
Speed:
    from(bucket: "vehicle")
      |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
      |> filter(fn: (r) => r._measurement == "vehicle" and r._field == "Speed")

RPM: same query with r._field == "RPM"
Coolant temperature: same query with r._field == "CoolantTemp"

## Check MQTT
`docker exec -it mosquitto mosquitto_sub -t "vehicle/#" -v`
