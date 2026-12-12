"""Conservative USN path mapping prototype; no cursor advancement."""
from incremental import valid_path
from usn import JournalGap

class PathMap:
    def __init__(self, root_id, directories, files):
        self.root_id = root_id
        self.directories = dict(directories)
        self.files = dict(files)

    def resolve(self, record):
        # Known old paths matter for moves and deletions.
        old = self.files.get(record.file_id)
        if record.file_id == self.root_id or record.file_id in self.directories:
            raise JournalGap("Directory topology requires reconciliation")
        if record.parent_id == self.root_id:
            parent = ""
        elif record.parent_id in self.directories:
            parent = self.directories[record.parent_id]
        else:
            # Unknown ancestry cannot prove that the record is outside.
            raise JournalGap("Unknown parent identity")
        if not record.name or "/" in record.name or "\\" in record.name:
            raise JournalGap("Invalid USN name")
        new = valid_path(parent + "/" + record.name if parent else record.name)
        return sorted({p for p in (old, new) if p is not None})

def collect_paths(mapping, records):
    paths = set()
    for record in records:
        paths.update(mapping.resolve(record))
    return sorted(paths)
