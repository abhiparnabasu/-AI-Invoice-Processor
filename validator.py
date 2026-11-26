"""
"Pydantic Validation" stage of the architecture.

Deliberately kept separate from vision_extractor.py: the extractor's job is
"ask the model", this module's job is "decide whether to trust the answer".
Keeping them apart is what makes it possible to say the pipeline validates
AI output with conventional software, rather than just hoping it's correct.
"""

from schemas import Invoice


def validate_invoice(raw_data: dict) -> Invoice:
    """Validate the Vision Model API's raw output against the Invoice schema.

    Returns a fully-typed, validated Invoice on success. Raises
    pydantic.ValidationError — naming the exact field(s) at fault — if the
    model's output is incomplete or the wrong type, instead of letting bad
    data flow silently into whatever uses it next.
    """
    return Invoice.model_validate(raw_data)
