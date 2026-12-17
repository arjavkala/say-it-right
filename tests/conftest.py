import uuid

import hume_client as api


def response(query, index=1):
    """Fixed test vectors only. No service calls or saved fixture responses."""
    probs = dict.fromkeys(api.options(query), 0)
    probs[list(probs)[index]] = 0.78
    probs["unclear"] = 0.22
    return {
        "run_id": str(uuid.uuid4()),
        "received": {"input_tokens": 128},
        "answers": dict(
            focus={"type": "choice", "probabilities": probs},
            **{
                k: {"type": "noul", "noul": v}
                for k, v in {
                    "clear": 0.9,
                    "repair": 0.85,
                    "query": 0.08,
                    "hesitate": 0.12,
                }.items()
            },
        ),
    }
