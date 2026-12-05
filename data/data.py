import kagglehub
from pathlib import Path

# Define dataset directory
download_dir = Path(r"D:\Room_Project\RetainAI\data\telco_dataset")

# Create directory if it doesn't exist
download_dir.mkdir(parents=True, exist_ok=True)

# Download dataset
path = kagglehub.dataset_download(
    "blastchar/telco-customer-churn",
    output_dir=str(download_dir)
)

print("Path to dataset files:", path)