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
async def test_fifo_fill_and_drain(dut):
    clock = _start_clock(dut)
    dut.rst.value = 1
    dut.wr_en.value = 0
    dut.rd_en.value = 0
    dut.din.value = 0
    await _tick(dut, 2)
    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.empty.value) == 1
    assert int(dut.full.value) == 0

    for value in (0x11, 0x22, 0x33, 0x44):
        dut.din.value = value
        dut.wr_en.value = 1
        await _tick(dut)
        dut.wr_en.value = 0
    assert int(dut.full.value) == 1
    assert int(dut.empty.value) == 0

    dut.din.value = 0x55
    dut.wr_en.value = 1
    await _tick(dut)
    dut.wr_en.value = 0

    for expected in (0x11, 0x22, 0x33, 0x44):
        await Timer(1, unit="ns")
        assert int(dut.dout.value) == expected
        dut.rd_en.value = 1
        await _tick(dut)
        dut.rd_en.value = 0
    assert int(dut.empty.value) == 1

    dut.rd_en.value = 1
    await _tick(dut)
    dut.rd_en.value = 0
    assert int(dut.empty.value) == 1

    dut.din.value = 0x99
    dut.wr_en.value = 1
    await _tick(dut)
    dut.wr_en.value = 0
    await Timer(1, unit="ns")
    assert int(dut.dout.value) == 0x99
    clock.cancel()
