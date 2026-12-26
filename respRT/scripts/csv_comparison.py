import os
import csv
import pandas as pd
import hashlib
from collections import defaultdict

class CSVFileMatcher:
    def __init__(self, dir1, dir2, output_file, compare_method='hash'):
        """
        Initialize CSV file matcher.
        
        Args:
            dir1: First directory path
            dir2: Second directory path
            output_file: Output CSV file path
            compare_method: 'hash' for file hash comparison or 'content' for full content comparison
        """
        self.dir1 = dir1
        self.dir2 = dir2
        self.output_file = output_file
        self.compare_method = compare_method
        
    def get_csv_files(self, directory):
        """Get all CSV files in a directory."""
        files = []
        for root, _, filenames in os.walk(directory):
            for filename in filenames:
                if filename.lower().endswith('.csv'):
                    files.append(os.path.join(root, filename))
        return files
    
    def calculate_file_hash(self, file_path):
        """Calculate hash of file content."""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def compare_csv_content(self, file1, file2):
        """Compare two CSV files by content (ignoring column order and whitespace)."""
        try:
            # Read CSV files
            df1 = pd.read_csv(file1)
            df2 = pd.read_csv(file2)
            
            # Sort columns for comparison
            df1 = df1.sort_index(axis=1)
            df2 = df2.sort_index(axis=1)
            
            # Reset index for comparison
            df1 = df1.reset_index(drop=True)
            df2 = df2.reset_index(drop=True)
            
            # Compare DataFrames
            return df1.equals(df2)
        except Exception as e:
            print(f"Error comparing {file1} and {file2}: {e}")
            return False
    
    def find_matches(self):
        """Find matching CSV files between two directories."""
        print("Scanning directories...")
        files1 = self.get_csv_files(self.dir1)
        files2 = self.get_csv_files(self.dir2)
        
        print(f"Found {len(files1)} CSV files in {self.dir1}")
        print(f"Found {len(files2)} CSV files in {self.dir2}")
        
        matches = []
        processed_pairs = set()
        
        if self.compare_method == 'hash':
            # Use hash-based comparison (faster)
            print("\nUsing hash-based comparison...")
            
            # Calculate hashes for directory 1 files
            hash_map1 = defaultdict(list)
            for file1 in files1:
                file_hash = self.calculate_file_hash(file1)
                filename1 = os.path.basename(file1)
                hash_map1[file_hash].append(filename1)
            
            # Compare with directory 2 files
            for file2 in files2:
                file_hash = self.calculate_file_hash(file2)
                filename2 = os.path.basename(file2)
                
                if file_hash in hash_map1:
                    for filename1 in hash_map1[file_hash]:
                        matches.append((filename1, filename2, file_hash))
        
        else:
            # Use content-based comparison (more accurate but slower)
            print("\nUsing content-based comparison...")
            
            for i, file1 in enumerate(files1):
                filename1 = os.path.basename(file1)
                print(f"Comparing {filename1} ({i+1}/{len(files1)})...")
                
                for file2 in files2:
                    filename2 = os.path.basename(file2)
                    
                    # Skip already matched pairs
                    if (filename1, filename2) in processed_pairs:
                        continue
                    
                    if self.compare_csv_content(file1, file2):
                        file_hash = self.calculate_file_hash(file1)
                        matches.append((filename1, filename2, file_hash))
                        processed_pairs.add((filename1, filename2))
        
        return matches
    
    def save_matches(self, matches):
        """Save matches to CSV file."""
        with open(self.output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['File in Directory 1', 'File in Directory 2', 'Content Hash'])
            
            for match in sorted(matches, key=lambda x: x[0]):
                writer.writerow(match)
        
        print(f"\nSaved {len(matches)} matches to {self.output_file}")
    
    def run(self):
        """Run the comparison and save results."""
        if not os.path.exists(self.dir1):
            print(f"Error: Directory not found: {self.dir1}")
            return
        
        if not os.path.exists(self.dir2):
            print(f"Error: Directory not found: {self.dir2}")
            return
        
        matches = self.find_matches()
        
        if matches:
            self.save_matches(matches)
            
            # Print summary
            print("\n=== MATCHING FILES ===")
            for filename1, filename2, _ in matches:
                print(f"{filename1} -> {filename2}")
        else:
            print("\nNo matching files found.")

# Example usage
if __name__ == "__main__":
    # Configuration
    DIR1 = "./data/og_names"  # Replace with actual path
    DIR2 = "./data/study/raw"  # Replace with actual path
    OUTPUT_FILE = "file_matches(1).csv"
    
    # Choose comparison method: 'hash' (faster) or 'content' (more accurate)
    COMPARE_METHOD = 'hash'
    
    # Create and run matcher
    matcher = CSVFileMatcher(DIR1, DIR2, OUTPUT_FILE, COMPARE_METHOD)
    matcher.run()