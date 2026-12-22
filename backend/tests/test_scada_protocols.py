import asyncio
import struct

import pytest

from netops_lab.scada.grid import PowerGridModel
from netops_lab.scada.protocols.gateway import measurement_registers
from netops_lab.scada.protocols.modbus import ModbusRegisterBank, encode_measurements, handle_client


def test_register_encoding_is_scaled_and_deterministic():
    assert encode_measurements([1.0, 99.95, 0.0]) == [10, 1000, 0]
    with pytest.raises(ValueError):
        encode_measurements([-0.1])


def test_register_bank_rejects_invalid_ranges_and_limits():
    bank = ModbusRegisterBank()
    bank.update([1.0, 2.0, 3.0])
    assert bank.read(0, 2) == [10, 20]
    assert bank.read(2, 2) is None
    assert bank.read(0, 126) is None


def test_register_map_uses_real_solved_grid_measurements():
    snapshot = PowerGridModel().snapshot()
    registers = measurement_registers(snapshot)
    assert len(registers) == 30
    assert registers[:15] == [bus["voltage_pu"] for bus in snapshot["buses"]]
    assert registers[15:25] == [line["loading_percent"] for line in snapshot["lines"]]
    assert registers[25:] == [trafo["loading_percent"] for trafo in snapshot["transformers"]]


def test_modbus_tcp_read_holding_registers_and_reject_write_function():
    async def scenario():
        bank = ModbusRegisterBank()
        bank.update([1.0, 2.5])
        server = await asyncio.start_server(
            lambda reader, writer: handle_client(reader, writer, bank),
            "127.0.0.1",
            0,
        )
        port = server.sockets[0].getsockname()[1]
        async with server:
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            request = struct.pack(">HHHBBHH", 7, 0, 6, 1, 3, 0, 2)
            writer.write(request)
            await writer.drain()
            header = await reader.readexactly(7)
            transaction, protocol, length, unit = struct.unpack(">HHHB", header)
            pdu = await reader.readexactly(length - 1)
            assert (transaction, protocol, unit) == (7, 0, 1)
            assert pdu == bytes([3, 4, 0, 10, 0, 25])

            write_request = struct.pack(">HHHBBHH", 8, 0, 6, 1, 6, 0, 9)
            writer.write(write_request)
            await writer.drain()
            header = await reader.readexactly(7)
            _, _, length, _ = struct.unpack(">HHHB", header)
            assert await reader.readexactly(length - 1) == bytes([0x86, 1])
            writer.close()
            await writer.wait_closed()

    asyncio.run(scenario())
