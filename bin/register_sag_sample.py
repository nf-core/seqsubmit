#!/usr/bin/env python3
"""
Register an ENA sample for a single-cell amplified genome (SAG).

The sample is registered with the GSC MISAGS checklist (ERC000048), as ENA requires for SAGs:
https://ena-docs.readthedocs.io/en/latest/submit/assembly/environmental-sag.html
Checklist fields: https://www.ebi.ac.uk/ena/browser/view/ERC000048

The input is a JSON file with the SAG metadata, keyed by the samplesheet column names
(see assets/schema_input_sags.json). Mandatory checklist fields must be present,
recommended fields are optional and only added to the sample when provided.

The accession of the registered sample is written to --output.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import re
import sys
import time
import xml.etree.ElementTree as ET

import requests
from requests.auth import HTTPBasicAuth
from retry import retry

logger = logging.getLogger("register_sag_sample")

CHECKLIST = "ERC000048"
TAXONOMY_API = "https://www.ebi.ac.uk/ena/taxonomy/rest/tax-id"
TEST_SUBMIT_URL = "https://wwwdev.ebi.ac.uk/ena/submit/drop-box/submit/"
PROD_SUBMIT_URL = "https://www.ebi.ac.uk/ena/submit/drop-box/submit/"

EXISTING_ACCESSION_IN_ERROR_REGEX = re.compile(r'accession:\s*"([A-Z]+[0-9]+)"', re.IGNORECASE)

# The SAG taxonomy must be at species rank or below
RANKS_ABOVE_SPECIES = {
    "superkingdom", "domain", "realm", "kingdom", "subkingdom", "phylum", "subphylum", "superclass",
    "class", "subclass", "infraclass", "superorder", "order", "suborder", "infraorder", "parvorder",
    "superfamily", "family", "subfamily", "tribe", "subtribe", "genus", "subgenus", "section",
    "subsection", "series", "species group", "species subgroup", "clade",
}

# Samplesheet column -> (ENA sample attribute, units)
# Mandatory fields of the GSC MISAGS checklist (ERC000048)
MANDATORY_FIELDS: dict[str, tuple[str, str | None]] = {
    "metagenome":                 ("metagenomic source", None),
    "sample_derived_from":        ("sample derived from", None),
    "project_name":               ("project name", None),
    "isolation_source":           ("isolation_source", None),
    "collection_date":            ("collection date", None),
    "latitude":                   ("geographic location (latitude)", "DD"),
    "longitude":                  ("geographic location (longitude)", "DD"),
    "country":                    ("geographic location (country and/or sea)", None),
    "broad_environment":          ("broad-scale environmental context", None),
    "local_environment":          ("local environmental context", None),
    "environmental_medium":       ("environmental medium", None),
    "lysis_approach":             ("single cell or viral particle lysis approach", None),
    "wga_amplification_approach": ("WGA amplification approach", None),
    "sorting_technology":         ("sorting technology", None),
}
# Recommended fields of the checklist: optional, added only when provided
RECOMMENDED_FIELDS: dict[str, tuple[str, str | None]] = {
    "completeness":              ("completeness score", "%"),
    "completeness_software":     ("completeness software", None),
    "contamination":             ("contamination score", "%"),
    "assembly_quality":          ("assembly quality", None),
    "taxonomic_identity_marker": ("taxonomic identity marker", None),
    "assembly_software":         ("assembly software", None),
}


class SagSampleRegistrationError(RuntimeError):
    """Raised for validation and submission errors."""


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=f"Register an ENA SAG sample with the {CHECKLIST} (GSC MISAGS) checklist.")
    parser.add_argument("--metadata", required=True, help="JSON file with the SAG metadata (samplesheet columns as keys)")
    parser.add_argument("--output", required=True, help="Output file with the registered sample accession")
    parser.add_argument("--xml", help="Write the sample XML to this file")
    parser.add_argument("--center-name", help="Center name of the sample (needed for broker accounts)")
    parser.add_argument("--test", action="store_true", help="Register the sample on the ENA TEST server")
    parser.add_argument("--dry-run", action="store_true", help="Build and write the sample XML without submitting it")
    parser.add_argument("--debug", action="store_true", help="Enable verbose debug logging")
    return parser.parse_args(argv)


def value_of(metadata: dict, key: str) -> str:
    """Return the metadata value as a stripped string, '' if missing or empty."""
    value = metadata.get(key)
    return "" if value is None else str(value).strip()


def get_credentials() -> tuple[str, str]:
    username = os.environ.get("ENA_WEBIN", "").strip()
    password = os.environ.get("ENA_WEBIN_PASSWORD", "").strip()
    if not username or not password:
        raise SagSampleRegistrationError("Missing credentials. Set ENA_WEBIN/ENA_WEBIN_PASSWORD.")
    return username, password


@retry(requests.RequestException, tries=3, delay=2, backoff=2)
def get_taxon(tax_id: str) -> dict:
    response = requests.get(f"{TAXONOMY_API}/{tax_id}", timeout=60)
    if response.status_code == 404:
        raise SagSampleRegistrationError(f"Taxon ID {tax_id} not found in ENA taxonomy")
    response.raise_for_status()
    return response.json()


def get_scientific_name(tax_id: str) -> str:
    """Return the scientific name of a submittable taxon at species rank or below."""
    taxon = get_taxon(tax_id)
    name = taxon.get("scientificName", "")
    if str(taxon.get("submittable")).lower() != "true":
        raise SagSampleRegistrationError(f"Taxon ID {tax_id} ({name}) is not submittable to ENA")
    rank = str(taxon.get("rank", "")).lower()
    if rank in RANKS_ABOVE_SPECIES:
        raise SagSampleRegistrationError(
            f"Taxon ID {tax_id} ({name}) has rank '{rank}': a SAG sample taxonomy must be at species rank or below"
        )
    return name


def validate_metadata(metadata: dict) -> None:
    """Check the fields needed to register the sample are present."""
    required = ["id", "tax_id", *MANDATORY_FIELDS]
    missing = [key for key in required if not value_of(metadata, key)]
    if missing:
        raise SagSampleRegistrationError(
            f"SAG '{value_of(metadata, 'id')}': missing mandatory {CHECKLIST} field(s): {', '.join(missing)}"
        )
    if not re.search(r"\S+ metagenome$", value_of(metadata, "metagenome")):
        raise SagSampleRegistrationError(
            "metagenome must be a metagenome taxon name, e.g. 'marine metagenome' ('metagenome' alone is not accepted)"
        )


def build_alias(sag_id: str, test: bool) -> str:
    """Sample alias: the SAG id; a short timestamp hash is added on the TEST server so repeated runs don't collide."""
    alias = f"{sag_id}_sag_sample"
    if test:
        alias = f"{alias}_{hashlib.md5(str(time.time()).encode('utf-8')).hexdigest()[:6]}"
    return alias


def build_sample_xml(metadata: dict, scientific_name: str, alias: str, center_name: str | None = None) -> str:
    sag_id = value_of(metadata, "id")
    root = ET.Element("SAMPLE_SET")
    sample_attrs = {"alias": alias}
    if center_name:
        sample_attrs["center_name"] = center_name
    sample = ET.SubElement(root, "SAMPLE", sample_attrs)

    ET.SubElement(sample, "TITLE").text = value_of(metadata, "sample_title") or f"Single-cell amplified genome {sag_id}"
    sample_name = ET.SubElement(sample, "SAMPLE_NAME")
    ET.SubElement(sample_name, "TAXON_ID").text = value_of(metadata, "tax_id")
    ET.SubElement(sample_name, "SCIENTIFIC_NAME").text = scientific_name
    ET.SubElement(sample, "DESCRIPTION").text = (
        value_of(metadata, "sample_description")
        or f"Single-cell amplified genome {sag_id} of {scientific_name} derived from {value_of(metadata, 'sample_derived_from')}"
    )

    attributes = ET.SubElement(sample, "SAMPLE_ATTRIBUTES")

    def add_attribute(tag: str, value: str, units: str | None = None) -> None:
        item = ET.SubElement(attributes, "SAMPLE_ATTRIBUTE")
        ET.SubElement(item, "TAG").text = tag
        ET.SubElement(item, "VALUE").text = value
        if units:
            ET.SubElement(item, "UNITS").text = units

    add_attribute("ENA-CHECKLIST", CHECKLIST)
    for key, (tag, units) in MANDATORY_FIELDS.items():
        add_attribute(tag, value_of(metadata, key), units)

    recommended = dict(metadata)
    # Assembly software in the checklist format {software};{version}, from the assembler columns if not given
    if not value_of(recommended, "assembly_software") and value_of(recommended, "assembler"):
        recommended["assembly_software"] = ";".join(
            v for v in (value_of(recommended, "assembler"), value_of(recommended, "assembler_version")) if v
        )
    for key, (tag, units) in RECOMMENDED_FIELDS.items():
        value = value_of(recommended, key)
        if value:
            add_attribute(tag, value, units)

    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True).decode("utf-8")


@retry(requests.RequestException, tries=3, delay=2, backoff=2)
def submit_sample_xml(auth: HTTPBasicAuth, submit_url: str, sample_xml: str) -> ET.Element:
    submission_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<SUBMISSION><ACTIONS><ACTION><ADD/></ACTION></ACTIONS></SUBMISSION>\n'
    files = {
        "SUBMISSION": ("submission.xml", submission_xml, "application/xml"),
        "SAMPLE": ("sample.xml", sample_xml, "application/xml"),
    }
    response = requests.post(submit_url, files=files, auth=auth, timeout=120)
    response.raise_for_status()
    return ET.fromstring(response.content)


def extract_accession_from_receipt(receipt: ET.Element) -> str:
    """Return the sample accession from the receipt; reuse the existing one if the alias was already registered."""
    if receipt.attrib.get("success", "false").lower() != "true":
        messages = [m.text for m in receipt.findall(".//MESSAGES/*") if m.text]
        message_text = "; ".join(messages) if messages else "no error details in receipt"
        existing = EXISTING_ACCESSION_IN_ERROR_REGEX.search(message_text)
        if existing and "already exists" in message_text.lower():
            logger.info(f"Sample already exists; reusing accession: {existing.group(1)}")
            return existing.group(1)
        raise SagSampleRegistrationError(f"ENA sample submission failed: {message_text}")

    sample_node = receipt.find(".//SAMPLE")
    if sample_node is not None and sample_node.get("accession"):
        return sample_node.get("accession")
    raise SagSampleRegistrationError("ENA sample submission succeeded but no SAMPLE accession found in receipt XML")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO, format="%(levelname)s: %(message)s")

    with open(args.metadata, encoding="utf-8") as handle:
        metadata = json.load(handle)

    validate_metadata(metadata)
    sag_id = value_of(metadata, "id")
    scientific_name = get_scientific_name(value_of(metadata, "tax_id"))
    alias = build_alias(sag_id, test=args.test)
    sample_xml = build_sample_xml(metadata, scientific_name, alias, args.center_name)

    if args.xml:
        with open(args.xml, "w", encoding="utf-8") as handle:
            handle.write(sample_xml)

    if args.dry_run:
        logger.info(f"Dry run: sample XML for SAG '{sag_id}' built, not submitted")
        accession = ""
    else:
        if args.test:
            logger.info("Registering on the ENA TEST server: the sample is discarded after 24 hours")
        username, password = get_credentials()
        receipt = submit_sample_xml(
            HTTPBasicAuth(username, password), TEST_SUBMIT_URL if args.test else PROD_SUBMIT_URL, sample_xml
        )
        logger.debug(f"ENA receipt XML:\n{ET.tostring(receipt, encoding='unicode')}")
        accession = extract_accession_from_receipt(receipt)
        logger.info(f"Registered SAG sample for '{sag_id}': {accession}")

    with open(args.output, "w", encoding="utf-8") as handle:
        handle.write(f"{accession}\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SagSampleRegistrationError as error:
        logger.error(str(error))
        sys.exit(1)
