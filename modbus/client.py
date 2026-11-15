import ssl
import time
from pymodbus.client import ModbusTlsClient

HOST = "modbus-server"
PORT = 802

class ModbusSSLContext(ssl.SSLContext):
    def wrap_socket(self, sock, server_side=False, **kwargs):
        if not server_side:
            kwargs["server_hostname"] = HOST

        return super().wrap_socket(
            sock,
            server_side=server_side,
            **kwargs
        )


tls_context = ModbusSSLContext(ssl.PROTOCOL_TLS_CLIENT)
tls_context.load_verify_locations(cafile="/certs/ca.crt")
tls_context.minimum_version = ssl.TLSVersion.TLSv1_2
# tls_context.check_hostname = False #remove later and look for workarounds this is not safe

client = ModbusTlsClient(
    host=HOST,
    port=PORT,
    sslctx=tls_context
)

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