import json
import argparse
from pathlib import Path

# Important: Must import your FastAPI app instance correctly
from app.main import app

def export_openapi(output_path: str):
    print(f"Exporting OpenAPI spec to {output_path}...")
    openapi_schema = app.openapi()
    
    with open(output_path, "w") as f:
        json.dump(openapi_schema, f, indent=2)
    print("Done!")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export FastAPI OpenAPI Schema")
    parser.add_argument("--output", type=str, default="openapi.json", help="Output file path")
    args = parser.parse_args()
    
    export_openapi(args.output)
