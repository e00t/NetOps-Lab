import asyncio
import struct

import pytest

from netops_lab.scada.grid import PowerGridModel
from netops_lab.scada.protocols.gateway import (
    measurement_register_scales,
    measurement_registers,
)
from netops_lab.scada.protocols.modbus import ModbusRegisterBank, encode_measurements, handle_client


def test_register_encoding_is_scaled_and_deterministic():
    assert encode_measurements([1.0, 99.95, 0.0]) == [10, 1000, 0]
    assert encode_measurements([1.02, 99.95], [10000, 10]) == [10200, 1000]
    with pytest.raises(ValueError):
        encode_measurements([-0.1])
    with pytest.raises(ValueError, match="scale"):
        encode_measurements([1.0, 2.0], [10])


def test_register_bank_rejects_invalid_ranges_and_limits():
    bank = ModbusRegisterBank()
    bank.update([1.0, 2.0, 3.0])
    assert bank.read(0, 2) == [10, 20]
    assert bank.read(2, 2) is None
    assert bank.read(0, 126) is None


def test_register_map_uses_real_solved_grid_measurements_and_precision():
    snapshot = PowerGridModel().snapshot()
    registers = measurement_registers(snapshot)
    scales = measurement_register_scales(snapshot)
    assert len(registers) == 35
    assert scales == [10000] * 15 + [10] * 20
    bank = ModbusRegisterBank()
    bank.update(registers, scales)
    assert bank.read(0, 1) == [round(snapshot["buses"][0]["voltage_pu"] * 10000)]
    assert bank.read(15, 1) == [round(snapshot["lines"][0]["loading_percent"] * 10)]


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


def test_modbus_server_handles_multiple_requests_and_invalid_register_ranges():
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
            for transaction_id, address, count, expected in (
                (21, 0, 2, bytes([3, 4, 0, 10, 0, 25])),
                (22, 2, 1, bytes([0x83, 2])),
            ):
                writer.write(struct.pack(">HHHBBHH", transaction_id, 0, 6, 1, 3, address, count))
                await writer.drain()
                header = await reader.readexactly(7)
                transaction, protocol, length, unit = struct.unpack(">HHHB", header)
                assert (transaction, protocol, unit) == (transaction_id, 0, 1)
                assert await reader.readexactly(length - 1) == expected
            writer.close()
            await writer.wait_closed()

    asyncio.run(scenario())


def test_modbus_server_closes_connection_for_invalid_mbap_protocol_id():
    async def scenario():
        bank = ModbusRegisterBank()
        bank.update([1.0])
        server = await asyncio.start_server(
            lambda reader, writer: handle_client(reader, writer, bank),
            "127.0.0.1",
            0,
        )
        port = server.sockets[0].getsockname()[1]
        async with server:
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            writer.write(struct.pack(">HHHBBHH", 31, 1, 6, 1, 3, 0, 1))
            await writer.drain()
            assert await asyncio.wait_for(reader.read(), timeout=2) == b""
            writer.close()
            await writer.wait_closed()

    asyncio.run(scenario())


def test_full_register_map_fits_single_modbus_read_and_preserves_scales():
    snapshot = PowerGridModel().snapshot()
    bank = ModbusRegisterBank()
    bank.update(measurement_registers(snapshot), measurement_register_scales(snapshot))
    registers = bank.read(0, 35)
    assert registers is not None
    assert len(registers) == 35
    assert registers[0] == round(snapshot["buses"][0]["voltage_pu"] * 10000)
    assert registers[15] == round(snapshot["lines"][0]["loading_percent"] * 10)
    assert bank.read(35, 1) is None
