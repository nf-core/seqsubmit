#!/usr/bin/env python

## Written by Ekaterina Sakharova and released under the MIT license.
## See git repository (https://github.com/nf-core/seqsubmit) for full license text.

"""
Validate a metatranscriptome assembly FASTA against the ENA sequence rules for
transcriptome assemblies (https://ena-docs.readthedocs.io/en/latest/submit/assembly/metatranscriptome.html):

- no sequence shorter than --min-length bp (default 200)
- less than --max-n-percent % of N per sequence (default 10)
- no runs of more than --max-n-run consecutive Ns (default 15)
- no terminal Ns (sequence must not start or end with N)

The FASTA is not modified. If all sequences pass, <prefix>.success.log is written.
Otherwise <prefix>.error.log is written in the format of the pipeline's invalid_fastas.tsv report
(no header): one line per rule broken by at least one sequence,
    <sample_id>\t<fasta path>\tmetatranscriptome_rules_failed_<rule>
The failing sequences (sequence_id, rule, detail) are printed to stderr.
The script exits with 0 in both cases, so the calling workflow decides what to do with failed assemblies.
"""

import argparse
import gzip
import os
import re
import sys


def open_fasta(path):
    return gzip.open(path, "rt") if path.endswith(".gz") else open(path)


def read_fasta(path):
    """Yield (sequence_id, sequence) tuples. The id is the header up to the first whitespace."""
    seq_id = None
    chunks = []
    with open_fasta(path) as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            if line.startswith(">"):
                if seq_id is not None:
                    yield seq_id, "".join(chunks)
                seq_id = line[1:].split()[0] if len(line) > 1 else ""
                chunks = []
            else:
                chunks.append(line)
    if seq_id is not None:
        yield seq_id, "".join(chunks)


def check_sequence(sequence, min_length, max_n_percent, max_n_run):
    """Return a list of (rule, detail) for every rule the sequence breaks."""
    errors = []
    seq = sequence.upper()
    length = len(seq)

    if length < min_length:
        errors.append(("too_short", f"length {length} bp < {min_length} bp"))

    if length:
        n_percent = seq.count("N") / length * 100
        if n_percent >= max_n_percent:
            errors.append(("too_many_n", f"{n_percent:.2f}% N >= {max_n_percent}%"))

    longest_n_run = max((len(run) for run in re.findall(r"N+", seq)), default=0)
    if longest_n_run > max_n_run:
        errors.append(("long_n_run", f"run of {longest_n_run} Ns > {max_n_run}"))

    if seq.startswith("N") or seq.endswith("N"):
        errors.append(("terminal_n", "sequence starts or ends with N"))

    return errors


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-f", "--fasta", required=True, help="Input FASTA file (optionally gzipped)")
    parser.add_argument("-p", "--prefix", required=True, help="Prefix for the output .success.log / .error.log file")
    parser.add_argument(
        "-s",
        "--sample-id",
        help="Sample ID written to the first column of the error log (default: --prefix)",
    )
    parser.add_argument("--min-length", type=int, default=200, help="Minimum sequence length in bp (default: 200)")
    parser.add_argument(
        "--max-n-percent",
        type=float,
        default=10.0,
        help="Sequences must have less than this percentage of Ns (default: 10)",
    )
    parser.add_argument(
        "--max-n-run",
        type=int,
        default=15,
        help="Maximum allowed number of consecutive Ns (default: 15)",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)

    n_sequences = 0
    failures = []
    for seq_id, sequence in read_fasta(args.fasta):
        n_sequences += 1
        for rule, detail in check_sequence(sequence, args.min_length, args.max_n_percent, args.max_n_run):
            failures.append((seq_id, rule, detail))

    if failures:
        failed_ids = {seq_id for seq_id, _rule, _detail in failures}
        sample_id = args.sample_id or args.prefix
        # the FASTA is staged as a symlink: report the original file, like the other rows of invalid_fastas.tsv
        fasta_path = os.path.realpath(args.fasta)
        # distinct rules in the order they were first found
        rules = list(dict.fromkeys(rule for _seq_id, rule, _detail in failures))
        with open(f"{args.prefix}.error.log", "w") as out:
            for rule in rules:
                out.write(f"{sample_id}\t{fasta_path}\tmetatranscriptome_rules_failed_{rule}\n")
        print(
            f"Validation failed: {len(failed_ids)} of {n_sequences} sequences in {args.fasta} "
            f"break ENA metatranscriptome rules:",
            file=sys.stderr,
        )
        print("sequence_id\trule\tdetail", file=sys.stderr)
        for seq_id, rule, detail in failures:
            print(f"{seq_id}\t{rule}\t{detail}", file=sys.stderr)
    else:
        with open(f"{args.prefix}.success.log", "w") as out:
            out.write(f"All {n_sequences} sequences in {args.fasta} passed ENA metatranscriptome rules\n")
        print(f"Validation successful: {n_sequences} sequences checked")


if __name__ == "__main__":
    main()
