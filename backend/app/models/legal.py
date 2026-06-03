from pydantic import BaseModel


class LegalCitation(BaseModel):
    act_name: str
    section: str
    jurisdiction: str
    fine_min: int | None = None
    fine_max: int | None = None
    source_pdf: str | None = None
    page_number: int | None = None
    excerpt: str | None = None


class LegalResponse(BaseModel):
    answer: str
    citations: list[LegalCitation]
    confidence: float
    can_contest: bool | None = None
    procedure_steps: list[str] = []
    disclaimer: str = (
        "This is legal information, not legal advice. "
        "Consult a qualified advocate for your specific situation."
    )
