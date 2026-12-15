//
// Subworkflow that validates input FASTA and filters out files with less than 2 contigs.
// Metatranscriptome assemblies (meta.assembly_type == 'metatranscriptome') are also checked against
// ENA transcriptome sequence rules: >= 200 bp, < 10% N, no runs of > 15 Ns, no terminal Ns.
//

/*
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    IMPORT FUNCTIONS / MODULES / SUBWORKFLOWS
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
*/

include { FALINT                           } from '../../../modules/nf-core/falint/main'
include { VALIDATE_METATRANSCRIPTOME_FASTA } from '../../../modules/local/validate_metatranscriptome_fasta/main'

/*
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    SUBWORKFLOW
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
*/

workflow FASTA_VALIDATION {

    take:
    input_fasta  // [meta, fasta_file]

    main:

    // --------- Filter fasta to have more than 1 contig
    fasta_split = input_fasta.branch { meta, fasta ->
        valid: fasta.countFasta() > 1
        shorter_than_one_contig: true
    }

    // --------- Check fasta files are properly formatted
    FALINT (
        fasta_split.valid
    )

    falint_passed = input_fasta.join(FALINT.out.success_log)
        .map { meta, fasta, _log ->
            [meta, fasta]
        }
        .branch { meta, _fasta ->
            metatranscriptome: meta.assembly_type == 'metatranscriptome'
            other: true
        }

    // --------- Check metatranscriptome sequences against ENA transcriptome rules
    // https://ena-docs.readthedocs.io/en/latest/submit/assembly/metatranscriptome.html
    VALIDATE_METATRANSCRIPTOME_FASTA (
        falint_passed.metatranscriptome
    )

    valid_fastas = falint_passed.other
        .mix(
            falint_passed.metatranscriptome
                .join(VALIDATE_METATRANSCRIPTOME_FASTA.out.success_log)
                .map { meta, fasta, _log ->
                    [meta, fasta]
                }
        )

    // Report failed
    invalid_fastas = fasta_split.valid
        .join(FALINT.out.error_log)
        .map { meta, fasta, _log ->
            [meta, fasta]
        }

    // Report rows: sample, fasta, reason. Strings end with a newline because the
    // VALIDATE_METATRANSCRIPTOME_FASTA error logs (already in this format, one row per rule broken:
    // metatranscriptome_rules_failed_<rule>) are appended as they are
    invalid_fastas_report = fasta_split.shorter_than_one_contig.map { meta, fasta ->
        "${meta.id}\t${fasta}\tless_than_1_contig\n"
    }

    falint_report = invalid_fastas.map { meta, fasta ->
        "${meta.id}\t${fasta}\tfalint_failed\n"
    }

    invalid_fastas_report
        .mix(falint_report)
        .mix(VALIDATE_METATRANSCRIPTOME_FASTA.out.error_log.map { _meta, error_log -> error_log })
        .collectFile(
            name: "${params.outdir}/${params.mode}/invalid_fastas.tsv",
            seed: "sample\tfasta\treason\n"
        )

    emit:
    valid_fastas = valid_fastas  // [meta, fasta_file]
}
