import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_highest_priority_bit(dut):
    cases = [
        (0x00, 0, 0),
        (0x01, 0, 1),
        (0x03, 1, 1),
        (0x40, 6, 1),
        (0x88, 7, 1),
        (0xFF, 7, 1),
    ]
    for req, idx, valid in cases:
        dut.req.value = req
        await Timer(1, unit="ns")
        assert int(dut.idx.value) == idx
        assert int(dut.valid.value) == valid
