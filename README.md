# Benchmark Failure Analysis

A report was saved, but the run was marked as failed. Which log would you open next?

The verifier in *Benchmarks as Software* already looks for missing evidence and can run the reference solution. This project asks whether choosing one additional source from visible context yields more supported diagnoses of individual failed runs than a fixed triage rule. [Paper, §4 and Appendix A.1](https://arxiv.org/html/2611.08417v1#S4)

## Walkthrough

Open [docs/index.html](docs/index.html) in a browser. Choose **Grader trace** in Case 1 to see why the correct value `24.0` failed a text comparison. Then choose the same source in Case 3. Reset the attempt to try **Runner log**, or open **Postmortem** to see all three sources.

The walkthrough uses three hand-written synthetic cases. The one-source budget lets us compare what each source can establish about a single run.
