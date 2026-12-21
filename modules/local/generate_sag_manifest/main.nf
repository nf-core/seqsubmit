process GENERATE_SAG_MANIFEST {
    tag "${meta.id}"
    label 'process_single'

    conda "${moduleDir}/environment.yml"
    container "${ workflow.containerEngine == 'singularity' && !task.ext.singularity_pull_docker_container ?
        'https://community-cr-prod.seqera.io/docker/registry/v2/blobs/sha256/aa/aadcc4a9e49e35cbf5578070bcfde2e1e3681f940df8f987b89926ebc1902a8b/data' :
        'community.wave.seqera.io/library/bash_gzip:f1472fc3c0f46d9c' }"

    input:
    tuple val(meta), path(fasta)
    val(study_accession)
    val(is_tpa)

    output:
    tuple val(meta), path("*.manifest"), emit: manifest
    tuple val("${task.process}"), val('bash'), eval('bash --version | head -n1 | sed "s/.*version //; s/ .*//"'), topic: versions

    when:
    task.ext.when == null || task.ext.when

    script:
    def prefix = task.ext.prefix ?: "${meta.id}"
    // ENA SAG manifest: https://ena-docs.readthedocs.io/en/latest/submit/assembly/environmental-sag.html#manifest-file
    def assembly_type = task.ext.assembly_type ?: 'Environmental Single-Cell Amplified Genome (SAG)'
    // free text: escape single quotes for the single-quoted shell argument below
    def description   = meta.description ? meta.description.toString().trim().replace("'", "'\\''") : ''
    def run_refs      = meta.run_accession ? meta.run_accession.toString().split(';')*.trim().findAll().join(',') : ''
    // optional manifest fields, given as extra key/value pairs to the same printf
    def optional_fields = [
        meta.min_gap_length ? "MINGAPLENGTH  '${meta.min_gap_length}'" : null,
        meta.molecule_type  ? "MOLECULETYPE  '${meta.molecule_type}'"  : null,
        description         ? "DESCRIPTION   '${description}'"         : null,
        run_refs ? "RUN_REF       '${run_refs}'" : null,
        is_tpa   ? "TPA           'true'"        : null
    ].findAll().collect { field -> "        ${field} \\\n" }.join('')
    """
    printf '%s\\t%s\\n' \\
        STUDY         '${study_accession}' \\
        SAMPLE        '${meta.sag_sample_accession}' \\
        ASSEMBLYNAME  '${meta.id}' \\
        ASSEMBLY_TYPE 'Environmental Single-Cell Amplified Genome (SAG)' \\
        COVERAGE      '${meta.coverage}' \\
        PROGRAM       '${meta.assembler} v${meta.assembler_version}' \\
        PLATFORM      '${meta.platform}' \\
        FASTA         '${fasta.name}' \\
${optional_fields}        > ${prefix}.manifest
    """

    stub:
    def prefix = task.ext.prefix ?: "${meta.id}"
    """
    touch ${prefix}.manifest
    """
}
