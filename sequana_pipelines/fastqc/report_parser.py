"""Read the reports produced by FastQC and Falco"""

import zipfile


def _midpoint(value):
    """Position or length given by FastQC as a number or a range such as '10-14'"""
    if isinstance(value, str) and "-" in value:
        start, end = map(float, value.split("-", 1))
        return int((start + end) / 2)
    return int(float(value))


def _number(value):
    try:
        return float(value)
    except ValueError:
        return value


def read_report(filename):
    """Parse a FastQC zip file or a Falco text file

    :return: basic statistics (dict) and mean quality per position (dict)
    """
    if zipfile.is_zipfile(filename):
        with zipfile.ZipFile(filename) as zf:
            text = zf.read(zf.namelist()[0] + "fastqc_data.txt").decode()
    else:
        with open(filename) as fin:
            text = fin.read()

    stats, quality_counts, length_counts, per_base = {}, [], [], {}
    module = None
    for line in text.splitlines():
        if line.startswith(">>"):
            module = None if line == ">>END_MODULE" else line[2:].split("\t")[0]
            continue
        key, *values = line.lstrip("#").split("\t")
        if module == "Basic Statistics" and key != "Measure":
            stats[key] = _number(values[0])
        elif key == "Total Deduplicated Percentage":
            stats["total_deduplicated_percentage"] = float(values[0])
        # header lines (Falco sometimes omits the leading #)
        elif line.startswith("#") or key == "Length":
            continue
        elif module == "Per base sequence quality":
            per_base[_midpoint(key)] = float(values[0])
        elif module == "Per sequence quality scores":
            quality_counts.append((float(key), float(values[0])))
        elif module == "Sequence Length Distribution":
            length_counts.append((_midpoint(key), float(values[0])))

    def average(pairs):
        total = sum(count for _, count in pairs)
        return sum(value * count for value, count in pairs) / total if total else 0

    stats["mean_quality"] = average(quality_counts)
    stats["avg_sequence_length"] = average(length_counts)
    return stats, per_base


def plot_sequence_quality(qualities, max_score=40):
    """Plot the mean quality per position of several reports on a single figure

    :param qualities: list of dictionaries returned by :func:`read_report`
    :param max_score: upper limit of the plot, extended if a sample exceeds it
    """
    import pylab

    ymax = max_score + 1
    xmax = 0
    for quality in filter(None, qualities):
        pylab.plot(list(quality), list(quality.values()), color="k", alpha=0.5)
        xmax = max(xmax, max(quality))
        ymax = max(ymax, max(quality.values()))

    for bottom, top, color in ((0, 20, "red"), (20, 30, "orange"), (30, ymax, "green")):
        pylab.fill_between([0, xmax], bottom, top, color=color, alpha=0.4)

    pylab.ylim([0, ymax])
    if xmax:
        pylab.xlim([0, xmax])
    pylab.title("Quality scores across all bases")
    pylab.xlabel("Position in read (bp)")
    pylab.ylabel("Phred Score", fontsize=12)
    pylab.grid(axis="x")
