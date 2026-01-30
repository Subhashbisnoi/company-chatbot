
import os
import shutil
from pathlib import Path
from typing import List, Optional, Dict
from pydantic import BaseModel

class CompanyInfo(BaseModel):
    name: str
    docs_path: str
    vectorstore_path: str

class CompanyManager:
    """
    Manages company-specific data and configurations.
    """
    
    def __init__(self, base_data_dir: str = "data/companies"):
        self.base_data_dir = Path(base_data_dir)
        self.base_data_dir.mkdir(parents=True, exist_ok=True)
        
    def get_company_path(self, company_name: str) -> Path:
        return self.base_data_dir / company_name
        
    def get_company_docs_path(self, company_name: str) -> Path:
        return self.get_company_path(company_name) / "source_docs"
        
    def get_company_vectorstore_path(self, company_name: str) -> Path:
        return self.get_company_path(company_name) / "vectorstore"

    def create_company(self, company_name: str) -> CompanyInfo:
        """Create directory structure for a new company."""
        company_path = self.get_company_path(company_name)
        docs_path = self.get_company_docs_path(company_name)
        vectorstore_path = self.get_company_vectorstore_path(company_name)
        
        company_path.mkdir(exist_ok=True)
        docs_path.mkdir(exist_ok=True)
        vectorstore_path.mkdir(exist_ok=True)
        
        return CompanyInfo(
            name=company_name,
            docs_path=str(docs_path),
            vectorstore_path=str(vectorstore_path)
        )
    
    def list_companies(self) -> List[str]:
        """List all registered companies."""
        if not self.base_data_dir.exists():
            return []
        return [
            d.name for d in self.base_data_dir.iterdir() 
            if d.is_dir() and not d.name.startswith('.')
        ]

    def get_company_info(self, company_name: str) -> Optional[CompanyInfo]:
        """Get info for an existing company."""
        company_path = self.get_company_path(company_name)
        if not company_path.exists():
            return None
            
        return CompanyInfo(
            name=company_name,
            docs_path=str(self.get_company_docs_path(company_name)),
            vectorstore_path=str(self.get_company_vectorstore_path(company_name))
        )

    def save_document(self, company_name: str, file_content: bytes, filename: str) -> str:
        """Save a document to the company's source_docs directory."""
        docs_path = self.get_company_docs_path(company_name)
        docs_path.mkdir(parents=True, exist_ok=True)
        
        file_path = docs_path / filename
        with open(file_path, "wb") as f:
            f.write(file_content)
            
        return str(file_path)

# Global instance
_company_manager = None

def get_company_manager() -> CompanyManager:
    global _company_manager
    if _company_manager is None:
        _company_manager = CompanyManager()
    return _company_manager
