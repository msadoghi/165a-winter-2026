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
        self.page_ranges = []
        self.index = Index(self)
        self.merge_threshold_pages = 50  # The threshold to trigger a merge
        self.curr_rid = 0
        pass
    
    def insert(self, columns):
        rid = self.get_next_rid()

        record = Record(rid, columns[self.key], columns)
        self.page_directory[rid] = record

        return rid
    
    def update(self, rid, upd_columns):
        # todo 
        pass
    
    def delete(self, rid):
        if rid not in self.page_directory:
            return False

        self.page_directory[rid] = None
        return True
    
    def get_record(self, rid):
        record = self.page_directory.get(rid)
        if not record:
            return None
        return record.columns  # return actual row data

    def get_next_rid(self):
        rid = self.curr_rid
        self.curr_rid += 1
        return rid

    def __merge(self):
        print("merge is happening")
        pass
 
