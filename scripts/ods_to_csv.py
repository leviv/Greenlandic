"""Convert every sheet of the Oqaasileriffik "2018 Chicago" ODS files to CSV.

Usage:
  uv run --with pandas --with odfpy python -I scripts/ods_to_csv.py \
      "data/raw/oqaasileriffik/dicts/2018 Chicago" data/raw/oqaasileriffik/chicago_csv
"""
import glob
import os
import sys

import pandas as pd


def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(src, "*.ods"))):
        sheets = pd.read_excel(f, engine="odf", sheet_name=None, header=None, dtype=str)
        base = os.path.basename(f)[:-4]
        for name, df in sheets.items():
            df.to_csv(os.path.join(out, f"{base}__{name}.csv"), index=False, header=False)
            print(base, name, df.shape)


if __name__ == "__main__":
    main()
