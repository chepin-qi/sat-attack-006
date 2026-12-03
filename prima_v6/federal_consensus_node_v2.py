import numpy as np
import hashlib, time, json, random
from dataclasses import dataclass, field
from typing import List, Dict, Tuple
from collections import defaultdict

@dataclass
class Validator:
    node_id: str
    stake: float
    reputation: float = 1.0
    last_active: float = field(default_factory=time.time)
    slash_count: int = 0

    def effective_weight(self, decay_lambda: float = 0.01) -> float:
        dt = time.time() - self.last_active
        decay = np.exp(-decay_lambda * dt)
        return self.stake * self.reputation * decay

class SybilDetector:
    """基于行为指纹的女巫检测器"""
    def __init__(self, threshold: float = 0.95):
        self.threshold = threshold
        self.fingerprints: Dict[str, Dict] = {}

    def record(self, node_id: str, action_vector: Tuple):
        fp = hashlib.sha256(json.dumps(action_vector, sort_keys=True).encode()).hexdigest()[:16]
        self.fingerprints.setdefault(fp, set()).add(node_id)

    def detect(self) -> List[set]:
        return [nodes for nodes in self.fingerprints.values() if len(nodes) > 1]

class FederalConsensusV2:
    def __init__(self, validators: List[Validator], quorum: float = 0.67):
        self.validators = {v.node_id: v for v in validators}
        self.quorum = quorum
        self.sybil = SybilDetector()
        self.log: List[Dict] = []

    def propose(self, proposer_id: str, block_data: dict) -> dict:
        if proposer_id not in self.validators:
            return {"status": "REJECT", "reason": "unknown_validator"}
        prop = {
            "hash": hashlib.sha256(json.dumps(block_data, sort_keys=True).encode()).hexdigest()[:24],
            "proposer": proposer_id,
            "timestamp": time.time(),
            "data": block_data,
            "votes": {}
        }
        return prop

    def vote(self, proposal: dict, voter_id: str, decision: bool) -> dict:
        v = self.validators.get(voter_id)
        if not v:
            return {"status": "REJECT"}
        w = v.effective_weight()
        proposal["votes"][voter_id] = {"decision": decision, "weight": w}
        total = sum(v["weight"] for v in proposal["votes"].values())
        approve = sum(v["weight"] for v in proposal["votes"].values() if v["decision"])
        if total > 0 and approve / total >= self.quorum:
            proposal["status"] = "COMMITTED"
        else:
            proposal["status"] = "PENDING"
        return proposal

    def batch_test(self, n_events: int = 3000):
        for i in range(n_events):
            data = {"tx": hashlib.sha256(str(i).encode()).hexdigest()[:12], "value": random.random()}
            p = self.propose(random.choice(list(self.validators.keys())), data)
            for vid in self.validators:
                self.vote(p, vid, random.random() > 0.1)
        return {"events": n_events, "committed": sum(1 for e in self.log if e.get("status")=="COMMITTED")}

if __name__ == "__main__":
    vals = [Validator(f"node_{i:03d}", stake=random.uniform(10, 1000)) for i in range(20)]
    fc = FederalConsensusV2(vals)
    r = fc.batch_test(3000)
    print(f"[PRIMA-ConsensusV2] {r}")
