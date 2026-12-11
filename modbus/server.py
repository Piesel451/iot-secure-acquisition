import os
import ssl

from pymodbus.server import StartTlsServer
from pymodbus.datastore import (
    ModbusDeviceContext,
    ModbusServerContext,
    ModbusSequentialDataBlock,
)

MODBUS_LISTEN_HOST = os.getenv("MODBUS_LISTEN_HOST", "0.0.0.0") 
MODBUS_PORT = int(os.getenv("MODBUS_PORT", "802"))

CA_CERT = os.getenv("CA_CERT", "/certs/ca.crt")

SERVER_CERT = os.getenv("SERVER_CERT", "/certs/server.crt")
SERVER_KEY = os.getenv("SERVER_KEY", "/certs/server.key")


registers = ModbusSequentialDataBlock(1, [2305, 523, 1205])
device = ModbusDeviceContext(hr=registers)

context = ModbusServerContext(
    devices={1: device},
    single=False
)

# TLS config
tls_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
tls_context.minimum_version = ssl.TLSVersion.TLSv1_3
tls_context.verify_mode = ssl.CERT_REQUIRED
tls_context.load_verify_locations(cafile=CA_CERT)
tls_context.load_cert_chain(certfile=SERVER_CERT, keyfile=SERVER_KEY)

print("Starting Modbus server...", flush=True)

StartTlsServer(
    context=context,
    address=(MODBUS_LISTEN_HOST, MODBUS_PORT),
    sslctx=tls_context
)