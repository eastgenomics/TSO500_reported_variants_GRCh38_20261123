"""Build eggd_generate_variant_workbook inputs from the Atlas validation job's inputs.
Changes: drop the per-sample MSI/TMB additional_files and sheet; drop DP (no read depth in this VCF)
from include/reorder/rename; set the input VCF; optionally replace the filter.
Usage: python3 make_workbook_json.py ref_input.json project-xxx file-xxx out.json [filter.txt]"""
import json, sys
ref, project, file_id, out = sys.argv[1:5]
d = json.load(open(ref))
d.pop("additional_files", None)
d["additional_sheet_names"] = ""
for k in ("include_columns", "reorder_columns"):
    d[k] = " ".join(x for x in d[k].split() if x != "DP")
d["rename_columns"] = " ".join(x for x in d["rename_columns"].split() if not x.startswith("DP="))
d["vcfs"] = [{"$dnanexus_link": {"project": project, "id": file_id}}]
if len(sys.argv) > 5:
    d["filter"] = open(sys.argv[5]).read().strip()
json.dump(d, open(out, "w"), indent=1)
