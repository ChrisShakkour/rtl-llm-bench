"""DiffuRTL v2 reward: R = 0.15 syntax + 0.15 synth + 0.70 func, func in {0, 1}.

All terms are gated by the port signature (rtlbench.validate.synth.port_gate); synth and func are gated on
syntax. syntax = the design compiles with the testbench (Icarus), synth = Yosys synth_ok (no latches, `check`
clean), func = the simulation passes.
"""

W_SYNTAX, W_SYNTH, W_FUNC = 0.15, 0.15, 0.70


def reward(gate_ok: bool, syntax: bool, synth: bool, func: bool) -> float:
    if not (gate_ok and syntax):
        return 0.0
    return round(W_SYNTAX + W_SYNTH * synth + W_FUNC * func, 4)


def reward_terms(sim_status: str, synth_ok: bool | None, gate_ok: bool | None) -> dict:
    """Terms and R from a validation result (sim status from rtlbench.validate.sim)."""
    syntax = sim_status not in ("no_code", "compile_error")
    t = {"gate": bool(gate_ok), "syntax": syntax, "synth": bool(synth_ok), "func": sim_status == "pass"}
    return t | {"R": reward(t["gate"], t["syntax"], t["synth"], t["func"])}
