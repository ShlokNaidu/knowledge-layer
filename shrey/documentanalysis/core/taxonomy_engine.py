"""
Inscriptor - Taxonomy Engine

Responsible for deterministic extraction of fields before any LLM is invoked.
This includes regex-based identifiers, basic NLP entities, and metadata.
"""

import re
from typing import Dict, Any

class TaxonomyEngine:
    def __init__(self):
        # Basic patterns for deterministic extraction
        self.patterns = {
            "emails": re.compile(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'),
            "phones": re.compile(r'\b(?:\+?(\d{1,3}))?[-. (]*(\d{3})[-. )]*(\d{3})[-. ]*(\d{4})(?: *x(\d+))?\b'),
            "ssn": re.compile(r'\b\d{3}-\d{2}-\d{4}\b'),
            "ein": re.compile(r'\b\d{2}-\d{7}\b'),
            "dates": re.compile(r'\b(?:\d{1,2}[-/th|st|nd|rd\s]*)+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)?[a-z\s,.]*(?:\d{2,4})\b', re.IGNORECASE)
        }

    def extract_deterministic_fields(self, text: str, metadata: dict = None) -> Dict[str, Any]:
        """
        Populate the deterministic portions of the Master Content Schema (MCS).
        """
        extracted = {
            "metadata": metadata or {},
            "entities": {
                "contact": {
                    "emails": [],
                    "phones": []
                },
                "identifiers": {
                    "standard_ids": []
                }
            },
            "temporal": {
                "dates": []
            }
        }

        if not text:
            return extracted

        # Extract Emails
        emails = self.patterns["emails"].findall(text)
        if emails:
            extracted["entities"]["contact"]["emails"] = list(set(emails))

        # Extract Phones (basic capture)
        phones = self.patterns["phones"].findall(text)
        if phones:
            extracted["entities"]["contact"]["phones"] = ["".join(p) for p in phones]

        # Extract Standard IDs
        ssns = self.patterns["ssn"].findall(text)
        eins = self.patterns["ein"].findall(text)
        extracted["entities"]["identifiers"]["standard_ids"] = list(set(ssns + eins))

        # Extract Dates
        dates = self.patterns["dates"].findall(text)
        if dates:
            extracted["temporal"]["dates"] = list(set([str(d).strip() for d in dates]))

        # In a full implementation, we would integrate spaCy here for NER (People, Orgs, Locations)
        
        return extracted
