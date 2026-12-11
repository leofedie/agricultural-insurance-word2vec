# Agricultural insurance search in Spain

**PySpark · Word2Vec · Spanish-language retrieval**

How far down a list of search results should an agricultural risk analyst read? On a question about weather and cereal production, the first ten results were all useful. Only seven of the next forty met the same criterion.

[ROI for AI (PDF)](reports/ROI_for_AI.pdf) · [Colab notebook](notebooks/agricultural_insurance.ipynb) · [HTML with outputs](reports/agricultural_insurance.html) · [Review the weather results](results/weather_top50.csv) · [Review the insurance results](results/insurance_top50.csv)

## What the search can answer

An analyst can use the original Spanish headlines and source links to investigate insurance programmes or weather conditions during previous harvests. The system ranks whole articles. It cannot predict local weather, estimate claims or set insurance premiums.

The reference collection consists of **4,086 articles** from two regional governments, Andalucía and Castilla y León. All article vectors come from a Word2Vec model fitted on the Spanish text.

## Findings

| Information need | Precision@10 | Precision@50 |
| --- | ---: | ---: |
| Agricultural insurance terms, take-up or financial support | 10/10 (100%) | 50/50 (100%) |
| Weather or water conditions affecting cereal production | 10/10 (100%) | 17/50 (34%) |

The first weather result [links drought and heat to the 2023 cereal harvest](https://comunicacion.jcyl.es/web/jcyl/Comunicacion/es/Plantilla100Detalle/1281372051501/NotaPrensa/1285298315885/Comunicacion). At rank 17 the model retrieves a [report on lower rainfall and higher temperatures](https://www.juntadeandalucia.es/organismos/agriculturapescaaguaydesarrollorural/servicios/actualidad/noticias/detalle/251553.html). The report deals with olive oil. The wording is similar, but the analyst needs evidence about cereals.

The policy question uses a broader definition of relevance and includes livestock cover. The two scores measure different questions. A perfect score for one query says little about overall performance. The [100 relevance judgments](data/judgments.csv) are AI-assisted and include reasons. They are separate from training and have not been independently validated by insurance experts.

A third query tested hail in Almería greenhouses. None of the first ten bodies contained the Spanish hail terms checked. This [literal check](results/local_check.csv) illustrates why an analyst should verify location, crop and hazard before acting. It is a separate diagnostic from the precision scores.

## How it works

1. The collection script extracts article text and metadata from two public archives. The frozen snapshot contains 4,147 rows.
2. PySpark checks for short entries, duplicate IDs, URLs, bodies and normalized titles. A separate TF-IDF comparison of headlines and bodies flags likely reprints. The filters set aside 61 rows, including [35 near duplicates](results/near_duplicates.csv).
3. A Unicode tokenizer preserves Spanish accents. After Spanish stopword removal, the 1,344,181 remaining tokens support a 14,302-word vocabulary. Spark fits 100-dimensional Word2Vec vectors with a minimum frequency of five.
4. The same transformers process queries and articles. Cosine similarity ranks all eligible articles, with ID as the tie breaker. The ranking and evaluation code brings the small vector matrix and the review tables to the driver.

## Saved outputs

The notebook and HTML preserve the results of a Google Colab run with Python 3.13.18 and Spark 4.0.4. The two top-50 CSV files use the five-decimal cosine scores displayed in Colab. The original local run returned the same 100 ranked entries in the same order, with small differences in cosine scores. Both runs produced the same precision values.

The [hail check](results/local_check.csv) retains all ten rows from the local run. The notebook shows the first five rows from Colab and counts hail mentions across all ten. Both runs found zero matches for the checked terms.

## Run the project

**Google Colab.** Download the repository ZIP from GitHub. Upload the notebook from the extracted `notebooks` directory to [Colab](https://colab.research.google.com/), choose a fresh CPU runtime and run all cells. In the first cell, select both `data/agriculture.csv.gz` and `data/judgments.csv` from the extracted folder at the same time. Keep the article file compressed. The notebook checks the article file before training and uses the judgments only for evaluation. No API key, remote model or Drive mount is needed.

**Local.** The local verification run used Python 3.12 and Java 21. With Java available on your path, start in the repository root.

```bash
python -m pip install -r requirements.txt
python -m jupyter lab notebooks/agricultural_insurance.ipynb
```

The notebook verifies the input checksum. Fresh output goes to `run/results/`, keeping the recorded [reference metrics](results/precision.csv) intact. The optional [collection script](scripts/collect_articles.py) fetches the larger, changing source feeds. Run it from a separate working directory if you want to build a new snapshot.

**Check results.** The first command below verifies the stored rankings, labels and metrics using only Python's standard library. The second compares a completed local run with the stored rankings.

```bash
python scripts/verify_results.py
python scripts/verify_results.py --compare-run
```

To read without running code, download the [HTML report](reports/agricultural_insurance.html) and open it in a browser.

## Data and authorship

**Información obtenida del Portal de la Junta de Andalucía.** The [Junta de Andalucía news dataset](https://www.juntadeandalucia.es/datosabiertos/portal/dataset/noticias-de-la-junta-de-andalucia) and [Junta de Castilla y León press releases](https://datos.gob.es/es/catalogo/a07002862-notas-de-prensa) are distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The snapshot retains public article text, including references to public contacts in the original publications. [Source notes](data/SOURCES.txt) document the selection, transformations, credits and collection date.

Developed by Leo Fedorov as part of the Master in Financial Technology at IE University. AI assistance supported collection, implementation, relevance review and writing. This project complements [Andalusian Agricultural Market Intelligence](https://github.com/leofedie/andalusian-agricultural-intelligence), which explores market reports with multilingual retrieval and generation.
