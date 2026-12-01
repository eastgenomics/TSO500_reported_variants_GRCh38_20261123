# TSO500_reported_variants_GRCh38_20261123

Builds `TSO500_reported_variants_GRCh38_20261123.vcf.gz`: a GRCh38 VCF of the variants reported from the TSO500 (Large and Medium DNA) service, made from the CancerData spreadsheet.

The repository holds only code and the curated corrections. The input spreadsheets stay on DNAnexus, because the CancerData workbook contains specimen identifiers, and the script downloads them.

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

| Stage | What it does |
|---|---|
| 1a | Downloads the spreadsheets and adds a transcript to each variant from `PAN_GLH_2_GU.xlsx` |
| 1b | Corrects the FGFR4 c.1648G>T average VAF (the source mixed a fraction with a percentage) |
| 1c | Converts each transcript:c. to GRCh38 with VariantValidator (~30 min) |
| 1d | Applies the corrections in `data/variant_fixes.tsv` to the descriptions that failed or were wrong |
| 1e | Adds FORMAT/AF (fixed at 0.06) and FILTER=panel_of_normals, and writes the final VCF |

To start from a later stage, give it as an argument. For example, after editing `data/variant_fixes.tsv`, run `./build_vcf.sh 1d` to skip the VariantValidator first pass.

## Expected output

`work/TSO500_reported_variants_GRCh38_20261123.vcf.gz` (+ `.tbi`):

- 7,999 records, of which 8 are panel_of_normals and 7,991 are PASS
- records md5 `e853240db1bfa9e9dd7d7dbf21fec282` (printed at the end)

A clean run on 1 Dec 2026 reproduced the 30 Nov 2026 file byte-for-byte. Stages 1c and 1d query the live VariantValidator service, so if that service changes, the md5 can change too. If it does, check the differences before using the new file.

## Correcting a variant

Each change to a reported description is one row in `data/variant_fixes.tsv`:

| Column | Meaning |
|---|---|
| `source` | the description as reported (transcript:c., or `GENE CDOT (blank) PDOT` when there was no c.) |
| `submit` | what to send to VariantValidator instead; blank means leave the variant out |
| `category`, `reason` | why; copied into `work/CancerData_variant_corrections.xlsx` |
| `pdot`, `vaf`, `class` | optional replacements for the reported values |
| `replaces_first_pass` | `yes` removes the variant's stage 1c record, for a description that mapped to the wrong change |
| `review` | the human review decision |

Then run `./build_vcf.sh 1d`.
