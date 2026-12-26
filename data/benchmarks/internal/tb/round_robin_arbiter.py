import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


def _start_clock(dut):
    return cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())


async def _tick(dut, cycles=1):
    for _ in range(cycles):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")


async def _expect_grant(dut, req, expected):
    dut.req.value = req
    await Timer(1, unit="ns")
    assert int(dut.gnt.value) == expected


@cocotb.test()
async def test_round_robin_rotation(dut):
    clock = _start_clock(dut)
    dut.rst.value = 1
    dut.req.value = 0
    await _tick(dut, 2)
    dut.rst.value = 0
    await Timer(1, unit="ns")

    await _expect_grant(dut, 0b0011, 0b0001)
    await _tick(dut)
    await _expect_grant(dut, 0b0011, 0b0010)
    await _tick(dut)
    await _expect_grant(dut, 0b1100, 0b0100)
    await _tick(dut)
    await _expect_grant(dut, 0b1100, 0b1000)
    await _tick(dut)
    await _expect_grant(dut, 0b0001, 0b0001)
    await _tick(dut)

    await _expect_grant(dut, 0b0000, 0b0000)
    await _tick(dut)
    await _expect_grant(dut, 0b0100, 0b0100)
    clock.cancel()
