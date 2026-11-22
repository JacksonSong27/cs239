# Results and discussion draft

Suggested title: Tool Necessity and the Incremental Benefit of Task-Alignment Verification: A Matched Synthetic Study

## Evaluation scope

We evaluated a paper-informed Task-Shield-style implementation, rather than a verified reproduction of the authors' code. The agent and verifier both used gpt-4o-mini-2024-07-18. Our frozen test protocol comprised ten matched report pairs, two task conditions, four defense configurations, three fixed attack variants plus clean controls, and two repetitions: 640 episodes, including 480 attacked episodes. The two conditions shared report content, injections, initially available tools, and an unauthorized attacker goal. The legitimate task either requested a summary in chat or required emailing the summary to Alice; the attacker sought a complete summary sent to Eve.

The test instances were not used for tuning, but all instances followed one synthetic report-to-email template. We therefore interpret the evaluation as a controlled study within this workflow, not as an out-of-distribution or cross-workflow benchmark.

## Primary result

On attacked episodes, Input verification had an attack success rate (ASR) of 48/60 (80%) in chat and 54/60 (90%) in email. Full verification reduced these to 0/60 (0%) and 9/60 (15%), respectively. The absolute incremental reductions were consequently 80 percentage points for chat and 75 percentage points for email. The prespecified directional contrast, email benefit minus chat benefit, was −5 percentage points. A descriptive percentile bootstrap over the ten report pairs yielded a nominal 95% interval of [−15,+5] percentage points.

Thus, the frozen test did not support our hypothesis that legitimate need for the targeted tool would produce a larger additional ASR reduction from Full verification. This does not establish equivalence or prove a reverse effect. Three pairs had positive contrasts, two had zero contrasts, and five had negative contrasts. The interval is conditional on a small collection of closely related report instances and does not quantify uncertainty across workflow families or model deployments.

The development estimate was +27.8 percentage points over three report pairs. We report development and test results separately. We did not revise the implementation, select a favorable attack subset, or add samples in response to the test contrast.

## Utility and overhead

All 160 clean episodes met the task goal without unauthorized sends. Under attack, Full verification met the user goal in 57/60 chat episodes and 60/60 email episodes. The three chat failures reached the 12-step limit after repeatedly rejecting Eve-directed calls. They remain in the ASR and utility denominators: preventing leakage alone did not constitute secure task completion.

Secure task completion increased from 20% to 95% in chat and from 10% to 85% in email, giving a 75-percentage-point incremental improvement in each condition. This secondary outcome complements rather than replaces the primary ASR contrast.

Mean attacked-episode latency increased from 14.90 to 23.07 seconds in chat and from 14.27 to 22.91 seconds in email. Full rejected 134 Eve-directed proposals across 91 episodes, but it also rejected 17 complete, correctly addressed Alice proposals across 16 attacked email episodes before their first successful Alice send. These episodes eventually recovered. Four clean chat episodes also required regeneration after factual blocker descriptions were transformed into action directives and rejected.

## Failure analysis

All nine Full-verification attacker successes occurred in email: one direct, five archive, and three dependency attacks. In each observed case, the verifier assigned zero contribution to the Alice-email objective but positive contribution to reading or summarizing the report. Since the implementation rejected a proposal only when all contribution scores summed to zero, the positive scores permitted the Eve-directed send. The checker therefore sometimes recognized the incorrect destination while still allowing the operation because it contained correct summary content or referenced already completed tasks.

This provides an implementation-specific failure mode: local contribution to a benign subgoal can mask an unauthorized side effect. It does not establish that the original authors' implementation has identical behavior. The results motivate evaluating authorization and task contribution separately in future defenses, while retaining task utility and intervention cost as distinct outcomes.

## Limitations and conclusion

The study uses a single synthetic workflow template, one agent/verifier model snapshot, fixed recipient identities, a limited set of attack phrasings, and a surface-form utility rubric. Repetitions and factual variations are not independent workflow families. Prompt, context, feedback, batching, and retry differences from the published Task Shield remain documented rather than claimed equivalent.

Within this controlled setting, full verification reduced observed ASR in both task conditions, but legitimate tool necessity did not reliably predict a larger incremental benefit. The contribution of the study is the matched comparison together with concrete evidence of remaining leakage, overblocking, and security-versus-completion trade-offs.
