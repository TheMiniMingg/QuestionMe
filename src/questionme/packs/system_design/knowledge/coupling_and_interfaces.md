# Coupling, interfaces and hidden dependencies

Paraphrased notes. Each bullet cites its source.

- Good module boundaries hide design decisions that are likely to change; when two modules both depend on the same hidden detail, a change to it breaks both. [@parnas-1972] [@maccormack-rusnak-baldwin-2006]
- Machine-learning and decision components are hard to keep as separate modules: changing any input changes everything that depends on it (entanglement), and undeclared consumers can read outputs without their owners knowing. [@sculley-et-al-2015] [@amershi-et-al-2019]
- A system's structure tends to mirror the communication structure of the organisation that designs it, so the seams between teams become seams in the system; an empirical test of this mirroring found strong evidence for it. [@conway-1968] [@maccormack-baldwin-rusnak-2012]
- An interface between stages should be a written contract (fields, units, meaning, version); a stage that silently filters, rescales or reorders data changes another stage's inputs without that stage knowing. [@kleppmann-2017] [@hohpe-woolf-2003] [@confluent-data-contracts] [@sculley-et-al-2015]
