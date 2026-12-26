import pathlib

from rtlcodingagent.data.tb_reliability import generate_mutants, mutation_candidates, score_coverage
from rtlcodingagent.sandbox.verilator_coverage import parse_verilator_coverage

RTL = "module m(input [3:0] a, input [3:0] b, output y);\nassign y = (a == b) && (a + b != 0);\nendmodule\n"


def test_mutation_candidates_cover_operators():
    candidates = mutation_candidates(RTL)
    assert len(candidates) == 4
    mutants = generate_mutants(RTL, 2)
    assert len(mutants) == 2
    assert all(m != RTL for m in mutants)
    assert generate_mutants("module m; endmodule", 2) == []


def test_score_coverage_averages_available_ratios():
    assert score_coverage({"branch": 1.0, "toggle": 0.5, "points": 4}) == 0.75
    assert score_coverage({"branch": None, "toggle": 0.0, "points": 1}) == 0.0
    assert score_coverage(None) is None


def test_parse_verilator_coverage(tmp_path: pathlib.Path):
    path = tmp_path / "coverage.dat"
    rows = [
        "# SystemC::Coverage-3",
        "C '\x01f\x02dut.v\x01l\x021\x01n\x0219\x01t\x02toggle\x01page\x02v\x01o\x02a:0->1\x01h\x02m' 2",
        "C '\x01f\x02dut.v\x01l\x021\x01n\x0219\x01t\x02toggle\x01page\x02v\x01o\x02a:1->0\x01h\x02m' 0",
        "C '\x01f\x02dut.v\x01l\x022\x01n\x0214\x01t\x02expr\x01page\x02v\x01o\x02(s==0) => 0\x01h\x02m' 7",
        "C '\x01f\x02dut.v\x01l\x022\x01n\x0215\x01t\x02branch\x01page\x02v\x01o\x02cond_then\x01h\x02m' 1",
    ]
    path.write_text("\n".join(rows) + "\n")
    cov = parse_verilator_coverage(path)
    assert cov == {"branch": 1.0, "toggle": 0.5, "points": 4}
    assert parse_verilator_coverage(tmp_path / "missing.dat") is None
