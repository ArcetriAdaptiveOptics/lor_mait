from vimba import Vimba
KEYS = ("Power", "Supply", "Volt", "Current", "Link", "Stat", "GVSP", "Stream", "Throughput", "Heartbeat", "Temperature",
        "PacketSize", "PacketDelay", "Gev", "BandwidthControl", "Resend", "Width", "Height", "PixelFormat", "Acquisition", "Exposure", "Trigger")
with Vimba.get_instance() as v:
    cam = v.get_camera_by_id("192.168.34.114")
    print("interface", cam.get_interface_id(), "model", cam.get_model())
    with cam:
        for f in cam.get_all_features():
            n = f.get_name()
            if any(k in n for k in KEYS):
                try: val = f.get()
                except Exception as e: val = f"<{type(e).__name__}>"
                print(f"{n} = {val}")
