from dataclasses import dataclass
@dataclass
class DataingestionArtifact:
    trained_file_path:str
    test_file_path:str
    feature_store_file_path: str  # <<<<<<<<<<<< ADD THIS LINE
