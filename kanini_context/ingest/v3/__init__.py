"""Ingestion agent v3: code breaks a document into numbered pieces and resolves references; the model only makes small,
constrained choices (a label per piece, then spans of text for the slots of a fixed template); code turns words into
values; two independent cross-checks from a different model test each draft against the source text.

Modules: segment (pieces), label (labels and the coverage report), fill and phrases (templates, spans, values),
checks (the v3 checks), readback and quiz (the cross-checks), client (model calls, cache, spend), run (the command
line), review (the approver's HTML sheet).
"""
