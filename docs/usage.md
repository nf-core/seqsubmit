# nf-core/seqsubmit: Usage

## :warning: Please read this documentation on the nf-core website: [https://nf-co.re/seqsubmit/usage](https://nf-co.re/seqsubmit/usage)

> _Documentation of pipeline parameters is generated automatically from the pipeline schema and can no longer be found in markdown files._

## Table of Contents

- [Introduction](#introduction)
- [Before you start](#before-you-start)
- [Submission study](#submission-study)
- [Production vs Test submission](#production-vs-test-submission)
- [Data privacy](#data-privacy)
- [Third party assemblies (TPA)](#third-party-assemblies-tpa)
- [Mode-specific documentation](#mode-specific-documentation)
- [Scalability](#scalability)
- [Running the pipeline](#running-the-pipeline)
- [Core Nextflow arguments](#core-nextflow-arguments)
- [Custom configuration](#custom-configuration)
- [Running in the background](#running-in-the-background)
- [Nextflow memory requirements](#nextflow-memory-requirements)

## Introduction

`nf-core/seqsubmit` is a Nextflow pipeline for submitting sequence data to ENA.

The pipeline supports the following data types, selected via the `--mode` parameter:

- `reads` — raw sequencing reads
- `metagenomic_assemblies` — metagenomic assemblies
- `mags` — metagenome-assembled genomes (MAGs)
- `bins` — metagenomic bins
- `sags` — single-cell amplified genomes (SAGs) submitted under already registered samples

Each mode has its own samplesheet _structure_, _prerequisites_, _parameters_, and _limitations_, documented on a separate page — see [Mode-specific documentation](#mode-specific-documentation).

## Before you start

Before running the pipeline in any mode, make sure that:

- Nextflow `>=25.04.0` is available.
- You have a Webin account registered at <https://www.ebi.ac.uk/ena/submit/webin/login>.

  Set your Webin credentials as Nextflow secrets:

  ```bash
  nextflow secrets set ENA_WEBIN "Webin-XXX"
  nextflow secrets set ENA_WEBIN_PASSWORD "XXX"
  ```

  Make sure to replace the values above with your own credentials.

- Provide either a study accession or a study registration metadata file for the study the submission will be associated with. See the [Submission study](#submission-study) section below for details.

- Depending on the chosen mode, samples, reads, or metagenomic assemblies must be pre-submitted to ENA to obtain the corresponding accessions, which you then reference in your submission. Refer to the relevant mode section below for details.

## Submission study

All data submitted through this pipeline must be associated with an ENA study (project). You have two options:

### Option 1 — Use an existing study

If you already have an ENA study, pass its accession (starting with `PRJ` or `ERP`) via `--submission_study`:

```bash
--submission_study PRJEB12345
```

You can create a study manually via the [Webin Portal](https://www.ebi.ac.uk/ena/submit/webin/login) following [these instructions](https://ena-docs.readthedocs.io/en/latest/submit/study/interactive.html) and then use the assigned study accession.

### Option 2 — Register a new study automatically

Provide a study metadata file via `--study_metadata` and the pipeline will register the study with ENA before submitting your data:

```bash
--study_metadata study_metadata.json
```

The pipeline accepts JSON, CSV, and TSV formats.

#### JSON formats

Single study as a flat object:

```json
{
  "alias": "study-gut-2026",
  "study_title": "Gut microbiome study",
  "study_abstract": "Characterisation of gut microbial communities"
}
```

#### CSV format

```csv
alias,study_title,study_abstract
study-gut-2026,Gut microbiome study,Characterisation of gut microbial communities
```

#### TSV format

```tsv
alias	study_title	study_abstract
study-soil-2026	Soil microbiome study	Survey of soil microbiota
```

#### Study metadata fields

| Field                 | Required | Description                                                                  |
| --------------------- | -------- | ---------------------------------------------------------------------------- |
| `study_title`         | Yes      | Descriptive title of the study.                                              |
| `alias`               | Yes      | Unique project alias within your Webin account. Max length is 50 characters. |
| `study_abstract`      | No       | Free-text abstract describing the study.                                     |
| `study_description`   | No       | Alternative to `study_abstract`.                                             |
| `project_name`        | No       | Project name. Defaults to `study_title`.                                     |
| `existing_study_type` | No       | ENA study type (e.g. `Metagenomics`, `Other`).                               |
| `new_study_type`      | No       | Custom study type. Only used when `existing_study_type` is set to `Other`.   |

## Production vs Test submission

Real data submissions are always uploaded to the **ENA Production** server (alternatively called LIVE).

If you want to test the submission process without making a permanent submission, you can use the ENA Test server (alternatively called TEST). This allows you to create all the necessary records (e.g. studies and samples) and upload your data for testing. Submissions to the TEST server are automatically deleted after 24 hours. Check [ENA documentation](https://ena-docs.readthedocs.io/en/latest/submit/general-guide/interactive.html) for more information.

Alternatively, you can use _validation_ mode to check whether your submission files are valid without uploading any data to either the TEST or LIVE server. This is particularly useful during development and for checking files before a real submission. Those procedures are controlled with `--test_upload` and `--webincli_mode` arguments described in [Running the pipeline](#running-the-pipeline).

| `--test_upload` | `--webincli_mode` | Action                                                                             |
| --------------- | ----------------- | ---------------------------------------------------------------------------------- |
| `false`         | `submit`          | Submission to LIVE server.                                                         |
| `true`          | `submit`          | Submission to TEST server. Pipeline default settings.                              |
| `false`         | `validate`        | Registration of records on LIVE server without upload. **Restricted combination**. |
| `true`          | `validate`        | Registration of records on TEST server without upload.                             |

## Data privacy

You can reference private ENA data if you have access to it via your Webin account (it was submitted previously under your credentials). To use private data accessions in your submission metadata, specify the `--is_private` flag. The pipeline will then use your provided Webin credentials to fetch the required metadata.

You can also control the privacy of your submitted data:

- If you provide an existing study via `--submission_study`, your submission will inherit the same privacy status as that study.
- If `--study-metadata` is provided, the pipeline will register a new study for you. By default, ENA keeps newly registered study private for 2 years. To make this new study public, you must specify a release date using `--release_date YYYY-MM-DD` (up to 2 years from the current date). You can also change the release date of your study in your Webin account on [submission portal](https://www.ebi.ac.uk/ena/submit/webin/).

| Example                                                                                                                                                               | Source Data | Submission Visibility | Required Arguments                       | Result                                                |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------- | --------------------- | ---------------------------------------- | ----------------------------------------------------- |
| Assemblies generated from public reads. Assemblies should be public immediately after submission                                                                      | public      | public                | –                                        | SUCCESS                                               |
| Assemblies generated from public reads. Assemblies should remain private until 1 July 2028 submission                                                                 | public      | private               | `--release_date 2028-07-01`              | SUCCESS                                               |
| Bins generated from private reads and assemblies. Bins should be public after submission. User **has access** to the reads and assemblies via Webin account           | private     | public                | `--is_private`                           | SUCCESS                                               |
| Bins generated from private reads and assemblies. Bins should remain private until 1 July 2028. User **has access** via Webin account                                 | private     | private               | `--is_private --release_date 2028-07-01` | SUCCESS                                               |
| MAGs generated from private reads and assemblies. MAGs should be public after submission. User **does not have access** to the reads and assemblies via Webin account | private     | public                | –                                        | ERROR (submission can only reference accessible data) |

## Third party assemblies (TPA)

A Third PArty (TPA) Assembly record is an assembly or reassembly built from primary sequence data that has already been submitted to an INSDC database (ENA, GenBank, or DDBJ), rather than newly generated sequence data. TPA records must be built entirely from publicly available accessions or public sequencing reads — they cannot incorporate proprietary or unpublished data, and any newly generated sequence they contain must first be released as a primary submission in its own right.

If you use `metagenomic_assemblies`, `mags`, `bins` or `sags` mode to submit data assembled from public data you did not generate yourself, use `--upload_tpa` to flag the submission as a TPA.

See [ENA's data policies](https://www.ebi.ac.uk/ena/browser/about/policies) for further guidance on when a TPA designation applies to your submission.

## Mode-specific documentation

This page covers settings shared by all modes. Before running the pipeline, also read the page for the mode you want to use. Each one describes the mode's prerequisites, samplesheet format, extra parameters with an example command, and limitations.

| Mode                     | Data submitted                                  | Documentation                                      |
| ------------------------ | ----------------------------------------------- | -------------------------------------------------- |
| `reads`                  | Raw sequencing reads                            | [Reads mode](usage/reads.md)                       |
| `metagenomic_assemblies` | Metagenomic assemblies, including co-assemblies | [Metagenomic assemblies mode](usage/assemblies.md) |
| `mags`, `bins`           | Metagenome-assembled genomes and bins           | [MAGs and bins modes](usage/genomes.md)            |
| `sags`                   | Single-cell amplified genomes                   | [SAGs mode](usage/sags.md)                         |

## Scalability

Some processes in this pipeline are resource intensive — in particular coverage calculation (CoverM), quality assessment (CheckM2, EukCC, BUSCO), and taxonomic classification of MAGs/bins (BAT or GTDB-Tk). For real-world data, these steps should be run on an HPC cluster or another compute environment with sufficient CPU, memory, and job scheduling capacity, rather than on a single local machine.

Depending on the resources available on your machine or cluster, you will likely need to adapt the Nextflow configuration to limit the maximum number of concurrently running jobs and other resource settings using [resourceLimits](https://nf-co.re/docs/developing/institutional-profiles/configuration#resource-limits) in a custom config, so that the pipeline does not try to claim more resources than are actually available. See the [nf-core configuration documentation](https://nf-co.re/docs/usage/getting_started/configuration) for guidance on writing a custom config for your infrastructure.

When submitting a large number of records, be aware that ENA recommends limiting submissions to 5000 per day to avoid overfilling their processing queue. If you need to submit more than this, consider splitting your samplesheet and spreading the submission across several days.

## Running the pipeline

General command template:

```bash
nextflow run nf-core/seqsubmit \
    -profile <docker/singularity/...> \
    --mode <mags|bins|sags|metagenomic_assemblies|reads> \
    --input <samplesheet.csv> \
    --center_name <your_organisation> \
    --submission_study <your_study> \
    --outdir <outdir>
```

> [!WARNING]
> If Nextflow interprets boolean arguments as strings, set `NXF_SYNTAX_PARSER=v1` before running the execution command.

<!-- COMMON_PARAMS:START -->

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

Each mode also has additional parameters and an example command — see the page for your mode under [Mode-specific documentation](#mode-specific-documentation).

If you wish to repeatedly use the same parameters for multiple runs, rather than specifying each flag in the command, you can specify these in a params file.

Pipeline settings can be provided in a `yaml` or `json` file via `-params-file <file>`.

> [!WARNING]
> Do not use `-c <file>` to specify parameters as this will result in errors. Custom config files specified with `-c` must only be used for [tuning process resource specifications](https://nf-co.re/docs/running/run-pipelines#configuring-pipelines), other infrastructural tweaks (such as output directories), or module arguments (args).

The above pipeline run specified with a params file in yaml format:

```bash
nextflow run nf-core/seqsubmit -profile docker -params-file params.yaml
```

with:

```yaml title="params.yaml"
input: './samplesheet.csv'
outdir: './results/'
<...>
```

You can also generate such `YAML`/`JSON` files via [nf-core/launch](https://nf-co.re/launch).

### Updating the pipeline

When you run the above command, Nextflow automatically pulls the pipeline code from GitHub and stores it as a cached version. When running the pipeline after this, it will always use the cached version if available - even if the pipeline has been updated since. To make sure that you're running the latest version of the pipeline, make sure that you regularly update the cached version of the pipeline:

```bash
nextflow pull nf-core/seqsubmit
```

### Reproducibility

It is a good idea to specify the pipeline version when running the pipeline on your data. This ensures that a specific version of the pipeline code and software are used when you run your pipeline. If you keep using the same tag, you'll be running the same version of the pipeline, even if there have been changes to the code since.

First, go to the [nf-core/seqsubmit releases page](https://github.com/nf-core/seqsubmit/releases) and find the latest pipeline version - numeric only (eg. `1.3.1`). Then specify this when running the pipeline with `-r` (one hyphen) - eg. `-r 1.3.1`. Of course, you can switch to another version by changing the number after the `-r` flag.

This version number will be logged in reports when you run the pipeline, so that you'll know what you used when you look back in the future. For example, at the bottom of the MultiQC reports.

To further assist in reproducibility, you can use share and reuse [parameter files](#running-the-pipeline) to repeat pipeline runs with the same settings without having to write out a command with every single parameter.

> [!TIP]
> If you wish to share such profile (such as upload as supplementary material for academic publications), make sure to NOT include cluster specific paths to files, nor institutional specific profiles.

## Core Nextflow arguments

> [!NOTE]
> These options are part of Nextflow and use a _single_ hyphen (pipeline parameters use a double-hyphen)

### `-profile`

Use this parameter to choose a configuration profile. Profiles can give configuration presets for different compute environments.

Several generic profiles are bundled with the pipeline which instruct the pipeline to use software packaged using different methods (Docker, Singularity, Podman, Shifter, Charliecloud, Apptainer, Conda) - see below.

> [!IMPORTANT]
> We highly recommend the use of Docker or Singularity containers for full pipeline reproducibility, however when this is not possible, Conda is also supported.

The pipeline also dynamically loads configurations from [https://github.com/nf-core/configs](https://github.com/nf-core/configs) when it runs, making multiple config profiles for various institutional clusters available at run time. For more information and to check if your system is supported, please see the [nf-core/configs documentation](https://github.com/nf-core/configs#documentation).

Note that multiple profiles can be loaded, for example: `-profile test,docker` - the order of arguments is important!
They are loaded in sequence, so later profiles can overwrite earlier profiles.

If `-profile` is not specified, the pipeline will run locally and expect all software to be installed and available on the `PATH`. This is _not_ recommended, since it can lead to different results on different machines dependent on the computer environment.

- `test`
  - A profile with a complete configuration for automated testing
  - Includes links to test data so needs no other parameters
- `docker`
  - A generic configuration profile to be used with [Docker](https://docker.com/)
- `singularity`
  - A generic configuration profile to be used with [Singularity](https://sylabs.io/docs/)
- `podman`
  - A generic configuration profile to be used with [Podman](https://podman.io/)
- `shifter`
  - A generic configuration profile to be used with [Shifter](https://nersc.gitlab.io/development/shifter/how-to-use/)
- `charliecloud`
  - A generic configuration profile to be used with [Charliecloud](https://charliecloud.io/)
- `apptainer`
  - A generic configuration profile to be used with [Apptainer](https://apptainer.org/)
- `wave`
  - A generic configuration profile to enable [Wave](https://seqera.io/wave/) containers. Use together with one of the above (requires Nextflow `24.03.0-edge` or later).
- `conda`
  - A generic configuration profile to be used with [Conda](https://conda.io/docs/). Please only use Conda as a last resort i.e. when it's not possible to run the pipeline with Docker, Singularity, Podman, Shifter, Charliecloud, or Apptainer.

### `-resume`

Specify this when restarting a pipeline. Nextflow will use cached results from any pipeline steps where the inputs are the same, continuing from where it got to previously. For input to be considered the same, not only the names must be identical but the files' contents as well. For more info about this parameter, see [this blog post](https://www.nextflow.io/blog/2019/demystifying-nextflow-resume.html).

You can also supply a run name to resume a specific run: `-resume [run-name]`. Use the `nextflow log` command to show previous run names.

### `-c`

Specify the path to a specific config file (this is a core Nextflow command). See the [nf-core website documentation](https://nf-co.re/usage/configuration) for more information.

## Custom configuration

### Resource requests

Whilst the default requirements set within the pipeline will hopefully work for most people and with most input data, you may find that you want to customise the compute resources that the pipeline requests. Each step in the pipeline has a default set of requirements for number of CPUs, memory and time. For most of the pipeline steps, if the job exits with any of the error codes specified [here](https://github.com/nf-core/rnaseq/blob/4c27ef5610c87db00c3c5a3eed10b1d161abf575/conf/base.config#L18) it will automatically be resubmitted with higher resources request (2 x original, then 3 x original). If it still fails after the third attempt then the pipeline execution is stopped.

To change the resource requests, please see the [max resources](https://nf-co.re/docs/running/configuration/nextflow-for-your-system#set-max-resources) and [customise process resources](https://nf-co.re/docs/running/configuration/nextflow-for-your-system#customize-process-resources) section of the nf-core website.

### Custom Containers

In some cases, you may wish to change the container or conda environment used by a pipeline steps for a particular tool. By default, nf-core pipelines use containers and software from the [biocontainers](https://biocontainers.pro/) or [bioconda](https://bioconda.github.io/) projects. However, in some cases the pipeline specified version maybe out of date.

To use a different container from the default container or conda environment specified in a pipeline, please see the [updating tool versions](https://nf-co.re/docs/running/configuration/nextflow-for-your-system#update-tool-versions) section of the nf-core website.

### Custom Tool Arguments

A pipeline might not always support every possible argument or option of a particular tool used in pipeline. Fortunately, nf-core pipelines provide some freedom to users to insert additional parameters that the pipeline does not include by default.

To learn how to provide additional arguments to a particular tool of the pipeline, please see the [customising tool arguments](https://nf-co.re/docs/running/configuration/nextflow-for-your-system#modifying-tool-arguments) section of the nf-core website.

### nf-core/configs

In most cases, you will only need to create a custom config as a one-off but if you and others within your organisation are likely to be running nf-core pipelines regularly and need to use the same settings regularly it may be a good idea to request that your custom config file is uploaded to the `nf-core/configs` git repository. Before you do this please can you test that the config file works with your pipeline of choice using the `-c` parameter. You can then create a pull request to the `nf-core/configs` repository with the addition of your config file, associated documentation file (see examples in [`nf-core/configs/docs`](https://github.com/nf-core/configs/tree/master/docs)), and amending [`nfcore_custom.config`](https://github.com/nf-core/configs/blob/master/nfcore_custom.config) to include your custom profile.

See the main [Nextflow documentation](https://www.nextflow.io/docs/latest/config.html) for more information about creating your own configuration files.

If you have any questions or issues please send us a message on [Slack](https://nf-co.re/join/slack) on the [`#configs` channel](https://nfcore.slack.com/channels/configs).

## Running in the background

Nextflow handles job submissions and supervises the running jobs. The Nextflow process must run until the pipeline is finished.

The Nextflow `-bg` flag launches Nextflow in the background, detached from your terminal so that the workflow does not stop if you log out of your session. The logs are saved to a file.

Alternatively, you can use `screen` / `tmux` or similar tool to create a detached session which you can log back into at a later time.
Some HPC setups also allow you to run nextflow within a cluster job submitted your job scheduler (from where it submits more jobs).

## Nextflow memory requirements

In some cases, the Nextflow Java virtual machines can start to request a large amount of memory.
We recommend adding the following line to your environment to limit this (typically in `~/.bashrc` or `~./bash_profile`):

```bash
NXF_OPTS='-Xms1g -Xmx4g'
```
