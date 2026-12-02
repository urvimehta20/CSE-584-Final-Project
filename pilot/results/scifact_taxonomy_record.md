# SciFact taxonomy: generation record (pre-registration addendum v2 §8)

Created 2026-11-29, **before any SciFact filtering result** (Phase 3 had not been run on any dataset).
Commit this file together with `scifact_taxonomy.json`, `scifact_taxonomy_sample.txt` and
`scifact_taxonomy_llm_input.txt`, before running Phase 3.

## Steps (as pre-registered)

1. **Sample.** `src/sample_scifact_abstracts.py` drew 200 abstracts uniformly at random from the 5,183-document
   SciFact corpus with seed 42 → `results/scifact_taxonomy_sample.txt`. The script printed sha256 prefix
   `5ba3db413866ec8f`, computed on the text with LF line endings (the file written on Windows has CRLF line
   endings; converting them back to LF reproduces the hash). Queries and relevance labels were not used.
2. **LLM.** Claude Opus 5.5 (`claude-opus-5-5`), in a chat session, proposed the taxonomy from the sample. The
   model was given each abstract's title plus its first 400 characters (`results/scifact_taxonomy_llm_input.txt`,
   80,588 characters): the full sample (~108,000 tokens) was too long to read alongside the rest of the session.
   The 400-character prefix contains each abstract's title and opening sentences, which state its topic.
3. **Output.** `results/scifact_taxonomy.json` (sha256 prefix `2447976cf11e3225`): 3 fields and 14 subfields,
   each with a name and a one-sentence description, in the same structure as the ESG taxonomy in
   `src/taxonomy.py` (root, pillars, leaves; only descriptions are embedded).
4. **Next (Phase 3, unchanged rule):** node descriptions are embedded like the ESG nodes; each document is
   assigned with the existing rule (cosine ≥ τ plus forced top-1 leaf; parents inherit children), with τ from
   `choose_taus` on corpus statistics only.

## Prompt given to the model

> You are given 200 abstracts (title plus the first 400 characters) sampled uniformly at random from the SciFact
> corpus. Propose a two-level topic taxonomy that will be used to filter retrieval over this corpus.
> Requirements:
> 1. Exactly 3 top-level fields and 12–15 subfields in total; every subfield belongs to one field.
> 2. Together the subfields must cover the whole sample: every abstract fits at least one subfield.
> 3. Subfields should be distinct, but may overlap where research genuinely does.
> 4. For every node give a short name and a one-sentence description written as a keyword-rich topical summary,
>    in the style of the existing ESG taxonomy, because descriptions are embedded and compared with document
>    embeddings. Also give a one-sentence description of the root.
> 5. Use only the abstracts. Do not use any knowledge of SciFact's claims (queries) or relevance labels.
>
> Return the taxonomy as JSON with fields `root`, `pillars` and `leaves`.

## Raw output (as proposed)

| Field | Subfield id | Name |
|---|---|---|
| MCB Molecular and cellular biology | mcb_gene_regulation | Chromatin, epigenetics and gene regulation |
| | mcb_genome_cell_cycle | Genome maintenance and cell division |
| | mcb_signaling_structure | Cell signaling, structure and metabolism |
| | mcb_development_stem_aging | Development, stem cells and aging |
| | mcb_genomics_evolution_organismal | Genomics, evolution, plant and organismal biology |
| DIS Disease biology | dis_adaptive_immunity | Adaptive immunity and autoimmunity |
| | dis_innate_inflammation | Innate immunity and inflammation |
| | dis_infection_vaccines | Infectious agents and vaccines |
| | dis_cancer | Cancer biology |
| | dis_organ_pathophysiology | Neurological, cardiometabolic and organ pathophysiology |
| CLN Clinical and population health | cln_trials_treatment | Clinical trials and treatment |
| | cln_diagnosis_prognosis | Diagnosis, prognosis and clinical assessment |
| | cln_epidemiology_prevention | Epidemiology and prevention |
| | cln_health_services_society | Health services, policy and society |

Full names and descriptions: `scifact_taxonomy.json` (the JSON is the authoritative output).

**Model's coverage note.** The sample is dominated by molecular and cell biology (chromatin and epigenetics,
telomeres and DNA repair, cell cycle, signaling), immunology and infection, cancer, and clinical and public-health
studies. A small tail (plant genomes, a tropical sea-bird population study, meat and feed science, an insect trap,
red-blood-cell modelling, post-disaster planning) is covered by the broad *Genomics, evolution, plant and
organismal biology* and *Health services, policy and society* subfields; post-disaster planning fits only loosely.

## Limitations to state in the report

- **Truncated input.** The model saw title + first 400 characters, not full abstracts (see step 2). The input file
  is committed, so the step can be repeated exactly.
- **Possible training exposure.** SciFact is a public dataset and may appear in the model's training data. The
  model was not shown SciFact's claims or relevance labels in this session. The taxonomy is a generic
  biomedical one, which limits how much such exposure could tailor it to the test claims.
- **Single run.** One proposal, no iteration: nothing was revised after seeing any result.
