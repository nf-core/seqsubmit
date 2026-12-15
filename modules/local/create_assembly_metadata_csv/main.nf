process CREATE_ASSEMBLY_METADATA_CSV {
    tag "${meta.id}"
    label 'process_single'

    conda "${moduleDir}/environment.yml"
    container "${ workflow.containerEngine == 'singularity' && !task.ext.singularity_pull_docker_container ?
        'oras://community.wave.seqera.io/library/bash:5.2.37--06dbc4169cb39ae0' :
        'community.wave.seqera.io/library/bash:5.2.37--ae00789afb795adf' }"

    input:
    tuple val(meta), path(fasta)

    output:
    tuple val(meta), path("${meta.id}_assembly_metadata.csv"), emit: csv
    tuple val("${task.process}"), val('bash'), eval('bash --version | head -n1 | sed "s/.*version //; s/ .*//"'), topic: versions

    when:
    task.ext.when == null || task.ext.when

    script:
    // column names read by assembly_uploader (assembly_manifest --data); MinGapLength, MoleculeType and
    // Description are optional there and only written to the manifest when not empty (assembly_uploader >= 1.3.8)
    def header = 'Runs,Coverage,Assembler,Version,Filepath,Sample,Library,MinGapLength,MoleculeType,Description'
    // Format run accessions: wrap in quotes if it's a list (co-assembly) or single value
    def runs_joined = meta.run_accession instanceof List ? meta.run_accession.join(',') : meta.run_accession
    def runs = "\"${runs_joined}\""
    def row = [
        runs,
        meta.coverage,
        meta.assembler,
        meta.assembler_version,
        fasta.name,
        '',    // Sample column is filled later for co-assemblies that require virtual sample registration
        meta.assembly_type ?: 'metagenome',  // it would be applied by schema, but still needed as safe case for tests
        meta.min_gap_length ?: '',
        meta.molecule_type  ?: '',
        // free text: quote for CSV (it can contain commas), doubling any inner double quotes
        meta.description ? "\"${meta.description.toString().replace('"', '""')}\"" : ''
    ].join(',')
    """
    cat <<-'END_CSV' > ${meta.id}_assembly_metadata.csv
    ${header}
    ${row}
    END_CSV
    """

    stub:
    """
    touch ${meta.id}_assembly_metadata.csv
    """
}
