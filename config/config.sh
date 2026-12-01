# Settings shared by every script in bin/. Source it; don't run it.
# All DNAnexus references are project-qualified (project-xxx:file-xxx).

# Project that holds the inputs and receives every upload and job output
# (004_261123_TSO500_reported_variants_GRCh38)
PROJECT=project-JG23Xp84p87J5fZ6pXPKy8k7

# Run label: outputs go to $PROJECT:/runs/$RUN_ID/. Override with RUN_ID=... on the command line.
RUN_ID=${RUN_ID:-$(date +%Y%m%d)}

# ---- Inputs (not in git: the CancerData workbook contains specimen identifiers) ----------------
CANCERDATA_XLSX=$PROJECT:file-JG79xXj4p870VZvZ0ByY1ZVB   # CancerData_20261120_Final.xlsx
PANGLH_XLSX=$PROJECT:file-JG79xYQ4p878fy9yGXk0QKGP       # PAN_GLH_2_GU.xlsx
# Panel of normals (001_Reference:/dynamic_files/panel_of_normals/)
PON_VCF=project-Fkb6Gkj433GVVvj73J7x8KbV:file-JF8PPJ04kB7B3y422qkjZKjP   # 1000g_pon.hg38.noChr.vcf.gz
PON_TBI=project-Fkb6Gkj433GVVvj73J7x8KbV:file-JF8PPJ04kB7JxpQBFJ6yV9YF   # .tbi

# Name of the VCF the build produces
VCF_NAME=TSO500_reported_variants_GRCh38_20261123.vcf.gz

# ---- Apps ----------------------------------------------------------------------------------------
VEP_APP=app-eggd_vep/1.3.0                                  # app-GYzKjV84Xzp1GxVYpv2x411b
WB_APP=app-eggd_generate_variant_workbook/2.12.0            # app-J8kvz9Q40ZP1v2Q7KV7fy1qG

# ---- Annotation setups ---------------------------------------------------------------------------
# original: the Atlas setup the 19 Nov validation used
ORIGINAL_CONFIG=project-J9yxvY04kjB0BZ4qbKf81j44:file-JFzPZ4Q4kjB3gbPXQb6pxkPX  # atlas_vep_config_v1.3.0 (test3_popaf)
ORIGINAL_BED=project-Fkb6Gkj433GVVvj73J7x8KbV:file-JFF0FB0431P3z0x5Y129vYk0     # exon_5bp_atlas_panel_v1.1.0.bed
ORIGINAL_FILTERS="original"

# cgp500: +/-500bp MANE BED with the CGP_5BP annotation
CGP500_CONFIG=project-JG3GG884YjyzxQFFf00YB8by:file-JG60Fb04Yjyy26qGZ0KfJbq7    # atlas_vep_config_v1.3.0_cgp_5bp_test.json
CGP500_BED=project-JG3GG884YjyzxQFFf00YB8by:file-JG5K99Q4G7bzz2P7v2BFy8qZ       # ..._twist_cgp_mane.exons_500bp_v1.0.1.bed
CGP500_FILTERS="filter1 filter2"
