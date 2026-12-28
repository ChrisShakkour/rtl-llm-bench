import shutil

import pytest

from rtlbench.validate import synth


def _have(name):
    try:
        from rtlbench.validate.sim import tool
        tool(name)
        return True
    except RuntimeError:
        return False


needs_icarus = pytest.mark.skipif(not _have("iverilog"), reason="Icarus Verilog not found (source env.sh)")
needs_yosys = pytest.mark.skipif(not synth.available(), reason="Yosys not found (source env.sh)")
