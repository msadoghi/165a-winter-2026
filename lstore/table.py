from lstore.index import Index
from lstore.page import Page
from time import time

INDIRECTION_COLUMN = 0
RID_COLUMN = 1
TIMESTAMP_COLUMN = 2
SCHEMA_ENCODING_COLUMN = 3
PAGE_COUNT = 16


class Record:

    def __init__(self, rid, key, columns, schema=None):
        self.rid = rid
        self.key = key
        self.columns = columns
        self.schema = schema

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
        if len(self.page_ranges) == 0:
            self.page_ranges.append(PageRange(self.num_columns))

        page_range = self.page_ranges[-1]

        rid = self.get_next_rid()

        timestamp = int(time.time())

        # write into base pages
        location = page_range.write_base(rid, timestamp, columns)

        if location is None:
            return None

        page_idx, record_idx = location

        key_val = columns[self.key]

        # create record object
        rec = Record(rid, key_val, columns, schema='0' * self.num_columns)  # initial schema encoding is all 0s

        # IMPORTANT: attach physical location info
        rec.page_range = page_range
        rec.page_idx = page_idx
        rec.record_idx = record_idx

        # store in directory
        self.page_directory[rid] = rec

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
        if len(self.tail_pages) == 0 or not self.tail_pages[-1][RID_COLUMN].has_capacity():
            self.create_tail()

        tail_idx = len(self.tail_pages) - 1
        curr = self.tail_pages[tail_idx]
        record_idx = curr[RID_COLUMN].num_records

        tail_rid = self.next_tail
        self.next_tail -= 1  # ensure uniqueness

        curr[INDIRECTION_COLUMN].write(rid)        # always points to base RID
        curr[RID_COLUMN].write(tail_rid)               # tail record RID
        curr[TIMESTAMP_COLUMN].write(timestamp)
        curr[SCHEMA_ENCODING_COLUMN].write(int(sch_encode, 2) if sch_encode else 0)

        for i, val in enumerate(columns):
            if val is None:
                val = 0  # optional: default for uninitialized columns
            col_index = 4 + i
            curr[col_index].write(val)

        for col_page in curr:
            col_page.num_records += 1

        self.tail_qty += 1

        return tail_rid

    def read_record(self, page_idx, record_idx):
        if page_idx >= len(self.base_pages):
            return None
        page = self.base_pages[page_idx]
        cols = []
        for i in range(self.num_columns):
            try:
                val = page[i + 4].get(record_idx)
            except IndexError:
                val = None
            cols.append(val)
        return cols

    #Indirection readers/writers to be able to navigate between base and tail records
    def read_base_indirection(self, page_idx, record_idx):
        return self.base_pages[page_idx][INDIRECTION_COLUMN].get(record_idx)

    def read_tail_indirection(self, page_idx, record_idx):
        if page_idx >= len(self.tail_pages):
            return 0
        tail_page = self.tail_pages[page_idx]
        return tail_page[INDIRECTION_COLUMN].get(record_idx)
    
    def write_base_indirection(self, page_idx, record_idx, tail_rid):
        self.base_pages[page_idx][INDIRECTION_COLUMN].update(record_idx, tail_rid)
