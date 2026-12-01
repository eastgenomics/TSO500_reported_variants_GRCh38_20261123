# TSO500_reported_variants_GRCh38_20261123

Builds `TSO500_reported_variants_GRCh38_20261123.vcf.gz`: a GRCh38 VCF of the variants reported from the TSO500 (Large and Medium DNA) service, made from the CancerData spreadsheet.

The repository holds only code and the curated corrections. The input spreadsheets stay on DNAnexus, because the CancerData workbook contains specimen identifiers, and the script downloads them.

## Inputs

| Input | Used in | DNAnexus |
|---|---|---|
| `CancerData_20261120_Final.xlsx` | 1a–1d | `004_261123_TSO500_reported_variants_GRCh38:/process_files/0_inputs/` |
| `PAN_GLH_2_GU.xlsx` | 1a | `004_261123_TSO500_reported_variants_GRCh38:/process_files/0_inputs/` |
| Panel of normals, `1000g_pon.hg38.noChr.vcf.gz` (+ `.tbi`) | 1e | `001_Reference:/dynamic_files/panel_of_normals/` |
| `data/variant_fixes.tsv` | 1d | this repository |

The panel of normals is the 1000 Genomes panel of normals from the GATK resource bundle (`1000g_pon.hg38.vcf.gz`), with the `chr` prefix removed from chromosome names to match the VCF. It lists 2,609,566 sites called as variants in normal samples, which mark likely artefacts or germline polymorphisms. Stage 1e uses it only to set FILTER, so a filter rule on `panel_of_normals` can be tested against the reported variants.

The DNAnexus file IDs are in `build_vcf.sh`.

## Requirements

- Python 3.10 with `requirements.txt` installed
- bcftools 1.21 (with htslib)
- dx-toolkit, logged in with access to `004_261123_TSO500_reported_variants_GRCh38` and `001_Reference`
- Internet access to `rest.variantvalidator.org`

```bash
pip install -r requirements.txt
dx login --token "$DNANEXUS_API_TOKEN" --noprojects
```

## Run

```bash
./build_vcf.sh
```

It takes about 35 minutes. Everything is written to `work/`, which git ignores, and each stage's output is saved in `work/logs/`.

| Stage | Script | What it does |
|---|---|---|
| 1a | `scripts/add_transcripts.py` | Downloads the spreadsheets and adds a transcript to each variant from `PAN_GLH_2_GU.xlsx` |
| 1b | `scripts/fix_fgfr4_vaf.py` | Corrects the FGFR4 c.1648G>T average VAF (the source mixed a fraction with a percentage) |
| 1c | `scripts/variants_to_vcf.py` | Converts each transcript:c. to GRCh38 with VariantValidator (~30 min) |
| 1d | `scripts/fix_failed_variants.py` | Applies the corrections in `data/variant_fixes.tsv` to the descriptions that failed or were wrong |
| 1e | `scripts/add_format_and_pon.py` | Adds FORMAT/AF (fixed at 0.06, so a VAF < 5% rule never removes a reported variant). Sets FILTER to `panel_of_normals` for variants at a position in the panel of normals (8 of 7,999), and `PASS` for the rest. Writes the final VCF |

Stage 1e matches on position (CHROM and POS, any allele), not the exact REF/ALT. Mutect2 applies its panel of normals at site level ([GATK: CreateSomaticPanelOfNormals](https://gatk.broadinstitute.org/hc/en-us/articles/360037227652-CreateSomaticPanelOfNormals-BETA): it "uses the PoN to filter variants at the site-level"), and Sentieon TNhaplotyper2 doesn't document anything different. Position matching can only flag more variants than allele matching, so it's the stricter choice for this check. Of the 8 flagged, 2 have the same allele as the panel of normals and 6 have a different allele at the same position; `work/TSO500_reported_variants_GRCh38_20261123_pon_hits.tsv` lists them.

To start from a later stage, give it as an argument. For example, after editing `data/variant_fixes.tsv`, run `./build_vcf.sh 1d` to skip the VariantValidator first pass.

## Expected output

`work/TSO500_reported_variants_GRCh38_20261123.vcf.gz` (+ `.tbi`):

- 7,999 records, of which 8 are panel_of_normals and 7,991 are PASS
- records md5 `e853240db1bfa9e9dd7d7dbf21fec282` (printed at the end)

Stages 1c and 1d query the live VariantValidator service, so if that service changes, the md5 can change too. If it does, check the differences before using the new file.

## The corrections: `data/variant_fixes.tsv`

The reported descriptions don't all map to the genome as written. Some have typos, are truncated or compound, or use positions before the transcript start. `data/variant_fixes.tsv` records what was submitted instead, and why.

It's kept in this repository rather than on DNAnexus because it's part of the method. It changes the output just as the code does, so its changes need the same version history and review. It contains no patient data.

How it was made:

1. Stage 1c (VariantValidator) couldn't map 48 of the reported descriptions; they're listed in `work/CancerData_variants_failed.tsv`.
2. Each of those was checked by hand and given a corrected description, a category (for example typo, truncated compound recovered from the report, upstream position resubmitted as genomic) and a reason. Where the fix needed information from the original report, or was a judgement, the decision is recorded in `review` (reviewed 23 Nov 2026).
3. On 30 Nov 2026, each record in the VCF was compared with VEP's annotation on the same transcript. That found three descriptions that had mapped, but to the wrong change: PTEN c.478_493del, BRAF c.1798_1799del and KRAS c.38_39dup. They were added with `replaces_first_pass=yes` and are marked for confirmation in `review`.

In total, the file has 66 rows covering 60 reported descriptions. Stage 1d checks that every stage 1c failure has a row, and stops if any are missing.

Each row is one description to submit:

| Column | Meaning |
|---|---|
| `source` | the description as reported (transcript:c., or `GENE CDOT (blank) PDOT` when there was no c.) |
| `submit` | what to send to VariantValidator instead; blank means leave the variant out |
| `category`, `reason` | why; copied into `work/CancerData_variant_corrections.xlsx` |
| `pdot`, `vaf`, `class` | optional replacements for the reported values |
| `replaces_first_pass` | `yes` removes the variant's stage 1c record, for a description that mapped to the wrong change |
| `review` | the human review decision |

To add or change a correction, edit the file and run `./build_vcf.sh 1d`.
