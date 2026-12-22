"""Minimal read-only Modbus TCP server implementation for the training grid.

Implements Modbus Application Protocol function 03 (Read Holding Registers).
No write function is exposed. Register values are derived from solved model
measurements and are refreshed from snapshots by the gateway.
"""
from __future__ import annotations

import asyncio
import struct
from collections.abc import Sequence


def encode_measurements(
    values: Sequence[float],
    scales: Sequence[int] | None = None,
) -> list[int]:
    """Encode finite non-negative measurements using per-register integer scales."""
    active_scales = scales if scales is not None else [10] * len(values)
    if len(active_scales) != len(values):
        raise ValueError("A scale must be provided for every measurement.")
    registers: list[int] = []
    for value, scale in zip(values, active_scales, strict=True):
        if scale <= 0 or not 0 <= float(value) <= 65535 / scale:
            raise ValueError("Measurement is outside the supported register range.")
        registers.append(round(float(value) * scale))
    return registers


def build_read_response(transaction_id: int, unit_id: int, registers: Sequence[int]) -> bytes:
    """Build a Modbus TCP response PDU wrapped in an MBAP header."""
    if not 0 <= transaction_id <= 0xFFFF or not 0 <= unit_id <= 0xFF:
        raise ValueError("Invalid Modbus transaction or unit identifier.")
    if len(registers) > 125:
        raise ValueError("A Modbus read response cannot exceed 125 registers.")
    payload = bytes([3, len(registers) * 2]) + b"".join(
        struct.pack(">H", int(value)) for value in registers
    )
    return struct.pack(">HHHB", transaction_id, 0, len(payload) + 1, unit_id) + payload


class ModbusRegisterBank:
    """Snapshot-backed read-only holding-register bank."""

    def __init__(self) -> None:
        self._registers: list[int] = []

    def update(
        self,
        values: Sequence[float],
        scales: Sequence[int] | None = None,
    ) -> None:
        self._registers = encode_measurements(values, scales)

    def read(self, address: int, count: int) -> list[int] | None:
        if address < 0 or not 1 <= count <= 125 or address + count > len(self._registers):
            return None
        return self._registers[address : address + count]


async def handle_client(
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
    bank: ModbusRegisterBank,
) -> None:
    """Serve read-holding-register requests; reject unsupported function codes."""
    try:
        while True:
            header = await reader.readexactly(7)
            transaction_id, protocol_id, length, unit_id = struct.unpack(">HHHB", header)
            if protocol_id != 0 or not 2 <= length <= 254:
                break
            pdu = await reader.readexactly(length - 1)
            function = pdu[0]
            if function == 3 and len(pdu) == 5:
                address, count = struct.unpack(">HH", pdu[1:])
                registers = bank.read(address, count)
                if registers is None:
                    response_pdu = bytes([function | 0x80, 2])
                else:
                    response_pdu = bytes([function, len(registers) * 2]) + b"".join(
                        struct.pack(">H", value) for value in registers
                    )
            else:
                response_pdu = bytes([function | 0x80, 1])
            response = struct.pack(
                ">HHHB", transaction_id, 0, len(response_pdu) + 1, unit_id
            ) + response_pdu
            writer.write(response)
            await writer.drain()
    except (asyncio.IncompleteReadError, ConnectionError):
        pass
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except ConnectionError:
            pass
