# Run the validator self-test

~~~json
{
  "version": "rain-1",
  "mode": "small",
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
  ]
}
~~~
