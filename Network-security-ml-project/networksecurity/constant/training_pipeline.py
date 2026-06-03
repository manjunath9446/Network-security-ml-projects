import os
import sys
import numpy as np 
import pandas as pd

print("DEBUG: LOADING networksecurity.constant.training_pipeline.py")


TARGET_COLUMN="Result"
PIPELINE_NAME= "NetworkSecurity"
ARTIFACT_DIR="Artifacts"
FILE_NAME="Phishing_Legitimate_full.csv"
TRAIN_FILE_NAME="Train.csv"
TEST_FILE_NAME="Test.csv"

DATA_INGESTION_COLLECTION_NAME: str = "Network_data"
DATA_INGESTION_DATABASE_NAME: str = "Manju"
DATA_INGESTION_DIR_NAME: str = "data_ingestion"
DATA_INGESTION_FEATURE_STORE_DIR: str = "feature_store"
DATA_INGESTION_INGESTED_DIR: str = "ingested"
DATA_INGESTION_TRAIN_TEST_SPLIT_RATIO: float = 0.2
