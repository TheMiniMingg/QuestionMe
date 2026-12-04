# Assumptions, sensitivity and uncertainty

Paraphrased notes. Each bullet cites its source.

- All models are wrong; the useful question is whether a model's errors matter for the decision at hand, which is why users need to know a model's limitations. [@box-1976] [@pra-ss1-23] [@sr-26-2]
- Model risk in derivatives includes using a model whose assumptions do not hold for the instrument or market; different plausible models fitted to the same prices can give different values for other products, so supervisors expect outputs to be compared with alternative implementations or theories. [@derman-1996] [@cont-2006] [@pra-ss1-23]
- Sensitivity analysis varies inputs and assumptions together across their plausible ranges; one-at-a-time changes characterize interactions poorly and can understate how fragile a result is. [@saltelli-et-al-2008] [@pianosi-et-al-2016]
- Models should state their assumptions, limitations and the uncertainty in their outputs, so users do not mistake a precise-looking number for a certain one. [@saltelli-et-al-2020] [@pra-ss1-23]
- When models feed one another, aggregate model risk grows with the number of linked models; passing on each link's uncertainty, not just a point value, keeps that visible. [@pra-ss1-23] [@saltelli-et-al-2020]
- Many different models, or parameter sets of one model, can fit the same data about equally well while telling different stories about which inputs matter and giving conflicting predictions for new cases (Breiman's Rashomon effect, equifinality, predictive multiplicity). One fitted model therefore understates model uncertainty; competing models that fit about as well should be refitted and their answers compared. [@breiman-2001] [@beven-freer-2001] [@marx-calmon-ustun-2020]
