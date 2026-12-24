"""Cocotb testbench for the smoke 8-bit counter (data/smoke/counter8/task.json).

This file is the task's `reward_model.ground_truth`: the sandbox compiles it as
`test_dut.py` against the candidate RTL and runs it under Icarus and Verilator
(cocotb 2.0.1, pinned in `rtlcodingagent/sandbox/Dockerfile`).
"""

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
async def test_reset_clears_count(dut):
    """Synchronous reset clears count to 0 on the next rising edge."""
    clock = _start_clock(dut)
    dut.rst.value = 1
    dut.en.value = 1
    await _tick(dut, 2)
    assert dut.count.value == 0
    clock.kill()


@cocotb.test()
async def test_counts_when_enabled(dut):
    """With reset low and en high, count increments once per rising edge."""
    clock = _start_clock(dut)
    dut.rst.value = 1
    dut.en.value = 0
    await _tick(dut, 2)
    dut.rst.value = 0
    dut.en.value = 1
    await _tick(dut, 5)
    assert dut.count.value == 5
    clock.kill()


@cocotb.test()
async def test_holds_when_disabled(dut):
    """With en low, count holds its value."""
    clock = _start_clock(dut)
    dut.rst.value = 1
    dut.en.value = 1
    await _tick(dut, 2)
    dut.rst.value = 0
    dut.en.value = 1
    await _tick(dut, 3)
    dut.en.value = 0
    await _tick(dut, 4)
    assert dut.count.value == 3
    clock.kill()
