"""Pull the design out of a model reply.

Same rule as AtomRTL's `extract_code(response, allow_bare=True)` (its --mode oneshot scoring), so results
compare with the AtomRTL one-shot numbers: the last fenced block that contains `endmodule`; with no such
block, the unfenced text from the first `module` to the last `endmodule`.
"""

import re

_FENCE_RE = re.compile(r"```[ \t]*([\w+-]*)[ \t]*\n(.*?)```", re.DOTALL)
_BARE_MODULE_RE = re.compile(r"^\s*module\b.*\bendmodule\b", re.MULTILINE | re.DOTALL)


def extract_code(response: str, allow_bare: bool = True) -> str | None:
    blocks = [body for _, body in _FENCE_RE.findall(response) if "endmodule" in body]
    if blocks:
        return blocks[-1].strip() + "\n"
    if allow_bare and (m := _BARE_MODULE_RE.search(response)):
        return m.group(0).strip() + "\n"
    return None
