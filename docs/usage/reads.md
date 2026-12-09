## `reads` mode

> [!NOTE]
> This page covers only this mode. For settings shared by all modes (ENA credentials, submission study, TEST vs LIVE ENA submission server, data privacy, TPA, running the pipeline), see the main [usage documentation](../usage.md).

### Prerequisites

In addition to the general [prerequisites](../usage.md#before-you-start), for `reads` mode:

- You need to register the source BioSamples and obtain the sample accessions as described in the [ENA documentation](https://ena-docs.readthedocs.io/en/latest/submit/samples.html). These accessions must be provided in the `sample_accession` column of the samplesheet.

### Samplesheet input

You will need to create a samplesheet with information about the raw reads you would like to submit before running the pipeline. Use `--input` to specify its location. The file structure must follow [assets/schema_input_reads.json](../assets/schema_input_reads.json).

Example:

```csv title="samplesheet_reads.csv"
id,sample_accession,fastq_1,fastq_2,bam,platform,instrument,library_source,library_selection,library_strategy,insert_size,library_name,description
illumina_run_001,SAMEA1234567,data/reads_R1.fastq.gz,data/reads_R2.fastq.gz,,ILLUMINA,Illumina HiSeq 2000,GENOMIC,RANDOM,WGS,500,HiSeq_library_001,Illumina sequencing of sample XYZ
pacbio_run_001,SAMEA7654321,data/pacbio_reads.fastq.gz,,,PACBIO_SMRT,PacBio Sequel,GENOMIC,RANDOM,WGS,,PacBio_library_002,Long-read sequencing
nanopore_run_001,SAMEA7654322,,,data/nanopore_reads.bam,OXFORD_NANOPORE,MinION,METAGENOMIC,RANDOM,WGS,,ONT_library_003,Long-read sequencing provided as BAM
```

| Column              | Required    | Description                                                                                                                                                                                                                                                                                                                                                                                             |
| ------------------- | ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`                | Yes         | Unique identifier of this particular data entry. Used as an experiment name.                                                                                                                                                                                                                                                                                                                            |
| `sample_accession`  | Yes         | ENA sample accession (starting with SAMEA) of the sample used to generate raw reads. Samples must already be submitted to ENA.                                                                                                                                                                                                                                                                          |
| `fastq_1`           | Conditional | Path to single-end/paired-end forward reads in FASTQ format (optionally gzipped). Required unless `bam` is provided.                                                                                                                                                                                                                                                                                    |
| `fastq_2`           | No          | Path to reverse reads in FASTQ format for paired-end data (optionally gzipped). Leave empty for single-end reads or if `bam` is provided.                                                                                                                                                                                                                                                               |
| `bam`               | Conditional | Path to reads in BAM format (`.bam`). Required unless `fastq_1` is provided.                                                                                                                                                                                                                                                                                                                            |
| `platform`          | Yes         | Sequencing platform. Must be one of the ENA controlled vocabulary values listed in [ENA documentation](https://ena-docs.readthedocs.io/en/latest/submit/reads/webin-cli.html#metadata-validation). Supported values: `ILLUMINA`, `PACBIO_SMRT`, `OXFORD_NANOPORE`, `ION_TORRENT`, `CAPILLARY`, `DNBSEQ`, `ELEMENT`, `GENAPSYS`, `GENEMIND`, `HELICOS`, `LS454`, `BGISEQ`, `ULTIMA`, `VELA_DIAGNOSTICS`. |
| `instrument`        | Yes         | Sequencer model, e.g. "Illumina HiSeq 2000", "PacBio Sequel", "MinION". See [ENA documentation](https://ena-docs.readthedocs.io/en/latest/submit/reads/webin-cli.html#permitted-values-for-instrument).                                                                                                                                                                                                 |
| `library_source`    | Yes         | Library source type. Options: `GENOMIC`, `METAGENOMIC`, `TRANSCRIPTOMIC`, `METAGENOMIC SINGLE CELL`, `TRANSCRIPTOMIC SINGLE CELL`, `SYNTHETIC`, `VIRAL RNA`, `OTHER`. ENA [documantation](https://ena-docs.readthedocs.io/en/latest/submit/reads/webin-cli.html#permitted-values-for-library-source).                                                                                                   |
| `library_selection` | Yes         | Library selection method. Options: `RANDOM`, `PCR`, `RANDOM PCR`, `RT-PCR`, `MF`, `cDNA`, `cDNA_randomPriming`, `cDNA_oligo_dT`, `PolyA`, `Inverse rRNA`, `ChIP`, `MNase`, `DNase`, `Hybrid Selection`, etc. See [ENA documentation](https://ena-docs.readthedocs.io/en/latest/submit/reads/webin-cli.html#permitted-values-for-library-selection) for complete list.                                   |
| `library_strategy`  | Yes         | Library strategy. Options: `WGS`, `WGA`, `WXS`, `RNA-Seq`, `miRNA-Seq`, `ncRNA-Seq`, `EST`, `Hi-C`, `ATAC-seq`, `WCS`, `RAD-Seq`, `CLONE`, `AMPLICON`, `POOLCLONE`, `etc`. See [ENA documentation](https://ena-docs.readthedocs.io/en/latest/submit/reads/webin-cli.html#permitted-values-for-library-strategy) for complete list.                                                                      |
| `insert_size`       | No          | Fragment/insert size for paired-end reads (e.g., 500 for 500 bp inserts). Leave empty if not applicable.                                                                                                                                                                                                                                                                                                |
| `library_name`      | No          | Descriptive library name (optional).                                                                                                                                                                                                                                                                                                                                                                    |
| `description`       | No          | Free-text description of the experiment (optional).                                                                                                                                                                                                                                                                                                                                                     |

### `reads` parameters and example

<!-- COMMON_PARAMS:START -->
<!-- Generated from docs/usage.md by .hooks/sync_common_params.py; do not edit here. -->

Parameters common to all modes:

| Parameter                                  | Required     | Description                                                                                                                                                                                                                                                                                                                                                                           |
| ------------------------------------------ | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--mode`                                   | Yes          | Type of the data to be submitted. Options: `mags`, `bins`, `sags`, `metagenomic_assemblies`, `reads`.                                                                                                                                                                                                                                                                                 |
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

Example `reads` mode upload to TEST server, run command with docker:

```bash
nextflow run nf-core/seqsubmit \
    -profile docker \
    --mode reads \
    --input samplesheet_reads.csv \
    --submission_study <your_study> \
    --webincli_mode submit \
    --test_upload \
    --outdir reads_submission/
```

### Limitations

`reads` mode does not support the following:

- **Other read formats**: Reads must be provided as FASTQ (`.fastq`/`.fq`, optionally gzipped) or BAM (`.bam`). Other formats (e.g. CRAM or `.tar.gz` archives) are not supported as input.
- **Mixed formats in one row**: A row cannot combine FASTQ and BAM files. Put them in separate rows, which are submitted as separate ENA runs.
