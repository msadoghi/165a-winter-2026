from lstore.index import Index
from time import time

INDIRECTION_COLUMN = 0
RID_COLUMN = 1
TIMESTAMP_COLUMN = 2
SCHEMA_ENCODING_COLUMN = 3


class Record:

    def __init__(self, rid, key, columns):
        self.rid = rid
        self.key = key
        self.columns = columns

class Table:

    """
    :param name: string         #Table name
    :param num_columns: int     #Number of Columns: all columns are integer
    :param key: int             #Index of table key in columns
    """
    def __init__(self, name, num_columns, key):
        self.name = name
        self.key = key
        self.num_columns = num_columns
        self.page_directory = {}
        self.rid_counter = 0
        self.index = Index(self)
        self.merge_threshold_pages = 50  # The threshold to trigger a merge
        pass

    def next_rid(self):
        """
        Allocate the next unique RID for this table
        """
        rid = self.rid_counter
        self.rid_counter += 1
        return rid

    def add_record_location(self, rid, page_range, page_type, page_index, offset):
        """
        Set a RID to the page directory
        """
        self.page_directory[rid] = {    # Unique Record ID
            "page_range": page_range,   # Index of the page range
            "page_type": page_type,     # "base" or "tail"
            "page_index": page_index,   # Index of the page within the page range
            "offset": offset            # Index within the page
        }

    def get_record_location(self, rid):
        """
        Get the physical location of a RID in this table
        """
        return self.page_directory.get(rid, None)

    def delete_record_location(self, rid):
        """
        Delete a RID from the page directory
        """
        if rid in self.page_directory:
            del self.page_directory[rid]
            return True
        return False

    def __merge(self):
        print("merge is happening")
        pass
 
