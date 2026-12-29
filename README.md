# Checkpoint.exe

**Keep your place. Pick up where you left off.**

Checkpoint.exe is a local-first Windows desktop app for capturing the context of an interrupted task. Save what you were doing, what should happen next, and the active window title when available. Return later and recover the thread without rebuilding it from memory.

## Features

- Create checkpoints with a title, project, work context, and next step.
- Capture the current foreground window title on Windows when available.
- Browse a searchable timeline of saved checkpoints.
- Review saved context and copy the next step to your clipboard.
- Export and import JSON backups.
- Store data locally in SQLite.
- No account, cloud sync, backend, or third-party runtime dependencies.

## Requirements

- Windows 10 or Windows 11.
- Python 3.10 or newer.
- Tkinter (included with most standard Windows Python installations).

## Run

1. Download or clone this repository.
2. Open a terminal in the project directory.
3. Start the app:

   ```powershell
   py app.py
   ```

The database file `checkpoint.db` is created next to the application on first launch.

## Data and privacy

Checkpoint content is stored in a local SQLite database on the current device. The app does not transmit checkpoint data. The active window title is captured only when you open the new-checkpoint dialog and is saved with that checkpoint. Exported JSON backups may contain the same information, so store them appropriately.

Deleting the database or clearing the project folder removes locally stored checkpoints. Use **Export** regularly if you need a backup.

## Project status

Version 1.0.0 is an initial, focused release. It captures task context manually rather than attempting to monitor or reconstruct all application state. It does not save open documents, browser tabs, application memory, or unsaved work.

## License

MIT. See [LICENSE](LICENSE).
