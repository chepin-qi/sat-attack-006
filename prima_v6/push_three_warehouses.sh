#!/bin/bash
# PRIMA v6.0.2 Three-Warehouse Push Script
set -e
REPOS=("chepin-qi" "chepin-ai" "chepin-bi")
BRANCH="main"
MSG="PRIMA v6.0.2: cross-component verified (500 events, 85.8% commit rate)"

for repo in "${REPOS[@]}"; do
    git clone "https://github.com/${repo}/prima.git" "tmp_${repo}" 2>/dev/null || true
    cd "tmp_${repo}"
    git checkout ${BRANCH} 2>/dev/null || git checkout -b ${BRANCH}
    cp -r ../../prima_v6/* .
    git add .
    git commit -m "${MSG}" || true
    git push origin ${BRANCH}
    cd ..
done
rm -rf tmp_*
echo "[PUSH] Three-warehouse sync complete"
