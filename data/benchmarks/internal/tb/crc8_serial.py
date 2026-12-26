import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


def _start_clock(dut):
    return cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())


async def _tick(dut, cycles=1):
    for _ in range(cycles):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")


@cocotb.test()
async def test_crc8_standard_vector(dut):
    clock = _start_clock(dut)
    dut.rst.value = 1
    dut.en.value = 0
    dut.din.value = 0
    await _tick(dut, 2)
    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.crc.value) == 0

    for byte in b"123456789":
        for bit in range(7, -1, -1):
            dut.din.value = (byte >> bit) & 1
            dut.en.value = 1
            await _tick(dut)
    dut.en.value = 0
    await Timer(1, unit="ns")
    assert int(dut.crc.value) == 0xF4

    held = int(dut.crc.value)
    dut.din.value = 1
    await _tick(dut, 2)
    assert int(dut.crc.value) == held
    clock.cancel()
