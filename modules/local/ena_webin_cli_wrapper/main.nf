/*
 * ena-webin-cli wrapper script that runs ena-webin-cli and handles errors
*/
process ENA_WEBIN_CLI_WRAPPER {

    label 'process_low'
    tag "${meta.id}"

    conda "${moduleDir}/environment.yml"

    // ena-webin-cli 9.0.3 + mgnify-pipelines-toolkit 1.5.5
    container "${ workflow.containerEngine == 'singularity' && !task.ext.singularity_pull_docker_container ?
        'oras://community.wave.seqera.io/library/ena-webin-cli_mgnify-pipelines-toolkit:58f85570e2d736cd':
        'community.wave.seqera.io/library/ena-webin-cli_mgnify-pipelines-toolkit:2521e265e342b4ec' }"
    stageInMode 'copy'

    input:
    tuple val(meta), path(submission_item), path(manifest)
    val test_upload
    val webincli_mode
    val webincli_context

    output:
    tuple val(meta), path("*_accessions.tsv"),     emit: accessions,    optional: true // there is no file in mode=validate
    tuple val("${task.process}"), val('python'), eval('python --version 2>&1 | sed "s/Python //g"'), topic: versions
    tuple val("${task.process}"), val('ena-webin-cli'), eval('ena-webin-cli -version'),              topic: versions
    tuple val("${task.process}"), val('mgnify-pipelines-toolkit'), eval('python -c "import importlib.metadata; print(importlib.metadata.version(\'mgnify-pipelines-toolkit\'))"'), topic: versions

    when:
    task.ext.when == null || task.ext.when

    script:
    def args               = task.ext.args   ?: ""
    def prefix             = task.ext.prefix ?: "${meta.id}"
    def test_flag          = test_upload     ? "--test" : ""
    // Per-sample assembly type overrides the context given to the module:
    // metatranscriptome assemblies are submitted with the 'transcriptome' context, metagenome assemblies with 'genome'
    // https://ena-docs.readthedocs.io/en/latest/submit/assembly/metatranscriptome.html
    def assembly_type_contexts = [metagenome: 'genome', metatranscriptome: 'transcriptome']
    def context            = assembly_type_contexts[meta.assembly_type] ?: webincli_context

    """
    webin_cli_handler \\
      -m ${manifest} \\
      -o ${prefix}_accessions.tsv \\
      -c ${context} \\
      --mode ${webincli_mode} \\
      ${test_flag} \\
      ${args}
    """

    stub:
    def prefix = task.ext.prefix ?: "${meta.id}"
    if (webincli_mode == "submit") {
        """
        touch ${prefix}_accessions.tsv
        """
    }
    // there is no file for mode=validate
}
