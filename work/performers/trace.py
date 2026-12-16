"""Check the body-part offsets emitted by the current geometry build."""
from pathlib import Path
import json
import math


def check(folder):
    groups = json.loads((folder / "groups.json").read_text())
    cast = json.loads((folder / "cast.json").read_text())
    required = {"head", "body", "neck"} | {
        part + side for side in ("-1", "1")
        for part in ("arm", "fore", "hand", "shin", "foot")
    }
    land = 0
    for actor, record in cast.items():
        group = groups[int(actor)]
        assert group[0] == "人物・" + record["role"], (actor, group[0])
        assert group[2] == 3 * record["tris"], (actor, group[2], record["tris"])
        labels, starts = zip(*record["regions"])
        assert required <= set(labels), (actor, required.difference(labels))
        assert starts[0] == 0 and starts[-1] < record["tris"], actor
        assert all(a <= b for a,b in zip(starts,starts[1:])), actor
        assert all(math.isfinite(n) for n in (
            record["x"], record["y"], record["z"], record["rot"], *record["chin"]
        )), actor
        land += record["y"] > -50
    assert len(cast) == 80 and land == 51
    assert cast["235"]["role"] == "porter" and cast["235"]["carrier"]
    return land, len(cast) - land - 1


if __name__ == "__main__":
    street, quay = check(Path(__file__).resolve().parents[1])
    print(f"PASS {street} street actors, {quay} quay actors and the dock porter. "
          "The two crate lifters are constructed separately.")
