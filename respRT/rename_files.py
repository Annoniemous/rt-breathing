#!/usr/bin/env python3
"""
File Renamer Script
Renames files by replacing specified text with new text.
"""

import os
import argparse
import sys

def rename_files(directory, file_extension, old_text, new_text, dry_run=False, case_sensitive=True):
    """
    Rename files in a directory by replacing old_text with new_text.
    
    Args:
        directory (str): Path to the directory containing files
        file_extension (str): File extension to filter (e.g., '.txt', '.jpg')
        old_text (str): Text to replace
        new_text (str): Text to replace with
        dry_run (bool): If True, only show what would be changed
        case_sensitive (bool): If True, perform case-sensitive replacement
    """
    # Validate directory
    if not os.path.isdir(directory):
        print(f"Error: Directory '{directory}' does not exist or is not accessible.")
        return False
    
    # Ensure file extension starts with a dot
    if file_extension and not file_extension.startswith('.'):
        file_extension = '.' + file_extension
    
    # Normalize directory path
    directory = os.path.abspath(directory)
    
    # Get all files in the directory
    files = [f for f in os.listdir(directory) if os.path.isfile(os.path.join(directory, f))]
    
    if not files:
        print(f"No files found in directory: {directory}")
        return True
    
    # Filter files by extension if specified
    if file_extension:
        files = [f for f in files if f.lower().endswith(file_extension.lower())]
    
    if not files:
        print(f"No files with extension '{file_extension}' found in directory: {directory}")
        return True
    
    # Track results
    renamed_count = 0
    skipped_count = 0
    
    print(f"Directory: {directory}")
    print(f"File extension filter: {file_extension or 'All files'}")
    print(f"Replacing '{old_text}' with '{new_text}'")
    print(f"Case sensitive: {case_sensitive}")
    print(f"Dry run: {dry_run}")
    print("-" * 50)
    
    for filename in files:
        # Determine if old_text exists in the filename
        if case_sensitive:
            contains_text = old_text in filename
            new_filename = filename.replace(old_text, new_text)
        else:
            # Case-insensitive replacement
            import re
            pattern = re.compile(re.escape(old_text), re.IGNORECASE)
            contains_text = bool(pattern.search(filename))
            new_filename = pattern.sub(new_text, filename)
        
        # Skip if no change would be made
        if not contains_text or filename == new_filename:
            skipped_count += 1
            continue
        
        # Check if the new filename already exists
        new_path = os.path.join(directory, new_filename)
        if os.path.exists(new_path):
            print(f"Warning: '{new_filename}' already exists. Skipping '{filename}'")
            skipped_count += 1
            continue
        
        old_path = os.path.join(directory, filename)
        
        if dry_run:
            print(f"[DRY RUN] Would rename: '{filename}' -> '{new_filename}'")
        else:
            try:
                os.rename(old_path, new_path)
                print(f"Renamed: '{filename}' -> '{new_filename}'")
                renamed_count += 1
            except Exception as e:
                print(f"Error renaming '{filename}': {e}")
                skipped_count += 1
    
    # Print summary
    print("-" * 50)
    if dry_run:
        print(f"DRY RUN SUMMARY:")
        print(f"  Would rename: {renamed_count} files")
        print(f"  Would skip: {skipped_count} files")
    else:
        print(f"RENAME SUMMARY:")
        print(f"  Successfully renamed: {renamed_count} files")
        print(f"  Skipped: {skipped_count} files")
    
    return True

def main():
    parser = argparse.ArgumentParser(
        description='Rename files by replacing specified text with new text.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  # Replace "old" with "new" in all .txt files (dry run first)
  python rename_files.py /path/to/files .txt old new --dry-run
  
  # Replace "OldText" with "NewText" in all files (any extension)
  python rename_files.py /path/to/files "" OldText NewText
  
  # Case-insensitive replacement in .jpg files
  python rename_files.py /path/to/files .jpg old NEW --no-case-sensitive
  
  # Remove text by replacing with empty string
  python rename_files.py /path/to/files .txt "unwanted_text" ""
        '''
    )
    
    parser.add_argument('directory', help='Directory containing files to rename')
    parser.add_argument('extension', help='File extension (e.g., .txt, .jpg, or empty for all files)')
    parser.add_argument('old_text', help='Text to replace in filenames')
    
    # Special handling for new_text - allow empty string
    parser.add_argument('new_text', nargs='?', default='', 
                       help='Text to replace with (default: empty string)')
    
    parser.add_argument('--dry-run', action='store_true', 
                       help='Show what would be changed without actually renaming')
    parser.add_argument('--no-case-sensitive', dest='case_sensitive', 
                       action='store_false',
                       help='Perform case-insensitive text replacement')
    
    args = parser.parse_args()
    
    # Handle empty extension string
    if args.extension.lower() in ['', 'all', '*']:
        args.extension = ''
    
    success = rename_files(
        directory=args.directory,
        file_extension=args.extension,
        old_text=args.old_text,
        new_text=args.new_text,
        dry_run=args.dry_run,
        case_sensitive=args.case_sensitive
    )
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()