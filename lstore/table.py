from lstore.index import Index
from lstore.page import Page
from time import time

INDIRECTION_COLUMN = 0
RID_COLUMN = 1
TIMESTAMP_COLUMN = 2
SCHEMA_ENCODING_COLUMN = 3
PAGE_COUNT = 16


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
 
class PageRange:
    
    def __init__(self, num_columns):
        self.num_columns = num_columns
        self.total_columns = num_columns + 4 #metadata

        self.base_pages = []
        self.tail_pages = []
        
        # next write
        self.curr_base = 0
        
        # Total records
        self.base_qty = 0
        self.tail_qty = 0

        # tail rid tracker
        self.next_tail = -1
        
        # init
        self.create_base()
    
    def create_base(self):
        # sanity check limit
        if len(self.base_pages) >= PAGE_COUNT:
            return False
        
        new_page = []
        for _ in range(self.total_columns):
            new_page.append(Page())
        
        self.base_pages.append(new_page)
        return True
    
    def create_tail(self):
        new_page = []
        for _ in range(self.total_columns):
            new_page.append(Page())
        
        self.tail_pages.append(new_page)
    
    def available_base(self):
        if self.curr_base >= len(self.base_pages):
            if not self.create_base():
                return False

        curr_page = self.base_pages[self.curr_base]

        return curr_page[RID_COLUMN].has_capacity()
    
    def write_base(self, rid, timestamp, columns):
        if not self.available_base():
            return None
        
        page_idx = self.curr_base
        curr = self.base_pages[page_idx]
        record_idx = curr[RID_COLUMN].num_records
        
        # special metadata
        curr[INDIRECTION_COLUMN].write(0)
        curr[RID_COLUMN].write(rid)
        curr[TIMESTAMP_COLUMN].write(timestamp)
        curr[SCHEMA_ENCODING_COLUMN].write(0)

        for i, value in enumerate(columns):
            col_index = 4 + i
            curr[col_index].write(value)

        for col_page in curr:
            col_page.num_records += 1
        
        self.base_qty += 1

        if not curr[RID_COLUMN].has_capacity():
            self.curr_base += 1
        
        # location
        return (page_idx, record_idx)
    
    def write_tail(self, rid, timestamp, sch_encode, columns):
        # new tail?
        if len(self.tail_pages) == 0 or not self.tail_pages[-1][RID_COLUMN].has_capacity():
            self.create_tail()
        
        tail_idx = len(self.tail_pages) - 1
        curr = self.tail_pages[tail_idx]
        record_idx = curr[RID_COLUMN].num_records
        
        # track next tail
        tail_rid = self.next_tail
        self.next_tail -= 1
        
        # metadata
        curr[INDIRECTION_COLUMN].write(rid)
        curr[RID_COLUMN].write(tail_rid)
        curr[TIMESTAMP_COLUMN].write(timestamp)
        curr[SCHEMA_ENCODING_COLUMN].write(sch_encode)
        
        for i, value in enumerate(columns):
            col_index = 4 + i
            curr[col_index].write(value)
        
        for col_page in curr:
            col_page.num_records += 1
        
        self.tail_qty += 1
        
        return tail_rid

    def read_record(self, page_idx, record_idx):
        # sanity check
        if page_idx >= len(self.base_pages):
            return None
        
        page = self.base_pages[page_idx]
        if record_idx >= page[RID_COLUMN].num_records:
            return None

        # meta = [ page[INDIRECTION_COLUMN].read(record_idx), page[RID_COLUMN].read(record_idx), page[TIMESTAMP_COLUMN].read(record_idx), page[SCHEMA_ENCODING_COLUMN].read(record_idx) ]



        cols = []
        for i in range(self.num_columns):
            value = page[i + 4].read(record_idx)
            cols.append(value)

        return cols # meta, cols
