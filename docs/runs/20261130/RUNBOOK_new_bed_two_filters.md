# Runbook: new panel BED with filters 1 and 2

This covers building the VCF, one VEP run on the ±500bp MANE BED with the CGP_5BP config, and then two workbook runs, one per filter. Run everything from the project folder (`tso500_reported/`).

## 1. Setup

```bash
dx login --token "$DNANEXUS_API_TOKEN" --noprojects

P=project-JG23Xp84p87J5fZ6pXPKy8k7                                       # 004_261123_TSO500_reported_variants_GRCh38
CONFIG=project-JG3GG884YjyzxQFFf00YB8by:file-JG60Fb04Yjyy26qGZ0KfJbq7    # atlas_vep_config_v1.3.0_cgp_5bp_test.json
BED=project-JG3GG884YjyzxQFFf00YB8by:file-JG5K99Q4G7bzz2P7v2BFy8qZ       # ..._twist_cgp_mane.exons_500bp_v1.0.1.bed
mkdir -p logs reference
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

## 2. Build the VCF

The inputs are the two source spreadsheets in the project folder: `CancerData_20261120_Final.xlsx` and `PAN_GLH_2_GU.xlsx`. Each stage writes its output to `logs/`. `run_pipeline.sh` runs all of 2a–2g in order, but they're listed separately here.

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38:/process_files/0_inputs/`, copied there 1 Dec):

| File | File ID |
|---|---|
| `CancerData_20261120_Final.xlsx` | file-JG79xXj4p870VZvZ0ByY1ZVB |
| `PAN_GLH_2_GU.xlsx` | file-JG79xYQ4p878fy9yGXk0QKGP |
| `variant_fixes.tsv` | file-JG79xZ04p87KkK98QyqJ9883 |

### 2a. Add transcripts

Adds a Transcript column to the CancerData sheet by matching each variant's gene and c. description to `PAN_GLH_2_GU.xlsx`. Rows with no match get "NOT FOUND".

```bash
python3 -W ignore add_transcripts.py | tee logs/1_add_transcripts.log
```

Stdout (30 Nov run):

```
8143 rows matched; 1 not found: [(8146, 'PTEN', '(blank)', 'E43_G44dup')]
```

Output: `CancerData_20261120_Final_with_transcripts.xlsx`.

### 2b. Correct the FGFR4 VAF

Fixes the average VAF of FGFR4 c.1648G>T in the stage 2a workbook. The source value mixed a fraction with a percentage.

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

### 2c. Convert to a GRCh38 VCF with VariantValidator (~30 min)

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

### 2d. Correct and resubmit the failures (~5 min)

Applies the corrections in `variant_fixes.tsv`. A row with `replaces_first_pass=yes` replaces the stage 2c record.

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

The full log also lists each resubmitted description and the stage 2c records it replaced.

Outputs: `CancerData_variants_final.vcf` (with `CORRECTED_HGVS` in INFO) and `CancerData_variant_corrections.xlsx`.

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38:/process_files/1d_fix_failed/`, copied there 1 Dec):

| File | File ID |
|---|---|
| `CancerData_variants_final.vcf` | file-JG79xf04p87B7YqJFxF92v86 |
| `CancerData_variant_corrections.xlsx` | file-JG79xf84p87B9qP0bGgkQ1pP |
| `4_fix_failed_variants.log` | file-JG79xfQ4p8703BgP0gFGv48K |

If you only edit `variant_fixes.tsv`, rerun 2d, 2f and 2g. You don't need to redo 2c.

### 2e. Download the panel of normals

```bash
dx download project-Fkb6Gkj433GVVvj73J7x8KbV:file-JF8PPJ04kB7B3y422qkjZKjP \
            project-Fkb6Gkj433GVVvj73J7x8KbV:file-JF8PPJ04kB7JxpQBFJ6yV9YF -o reference/ -f
```

Stdout: nothing.

Output: `reference/1000g_pon.hg38.noChr.vcf.gz` (+ `.tbi`).

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38`): not uploaded again. The panel of normals is already in 001_Reference as `project-Fkb6Gkj433GVVvj73J7x8KbV:file-JF8PPJ04kB7B3y422qkjZKjP` (+ `.tbi` file-JF8PPJ04kB7JxpQBFJ6yV9YF).

### 2f. Add FORMAT/AF and the panel_of_normals FILTER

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

### 2g. Check the VCF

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

## 3. Upload the VCF and run eggd_vep

```bash
VCF_ID=$(dx upload TSO500_reported_variants_GRCh38_20261123.vcf.gz --destination $P:/vcf/ --parents --brief)

VEP_JOB=$(dx run app-eggd_vep/1.3.0 -ivcf=$P:$VCF_ID -iconfig_file=$CONFIG -ipanel_bed=$BED \
    -inormalise=false -ibuffer_size=500 \
    --destination $P:/eggd_vep_cgp_5bp_500bp/ --name eggd_vep_cgp_5bp_500bp -y --brief)
dx wait $VEP_JOB
```

Stdout (30 Nov run):

```
Waiting for job-JG6bB304p8732vvzkjPvKGQG to finish running...
Done
```

`VCF_ID` and `VEP_JOB` capture the IDs, so the only output is from `dx wait`.

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38`): on 30 Nov the VCF was uploaded to `/vcf_20261130_fixes/` as file-JG6bB0j4p875QX65Xg91Y2B4 (+ `.tbi` file-JG6bB184p87F4Y4pXQpyVxx0). eggd_vep job job-JG6bB304p8732vvzkjPvKGQG wrote the `annotated_vcf` output file-JG6bgP04ZQ41fgp6g0vpbXgz.

## 4. Download, add FORMAT/GT, upload

The workbook app crashes when the only FORMAT field is the numeric AF. Adding `GT=0/1` to every record avoids that.

```bash
dx download $P:$(dx describe $VEP_JOB --json | jq -r '.output.annotated_vcf["$dnanexus_link"]') \
    -o vep_output/cgp500_annotated.vcf.gz -f
python3 add_gt.py vep_output/cgp500_annotated.vcf.gz vep_output/cgp500_annotated_GT.vcf
bgzip -f vep_output/cgp500_annotated_GT.vcf && tabix -f vep_output/cgp500_annotated_GT.vcf.gz
GT_ID=$(dx upload vep_output/cgp500_annotated_GT.vcf.gz --destination $P:/vep_annotation/ --brief)
```

Stdout: nothing. On 30 Nov `$GT_ID` was file-JG6bgY84p8707Yx6B2PybZqv.

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38:/process_files/4_add_gt/`, copied there 1 Dec):

| File | File ID |
|---|---|
| `cgp500_fixed_annotated_GT.vcf.gz` | file-JG79xj84p87JY8vKpK3Q9FX3 |
| `cgp500_fixed_annotated_GT.vcf.gz.tbi` | file-JG79xk84p871JbQK2JJQBy20 |

This copy, uploaded with its `.tbi`, is identical (same md5) to file-JG6bgY84p8707Yx6B2PybZqv in `/vep_annotation/`, the file the workbook jobs used. On 30 Nov the local name was `cgp500_fixed_annotated_GT.vcf.gz`.

## 5. Run the workbook once per filter

```bash
dx describe job-JFzY2qj4Y478ZG3QxJ3F9VZx --json | jq '.originalInput' > vep_output/workbook_inputs.json

for F in filter1 filter2; do
    python3 make_workbook_json.py vep_output/workbook_inputs.json $P $GT_ID vep_output/wb_cgp500_$F.json filters/$F.txt
    dx run app-eggd_generate_variant_workbook/2.12.0 -f vep_output/wb_cgp500_$F.json \
        --destination $P:/workbook/cgp500_$F/ --name eggd_generate_variant_workbook_cgp500_$F -y --brief
done
```

Stdout (30 Nov run):

```
job-JG6bgYj4p879bvkjJ3JqQ4gx
job-JG6bgZ04p87Jjj42x3Pp26BQ
```

Filter 1 first, then filter 2.

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38:/process_files/5_workbook_inputs/`, copied there 1 Dec):

| File | File ID |
|---|---|
| `wb_cgp500_fixed_filter1.json` | file-JG79xp04p87F4Y4pXQpyb7PB |
| `wb_cgp500_fixed_filter2.json` | file-JG79xpQ4p87PYXx64xq7658K |

| Filter | File | Rules |
|---|---|---|
| Filter 1 | `filters/filter1.txt` | gnomAD > 0.001 |
| Filter 2 | `filters/filter2.txt` | gnomAD > 0.01 |

Both filters also exclude:
- variants outside CDS ±5bp (`CSQ_CGP_5BP!~"CGP_5BP"`);
- CGP_POPAF > 0.5;
- the consequence list;
- upstream variants, except in TERT.

They keep anything on the include list, SVIG variants and the MSH6 c.3261 variants.

## 6. Download the workbooks

```bash
for J in job-xxxx job-yyyy; do       # the two IDs printed in step 5
    dx wait $J
    dx download $P:$(dx describe $J --json | jq -r '.output.xlsx_report["$dnanexus_link"]') -o vep_output/ -f
done
```

Stdout (30 Nov run):

```
Waiting for job-JG6bgYj4p879bvkjJ3JqQ4gx to finish running...
Done
Waiting for job-JG6bgZ04p87Jjj42x3Pp26BQ to finish running...
Done
```

On the 30 Nov VCF, filter 1 gave 8,435 rows (8,347 included, 88 excluded) and filter 2 gave 8,435 rows (8,357 included, 78 excluded).

**On DNAnexus** (`004_261123_TSO500_reported_variants_GRCh38`): the workbooks are job outputs, not uploads.

| Filter | Workbook job | `xlsx_report` output |
|---|---|---|
| Filter 1 | job-JG6bgYj4p879bvkjJ3JqQ4gx | file-JG6bjjQ4bQXYXbkVQZF87Q4b |
| Filter 2 | job-JG6bgZ04p87Jjj42x3Pp26BQ | file-JG6bkvQ465jJGpk2pPG0pk8v |
