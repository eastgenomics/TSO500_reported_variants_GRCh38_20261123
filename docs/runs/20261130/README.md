# Run of 30 November 2026

Run before this repository existed, from a flat working folder. The two runbooks here record the commands as they were run, with each command's stdout and the DNAnexus file IDs of everything uploaded or produced. They're the provenance for the outputs in `004_261123_TSO500_reported_variants_GRCh38` (`project-JG23Xp84p87J5fZ6pXPKy8k7`), under `/process_files/`, `/vcf_20261130_fixes/`, `/vep_annotation/`, `/eggd_vep_*` and `/workbook/`.

- `RUNBOOK_atlas_filter_check.md`: both setups (original and cgp500)
- `RUNBOOK_new_bed_two_filters.md`: the cgp500 setup only

The script names are the same in the repository; only their location changed:

| 30 Nov command | Repository equivalent |
|---|---|
| stages 1a–1g (`python3 add_transcripts.py` ... `add_format_and_pon.py`, bcftools check) | `bin/01_fetch_inputs.sh`, `bin/02_build_vcf.sh` |
| `dx upload` VCF, `dx run app-eggd_vep/1.3.0`, `add_gt.py`, `dx upload` GT VCF | `bin/03_annotate.sh original` / `cgp500` |
| `make_workbook_json.py` + `dx run app-eggd_generate_variant_workbook/2.12.0` | `bin/04_workbooks.sh original` / `cgp500` |
| `dx describe job-JFzY2qj4Y478ZG3QxJ3F9VZx ... > workbook_inputs.json` | `config/workbook_template.json` (that output without `vcfs` and `filter`) |

The `RUN_ID`-based `/runs/` folders are new; the 30 Nov outputs are in the folders listed above.
