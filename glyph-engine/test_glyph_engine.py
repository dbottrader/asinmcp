import sys; sys.path.insert(0, ".")
from glyph_engine import encode, decode, lookup
corpus = ("⟦ASNB/3⟧ glyph=▲ hz=505 seq=950 prev=10cbed1e7f5a209b seal=2b263f85d5874829\n"
          "What does the ASIN-HHC record say in '2026-11-04.md'? Summarize the relevant part.\n⟦/ASNB⟧")
assert decode(corpus)["valid"]
e = encode("HOS MODE ON ack sealed reply", state="task", seq=1)
assert e["ok"] and decode(e["envelope"])["valid"], e
assert decode(e["envelope"].replace("HOS", "XXX"))["valid"] is False
assert encode("x", glyph="♞")["error"] == "E_UNKNOWN_GLYPH"
assert lookup("𓀨")["hieroglyph"]["codepoint"] == "U+13028"
assert lookup("✶")["anu28"]["name"] == "Anu"
assert lookup("♞")["ok"] is False
print("glyph-engine PY: all pass", e["hz"], e["seal"])
