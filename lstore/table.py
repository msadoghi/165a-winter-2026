from lstore.index import Index
from lstore.page import Page
from lstore import config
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
        self.records_per_page = config.PAGE_CAPACITY
        self.page_sets_per_range = config.PAGE_SETS_PER_RANGE
        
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
        if len(page_range["base_pages"]) < self.page_sets_per_range:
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

    def get_or_create_tail_page_set(self, page_range_idx):
        """
        Get the latest tail page set, or create one if needed
        """
        page_range = self.page_ranges[page_range_idx]
        
        # Check if tail page sets exist in page range
        if not page_range["tail_pages"]:
            # Create tail page set
            total_columns = 4 + self.num_columns
            new_tail_page_set = []
            for _ in range(total_columns):
                new_tail_page_set.append(Page())
            
            page_range["tail_pages"].append(new_tail_page_set)
            return (page_range_idx, 0, 0)
        
        # Get tail page set
        tail_set_idx = len(page_range["tail_pages"]) - 1
        tail_set = page_range["tail_pages"][tail_set_idx]
        
        # Check if tail page set has capacity
        if tail_set[0].has_capacity():
            offset = tail_set[0].num_records
            return (page_range_idx, tail_set_idx, offset)
        
        # No capacity, create new tail page set
        total_columns = 4 + self.num_columns
        new_tail_page_set = []
        for _ in range(total_columns):
            new_tail_page_set.append(Page())
        
        page_range["tail_pages"].append(new_tail_page_set)
        new_tail_set_idx = len(page_range["tail_pages"]) - 1
        return (page_range_idx, new_tail_set_idx, 0)

    def write_to_page_set(self, page_set, indirection, rid, timestamp, schema, columns, is_tail=False):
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
            # Handle tail record no change
            if is_tail and value is None:
                page_set[4 + i].write(0)
            else:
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

    def update_record(self, rid, columns):
        """
        Update an existing record by creating a tail record
        """
        # Get base record location
        location = self.get_record_location(rid)
        if not location or location["page_type"] != "base":
            return False
        
        base_page_range_idx = location["page_range"]
        base_page_set_idx = location["page_index"]
        base_offset = location["offset"]
        
        # Get base page set
        page_range = self.page_ranges[base_page_range_idx]
        base_page_set = page_range["base_pages"][base_page_set_idx]

        # If record has been logically deleted, disallow update
        if base_page_set[RID_COLUMN].read(base_offset) == -1:
            return False
        
        # Read current base record indirection
        current_indirection = base_page_set[INDIRECTION_COLUMN].read(base_offset)
        
        # Calculate schema encoding bitmask
        schema_encoding = 0
        tail_columns = []
        
        for i, value in enumerate(columns):
            if value is not None:
                # Bitwise encoding for updated columns
                schema_encoding |= (1 << i)
                tail_columns.append(value)
            else:
                tail_columns.append(None)
        
        # If no columns are updated
        if schema_encoding == 0:
            return False
        
        # Get or create tail page set
        tail_page_range_idx, tail_page_set_idx, tail_offset = self.get_or_create_tail_page_set(base_page_range_idx)
        tail_page_set = page_range["tail_pages"][tail_page_set_idx]
        
        # Write tail record
        timestamp = int(time())
        self.write_to_page_set(
            tail_page_set,
            indirection = current_indirection,  # Point to old tail
            rid = rid,                          # Same RID as base
            timestamp = timestamp,
            schema = schema_encoding,           # Bitmask of updated columns
            columns = tail_columns,
            is_tail = True
        )
        
        # Allocate new RID for the tail record
        tail_rid = self.next_rid()
        
        # Update base record's indirection column
        base_page_set[INDIRECTION_COLUMN].update(base_offset, tail_rid)
        
        # Add tail record to page directory
        self.add_record_location(tail_rid, tail_page_range_idx, "tail", tail_page_set_idx, tail_offset)
        
        return True

    def delete_record(self, rid):
        """
        Mark base record as deleted
        """
        location = self.get_record_location(rid)
        if not location or location["page_type"] != "base":
            return False

        page_range_idx = location["page_range"]
        page_set_idx = location["page_index"]
        offset = location["offset"]

        page_range = self.page_ranges[page_range_idx]
        base_page_set = page_range["base_pages"][page_set_idx]

        # Check if already deleted
        if base_page_set[RID_COLUMN].read(offset) == -1:
            return False

        # Mark as deleted and clear indirection
        base_page_set[RID_COLUMN].update(offset, -1)
        base_page_set[INDIRECTION_COLUMN].update(offset, 0)

        return True

    def read_record(self, rid, relative_version=0):
        """
        Read a record by walking the indirection chain
        """
        # Get base record location
        location = self.get_record_location(rid)
        if not location or location["page_type"] != "base":
            return None
        
        page_range_idx = location["page_range"]
        page_set_idx = location["page_index"]
        offset = location["offset"]
        
        page_range = self.page_ranges[page_range_idx]
        base_page_set = page_range["base_pages"][page_set_idx]

        # Check if record is deleted
        if base_page_set[RID_COLUMN].read(offset) == -1:
            return None
        
        # Read base record columns
        result = []
        total_columns = 4 + self.num_columns
        
        for col_idx in range(total_columns):
            value = base_page_set[col_idx].read(offset)
            result.append(value)
        
        # Walk indirection chain with versioning support
        current_indirection = result[INDIRECTION_COLUMN]
        version_num = 0
        first_tail = True
        merged_schema = 0
        
        while current_indirection != 0:
            # Get tail record location
            tail_location = self.get_record_location(current_indirection)
            if not tail_location or tail_location["page_type"] != "tail":
                break
            
            tail_page_range_idx = tail_location["page_range"]
            tail_page_set_idx = tail_location["page_index"]
            tail_offset = tail_location["offset"]
            
            page_range = self.page_ranges[tail_page_range_idx]
            tail_page_set = page_range["tail_pages"][tail_page_set_idx]
            
            # Skip this tail record until desired version reached
            if version_num < relative_version * -1:
                version_num += 1
                current_indirection = tail_page_set[INDIRECTION_COLUMN].read(tail_offset)
                continue
            
            # Read schema encoding for updated columns
            schema_encoding = tail_page_set[SCHEMA_ENCODING_COLUMN].read(tail_offset)
            
            # Track all columns updated
            merged_schema |= schema_encoding
            
            # Iterate over all columns
            for col_idx in range(total_columns):
                if col_idx == INDIRECTION_COLUMN:
                    # Update indirection to keep walking
                    current_indirection = tail_page_set[col_idx].read(tail_offset)
                elif col_idx == RID_COLUMN:
                    # Skip RID column
                    continue
                elif col_idx == TIMESTAMP_COLUMN:
                    # Only update timestamp from first/newest tail
                    if first_tail:
                        result[col_idx] = tail_page_set[col_idx].read(tail_offset)
                elif col_idx == SCHEMA_ENCODING_COLUMN:
                    # Set updated schema at end
                    continue
                else:
                    # Update user columns if schema indicates
                    user_col_idx = col_idx - 4
                    if schema_encoding & (1 << user_col_idx):
                        value = tail_page_set[col_idx].read(tail_offset)
                        result[col_idx] = value
            
            first_tail = False
            version_num += 1
        
        # Set the fully updated schema
        result[SCHEMA_ENCODING_COLUMN] = merged_schema
        
        return result

    def __merge(self):
        print("merge is happening")
        pass
 
