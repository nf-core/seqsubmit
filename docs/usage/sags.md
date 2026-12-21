## `sags` mode

> [!NOTE]
> This page covers only this mode. For settings shared by all modes (ENA credentials, submission study, TEST vs LIVE ENA submission server, data privacy, TPA, running the pipeline), see the main [usage documentation](../usage.md).

`sags` mode submits single-cell amplified genomes (SAGs) to ENA as genome assemblies with `ASSEMBLY_TYPE` set to `Environmental Single-Cell Amplified Genome (SAG)`. Each SAG is submitted under its own ENA SAG sample, which you either registered beforehand or let the pipeline register from the metadata in the samplesheet. The pipeline validates every FASTA file, registers the missing SAG samples, writes a Webin-CLI genome manifest for each SAG and uploads it. It does not calculate coverage, quality or taxonomy.

### Prerequisites

In addition to the general [prerequisites](../usage.md#before-you-start), for `sags` mode:

- Each SAG needs its own ENA **SAG sample**. This is not the sample of the reads, nor the environmental sample the cell was isolated from: ENA requires SAG samples to use the [GSC MISAGS checklist (`ERC000048`)](https://www.ebi.ac.uk/ena/browser/view/ERC000048), to have a taxonomy at species rank or below, and to reference the environmental sample they come from in the `sample derived from` attribute. Refer to the [ENA SAG submission documentation](https://ena-docs.readthedocs.io/en/latest/submit/assembly/environmental-sag.html) for details. For each SAG, either:
  - give the accession of a SAG sample you have already registered in the `sag_sample_accession` column, or
  - leave `sag_sample_accession` empty and fill in the [sample metadata columns](#sag-sample-registration): the pipeline registers the SAG sample (on the TEST server with `--test_upload`) and submits the SAG under it.

### Samplesheet input

You will need to create a samplesheet with information about the SAGs you would like to submit before running the pipeline. Use `--input` to specify its location. The file structure must follow [assets/schema_input_sags.json](../assets/schema_input_sags.json).

Example:

```csv title="samplesheet_sags.csv"
id,fasta,sag_sample_accession,assembler,assembler_version,coverage,platform,run_accession,min_gap_length,molecule_type,description
sag_001,data/sag_001.fasta.gz,SAMEA00000001,SPAdes,3.15.5,35.2,ILLUMINA,ERR000001,10,genomic DNA,"SAG derived from the environmental sample ERS0000001"
sag_002,data/sag_002.fasta.gz,SAMEA00000002,SPAdes,3.15.5,48.0,ILLUMINA,,,,
```

Rows with a pre-registered SAG sample and rows registering a new one can be mixed in one samplesheet; see [assets/samplesheet_sags.csv](../../assets/samplesheet_sags.csv) for an example with both.

| Column                 | Required | Description                                                                                                                                                                                                                                                                                                                                 |
| ---------------------- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`                   | Yes      | A unique identifier for this SAG, used as the ENA assembly name (`ASSEMBLYNAME`). It must be unique within the study, at most 50 characters, start with a letter or digit, contain only letters, digits and `_`, `#`, `-`, `.`, and must not include the organism name.                                                                     |
| `fasta`                | Yes      | Path to SAG contigs in FASTA format compressed with `gzip`.                                                                                                                                                                                                                                                                                 |
| `sag_sample_accession` | No[^1]   | Accession of the **pre-registered ENA SAG sample** for this SAG (`SAMEA`/`SAMN`/`SAMD` or `ERS`/`SRS`/`DRS`), registered with the `ERC000048` checklist. Not the sample of the reads or of the environmental sample. Leave empty to have the pipeline register the SAG sample from the [sample metadata columns](#sag-sample-registration). |
| `assembler`            | Yes      | Name of the assembler software used to generate the SAG, e.g. SPAdes.                                                                                                                                                                                                                                                                       |
| `assembler_version`    | Yes      | Version of the assembler software, e.g. 3.15.5.                                                                                                                                                                                                                                                                                             |
| `coverage`             | Yes      | Estimated sequencing depth of the SAG.                                                                                                                                                                                                                                                                                                      |
| `platform`             | Yes      | Sequencing platform, or comma-separated list of platforms, e.g. `ILLUMINA`.                                                                                                                                                                                                                                                                 |
| `run_accession`        | No       | ENA run accession(s) of the reads used to generate the SAG. Written to the manifest as `RUN_REF`. Separate several runs with semicolons (e.g. `ERR000001;ERR000002`).                                                                                                                                                                       |
| `min_gap_length`       | No       | Minimum length of consecutive Ns to be considered a gap. Written to the manifest as `MINGAPLENGTH`.                                                                                                                                                                                                                                         |
| `molecule_type`        | No       | Molecule type: `genomic DNA`, `genomic RNA` or `viral cRNA`. Written to the manifest as `MOLECULETYPE`.                                                                                                                                                                                                                                     |
| `description`          | No       | Free text description of the SAG assembly, without tabs or line breaks. Written to the manifest as `DESCRIPTION`. Quote the value if it contains commas.                                                                                                                                                                                    |

[^1]: Either `sag_sample_accession` or all the mandatory [sample metadata columns](#sag-sample-registration) must be provided for each SAG.

#### SAG sample registration

When `sag_sample_accession` is empty, the pipeline registers a SAG sample with the [GSC MISAGS checklist (`ERC000048`)](https://www.ebi.ac.uk/ena/browser/view/ERC000048) from the columns below. They are ignored for SAGs with a `sag_sample_accession`. The submitted sample XML is saved in `sags/upload/samples/`.

| Column                       | Required[^2] | ERC000048 field                              | Description                                                                                                                                                                                              |
| ---------------------------- | ------------ | -------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tax_id`                     | Yes          | organism                                     | NCBI taxon ID of the SAG organism, at species rank or below (e.g. an `uncultured <genus> sp.` taxon). See the [ENA taxonomy documentation](https://ena-docs.readthedocs.io/en/latest/faq/taxonomy.html). |
| `metagenome`                 | Yes          | metagenomic source                           | Metagenome taxon name, e.g. `marine metagenome` (`metagenome` alone is not accepted).                                                                                                                    |
| `sample_derived_from`        | Yes          | sample derived from                          | Accession(s) of the environmental sample(s) or run(s) the SAG was isolated from: one accession, a comma separated list or a range (e.g. `ERS000001-ERS000005`).                                          |
| `project_name`               | Yes          | project name                                 | Name of the project within which the sequencing was organized.                                                                                                                                           |
| `isolation_source`           | Yes          | isolation_source                             | Physical, environmental and/or local geographical source of the sample.                                                                                                                                  |
| `collection_date`            | Yes          | collection date                              | ISO 8601 date or interval, e.g. `2020-05-01`, or an INSDC missing value such as `not provided`.                                                                                                          |
| `latitude`                   | Yes          | geographic location (latitude)               | Decimal degrees (WGS84), e.g. `52.1`.                                                                                                                                                                    |
| `longitude`                  | Yes          | geographic location (longitude)              | Decimal degrees (WGS84), e.g. `-4.3`.                                                                                                                                                                    |
| `country`                    | Yes          | geographic location (country and/or sea)     | Country or sea from the [INSDC list](https://www.insdc.org/submitting-standards/country-qualifier-vocabulary/), e.g. `United Kingdom`.                                                                   |
| `broad_environment`          | Yes          | broad-scale environmental context            | e.g. `marine biome` (EnvO biome).                                                                                                                                                                        |
| `local_environment`          | Yes          | local environmental context                  | e.g. `coastal water body`.                                                                                                                                                                               |
| `environmental_medium`       | Yes          | environmental medium                         | e.g. `sea water` (EnvO environmental material).                                                                                                                                                          |
| `lysis_approach`             | Yes          | single cell or viral particle lysis approach | `chemical`, `combination`, `enzymatic` or `physical`.                                                                                                                                                    |
| `wga_amplification_approach` | Yes          | WGA amplification approach                   | `mda based` or `pcr based`.                                                                                                                                                                              |
| `sorting_technology`         | Yes          | sorting technology                           | `flow cytometric cell sorting`, `lazer-tweezing` (spelled as in the checklist), `microfluidics`, `micromanipulation`, `optical manipulation` or `other`.                                                 |
| `completeness`               | No           | completeness score                           | Completeness in %, 0-100.                                                                                                                                                                                |
| `contamination`              | No           | contamination score                          | Contamination in %, 0-100.                                                                                                                                                                               |
| `completeness_software`      | No           | completeness software                        | Tool used to estimate completeness and contamination, e.g. `CheckM2`.                                                                                                                                    |
| `assembly_quality`           | No           | assembly quality                             | One of the checklist values (low quality draft, high quality draft, finished); see `assets/schema_input_sags.json`. Quote it in CSV.                                                                     |
| `taxonomic_identity_marker`  | No           | taxonomic identity marker                    | Marker(s) used to assign the organism name, e.g. `16S rRNA gene`.                                                                                                                                        |
| `assembly_software`          | No           | assembly software                            | `{software};{version};{parameters}`. Defaults to `{assembler};{assembler_version}`.                                                                                                                      |

[^2]: Required only when `sag_sample_accession` is empty. Optional columns are the fields recommended by `ERC000048`.

The script `bin/register_sag_sample.py` can also be run on its own to register a SAG sample from a JSON file with these columns as keys (`--dry-run` writes the sample XML without submitting it).

### `sags` parameters and example

| Parameter      | Required | Description                                                                                                          |
| -------------- | -------- | -------------------------------------------------------------------------------------------------------------------- |
| `--upload_tpa` | No       | Mark SAGs as [third party assemblies (TPA)](../usage.md#third-party-assemblies-tpa) when required. Default: `false`. |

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

Example `sags` mode validation on the **TEST** server, run command with docker:

```bash
nextflow run nf-core/seqsubmit \
    -profile docker \
    --mode sags \
    --input samplesheet_sags.csv \
    --submission_study <your_study> \
    --webincli_mode validate \
    --test_upload \
    --outdir sags_submission
```

Example `sags` mode upload to **LIVE** server, run command with docker:

```bash
nextflow run nf-core/seqsubmit \
    -profile docker \
    --mode sags \
    --input samplesheet_sags.csv \
    --submission_study <your_study> \
    --test_upload false \
    --webincli_mode submit \
    --outdir sags_submission/
```

### Limitations

`sags` mode does not yet support the following:

- **Assembly quality, completeness and contamination scores, taxonomic identity marker**: the pipeline does not compute them. Provide them in the samplesheet when the pipeline registers the SAG sample, or set them when you register the sample yourself.
- **Single-contig SAGs**: FASTA files with only one contig are skipped and reported in `sags/invalid_fastas.tsv`. ENA treats them as chromosome-level assemblies, which follow a different submission procedure.
