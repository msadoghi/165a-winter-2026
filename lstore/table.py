from lstore.index import Index
from lstore.page import Page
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
        
        # Page range management
        self.page_ranges = []
        self.records_per_page = 512  # 4096 bytes / 8 bytes (64-bit integer)
        self.pages_per_range = 16    # Maximum base page sets per range
        
        # Initialize first page range
        self.initialize_new_page_range()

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

    def initialize_new_page_range(self):
        """
        Create a new page range with a page per column
        """
        # 4 metadata columns + user columns
        total_columns = 4 + self.num_columns
        
        # Create base page set
        base_page_set = []
        
        # Create page per column in base page set
        for _ in range(total_columns):
            base_page_set.append(Page())
        
        # Create page range object
        page_range = {
            "base_pages": [base_page_set],  # List of base page sets
            "tail_pages": [],               # List of tail page sets
            "num_records": 0                # Counter for records in this range
        }
        
        # Add page range object to page ranges
        self.page_ranges.append(page_range)
        
        # Return index of new page range
        return len(self.page_ranges) - 1

    def get_or_create_base_page_set(self):
        """
        Get the latest base page set, if full create new page
        """
        # Get latest page range
        page_range_idx = len(self.page_ranges) - 1
        page_range = self.page_ranges[page_range_idx]
        
        # Get latest base page set
        page_set_idx = len(page_range["base_pages"]) - 1
        base_page_set = page_range["base_pages"][page_set_idx]
        
        # Check if page set has capacity
        if base_page_set[0].has_capacity():
            # Return offset
            offset = base_page_set[0].num_records
            return (page_range_idx, page_set_idx, offset)
        
        # Page set is full but space in page range, create new page set
        if len(page_range["base_pages"]) < self.pages_per_range:
            # Create new base page set with page per column
            total_columns = 4 + self.num_columns
            new_page_set = []
            for _ in range(total_columns):
                new_page_set.append(Page())
            
            # Add new page set to page range
            page_range["base_pages"].append(new_page_set)
            
            # Return new page set index and offset 0
            page_set_idx = len(page_range["base_pages"]) - 1
            offset = 0
            return (page_range_idx, page_set_idx, offset)
        
        # Range is full, create new page range
        new_range_idx = self.initialize_new_page_range()
        page_set_idx = 0
        offset = 0
        return (new_range_idx, page_set_idx, offset)

    def get_page_set(self, page_range_idx, page_type, page_set_idx):
        """
        Get specific page set
        """
        page_range = self.page_ranges[page_range_idx]
        pages_key = page_type + "_pages"
        return page_range[pages_key][page_set_idx]

    def write_to_page_set(self, page_set, indirection, rid, timestamp, schema, columns):
        """
        Write a complete record to a page set
        """
        # Write metadata columns
        page_set[INDIRECTION_COLUMN].write(indirection)
        page_set[RID_COLUMN].write(rid)
        page_set[TIMESTAMP_COLUMN].write(timestamp)
        page_set[SCHEMA_ENCODING_COLUMN].write(schema)
        
        # Write user columns
        for i, value in enumerate(columns):
            page_set[4 + i].write(value)

    def insert_base_record(self, columns):
        """
        Insert a new base record into the table
        """
        # Validate all inputs are not None
        for val in columns:
            if val is None:
                return None
        
        # Allocate RID
        rid = self.next_rid()
        
        # Get write location
        page_range_idx, page_set_idx, offset = self.get_or_create_base_page_set()
        
        # Get the base page set
        page_range = self.page_ranges[page_range_idx]
        base_page_set = page_range["base_pages"][page_set_idx]
        
        # Write to all pages
        timestamp = int(time())
        schema = 0  # Base records have no updates yet
        
        self.write_to_page_set(
            base_page_set, 
            indirection = 0,
            rid = rid,
            timestamp = timestamp,
            schema = schema,
            columns = columns
        )
        
        # add record location to page directory
        self.add_record_location(rid, page_range_idx, "base", page_set_idx, offset)
        
        # Increment record counter
        page_range["num_records"] += 1
        
        return rid

    def __merge(self):
        print("merge is happening")
        pass
 
