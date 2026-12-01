# TSO500 reported variants: Atlas filter check

Builds a GRCh38 VCF of the variants reported from the TSO500 (Large and Medium DNA) service. It then runs the VCF through Atlas annotation (`eggd_vep`) and filtering (`eggd_generate_variant_workbook`) on DNAnexus to show which reported variants each filter setup would lose.

The repository holds only code, configuration and curated corrections. All data stays on DNAnexus. The source CancerData workbook contains specimen identifiers and must not be committed.

## Layout

| Path | What it is |
|---|---|
| `bin/` | One script per part of the process, run in order (below) |
| `scripts/` | The Python steps the `bin/` scripts call |
| `config/config.sh` | Every DNAnexus project, file and app reference, and the annotation setups |
| `config/workbook_template.json` | `eggd_generate_variant_workbook` inputs, from the Atlas validation job `job-JFzY2qj4Y478ZG3QxJ3F9VZx` without its VCF and filter |
| `data/variant_fixes.tsv` | Curated corrections to reported HGVS descriptions (see below) |
| `filters/` | The `bcftools filter` expressions passed to the workbook app |
| `docs/runs/` | Records of past runs: commands, stdout and DNAnexus file IDs |
| `work/` | Created when you run; holds all data and outputs. Ignored by git. |

## Requirements

- Python 3.10 with the packages in `requirements.txt`
- bcftools, bgzip and tabix (htslib); tested with 1.21
- jq
- dx-toolkit (tested with v0.413.0), logged in with access to the projects in `config/config.sh`
- Internet access to `rest.variantvalidator.org`, for stages 1c and 1d

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
dx login --token "$DNANEXUS_API_TOKEN" --noprojects
```

## Running

Run each part from the repository root. Outputs go to `work/` locally and to `$PROJECT:/runs/<RUN_ID>/` on DNAnexus. `RUN_ID` defaults to today's date; set `RUN_ID=...` to choose one.

### 1. Fetch the inputs

```bash
bin/01_fetch_inputs.sh
```

Downloads `CancerData_20261120_Final.xlsx`, `PAN_GLH_2_GU.xlsx` and the panel of normals into `work/`.

### 2. Build the VCF

```bash
bin/02_build_vcf.sh            # all stages, ~35 min
bin/02_build_vcf.sh 1d         # after editing data/variant_fixes.tsv: skips the VariantValidator first pass
```

| Stage | Script | Does | Main output |
|---|---|---|---|
| 1a | `add_transcripts.py` | Adds a transcript to each variant by matching gene + c. to `PAN_GLH_2_GU.xlsx` | `CancerData_20261120_Final_with_transcripts.xlsx` |
| 1b | `fix_fgfr4_vaf.py` | Corrects the FGFR4 c.1648G>T average VAF (the source mixed a fraction with a percentage) | same workbook, edited |
| 1c | `variants_to_vcf.py` | Converts each transcript:c. to GRCh38 with VariantValidator | `CancerData_variants.vcf`, `CancerData_variants_failed.tsv` |
| 1d | `fix_failed_variants.py` | Applies `data/variant_fixes.tsv` and resubmits those descriptions | `CancerData_variants_final.vcf`, `CancerData_variant_corrections.xlsx` |
| 1e | (in step 1) | Panel of normals download | `reference/1000g_pon.hg38.noChr.vcf.gz` |
| 1f | `add_format_and_pon.py` | Adds FORMAT/AF (fixed at 0.06) and FILTER=panel_of_normals | `TSO500_reported_variants_GRCh38_20261123.vcf.gz` |
| 1g | (bcftools) | Record count, FILTER counts, checksum of the records | `logs/7_check.log` |

Each stage's stdout is saved in `work/logs/`.

### 3. Annotate with eggd_vep

```bash
bin/03_annotate.sh original     # v1.1.0 5bp panel BED, original Atlas config
bin/03_annotate.sh cgp500       # +/-500bp MANE BED, config with the CGP_5BP annotation
```

Each run uploads the VCF and runs `eggd_vep`. It then adds FORMAT/GT=0/1, because the workbook app fails when AF is the only FORMAT field, and uploads the result. The IDs go into `work/<setup>/ids.env`. To annotate the same VCF twice without uploading it again, pass `VCF_ID=file-xxx`.

### 4. Generate the workbooks

```bash
bin/04_workbooks.sh original    # filters/original.txt
bin/04_workbooks.sh cgp500      # filters/filter1.txt and filters/filter2.txt
```

Each run waits for the jobs, downloads the workbooks to `work/<setup>/` and prints the included and excluded counts.

| Filter | Used with | Differs from the original by |
|---|---|---|
| `original.txt` | original | (reference: gnomAD > 0.1%, panel_of_normals FILTER excludes) |
| `filter1.txt` | cgp500 | no panel_of_normals rule; excludes variants outside CDS ±5bp (`CSQ_CGP_5BP!~"CGP_5BP"`) |
| `filter2.txt` | cgp500 | as filter 1, with gnomAD > 1% |

## Expected results

From the 30 Nov 2026 run (`docs/runs/20261130/`):

| Check | Expected |
|---|---|
| Stage 1g records | 7,999 (8 panel_of_normals, 7,991 PASS) |
| Stage 1g body md5 | `e853240db1bfa9e9dd7d7dbf21fec282` |
| original workbook | 7,940 rows: 7,906 included, 34 excluded |
| cgp500 filter 1 | 8,435 rows: 8,347 included, 88 excluded |
| cgp500 filter 2 | 8,435 rows: 8,357 included, 78 excluded |

Stages 1c and 1d query the live VariantValidator service. If its transcript data or software changes, the VCF can change too. In that case the md5 won't match, and the differences should be checked before the new VCF is used.

## Correcting a variant

Every change to a reported description is a row in `data/variant_fixes.tsv`:

| Column | Meaning |
|---|---|
| `source` | the description as reported (transcript:c., or `GENE CDOT (blank) PDOT` when there was no c.) |
| `submit` | what to send to VariantValidator instead; blank means leave the variant out |
| `category`, `reason` | why; copied into the corrections workbook |
| `pdot`, `vaf`, `class` | optional replacements for the reported values |
| `replaces_first_pass` | `yes` removes the variant's stage 1c record, for a description that mapped but to the wrong change |
| `review` | the human review decision |

After editing it, run `bin/02_build_vcf.sh 1d`, then steps 3 and 4.
