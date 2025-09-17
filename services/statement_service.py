import os
import re
import pdfplumber
import numpy as np
from typing import List
from dotenv import load_dotenv

from models.process_schema import ElementResult

# LangChain/OpenAI imports
from langchain_openai import ChatOpenAI
from langchain.output_parsers import StructuredOutputParser, ResponseSchema
from langchain.embeddings import OpenAIEmbeddings

# Load env
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
assert OPENAI_API_KEY, "OPENAI_API_KEY missing in .env"

# Initialize LLM (swap model if you want)
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, openai_api_key=OPENAI_API_KEY)

# Initialize embeddings (used for semantic validation)
embeddings = OpenAIEmbeddings(openai_api_key=OPENAI_API_KEY)

# --- Configuration / thresholds ---
EMBEDDING_SIM_THRESHOLD = 0.72  # semantic similarity threshold (0-1). Tweak if needed.
MIN_SNIPPET_LENGTH = 30         # minimal characters for a snippet to be considered plausible evidence

# Requirements & expected keywords per requirement (expand as needed)
TEMPLATE_REQUIREMENTS = {
    "Company structure": {
        "prompt": "Describe the company's structure, operations, and subsidiaries.",
        "keywords": ["company structure", "group", "subsidiary", "operations", "portfolio", "head office", "subsidiaries"],
    },
    "Supply chains": {
        "prompt": "Explain the company's supply chain, key suppliers, and sourcing regions.",
        "keywords": ["supply chain", "supplier", "suppliers", "sourcing", "procure", "procurement", "tier one", "tier 1"],
    },
    "Risk assessment": {
        "prompt": "Identify risks of modern slavery and the due diligence steps taken.",
        "keywords": ["risk assessment", "due diligence", "risks", "risk register", "assessment", "due diligence questionnaire"],
    },
    "Policies": {
        "prompt": "Summarize policies to prevent forced or child labour, such as Codes of Conduct.",
        "keywords": ["policy", "policies", "code of conduct", "modern slavery policy", "supplier code", "whistleblower"],
    },
    "Training": {
        "prompt": "Provide details of training programs for staff on modern slavery risks.",
        "keywords": ["training", "training program", "training programs", "staff training", "modern slavery training", "mandatory training", "awareness training"],
    },
}

# Generic phrases that are too vague to count as evidence
GENERIC_PHRASES = [
    "committed to", "is committed to identifying", "identifying, assessing and addressing",
    "we are committed to", "ensure our staff are well-trained", "we are committed to", "we will continue to",
]

# --- Structured Output Parser setup ---
schemas = [
    ResponseSchema(name="coverage_level", description="Fully Covered | Partially Covered | Not Covered"),
    ResponseSchema(name="evidence_snippet", description="The single best quote from the text"),
    ResponseSchema(name="summary", description="One-sentence summary of company's action"),
    ResponseSchema(name="confidence_score", description="Float between 0.0 and 1.0"),
    ResponseSchema(name="rationale", description="Step-by-step reasoning of decision"),
]
parser = StructuredOutputParser.from_response_schemas(schemas)
FORMAT_INSTRUCTIONS = parser.get_format_instructions()

PROMPT_TEMPLATE = """You are an expert AI analyst evaluating corporate Modern Slavery statements
against the International Reporting Template.

Requirement: "{requirement}"

Company Statement Text:
------------
{text}
------------

Follow the rules:
- STRICTLY return valid JSON (no markdown, no code fences, no extra commentary).
- Use this schema exactly:
{format_instructions}
"""


# --- Utility helpers ---
def clean_text_snippet(snippet: str) -> str:
    """Trim and normalize snippet text."""
    return snippet.strip().replace("\n", " ")


def contains_keyword(snippet: str, keywords: List[str]) -> bool:
    s = snippet.lower()
    for kw in keywords:
        if re.search(rf"\b{re.escape(kw.lower())}\b", s):
            return True
    return False


def contains_generic_phrase(snippet: str) -> bool:
    s = snippet.lower()
    for gp in GENERIC_PHRASES:
        if gp in s:
            return True
    return False


def embed_similarity(text_a: str, text_b: str) -> float:
    """Return cosine similarity between embeddings of two texts. On error, return 0.0."""
    try:
        vec_a = embeddings.embed_query(text_a)
        vec_b = embeddings.embed_query(text_b)
        a = np.array(vec_a, dtype=float)
        b = np.array(vec_b, dtype=float)
        denom = (np.linalg.norm(a) * np.linalg.norm(b))
        if denom == 0:
            return 0.0
        return float(np.dot(a, b) / denom)
    except Exception:
        return 0.0


def is_evidence_strong(requirement_key: str, snippet: str, requirement_prompt: str):
    """
    Decide if the snippet is strong enough evidence for the requirement.
    Returns (is_strong, reason_explanation)
    """
    if not snippet or len(snippet.strip()) < MIN_SNIPPET_LENGTH:
        return False, "Snippet is empty or too short."

    snippet_clean = clean_text_snippet(snippet)

    # 1) Generic phrase filter: if it contains obviously generic boilerplate, reject
    if contains_generic_phrase(snippet_clean):
        return False, "Snippet contains generic boilerplate language and is not specific evidence."

    # 2) Keyword match (strict): if any of the requirement's keywords appear, accept
    keywords = TEMPLATE_REQUIREMENTS.get(requirement_key, {}).get("keywords", [])
    if contains_keyword(snippet_clean, keywords):
        return True, "Snippet contains requirement-specific keywords."

    # 3) Semantic similarity fallback using embeddings
    sim = embed_similarity(requirement_prompt, snippet_clean)
    if sim >= EMBEDDING_SIM_THRESHOLD:
        return True, f"Snippet passed semantic similarity threshold (sim={sim:.2f})."

    return False, f"Snippet failed keyword and semantic checks (sim={sim:.2f})."


# --- Main public function used by your controller ---
async def process_statement_pdf(filepath: str) -> List[ElementResult]:
    # 1. Extract text from PDF
    text = ""
    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text += page_text + "\n"

    # 2. For each requirement, call LLM and then validate evidence
    elements: List[ElementResult] = []
    for name, meta in TEMPLATE_REQUIREMENTS.items():
        requirement_prompt = meta["prompt"]
        prompt = PROMPT_TEMPLATE.format(
            requirement=requirement_prompt,
            text=text[:9000],  # trim to avoid token/time explosion
            format_instructions=FORMAT_INSTRUCTIONS,
        )

        # Call LLM (wrapped in try/except)
        try:
            response = llm.invoke(prompt)
            raw = response.content
            parsed = parser.parse(raw)
        except Exception as e:
            # On failure, produce a safe "Not Covered" result with explanation
            parsed = {
                "coverage_level": "Not Covered",
                "evidence_snippet": "",
                "summary": "LLM or parser failed",
                "confidence_score": 0.0,
                "rationale": f"LLM or parser error: {str(e)}"
            }

        # Normalize parsed fields
        coverage_level = parsed.get("coverage_level", "Not Covered")
        evidence_snippet = (parsed.get("evidence_snippet") or "").strip()
        summary = parsed.get("summary", "")
        try:
            confidence_score = float(parsed.get("confidence_score", 0.0))
        except Exception:
            confidence_score = 0.0
        rationale = parsed.get("rationale", "")

        # Post-validate the evidence snippet
        is_strong, validation_reason = is_evidence_strong(
            name, evidence_snippet, requirement_prompt
        )

        if not is_strong:
            # Reject weak / irrelevant evidence: clear evidence and mark as Not Covered
            final_coverage = "Not Covered"
            final_evidence = []
            final_confidence = 0.0
            final_rationale = (
                f"Evidence rejected by verifier: {validation_reason} "
                f"Original model snippet (truncated): \"{evidence_snippet[:250]}\". "
                f"Model rationale: {rationale}"
            )
        else:
            # accept model's judgement, but clamp/normalize values
            final_coverage = coverage_level
            final_evidence = [clean_text_snippet(evidence_snippet)]
            final_confidence = min(max(confidence_score, 0.0), 1.0)
            final_rationale = rationale or validation_reason

        elements.append(
            ElementResult(
                name=name,
                present=(final_coverage != "Not Covered"),
                confidence=float(final_confidence),
                evidence=final_evidence,
                rationale=final_rationale,
            )
        )

    return elements
