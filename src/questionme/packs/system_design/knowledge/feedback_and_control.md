# Feedback loops and control

Paraphrased notes. Each bullet cites its source.

- A system without a path from outcomes back to its rules cannot correct itself; a balancing (negative) feedback loop compares results with a goal and adjusts. [@meadows-2008] [@sterman-2000] [@astrom-murray-2021]
- Reinforcing (positive) feedback loops amplify themselves until a limit is hit; outputs that feed back into their own inputs need a limit chosen on purpose: lower gain (damping), a cap or a balancing loop. Adding a delay is not a limit and can make feedback oscillate. [@meadows-2008] [@sterman-2000] [@astrom-murray-2021]
- Delays in a feedback loop can cause overshoot and oscillation, and a large enough delay makes the loop unstable: a controller that reacts to stale measurements keeps correcting after the problem is gone. [@sterman-2000] [@meadows-2008] [@astrom-murray-2021]
- Safety can be treated as a control problem: controllers must know how the system responds to their actions, and accidents follow when practice drifts toward the boundary of safe operation without anyone noticing. [@leveson-daouk-dulac-marais-2003] [@rasmussen-1997] [@leveson-2011]
- Models whose outputs influence the data they are later trained or tuned on create hidden feedback loops that are hard to detect and analyse; predictions that influence the outcomes they predict shift the data, and a model updated on data its own decisions produced can run away. [@sculley-et-al-2015] [@ensign-et-al-2018] [@perdomo-et-al-2020]
- A load spike or a burst of retries can push a system into an overloaded state that persists after the trigger is gone, held there by feedback such as retries or a low cache hit rate (a metastable failure). Recovery usually needs load cut far below normal, by shedding it, not just removal of the trigger. [@huang-et-al-2022] [@ulrich-2016-cascading-failures]
