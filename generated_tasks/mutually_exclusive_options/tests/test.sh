#!/bin/bash
set -u
mkdir -p /logs/verifier
cp /tests/test_feature_mutually_exclusive_options.py /app/tests/test_feature_mutually_exclusive_options.py
python /tests/score_reward.py /app /tests/fail_to_pass.json /tests/pass_to_pass.json /logs/verifier/reward.txt
