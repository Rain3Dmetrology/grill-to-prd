# Run the validator self-test

~~~json
{
  "version": "rain-1",
  "mode": "pipeline",
  "goal": {
    "purpose": "Run the validator self-test",
    "in_scope": [
      "local test cases"
    ],
    "out_of_scope": []
  },
  "gates": [
    {
      "id": "AC1",
      "definition": "All built-in cases match their expected verdict, exit 0",
      "acceptance_command": "python -B scripts/prd_validate.py --self-test",
      "mount_point": "repository root"
    }
  ],
  "nodes": [
    {
      "id": "read",
      "needs": [],
      "input": "fixtures",
      "output": "cases",
      "fallback": "stop"
    },
    {
      "id": "count",
      "needs": [
        "read"
      ],
      "input": "cases",
      "output": "verdicts",
      "fallback": "review"
    }
  ],
  "objects": [
    "case(name,expected)"
  ],
  "transitions": [
    "pending -> checked"
  ],
  "source": "built-in validator fixtures",
  "permissions": "read only",
  "budget": "0",
  "stop": "unexpected verdict",
  "rollback": "discard candidate output"
}
~~~
