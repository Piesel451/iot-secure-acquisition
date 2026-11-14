import time
from pymodbus.client import ModbusTcpClient

HOST = "modbus-server"
PORT = 502

client = ModbusTcpClient(host=HOST, port=PORT)

try:
    if not client.connect():
        print("Connect to the Modbus server failed.", flush=True)
        raise SystemExit(1)

    print("Connected to Modbus server.", flush=True)

    while True:
        response = client.read_holding_registers(
            address=0,
            count=3,
            device_id=1
        )

        if response.isError():
            print(f"Modbus error: {response}", flush=True)
        else:
            print(f"Read registers: {response.registers}", flush=True)

        time.sleep(2)

finally:
    client.close()