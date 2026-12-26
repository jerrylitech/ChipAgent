import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_operations(dut):
    cases = [
        (0, 0xFF, 0x02, 0x01, 1, 0),
        (1, 0x01, 0x02, 0xFF, 1, 0),
        (1, 0x05, 0x05, 0x00, 0, 1),
        (2, 0xF0, 0x3C, 0x30, 0, 0),
        (3, 0xF0, 0x0F, 0xFF, 0, 0),
        (4, 0xAA, 0x0F, 0xA5, 0, 0),
        (5, 0x81, 0x01, 0x02, 0, 0),
        (6, 0x81, 0x01, 0x40, 0, 0),
        (7, 0x7E, 0x01, 0x7E, 0, 0),
    ]
    for op, a, b, y, carry, zero in cases:
        dut.op.value = op
        dut.a.value = a
        dut.b.value = b
        await Timer(1, unit="ns")
        assert int(dut.y.value) == y
        assert int(dut.carry.value) == carry
        assert int(dut.zero.value) == zero
