# nf-core/seqsubmit: Changelog

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/)
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## v2.0.0 - [unreleased<!-- TODO nf-core: replace with date on release -->]

### `Added`

- `GENERATE_ASSEMBLY_MANIFEST` supports JSON manifests (`*.manifest.json`, the default from `assembly_uploader` 1.3.8) as well as text manifests (`*.manifest`); manifests are published as `<id>.manifest.json` or `<id>.manifest`
- Optional `min_gap_length`, `molecule_type` and `description` columns in the `metagenomic_assemblies` samplesheet (`assets/schema_input_assembly.json`). They are added to meta and written by `CREATE_ASSEMBLY_METADATA_CSV` as the `MinGapLength`, `MoleculeType` and `Description` columns read by `assembly_uploader`, which writes them to the manifest as `MINGAPLENGTH`, `MOLECULETYPE` and `DESCRIPTION` (requires `assembly_uploader` >= 1.3.8)
- Database parameter validation in `nextflow_schema.json`
  - `--cat_db`, `--busco_db`, `--eukcc_db` must be a folder or a `.tar.gz`/`.tgz` archive (`--cat_db`: `.tar.gz` only), given as a local path or a URL; a URL must point to an archive
  - `--checkm2_db` must be a local path or URL to a `.dmnd` file
  - `--gtdbtk_db` must be a folder or a `.tar.gz`/`.tgz` archive given as a local path; URLs are no longer accepted. `--gtdbtk_db` is required with `--taxonomy_tool gtdbtk`, and can only be used with it.
  - GTDB metadata tables (`--gtdbtk_ar53_metadata`, `--gtdbtk_bac120_metadata`) must be `.tsv`/`.tsv.gz` (local path or URL)

- [#128](https://github.com/nf-core/seqsubmit/pull/128)
  - Replaced custom eukcc/single module with nf-core

- [#126](https://github.com/nf-core/seqsubmit/pull/126)
  - Simplified tests for READSUBMIT and ASSEMBLYSUBMIT by joining test samplesheets

- [#104](https://github.com/nf-core/seqsubmit/pull/104)
  - Added support of eukaryotic MAGs
  - Added domain assignment decision based on taxonomy assigned by CAT_pack tool or provided in input samplesheet
  - Integrated quality assignment with EukCC and/or BUSCO for eukaryotic MAGs
  - Introduced "Production vs Test submission" section to `docs/usage.md`

- [#66](https://github.com/nf-core/seqsubmit/pull/66)
  - Added co-assembly submission to `ASSEMBLYSUBMIT`: a samplesheet row can list several semicolon-separated run accessions (and matching read files for coverage calculation)
  - When the source runs belong to different ENA samples, a virtual sample with a `composed of` attribute is registered and the co-assembly is submitted under it
  - Optional `tax_id` samplesheet column to set the taxon of the virtual co-assembly sample when the source samples have different taxa
- [#29](https://github.com/nf-core/seqsubmit/issues/29)
  - Assemblies can be submitted without submitting the raw reads: new `sample_accession` and `sequencing_platform` samplesheet columns link an assembly to ENA sample(s) instead of runs
  - Co-assemblies of several samples listed in `sample_accession` are submitted under a registered virtual sample, as for runs from different samples

- [#124](https://github.com/nf-core/seqsubmit/pull/124)
  - Added the template's `SEQSUBMIT` workflow (`workflows/seqsubmit.nf`). It runs `GENOMESUBMIT`, `ASSEMBLYSUBMIT` or `READSUBMIT` depending on `--mode`, then collates software versions and runs MultiQC once for all modes. The mode workflows now emit their MultiQC files instead of each running MultiQC.

- [#122](https://github.com/nf-core/seqsubmit/pull/122)
  - Added `submission_tool` (`seqsubmit_vVersion`) record and `center_name` to newly created STUDY in ENA

- [#117](https://github.com/nf-core/seqsubmit/pull/117) and [#119](https://github.com/nf-core/seqsubmit/pull/119)
  - Added BAM files support as raw reads
  - Added tests for BAM submission with `-submit` and `-validate` modes
  - Added assigned `run accession` and `experiment accession` to MultiQC report ([Issue 70](https://github.com/nf-core/seqsubmit/issues/70) resolved)

- [#106](https://github.com/nf-core/seqsubmit/pull/106)
  - Added support for metatranscriptome submission for ASSEMBLYSUBMIT

- [#108](https://github.com/nf-core/seqsubmit/pull/108)
  - Added test usecase in test-datasets https://github.com/nf-core/test-datasets/pull/2324 with contamination=0

### `Fixed`

- `EUKARYOTIC_GENOME_EVALUATION`: FASTA files are no longer decompressed with `GUNZIP` before `EUKCC_SINGLE`, which reads gzipped FASTA directly

- [#143](https://github.com/nf-core/seqsubmit/pull/143)
  - Resolved https://github.com/nf-core/seqsubmit/issues/130: metatranscriptome assemblies (`assembly_type: metatranscriptome`) are now submitted with the Webin-CLI `transcriptome` context instead of `genome`
  - The Webin-CLI context is set in `conf/modules.config` (`ext.args` of `ENA_WEBIN_CLI_WRAPPER`) from `--mode` and `assembly_type`: `reads` for reads, `genome` for MAGs/bins and metagenome assemblies, `transcriptome` for metatranscriptome assemblies; `ENA_WEBIN_CLI_WRAPPER` no longer takes a `webincli_context` input
  - Added `VALIDATE_METATRANSCRIPTOME_FASTA` to `FASTA_VALIDATION`: metatranscriptome assemblies are checked against ENA transcriptome sequence rules (>= 200 bp, < 10% N, no runs of > 15 Ns, no terminal Ns); assemblies with failing sequences are not submitted and are reported in `invalid_fastas.tsv` with the reason `metatranscriptome_rules_failed_<rule>`, one row per rule broken
  - `COUNT_RNA` and `VALIDATE_METATRANSCRIPTOME_FASTA` use the `python:3.12.12` container matching their conda environment (was `biopython:1.84`, which the scripts do not need), and their conda environments no longer list the `defaults` channel

- [#144](https://github.com/nf-core/seqsubmit/pull/144)
  - Updated `genome_uploader` to v3.1.2
  - `TAXONOMY_ASSIGNMENT` with GTDB-Tk: genomes reported as `Unclassified` by the GTDB -> NCBI majority vote are now treated as unclassified (the run fails with a clear error) instead of being submitted with `Unclassified` as the lineage

- [#126](https://github.com/nf-core/seqsubmit/pull/126)
  - Resolved https://github.com/nf-core/seqsubmit/issues/115 by changing format of file given to MultiQC as input

- [#104](https://github.com/nf-core/seqsubmit/pull/104)
  - Made RNA detection domain based
  - Simplified mags tests
  - Restricted combination `--test_upload=false` && `--webincli_mode=validate`

- [#122](https://github.com/nf-core/seqsubmit/pull/122)
  - Renamed `centre_name` to `center_name`
  - Updated `genome_uploader` to v3.1.1
  - Restricted combination `--mode reads` && `--upload_tpa`
  - Resolved [Issue 57](https://github.com/nf-core/seqsubmit/issues/57)

- [#116](https://github.com/nf-core/seqsubmit/pull/116)
  - All tests except the `*_existing_study` ones now register a new submission study, so they can be run with any Webin account ([#95](https://github.com/nf-core/seqsubmit/issues/95)). The `test_mag_complete_metadata_existing_study` and `test_assembly_complete_metadata_existing_study` tests submit to the existing study `PRJEB98843` and require maintainer Webin credentials
  - `test_upload = true` is set explicitly in all test configs
  - Study submission alias now has a random suffix, so parallel registrations started in the same second no longer collide
  - `REGISTERSTUDY` now runs only when at least one input passed validation ([#113](https://github.com/nf-core/seqsubmit/issues/113))

- [#106](https://github.com/nf-core/seqsubmit/pull/106)
  - Set retry to GENERATE_ASSEMBLY_MANIFEST module

- [#107](https://github.com/nf-core/seqsubmit/pull/107)
  - Fix `GENOMESUBMIT` treating a zero-valued completeness/contamination as a missing one. The branch that decides whether to (re)compute the statistics with CheckM2 tested the samplesheet values for Groovy truthiness, and the number `0` is falsey

    ```groovy
    genome_evaluation_input: !(meta.completeness) || !(meta.contamination) || !(meta.stats_generation_software)
    ```

    A genome with a legitimate value of `0` — a clean bin with 0% contamination — was therefore sent to `GENOME_EVALUATION`, where the supplied values were silently replaced by the recomputed ones. `stats_generation_software` is rewritten to the tool name reported by the module, so the affected rows also ended up with a different value in that column than the rows that kept their samplesheet statistics.

    The branch now tests for absence, which is what the samplesheet schema expresses: `nf-schema` converts an empty field to `null`, so genuinely missing statistics still route to `GENOME_EVALUATION` while a provided `0` no longer does. This matches the `RNA_presence` test already used in the same workflow.

  - The `genome_coverage` branch (`COVERM_GENOME`) is deliberately unchanged. Its schema field declares `exclusiveMinimum: 0`, so a samplesheet cannot supply `0` there, and an omitted value arrives as `null`, for which the truthiness test and a `null` test behave identically.

### `Dependencies`

- [#129](https://github.com/nf-core/seqsubmit/pull/129)
  - Updated `ena-webin-cli` from 9.0.3 to 11.0.0 in `ENA_WEBIN_CLI_WRAPPER`, as ENA no longer accepts submissions from Webin-CLI versions below 10.0.0
  - Updated `mgnify-pipelines-toolkit` from 1.5.5 to 1.5.8 in `ENA_WEBIN_CLI_WRAPPER`, `CREATE_READS_MANIFEST` and `REGISTERSTUDY`

### `Deprecated`

- [#104](https://github.com/nf-core/seqsubmit/pull/104) and [#126](https://github.com/nf-core/seqsubmit/pull/126)
  - Removed tests and snapshots for samplesheets with one usecase:
    - tests/mag_no_coverage_paired_reads.nf.test
    - tests/mag_no_coverage_single_reads.nf.test
    - tests/mag_no_rna_presence.nf.test
    - tests/mag_one_contig.nf.test
    - tests/assembly_coassembly_no_coverage.nf.test
    - tests/assembly_coassembly_with_coverage.nf.test
    - tests/assembly_no_coverage_paired_reads.nf.test
    - tests/assembly_no_coverage_single_reads.nf.test
    - tests/assembly_one_contig.nf.test
    - tests/reads_long_bam.nf.test
    - tests/reads_long_bam_validate.nf.test

## v1.0.0 - 01/08/2026

Initial release of nf-core/seqsubmit, created with the [nf-core](https://nf-co.re/) template.

## Added

The pipeline supports four submission modes via dedicated workflows:

- mags — Metagenome Assembled Genomes submission (GENOMESUBMIT)
- bins — Metagenomic bins submission (GENOMESUBMIT)
- metagenomic_assemblies — Assembly submission (ASSEMBLYSUBMIT)
- reads — Raw sequencing reads submission (READSUBMIT)

Key features:

- Automatic study registration with ENA when no existing study accession is provided
- Support for public and private data submissions, including configurable release dates
- Coverage calculation from reads when not provided directly (via coverm)
- Completeness/contamination estimation and taxonomy inference for MAGs/bins (via CheckM2 and CAT_pack) when metadata is incomplete
- Credentials handled securely via Nextflow secrets (ENA_WEBIN, ENA_WEBIN_PASSWORD)
- Full nf-core compatibility: runs with conda, Docker, and Singularity

Authors:

- Sofia Ochkalova
- Ekaterina Sakharova
- Tim Rozday
- Martin Beracochea

Reviewers:

- Evangelos Karatzas
- Martin Beracochea
