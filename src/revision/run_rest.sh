#!/bin/sh
# Remaining revision checks, run one after another (3.7 GB RAM: never in parallel). From Paper7/: sh src/revision/run_rest.sh
cd "$(dirname "$0")/../.."
[ -f results/revision/receiver_c1.md ] || python -I src/revision/receiver_checks.py c1 > results/revision_c1.log 2>&1 || echo "receiver c1 failed"
python -I src/revision/receiver_checks.py k1 > results/revision_k1.log 2>&1 || echo "receiver k1 failed"
python -I src/revision/k1_checks.py > results/revision_k1checks.log 2>&1 || echo "k1_checks failed"
python -I src/revision/node_checks.py > results/revision_node.log 2>&1 || echo "node_checks failed"
python -I src/revision/age_cap.py 2 6 0.7 40 80 160 320 > results/revision_agecap2.log 2>&1 || echo "age_cap K=2 failed"
python -I src/revision/age_cap.py 8 6 0.9 160 > results/revision_agecap8.log 2>&1 || echo "age_cap K=8 failed"
echo "run_rest done $(date +%T)"
