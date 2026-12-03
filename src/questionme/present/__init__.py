"""Question formats (W15): show a question as a chart, table, comparison, timeline, diagram,
worked example or code excerpt when that is clearer than words.

* :mod:`questionme.present.formats`: the format registry and built-in handlers.
* :mod:`questionme.present.data`: refs and paths into a review's calculations and fetches.
* :mod:`questionme.present.build`: the model's request to a stored ``Presentation``.
* :mod:`questionme.present.render`: text, PNG, SVG and native HTML.
* :mod:`questionme.present.html`: question and review pages (for the digest and web page).
* :mod:`questionme.present.files`: those files in the data folder.

See ``docs/question-formats.md``.
"""

from questionme.present.build import (
    PresentationOut,
    build_presentation,
    formats_prompt,
    model_texts,
)
from questionme.present.data import DataSources, PresentationError

__all__ = [
    "DataSources",
    "PresentationError",
    "PresentationOut",
    "build_presentation",
    "formats_prompt",
    "model_texts",
]
