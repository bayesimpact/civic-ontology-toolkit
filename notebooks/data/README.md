# Published figures

Bayes Impact, [Civic Ontology, working paper v0.4](https://www.bayesimpact.org/documents/civic-ontology-preprint.en.pdf), December 2026. Data under CC BY 4.0. See the [methods white paper](https://www.bayesimpact.org/documents/civic-ontology-white-paper.en.pdf) for how the comparisons were run.

* Figure 3b gives the four block counts in labels.csv. Spelling variations can inflate the number of distinct labels.
* Figure 6 gives the eleven differences, confidence intervals and sample labels in experiments-2026-12.csv. The intervals are exploratory and unadjusted for multiple comparisons. Agreement with model judges cannot establish factual accuracy.
* The README uses the 28 December table after figure 2. Figures 4 and 5 are available in the paper. No underlying model runs are included.

Run notebooks 10 and 11 to plot the published numbers. Run `uv run docs/images/figures.py` for the bilingual comparison charts.

## Cost and quality

The four Pareto panels are exports of figures 4 and 5 on page 3 of the published v0.4 [French](https://www.bayesimpact.org/documents/civic-ontology-preprint.fr.pdf) and [English](https://www.bayesimpact.org/documents/civic-ontology-preprint.en.pdf) PDFs. Save both under their original names in one folder and run `python3 docs/images/pareto.py /path/to/folder` from the repository root with Poppler installed. Notebook 9 uses fictional data and does not generate these panels.

The 500-page recall comparison is row one of [experiments-2026-12.csv](experiments-2026-12.csv). The inventory comes from the table on page 2. For the later operational count, see the [dated project update](https://www.bayesimpact.org/research/civic-ontology/#reach).

Run `python3 docs/images/yield_chart.py` from the repository root to reproduce the bilingual figure 3b chart from [labels.csv](labels.csv). Each column of four dots represents approximately 1,000 labels. The printed counts are exact.
