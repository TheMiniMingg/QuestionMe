# Feedback loops and control

Paraphrased notes. Each bullet cites its source.

- A system without a path from outcomes back to its rules cannot correct itself; a balancing (negative) feedback loop compares results with a goal and adjusts. [@meadows-2008] [@sterman-2000]
- Reinforcing (positive) feedback loops amplify themselves until a limit is hit; outputs that feed back into their own inputs need damping, a cap or a delay chosen on purpose. [@meadows-2008] [@sterman-2000]
- Delays in a feedback loop cause overshoot and oscillation: a controller that reacts to stale measurements keeps correcting after the problem is gone. [@sterman-2000]
- Safety comes from control: each controller needs an accurate model of the process it controls, and accidents follow when that model drifts from reality without anyone noticing. [@leveson-2011]
- Models whose outputs influence the data they are later trained or tuned on create hidden feedback loops that are hard to detect and analyse. [@sculley-et-al-2015]
