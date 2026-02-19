"""
MAPLA AI - File Intelligence for our project
"""

import os
from pathlib import Path
import PyPDF2
from docx import Document
import pandas as pd

class FileIntelligence:
    """Read and understand files"""
    
    def __init__(self):
        self.supported = {
            '.pdf': self.read_pdf,
            '.docx': self.read_docx,
            '.txt': self.read_txt,
            '.xlsx': self.read_excel,
            '.xls': self.read_excel,
            '.py': self.read_code,
            '.js': self.read_code,
        }
    
    async def read_file(self, filepath: str) -> dict:
        """Read any supported file"""
        ext = Path(filepath).suffix.lower()
        
        if ext in self.supported:
            return await self.supported[ext](filepath)
        return {"error": f"Unsupported file: {ext}"}
    
    async def read_pdf(self, filepath: str) -> dict:
        text = ""
        with open(filepath, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += page.extract_text()
        return {"type": "pdf", "text": text[:5000], "pages": len(reader.pages)}
    
    async def read_excel(self, filepath: str) -> dict:
        df = pd.read_excel(filepath)
        return {
            "type": "excel",
            "rows": len(df),
            "columns": list(df.columns),
            "head": df.head(5).to_dict('records')
        }
    
    async def search_files(self, query: str, root: str = "C:\\Users\\jawah") -> list:
        """Simple file search"""
        results = []
        for root, dirs, files in os.walk(root):
            for file in files:
                if query.lower() in file.lower():
                    results.append({
                        "name": file,
                        "path": os.path.join(root, file),
                        "size": os.path.getsize(os.path.join(root, file))
                    })
                if len(results) >= 20:
                    break
        return results