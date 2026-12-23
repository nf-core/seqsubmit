## `metagenomic_assemblies` mode

> [!NOTE]
> This page covers only this mode. For settings shared by all modes (ENA credentials, submission study, TEST vs LIVE ENA submission server, data privacy, TPA, running the pipeline), see the main [usage documentation](../usage.md).

### Prerequisites

In addition to the general [prerequisites](../usage.md#before-you-start), for `metagenomic_assemblies` mode:

- The raw reads used to generate the assemblies should be submitted to INSDC/ENA to obtain the corresponding run accessions. Refer to the [ENA documentation](https://ena-docs.readthedocs.io/en/latest/submit/reads.html) for details. Once samples are registered, you can use `seqsubmit` in `reads` mode to perform submission of raw reads. Assigned run accessions must be provided in the `run_accession` column of the samplesheet.
- If the raw reads are not submitted, the samples they were sequenced from must be registered in ENA instead. Provide their accessions in the `sample_accession` column and the sequencing instrument in the `sequencing_platform` column of the samplesheet. Refer to the [ENA documentation](https://ena-docs.readthedocs.io/en/latest/submit/samples.html) for registering samples.

### Samplesheet input

You will need to create a samplesheet with information about the metagenomic assemblies you would like to submit before running the pipeline. Use `--input` to specify its location. The file structure must follow [assets/schema_input_assembly.json](../assets/schema_input_assembly.json).

Example:

```csv title="samplesheet_assembly.csv"
id,fasta,fastq_1,fastq_2,coverage,run_accession,sample_accession,sequencing_platform,assembler,assembler_version,assembly_type,tax_id,min_gap_length,molecule_type,description
assembly_001,data/assembly_001.fasta.gz,data/assembly_001_R1.fastq.gz,data/assembly_001_R2.fastq.gz,,ERR011322,,,SPAdes,3.15.5,metagenome,,10,genomic DNA,"Lake water metagenome, Illumina"
assembly_002,data/assembly_002.fasta.gz,,,42.7,ERR011323,,,MEGAHIT,1.2.9,metatranscriptome,,,,
assembly_003,data/assembly_003.fasta.gz,,,18.3,,SAMEA00000001,Illumina NovaSeq 6000,MEGAHIT,1.2.9,metagenome,,,,
coassembly_001,data/coassembly_001.fasta.gz,data/run1_R1.fastq.gz;data/run2_R1.fastq.gz,data/run1_R2.fastq.gz;data/run2_R2.fastq.gz,,ERR011324;ERR011325,,,MEGAHIT,1.2.9,,,,,
coassembly_002,data/coassembly_002.fasta.gz,,,35.2,ERR011326;ERR011327,,,MEGAHIT,1.2.9,metagenome,408172,,,
coassembly_003,data/coassembly_003.fasta.gz,,,27.4,,SAMEA00000002;SAMEA00000003,Illumina NovaSeq 6000,MEGAHIT,1.2.9,metagenome,,,,
```

| Column                | Required    | Description                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| --------------------- | ----------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`                  | Yes         | A unique identifier for this data entry. Must be globally unique within the input dataset.                                                                                                                                                                                                                                                                                                                                                                                        |
| `fasta`               | Yes         | Path to assembly contigs in FASTA format compressed with `gzip`.                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `fastq_1`             | Conditional | Path to single-end/paired-end forward reads in FASTQ format used to generate the source metagenomic assembly (optionally gzipped). Required if `coverage` is not provided. For co-assemblies, semicolon-separated paths (e.g. `run1_R1.fq.gz;run2_R1.fq.gz`).                                                                                                                                                                                                                     |
| `fastq_2`             | No          | Path to reverse reads in FASTQ format for paired-end data used to generate the source metagenomic assembly (optionally gzipped). Leave empty for single-end reads. For co-assemblies, use semicolon-separated paths (e.g. `run1_R2.fq.gz;run2_R2.fq.gz`).                                                                                                                                                                                                                         |
| `coverage`            | Conditional | Estimated sequencing depth of the assembly. If this value is missing, it is computed automatically during pipeline execution when reads are provided.                                                                                                                                                                                                                                                                                                                             |
| `run_accession`       | Yes         | ENA run accession(s) for the reads used to generate the metagenomic assembly. Reads must already be submitted to ENA. For co-assemblies, use semicolon-separated values (e.g. `ERR000001;ERR000002`).                                                                                                                                                                                                                                                                             |
| `sample_accession`    | Conditional | ENA sample accession(s) of the sample(s) used to generate the metagenomic assembly, used when the source reads are not submitted to ENA as runs. Samples must already be submitted to ENA. For co-assemblies, use semicolon-separated values (e.g. `SAMEA00000001;SAMEA00000002`). Provide either `run_accession` or `sample_accession`.                                                                                                                                          |
| `sequencing_platform` | Conditional | Sequencing instrument model(s) used to generate the reads, e.g. Illumina HiSeq 2500. Required when `sample_accession` is provided. When `run_accession` is provided, it is taken from the ENA runs if left empty. For several instruments, use semicolon-separated values.                                                                                                                                                                                                        |
| `assembler`           | Yes         | Name of the assembler software used to generate the assembly, e.g. MEGAHIT, SPAdes, metaSPAdes, Flye, etc.                                                                                                                                                                                                                                                                                                                                                                        |
| `assembler_version`   | Yes         | Version of the assembler software used to generate the assembly, e.g. 1.0.0.                                                                                                                                                                                                                                                                                                                                                                                                      |
| `assembly_type`       | No          | Sequencing library source: `metagenome` for metagenome assembly (would be used as _'primary metagenome'_ in manifest file following [ENA docs](https://ena-docs.readthedocs.io/en/latest/submit/assembly/metagenome/primary.html)) or `metatranscriptome` for metatranscriptome assembly (woule be used _'metatranscriptome'_ in assembly manifest following [ENA docs](https://ena-docs.readthedocs.io/en/latest/submit/assembly/metatranscriptome.html)). Default: `metagenome` |
| `tax_id`              | No          | NCBI taxon ID for the virtual sample registered for a co-assembly, e.g. `408172` (marine metagenome). Provide when the source samples have different taxon IDs. See the [ENA taxonomy documentation](https://ena-docs.readthedocs.io/en/latest/faq/taxonomy.html). Ignored for assemblies that are not co-assemblies of several samples.                                                                                                                                          |
| `min_gap_length`      | No          | Minimum length of consecutive Ns to be considered a gap. Written to the assembly manifest as `MINGAPLENGTH`.                                                                                                                                                                                                                                                                                                                                                                      |
| `molecule_type`       | No          | Molecule type: `genomic DNA`, `genomic RNA` or `viral cRNA`. Written to the assembly manifest as `MOLECULETYPE`.                                                                                                                                                                                                                                                                                                                                                                  |
| `description`         | No          | Free text description of the assembly, without tabs or line breaks. Written to the assembly manifest as `DESCRIPTION`. Quote the value if it contains commas.                                                                                                                                                                                                                                                                                                                     |

Provide either read files (`fastq_1`, optionally `fastq_2`) or a `coverage` value for each row. Link each assembly to ENA either with `run_accession`, or with `sample_accession` and `sequencing_platform` when the raw reads are not submitted. If `coverage` is missing and reads are provided, the workflow calculates average coverage with CoverM. See the [Methods documentation](docs/methods.md) for more information on how coverage is calculated.

### Co-assemblies

An assembly built from the pooled reads of several runs (a co-assembly) is described by a single samplesheet row listing all source runs in `run_accession`, separated by semicolons. If coverage has to be calculated, provide the read files of every run in `fastq_1` (and `fastq_2` for paired-end data) in the same order as the accessions; the pipeline fails if the number of read files does not match the number of run accessions. All runs must be either single-end or paired-end; for a co-assembly mixing both, provide `coverage` instead (see [Limitations](#limitations)).

If the raw reads are not submitted to ENA, list the source samples in `sample_accession` instead, separated by semicolons. A sample can have several read files, so the number of read files does not have to match the number of sample accessions; only the number of `fastq_1` and `fastq_2` files must match.

ENA requires each assembly to reference a single sample. The pipeline handles this as follows:

- If all source runs belong to the same ENA sample, the assembly is submitted under that sample.
- If the runs belong to different samples, or several samples are listed in `sample_accession`, the pipeline registers a virtual ENA sample with a `composed of` attribute listing the source samples, and submits the assembly under it. The virtual sample uses the [ENA default sample checklist (`ERC000011`)](https://www.ebi.ac.uk/ena/browser/view/ERC000011), the minimal checklist, because its mandatory fields (`collection date` and `geographic location (country and/or sea)`) can be derived from any source samples, whichever checklists they were originally registered with. Its metadata is merged from the source samples:
  - `collection date` and `geographic location (country and/or sea)` are kept if all source samples share the same value, otherwise they are set to `not provided`. A country that is not in the `ERC000011` list of allowed values is also set to `not provided`.
  - `tax_id` must be the same for all source samples. If it differs, set the `tax_id` column for that samplesheet row to the taxon the co-assembly should be registered under (e.g. `408172` for marine metagenome when combining marine and marine sediment samples); otherwise the submission fails. The scientific name is fetched from the [ENA taxonomy](https://ena-docs.readthedocs.io/en/latest/faq/taxonomy.html) for the final `tax_id`.

### `metagenomic_assemblies` parameters and example

| Parameter      | Required | Description                                                                                                                |
| -------------- | -------- | -------------------------------------------------------------------------------------------------------------------------- |
| `--upload_tpa` | No       | Mark assemblies as [third party assemblies (TPA)](../usage.md#third-party-assemblies-tpa) when required. Default: `false`. |

<!-- COMMON_PARAMS:START -->
<!-- Generated from docs/usage.md by .hooks/sync_common_params.py; do not edit here. -->

Parameters common to all modes:

| Parameter                                  | Required     | Description                                                                                                                                                                                                                                                                                                                                                                           |
| ------------------------------------------ | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--mode`                                   | Yes          | Type of the data to be submitted. Options: `mags`, `bins`, `metagenomic_assemblies`, `reads`.                                                                                                                                                                                                                                                                                         |
| `--input`                                  | Yes          | Path to samplesheet describing the data to be submitted (supported formats: csv, tsv, yaml, yml, json). Columns/fields depend on the pipeline mode. See the "Samplesheet input" section of the documentation for your mode.                                                                                                                                                           |
| `--outdir`                                 | Yes          | Path to the output directory for pipeline results. You have to use absolute paths to storage on Cloud infrastructure.                                                                                                                                                                                                                                                                 |
| `--submission_study` OR `--study_metadata` | Yes (one of) | ENA study accession (PRJ/ERP) to submit the data to OR metadata file in JSON/TSV/CSV format to register a new study.                                                                                                                                                                                                                                                                  |
| `--center_name`                            | Yes          | Name of the center generating and uploading genomes. It must be provided for broker accounts. If omitted, ENA uses the account's registered center name. Check [ENA documentation](https://ena-docs.readthedocs.io/en/latest/submit/general-guide/data-brokering.html) for more details.                                                                                              |
| `--test_upload`                            | No           | Submit to the ENA TEST server instead of the LIVE server. Use that flag for development purposes or for validation of your submissions. Submission would be done to TEST ENA server instead of LIVE server. TEST server holds data 24h and removes afterwords. LIVE server does not have option to modify your submission, you can only suppress data and re-upload. Default: `true`. |
| `--webincli_mode`                          | No           | Webin-CLI mode for ENA interaction: `submit` uploads data, `validate` performs validation only. `validate` mode checks correctness of manifest files, data access and validity. `submit` mode does validation and push data to ENA server. Default: `submit`.                                                                                                                         |
| `--is_private`                             | No           | Use if you are referencing private data accessions in your submission. Set to true when the referenced project/reads/assembly are still private in ENA, so metadata is fetched via authenticated access. Does NOT affect the privacy of your own submission, use --release_date for that. Default: `false`.                                                                           |
| `--release_date`                           | No           | Use if you want to keep your data private in ENA after submission until a particular date (format: YYYY-MM-DD). Data stays private until this date, then is automatically released and indexed by ENA. Must be no more than 2 years from today. Omit to release the study publicly immediately.                                                                                       |

<!-- COMMON_PARAMS:END -->

### :warning: Make sure you have set `--test_upload false` before your real submission

Example `metagenomic_assemblies` mode upload to **TEST** server, run command with docker:

```bash
nextflow run nf-core/seqsubmit \
    -profile docker \
    --mode metagenomic_assemblies \
    --input samplesheet_assembly.csv \
    --submission_study <your_study> \
    --webincli_mode submit \
    --test_upload \
    --outdir assembly_submission
```

Example `metagenomic_assemblies` mode upload to **LIVE** server, run command with docker:

```bash
nextflow run nf-core/seqsubmit \
    -profile docker \
    --mode metagenomic_assemblies \
    --input samplesheet_assembly.csv \
    --submission_study <your_study> \
    --test_upload false \
    --webincli_mode submit \
    --outdir assemblies_submission/
```

### Limitations

`metagenomic_assemblies` mode does not yet support the following:

- **Single-contig assemblies**: Assemblies that consist of only one contig cannot be uploaded through this pipeline. ENA classifies these as "chromosomal assemblies", which follow a different submission procedure with different metadata requirements. If you have a single-contig assembly to submit, please contact [ENA support](https://www.ebi.ac.uk/ena/browser/support) for guidance.

- **Coverage calculation for co-assemblies mixing single-end and paired-end runs**: Coverage cannot be calculated for a co-assembly where some runs are single-end and others paired-end: all runs in `fastq_1`/`fastq_2` must be of the same type. Such co-assemblies can still be submitted if `coverage` is provided in the samplesheet.

- **Coverage calculation from long reads**: `coverage` calculation via CoverM has only been tested and validated with short reads (e.g. Illumina). It has not been tested with long reads (PacBio, Nanopore). Exercise caution when processing data generated from long reads, as issues may occur.
- **Metatranscriptome assemblies breaking ENA sequence rules**: [ENA requires](https://ena-docs.readthedocs.io/en/latest/submit/assembly/metatranscriptome.html) every sequence of a metatranscriptome assembly to be at least 200 bp long, contain less than 10% Ns, have no runs of more than 15 Ns and not start or end with N. The pipeline does not modify assemblies: if any sequence breaks these rules, the whole assembly is skipped and reported in `invalid_fastas.tsv`, with one row per rule broken (reason `metatranscriptome_rules_failed_<rule>`, e.g. `metatranscriptome_rules_failed_too_short`). Remove or fix these sequences and run the pipeline again.
