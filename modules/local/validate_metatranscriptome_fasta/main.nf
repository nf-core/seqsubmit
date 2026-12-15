/*
 * Validate metatranscriptome assembly FASTA against ENA transcriptome sequence rules:
 * no sequence shorter than 200 bp, < 10% N per sequence, no runs of > 15 Ns, no terminal Ns.
 * The FASTA is not modified: an assembly with any failing sequence gets an error log instead of a success log.
*/
process VALIDATE_METATRANSCRIPTOME_FASTA {

    label 'process_single'
    tag "${meta.id}"

    conda "${moduleDir}/environment.yml"
    container "${ workflow.containerEngine == 'singularity' && !task.ext.singularity_pull_docker_container ?
        'https://depot.galaxyproject.org/singularity/biopython:1.84':
        'quay.io/biocontainers/biopython:1.84' }"

    input:
    tuple val(meta), path(fasta)

    output:
    tuple val(meta), path('*.success.log'), emit: success_log, optional: true
    tuple val(meta), path('*.error.log')  , emit: error_log  , optional: true
    tuple val("${task.process}"), val('python'), eval('python --version 2>&1 | sed "s/Python //g"'), topic: versions

    when:
    task.ext.when == null || task.ext.when

    script:
    def args   = task.ext.args   ?: ''
    def prefix = task.ext.prefix ?: "${meta.id}"
    """
    validate_metatranscriptome_fasta.py \\
        --fasta ${fasta} \\
        --prefix ${prefix} \\
        --sample-id ${meta.id} \\
        ${args}
    """

    stub:
    def prefix = task.ext.prefix ?: "${meta.id}"
    """
    echo "All sequences in ${fasta} passed ENA metatranscriptome rules" > ${prefix}.success.log
    """
}
