from typing import List, Dict, Any
from pydantic import BaseModel, Field

class ExtractionContract(BaseModel):
    name: str
    required_fields: List[str] = Field(default_factory=list)
    optional_fields: List[str] = Field(default_factory=list)
    financial_fields: List[str] = Field(default_factory=list)

# ─── Document-type contracts (for specific document types) ────────

class InvoiceContract(ExtractionContract):
    name: str = "invoice"
    required_fields: List[str] = [
        "vendor_name", "invoice_number", "invoice_date",
        "line_items", "subtotal", "grand_total",
    ]
    optional_fields: List[str] = [
        "vendor_gstin", "vendor_pan", "vendor_address",
        "buyer_name", "buyer_gstin", "buyer_pan",
        "due_date", "place_of_supply",
        "adjustments", "payment_terms", "bank_details",
    ]

class PurchaseOrderContract(ExtractionContract):
    name: str = "purchase_order"
    required_fields: List[str] = [
        "po_number", "po_date", "vendor_name",
        "line_items", "grand_total",
    ]
    optional_fields: List[str] = [
        "buyer_name", "buyer_gstin", "vendor_gstin",
        "delivery_date", "delivery_address",
        "subtotal", "adjustments", "terms_and_conditions",
    ]

class BankStatementContract(ExtractionContract):
    name: str = "bank_statement"
    required_fields: List[str] = [
        "account_holder_name", "account_number",
        "opening_balance", "closing_balance", "transactions",
    ]
    optional_fields: List[str] = [
        "bank_name", "statement_period",
        "total_credits", "total_debits",
    ]

class ResumeContract(ExtractionContract):
    name: str = "resume"
    required_fields: List[str] = [
        "name", "skills", "experience_years",
    ]
    optional_fields: List[str] = [
        "email", "phone", "location", "linkedin",
        "current_role", "current_company",
        "education", "work_experience",
        "certifications", "languages", "summary",
    ]

class ContractDocContract(ExtractionContract):
    name: str = "contract"
    required_fields: List[str] = [
        "parties", "contract_type", "start_date", "end_date",
    ]
    optional_fields: List[str] = [
        "value", "key_clauses", "governing_law",
        "termination_terms", "confidentiality_terms",
    ]

class PolicyContract(ExtractionContract):
    name: str = "policy"
    required_fields: List[str] = [
        "policy_type", "policy_number", "effective_date", "expiration_date"
    ]
    optional_fields: List[str] = [
        "parties_involved", "key_terms_and_definitions", 
        "coverage_and_inclusions", "limits_and_deductibles", 
        "exclusions", "conditions_and_obligations", "claims_and_grievance_process"
    ]

class BusinessReportContract(ExtractionContract):
    name: str = "business_report"
    required_fields: List[str] = [
        "executive_summary", "key_objectives"
    ]
    optional_fields: List[str] = [
        "financial_metrics", "operational_metrics", 
        "data_visualizations", "key_entities_and_stakeholders"
    ]

class StrategyDocumentContract(ExtractionContract):
    name: str = "strategy_document"
    required_fields: List[str] = [
        "executive_summary", "key_objectives"
    ]
    optional_fields: List[str] = [
        "financial_metrics", "operational_metrics", 
        "data_visualizations", "key_entities_and_stakeholders"
    ]

class AnnualReportContract(ExtractionContract):
    name: str = "annual_report"
    required_fields: List[str] = [
        "company_name", "fiscal_year", "major_risks", 
        "strategic_priorities", "major_business_segments"
    ]
    financial_fields: List[str] = [
        "revenue", "net_income", "operating_income", "cash_flow",
        "ebitda", "operating_expenses"
    ]
    optional_fields: List[str] = [
        "core_strategies", "management_discussion_summary"
    ]

class EarningsReportContract(ExtractionContract):
    name: str = "earnings_report"
    required_fields: List[str] = [
        "company_name", "quarter", "revenue", "eps"
    ]
    optional_fields: List[str] = [
        "guidance", "key_highlights", "margins"
    ]

class SecFilingContract(ExtractionContract):
    name: str = "sec_filing"
    required_fields: List[str] = [
        "reporting_person", "issuer", "transaction_date",
        "shares_acquired", "shares_disposed", "price_per_share",
        "transaction_code"
    ]
    optional_fields: List[str] = [
        "ticker", "ownership_after_transaction", "beneficial_owner",
        "ownership_percentage", "nature_of_ownership"
    ]

class TechnicalDocContract(ExtractionContract):
    name: str = "technical_doc"
    required_fields: List[str] = [
        "title", "purpose", "sections_overview"
    ]
    optional_fields: List[str] = [
        "assigned_to", "document_id", "difficulty", "status",
        "prerequisites", "installation_steps", "api_endpoints",
        "configuration_options", "key_technologies", "dependencies",
        "authors", "version", "license",
        "tools_defined", "architecture_overview", "workflow_steps",
        "input_output_schemas", "example_interactions",
        "evaluation_criteria", "tips_and_guidelines",
        "code_snippets", "environment_variables",
        "troubleshooting", "contributing_guidelines",
        "key_entities", "external_links",
    ]

class MeetingNotesContract(ExtractionContract):
    name: str = "meeting_notes"
    required_fields: List[str] = [
        "meeting_title", "date", "attendees"
    ]
    optional_fields: List[str] = [
        "agenda_items", "discussion_points", "decisions_made",
        "action_items", "next_meeting_date", "location",
        "organizer", "duration", "key_topics",
        "open_questions", "assigned_tasks", "follow_ups",
        "blockers", "referenced_documents",
    ]

class KnowledgeDocContract(ExtractionContract):
    name: str = "knowledge_doc"
    required_fields: List[str] = [
        "title", "topic", "key_points"
    ]
    optional_fields: List[str] = [
        "categories", "references", "version_history",
        "related_documents", "changelog_entries", "faq_entries",
        "authors", "last_updated", "glossary",
        "examples", "warnings_and_caveats", "external_links",
    ]

# ─── Contract Registry ───────────────────────────────────────────

DOCUMENT_TYPE_CONTRACTS: Dict[str, type] = {
    "invoice": InvoiceContract,
    "purchase_order": PurchaseOrderContract,
    "bank_statement": BankStatementContract,
    "resume": ResumeContract,
    "contract": ContractDocContract,
    "policy": PolicyContract,
    "business_report": BusinessReportContract,
    "strategy_document": StrategyDocumentContract,
    "annual_report": AnnualReportContract,
    "earnings_report": EarningsReportContract,
    "sec_filing": SecFilingContract,
    "technical_doc": TechnicalDocContract,
    "meeting_notes": MeetingNotesContract,
    "knowledge_doc": KnowledgeDocContract,
}

# ─── Dual Output Base Schema ──────────────────────────────────────

class SchemaFreeExtraction(BaseModel):
    """The mandatory schema-free output structure."""
    part_1_inventory_scratchpad: Any = Field(default="")
    extracted_fields: Dict[str, Any] = Field(default_factory=dict)
    table_rows: List[Any] = Field(default_factory=list)
    footnotes: List[Any] = Field(default_factory=list)
    unresolved_items: List[Any] = Field(default_factory=list)
    summary: str = Field(default="")
