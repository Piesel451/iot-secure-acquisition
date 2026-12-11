import os
import ssl
import time
from pymodbus.client import ModbusTlsClient

MODBUS_SERVER_HOST = os.getenv("MODBUS_SERVER_HOST", "modbus-server")
MODBUS_PORT = int(os.getenv("MODBUS_PORT", "802"))

CA_CERT = os.getenv("CA_CERT", "/certs/ca.crt")

CLIENT_CERT = os.getenv("CLIENT_CERT", "/certs/client.crt")
CLIENT_KEY = os.getenv("CLIENT_KEY", "/certs/client.key")


class ModbusSSLContext(ssl.SSLContext):
    def wrap_socket(self, sock, server_side=False, **kwargs):
        if not server_side:
            kwargs["server_hostname"] = MODBUS_SERVER_HOST

        return super().wrap_socket(
            sock,
            server_side=server_side,
            **kwargs
        )


tls_context = ModbusSSLContext(ssl.PROTOCOL_TLS_CLIENT)
tls_context.load_verify_locations(cafile=CA_CERT)
tls_context.minimum_version = ssl.TLSVersion.TLSv1_3
tls_context.load_cert_chain(certfile=CLIENT_CERT, keyfile=CLIENT_KEY)

client = ModbusTlsClient(
    host=MODBUS_SERVER_HOST,
    port=MODBUS_PORT,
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