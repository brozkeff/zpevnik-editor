"""Write and validate the SPDX 3.0.1 inventory accompanying a release ZIP."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import jsonschema

SCHEMA = Path(__file__).with_name("spdx-3.0.1-schema.json")
CONTEXT = "https://spdx.org/rdf/3.0.1/spdx-context.jsonld"


def write_sbom(
    zip_path: Path, version: str, platform: str, components: list[dict[str, str]]
) -> Path:
    """Write a schema-validated inventory of a ZIP and its supplied components.

    Component license values must be valid SPDX license expressions. The caller
    is responsible for determining component provenance and license terms.
    """
    zip_path = Path(zip_path)
    if zip_path.suffix.lower() != ".zip" or not zip_path.is_file():
        raise ValueError(f"Not a release ZIP: {zip_path}")
    if platform not in {"linux", "macos", "windows"} or not version:
        raise ValueError("A version and a supported platform are required")
    for component in components:
        if any(not component.get(key) for key in ("name", "version", "supplier", "license", "url")):
            raise ValueError(f"Incomplete component metadata: {component!r}")

    digest = hashlib.sha256()
    with zip_path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)

    namespace = f"https://spdx.org/spdxdocs/zpevnik-editor-{uuid4()}"
    creation = "_:creation"
    agent = f"{namespace}/creator"
    package = f"{namespace}/release"
    graph: list[dict] = [
        {
            "type": "CreationInfo",
            "@id": creation,
            "specVersion": "3.0.1",
            "created": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "createdBy": [agent],
        },
        {
            "type": "Organization",
            "spdxId": agent,
            "creationInfo": creation,
            "name": "Zpevnik Editor",
        },
        {
            "type": "SpdxDocument",
            "spdxId": f"{namespace}/document",
            "creationInfo": creation,
            "name": f"Zpevnik Editor {version} {platform}",
            "profileConformance": ["core", "software", "simpleLicensing"],
            "rootElement": [package],
        },
        {
            "type": "software_Package",
            "spdxId": package,
            "creationInfo": creation,
            "name": zip_path.name,
            "software_packageVersion": version,
            "verifiedUsing": [
                {"type": "Hash", "algorithm": "sha256", "hashValue": digest.hexdigest()}
            ],
        },
    ]
    all_components = [
        {
            "name": "Zpevnik Editor",
            "version": version,
            "supplier": "Zpevnik Editor",
            "license": "EUPL-1.2",
            "url": "https://github.com/brozkeff/zpevnik-editor",
        },
        *components,
    ]
    for index, component in enumerate(all_components):
        component_id = f"{namespace}/component/{index}"
        supplier_id = f"{namespace}/supplier/{index}"
        license_id = f"{namespace}/license/{index}"
        graph.extend(
            [
                {
                    "type": "Organization",
                    "spdxId": supplier_id,
                    "creationInfo": creation,
                    "name": component["supplier"],
                },
                {
                    "type": "software_Package",
                    "spdxId": component_id,
                    "creationInfo": creation,
                    "name": component["name"],
                    "software_packageVersion": component["version"],
                    "software_homePage": component["url"],
                    "suppliedBy": supplier_id,
                },
                {
                    "type": "simplelicensing_LicenseExpression",
                    "spdxId": license_id,
                    "creationInfo": creation,
                    "simplelicensing_licenseExpression": component["license"],
                },
                {
                    "type": "Relationship",
                    "spdxId": f"{namespace}/contains/{index}",
                    "creationInfo": creation,
                    "relationshipType": "contains",
                    "from": package,
                    "to": [component_id],
                },
                {
                    "type": "Relationship",
                    "spdxId": f"{namespace}/license-relation/{index}",
                    "creationInfo": creation,
                    "relationshipType": "hasDeclaredLicense",
                    "from": component_id,
                    "to": [license_id],
                },
            ]
        )

    document = {"@context": CONTEXT, "@graph": graph}
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.Draft202012Validator(schema).validate(document)
    output = zip_path.with_suffix(".spdx.json")
    output.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return output
