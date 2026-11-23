"""
Universal Output Parser for ReconX Stage 6 Execution Framework.
Parses JSON, JSONL, XML, CSV, and Plain Text with error resilience.
"""

import csv
import io
import json
import logging
import re
from typing import Any
import xml.etree.ElementTree as ET

logger = logging.getLogger("reconx.core.execution.parser")


class UniversalOutputParser:
    """Multi-format resilient output parser for external reconnaissance tools."""

    @staticmethod
    def clean_ansi(text: str) -> str:
        """Strip ANSI terminal color codes and formatting sequences."""
        ansi_escape = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")
        return ansi_escape.sub("", text)

    @classmethod
    def parse_json(cls, raw: str) -> list[dict[str, Any]]:
        """Parse raw string as standard JSON (single object or list of objects)."""
        if not raw or not raw.strip():
            return []
        cleaned = cls.clean_ansi(raw.strip())
        try:
            parsed = json.loads(cleaned)
            if isinstance(parsed, list):
                return [item for item in parsed if isinstance(item, dict)]
            elif isinstance(parsed, dict):
                return [parsed]
            return []
        except json.JSONDecodeError as e:
            logger.debug(f"JSON decode failed, attempting JSONL fallback: {e}")
            return cls.parse_jsonl(raw)

    @classmethod
    def parse_jsonl(cls, raw: str) -> list[dict[str, Any]]:
        """Parse newline-delimited JSON with per-line fault tolerance."""
        records: list[dict[str, Any]] = []
        if not raw or not raw.strip():
            return records

        cleaned = cls.clean_ansi(raw)
        for line_num, line in enumerate(cleaned.splitlines(), start=1):
            line_str = line.strip()
            if not line_str:
                continue
            # Skip banner lines that are not JSON
            if not line_str.startswith("{") or not line_str.endswith("}"):
                continue
            try:
                item = json.loads(line_str)
                if isinstance(item, dict):
                    records.append(item)
            except json.JSONDecodeError as err:
                logger.debug(f"Skipping malformed JSON line {line_num}: {err}")
                continue
        return records

    @classmethod
    def parse_xml(cls, raw: str) -> list[dict[str, Any]]:
        """Parse XML string (e.g., Nmap XML) into structured dictionaries."""
        records: list[dict[str, Any]] = []
        if not raw or not raw.strip():
            return records
        try:
            root = ET.fromstring(cls.clean_ansi(raw))
            # If Nmap run format
            if root.tag == "nmaprun":
                for host in root.findall("host"):
                    host_record: dict[str, Any] = {"tag": "host", "ports": [], "addresses": []}
                    status = host.find("status")
                    if status is not None:
                        host_record["state"] = status.attrib.get("state")

                    for addr in host.findall("address"):
                        host_record["addresses"].append(addr.attrib)

                    hostnames = host.find("hostnames")
                    if hostnames is not None:
                        host_record["hostnames"] = [
                            hn.attrib.get("name")
                            for hn in hostnames.findall("hostname")
                            if hn.attrib.get("name")
                        ]

                    ports = host.find("ports")
                    if ports is not None:
                        for port in ports.findall("port"):
                            port_data = {
                                "protocol": port.attrib.get("protocol"),
                                "portid": int(port.attrib.get("portid", 0)),
                            }
                            state = port.find("state")
                            if state is not None:
                                port_data["state"] = state.attrib.get("state")
                            service = port.find("service")
                            if service is not None:
                                port_data["service"] = service.attrib.get("name")
                                port_data["product"] = service.attrib.get("product")
                                port_data["version"] = service.attrib.get("version")
                            host_record["ports"].append(port_data)
                    records.append(host_record)
                return records

            # Generic XML fallback: element children to dict
            for child in root:
                child_dict = {"tag": child.tag, **child.attrib}
                if child.text and child.text.strip():
                    child_dict["text"] = child.text.strip()
                records.append(child_dict)
            return records
        except Exception as e:
            logger.warning(f"XML parse error: {e}")
            return []

    @classmethod
    def parse_csv(cls, raw: str, delimiter: str = ",") -> list[dict[str, Any]]:
        """Parse CSV or TSV string into structured dictionary rows."""
        records: list[dict[str, Any]] = []
        if not raw or not raw.strip():
            return records
        try:
            reader = csv.DictReader(io.StringIO(cls.clean_ansi(raw.strip())), delimiter=delimiter)
            for row in reader:
                records.append(dict(row))
            return records
        except Exception as e:
            logger.warning(f"CSV parse error: {e}")
            return []

    @classmethod
    def parse_plain_text(cls, raw: str) -> list[str]:
        """Extract clean lines from plain text, stripping ANSI escapes, banners, and empty lines."""
        if not raw:
            return []
        cleaned = cls.clean_ansi(raw)
        lines = []
        for line in cleaned.splitlines():
            s = line.strip()
            if s and not s.startswith(("[INF]", "[INFO]", "[WRN]", "[ERR]", "[DEBUG]", "#")):
                lines.append(s)
        return lines

    @classmethod
    def auto_parse(cls, raw: str, format_hint: str | None = None) -> list[dict[str, Any]] | list[str]:
        """Automatically detect output format and parse appropriately."""
        if not raw or not raw.strip():
            return []

        cleaned = cls.clean_ansi(raw.strip())
        hint = (format_hint or "").lower()

        if hint in ("json", "jsonl", "ndjson"):
            if "\n" in cleaned and cleaned.startswith("{") and not cleaned.endswith("}"):
                return cls.parse_jsonl(cleaned)
            return cls.parse_json(cleaned)
        elif hint in ("xml", "nmap"):
            return cls.parse_xml(cleaned)
        elif hint in ("csv", "tsv"):
            delim = "\t" if hint == "tsv" else ","
            return cls.parse_csv(cleaned, delimiter=delim)

        # Auto-detection heuristics
        if cleaned.startswith("<?xml") or cleaned.startswith("<nmaprun"):
            return cls.parse_xml(cleaned)
        if cleaned.startswith("{") or cleaned.startswith("["):
            try:
                res = cls.parse_json(cleaned)
                if res:
                    return res
            except Exception:
                pass
            res_jsonl = cls.parse_jsonl(cleaned)
            if res_jsonl:
                return res_jsonl

        # Fallback to plain text line extraction
        return cls.parse_plain_text(cleaned)
