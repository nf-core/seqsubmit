/*
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    IMPORT MODULES / SUBWORKFLOWS / FUNCTIONS
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
*/

include { GENERATE_SAG_MANIFEST                 } from '../modules/local/generate_sag_manifest/main'
include { REGISTERSTUDY                         } from '../modules/local/registerstudy/main'
include { ENA_WEBIN_CLI_WRAPPER as SUBMIT       } from '../modules/local/ena_webin_cli_wrapper'

include { FIND_CONCATENATE as CONCAT_ACCESSIONS } from '../modules/nf-core/find/concatenate/main'

include { FASTA_VALIDATION                      } from '../subworkflows/local/fasta_validation/main'

/*
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    RUN THE WORKFLOW
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
*/

//
// Submission of single-cell amplified genomes (SAGs).
// Each SAG is submitted under an ENA sample that the user has already registered,
// so the workflow only validates the FASTA, writes the manifest and uploads it.
//
workflow SAGUPLOAD {

    take:
    ch_samplesheet       // channel: [ val(meta), path(fasta) ] read in from --input
    submission_study     // val: accession of the study to submit to (optional)
    study_metadata       // val: path to study metadata file for study creation (used if no submission_study provided)
    upload_tpa           // val: upload as TPA (Third Party Annotation)
    test_upload          // val: true for test upload mode
    webincli_mode        // val: either 'validate' or 'submit' to specify WebinCLI mode of operation
    release_date         // val: keep submitted data private until given date
    center_name          // val: name of submitting institution

    main:

    def ch_multiqc_files = channel.empty()

    // --------- Check fasta files are properly formatted and have at least 2 contigs
    FASTA_VALIDATION (
        ch_samplesheet
    )

    // --------- Register study if accession was not provided via --submission_study
    def study_accession_ch
    if (submission_study) {
        study_accession_ch = channel.value(submission_study)
    } else {
        REGISTERSTUDY(
            // Only register a study when at least one SAG passed validation
            FASTA_VALIDATION.out.valid_fastas.first().map { _it -> [[id: "study"], file(study_metadata)] },
            test_upload,
            release_date,
            center_name
        )

        study_accession_ch = REGISTERSTUDY.out.accessions
            .map { _meta, json ->
                def data = new groovy.json.JsonSlurper().parse(json)
                data.submitted[0]?.accession
            }
            .first()
    }

    // --------- Generate one Webin-CLI genome manifest per SAG
    GENERATE_SAG_MANIFEST (
        FASTA_VALIDATION.out.valid_fastas,
        study_accession_ch,
        upload_tpa
    )

    // --------- Upload data to ENA
    SUBMIT (
        FASTA_VALIDATION.out.valid_fastas.join(GENERATE_SAG_MANIFEST.out.manifest),
        test_upload,
        webincli_mode,
        "genome"
    )

    // Concatenate accessions into single file to publish
    CONCAT_ACCESSIONS (
        SUBMIT.out.accessions.map { _meta, file -> file }.collect().map { files -> [ [id: "sags_accessions"], files ] },
        'true' // skip_header - we want to keep the header from the first file and skip it for the rest
    )

    // --------- Collect files for the MultiQC report
    ch_multiqc_files = ch_multiqc_files.mix(CONCAT_ACCESSIONS.out.file_out.map { _meta, file -> file })

    emit:
    multiqc_files = ch_multiqc_files // channel: files to include in the MultiQC report
}

/*
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    THE END
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
*/
