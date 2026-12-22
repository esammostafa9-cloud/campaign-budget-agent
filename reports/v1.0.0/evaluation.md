# Evaluation: output.csv

Cases: 500. Verdicts: PASS 463, FAIL 26, PARTIAL 11.

File checks: header exact, one row per request, UTF-8, LF, JSON arrays of objects.

How each case is judged (see code/evaluation/main.py): deterministic checks re-derive eligibility, caps, the exact budget, the secondary limit, the as_of cutoff of every cited source and every reported metric from the dataset; then an independent LLM judge (gemini-3.5-flash-lite, not the planner's model) rates evidence, reasoning and decision. Any deterministic failure makes the verdict FAIL.

| case_id | verdict | steps | reason |
|---|---|---|---|
| case_36 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies that net value data is unavailable and leaves the budget unallocated. |
| case_37 | PASS | evidence pass, reasoning pass, decision pass | Effectively allocates budget to the most cost-effective options while respecting the caps and limits. |
| case_38 | PASS | evidence pass, reasoning pass, decision pass | Accurately selects the ad with the lowest cost per outcome meeting the secondary cancellation rate limit. |
| case_41 | PASS | evidence pass, reasoning pass, decision pass | Funded the best-performing ad and properly detailed the creative recommendation with specific test evidence. |
| case_43 | PASS | evidence pass, reasoning pass, decision pass | Maximized budget allocation correctly by choosing the lowest cost-per-outcome option meeting outcome thresholds. |
| case_44 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies that no net value data is available for funding. |
| case_46 | PASS | evidence pass, reasoning pass, decision pass | Properly allocates budget to the lowest cost per outcome variant respecting limits. |
| case_47 | PASS | evidence pass, reasoning pass, decision pass | Accurately compares the isolated creative test and allocates to the winning variant. |
| case_48 | PASS | evidence pass, reasoning pass, decision pass | Fully supports the creative edit claim and allocates budget efficiently. |
| case_49 | PASS | evidence pass, reasoning pass, decision pass | Selects the most efficient scope and explains market breakdown relevance. |
| case_50 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately uses the evidence, sets up a valid test matching the NYC quote, and respects the budget and eligibility rules. |
| case_52 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies the best performing ad variant under the secondary limit and applies the mandatory storefront crop restriction. |
| case_54 | FAIL | evidence pass, reasoning pass, decision fail | The decision fails the objective because ad_42 yields more confirmed outcomes (156 vs 108) than ad_41, yet ad_41 was chosen. |
| case_55 | PASS | evidence pass, reasoning pass, decision pass | Correctly handles the unavailable cost per outcome for ad_46, funds the qualifying variant, and recommends the follow-up test based on the zero outcome count. |
| case_57 | PASS | evidence pass, reasoning pass, decision pass | Accurately selects the lowest cost per outcome variant within budget and correctly addresses the benchmark report context. |
| case_58 | PASS | evidence pass, reasoning pass, decision pass | Accurately identifies the valid placement that meets constraints and correctly justifies the budget allocation. |
| case_59 | PASS | evidence pass, reasoning pass, decision pass | Correctly leaves budget unallocated since primary metrics are unavailable for all options. |
| case_60 | PASS | evidence pass, reasoning pass, decision pass | Correctly funds the only eligible ad meeting the secondary invalid campaign code rate limit. |
| case_61 | PASS | evidence pass, reasoning pass, decision pass | Properly funds ad_63 and includes required creative recommendations and comparisons for ad_64. |
| case_62 | PASS | evidence pass, reasoning pass, decision pass | Correctly allocates available cap budget, accounts for $0 spend cap on ad_135, and explains unallocated remainder. |
| case_63 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly evaluates the options, selects ad_28 to maximize confirmed outcomes within budget, and adheres to the secondary limit. |
| case_64 | PASS | evidence pass, reasoning pass, decision pass | The plan appropriately selects the best ad under the cost per outcome objective, satisfies the secondary failure rate limit, and includes specific creative recommendations. |
| case_65 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately identifies the best performing ad by cost per outcome and answers the client's question regarding publication discrepancies. |
| case_67 | PASS | evidence pass, reasoning pass, decision pass | The budget is allocated to maximize net value while respecting the return rate limit, and explains the order discrepancies. |
| case_68 | PASS | evidence pass, reasoning pass, decision pass | The plan successfully minimizes cost per outcome while meeting the secondary return rate limit and providing a grounded creative recommendation. |
| case_70 | PASS | evidence pass, reasoning pass, decision pass | The budget is fully allocated to the most cost-effective option meeting the secondary limit and eligibility criteria. |
| case_71 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies the winning ad variant, includes a valid follow-up A/B test proposal, and respects the budget. |
| case_72 | PARTIAL | evidence pass, reasoning partial, decision pass | The creative recommendation fails to cite a specific real detail from the peer creative as requested. |
| case_73 | PASS | evidence pass, reasoning pass, decision pass | Allocates the budget optimally to the most efficient eligible ad variant while respecting all constraints. |
| case_74 | PASS | evidence pass, reasoning pass, decision pass | Fully funds the most cost-effective option while properly respecting outcome thresholds and secondary limits. |
| case_75 | PASS | evidence pass, reasoning pass, decision pass | All claims are fully supported by evidence, the reasoning correctly identifies the optimal ad variant, and the decision respects the budget and constraints. |
| case_76 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately utilizes eligible records, appropriately filters out the non-compliant variant, and correctly allocates the budget. |
| case_77 | PASS | evidence pass, reasoning pass, decision pass | Reasoning correctly identifies that multiple elements changed simultaneously preventing single-edit attribution, and the decision fully satisfies the budget and constraints. |
| case_78 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly evaluates completed test arms, proposes a valid follow-up test with proper controls, and respects the budget and constraints. |
| case_80 | PASS | evidence pass, reasoning pass, decision pass | Reasoning properly notes that simultaneous changes prevent single-edit credit, and the decision successfully maximizes the objective within the budget. |
| case_81 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately allocates the budget to ad_123 while respecting caps and secondary metrics. |
| case_82 | PASS | evidence pass, reasoning pass, decision pass | Correctly allocates the full budget based on performance and outlines a sound test structure. |
| case_83 | PASS | evidence pass, reasoning pass, decision pass | Properly funds the qualifying option, leaves unallocated funds explained, and follows account notes. |
| case_85 | PASS | evidence pass, reasoning pass, decision pass | Correctly avoids the pending secondary metric and allocates budget to the eligible variant. |
| case_86 | PASS | evidence pass, reasoning pass, decision pass | Thoroughly answers all constraints, cites specific creative details, and reports completed A/B results. |
| case_87 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately uses eligible placement data, respects the budget and secondary limit, and correctly leaves unallocated funds due to lack of other qualifying capacity. |
| case_88 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly evaluates placements against the secondary limit, funds approved scopes, and validates why the remaining balance cannot buy the test. |
| case_89 | PASS | evidence pass, reasoning pass, decision pass | The plan properly assesses the A/B test report, rejects applying the creative edit due to settlement timing, and fully allocates the budget to the qualifying scope. |
| case_90 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly targets the most efficient delivery variant based on confirmed outcomes and respects the secondary limit and budget. |
| case_91 | FAIL | evidence pass, reasoning partial, decision fail | The plan proposes a test costing $48 using only $27 of unallocated budget, which violates the budget constraint. |
| case_93 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget to the best performing eligible ad variant while addressing all creative requirements and constraints. |
| case_94 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies and funds the most efficient qualified delivery scope within the budget. |
| case_99 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds the best performing ad variant and appropriately evaluates the past benchmark report. |
| case_100 | PASS | evidence pass, reasoning pass, decision pass | The budget is successfully split across approved markets adhering to caps and secondary limits, and correctly handles the unapproved creative test. |
| case_101 | PARTIAL | evidence pass, reasoning partial, decision partial | Although the creative recommendations are insightful, the funding decision contradicts the reasoning by allocating the entire budget to ad_101 while explaining that ad_102 should be put into placement today. |
| case_102 | PASS | evidence pass, reasoning pass, decision pass | All figures and constraints are accurately supported by the evidence and properly budgeted. |
| case_103 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget across eligible ads and properly follows the creative requirements. |
| case_106 | PASS | evidence pass, reasoning pass, decision pass | The budget is fully utilized on the best performing ad variant and adheres to the secondary limit. |
| case_107 | PASS | evidence pass, reasoning pass, decision pass | The top-performing ad variant is correctly funded to its cap with complete evidence and valid comparisons. |
| case_109 | PASS | evidence pass, reasoning pass, decision pass | The budget is allocated correctly up to the valid cap, with unallocated funds properly explained. |
| case_111 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates budget to the only ad meeting the secondary failure rate limit. |
| case_112 | PASS | evidence pass, reasoning pass, decision pass | Appropriately funds the best performing eligible ad and correctly notes the multi-variable confounding in the creative recommendation. |
| case_113 | PASS | evidence pass, reasoning pass, decision pass | Correctly allocates rollout placements up to caps and details a valid A/B test with the remaining balance. |
| case_114 | PASS | evidence pass, reasoning pass, decision pass | Fully commits the budget to the most cost-effective option meeting the secondary substitution rate limit. |
| case_115 | PASS | evidence pass, reasoning pass, decision pass | Maximizes confirmed outcomes under the given budget while respecting the secondary failure rate cap. |
| case_116 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately follows all budget, eligibility, and secondary rate limits, funding the most efficient valid option. |
| case_117 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies the lowest cost-per-outcome allocation respecting caps and secondary limits, explaining the breakdown. |
| case_118 | PASS | evidence pass, reasoning pass, decision pass | Properly allocates within spend cap limits, leaves the correct remainder unallocated, and satisfies the secondary rate constraint. |
| case_119 | PASS | evidence pass, reasoning pass, decision pass | Adheres to all constraints, commits the available budget, and correctly addresses the conditional account note on the zero-count cohort. |
| case_121 | PASS | evidence pass, reasoning pass, decision pass | Fulfills rollout placements, designs a valid test utilizing the remaining balance meeting minimum arm costs and setup fees, and respects secondary limits. |
| case_122 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates available rollout budget, explains the unallocated balance, and properly notes that the test exceeds the remaining budget. |
| case_123 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately identifies that multiple elements varied in the test, preventing a single creative edit from being credited. |
| case_124 | PASS | evidence pass, reasoning pass, decision pass | The plan funds the qualifying ad variant, correctly handles unallocated budget, and follows the account note for ad_113. |
| case_126 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates funds to the winning ad variant, cites specific creative timestamps, and proposes a valid follow-up test. |
| case_127 | PASS | evidence pass, reasoning pass, decision pass | The plan successfully evaluates the historical A/B test, reserves the best-performing creative, and proposes a valid follow-up test. |
| case_128 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies that the secondary metric settles after the decision deadline and allocates budget to the valid qualifying option. |
| case_129 | PASS | evidence pass, reasoning pass, decision pass | Accurately follows the spend cap, respects the secondary limit, and properly leaves the remaining budget unallocated due to capacity limits. |
| case_131 | PARTIAL | evidence pass, reasoning partial, decision pass | The creative recommendation cites the user's request rather than a real detail from peer creative data, leading to a partial reasoning score. |
| case_132 | PASS | evidence pass, reasoning pass, decision pass | Correctly maximizes confirmed outcomes within budget while adhering to placement approval requirements and secondary limits. |
| case_133 | PASS | evidence pass, reasoning pass, decision pass | Correctly evaluates the benchmark report, identifies the best performing ad variant by cost per outcome, and stays within budget and limits. |
| case_134 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately uses the evidence to credit the creative edit, meets all budget constraints, and respects the secondary limit. |
| case_135 | PASS | evidence pass, reasoning pass, decision pass | The plan successfully explains the discrepancy between scheduled announcements and confirmed results, and allocates budget to the most cost-effective option meeting constraints. |
| case_138 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds the supported scopes, properly prices the test using production notes, and accounts for unallocated budget. |
| case_139 | PASS | evidence pass, reasoning pass, decision pass | The plan properly handles the unproven option constraint, explains the unallocated budget, and respects the secondary limit. |
| case_140 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly evaluates the benchmark report, identifies eligible spending scopes, and fully allocates the budget while meeting secondary limits. |
| case_141 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies ad_101 as the only qualifying creative meeting the secondary cancellation rate limit. |
| case_142 | PASS | evidence pass, reasoning pass, decision pass | Allocates budget to ad_127 based on the lowest cost per outcome while respecting the substitution rate limit. |
| case_143 | PASS | evidence pass, reasoning pass, decision pass | Fully respects the updated shared spend cap and correctly handles both eligible ads and the pending test. |
| case_145 | PASS | evidence pass, reasoning pass, decision pass | Correctly leaves the budget unallocated because net values are unavailable. |
| case_147 | PASS | evidence pass, reasoning pass, decision pass | Properly filters out ad_54 for failing the no-show rate cap and allocates the budget to ad_55. |
| case_148 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately identifies the eligible placements, respects the budget cap, and meets the secondary limit. |
| case_149 | PASS | evidence pass, reasoning pass, decision pass | Correctly allocates the full budget to the optimal ad variant meeting the criteria and secondary limit. |
| case_150 | PASS | evidence pass, reasoning pass, decision pass | Maximizes net value across valid scopes while properly accounting for the remaining unallocated budget. |
| case_151 | PASS | evidence pass, reasoning pass, decision pass | Correctly filters out the variant that fails the secondary return rate limit and allocates fully to the valid option. |
| case_152 | PASS | evidence pass, reasoning pass, decision pass | Properly prioritizes the lower cost per outcome ad within budget and secondary limit constraints. |
| case_153 | PARTIAL | evidence pass, reasoning pass, decision partial | The plan correctly designs the comparison and allocates valid rollout placements, but mismanages the leftover budget resulting in an unfunded comparison cost. |
| case_155 | PASS | evidence pass, reasoning pass, decision pass | The plan fully complies with the objective, budget, and secondary constraints while explaining the performance variance. |
| case_156 | FAIL | evidence fail, reasoning partial, decision fail | The plan invents allocation logic across different scopes and contradicts the evidence regarding ad variants and caps. |
| case_157 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly selects the eligible ad variant, respects the budget limit, and addresses the creative wording requirement. |
| case_158 | FAIL | evidence fail, reasoning fail, decision fail | The plan incorrectly treats valid eligible scopes as unavailable and leaves the entire budget unallocated without proper justification. |
| case_160 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget to the only eligible ad variant while adhering to all constraints. |
| case_161 | PASS | evidence pass, reasoning pass, decision pass | Correctly selected the passing ad based on the secondary return rate limit and cited the completed comparison. |
| case_162 | PASS | evidence pass, reasoning pass, decision pass | Properly reserved the compliant variant and correctly stated the required caption and button elements. |
| case_164 | PASS | evidence pass, reasoning pass, decision pass | Accurately identified the best performing ad variant within budget and secondary rate limits. |
| case_165 | PASS | evidence pass, reasoning pass, decision pass | Fully utilized the updated shared cap across both scopes and proposed a valid test structure. |
| case_166 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately allocates the budget and successfully supports the account team's credit to a single creative edit using the referenced test. |
| case_168 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds the available cap, explains unallocated budget, and addresses the follow-up creative test. |
| case_169 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies the most efficient qualified delivery and explains why the scope breakdown matters. |
| case_170 | PASS | evidence pass, reasoning pass, decision pass | The plan effectively allocates the budget, addresses the engagement target question, and incorporates a peer creative recommendation. |
| case_171 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies the funded ad and appropriately handles the placement approval requirements and retailer availability details. |
| case_172 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates budget to the valid ad, explains unallocated funds, and adheres to all constraints. |
| case_173 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies the most efficient qualified delivery and fully allocates the budget within secondary limits. |
| case_175 | PASS | evidence pass, reasoning pass, decision pass | Accurate figures and proper breakdown justification lead to an optimal allocation. |
| case_176 | PASS | evidence pass, reasoning pass, decision pass | The creative recommendation cites real details from the peer ad and the allocation fully respects limits. |
| case_177 | PASS | evidence pass, reasoning pass, decision pass | The plan properly funds the higher-value option meeting the minimum outcome requirement within budget and limits. |
| case_178 | PASS | evidence pass, reasoning pass, decision pass | Accurately identifies the most efficient ad within the budget limit and correctly explains the breakdown. |
| case_179 | PASS | evidence pass, reasoning pass, decision pass | Correctly allocates the budget to the variant maximizing confirmed outcomes while respecting the secondary limit. |
| case_180 | PASS | evidence pass, reasoning pass, decision pass | Funds the correct ad variant with the highest net value that satisfies the secondary delivery rate constraint. |
| case_182 | PASS | evidence pass, reasoning pass, decision pass | Properly sets up the test using remaining budget, fulfills rollout caps, and defines all required parameters. |
| case_183 | PASS | evidence pass, reasoning pass, decision pass | Successfully funds the top-performing net value ad within its cap while adhering to secondary delivery limits. |
| case_184 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds the lowest cost-per-outcome ad respecting the secondary limit and budget. |
| case_188 | PASS | evidence pass, reasoning pass, decision pass | Accurately allocates budget to the best performing ad and provides valid creative recommendations. |
| case_189 | PASS | evidence pass, reasoning pass, decision pass | Properly defers the ad with a pending audit and funds the settled eligible alternative. |
| case_190 | PASS | evidence pass, reasoning pass, decision pass | Allocates to the ad with the lowest cost per outcome and fulfills all constraints. |
| case_191 | PASS | evidence pass, reasoning pass, decision pass | Correctly respects zero capacity on one scope, funds the available scope, and explains unallocated budget. |
| case_192 | PASS | evidence pass, reasoning pass, decision pass | All claims are supported, proper A/B tests and creative requirements are cited, and budget and constraints are fully respected. |
| case_193 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately utilizes evidence, adheres to the budget and secondary limit, and properly references peer creatives. |
| case_195 | PASS | evidence pass, reasoning pass, decision pass | Allocations correctly respect spend caps and secondary limits, and explain unallocated budget properly. |
| case_196 | PASS | evidence pass, reasoning pass, decision pass | Accurately analyzes the A/B report and allocates the full budget to the most efficient eligible ad variant. |
| case_197 | FAIL | evidence fail, reasoning fail, decision fail | The plan violates the instruction to book at most one complete block at its signed amount without partial blocks by funding a partial $13 block for ad_75. |
| case_198 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly uses the valid Atlanta scope, fully allocating budget to the best performing ad variant while respecting the secondary substitution rate limit. |
| case_199 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately identifies the top performing ad variant for net value while staying within budget and explaining metric discrepancies. |
| case_200 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly defers the creative edit because the test's secondary metric is pending past the decision deadline, funding the reliable variant instead. |
| case_201 | PASS | evidence pass, reasoning pass, decision pass | The plan appropriately funds available scopes within caps to maximize efficient outcomes while correctly handling unallocated remainder. |
| case_202 | PASS | evidence pass, reasoning pass, decision pass | The plan allocates the full budget to the variant yielding the highest confirmed outcomes while respecting the secondary limit and explaining funnel metric gaps. |
| case_205 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget to eligible ads meeting the secondary limit and includes a well-structured comparison. |
| case_207 | PARTIAL | evidence pass, reasoning pass, decision partial | The plan correctly identifies eligible scopes and limits, but miscalculates the final split under the shared cap constraint. |
| case_208 | PASS | evidence pass, reasoning pass, decision pass | The plan successfully targets the most efficient ad variant within the cap and explains the relevant breakdown. |
| case_209 | PASS | evidence pass, reasoning pass, decision pass | The allocation correctly filters out the ad variant failing the secondary target company share threshold. |
| case_210 | PASS | evidence pass, reasoning pass, decision pass | The plan appropriately allocates the available budget, respects the secondary limits, and justifies the unallocated remainder. |
| case_211 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies and fully funds the most efficient qualified option within the budget and limits. |
| case_212 | PASS | evidence pass, reasoning pass, decision pass | The plan allocates budget across available approved markets respecting caps and secondary limits. |
| case_213 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds the more efficient ad variant within the specified budget and failure rate limit. |
| case_214 | PASS | evidence pass, reasoning pass, decision pass | The plan targets the lowest cost per outcome option that satisfies the delivery failure rate limit. |
| case_215 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately allocates the full budget to the most efficient ad variant meeting the substitution rate limit. |
| case_216 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately identifies the winning variant, respects the budget cap, and proposes a valid follow-up test. |
| case_217 | PASS | evidence pass, reasoning pass, decision pass | Correctly selected the most efficient eligible ad within the budget and satisfied all constraints. |
| case_218 | PASS | evidence pass, reasoning pass, decision pass | Allocated the full budget to the ad meeting the performance objective and secondary limit. |
| case_219 | PASS | evidence pass, reasoning pass, decision pass | Properly evaluated past delivery blocks and allocated the budget to the best performing eligible option. |
| case_221 | PASS | evidence pass, reasoning pass, decision pass | Respected the shared cap constraint while fully allocating the budget across eligible scopes and proposing a sound test. |
| case_222 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly evaluates the A/B report, respects the secondary limit and budget, and explains the creative timing constraints. |
| case_224 | PASS | evidence pass, reasoning pass, decision pass | Accurately splits the budget across eligible markets while respecting caps, secondary limits, and properly handling the pending test. |
| case_225 | PASS | evidence pass, reasoning pass, decision pass | Successfully funds the qualifying ad option with sufficient outcomes and explains the unallocated budget. |
| case_226 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies and funds the only eligible ad variant that meets the dealer no-show rate limit. |
| case_227 | PASS | evidence pass, reasoning pass, decision pass | Properly allocates budget to the valid ad option meeting outcomes and return rate thresholds while leaving the remainder unallocated. |
| case_228 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately utilizes evidence, follows all constraints and budget caps, and provides a well-structured A/B test. |
| case_229 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies valid scopes within budget and accurately references peer creative details. |
| case_231 | PASS | evidence pass, reasoning pass, decision pass | Properly filters out the ad exceeding the failure rate limit and allocates the budget to the qualifying alternative. |
| case_232 | PASS | evidence pass, reasoning pass, decision pass | Adheres to spend caps, correctly explains unallocated funds, and correctly skips testing for zero-count cohorts. |
| case_233 | PASS | evidence pass, reasoning pass, decision pass | Correctly funds rollout caps and properly accounts for the remaining budget limitation regarding the minimum test cost per arm. |
| case_234 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget to the most efficient ad variant while meeting all secondary and budget constraints. |
| case_235 | PASS | evidence pass, reasoning pass, decision pass | The plan addresses the client's questions, correctly handles unallocated budget due to caps, and proposes a follow-up test for ad_54 based on zero outcomes. |
| case_236 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates remaining budget across eligible options and includes a valid creative recommendation based on video segment data. |
| case_237 | FAIL | evidence fail, reasoning fail, decision fail | The rationale contradicts itself by stating only ad_23 is bookable according to production notes, but then allocates the budget to ad_21. |
| case_238 | PASS | evidence pass, reasoning pass, decision pass | The plan allocates the full budget to the most efficient ad option while respecting the uninstall rate limit and outcome threshold. |
| case_240 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies the eligible scope, respects the budget and secondary limit, and accurately utilizes evidence. |
| case_241 | PASS | evidence pass, reasoning pass, decision pass | Properly analyzes the test results, adheres to constraints, and addresses creative alignment. |
| case_242 | PASS | evidence pass, reasoning pass, decision pass | Successfully balances placement requirements with cost efficiency and secondary metrics. |
| case_243 | PASS | evidence pass, reasoning pass, decision pass | Maximizes net value while respecting the return rate limit and budget. |
| case_244 | PASS | evidence pass, reasoning pass, decision pass | Accurately attributes creative improvements and allocates budget to the best performing ad. |
| case_245 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly evaluates the placements and determines that neither offers positive net value, leaving the budget unallocated. |
| case_246 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies ad_207 as the top performer, meets the budget and secondary limit, and proposes a valid A/B test. |
| case_247 | PASS | evidence pass, reasoning pass, decision pass | The plan reserves the correct block based on projected outcomes, respecting the budget limit and secondary constraint. |
| case_249 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly selects ad_193 for its superior cost per outcome, adheres to the budget, and provides a clear creative recommendation. |
| case_250 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds ad_161 and provides accurate reasoning regarding the combined creative edits in the test. |
| case_251 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately utilizes evidence and correctly funds the most efficient ad within the budget and secondary limit. |
| case_253 | PASS | evidence pass, reasoning pass, decision pass | Successfully meets all criteria, funds the lowest cost-per-outcome ad respecting the outcome requirement and cap. |
| case_254 | PASS | evidence pass, reasoning pass, decision pass | Correctly handles unallocated budget due to caps while meeting all constraints and outcome minimums. |
| case_255 | PASS | evidence pass, reasoning pass, decision pass | Accurately identifies the most efficient ad and explains the relevant ad variant breakdown. |
| case_256 | PASS | evidence pass, reasoning pass, decision pass | Properly maximizes budget across scopes while respecting caps, secondary limits, and efficiency. |
| case_257 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds ad_63 up to the $140 cap, adheres to the secondary limit, and addresses the creative test comparison. |
| case_258 | PASS | evidence pass, reasoning pass, decision pass | Allocations maximize available efficient rooms under the budget and correctly leave unallocated funds explained. |
| case_260 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly commits the efficient ad_47 and explains unallocated funds while correctly evaluating the creative test condition. |
| case_261 | PARTIAL | evidence partial, reasoning pass, decision partial | The allocation rationale is slightly confused regarding ad_01 versus ad_05 within scope_804, though the final numerical allocations are correct. |
| case_263 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds ad_61, respects the budget and limits, and appropriately handles the zero-outcome test recommendation. |
| case_264 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the entire budget to the most cost-effective eligible scope while respecting the secondary limit and proposing a well-structured test. |
| case_265 | PASS | evidence pass, reasoning pass, decision pass | Allocations correctly use available room across approved markets following cost per outcome and secondary limits, accounting for unallocated budget. |
| case_266 | PASS | evidence pass, reasoning pass, decision pass | The budget is correctly allocated to meet the objective within the limits and available scope caps. |
| case_267 | PASS | evidence pass, reasoning pass, decision pass | The plan successfully identifies the correct ad to fund under placement review requirements and fully utilizes the budget. |
| case_268 | PASS | evidence pass, reasoning pass, decision pass | The plan thoroughly addresses all prompt requirements including reconciliation, completed comparison summary, and a valid follow-up A/B test. |
| case_270 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies the most efficient variant and respects the budget and secondary limit. |
| case_272 | PASS | evidence pass, reasoning pass, decision pass | Accurately maximizes confirmed outcomes while adhering to the secondary fulfillment rate limit. |
| case_273 | PASS | evidence pass, reasoning pass, decision pass | Properly evaluates the past benchmark and allocates the full budget to the highest net value variant. |
| case_274 | PASS | evidence pass, reasoning pass, decision pass | Correctly addresses the past report benchmark and allocates spend to the most cost-effective eligible scope. |
| case_275 | PASS | evidence pass, reasoning pass, decision pass | Fully addresses creative recommendations, valid spend allocation, and explains unallocated budget. |
| case_276 | PASS | evidence pass, reasoning pass, decision pass | The plan fully respects the budget, meets secondary limits, and correctly executes placement approvals. |
| case_277 | PASS | evidence pass, reasoning pass, decision pass | Allocates budget to the most efficient eligible ad while correctly addressing the past campaign benchmark. |
| case_281 | PASS | evidence pass, reasoning pass, decision pass | Correctly handles unallocated budget, provides valid creative recommendations, and sets up a proper test comparison. |
| case_282 | FAIL | evidence fail, reasoning fail, decision fail | The rationale contradicts itself regarding whether ad_33 is funded and misinterprets the primary net value results. |
| case_283 | PASS | evidence pass, reasoning pass, decision pass | Accurately allocates the budget to the best performing ad and cites specific creative details as requested. |
| case_285 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies the eligible scope, maximizes net value within the budget, and respects the secondary return rate limit. |
| case_287 | PASS | evidence pass, reasoning pass, decision pass | The allocation accurately targets the most efficient eligible campaign within the budget while meeting all secondary constraints. |
| case_288 | PASS | evidence pass, reasoning pass, decision pass | The plan successfully minimizes cost per outcome within budget limits and respects the secondary failure rate constraint. |
| case_289 | PASS | evidence pass, reasoning pass, decision pass | Correctly funds the most efficient qualified delivery variant and explains the relevant scope breakdown. |
| case_290 | PASS | evidence pass, reasoning pass, decision pass | Properly allocates available spend to the single eligible scope and clearly explains the unallocated remaining budget. |
| case_291 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly leaves the budget unallocated because neither placement offers positive net value under the constraints. |
| case_293 | PASS | evidence pass, reasoning pass, decision pass | Successfully maximized confirmed outcomes within budget while adhering to the secondary uninstall rate limit. |
| case_294 | PASS | evidence pass, reasoning pass, decision pass | Accurately identified the best performing ad variant for cost per outcome and supported the claim with the ab-test evidence. |
| case_295 | PASS | evidence pass, reasoning pass, decision pass | Funded the most efficient qualified delivery option meeting all eligibility and secondary criteria. |
| case_296 | PASS | evidence pass, reasoning pass, decision pass | Correctly left the budget unallocated in alignment with the qualifying records. |
| case_297 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately identifies ad_127 as the most efficient qualified delivery within budget and limits. |
| case_298 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly respects the spend cap on ad_34 and explains the remaining unallocated budget. |
| case_299 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget to ad_135 based on lowest cost per outcome while meeting the failure rate limit. |
| case_300 | PASS | evidence pass, reasoning pass, decision pass | The plan successfully addresses the objective, uses valid figures, and includes a well-cited creative recommendation. |
| case_302 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly notes that ad_181's return rate is pending, funding the only fully qualified option while utilizing a valid A/B test comparison. |
| case_303 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies the winning ad variant, respects all budget limits and constraints, and answers the specific placement questions accurately. |
| case_304 | FAIL | evidence pass, reasoning pass, decision fail | The plan attempts to allocate budget beyond the single funded ad and misinterprets the budget caps and required creative guidelines. |
| case_305 | PASS | evidence pass, reasoning pass, decision pass | The plan thoroughly addresses all prompt requirements, including trafficking notes, comparison analysis, and a well-defined follow-up A/B test. |
| case_306 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly evaluates the benchmark report context, selects the optimal ad variant, and respects all constraints. |
| case_307 | FAIL | evidence pass, reasoning partial, decision fail | The plan allocates budget across two ads when the request specifies booking at most one complete block with no partial blocks. |
| case_308 | PASS | evidence pass, reasoning pass, decision pass | Accurately calculates outcomes and respects the secondary failure rate limit and budget. |
| case_309 | PASS | evidence pass, reasoning pass, decision pass | Correctly filters out the ad exceeding the invalid estimate rate cap and allocates the full budget. |
| case_311 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies spend caps and leaves remaining budget unallocated due to lack of eligible capacity. |
| case_312 | PASS | evidence pass, reasoning pass, decision pass | Selects the optimal ad variant by cost per outcome while meeting the secondary cancellation rate limit. |
| case_313 | PASS | evidence pass, reasoning pass, decision pass | Appropriately handles the budget split between eligible markets and correctly addresses the pending creative test. |
| case_314 | PASS | evidence pass, reasoning pass, decision pass | The plan fully allocates the budget to the eligible ad with the best cost per outcome while meeting secondary criteria and correctly addressing the past report. |
| case_315 | PASS | evidence pass, reasoning pass, decision pass | Correctly allocates the budget to the optimal ad variant meeting all criteria and respecting caps. |
| case_316 | PASS | evidence pass, reasoning pass, decision pass | Accurately identifies the most efficient qualified delivery and allocates budget fully and correctly. |
| case_317 | PASS | evidence pass, reasoning pass, decision pass | Accurately credits the creative edit and fully allocates budget to the best performing ad under the secondary limit. |
| case_318 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies the creative edit, cites valid figures, and optimizes budget allocation. |
| case_319 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget to compliant ads, respects the secondary limits, and properly frames the creative comparison. |
| case_320 | PASS | evidence pass, reasoning pass, decision pass | The budget is allocated to the most cost-effective eligible options, and unallocated funds are properly justified. |
| case_322 | PASS | evidence pass, reasoning pass, decision pass | Ad_102 is correctly selected for having the lower cost per outcome while meeting the secondary cancellation rate constraint. |
| case_323 | PASS | evidence pass, reasoning pass, decision pass | Ad_01 is accurately funded based on its superior cost per outcome and adherence to the eligibility rejection rate limit. |
| case_325 | PASS | evidence pass, reasoning pass, decision pass | Ad_46 is correctly chosen for the allocation, and the past benchmark question is appropriately addressed. |
| case_326 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds the eligible ad variants within budget and meets all placement and secondary constraints. |
| case_327 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates budget to the only qualifying ad variant while respecting caps and unallocated funds. |
| case_328 | PASS | evidence pass, reasoning pass, decision pass | The allocation and creative test recommendation fully adhere to the prompt requirements and constraints. |
| case_329 | PASS | evidence pass, reasoning pass, decision pass | The plan answers the client's question and allocates the entire budget to the most cost-effective eligible ad. |
| case_330 | PASS | evidence pass, reasoning pass, decision pass | Allocations maximize efficient outcome generation within caps, and unallocated funds are properly explained. |
| case_331 | PASS | evidence pass, reasoning pass, decision pass | Accurately allocates the budget to the best performing ad variant while respecting all constraints. |
| case_332 | PASS | evidence pass, reasoning pass, decision pass | All figures and constraints match the evidence, and the comparison correctly addresses the prompt. |
| case_333 | PARTIAL | evidence pass, reasoning pass, decision partial | The allocation fails to properly account for the updated shared cap of $135, overspending the limit. |
| case_334 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies the best creative variant and explains unallocated funds properly. |
| case_335 | PASS | evidence pass, reasoning pass, decision pass | Properly funds the available scope with remaining capacity and explains the unallocated budget. |
| case_336 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately identifies the usable benchmark status, respects the budget and eligibility rules, and allocates funds to the most efficient eligible ad variant. |
| case_337 | PASS | evidence pass, reasoning pass, decision pass | Successfully credits a single creative edit using verifiable test data, adheres to budget caps and secondary limits, and justifies the allocation clearly. |
| case_339 | PASS | evidence pass, reasoning pass, decision pass | Correctly explains the discrepancy in order metrics and allocates the full budget to the highest net value ad meeting the secondary limit. |
| case_340 | PASS | evidence pass, reasoning pass, decision pass | Accurately targets the most efficient qualified delivery within the correct scope while respecting the failure rate limit. |
| case_342 | PASS | evidence pass, reasoning pass, decision pass | Properly handles spend caps across scopes and allocates the budget to the most cost-efficient ad option meeting the cancellation rate limit. |
| case_343 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies that neither placement has confirmed net value and leaves the budget unallocated. |
| case_346 | FAIL | evidence fail, reasoning partial, decision fail | The rationale contains contradictions, claiming both that nothing is funded and that ad_92 is funded for $125. |
| case_347 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds the optimal ad variant and provides accurate creative recommendations citing the test. |
| case_348 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds ad_33 to exhaust the budget while respecting the secondary limit and capacity constraints. |
| case_349 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly filters out the ad failing the secondary limit and allocates the budget to the eligible option. |
| case_350 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget to the most efficient eligible ad variant while addressing the benchmark question. |
| case_351 | PASS | evidence pass, reasoning pass, decision pass | Accurately identifies the most efficient ad variant and fully allocates the budget while respecting the secondary rate limit. |
| case_352 | PASS | evidence pass, reasoning pass, decision pass | Properly funds rollout placements and constructs a complete test using the remaining balance within budget and constraints. |
| case_353 | FAIL | evidence pass, reasoning pass, decision fail | The rationale mentions funding ad_108 in scope_867, but the allocations json correctly includes ad_107; however, the text contains a contradiction and confusion about the allocated variants. |
| case_354 | PASS | evidence pass, reasoning pass, decision pass | Appropriately addresses the benchmark question and allocates the entire budget to the lowest cost-per-outcome eligible option. |
| case_355 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies the winning ad variant, respects budget and secondary constraints, and provides proper experimental analysis. |
| case_358 | PASS | evidence pass, reasoning pass, decision pass | Successfully filters out the non-compliant creative based on the quality floor and allocates the full budget to the eligible option. |
| case_359 | PASS | evidence pass, reasoning pass, decision pass | Properly allocates budget to the lowest cost-per-outcome option meeting the return rate threshold and addresses the creative suggestion. |
| case_360 | PASS | evidence pass, reasoning pass, decision pass | Correctly selects the only creative passing the stock-related cancellation rate limit and allocates the entire budget. |
| case_361 | PASS | evidence pass, reasoning pass, decision pass | Accurately chooses the creative with the lowest cost per outcome among those meeting the delivery failure rate limit. |
| case_362 | PASS | evidence pass, reasoning pass, decision pass | Accurately identifies the most efficient ad variant within budget and secondary constraints. |
| case_364 | PASS | evidence pass, reasoning pass, decision pass | Correctly allocates budget to maximize net value while respecting return rate limits. |
| case_365 | PASS | evidence pass, reasoning pass, decision pass | Properly allocates the entire budget to the most cost-effective option meeting secondary criteria. |
| case_366 | PASS | evidence pass, reasoning pass, decision pass | Properly accounts for unallocated budget due to caps and addresses the creative test rule. |
| case_367 | PASS | evidence pass, reasoning pass, decision pass | Correctly handles spend caps and explains the unallocated remainder of the budget. |
| case_370 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the available budget to the qualifying placement while respecting caps and the secondary limit. |
| case_371 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately identifies the most efficient eligible placement, respects the budget, and provides a valid peer creative recommendation. |
| case_372 | PASS | evidence pass, reasoning pass, decision pass | The plan successfully targets the most efficient ad variant within the specified cap and meets all constraints. |
| case_374 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds approved rollout placements and evaluates the remaining balance against test cost requirements. |
| case_375 | FAIL | evidence pass, reasoning pass, decision fail | The decision allocates $145 despite claiming the shared cap is $130 and that the budget cannot be spent, leading to a contradiction in the allocations. |
| case_376 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates budget to the lowest cost eligible ad, acknowledges the multi-element confound in the test, and proposes a valid controlled follow-up. |
| case_377 | PASS | evidence pass, reasoning pass, decision pass | Fully adheres to all budget and performance constraints while citing valid peer creative details. |
| case_378 | PASS | evidence pass, reasoning pass, decision pass | Correctly isolates the single creative edit and allocates the budget to the best performing eligible variant. |
| case_379 | PASS | evidence pass, reasoning pass, decision pass | Properly accounts for production clearance limitations, identifies the winning variant, and proposes a valid follow-up test. |
| case_380 | PASS | evidence pass, reasoning pass, decision pass | Correctly filters out the variant failing the secondary limit and allocates the budget to the only eligible cut. |
| case_382 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the entire budget to the only qualifying variant meeting the routing threshold. |
| case_383 | PASS | evidence pass, reasoning pass, decision pass | Allocations respect the shared cap and successfully fund qualifying variants while proposing an appropriate comparison. |
| case_384 | PASS | evidence pass, reasoning pass, decision pass | The plan fully maximizes the budget on the best-performing variant and provides a relevant creative suggestion. |
| case_385 | PASS | evidence pass, reasoning pass, decision pass | Properly allocates available spend while explaining the unallocated remainder due to zero capacity on the other scope. |
| case_386 | PASS | evidence pass, reasoning pass, decision pass | Completely utilizes the budget respecting caps and secondary limits while addressing the requested testing plan. |
| case_387 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies the most efficient ad, stays within budget, and respects the secondary limit. |
| case_388 | PASS | evidence pass, reasoning pass, decision pass | Accurately analyzes the completed comparison, proposes a valid follow-up test, and allocates the full budget effectively. |
| case_389 | PASS | evidence pass, reasoning pass, decision pass | Correctly filters out the ineligible ad based on the secondary target share audit and allocates the budget to the winning option. |
| case_390 | PASS | evidence pass, reasoning pass, decision pass | Properly handles spend caps and unallocated budget while adhering to minimum confirmed outcome requirements and secondary limits. |
| case_391 | FAIL | evidence pass, reasoning pass, decision fail | The plan funds ad_220 despite noting it fails the placement approval limit requiring a shared meal table, violating decision rules. |
| case_392 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately respects the shared cap reduction to $125 and properly allocates funds within eligibility limits. |
| case_393 | PASS | evidence pass, reasoning pass, decision pass | The creative recommendation correctly cites the winning variant and changes, perfectly matching the objective and budget. |
| case_394 | PASS | evidence pass, reasoning pass, decision pass | The plan soundly allocates budget to the top performer while proposing a valid, compliant follow-up test with all required parameters. |
| case_395 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly filters out ad_85 due to failing the secondary delivery failure limit, fully allocating to the only qualifying ad. |
| case_396 | PASS | evidence pass, reasoning pass, decision pass | Allocations maximize efficient options within caps, and the unallocated budget portion is appropriately handled. |
| case_397 | PASS | evidence pass, reasoning pass, decision pass | The plan thoroughly addresses all instructions, correctly utilizes the budget, and provides accurate evidence and comparisons. |
| case_398 | FAIL | evidence pass, reasoning fail, decision fail | The rationale incorrectly claims to fund ad_136 while the allocation only funds ad_135, and it misquotes the cap for scope_901. |
| case_399 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies that the pending secondary metric prevents adoption before the deadline and maximizes available allocation. |
| case_400 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly respects the budget limits and properly evaluates the eligible scopes. |
| case_401 | PASS | evidence pass, reasoning pass, decision pass | Successfully allocates the shared cap across both valid scopes and provides a well-structured test proposal addressing the creative question. |
| case_402 | PASS | evidence pass, reasoning pass, decision pass | Accurately selected the qualifying ad variants within budget limits and correctly addressed the pending test. |
| case_404 | PASS | evidence pass, reasoning pass, decision pass | Correctly allocated budget based on performance and secondary limits while answering all prompt questions. |
| case_406 | PASS | evidence pass, reasoning pass, decision pass | Properly handled the zero-outcome cohort with the recommended follow-up test and allocated remaining spend correctly. |
| case_407 | PASS | evidence pass, reasoning pass, decision pass | Addressed placement approval, provided delivery promise recommendations, and maximized net value. |
| case_408 | PASS | evidence pass, reasoning pass, decision pass | Correctly excluded the ad failing the secondary limit and allocated the full budget to the compliant variant. |
| case_409 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately utilizes the provided evidence and adheres to all constraints, successfully funding the optimal ad variant. |
| case_411 | PASS | evidence pass, reasoning pass, decision pass | The creative recommendation correctly cites the tested copy edit, and the budget allocation follows the objective and limits. |
| case_412 | PASS | evidence pass, reasoning pass, decision pass | Allocations and comparisons properly use the available figures and correctly select the lowest cost per outcome variant. |
| case_413 | PASS | evidence pass, reasoning pass, decision pass | The analysis correctly rejects the ineligible benchmark and allocates the full budget to the valid scope meeting all criteria. |
| case_414 | PASS | evidence pass, reasoning pass, decision pass | Rollout placements are correctly funded up to caps, and unallocated funds are properly accounted for with a valid test proposal. |
| case_415 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately identifies the winning ad, allocates the full budget correctly, and meets all constraints. |
| case_416 | PASS | evidence pass, reasoning pass, decision pass | The allocation respects the updated shared cap and correctly prioritizes the most efficient variant. |
| case_417 | FAIL | evidence pass, reasoning pass, decision fail | The decision allocates the budget to ad_25 despite ad_24 having a lower cost per outcome while both meet the secondary limit. |
| case_418 | PASS | evidence pass, reasoning pass, decision pass | The plan successfully funds the most cost-effective ad up to the full budget while respecting all limits. |
| case_419 | FAIL | evidence pass, reasoning pass, decision fail | The plan's rationale mentions funding ad_05 in scope_906, but it is omitted from the JSON allocations, leading to an inconsistent and incomplete allocation. |
| case_421 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget to the optimal eligible ad variant while respecting all secondary limits. |
| case_422 | PASS | evidence pass, reasoning pass, decision pass | Accurate use of evidence, sound reasoning regarding the caps, and correct budget allocation. |
| case_423 | PASS | evidence pass, reasoning pass, decision pass | Properly accounts for capacity limits, leaves unallocated funds correctly explained, and follows all objectives. |
| case_424 | PASS | evidence pass, reasoning pass, decision pass | Solid creative recommendation backed by real comparative test details and correct budget usage. |
| case_425 | PASS | evidence pass, reasoning pass, decision pass | Correctly addresses past benchmark applicability and allocates budget to the best performing eligible option. |
| case_426 | PASS | evidence pass, reasoning pass, decision pass | All evidence, reasoning, and budget decisions are correct and fully supported. |
| case_427 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately identifies the winning variant, respects the budget cap, and meets the secondary limit. |
| case_429 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies that no ads met the safety threshold and leaves the budget unallocated. |
| case_430 | PASS | evidence pass, reasoning pass, decision pass | The allocations maximize outcomes while strictly adhering to spend caps and cancellation rate limits. |
| case_431 | PASS | evidence pass, reasoning pass, decision pass | Accurately selects the only ad passing the audience share floor and fully allocates the budget. |
| case_432 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates budget to the only eligible and compliant placement, while explaining unallocated funds. |
| case_433 | PASS | evidence pass, reasoning pass, decision pass | Accurately fulfills budget allocation and provides a fully specified A/B testing recommendation meeting all constraints. |
| case_434 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies the more efficient qualified delivery and fully exhausts the budget while respecting constraints. |
| case_435 | PASS | evidence pass, reasoning pass, decision pass | Comprehensive analysis of past performance, precise creative citation, and sound follow-up test proposal. |
| case_436 | PASS | evidence pass, reasoning pass, decision pass | Properly allocates to the valid placement respecting caps, secondary limits, and transparently handles unallocated funds. |
| case_437 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly evaluates the pending test result settling after the deadline and funds the only qualified ad within budget. |
| case_438 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly rejects the account team's single-edit claim because multiple elements were varied in the test. |
| case_440 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly follows the booking options and allocation rules to maximize outcomes within the budget. |
| case_441 | FAIL | evidence partial, reasoning partial, decision fail | The rationale contradicts the allocation JSON by mentioning caps and versions inconsistently, and leaves budget unallocated without proper explanation of why further valid spending was omitted. |
| case_442 | PASS | evidence pass, reasoning pass, decision pass | The plan successfully selects the valid combination meeting all budget, market caps, and secondary constraints. |
| case_443 | PASS | evidence pass, reasoning pass, decision pass | Accurately follows the budget constraints and objective while respecting the eligibility rejection limit. |
| case_444 | FAIL | evidence pass, reasoning pass, decision fail | The rationale incorrectly describes funding allocations that do not match the allocations_json output. |
| case_446 | PASS | evidence pass, reasoning pass, decision pass | Thorough test design and correct budget utilization within the specified limits. |
| case_447 | PASS | evidence pass, reasoning pass, decision pass | Correctly selected the most efficient qualified delivery option meeting the secondary limit. |
| case_448 | PASS | evidence pass, reasoning pass, decision pass | Accurately identified the best performing ad variant within the valid scope and budget. |
| case_449 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds the optimal eligible ad variant within budget and secondary limits, supported by completed test results. |
| case_450 | PASS | evidence pass, reasoning pass, decision pass | Successfully allocates the budget to the most efficient qualified delivery meeting all constraints. |
| case_451 | PASS | evidence pass, reasoning pass, decision pass | Funded ad respects placement approval requirements, budget, and secondary limits while proposing a sound follow-up test. |
| case_452 | PASS | evidence pass, reasoning pass, decision pass | Properly allocates budget to the eligible ad meeting all criteria while correctly addressing placement requirements and tests. |
| case_453 | PASS | evidence pass, reasoning pass, decision pass | Correctly filters out the non-compliant ad based on the secondary uninstall rate limit and funds the qualified alternative. |
| case_454 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget to the best-performing ad variant while satisfying all secondary limits and creative recommendations. |
| case_455 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately identifies the winning ad variant, respects budget and failure rate caps, and incorporates the required language copy update. |
| case_456 | PASS | evidence pass, reasoning pass, decision pass | The allocation properly follows the primary objective of minimizing cost per outcome while adhering to return rate limits and product support rules. |
| case_457 | PASS | evidence pass, reasoning pass, decision pass | The selected ad meets all criteria and the storefront artwork cropping requirement is correctly cited from the ad-limit source. |
| case_458 | PASS | evidence pass, reasoning pass, decision pass | The plan successfully maximizes net value within the specified budget and delivery failure rate limit. |
| case_459 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately identifies that the test cannot be completed before the deadline and allocates budget correctly. |
| case_460 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies the most efficient allocation for net value within budget and secondary limits. |
| case_461 | PASS | evidence pass, reasoning pass, decision pass | Accurately targets the lowest cost per outcome meeting the uninstall rate threshold. |
| case_462 | PASS | evidence pass, reasoning pass, decision pass | Properly respects spend caps and secondary limits while allocating available budget. |
| case_463 | FAIL | evidence fail, reasoning fail, decision fail | The plan allocates funds to ad_93 in California (scope_940) despite not listing it in the JSON allocations array, creating an inconsistency. |
| case_464 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds the most efficient eligible ad variant within the budget and secondary limit. |
| case_465 | PASS | evidence pass, reasoning pass, decision pass | Accurately allocates budget across approved markets while properly excluding the non-compliant variant and handling unallocated funds. |
| case_466 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies and funds the only compliant ad variant passing the secondary limit. |
| case_467 | PASS | evidence pass, reasoning pass, decision pass | Fully utilizes budget on the eligible variant with the best cost per outcome meeting all secondary criteria. |
| case_468 | PASS | evidence pass, reasoning pass, decision pass | Properly maximizes net contribution within the budget cap while respecting return rate limits. |
| case_469 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies and funds the most cost-effective ad within the budget and secondary limit. |
| case_470 | PASS | evidence pass, reasoning pass, decision pass | Correctly leaves the budget unallocated because both options project negative net value. |
| case_471 | PASS | evidence pass, reasoning pass, decision pass | Accurately compares the A/B test arms and funds the winning ad variant respecting constraints. |
| case_472 | PASS | evidence pass, reasoning pass, decision pass | Maximizes net value across valid scopes within the budget limit while respecting secondary constraints. |
| case_473 | PASS | evidence pass, reasoning pass, decision pass | Appropriately funds the only available eligible placement up to its capacity and leaves the rest unallocated. |
| case_474 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies and fully funds the optimal ad variant under all constraints. |
| case_477 | PASS | evidence pass, reasoning pass, decision pass | Accurately picks the valid block adhering to the budget and maximizing confirmed outcomes. |
| case_479 | PASS | evidence pass, reasoning pass, decision pass | Provides sound comparison details and correctly allocates budget to the best performing ad variant. |
| case_480 | PASS | evidence pass, reasoning pass, decision pass | Correctly selects the best cost-per-outcome ad while respecting all thresholds and limits. |
| case_481 | PASS | evidence pass, reasoning pass, decision pass | Properly allocates the budget to the lowest cost-per-outcome option within the specified limits. |
| case_482 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates budget within caps and follows the account note to recommend a follow-up test. |
| case_483 | PASS | evidence pass, reasoning pass, decision pass | The plan fully allocates the budget to the most efficient eligible ad variant and correctly dismisses the ineligible benchmark. |
| case_484 | PASS | evidence pass, reasoning pass, decision pass | The budget is allocated to the most efficient qualified delivery option while respecting all constraints. |
| case_485 | PASS | evidence pass, reasoning pass, decision pass | The plan appropriately funds the best-performing eligible variant and properly handles the reference report. |
| case_486 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies that multiple changes prevent crediting a single edit while successfully allocating the budget. |
| case_487 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds the only eligible option within its cap and properly accounts for unallocated budget. |
| case_488 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies and fully funds the most efficient eligible option respecting budget and secondary limit. |
| case_490 | PASS | evidence pass, reasoning pass, decision pass | Thoroughly addresses rollout allocations, secondary limits, and evaluates the A/B test feasibility using the balance. |
| case_491 | PASS | evidence pass, reasoning pass, decision pass | Properly allocates the budget to the most efficient ad variant meeting the failure rate threshold. |
| case_492 | PASS | evidence pass, reasoning pass, decision pass | Maximizes net value within the budget cap and correctly explains unallocated funds due to zero cap on the other placement. |
| case_494 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget to ad_09, meeting all criteria and constraints. |
| case_495 | PASS | evidence pass, reasoning pass, decision pass | Allocations correctly use the updated $120 shared cap across ad_131 and ad_132. |
| case_497 | PASS | evidence pass, reasoning pass, decision pass | ad_113 is correctly prioritized for its lower cost per outcome while satisfying the secondary limit. |
| case_498 | PASS | evidence pass, reasoning pass, decision pass | The remaining budget is correctly left unallocated due to spend caps and lack of other qualifying options. |
| case_499 | PASS | evidence pass, reasoning pass, decision pass | The full budget is allocated to ad_41, which offers the lowest cost per outcome and respects the return rate limit. |
| case_500 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget to the eligible variants and proposes a valid comparison matching the question. |
| case_501 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately credits the single creative edit and maximizes performance within the budget. |
| case_502 | PASS | evidence pass, reasoning pass, decision pass | The past campaign report was correctly identified as ineligible and the remaining budget was fully allocated to the best performing variant. |
| case_503 | PASS | evidence pass, reasoning pass, decision pass | The reasoning correctly rejects a single-edit claim because multiple elements changed, and the budget is correctly allocated. |
| case_505 | FAIL | evidence fail, reasoning fail, decision fail | The rationale contradicts the allocation plan regarding how much is spent on ad_118 in scope_975, leading to a decision and reasoning failure. |
| case_507 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies ad_37 in scope_586 as the optimal choice meeting all constraints and budget limits. |
| case_510 | PASS | evidence pass, reasoning pass, decision pass | Ad_132 is correctly selected as the only eligible ad passing the secondary limit while maximizing the budget. |
| case_512 | PASS | evidence pass, reasoning pass, decision pass | The plan maximizes confirmed outcomes within the budget and properly explains unallocated money. |
| case_513 | PASS | evidence pass, reasoning pass, decision pass | Ad_102 meets all criteria and includes the correct creative recommendation based on the provided limit details. |
| case_514 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates available spend up to the cap and properly accounts for the unallocated budget. |
| case_515 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the $150 budget according to caps, meets the objective and secondary limit, and proposes a valid test. |
| case_516 | PASS | evidence pass, reasoning pass, decision pass | Maximized outcomes within budget while adhering to the secondary limit and addressing placement review requirements. |
| case_517 | PASS | evidence pass, reasoning pass, decision pass | Accurately selected the most efficient eligible ad within the budget while respecting the return rate limit. |
| case_518 | FAIL | evidence fail, reasoning fail, decision fail | The rationale contradicts itself by stating nothing is funded while simultaneously describing funding ad_128, leading to a flawed decision and unallocated budget handling. |
| case_519 | PASS | evidence pass, reasoning pass, decision pass | Properly identified the most efficient scope and ad variant, fully utilizing the budget while staying within the secondary rate limit. |
| case_520 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly calculates the allocation across both ads within the budget limit and satisfies all constraints. |
| case_521 | PASS | evidence pass, reasoning pass, decision pass | The plan selects the best ad according to the objective and respects all limits. |
| case_522 | PASS | evidence pass, reasoning pass, decision pass | Properly excludes the unproven ad due to lack of outcomes and correctly allocates the remaining budget up to the cap. |
| case_523 | FAIL | evidence pass, reasoning pass, decision fail | The plan allocates $120 total, ignoring the shared cap of $105 effective on 2026-11-16. |
| case_525 | PASS | evidence pass, reasoning pass, decision pass | Follows all instructions regarding creative recommendations and correctly allocates the available budget. |
| case_526 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates budget based on the lowest cost per outcome while respecting spend caps and secondary limits. |
| case_528 | PASS | evidence pass, reasoning pass, decision pass | Successfully analyzed the A/B test results and funded the winning creative within budget limits. |
| case_529 | PASS | evidence pass, reasoning pass, decision pass | Accurately identified the best performing version and scope, properly utilizing available caps and budget. |
| case_531 | PASS | evidence pass, reasoning pass, decision pass | Correctly funded the optimal ad variant and provided accurate creative recommendations backed by test data. |
| case_532 | FAIL | evidence partial, reasoning fail, decision fail | The plan incorrectly leaves all budget unallocated despite having eligible scopes with valid net values and secondary rates. |
| case_533 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget according to cost-per-outcome and secondary return rate limits, providing a valid proposed test. |
| case_534 | PASS | evidence pass, reasoning pass, decision pass | Correctly identifies the single eligible ad within budget constraints and correctly dismisses the past ineligible report. |
| case_535 | PASS | evidence pass, reasoning pass, decision pass | Fully utilizes the budget on the most efficient eligible ad variant meeting the secondary rejection rate limit. |
| case_536 | PASS | evidence pass, reasoning pass, decision pass | Accurately analyzes the multi-element A/B test limitations and allocates the entire budget to the most cost-effective variant. |
| case_537 | FAIL | evidence partial, reasoning partial, decision fail | The rationale contradicts the allocation table regarding ad_54 and fails to maximize the available budget correctly. |
| case_538 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies ad_23 in scope_999 as the most efficient option meeting all constraints and budget limits. |
| case_539 | PASS | evidence pass, reasoning pass, decision pass | Accurately allocates the budget to ad_143 and provides a sound creative recommendation based on the provided test. |
| case_541 | PASS | evidence pass, reasoning pass, decision pass | Successfully reconstructs the experiment comparison and funds the eligible efficient variant within limits. |
| case_542 | PASS | evidence pass, reasoning pass, decision pass | Correctly filters out ad_107 for failing the secondary live-mode misrouting rate limit and funds ad_108. |
| case_543 | PASS | evidence pass, reasoning pass, decision pass | Funded ad_85 in Hyderabad with the lowest cost per outcome while respecting the first order delivery failure rate limit. |
| case_544 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the $150 budget to ad_117 in scope_1006 which has the most efficient cost per outcome and meets the return rate limit. |
| case_545 | PASS | evidence pass, reasoning pass, decision pass | The plan respects the spend cap of $65 for ad_98 in scope_608, correctly leaves the remaining budget unallocated, and satisfies all secondary and outcome requirements. |
| case_546 | PARTIAL | evidence partial, reasoning partial, decision partial | The rationale contains conflicting allocation claims regarding ad_28 while successfully allocating the budget to ad_29 across scopes. |
| case_547 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies scope_1011 as the only available scope with spend capacity and allocates the full $150 budget to the most efficient net value ad. |
| case_548 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly assigns the $145 budget to ad_113 in scope_609 due to its lower cost per outcome while meeting the verification failure rate limit. |
| case_550 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds the ad with max confirmed outcomes within budget while meeting the secondary constraint. |
| case_551 | PASS | evidence pass, reasoning pass, decision pass | Correctly selected the eligible ad meeting the secondary failure rate constraint and optimizing cost per outcome. |
| case_552 | FAIL | evidence pass, reasoning pass, decision fail | The rationale claims to fund ad_64 in scope_1013, but the allocations do not include it, leading to unallocated budget without full explanation. |
| case_553 | PASS | evidence pass, reasoning pass, decision pass | Accurately selected the ad with the lowest cost per outcome that met the secondary failure rate threshold. |
| case_554 | PASS | evidence pass, reasoning pass, decision pass | The allocation correctly funds the most cost-effective ad respecting the verification failure limit. |
| case_555 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds ad_64 up to its cap while respecting the budget and secondary limit. |
| case_556 | PASS | evidence pass, reasoning pass, decision pass | Allocations correctly prioritize the most efficient options while fully utilizing eligible spend capacity. |
| case_557 | PASS | evidence pass, reasoning pass, decision pass | Funded the only available and qualifying ad variant within budget and secondary limits. |
| case_559 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly adheres to the minimum confirmed outcomes rule and spends up to the cap for the qualifying ad. |
| case_561 | PASS | evidence pass, reasoning pass, decision pass | Correctly avoids the pending variant and allocates budget to the eligible variant meeting all constraints. |
| case_562 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies ad_54 as the optimal choice based on cost per outcome and respects all constraints. |
| case_565 | PASS | evidence pass, reasoning pass, decision pass | Accurately reconstructs the test arms and allocates the full budget to the performing ad variant within limits. |
| case_567 | PASS | evidence pass, reasoning pass, decision pass | Appropriately allocates the budget to ad_37 based on the lowest cost per outcome and valid secondary metric. |
| case_568 | PASS | evidence pass, reasoning pass, decision pass | Correctly maximizes confirmed outcomes within budget while ensuring secondary fulfillment rate requirements are met. |
| case_569 | PASS | evidence pass, reasoning pass, decision pass | Correctly leaves budget unallocated due to unavailable net value data for the candidates. |
| case_570 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the full budget to the ad variant meeting the placement requirements and secondary limit. |
| case_571 | PASS | evidence pass, reasoning pass, decision pass | Appropriately funds the only qualifying ad and correctly handles the unallocated budget and client recommendations. |
| case_572 | PASS | evidence pass, reasoning pass, decision pass | Accurately identifies the eligible ad meeting the copy and secondary limit requirements within budget. |
| case_573 | PASS | evidence pass, reasoning pass, decision pass | Correctly evaluates the past benchmark and fully allocates the budget to the best performing valid ad. |
| case_574 | PARTIAL | evidence pass, reasoning partial, decision partial | The rationale contradicts its own allocation by stating spend is $0 while actually allocating the full $150 budget. |
| case_575 | PASS | evidence pass, reasoning pass, decision pass | All claims are fully supported by evidence, the budget and caps are correctly respected, and allocations maximize outcomes within limits. |
| case_576 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately uses available capacity, respects the secondary failure rate limit, and correctly accounts for unallocated funds. |
| case_577 | PASS | evidence pass, reasoning pass, decision pass | Correctly filters out the non-compliant ad based on the secondary limit and fully allocates the budget to the winning creative. |
| case_578 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly handles the zero-outcome creative by proposing a follow-up test as instructed and fully adheres to all caps and limits. |
| case_579 | PASS | evidence pass, reasoning pass, decision pass | The plan cites specific details, correctly reports completed and proposed tests with fixed factors, and respects all constraints. |
| case_580 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies ad_82 as meeting the substitution rate limit and fully allocates the budget accordingly. |
| case_581 | PASS | evidence pass, reasoning pass, decision pass | The plan appropriately funds ad_67 and includes precise creative recommendations adhering to the prompt requirements. |
| case_582 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly selects ad_72 based on cost per outcome and secondary rate limits. |
| case_584 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates available budget to qualifying ads and scopes while explaining unallocated funds. |
| case_585 | PASS | evidence pass, reasoning pass, decision pass | The plan properly accounts for limits and allocates available budget to the most efficient eligible ad variant. |
| case_586 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately calculates the projected outcomes and selects the correct ad block while respecting constraints. |
| case_587 | PASS | evidence pass, reasoning pass, decision pass | Correctly selects ad_58 in scope_1351 with the lowest cost per outcome while meeting all criteria. |
| case_588 | PASS | evidence pass, reasoning pass, decision pass | Thoroughly answers the prompt, matching the SKU requirement and outlining the completed test and follow-up properly. |
| case_589 | PASS | evidence pass, reasoning pass, decision pass | Correctly allocates the budget to ad_50, maximizing net value within limits. |
| case_590 | PASS | evidence pass, reasoning pass, decision pass | Directly addresses the objective by selecting the ad variant with the lowest cost per outcome. |
| case_591 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates budget to maximize net value while respecting caps and return rate limits. |
| case_592 | PASS | evidence pass, reasoning pass, decision pass | Correctly funds approved placements meeting secondary limits and proposes a valid A/B test with the remaining balance. |
| case_593 | PASS | evidence pass, reasoning pass, decision pass | Funded the most efficient qualified delivery variant within the budget and failure rate limit. |
| case_595 | PASS | evidence pass, reasoning pass, decision pass | Properly funds the ad variant meeting placement approval and secondary limit criteria. |
| case_596 | PASS | evidence pass, reasoning pass, decision pass | Successfully identifies the best-performing variant based on cost per outcome and return rate limits. |
| case_597 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget to the only qualifying option meeting all constraints. |
| case_598 | PASS | evidence pass, reasoning pass, decision pass | Allocates rollout budget and correctly designs the test slot using the remaining balance. |
| case_599 | PASS | evidence pass, reasoning pass, decision pass | Properly funds the only ad meeting placement approval criteria and secondary limits. |
| case_600 | PASS | evidence pass, reasoning pass, decision pass | Follows the objective across eligible scopes and correctly notes that unapproved tests should not affect spend. |
| case_601 | PASS | evidence pass, reasoning pass, decision pass | Selects the optimal ad variant by cost per outcome while respecting secondary limits and incorporating requested references. |
| case_602 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget to the most efficient ad variant within the cap and secondary limit. |
| case_603 | PASS | evidence pass, reasoning pass, decision pass | Allocates the full budget to the most efficient eligible ad variant meeting all constraints. |
| case_604 | PASS | evidence pass, reasoning pass, decision pass | Correctly answers the question and allocates to the lowest cost per outcome within the budget. |
| case_605 | PARTIAL | evidence pass, reasoning partial, decision pass | Rationale contradicts itself slightly on allocations, but final allocations correctly use available room. |
| case_606 | PASS | evidence pass, reasoning pass, decision pass | Directly addresses the benchmark question and maximizes net value under the secondary limit. |
| case_607 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies ad_37 in scope_1367 as the most cost-effective option within budget while meeting the secondary limit. |
| case_608 | PASS | evidence pass, reasoning pass, decision pass | Accurately selects ad_29 in scope_1056 based on cost per outcome and eligibility. |
| case_609 | PASS | evidence pass, reasoning pass, decision pass | Properly allocates available budget to the only qualifying ad with sufficient outcomes and explains the unallocated remainder. |
| case_610 | PASS | evidence pass, reasoning pass, decision pass | Correctly funds ad_123 for maximum net value while satisfying placement requirements and secondary return rate limits. |
| case_611 | PASS | evidence pass, reasoning pass, decision pass | Selects the most efficient eligible ad variant within the specified scope and budget constraints. |
| case_612 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget to the best performing variant, respects all constraints, and provides a thorough analysis. |
| case_613 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately identifies that the account team's credit cannot be isolated due to multiple changes and selects the optimal eligible variant. |
| case_614 | FAIL | evidence pass, reasoning pass, decision fail | The plan selects ad_23 which explicitly fails the live production sign-off requirement for visible physical signage. |
| case_617 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly maximizes the allocation within the budget cap and secondary return rate limits for the best variant. |
| case_618 | PASS | evidence pass, reasoning pass, decision pass | The plan appropriately splits the budget across valid scopes respecting caps and secondary metrics while addressing the creative question. |
| case_619 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately allocates the budget to the only qualifying ad option that meets all criteria. |
| case_620 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the full budget across eligible scopes while respecting caps and secondary limits. |
| case_621 | PASS | evidence pass, reasoning pass, decision pass | The plan successfully commits the requested budget to the most efficient eligible ad variant. |
| case_622 | PASS | evidence pass, reasoning pass, decision pass | The allocation precisely fulfills the objective by selecting the lowest cost option within the budget and limits. |
| case_624 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly identifies the most efficient delivery and allocates the full budget accordingly. |
| case_625 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget and addresses all creative and secondary limit requirements. |
| case_626 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly recognizes that net value was unavailable and leaves the budget unallocated. |
| case_627 | PASS | evidence pass, reasoning pass, decision pass | The plan successfully funds the best performing ad variant, compares past test arms, and proposes a valid follow-up test. |
| case_628 | PASS | evidence pass, reasoning pass, decision pass | The plan properly splits the budget across approved markets while respecting spend caps and substitution rate limits. |
| case_629 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the available spend to the eligible scope while explaining the unallocated remainder. |
| case_631 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly allocates the budget to the optimal ad variants and explains why the unapproved creative cannot affect today's spend. |
| case_632 | PASS | evidence pass, reasoning pass, decision pass | Accurately identifies the single isolated creative edit and applies the correct budget allocation. |
| case_634 | PASS | evidence pass, reasoning pass, decision pass | Properly funds the eligible ad variant while adhering to the budget and secondary limit constraints. |
| case_635 | PASS | evidence pass, reasoning pass, decision pass | Correctly commits the remaining budget to the best-performing eligible option meeting all constraints. |
| case_638 | PASS | evidence pass, reasoning pass, decision pass | Accurately isolates the test variable, respects the production rule via crop recommendation, and follows the budget. |
| case_639 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly funds the more efficient ad while respecting constraints and properly isolating the ad copy change. |
| case_640 | PASS | evidence pass, reasoning pass, decision pass | The plan accurately credits translation for performance improvements and satisfies all budget and secondary metrics. |
| case_641 | PARTIAL | evidence pass, reasoning partial, decision pass | The comparison attributes the change to both translation and CTA change, failing to isolate a single element. |
| case_642 | PASS | evidence pass, reasoning pass, decision pass | The plan correctly handles pending metrics for the Spanish variant and funds the safe alternative within budget. |
| case_643 | PASS | evidence pass, reasoning pass, decision pass | The worst-case misrouting rate correctly rules out the pending variant, adhering strictly to secondary limit rules. |
