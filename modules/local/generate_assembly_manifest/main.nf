process GENERATE_ASSEMBLY_MANIFEST {
    tag "$meta.id"
    label 'process_single'

    conda "${moduleDir}/environment.yml"
    container "${ workflow.containerEngine == 'singularity' && !task.ext.singularity_pull_docker_container ?
        'https://depot.galaxyproject.org/singularity/assembly_uploader:1.3.6--pyhdfd78af_0':
        'quay.io/microbiome-informatics/assembly-uploader:v1.3.8-8865b78' }"

    input:
    tuple val(meta), path(assembly_fasta), path(data_csv)
    val(assembly_study)
    val(is_tpa)
    val(test_upload)
    val(is_private)

    output:
    // assembly_uploader >= 1.3.8 writes JSON manifests (*.manifest.json) by default,
    // and text manifests (*.manifest) with --create-text-manifest (or in versions < 1.3.8)
    tuple val(meta), path("${assembly_study}_upload/*.manifest{,.json}"), emit: manifest
    tuple val("${task.process}"), val('assembly_uploader'), eval("assembly_manifest --version | sed 's/assembly_uploader //'"), topic: versions

    when:
    task.ext.when == null || task.ext.when

    script:
    def args = task.ext.args ?: ''
    def prefix = task.ext.prefix ?: "${meta.id}"
    def tpa = is_tpa ? "--tpa" : ""
    def test_flag = test_upload ? "--test" : ""
    def is_private_flag = is_private ? "--private" : ""
    """
    assembly_manifest \\
        --study ${assembly_study} \\
        --data ${data_csv} \\
        --assembly_study ${assembly_study} \\
        --output-dir "." \\
        ${tpa} \\
        ${test_flag} \\
        ${is_private_flag} \\
        ${args}
    """

    stub:
    def args = task.ext.args ?: ''
    def prefix = task.ext.prefix ?: "${meta.id}"
    def manifest_suffix = args.contains('--create-text-manifest') ? '.manifest' : '.manifest.json'
    """
    mkdir ${assembly_study}_upload/
    touch ${assembly_study}_upload/test${manifest_suffix}
    """
}
