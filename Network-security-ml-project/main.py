from dotenv import load_dotenv
load_dotenv()
from networksecurity.components.data_ingestion import DataIngestion
import sys
from networksecurity.exception.exception import NetworksecurityException
from networksecurity.logger.logger import logging
from networksecurity.entity.config_entity import DataIngestionConfig
from networksecurity.entity.config_entity import TrainingPipelineConfig

if __name__=="__main__":
    try:
        Training_Pipeline_Config=TrainingPipelineConfig()
        data_ingestion_config=DataIngestionConfig(Training_Pipeline_Config)
        dataingestion=DataIngestion(data_ingestion_config)
        logging.info("initiate data inegestion")
        dataingestionArtifact=dataingestion.initiate_data_ingestion()
        print(dataingestionArtifact)
    except Exception as e:
        raise NetworksecurityException(e,sys)