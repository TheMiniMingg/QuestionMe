# Coupling, interfaces and hidden dependencies

Paraphrased notes. Each bullet cites its source.

- Good module boundaries hide design decisions that are likely to change; when two modules both depend on the same hidden detail, a change to it breaks both. [@parnas-1972]
- In machine-learning and decision systems, changing any input changes everything that depends on it (entanglement), and undeclared consumers read outputs without their owners knowing. [@sculley-et-al-2015]
- A system's structure tends to mirror the communication structure of the people who build it, so parts built by different people or at different times often share assumptions nobody wrote down. [@conway-1968]
- An interface between stages should be a written contract (fields, units, meaning, version); a stage that silently filters, rescales or reorders data changes another stage's inputs without that stage knowing. [@kleppmann-2017] [@hohpe-woolf-2003]
