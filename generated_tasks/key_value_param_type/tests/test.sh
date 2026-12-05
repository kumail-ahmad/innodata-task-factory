#!/bin/bash
set -u
mkdir -p /logs/verifier
cp /tests/test_feature_key_value_param_type.py /app/tests/test_feature_key_value_param_type.py
python /tests/score_reward.py /app /tests/fail_to_pass.json /tests/pass_to_pass.json /logs/verifier/reward.txt
