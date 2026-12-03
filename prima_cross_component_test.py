import sys, os
sys.path.insert(0, "/home/kimi/.local/lib/python3.12/site-packages")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "prima_v6"))

import numpy as np
import json
from federal_consensus_node_v2 import FederalConsensusV2, Validator
from federal_prediction_market_bridge import FederalPredictionBridge, PredictionTicket
from federal_audit_logger import MerkleAuditLog

def cross_component_test(n_events: int = 500):
    validators = [Validator(f"v_{i:03d}", stake=np.random.exponential(100)) for i in range(10)]
    consensus = FederalConsensusV2(validators)
    pm_bridge = FederalPredictionBridge(epsilon=1.0)
    audit = MerkleAuditLog()

    results = {"consensus_committed": 0, "prediction_samples": [], "audit": {}}

    for i in range(n_events):
        ticket = PredictionTicket(
            agent_id=f"agent_{i % 50:03d}",
            case_id=f"case_{i % 20:03d}",
            p_conflict=np.random.beta(2, 3),
            confidence=np.random.uniform(0.6, 1.0),
            stake=np.random.exponential(50)
        )
        pm_bridge.submit(ticket)

        agg = pm_bridge.aggregate(ticket.case_id)
        if agg.get("status") != "EMPTY":
            prop = consensus.propose(f"v_{(i % 10):03d}", agg)
            for v in validators:
                consensus.vote(prop, v.node_id, np.random.random() > 0.15)
            if prop.get("status") == "COMMITTED":
                results["consensus_committed"] += 1

        audit.append(f"tenant_{i % 5:02d}", "PREDICT_SUBMIT", {
            "case_id": ticket.case_id,
            "p_conflict": ticket.p_conflict
        })

        if i % 100 == 99:
            sample_case = f"case_{np.random.randint(20):03d}"
            sample_agg = pm_bridge.aggregate(sample_case)
            results["prediction_samples"].append({"case": sample_case, **sample_agg})

    results["audit"] = {
        "total_events": len(audit.chain),
        "verified": audit.verify()
    }
    return results

if __name__ == "__main__":
    out = cross_component_test(500)
    with open("prima_cross_consistency.json", "w") as f:
        json.dump(out, f, indent=2)
    print(f"[PRIMA Cross-Test] Events=500, Committed={out['consensus_committed']}, Audit={out['audit']['verified']}")
