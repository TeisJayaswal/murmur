# Cleanup Recordings

Delete old audio files to reclaim disk space while preserving transcripts and summaries.

## Usage

```
/cleanup-recordings [--days N] [--dry-run]
```

Options:
- `--days N`: Delete audio files older than N days (default: 7)
- `--dry-run`: Show what would be deleted without actually deleting

## Instructions

You are helping the user reclaim disk space by removing old audio recordings while keeping the valuable text content (transcripts and summaries).

### Step 1: Scan the Recordings Directory

1. Look in the `recordings/` directory in this project
2. Find all meeting folders (format: `YYYY-MM-DD-HHMM/`)
3. For each folder, identify:
   - Audio files: `.m4a`, `.wav`, `.mp3`, `.webm`, `.ogg`
   - Text files to keep: `.txt`, `.md`

### Step 2: Identify Old Files

1. Check the modification date of each audio file
2. By default, flag files older than 7 days for deletion
3. If `--days N` is specified, use that threshold instead

### Step 3: Report Findings

Display a summary table:

```
Audio files to delete:
================================================================================
Folder                  | File              | Size      | Age
------------------------|-------------------|-----------|--------
2024-01-08-0900        | recording.m4a     | 45.2 MB   | 12 days
2024-01-10-1400        | recording.m4a     | 32.1 MB   | 10 days
------------------------|-------------------|-----------|--------
Total                   | 2 files           | 77.3 MB   |

Files to keep (in these folders):
- transcript.txt
- summary.md
```

### Step 4: Request Confirmation

If not `--dry-run`:

Ask the user: "Delete these 2 audio files to reclaim 77.3 MB? (y/n)"

### Step 5: Execute Deletion

If user confirms:
1. Delete each audio file
2. Report progress
3. Show final summary of space reclaimed

If user declines:
- Cancel the operation
- Suggest they can run with `--days N` to adjust the threshold

### Step 6: Final Report

```
Cleanup complete!
- Deleted: 2 audio files
- Reclaimed: 77.3 MB
- Preserved: 2 transcripts, 2 summaries
```

## Safety Rules

1. **NEVER delete** transcript.txt or summary.md files
2. **NEVER delete** any .md or .txt files
3. **ALWAYS** ask for confirmation before deleting (unless --dry-run)
4. **ALWAYS** show what will be deleted before doing so
5. If a folder would become empty after deletion, leave it (keeps the transcript/summary)

## Example Session

```
User: /cleanup-recordings

Claude: Scanning recordings directory...

Found 5 meeting folders with audio files.

Audio files to delete (older than 7 days):
================================================================================
Folder                  | File              | Size      | Age
------------------------|-------------------|-----------|--------
2024-01-05-0900        | recording.m4a     | 52.3 MB   | 15 days
2024-01-08-1030        | recording.m4a     | 41.7 MB   | 12 days
2024-01-10-1400        | recording.m4a     | 28.9 MB   | 10 days
------------------------|-------------------|-----------|--------
Total                   | 3 files           | 122.9 MB  |

Files that will be kept:
- All transcript.txt files
- All summary.md files

Delete these 3 audio files to reclaim 122.9 MB?

User: yes

Claude: Deleting recordings/2024-01-05-0900/recording.m4a... done
Deleting recordings/2024-01-08-1030/recording.m4a... done
Deleting recordings/2024-01-10-1400/recording.m4a... done

Cleanup complete!
- Deleted: 3 audio files
- Reclaimed: 122.9 MB
- Preserved: 3 transcripts, 3 summaries
```

## Edge Cases

- **No old files found**: Report "No audio files older than X days found. Nothing to clean up."
- **No recordings folder**: Report "No recordings/ folder found in this project."
- **Empty recordings**: Report "The recordings/ folder is empty."
- **Permission errors**: Report the error and skip that file, continue with others
