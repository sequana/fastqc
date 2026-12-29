import zipfile

import matplotlib

matplotlib.use("Agg")

import pylab
import pytest

from sequana_pipelines.fastqc.report_parser import plot_sequence_quality, read_report

REPORT = """##FastQC\t0.12.1
>>Basic Statistics\tpass
#Measure\tValue
Filename\ttest.fastq.gz
Total Sequences\t4
%GC\t47
>>END_MODULE
>>Per base sequence quality\tpass
#Base\tMean\tMedian
1\t32.0\t33.0
10-14\t30.0\t31.0
>>END_MODULE
>>Per sequence quality scores\tpass
#Quality\tCount
30\t1.0
34\t3.0
>>END_MODULE
>>Sequence Length Distribution\tpass
#Length\tCount
100\t2.0
101-103\t2.0
>>END_MODULE
>>Sequence Duplication Levels\tpass
#Total Deduplicated Percentage\t84.4
#Duplication Level\tPercentage of deduplicated\tPercentage of total
1\t90.0\t80.0
>>END_MODULE
"""

EXPECTED = {
    "Filename": "test.fastq.gz",
    "Total Sequences": 4.0,
    "%GC": 47.0,
    "total_deduplicated_percentage": 84.4,
    "mean_quality": 33.0,
    "avg_sequence_length": 101.0,
}


@pytest.mark.parametrize("zipped", [True, False])
def test_read_report(tmp_path, zipped):
    if zipped:
        filename = tmp_path / "test_fastqc.zip"
        with zipfile.ZipFile(filename, "w") as zf:
            zf.writestr("test_fastqc/", "")
            zf.writestr("test_fastqc/fastqc_data.txt", REPORT)
    else:
        filename = tmp_path / "fastqc_data.txt"
        filename.write_text(REPORT)

    statistics, qualities = read_report(filename)

    assert statistics == EXPECTED
    assert qualities == {1: 32.0, 12: 30.0}


def test_read_report_falco_header_without_hash(tmp_path):
    filename = tmp_path / "fastqc_data.txt"
    filename.write_text(REPORT.replace("#Length\tCount", "Length\tCount"))
    assert read_report(filename)[0] == EXPECTED


def test_read_report_without_reads(tmp_path):
    filename = tmp_path / "fastqc_data.txt"
    filename.write_text(">>Basic Statistics\tpass\n#Measure\tValue\nTotal Sequences\t0\n>>END_MODULE\n")

    statistics, qualities = read_report(filename)

    assert statistics == {"Total Sequences": 0.0, "mean_quality": 0, "avg_sequence_length": 0}
    assert qualities == {}


def test_plot_sequence_quality():
    pylab.close("all")
    plot_sequence_quality([{1: 32.0, 2: 30.0}, {}])
    assert len(pylab.gca().lines) == 1
    assert pylab.gca().get_xlim() == (0, 2)
    pylab.close("all")
