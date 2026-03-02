from pathlib import Path

path = Path(r"C:\Users\Ceausexu\Desktop\gateway report.txt")
text = path.read_text(encoding="utf-8", errors="ignore")
lines = text.splitlines()

summary = {
    "exec_failed": sum("[tools] exec failed:" in l for l in lines),
    "edit_failed": sum("[tools] edit failed:" in l for l in lines),
    "read_failed": sum("[tools] read failed:" in l for l in lines),
    "ws_ok": sum("[ws] ⇄ res ✓ status" in l for l in lines),
    "continuity_fail_headers": sum("FAILING: continuity_stage_gate_report" in l for l in lines),
    "gitignore_errors": sum("following paths are ignored by one of your .gitignore files" in l for l in lines),
    "andand_errors": sum("token '&&' is not a valid statement separator" in l for l in lines),
    "brain_nodes_write_blocked": sum("Do not write to brain/nodes" in l for l in lines),
    "non_fatal_unhandled_rejection": sum("Non-fatal unhandled rejection" in l for l in lines),
}

first = next((l for l in lines if l.strip()), "")
last = next((l for l in reversed(lines) if l.strip()), "")

print(summary)
print("FIRST:", first)
print("LAST:", last)
