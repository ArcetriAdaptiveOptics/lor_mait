"""25 Nov 2026 (log 20261125 §4): start the IDS3010 measurement after the power cycle (it was found in "system idle",
measurement disabled, environment unit returning a frozen value). Calls com.attocube.ids.system.startMeasurement and
polls the mode until "measurement running" (timeout 300 s); prints contrast of channel 1 and the environment values.
usage: python ids_start.py"""
import json, socket, time, datetime as dt
H = "192.168.34.116"
def call(m, *p):
    body = json.dumps({"jsonrpc": "2.0", "method": m, "params": list(p), "id": 1}).encode()
    req = (f"POST /api/json HTTP/1.1\r\nHost: {H}\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\n"
           f"Connection: close\r\n\r\n").encode() + body
    with socket.create_connection((H, 9090), timeout=5) as s:
        s.sendall(req); b = ""
        while True:
            c = s.recv(4096)
            if not c:
                break
            b += c.decode(errors="replace")
            if "{" in b:
                try:
                    return json.loads(b[b.index("{"):])
                except json.JSONDecodeError:
                    pass
    return json.loads(b[b.index("{"):])
say = lambda *a: print(f"{dt.datetime.now():%H:%M:%S} ", *a, flush=True)
say("mode before:", call("com.attocube.ids.system.getCurrentMode").get("result"))
say("startMeasurement:", call("com.attocube.ids.system.startMeasurement"))
t0 = time.time()
while time.time() - t0 < 300:
    m = call("com.attocube.ids.system.getCurrentMode").get("result")
    say("mode:", m)
    if m and "running" in str(m[-1]):
        break
    time.sleep(10)
for k in ("getTemperatureInDegrees", "getPressureInHPa", "getHumidityInPercent"):
    say(k, call(f"com.attocube.ecu.{k}").get("result"))
say("contrast ch1 [code, contrast, level, contrast] permille:", call("com.attocube.ids.adjustment.getContrastInPermille", 0).get("result"))
