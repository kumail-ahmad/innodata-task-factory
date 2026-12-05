#!/bin/bash
set -u
mkdir -p /logs/verifier
cp /tests/test_feature_similar_command_suggestions.py /app/tests/test_feature_similar_command_suggestions.py
python /tests/score_reward.py /app /tests/fail_to_pass.json /tests/pass_to_pass.json /logs/verifier/reward.txt
