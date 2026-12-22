# Examples

Run `astra-proof demo` to produce a real local receipt from an ephemeral demonstration observer. To write sample data into a directory you control, use:

```python
import json
from pathlib import Path
from astra_proof.demo import fixture
p = Path("evidence")
p.mkdir()
policy, claim, _ = fixture(p)
Path("policy.json").write_text(json.dumps(policy))
Path("claim.json").write_text(json.dumps(claim))
```
Then use the CLI from the main README. These keys and documents are demo fixtures only, not a basis for a production trust relationship.
