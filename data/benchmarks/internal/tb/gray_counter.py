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
async def test_gray_sequence_and_hold(dut):
    clock = _start_clock(dut)
    dut.rst.value = 1
    dut.en.value = 1
    await _tick(dut, 2)
    assert int(dut.gray.value) == 0

    dut.rst.value = 0
    expected = [1, 3, 2, 6, 7, 5, 4, 12, 13, 15, 14, 10, 11, 9, 8, 0]
    for value in expected:
        await _tick(dut)
        assert int(dut.gray.value) == value

    dut.en.value = 0
    await _tick(dut, 3)
    assert int(dut.gray.value) == 0

    dut.en.value = 1
    await _tick(dut)
    assert int(dut.gray.value) == 1
    clock.cancel()
