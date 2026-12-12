#!/usr/bin/env bash
# Verify a synthetic record can be indexed and read in the demo; never start the crawler.
set -euo pipefail

project="tor-scrapy-test-${GITHUB_RUN_ID:-$$}-${GITHUB_RUN_ATTEMPT:-1}"
compose=(docker compose --project-name "$project")
cleanup() {
  local rc=$?
  if (( rc != 0 )); then
    "${compose[@]}" ps || true
    "${compose[@]}" logs --no-color --tail=80 opensearch dashboards || true
  fi
  "${compose[@]}" down --volumes --remove-orphans || true
}
trap cleanup EXIT
"${compose[@]}" config --quiet
"${compose[@]}" up -d opensearch dashboards

opensearch() {
  "${compose[@]}" exec -T opensearch curl --fail --silent --show-error --max-time 8 "$@"
}
for _ in {1..75}; do
  if opensearch 'http://localhost:9200/_cluster/health?wait_for_status=yellow&timeout=3s' >/dev/null 2>&1 &&
     curl --fail --silent --max-time 4 http://localhost:5601/api/status >/dev/null; then
    opensearch -H 'Content-Type: application/json' -X POST \
      'http://localhost:9200/crawler/_doc/synthetic' \
      --data '{"title":"Synthetic fixture","timestamp":"2026-01-01T00:00:00Z"}' \
      | jq -e '._id == "synthetic" and .result == "created"'
    opensearch 'http://localhost:9200/crawler/_doc/synthetic' \
      | jq -e '.found == true and ._source.title == "Synthetic fixture"'
    exit 0
  fi
  sleep 3
done
echo 'OpenSearch or Dashboards did not become ready.' >&2
exit 1
