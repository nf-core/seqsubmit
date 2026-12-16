#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import hashlib
import logging
import os
import time
import xml.etree.ElementTree as ET
import re

import requests
from requests.auth import HTTPBasicAuth
from retry import retry

logger = logging.getLogger("register_coassembly_sample")


PORTAL_SEARCH_API = "https://www.ebi.ac.uk/ena/portal/api/search"

CHECKLIST = "ERC000011"
CHECKLIST_XML_API = f"https://www.ebi.ac.uk/ena/browser/api/xml/{CHECKLIST}"
TAXONOMY_API = "https://www.ebi.ac.uk/ena/taxonomy/rest/tax-id"

# ENA Portal API fields retrieved for runs and samples
RUN_SAMPLE_FIELDS = ["sample_accession", "secondary_sample_accession"]
SAMPLE_METADATA_FIELDS = ["country", "collection_date", "tax_id", "scientific_name"]

TEST_SUBMIT_URL = "https://wwwdev.ebi.ac.uk/ena/submit/drop-box/submit/"
PROD_SUBMIT_URL = "https://www.ebi.ac.uk/ena/submit/drop-box/submit/"

# Keep in sync with sample_accession in assets/schema_input_assembly.json
INSDC_BIOSAMPLE_ACCESSION_REGEX = re.compile(
    r"^SAM(N|D|E|EA)[0-9]{6,}$"
)
INSDC_SECONDARY_SAMPLE_ACCESSION_REGEX = re.compile(
    r"^(E|D|S)RS[0-9]{6,}$"
)
EXISTING_ACCESSION_IN_ERROR_REGEX = re.compile(
    r'accession:\s*"([A-Z]+[0-9]+)"',
    re.IGNORECASE,
)

DEFAULT_NA_VALUE = "not provided"


class CoassemblyRegistrationError(RuntimeError):
    """Raised for hard validation/submission errors."""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Register co-assembly samples.")
    parser.add_argument("--input", required=True, help="Input assembly metadata CSV")
    parser.add_argument("--output", required=True, help="Output assembly metadata CSV")
    parser.add_argument(
        "--test",
        action="store_true",
        help="Register sample using the test submission endpoint",
    )
    parser.add_argument(
        "--private",
        action="store_true",
        help="Source runs/samples are private: query the ENA Portal API with Webin auth (ENA_WEBIN/ENA_WEBIN_PASSWORD)",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable verbose debug logging",
    )
    parser.add_argument("--default-country", type=str, help="Default country to use if values differ or are missing.")
    parser.add_argument("--default-date", type=str, help="Default collection date to use if values differ or are missing.")
    parser.add_argument("--default-taxid", type=str, help="Default taxon ID to use if values differ or are missing. The scientific name is fetched from ENA taxonomy.")
    return parser.parse_args()


def setup_logging(debug: bool) -> None:
    """Configure logging level and format based on CLI flags."""
    level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(level=level, format="%(levelname)s: %(message)s", force=True)
    if debug:
        logging.getLogger("requests").setLevel(logging.INFO)
        logging.getLogger("urllib3").setLevel(logging.INFO)
        logging.getLogger("requests.packages.urllib3").setLevel(logging.INFO)
    logger.debug("Debug logging enabled")


def get_credentials() -> tuple[str, str]:
    username = os.environ.get("ENA_WEBIN", "").strip()
    password = os.environ.get("ENA_WEBIN_PASSWORD", "").strip()
    if not username or not password:
        raise CoassemblyRegistrationError(
            "Missing credentials. Set ENA_WEBIN/ENA_WEBIN_PASSWORD."
        )
    return username, password


@retry(tries=3, delay=2, backoff=2)
def get_xml(url: str) -> ET.Element:
    logger.debug(f"Requesting XML URL: {url}")
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    return ET.fromstring(response.content)

@retry(tries=3, delay=2, backoff=2)
def get_json(url: str, params: dict[str, str], auth: HTTPBasicAuth | None = None) -> list[dict[str, str]]:
    prepared = requests.Request("GET", url, params=params).prepare()
    logger.debug(f"Requesting JSON URL ({'with' if auth else 'without'} Webin auth): {prepared.url}")
    response = requests.get(url, params=params, auth=auth, timeout=60)
    response.raise_for_status()
    if not response.text.strip():
        return []
    result = response.json()
    if isinstance(result, dict) and "message" in result:
        raise CoassemblyRegistrationError(f"ENA Portal API error: {result['message']}")
    return result


def search_portal(result: str, query: str, fields: list[str], private: bool = False) -> list[dict[str, str]]:
    """
    Query the ENA Portal API.

    When `private` is set, the request is authenticated with the Webin account
    (ENA_WEBIN/ENA_WEBIN_PASSWORD), which also returns private records owned by it.
    """
    params = {"result": result, "query": query, "fields": ",".join(fields), "format": "json"}
    if not private:
        return get_json(PORTAL_SEARCH_API, params=params)

    username, password = get_credentials()
    try:
        return get_json(PORTAL_SEARCH_API, params=params, auth=HTTPBasicAuth(username, password))
    except requests.HTTPError as exc:
        # ENA returns a 500 (not 401) for invalid Webin credentials, so a 500 is ambiguous
        raise CoassemblyRegistrationError(
            f"Authenticated ENA Portal API search failed ({exc}). This may be a temporary ENA API "
            "issue, or invalid Webin credentials - check ENA_WEBIN/ENA_WEBIN_PASSWORD."
        ) from exc

def to_pretty_xml(root: ET.Element) -> str:
    """Serialize an XML element to a pretty-printed UTF-8 XML string."""
    # Re-parse to avoid side effects from in-place indentation on caller-owned trees.
    normalized_root = ET.fromstring(ET.tostring(root, encoding="utf-8"))
    ET.indent(normalized_root, space="  ")
    return ET.tostring(normalized_root, encoding="utf-8", xml_declaration=True).decode("utf-8")

@retry(tries=3, delay=2, backoff=2)
def submit_sample_xml(auth: HTTPBasicAuth, submit_url: str, sample_xml: str) -> ET.Element:
    submission_xml = """<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<SUBMISSION><ACTIONS><ACTION><ADD/></ACTION></ACTIONS></SUBMISSION>\n"""
    files = {
        "SUBMISSION": ("submission.xml", submission_xml, "application/xml"),
        "SAMPLE": ("sample.xml", sample_xml, "application/xml"),
    }
    response = requests.post(submit_url, files=files, auth=auth, timeout=120)
    response.raise_for_status()
    return ET.fromstring(response.content)

def merge_or_not_provided(values: list[str], default_value=None) -> str:
    """Merge values or return default_value or DEFAULT_NA_VALUE."""
    unique_values = sorted(set(values))
    logger.info(f"Merging values: {unique_values}")
    if len(unique_values) == 1 and unique_values[0]:
        logger.info(f"Merge decision: using unique value '{unique_values[0]}'")
        return unique_values[0]
    elif default_value:
        logger.info(f"Merge decision: using default value '{default_value}' to overwrite samples metadata")
        return default_value
    else:
        logger.info(f"Merge decision: '{DEFAULT_NA_VALUE}' (multiple conflicting values or some missing)")
        return DEFAULT_NA_VALUE

def get_run_sample(run_accession: str, private: bool = False) -> str:
    """
    Retrieve the sample accession linked to a run from the ENA Portal API.
    Use Webin auth to retrieve private records.

    Args:
        run_accession (str): The run accession to query.
        private (bool): Query with Webin auth to access private data.

    Returns:
        str: The secondary sample accession (e.g. ERS/SRS), or the BioSample
            accession if no secondary accession is available.

    Raises:
        CoassemblyRegistrationError: If the run is not found or has no linked sample.
    """
    rows = search_portal(
        result="read_run",
        query=f'"run_accession={run_accession}"',
        fields=RUN_SAMPLE_FIELDS,
        private=private,
    )
    if not rows:
        raise CoassemblyRegistrationError(
            f"Run {run_accession} not found in ENA" + ("" if private else " (use --private for private data)")
        )

    row = rows[0]
    sample_accession = (row.get("secondary_sample_accession") or row.get("sample_accession") or "").strip()
    if not sample_accession:
        raise CoassemblyRegistrationError(f"Run {run_accession} has no linked sample accession in ENA")

    return sample_accession


def get_sample_metadata(sample_accession: str, private: bool = False) -> tuple[str, str, str, str]:
    """
    Retrieve metadata for a given sample accession from the ENA portal.

    Args:
        sample_accession (str): The sample accession to query.
        private (bool): Query with Webin auth to access private data.

    Returns:
        tuple[str, str, str, str]: A tuple containing tax_id, scientific_name, country, and collection_date.
    """
    if INSDC_BIOSAMPLE_ACCESSION_REGEX.match(sample_accession):
        query = f'"sample_accession={sample_accession}"'
    elif INSDC_SECONDARY_SAMPLE_ACCESSION_REGEX.match(sample_accession):
        query = f'"secondary_sample_accession={sample_accession}"'
    else:
        raise CoassemblyRegistrationError(f"Unrecognised sample accession format: {sample_accession}")

    rows = search_portal(
        result="sample",
        query=query,
        fields=SAMPLE_METADATA_FIELDS,
        private=private,
    )

    if not rows:
        logger.warning(f"No portal metadata found for sample {sample_accession}")
        return "", "", "", ""

    row = rows[0]
    return (
        row.get("tax_id"),
        row.get("scientific_name"),
        row.get("country"),
        row.get("collection_date"),
    )

@retry(requests.RequestException, tries=3, delay=2, backoff=2)
def get_scientific_name(tax_id: str) -> str:
    """
    Retrieve the scientific name for a taxon ID from the ENA taxonomy API.

    Args:
        tax_id (str): The NCBI taxon ID.

    Returns:
        str: The scientific name of the taxon.

    Raises:
        CoassemblyRegistrationError: If the taxon is not found or cannot be used for submission.
    """
    url = f"{TAXONOMY_API}/{tax_id}"
    logger.debug(f"Requesting taxonomy URL: {url}")
    response = requests.get(url, timeout=60)
    if response.status_code == 404:
        raise CoassemblyRegistrationError(f"Taxon ID {tax_id} not found in ENA taxonomy")
    response.raise_for_status()
    taxon = response.json()
    if taxon.get("submittable") != "true":
        raise CoassemblyRegistrationError(f"Taxon ID {tax_id} ({taxon.get('scientificName')}) is not submittable to ENA")
    return taxon["scientificName"]

def get_allowed_countries() -> set[str]:
    """
    Retrieve the set of allowed countries from the ENA checklist XML.

    Returns:
        set[str]: A set of allowed country/sea values.
    """
    root = get_xml(CHECKLIST_XML_API)
    values = set()
    field_nodes = root.findall(".//FIELD")
    for field in field_nodes:
        label = field.findtext("LABEL")
        name = field.findtext("NAME")
        if label == "geographic location (country and/or sea)" or name == "geographic_location_country_andor_sea":
            for entry in field.findall(".//TEXT_VALUE/VALUE"):
                if entry.text:
                    values.add(entry.text.strip())
            break
    return values

def build_sample_xml(
    alias: str,
    title: str,
    description: str,
    taxon_id: str,
    scientific_name: str,
    composed_of: str,
    collection_date: str,
    geographic_location: str,
) -> str:
    """
    Build the XML representation of a sample for ENA submission.

    Args:
        alias (str): The sample alias.
        title (str): The sample title.
        description (str): The sample description.
        taxon_id (str): The taxon ID of the sample.
        scientific_name (str): The scientific name of the sample.
        composed_of (str): The list of source samples.
        collection_date (str): The collection date of the sample.
        geographic_location (str): The geographic location of the sample.

    Returns:
        str: The XML string representation of the sample.
    """
    root = ET.Element("SAMPLE_SET")
    sample = ET.SubElement(root, "SAMPLE", {"alias": alias})

    title_node = ET.SubElement(sample, "TITLE")
    title_node.text = title

    sample_name = ET.SubElement(sample, "SAMPLE_NAME")
    taxon = ET.SubElement(sample_name, "TAXON_ID")
    taxon.text = taxon_id
    sci = ET.SubElement(sample_name, "SCIENTIFIC_NAME")
    sci.text = scientific_name

    description_node = ET.SubElement(sample, "DESCRIPTION")
    description_node.text = description

    attrs = ET.SubElement(sample, "SAMPLE_ATTRIBUTES")

    def add_attr(tag: str, value: str) -> None:
        item = ET.SubElement(attrs, "SAMPLE_ATTRIBUTE")
        tag_node = ET.SubElement(item, "TAG")
        tag_node.text = tag
        value_node = ET.SubElement(item, "VALUE")
        value_node.text = value

    add_attr("ENA-CHECKLIST", CHECKLIST)
    add_attr("organism", scientific_name)
    add_attr("collection date", collection_date)
    add_attr("composed of", composed_of)
    add_attr("geographic location (country and/or sea)", geographic_location)
    add_attr("scientific_name", scientific_name)

    return to_pretty_xml(root)


def build_virtual_sample_alias(source_samples: list[str], max_length: int = 50, test: bool = False) -> str:
    """Build deterministic alias from source samples with an md5 suffix.

    When `test` is set, a short timestamp-based hash is appended so repeated
    test submissions don't collide on alias uniqueness.
    """
    sorted_samples = sorted(source_samples)
    samples_hash = hashlib.md5(",".join(sorted_samples).encode("utf-8")).hexdigest()[:8]

    alias = f"coassembly_{len(sorted_samples)}_samples_{samples_hash}"

    if test:
        timestamp_hash = hashlib.md5(str(time.time()).encode("utf-8")).hexdigest()[:6]
        alias = f"{alias}_{timestamp_hash}"

    if len(alias) <= max_length:
        return alias

    raise CoassemblyRegistrationError(
        f"Hash suffix '{alias}' exceeds maximum alias length of {max_length}"
    )


def extract_accession_from_receipt(receipt: ET.Element) -> str:
    """
    Extract the sample accession from the ENA submission receipt XML.

    Args:
        receipt (ET.Element): The root element of the receipt XML.

    Returns:
        str: The sample accession.

    Raises:
        CoassemblyRegistrationError: If the receipt does not contain a sample accession.
    """
    success = receipt.attrib.get("success", "false").lower() == "true"
    if not success:
        messages = [m.text for m in receipt.findall(".//MESSAGES/*") if m.text]
        message_text = "; ".join(messages) if messages else "no error details in receipt"

        # If this is a duplicate submission, ENA returns the existing accession.
        existing_match = EXISTING_ACCESSION_IN_ERROR_REGEX.search(message_text)
        if existing_match and "already exists" in message_text.lower():
            existing_accession = existing_match.group(1)
            logger.info(f"Virtual sample already exists; reusing accession: {existing_accession}")
            return existing_accession

        raise CoassemblyRegistrationError(
            f"ENA sample submission failed: {message_text}"
        )

    sample_node = receipt.find(".//SAMPLE")
    if sample_node is not None:
        ena_accession = sample_node.get("accession", "")
        if ena_accession:
            return ena_accession

    raise CoassemblyRegistrationError("ENA sample submission succeeded but no SAMPLE accession found in receipt XML")


def get_runs_samples(run_accessions: list[str], private: bool = False) -> list[str]:
    """
    Retrieve the sample accessions linked to runs from the ENA Portal API.

    Args:
        run_accessions (list[str]): A list of run accessions for the co-assembly.
        private (bool): Query with Webin auth to access private data.

    Returns:
        list[str]: The sample accession of each run, in the order of the runs.
    """
    sample_accessions = []
    for run in run_accessions:
        sample_acc = get_run_sample(run, private=private)
        logger.info(f"Run {run} is linked to sample {sample_acc}")
        sample_accessions.append(sample_acc)
    return sample_accessions


def register_virtual_sample(sample_accessions: list[str], test: bool, private: bool = False, default_country=None, default_date=None, default_taxid=None) -> str:
    """
    Register a virtual sample for co-assemblies based on source sample accessions.

    Args:
        sample_accessions (list[str]): A list of source sample accessions for the co-assembly.
        test (bool): Whether to use the test submission endpoint.
        private (bool): Whether source runs/samples are private (query ENA with Webin auth).

    Returns:
        str: The sample accession of the registered virtual sample, or an empty string
            if all source samples are the same sample.

    Raises:
        CoassemblyRegistrationError: If validation or submission fails.
    """
    if test:
        submit_url = TEST_SUBMIT_URL
    else:
        submit_url = PROD_SUBMIT_URL

    taxon_ids = []
    scientific_names = []
    countries = []
    collection_dates = []

    for sample_acc in sample_accessions:
        taxon_id, scientific_name, country, collection_date = get_sample_metadata(sample_acc, private=private)
        logger.info(f"Metadata for sample {sample_acc}: tax_id={taxon_id}, scientific_name={scientific_name}, country={country}, collection_date={collection_date}")
        if not taxon_id:
            raise CoassemblyRegistrationError(f"Sample {sample_acc} has no tax_id in ENA portal response")
        if not scientific_name:
            raise CoassemblyRegistrationError(f"Sample {sample_acc} has no scientific_name in ENA portal response")
        taxon_ids.append(taxon_id)
        scientific_names.append(scientific_name)
        countries.append(country)
        collection_dates.append(collection_date)

    unique_samples = sorted(set(sample_accessions))
    if len(unique_samples) == 1:
        logger.info(f"All source runs/samples belong to one sample ({unique_samples[0]}); no virtual sample is registered")
        return ""

    merged_collection_date = merge_or_not_provided(collection_dates, default_date)
    merged_country = merge_or_not_provided(countries, default_country)
    merged_taxid = merge_or_not_provided(taxon_ids, default_taxid)

    if merged_taxid == DEFAULT_NA_VALUE:
        sample_taxa = dict(zip(sample_accessions, zip(taxon_ids, scientific_names)))
        details = "\n".join(
            f"  {sample}: tax_id={taxid} ({name})"
            for sample, (taxid, name) in sample_taxa.items()
        )
        raise CoassemblyRegistrationError(
            "Co-assembly source samples must share the same tax_id:\n"
            f"{details}\n"
            "Set the tax_id to register the co-assembly sample under with --default-taxid "
            "(the 'tax_id' column of the samplesheet when running the pipeline)."
        )

    merged_tax_name = get_scientific_name(merged_taxid)
    logger.info(f"Scientific name for tax_id {merged_taxid}: {merged_tax_name}")

    allowed_countries = get_allowed_countries()
    if merged_country != DEFAULT_NA_VALUE and merged_country not in allowed_countries:
        logger.warning(
            f"Country '{merged_country}' is not in {CHECKLIST} allowed country/sea values; setting to '{DEFAULT_NA_VALUE}'"
        )
        merged_country = DEFAULT_NA_VALUE

    sample_list = ",".join(unique_samples)
    title = f"Combined sample from {sample_list}"
    description = (
        f"This is a virtual sample representing a co-assembly of raw reads from multiple "
        f"{merged_tax_name} samples. Co-assembly was performed from runs of {len(unique_samples)} samples {sample_list}."
    )
    alias = build_virtual_sample_alias(unique_samples, test=test)
    logger.info(f"Registering virtual sample with alias '{alias}' for co-assembly of samples: {sample_list}")

    sample_xml = build_sample_xml(
        alias=alias,
        title=title,
        description=description,
        taxon_id=merged_taxid,
        scientific_name=merged_tax_name,
        composed_of=sample_list,
        collection_date=merged_collection_date,
        geographic_location=merged_country,
    )

    with open(f"{alias}.xml", "w", encoding="utf-8") as sample_file:
        sample_file.write(sample_xml)

    username, password = get_credentials()
    receipt = submit_sample_xml(HTTPBasicAuth(username, password), submit_url, sample_xml)
    logger.debug(f"ENA receipt XML:\n{ET.tostring(receipt, encoding='unicode')}")
    virtual_sample = extract_accession_from_receipt(receipt)
    logger.info(f"Registered virtual co-assembly sample: {virtual_sample}")
    return virtual_sample


def main() -> int:
    args = parse_args()
    setup_logging(args.debug)

    logger.debug(f"Starting coassembly registration script: input={args.input}, output={args.output}, test={args.test}")

    if args.test:
        logger.info("Running in test mode: submitting to the ENA test server. Submission will be discarded after 24 hours.")

    with open(args.input, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        if "Runs" not in fieldnames:
            raise CoassemblyRegistrationError("Input CSV must have a 'Runs' column with ENA run accessions (empty when source samples are given in 'Sample')")
        rows = list(reader)

    # The script may add/update the Sample value; ensure the output schema includes it
    if "Sample" not in fieldnames:
        fieldnames.append("Sample")

    updated_rows: list[dict[str, str]] = []
    for row in rows:
        # Source samples are either looked up from the runs or, when no runs are given, listed in the Sample column
        run_accessions = [acc for acc in row["Runs"].split(",") if acc]
        source_samples = [acc for acc in (row.get("Sample") or "").split(",") if acc]

        if run_accessions:
            logger.info(f"Processing assembly with runs: {run_accessions}")
            accessions = run_accessions
        else:
            logger.info(f"Processing assembly with samples: {source_samples}")
            accessions = source_samples

        # Skip non-coassembly rows by design
        if len(accessions) <= 1:
            logger.info("Single run or sample found; skipping coassembly sample registration for this row")
            updated_rows.append(row)
            continue

        if run_accessions:
            source_samples = get_runs_samples(run_accessions, private=args.private)

        virtual_sample = register_virtual_sample(
            sample_accessions=source_samples,
            test=args.test,
            private=args.private,
            default_country=args.default_country,
            default_date=args.default_date,
            default_taxid=args.default_taxid,
        )
        if virtual_sample:
            row["Sample"] = virtual_sample
        elif run_accessions:
            # assembly_uploader takes the sample from the runs
            row["Sample"] = ""
        else:
            row["Sample"] = source_samples[0]
        updated_rows.append(row)

    logger.info(f"Writing updated assembly metadata to: {args.output}")
    with open(args.output, "w", newline="", encoding="utf-8") as out_handle:
        writer = csv.DictWriter(out_handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(updated_rows)


if __name__ == "__main__":
    main()
