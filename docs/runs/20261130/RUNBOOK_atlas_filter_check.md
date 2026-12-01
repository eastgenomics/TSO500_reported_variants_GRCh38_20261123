# Runbook: generating the Atlas filter outputs for the TSO500 reported variants

This runbook covers only the commands that produce the outputs:

1. the VCF;
2. the eggd_vep annotation;
3. the workbooks.

Run everything from the project folder (`tso500_reported/`).

## 0. Setup

```bash
dx login --token "$DNANEXUS_API_TOKEN" --noprojects
dx whoami     # must be the agent account

P=project-JG23Xp84p87J5fZ6pXPKy8k7          # 004_261123_TSO500_reported_variants_GRCh38
VEP_APP=app-GYzKjV84Xzp1GxVYpv2x411b        # eggd_vep 1.3.0
WB_APP=app-J8kvz9Q40ZP1v2Q7KV7fy1qG         # eggd_generate_variant_workbook 2.12.0

# Original Atlas setup
OLD_CONFIG=project-J9yxvY04kjB0BZ4qbKf81j44:file-JFzPZ4Q4kjB3gbPXQb6pxkPX   # atlas_vep_config_v1.3.0 (test3_popaf)
OLD_BED=project-Fkb6Gkj433GVVvj73J7x8KbV:file-JFF0FB0431P3z0x5Y129vYk0      # exon_5bp_atlas_panel_v1.1.0.bed
# New setup
NEW_CONFIG=project-JG3GG884YjyzxQFFf00YB8by:file-JG60Fb04Yjyy26qGZ0KfJbq7   # atlas_vep_config_v1.3.0_cgp_5bp_test.json
NEW_BED=project-JG3GG884YjyzxQFFf00YB8by:file-JG5K99Q4G7bzz2P7v2BFy8qZ      # ..._twist_cgp_mane.exons_500bp_v1.0.1.bed
```


### Scripts on DNAnexus

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38:/process_files/scripts/`, copied there 1 Dec):

| File | File ID |
|---|---|
| `run_pipeline.sh` | file-JG79xPQ4p877yGKGv9j4fjyK |
| `add_transcripts.py` | file-JG79xPj4p87GG3GBfgbjjPBJ |
| `fix_fgfr4_vaf.py` | file-JG79xQ04p87GG3GBfgbjjPBP |
| `variants_to_vcf.py` | file-JG79xQ84p8773kfZP6BBKfkZ |
| `fix_failed_variants.py` | file-JG79xQQ4p87GG3GBfgbjjPBq |
| `add_format_and_pon.py` | file-JG79xQj4p877yGKGv9j4fjyf |
| `add_gt.py` | file-JG79xV04p87Jjj42x3Pp51g4 |
| `make_workbook_json.py` | file-JG79xV84p87Jjj42x3Pp51g6 |

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38:/process_files/scripts/filters/`, copied there 1 Dec):

| File | File ID |
|---|---|
| `original.txt` | file-JG79xVj4p875Xyx7j9Kx87fJ |
| `filter1.txt` | file-JG79xX04p87526Kzx73pV3pF |
| `filter2.txt` | file-JG79xX84p8735yX6qQPYJfpQ |

The runbooks are in `/process_files/runbooks/`.

## 1. Build the VCF

The inputs are the two source spreadsheets in the project folder: `CancerData_20261120_Final.xlsx` and `PAN_GLH_2_GU.xlsx`. Each stage writes its output to `logs/`. `run_pipeline.sh` runs all of 1a–1g in order, but they're listed separately here.

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38:/process_files/0_inputs/`, copied there 1 Dec):

| File | File ID |
|---|---|
| `CancerData_20261120_Final.xlsx` | file-JG79xXj4p870VZvZ0ByY1ZVB |
| `PAN_GLH_2_GU.xlsx` | file-JG79xYQ4p878fy9yGXk0QKGP |
| `variant_fixes.tsv` | file-JG79xZ04p87KkK98QyqJ9883 |

### 1a. Add transcripts

Adds a Transcript column to the CancerData sheet by matching each variant's gene and c. description to `PAN_GLH_2_GU.xlsx`. Rows with no match get "NOT FOUND".

```bash
python3 -W ignore add_transcripts.py | tee logs/1_add_transcripts.log
```

Stdout (30 Nov run):

```
8143 rows matched; 1 not found: [(8146, 'PTEN', '(blank)', 'E43_G44dup')]
```

Output: `CancerData_20261120_Final_with_transcripts.xlsx`.

### 1b. Correct the FGFR4 VAF

Fixes the average VAF of FGFR4 c.1648G>T in the stage 1a workbook. The source value mixed a fraction with a percentage.

```bash
python3 -W ignore fix_fgfr4_vaf.py | tee logs/2_fix_fgfr4_vaf.log
```

Stdout (30 Nov run):

```
FGFR4 c.1648G>T Average VAF: 9.35 -> 0.4895 (row 1585)
```

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38:/process_files/1a_1b_add_transcripts_fgfr4/`, copied there 1 Dec):

| File | File ID |
|---|---|
| `CancerData_20261120_Final_with_transcripts.xlsx` | file-JG79xZ84p879bZZk71gf96bx |

This is the workbook after both 1a and 1b.

### 1c. Convert to a GRCh38 VCF with VariantValidator (~30 min)

```bash
python3 -u -W ignore variants_to_vcf.py --build GRCh38 > logs/3_variants_to_vcf.log 2>&1
tail -1 logs/3_variants_to_vcf.log
```

Stdout (30 Nov run):

```
Wrote 7973 VCF records to CancerData_variants.vcf; 48 failures in CancerData_variants_failed.tsv
```

The progress lines go to `logs/3_variants_to_vcf.log`; `tail -1` shows the last one.

Outputs: `CancerData_variants.vcf` and `CancerData_variants_failed.tsv`. The failed file lists descriptions VariantValidator couldn't map.

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38:/process_files/1c_variants_to_vcf/`, copied there 1 Dec):

| File | File ID |
|---|---|
| `CancerData_variants.vcf` | file-JG79xZj4p87FZKYvyV6Y5qPF |
| `CancerData_variants_failed.tsv` | file-JG79xb84p877ZvfYk7pkbKV3 |
| `3_variants_to_vcf.log` | file-JG79xbQ4p87786KyybXfXB7K |

### 1d. Correct and resubmit the failures (~5 min)

Applies the corrections in `variant_fixes.tsv`. A row with `replaces_first_pass=yes` replaces the stage 1c record.

```bash
python3 -u -W ignore fix_failed_variants.py > logs/4_fix_failed_variants.log 2>&1
tail -5 logs/4_fix_failed_variants.log
```

Stdout (30 Nov run):

```
Result
MAPPED      64
EXCLUDED     1
PARTIAL      1
Protein check: {'yes': 44, '': 17, 'CHECK': 5}
```

The full log also lists each resubmitted description and the stage 1c records it replaced.

Outputs: `CancerData_variants_final.vcf` (with `CORRECTED_HGVS` in INFO) and `CancerData_variant_corrections.xlsx`.

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38:/process_files/1d_fix_failed/`, copied there 1 Dec):

| File | File ID |
|---|---|
| `CancerData_variants_final.vcf` | file-JG79xf04p87B7YqJFxF92v86 |
| `CancerData_variant_corrections.xlsx` | file-JG79xf84p87B9qP0bGgkQ1pP |
| `4_fix_failed_variants.log` | file-JG79xfQ4p8703BgP0gFGv48K |

If you only edit `variant_fixes.tsv`, rerun 1d, 1f and 1g. You don't need to redo 1c.

### 1e. Download the panel of normals

```bash
dx download project-Fkb6Gkj433GVVvj73J7x8KbV:file-JF8PPJ04kB7B3y422qkjZKjP \
            project-Fkb6Gkj433GVVvj73J7x8KbV:file-JF8PPJ04kB7JxpQBFJ6yV9YF -o reference/ -f
```

Stdout: nothing.

Output: `reference/1000g_pon.hg38.noChr.vcf.gz` (+ `.tbi`).

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38`): not uploaded again. The panel of normals is already in 001_Reference as `project-Fkb6Gkj433GVVvj73J7x8KbV:file-JF8PPJ04kB7B3y422qkjZKjP` (+ `.tbi` file-JF8PPJ04kB7JxpQBFJ6yV9YF).

### 1f. Add FORMAT/AF and the panel_of_normals FILTER

```bash
python3 -W ignore add_format_and_pon.py CancerData_variants_final.vcf \
    reference/1000g_pon.hg38.noChr.vcf.gz TSO500_reported_variants_GRCh38_20261123.vcf.gz \
    | tee logs/6_add_format_and_pon.log
```

Stdout (30 Nov run):

```
7999 records; match mode = site; FILTER=panel_of_normals on 8 (2 same allele, 6 same position / different allele)
```

Output: `TSO500_reported_variants_GRCh38_20261123.vcf.gz` (+ `.tbi`).

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38:/process_files/1f_add_format_pon/`, copied there 1 Dec):

| File | File ID |
|---|---|
| `TSO500_reported_variants_GRCh38_20261123.vcf.gz` | file-JG79xg04p87G9xg36ZJFQFJK |
| `TSO500_reported_variants_GRCh38_20261123.vcf.gz.tbi` | file-JG79xg84p87G9xg36ZJFQFJX |
| `6_add_format_and_pon.log` | file-JG79xgQ4p87G9xg36ZJFQFJZ |

This VCF is identical (same md5) to the copy the eggd_vep jobs used: `/vcf_20261130_fixes/` file-JG6bB0j4p875QX65Xg91Y2B4 (+ `.tbi` file-JG6bB184p87F4Y4pXQpyVxx0). The two VCFs of the same name in the project root are the older 23 Nov versions, before the PTEN, BRAF and KRAS fixes.

### 1g. Check the VCF

```bash
{
  bcftools view -H TSO500_reported_variants_GRCh38_20261123.vcf.gz | wc -l
  bcftools query -f '%FILTER\n' TSO500_reported_variants_GRCh38_20261123.vcf.gz | sort | uniq -c
} | tee logs/7_check.log
```

Stdout (30 Nov run):

```
7999
      8 panel_of_normals
   7991 PASS
```

On 30 Nov this gave 7,999 records, 8 of them with FILTER=panel_of_normals.

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38:/process_files/1g_check/`, copied there 1 Dec):

| File | File ID |
|---|---|
| `7_check.log` | file-JG79xj04p872kJZbggYQx7f0 |

## 2. Upload the VCF

```bash
dx upload TSO500_reported_variants_GRCh38_20261123.vcf.gz TSO500_reported_variants_GRCh38_20261123.vcf.gz.tbi \
    --destination $P:/vcf_20261130_fixes/ --parents --brief
VCF=$P:file-JG6bB0j4p875QX65Xg91Y2B4      # ID printed for the .vcf.gz
```

Stdout (30 Nov run):

```
file-JG6bB0j4p875QX65Xg91Y2B4
file-JG6bB184p87F4Y4pXQpyVxx0
```

The first ID is the `.vcf.gz` and the second is the `.tbi`.

## 3. Annotate with eggd_vep

```bash
# Original setup (v1.1.0 BED)
dx run $VEP_APP -ivcf=$VCF -iconfig_file=$OLD_CONFIG -ipanel_bed=$OLD_BED -inormalise=false -ibuffer_size=500 \
    --destination $P:/eggd_vep_panel_bed_v1.1.0_vcf_fixes/ --name eggd_vep_panel_bed_no_norm_v1.1.0_vcf_fixes -y --brief

# New setup (±500bp MANE BED, CGP_5BP annotation)
dx run $VEP_APP -ivcf=$VCF -iconfig_file=$NEW_CONFIG -ipanel_bed=$NEW_BED -inormalise=false -ibuffer_size=500 \
    --destination $P:/eggd_vep_cgp_5bp_500bp_v1.0.1_vcf_fixes/ --name eggd_vep_panel_bed_no_norm_500bp_v1.0.1_cgp_5bp_vcf_fixes -y --brief
```

Stdout (30 Nov run):

```
job-JG6bqX04p87K26qGZ0KfQ65z
job-JG6bB304p8732vvzkjPvKGQG
```

One job ID per command: the original setup first, then the new setup. The original-setup job on 30 Nov was a clone of job-JG24qx04p87JjGQFQbJJbVvJ with the new VCF.

When each job finishes, download its output:

```bash
JOB=job-xxxx; NAME=panel_bed_fixed        # or cgp500_fixed for the new setup
dx wait $JOB
dx download $P:$(dx describe $JOB --json | jq -r '.output.annotated_vcf["$dnanexus_link"]') \
    -o vep_output/${NAME}_annotated.vcf.gz -f
```

Stdout (30 Nov run):

```
Waiting for job-JG6bB304p8732vvzkjPvKGQG to finish running...
Done
```

`dx download` prints nothing.

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38`): these are job outputs, not uploads.

| Setup | eggd_vep job | Input VCF | `annotated_vcf` output |
|---|---|---|---|
| Original (v1.1.0 BED) | job-JG6bqX04p87K26qGZ0KfQ65z | file-JG6bB0j4p875QX65Xg91Y2B4 | file-JG6f8p8438Zx25Z2b0GppZVb |
| New (±500bp MANE BED) | job-JG6bB304p8732vvzkjPvKGQG | file-JG6bB0j4p875QX65Xg91Y2B4 | file-JG6bgP04ZQ41fgp6g0vpbXgz |

## 4. Add FORMAT/GT and upload

The workbook app crashes when the only FORMAT field is the numeric AF. Adding `GT=0/1` to every record avoids that, and nothing else changes.

```bash
python3 add_gt.py vep_output/${NAME}_annotated.vcf.gz vep_output/${NAME}_annotated_GT.vcf
bgzip -f vep_output/${NAME}_annotated_GT.vcf && tabix -f vep_output/${NAME}_annotated_GT.vcf.gz
GT_ID=$(dx upload vep_output/${NAME}_annotated_GT.vcf.gz --destination $P:/vep_annotation/ --brief)
```

Stdout: nothing. The uploaded file ID goes into `$GT_ID`: on 30 Nov it was file-JG6bgY84p8707Yx6B2PybZqv (new setup) and file-JG6f8y84p874p9k73X44p02B (original setup).

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38`): the `dx upload` above put the GT VCFs in `/vep_annotation/`. The workbook jobs used these copies: file-JG6bgY84p8707Yx6B2PybZqv (`cgp500_fixed_annotated_GT.vcf.gz`) and file-JG6f8y84p874p9k73X44p02B (`panel_bed_fixed_annotated_GT.vcf.gz`).

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38:/process_files/4_add_gt/`, copied there 1 Dec):

| File | File ID |
|---|---|
| `cgp500_fixed_annotated_GT.vcf.gz` | file-JG79xj84p87JY8vKpK3Q9FX3 |
| `cgp500_fixed_annotated_GT.vcf.gz.tbi` | file-JG79xk84p871JbQK2JJQBy20 |
| `panel_bed_fixed_annotated_GT.vcf.gz` | file-JG79xkQ4p877ZvfYk7pkbKVk |
| `panel_bed_fixed_annotated_GT.vcf.gz.tbi` | file-JG79xkj4p87FF23jkBvxyJ2q |

These copies, uploaded with their `.tbi` files, are identical (same md5) to the `/vep_annotation/` files.

## 5. Run the workbook

The inputs are copied from the Atlas validation job (job-JFzY2qj4Y478ZG3QxJ3F9VZx) with these changes:
- the MSI/TMB file and sheet are removed;
- DP is removed;
- the VCF is the upload from step 4;
- the filter is one of the files below.

| Filter file | Use with |
|---|---|
| `filters/original.txt` | original setup |
| `filters/filter1.txt` (gnomAD > 0.001) | new setup |
| `filters/filter2.txt` (gnomAD > 0.01) | new setup |

```bash
dx describe job-JFzY2qj4Y478ZG3QxJ3F9VZx --json | jq '.originalInput' > vep_output/workbook_inputs.json

F=filter1                 # original for the original setup; filter1 and filter2 for the new setup
python3 make_workbook_json.py vep_output/workbook_inputs.json $P $GT_ID vep_output/wb_${NAME}_${F}.json filters/$F.txt
dx run $WB_APP -f vep_output/wb_${NAME}_${F}.json \
    --destination $P:/workbook/${NAME}_${F}/ --name eggd_generate_variant_workbook_${NAME}_${F} -y --brief
```

Stdout (30 Nov run):

```
job-JG6bgYj4p879bvkjJ3JqQ4gx
```

The job ID for the new setup with `filter1`. The 30 Nov IDs for the other runs are in the table at the end.

When it finishes, download the workbook:

```bash
dx wait job-xxxx
dx download $P:$(dx describe job-xxxx --json | jq -r '.output.xlsx_report["$dnanexus_link"]') -o vep_output/${NAME}_${F}.xlsx
```

Stdout (30 Nov run):

```
Waiting for job-JG6bgYj4p879bvkjJ3JqQ4gx to finish running...
Done
```

The job log (`dx watch <job>`) ends with the counts:

```
Total lines before splitting: 7993
Total lines after splitting: 8435
	Total variants in input vcf: 8435
	Total variants included: 8347
	Total variants excluded: 88
```

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38:/process_files/5_workbook_inputs/`, copied there 1 Dec):

| File | File ID |
|---|---|
| `wb_cgp500_fixed_filter1.json` | file-JG79xp04p87F4Y4pXQpyb7PB |
| `wb_cgp500_fixed_filter2.json` | file-JG79xpQ4p87PYXx64xq7658K |
| `wb_panel_bed_fixed.json` | file-JG79xpj4p87PYXx64xq7658Q |

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38`): the workbooks are job outputs, not uploads.

| Run | Workbook job | Input VCF | `xlsx_report` output |
|---|---|---|---|
| Original, `original.txt` | job-JG6f8yj4p878j1GFFFQfFJPx | file-JG6f8y84p874p9k73X44p02B | file-JG6fBf84V51JXZFKYFyzp5yX |
| New, `filter1.txt` | job-JG6bgYj4p879bvkjJ3JqQ4gx | file-JG6bgY84p8707Yx6B2PybZqv | file-JG6bjjQ4bQXYXbkVQZF87Q4b |
| New, `filter2.txt` | job-JG6bgZ04p87Jjj42x3Pp26BQ | file-JG6bgY84p8707Yx6B2PybZqv | file-JG6bkvQ465jJGpk2pPG0pk8v |

## 30 Nov runs

| Setup | eggd_vep | Workbook | Rows / included / excluded |
|---|---|---|---|
| Original, `original.txt` | job-JG6bqX04p87K26qGZ0KfQ65z | job-JG6f8yj4p878j1GFFFQfFJPx | 7,940 / 7,906 / 34 |
| New, `filter1.txt` | job-JG6bB304p8732vvzkjPvKGQG | job-JG6bgYj4p879bvkjJ3JqQ4gx | 8,435 / 8,347 / 88 |
| New, `filter2.txt` | job-JG6bB304p8732vvzkjPvKGQG | job-JG6bgZ04p87Jjj42x3Pp26BQ | 8,435 / 8,357 / 78 |
