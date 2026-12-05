#!/bin/bash
set -u
mkdir -p /logs/verifier
cp /tests/test_feature_cli_runner_execution_metrics.py /app/tests/test_feature_cli_runner_execution_metrics.py
python /tests/score_reward.py /app /tests/fail_to_pass.json /tests/pass_to_pass.json /logs/verifier/reward.txt
