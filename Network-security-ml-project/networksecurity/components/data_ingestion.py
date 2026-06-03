import os
import sys
import pymongo
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
import certifi  # <<<<<<<<<<<<<<<<<<<<<<<<<<< IMPORT CERTIFI

# ---- START OF CRITICAL DEBUGGING FOR MONGO_URL ----
MONGO_URL_AT_MODULE_LOAD = os.getenv("MONGO_DB_URL")
print(f"DEBUG data_ingestion.py: Value of MONGODB_URL from os.getenv() at module load: '{MONGO_URL_AT_MODULE_LOAD}'")

if not MONGO_URL_AT_MODULE_LOAD:
    print("CRITICAL DEBUG data_ingestion.py: MONGODB_URL is NOT set (None or empty) when data_ingestion.py module is imported!")
else:
    print("DEBUG data_ingestion.py: MONGODB_URL appears to be set when data_ingestion.py module is imported.")
# ---- END OF CRITICAL DEBUGGING FOR MONGO_URL ----

MONGO_URL = MONGO_URL_AT_MODULE_LOAD # Use this consistently

from networksecurity.exception.exception import NetworksecurityException
from networksecurity.logger.logger import logging
from networksecurity.entity.config_entity import DataIngestionConfig
from networksecurity.entity.artificat_entity import DataingestionArtifact # Ensure class name is correct


class DataIngestion:
    def __init__(self, data_ingestion_config: DataIngestionConfig):
        try:
            self.data_ingestion_config = data_ingestion_config
            logging.info(f"DataIngestion initialized. Config DB: '{self.data_ingestion_config.database_name}', Config Coll: '{self.data_ingestion_config.collection_name}'. Module MONGO_URL status: '{'SET' if MONGO_URL else 'NOT SET'}'")
        except Exception as e:
            logging.error(f"Error during DataIngestion initialization: {e}", exc_info=True)
            raise NetworksecurityException(e, sys)

    def export_collection_as_dataframe(self) -> pd.DataFrame:
        mongo_client = None
        try:
            logging.info("--- Starting export_collection_as_dataframe ---")

            database_name = self.data_ingestion_config.database_name
            collection_name = self.data_ingestion_config.collection_name
            
            logging.info(f"Using Database Name: '{database_name}'")
            logging.info(f"Using Collection Name: '{collection_name}'")
            logging.info(f"Using MONGO_URL (from module scope): '{MONGO_URL}'") 

            if not MONGO_URL:
                logging.error("CRITICAL: MONGODB_URL is not set or is empty in environment (checked in export_collection_as_dataframe).")
                raise ValueError("MONGODB_URL environment variable not set or is empty.")
            
            if not database_name: 
                logging.error(f"CRITICAL: Database name is not configured (None or empty). Value: '{database_name}'")
                raise ValueError(f"Database name not configured (None or empty). Value: '{database_name}'")
            
            if not collection_name:
                logging.error(f"CRITICAL: Collection name is not configured (None or empty). Value: '{collection_name}'")
                raise ValueError(f"Collection name not configured (None or empty). Value: '{collection_name}'")

            logging.info(f"Attempting to create MongoClient with URL: '{MONGO_URL}'")
            try:
                if not isinstance(MONGO_URL, str):
                    logging.error(f"CRITICAL: MONGO_URL is not a string, it's a {type(MONGO_URL)}. Value: '{MONGO_URL}'")
                    raise TypeError(f"MONGO_URL must be a string, got {type(MONGO_URL)}")

                # --- USING CERTIFI FOR CA BUNDLE ---
                ca_path = certifi.where()
                logging.info(f"Using CA bundle from certifi: {ca_path}")
                mongo_client = pymongo.MongoClient(
                    MONGO_URL,
                    tlsCAFile=ca_path,  # <<<<<<<<<<<< Use certifi's CA bundle
                    serverSelectionTimeoutMS=5000 
                )
                # --- END CERTIFI USAGE ---
                
                mongo_client.admin.command('ismaster')
                logging.info("Successfully connected to MongoDB server.")
            except pymongo.errors.ConnectionFailure as conn_err:
                logging.error(f"MongoDB Connection Failed (ConnectionFailure): {conn_err}", exc_info=True) # Add exc_info
                raise NetworksecurityException(conn_err, sys)
            except pymongo.errors.ServerSelectionTimeoutError as timeout_err:
                logging.error(f"MongoDB Connection Failed (Timeout): {timeout_err}", exc_info=True) # Add exc_info
                raise NetworksecurityException(timeout_err, sys)
            except TypeError as type_err:
                logging.error(f"MongoDB Connection Failed (TypeError): {type_err}", exc_info=True)
                raise NetworksecurityException(type_err, sys)
            except Exception as generic_conn_err:
                logging.error(f"MongoDB Connection Failed (Other Error): {generic_conn_err}", exc_info=True)
                raise NetworksecurityException(generic_conn_err, sys)
            
            db = mongo_client[database_name] 
            collection = db[collection_name]
            logging.info(f"Accessed MongoDB collection: {db.name}.{collection.name}")

            logging.info(f"Counting documents in {collection.full_name}...")
            doc_count = collection.count_documents({})
            logging.info(f"COUNT from MongoDB: Found {doc_count} documents in '{collection.full_name}'.")
            
            logging.info(f"Fetching documents from {collection.full_name}...")
            documents_cursor = collection.find({})
            documents_list = list(documents_cursor)
            logging.info(f"LENGTH of list(cursor): Fetched {len(documents_list)} documents into list.")
            
            if not documents_list and doc_count > 0:
                logging.warning(f"MongoDB reported {doc_count} documents, but converting cursor to list resulted in 0 documents.")
            elif not documents_list:
                 logging.warning(f"No documents found/fetched for collection: {collection.full_name}. DataFrame will be empty.")
            
            df = pd.DataFrame(documents_list)
            logging.info(f"DataFrame created. Shape: {df.shape if not df.empty else 'EMPTY (0 rows)'}. Columns: {df.columns.tolist() if not df.empty else 'N/A'}")
            
            if "_id" in df.columns.to_list():
                df = df.drop(columns=["_id"], axis=1)
                logging.info("Dropped '_id' column.")

            df.replace({"na": np.nan}, inplace=True)
            logging.info("Replaced 'na' string with np.nan.")

            return df
        except ValueError as ve:
            logging.error(f"Configuration or Value Error in export_collection_as_dataframe: {ve}", exc_info=True)
            raise NetworksecurityException(ve, sys)
        except Exception as e:
            logging.error(f"General Exception in export_collection_as_dataframe: {e}", exc_info=True)
            raise NetworksecurityException(e, sys)
        finally:
            if mongo_client:
                mongo_client.close()
                logging.info("MongoDB client closed.")
            logging.info("--- Finished export_collection_as_dataframe ---")

    def export_data_into_feature_store(self, dataframe: pd.DataFrame) -> pd.DataFrame:
        try:
            logging.info("--- Starting export_data_into_feature_store ---")
            feature_store_file_path = self.data_ingestion_config.feature_store_file_path
            logging.info(f"Feature store file path: {feature_store_file_path}")

            dir_path = os.path.dirname(feature_store_file_path)
            os.makedirs(dir_path, exist_ok=True)
            logging.info(f"Ensured directory exists for feature store: {dir_path}")

            dataframe.to_csv(feature_store_file_path, index=False, header=True)
            logging.info(f"DataFrame saved to feature store: {feature_store_file_path}. Shape: {dataframe.shape}")
            logging.info("--- Finished export_data_into_feature_store ---")
            return dataframe
        except Exception as e:
            logging.error(f"Error in export_data_into_feature_store: {e}", exc_info=True)
            raise NetworksecurityException(e, sys)

    def split_data_as_train_test(self, dataframe: pd.DataFrame) -> None:
        try:
            logging.info("--- Starting split_data_as_train_test ---")
            
            if dataframe is None:
                logging.error("DataFrame passed to split_data_as_train_test is None.")
                raise ValueError("Cannot split a None DataFrame.")
            logging.info(f"DataFrame shape before train_test_split: {dataframe.shape}")
            if dataframe.empty:
                logging.error("DataFrame is empty before train_test_split. Scikit-learn will raise an error.")

            train_test_split_ratio = self.data_ingestion_config.train_test_split_ratio
            training_file_path = self.data_ingestion_config.training_file_path
            testing_file_path = self.data_ingestion_config.testing_file_path

            logging.info(f"Using train_test_split_ratio: {train_test_split_ratio}")
            train_set, test_set = train_test_split(
                dataframe, 
                test_size=train_test_split_ratio,
                random_state=42 
            )
            logging.info(f"Performed train test split. Train set shape: {train_set.shape}, Test set shape: {test_set.shape}")

            train_dir_path = os.path.dirname(training_file_path)
            os.makedirs(train_dir_path, exist_ok=True)
            test_dir_path = os.path.dirname(testing_file_path)
            os.makedirs(test_dir_path, exist_ok=True)
            logging.info(f"Ensured directories exist for train/test data output.")

            logging.info(f"Exporting training data to: {training_file_path}")
            train_set.to_csv(training_file_path, index=False, header=True)
            
            logging.info(f"Exporting testing data to: {testing_file_path}")
            test_set.to_csv(testing_file_path, index=False, header=True)

            logging.info("--- Finished split_data_as_train_test ---")
        except ValueError as ve:
            logging.error(f"ValueError during train_test_split: {ve}", exc_info=True)
            raise NetworksecurityException(ve, sys)
        except Exception as e:
            logging.error(f"Error in split_data_as_train_test: {e}", exc_info=True)
            raise NetworksecurityException(e, sys)

    def initiate_data_ingestion(self) -> DataingestionArtifact:
        try:
            logging.info("====== Starting Data Ingestion Pipeline Stage ======")
            dataframe = self.export_collection_as_dataframe()
            
            if dataframe is None or dataframe.empty:
                logging.error("DataFrame from MongoDB is None or empty. Halting data ingestion pipeline.")
                raise ValueError("Failed to retrieve data from MongoDB; DataFrame is empty or None.")

            dataframe = self.export_data_into_feature_store(dataframe=dataframe)
            self.split_data_as_train_test(dataframe=dataframe)

            trained_file_path = self.data_ingestion_config.training_file_path
            test_file_path = self.data_ingestion_config.testing_file_path
            feature_store_file_path = self.data_ingestion_config.feature_store_file_path

            data_ingestion_artifact = DataingestionArtifact(
                trained_file_path=trained_file_path,
                test_file_path=test_file_path,
                feature_store_file_path=feature_store_file_path 
            )
            logging.info(f"Data ingestion successful. Artifact: {data_ingestion_artifact}")
            logging.info("====== Finished Data Ingestion Pipeline Stage ======")
            return data_ingestion_artifact
        except Exception as e:
            logging.error(f"Critical error in initiate_data_ingestion: {e}", exc_info=True)
            if isinstance(e, NetworksecurityException):
                raise
            else:
                raise NetworksecurityException(e, sys)