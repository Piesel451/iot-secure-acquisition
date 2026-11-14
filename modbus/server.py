from pymodbus.server import StartTcpServer
from pymodbus.datastore import (
    ModbusDeviceContext,
    ModbusServerContext,
    ModbusSequentialDataBlock,
)

HOST = "0.0.0.0"
PORT = 502

registers = ModbusSequentialDataBlock(1, [2305, 523, 1205])

device = ModbusDeviceContext(hr=registers)

context = ModbusServerContext(
    devices={1: device},
    single=False
)

print("Starting Modbus TCP server...", flush=True)

StartTcpServer(
    context=context,
    address=(HOST, PORT)
)