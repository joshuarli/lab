"""Only public docs and explicit existing broad Result error type."""
from pathlib import Path
HERE=Path(__file__).parent
DOCS={
"export type Host =":"## One classified machine in the logical view.",
"export type Event =":"## One typed view or refresh event.",
"export type Input =":"## Ordered authored event stream.",
"export type Node =":"## Region-qualified logical fragment.",
"export type Patch =":"## One ordered logical key edit.",
"export type Session =":"## Current immutable component state and cache.",
"export type Advance =":"## Next session, transition effects, logical view and patches.",
"export pure start(":"## Create empty initial component session.",
"export pure current(":"## Read the current logical view.",
"export pure advance(":"## Process one event, retaining existing checked error semantics.",
}

if __name__=="__main__":
    for impl in ("baseline","candidate","root-scoped"):
        src=HERE/impl
        dest=HERE/"corrected"/impl
        dest.mkdir(parents=True,exist_ok=True)
        s=(src/"component.xsh").read_text()
        for start,doc in DOCS.items():
            assert s.count(start)==1
            s=s.replace(start,doc+"\n"+start)
        assert s.count("-> Result[Advance] {")==1
        s=s.replace("-> Result[Advance] {","-> Result[Advance, Error] {")
        (dest/"component.xsh").write_text(s)
        for name in ("main.xsh","verify.xsh"):(dest/name).write_bytes((src/name).read_bytes())
