# Schemas, contracts and change

Paraphrased notes. Each bullet cites its source.

- Data outlives code: when a producer changes a schema, old and new readers and writers coexist, so changes must keep backward and forward compatibility or be versioned. [@kleppmann-2017] [@protobuf-proto3-guide] [@confluent-schema-evolution]
- Schema registries define compatibility modes (backward, forward, full) and check each new schema version before accepting it; without such a check a renamed or retyped field can break readers, sometimes silently. [@confluent-schema-evolution] [@aws-glue-schema-registry]
- Declarative data-quality checks (completeness, uniqueness, ranges, consistency) run at each stage catch bad batches before they spread, and should be versioned with the pipeline. [@schelter-et-al-2018] [@breck-et-al-2019]
- Joining on a key that is not unique on one side multiplies rows; an inner join on a key with gaps drops rows. Both change totals with no error, so a merge should state and check the expected cardinality. [@pandas-merge-validate] [@dplyr-mutate-joins]
