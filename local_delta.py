"""Local change ingestion contract; event source must prove continuity."""
from incremental import valid_path

class ReconciliationRequired(RuntimeError):
    pass

def ingest_local(journal, repo, old, new, events, *, continuous):
    """Events are repository-relative file paths, including both rename names.
    Directory moves, overflow and journal resets require reconciliation before
    advancing the cursor. This adapter does not itself read the NTFS journal.
    """
    if old is None or not continuous:
        raise ReconciliationRequired("Local baseline or reconciliation required")
    paths = {valid_path(path) for path in events}
    journal.ingest(repo, "local", old, new, paths)
    return len(paths)
