process REGISTER_SAG_SAMPLE {
    tag "${meta.id}"
    label 'process_single'

    conda "${moduleDir}/environment.yml"
    container "${ workflow.containerEngine == 'singularity' && !task.ext.singularity_pull_docker_container ?
        'oras://community.wave.seqera.io/library/pip_requests_retry:d07e257656d938ab' :
        'community.wave.seqera.io/library/pip_requests_retry:eb16563fc2cb641f' }"

    input:
    val(meta)
    val(test)
    val(center_name)

    output:
    tuple val(meta), env('SAG_SAMPLE_ACCESSION'), emit: accession
    tuple val(meta), path("*_sample.xml"),        emit: xml
    tuple val("${task.process}"), val('python'), eval('python --version 2>&1 | sed "s/Python //g"'), topic: versions
    tuple val("${task.process}"), val('requests'), eval('python -c "import requests; print(requests.__version__)"'), topic: versions
    tuple val("${task.process}"), val('retry'), eval('python -c "import importlib.metadata; print(importlib.metadata.version(\'retry\'))"'), topic: versions

    when:
    task.ext.when == null || task.ext.when

    script:
    def args            = task.ext.args ?: ''
    def prefix          = task.ext.prefix ?: "${meta.id}"
    def test_arg        = test ? "--test" : ""
    def center_name_arg = center_name ? "--center-name '${center_name}'" : ""
    // SAG metadata (samplesheet columns) for the ERC000048 sample, written with a quoted heredoc so no shell expansion happens
    def metadata_json   = groovy.json.JsonOutput.toJson(meta)
    """
    cat <<-'END_JSON' > ${prefix}_metadata.json
    ${metadata_json}
    END_JSON

    register_sag_sample.py \\
        --metadata ${prefix}_metadata.json \\
        --output ${prefix}_sample_accession.txt \\
        --xml ${prefix}_sample.xml \\
        ${test_arg} \\
        ${center_name_arg} \\
        ${args}

    SAG_SAMPLE_ACCESSION=\$(cat ${prefix}_sample_accession.txt)
    """

    stub:
    def prefix = task.ext.prefix ?: "${meta.id}"
    """
    touch ${prefix}_sample.xml
    SAG_SAMPLE_ACCESSION=ERS0000000
    """
}
