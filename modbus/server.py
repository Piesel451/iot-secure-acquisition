import ssl

from pymodbus.server import StartTlsServer
from pymodbus.datastore import (
    ModbusDeviceContext,
    ModbusServerContext,
    ModbusSequentialDataBlock,
)

HOST = "0.0.0.0"
PORT = 802

registers = ModbusSequentialDataBlock(1, [2305, 523, 1205])
device = ModbusDeviceContext(hr=registers)

context = ModbusServerContext(
    devices={1: device},
    single=False
)

# TLS config
tls_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
tls_context.minimum_version = ssl.TLSVersion.TLSv1_2
# tls_context.verify_mode = ssl.CERT_REQUIRED #add when client certs are generated and configured to use mTLS

tls_context.load_cert_chain(
    certfile="/certs/server.crt",
    keyfile="/certs/server.key"
)

print("Starting Modbus server...", flush=True)

StartTlsServer(
    context=context,
    address=(HOST, PORT),
    sslctx=tls_context
)