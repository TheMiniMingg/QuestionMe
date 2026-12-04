# Lineage, time and history

Paraphrased notes. Each bullet cites its source.

- Provenance answers why a value is in a result (which inputs) and where it came from (which source location); without it a wrong number is hard to trace to its cause, and lineage is how errors in derived data are found. [@buneman-khanna-tan-2001] [@simmhan-plale-gannon-2005]
- A standard provenance model records entities, the activities that produced them and the agents responsible, and open lineage specifications model jobs, runs and datasets the same way, so lineage can be stored and queried like any other data. [@w3c-prov-o-2013] [@openlineage-object-model]
- Bitemporal data keeps two times for each fact: when it was true in the world and when the system recorded it. Overwriting a value in place loses what was known at the time. [@snodgrass-1999] [@fowler-2021-bitemporal]
- Streaming and batch systems must decide how long to wait for late data (watermarks) and what to do with records that arrive after a window closes; engines drop data later than the configured threshold, which changes results without errors. [@akidau-et-al-2015] [@spark-structured-streaming-watermarks]
