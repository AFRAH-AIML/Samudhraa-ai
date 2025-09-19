import pandas as pd
import numpy as np
import xarray as xr
from ftplib import FTP
import os


def load_multiple_months_data(local_dir="data", years=["2000"], months=["01", "02", "03"], limit_per_month=5):
    """Load data from multiple months/years for richer dataset."""
    all_csv_files = []
    
    for year in years:
        for month in months:
            print(f"📅 Loading data for {year}-{month}...")
            try:
                csv_files = fetch_and_convert_to_csv(local_dir, year, month, limit_per_month)
                all_csv_files.extend(csv_files)
                print(f"✅ Loaded {len(csv_files)} files for {year}-{month}")
            except Exception as e:
                print(f"❌ Failed to load {year}-{month}: {e}")
                continue
    
    print(f"🎉 Total CSV files loaded: {len(all_csv_files)}")
    return all_csv_files


def fetch_and_convert_to_csv(local_dir="data", year="2000", month="01", limit=10):
    os.makedirs(local_dir, exist_ok=True)

    # Connect to FTP
    ftp = FTP("ftp.ifremer.fr")
    ftp.login()
    print(f"✅ FTP connected")
    ftp.cwd(f"/ifremer/argo/geo/indian_ocean/{year}/{month}/")  # Example float path

    # List NetCDF files
    files = [f for f in ftp.nlst() if f.endswith(".nc")][:limit]
    csv_files = []

    for file in files:
        local_nc = os.path.join(local_dir, file)
        local_csv = local_nc.replace(".nc", ".csv")

        # Download NetCDF
        with open(local_nc, "wb") as f:
            ftp.retrbinary(f"RETR " + file, f.write)

        # Convert NetCDF → DataFrame
        df = convert_netcdf_to_df(local_nc)

        # Save CSV
        df.to_csv(local_csv, index=False)
        csv_files.append(local_csv)

        # Discard original NetCDF
        os.remove(local_nc)

    print(f"✅ nc files fetched and converted to csv")
    ftp.quit()
    return csv_files


core_vars = [
    "PRES", "PRES_QC", "PRES_ADJUSTED",
    "TEMP", "TEMP_QC", "TEMP_ADJUSTED",
    "PSAL", "PSAL_QC", "PSAL_ADJUSTED",
]

context_vars = [
    "PLATFORM_NUMBER", "CYCLE_NUMBER",
    "JULD", "LATITUDE", "LONGITUDE", "DIRECTION"
]


def convert_netcdf_to_df(nc_file_path):
    ds = xr.open_dataset(nc_file_path)

    vars_to_keep = [v for v in (core_vars + context_vars) if v in ds.variables]

    df = ds[vars_to_keep].to_dataframe().reset_index()

    # Drop rows where TEMP, PSAL, and PRES are all NaN (common in Argo files)
    df = df.dropna(how="all", subset=["TEMP", "PSAL", "PRES"])
    
    # Convert JULD (Julian day) to datetime
    if "JULD" in df.columns:
        try:
            # Some NetCDFs already decode JULD; if not, decode manually
            if not pd.api.types.is_datetime64_any_dtype(df["JULD"]):
                df["JULD"] = pd.to_datetime(df["JULD"], unit="D", origin="julian")
        except Exception:
            pass  # leave as-is if already datetime

    return df

